"""route_course.py: the course folder is the input; the plan is destination-aware."""
import os
import subprocess
import sys

from conftest import SCRIPTS

PY = sys.executable


def _run(*args):
    return subprocess.run([PY, "-I", os.path.join(SCRIPTS, "route_course.py"), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def _course(tmp_path):
    vault = tmp_path / "vault"
    (vault / ".obsidian").mkdir(parents=True)
    course = vault / "02_Projects" / "uni" / "ONC1-test"
    for lec in ("lezione-2", "lezione-10"):
        (course / "01_Inputs" / lec).mkdir(parents=True)
        (course / "01_Inputs" / lec / "a.m4a").write_bytes(b"x")
        (course / "01_Inputs" / lec / "slides.pdf").write_bytes(b"%PDF-1.4")
    (course / "01_Inputs" / "loose.m4a").write_bytes(b"x")
    return vault, course


def test_plans_each_lecture_with_course_as_dest_and_writes_nothing(tmp_path):
    vault, course = _course(tmp_path)
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    p = _run(str(course))
    assert p.returncode == 0, p.stderr
    assert "--dest \"02_Projects/uni/ONC1-test\"" in p.stdout
    assert p.stdout.index("lezione-2") < p.stdout.index("lezione-10")   # natural order
    assert "loose media directly in 01_Inputs" in p.stdout and "loose.m4a" in p.stdout
    assert "02_Process/lezione-2" in p.stdout.replace("\\", "/")
    assert before == sorted(str(q) for q in tmp_path.rglob("*"))        # plan only


def test_refuses_a_folder_that_is_not_a_course(tmp_path):
    (tmp_path / "vault" / ".obsidian").mkdir(parents=True)
    p = _run(str(tmp_path / "vault"))
    assert p.returncode == 2 and "01_Inputs" in p.stderr


def test_refuses_a_course_outside_the_vault(tmp_path):
    course = tmp_path / "c"
    (course / "01_Inputs" / "l").mkdir(parents=True)
    vault = tmp_path / "v"
    vault.mkdir()
    p = _run(str(course), "--vault-root", str(vault))
    assert p.returncode == 2 and "not inside the vault" in p.stderr
