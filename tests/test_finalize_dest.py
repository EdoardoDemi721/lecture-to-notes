"""finalize_to_vault.py --dest: the course/module folder is data, not a constant.

The note and its slides land together in <dest>/03_Outputs/<lecture slug>/, the
embeds written by render_embeds.py --dest resolve to them, and a destination that
does not exist or leaves the vault is refused (never created, never followed).
"""
import json
import os
import subprocess
import sys

from conftest import SCRIPTS

PY = sys.executable
DEST = "02_Projects/università/magistrale/ONC0251A-structural-biochemistry"


def _run(args):
    return subprocess.run([PY, "-I", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def _lecture(lec):
    (lec / "slides").mkdir(parents=True)
    (lec / "slides" / "frame_0001.jpg").write_bytes(b"\xff\xd8fake")
    (lec / "slides_final.json").write_text(json.dumps([
        {"slide_id": 1, "tier": 1, "filename": "frame_0001.jpg",
         "attachment_name": "s01.jpg", "embed_width": 600}]), encoding="utf-8")
    (lec / "note_draft.md").write_text("# Note\n\n[[EMBED s1]]\n", encoding="utf-8")


def test_dest_puts_note_and_slides_together_and_embeds_resolve(tmp_path):
    vault, lec = tmp_path / "vault", tmp_path / "20250101_spk_topic"
    (vault / DEST).mkdir(parents=True)
    _lecture(lec)

    r = _run([os.path.join(SCRIPTS, "render_embeds.py"), str(lec), "--dest", DEST, "--in-place"])
    assert r.returncode == 0, r.stderr
    assert f"![[{DEST}/03_Outputs/20250101_spk_topic/s01.jpg|600]]" in (lec / "note_draft.md").read_text(encoding="utf-8")

    p = _run([os.path.join(SCRIPTS, "finalize_to_vault.py"), str(lec),
              "--vault-root", str(vault), "--dest", DEST])
    assert p.returncode == 0, p.stderr
    out = vault / DEST / "03_Outputs" / "20250101_spk_topic"
    assert (out / "s01.jpg").exists()
    assert list(out.glob("*.md"))
    assert not (vault / "00Inbox").exists() and not (vault / "99Attachment").exists()
    assert "audit: all 1 note references resolve" in p.stdout


def test_dest_must_already_exist(tmp_path):
    vault, lec = tmp_path / "vault", tmp_path / "20250101_spk_topic"
    vault.mkdir()
    _lecture(lec)
    p = _run([os.path.join(SCRIPTS, "finalize_to_vault.py"), str(lec),
              "--vault-root", str(vault), "--dest", "no/such/course"])
    assert p.returncode == 2 and "does not exist" in p.stderr
    assert not (vault / "no").exists()


def test_dest_cannot_leave_the_vault(tmp_path):
    vault, lec = tmp_path / "vault", tmp_path / "20250101_spk_topic"
    vault.mkdir()
    (tmp_path / "outside").mkdir()
    _lecture(lec)
    p = _run([os.path.join(SCRIPTS, "finalize_to_vault.py"), str(lec),
              "--vault-root", str(vault), "--dest", "../outside"])
    assert p.returncode == 2
    assert not list((tmp_path / "outside").iterdir())
