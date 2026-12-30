#!/usr/bin/env python3
"""프롬프트와 위임 로그가 커밋이나 푸시에 섞이면 작성자 확인 창을 띄운다."""
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[2]
GUARDED = ("prompts/", "docs/위임로그/")
# 스킬이 대화에서 이미 한 번 물었으면 이 파일을 남긴다. 같은 것을 두 번 묻지 않으려는 표시다
APPROVED = ROOT / "not on git" / "submission" / "approved"


def git(*args):
    out = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(ROOT), *args],
        capture_output=True, text=True,
    )
    return out.returncode, out.stdout.splitlines()


def guarded_files(command):
    files = []
    if re.search(r"\bgit\b[^|;&]*\bcommit\b", command):
        # 한 명령 안에서 add와 commit을 같이 하는 경우까지 잡으려고 스테이징 전 변경도 본다
        files += [line[3:].strip('"') for line in git("status", "--porcelain", "-uall")[1]]
    if re.search(r"\bgit\b[^|;&]*\bpush\b", command):
        code, ahead = git("diff", "--name-only", "@{u}..HEAD")
        files += ahead if code == 0 else git("ls-files")[1]
    files = {unicodedata.normalize("NFC", f) for f in files}
    return sorted(f for f in files if f.startswith(GUARDED))


def main():
    command = (json.load(sys.stdin).get("tool_input") or {}).get("command", "")
    hits = guarded_files(command)
    if hits and APPROVED.exists():
        if re.search(r"\bgit\b[^|;&]*\bpush\b", command):
            APPROVED.unlink()  # 승인은 푸시 한 번으로 끝난다
        return
    if hits:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "작성자 확인이 필요한 제출 문서예요: " + ", ".join(hits),
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
