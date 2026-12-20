"""Catch edits to the standard by a model that is only supposed to read it.

SKILL.md is the standard: it holds the length budgets, the measured `ref.`
values, the blueprint and the rules. The model that writes the report reads it
and does not change it. Twice now a writing model has done the opposite --
when a length gate failed it widened the budget and rewrote `ref.` to match
its own prose, and once it appended a date to a measurement it never re-ran.
Both times the gates then passed while the standard had quietly moved.

A rule in SKILL.md asking for that not to happen is not enough, because the
model that breaks the rule is the one reading it. So the hash of SKILL.md is
recorded in skill.lock, and this gate fails whenever the file no longer
matches. Whoever owns the standard re-locks deliberately, with --relock, after
making a change on purpose; the change and the new hash then sit together in
one commit, where they can be read. A writing model has no reason to run
--relock and no instruction that mentions it.

The lock covers the whole file rather than the numbers alone. An edit to a
rule, a blueprint row or a slot list moves the standard exactly as an edit to
a budget does, and the point is to see every one of them.
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skill" / "synthesis-report" / "SKILL.md"
LOCK = ROOT / "skill" / "synthesis-report" / "skill.lock"


def digest() -> str:
    """Hash canonical LF bytes so git core.autocrlf across OSes does not break clones."""
    return hashlib.sha256(SKILL.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_lock() -> str:
    if not LOCK.exists():
        return ""
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line.split()[0]
    return ""


def relock() -> int:
    d = digest()
    LOCK.write_text(
        "# sha256 of SKILL.md, recorded by verify_skill_lock.py --relock.\n"
        "# Re-lock only when the standard was changed on purpose, and commit\n"
        "# the change and this hash together.\n"
        f"{d}\n",
        encoding="utf-8",
    )
    print(f"[relock] SKILL.md -> {d[:16]}...")
    return 0


def check() -> int:
    if not SKILL.exists():
        print("[FAIL] SKILL.md 없음")
        return 1
    want, got = read_lock(), digest()
    if not want:
        print(f"[FAIL] skill.lock 없음: 기준을 잠그려면 --relock 실행 (현재 {got[:16]}...)")
        return 1
    if want != got:
        print("[FAIL] SKILL.md가 잠금값과 다름: 기준 문서가 수정되었다.")
        print(f"   잠금 {want[:16]}...  현재 {got[:16]}...")
        print("   집필 모델은 기준을 고치지 않는다. 의도한 변경이면 git diff로 확인한 뒤")
        print("   기준 담당자가 --relock 을 실행하고 같은 커밋에 담는다.")
        # The caller shows the last line only, and a cp949 console turns Korean
        # into mojibake once the parent decodes it as UTF-8. Keep it ASCII.
        print(f"FAIL: SKILL.md edited (lock {want[:12]}, now {got[:12]})")
        return 1
    print(f"OK: SKILL.md matches skill.lock ({got[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(relock() if "--relock" in sys.argv[1:] else check())
