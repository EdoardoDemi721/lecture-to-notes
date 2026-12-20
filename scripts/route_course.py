"""Course-level front door: plan the pipeline for every lecture of one course folder.

    python route_course.py <course_dir> [--vault-root PATH] [--only NAME]

A course folder is any folder with this shape (the vault's project convention):

    <course_dir>/
        01_Inputs/<lecture>/   audio / video / slide PDF of ONE lecture   (read-only)
        02_Process/<lecture>/  working dir of the pipeline (created by the stages)
        03_Outputs/<lecture>/  final note + cited slides (created by finalize)

For each lecture sub-folder of ``01_Inputs`` this runs ``route_inputs.py`` with
``--out-dir 02_Process/<lecture>`` and then prints the vault-bound tail of the
pipeline with the course as ``--dest``. The course is DATA: pass a different
folder, get a different destination. Files lying loose in ``01_Inputs`` (outside a
lecture sub-folder) are listed as a warning, never guessed into a lecture.

==Plan only. This never executes a stage and never writes a file.==
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA_EXT = (".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mts", ".m4a", ".mp3",
             ".wav", ".flac", ".aac", ".ogg", ".pdf", ".jpg", ".jpeg", ".png")


def natural_key(name):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def find_vault_root(start):
    """Nearest ancestor holding an ``.obsidian`` folder, else None."""
    cur = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(cur, ".obsidian")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def lecture_status(course, name):
    proc = os.path.join(course, "02_Process", name)
    out = os.path.join(course, "03_Outputs", name)
    if os.path.isdir(out) and any(f.endswith(".md") for f in os.listdir(out)):
        return "done (note in 03_Outputs)"
    if os.path.exists(os.path.join(proc, "slides_grounded.json")):
        return "partial (grounded, no final note)"
    if os.path.exists(os.path.join(proc, "transcript.json")):
        return "partial (transcribed)"
    return "new"


def main():
    ap = argparse.ArgumentParser(description="Plan the pipeline for a whole course folder")
    ap.add_argument("course_dir")
    ap.add_argument("--vault-root", default=None,
                    help="vault root (default: nearest parent containing .obsidian)")
    ap.add_argument("--only", default=None, help="plan just this lecture sub-folder")
    args = ap.parse_args()

    course = os.path.abspath(args.course_dir)
    inputs = os.path.join(course, "01_Inputs")
    if not os.path.isdir(inputs):
        print(f"ERROR: no 01_Inputs/ in {course} — not a course folder.", file=sys.stderr)
        return 2
    vault = os.path.abspath(args.vault_root) if args.vault_root else find_vault_root(course)
    if not vault or not os.path.isdir(vault):
        print("ERROR: vault root not found. Pass --vault-root.", file=sys.stderr)
        return 2
    try:
        dest = os.path.relpath(course, vault)
    except ValueError:
        dest = ""
    if not dest or dest.startswith(".."):
        print(f"ERROR: {course} is not inside the vault {vault}.", file=sys.stderr)
        return 2

    entries = sorted(os.listdir(inputs), key=natural_key)
    lectures = [e for e in entries
                if os.path.isdir(os.path.join(inputs, e)) and not e.startswith(".")]
    loose = [e for e in entries
             if os.path.isfile(os.path.join(inputs, e)) and e.lower().endswith(MEDIA_EXT)]
    if args.only:
        if args.only not in lectures:
            print(f"ERROR: no lecture folder {args.only!r} in 01_Inputs "
                  f"(have: {', '.join(lectures) or 'none'}).", file=sys.stderr)
            return 2
        lectures = [args.only]

    print(f"course: {course}")
    print(f"vault : {vault}")
    print(f"dest  : {dest}   (notes -> {dest}/03_Outputs/<lecture>/)")
    print(f"lectures: {len(lectures)}\n")
    for name in lectures:
        print(f"  - {name:<40} {lecture_status(course, name)}")
    if loose:
        print("\n!! loose media directly in 01_Inputs (not planned — move each into a "
              "lecture sub-folder with its slides):")
        for f in loose:
            print(f"     {f}")
    if not lectures:
        print("\nNothing to plan: put each lecture in its own sub-folder of 01_Inputs/.")
        return 0

    print("\nEnglish course? transcribe with  --lang en --model large-v3  "
          "(breeze25, the default, is not installed here).")
    for name in lectures:
        lec_in = os.path.join(inputs, name)
        lec_out = os.path.join(course, "02_Process", name)
        print("\n" + "=" * 78)
        print(f"LECTURE {name}   [{lecture_status(course, name)}]")
        print("=" * 78)
        sys.stdout.flush()
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "route_inputs.py"),
                        lec_in, "--out-dir", lec_out], check=False)
        q = lambda p: '"' + p.replace('"', '\\"') + '"'  # noqa: E731
        print("  -- vault tail (after Stage F wrote note_draft.md) --")
        print(f"  python {os.path.join(HERE, 'render_embeds.py')} {q(lec_out)} "
              f"--dest {q(dest)} --in-place")
        print(f"  python {os.path.join(HERE, 'finalize_to_vault.py')} {q(lec_out)} "
              f"--vault-root {q(vault)} --dest {q(dest)} --note-name {q(name + '.md')}")
        print(f"  python {os.path.join(HERE, 'audit_note.py')} "
              f"{q(os.path.join(course, '03_Outputs', name, name + '.md'))} "
              f"--mode lecture --grounding {q(lec_out)} --vault {q(vault)}")

    print("\n(plan only — nothing was run and nothing was written)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
