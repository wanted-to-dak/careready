#!/usr/bin/env python3
"""요청, 실행, 응답 원문을 not on git/submission/raw/날짜.md에 쌓는다. 원문은 git에 올리지 않는다."""
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "not on git" / "submission" / "raw"
AUTHOR = ROOT / "not on git" / "submission" / "author.txt"
ASK_AUTHOR = (
    "위임 로그와 프롬프트 기록의 작성자가 아직 정해지지 않았다. 다른 일을 하기 전에 사용자에게 "
    "한가영, 이영섭, 신선이 중 누구인지 묻고, 답한 이름만 "
    f"{AUTHOR} 파일에 저장하라."
)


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
        return f"\n## {stamp} 요청\n\n{(d.get('prompt') or '').strip()}\n\n"
    if event == "PostToolUse":
        tool_input = d.get("tool_input") or {}
        if tool_input.get("file_path"):
            return f"- {stamp} 바뀐 파일: {tool_input['file_path']}\n"
        if tool_input.get("command"):
            command = " ".join(tool_input["command"].split())[:200]
            return f"- {stamp} 실행: {command}\n"
    if event == "Stop":
        reply = d.get("last_assistant_message") or last_reply(d.get("transcript_path"))
        if reply.strip():
            return f"\n### {stamp} 응답\n\n{reply.strip()[:1500]}\n"
    return ""


def main():
    now = datetime.datetime.now()
    d = json.load(sys.stdin)
    text = entry(d, now)
    if d.get("hook_event_name") == "UserPromptSubmit" and not AUTHOR.exists():
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit", "additionalContext": ASK_AUTHOR,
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
