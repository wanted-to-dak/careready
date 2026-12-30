#!/usr/bin/env python3
"""요청, 실행, 응답 원문을 not on git/submission/raw/날짜.md에 쌓는다. 원문은 git에 올리지 않는다."""
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "not on git" / "submission" / "raw"
AUTHOR = ROOT / "not on git" / "submission" / "author.txt"
ASK_AUTHOR = (
    "위임 로그와 프롬프트 기록의 작성자가 아직 정해지지 않았다. 다른 일을 하기 전에 사용자에게 "
    "한가영, 이영섭, 신선이 중 누구인지 묻고, 답한 이름만 "
    f"{AUTHOR} 파일에 저장하라."
)


# 비밀 값이 든 글은 가리지 않고 통째로 뺀다. 규칙이 놓친 조각이 남지 않게 하려는 것이다
SECRET_PATTERNS = [
    # SECRET, KEY, TOKEN, PASSWORD, PRIVATE가 들어간 이름에 8자 이상의 값
    re.compile(r"""\b[\w-]*(secret|key|token|password|passwd|private)[\w-]*\s*[=:]\s*["']?[^\s"'`*]{8,}""", re.I | re.A),
    re.compile(r"\b[0-9a-f]{32,}\b", re.I),  # 32자 이상 16진수
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),  # sk- 로 시작하는 키
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."),  # JWT
]
OMITTED = "비밀 값으로 보이는 내용이 있어 기록하지 않았어요"


def safe(text):
    return OMITTED if any(p.search(text) for p in SECRET_PATTERNS) else text


PENDING = (
    "가공하지 않은 지난 날짜의 원문 기록이 있다: {dates}. 사용자의 요청을 처리하기 전에 "
    "submit-docs 스킬의 순서대로 이 날짜들을 초안으로 가공하라. 가공을 마치면 "
    "초안 경로를 한 줄로 알리고, git에 올릴지 한 번만 묻는다."
)


def pending_dates(today):
    # 가공이 끝난 원문은 스킬이 raw/done/으로 옮기므로, raw에 남은 지난 날짜가 곧 할 일이다
    return sorted(p.stem for p in RAW.glob("*.md") if p.stem < today)


def last_reply(transcript_path):
    if not transcript_path:
        return ""
    lines = pathlib.Path(transcript_path).read_text(encoding="utf-8").splitlines()
    for line in reversed(lines):
        row = json.loads(line)
        if row.get("type") != "assistant":
            continue
        blocks = row.get("message", {}).get("content", [])
        text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        if text.strip():
            return text
    return ""


def entry(d, now):
    sid = (d.get("session_id") or "")[:8]
    event = d.get("hook_event_name")
    stamp = f"{now:%H:%M} [{sid}]"
    if event == "UserPromptSubmit":
        return f"\n## {stamp} 요청\n\n{safe((d.get('prompt') or '').strip())}\n\n"
    if event == "PostToolUse":
        tool_input = d.get("tool_input") or {}
        if tool_input.get("file_path"):
            return f"- {stamp} 바뀐 파일: {tool_input['file_path']}\n"
        if tool_input.get("command"):
            command = " ".join(tool_input["command"].split())[:200]
            return f"- {stamp} 실행: {safe(command)}\n"
    if event == "Stop":
        reply = d.get("last_assistant_message") or last_reply(d.get("transcript_path"))
        if reply.strip():
            return f"\n### {stamp} 응답\n\n{safe(reply.strip())[:1500]}\n"
    return ""


def main():
    now = datetime.datetime.now()
    d = json.load(sys.stdin)
    text = entry(d, now)
    if d.get("hook_event_name") == "UserPromptSubmit":
        notes = [] if AUTHOR.exists() else [ASK_AUTHOR]
        dates = pending_dates(f"{now:%Y-%m-%d}")
        if dates:
            notes.append(PENDING.format(dates=", ".join(dates)))
        if notes:
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit", "additionalContext": "\n".join(notes),
            }}, ensure_ascii=False))
    if text:
        RAW.mkdir(parents=True, exist_ok=True)
        with open(RAW / f"{now:%Y-%m-%d}.md", "a", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 기록 실패가 작업을 막으면 안 된다
        print(f"record.py: {e}", file=sys.stderr)
