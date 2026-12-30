#!/usr/bin/env python3
"""비밀 값이 든 입력을 Claude에게 보내기 전에 막고, 가린 글을 보여 준다."""
import json
import re
import sys

from record import HEX, KNOWN_PATTERNS, NAMED_PATTERNS

MASK = "[비밀 값]"
NOTICE = (
    "비밀 값으로 보이는 내용이 있어 보내지 않았어요. 아래 글을 복사해 다시 보내세요.\n"
    "실제 키라면 이미 노출됐을 수 있으니 폐기하고 새로 발급하는 것이 안전해요.\n\n"
)
CODE = re.compile(r"https?://|[{(\[<$]|[\w.]+\(|process\.env|import\.meta|os\.")
SLUG = re.compile(r"[a-z]+\d{0,2}([-_.][a-z]*\d{0,3})*")  # todo-list-v1처럼 단어를 이은 이름
PLACEHOLDER = re.compile(r"(your|my)?[-_]?(password|passwd|pass|pw)|[<\[{$*].*", re.I)


def looks_real(name, value):
    # 기록에서 빼는 것과 달리 막는 것은 작업을 멈추게 하므로, 코드와 일상 글은 통과시킨다
    word = re.match(r"[!-~]*", value)[0].rstrip(",;")
    if len(word) < 8 or not re.search(r"[\d!@#%^]", word) or CODE.match(word):
        return False
    if re.search(r"pass|secret|비밀|암호|패스", name, re.I):
        return True
    return name.lower() != "key" and not SLUG.fullmatch(word) and not re.fullmatch(r"[\d.,]+", word)


def secret_spans(text):
    for pattern in NAMED_PATTERNS:
        yield from (m.span("value") for m in pattern.finditer(text) if looks_real(m["name"], m["value"]))
    for pattern in KNOWN_PATTERNS:
        for m in pattern.finditer(text):
            if "value" not in pattern.groupindex:
                yield m.span()
            elif not PLACEHOLDER.fullmatch(m["value"]):
                yield m.span("value")
    # 40자는 커밋 해시와 구분할 수 없어 통과시킨다
    yield from (m.span() for m in HEX.finditer(text) if len(m[0]) != 40)


def mask(text):
    out, end = [], 0
    for start, stop in sorted(secret_spans(text)):
        if start >= end:
            out += [text[end:start], MASK]
        end = max(end, stop)
    return "".join(out) + text[end:]


def main():
    prompt = json.load(sys.stdin).get("prompt") or ""
    masked = mask(prompt)
    if masked != prompt:
        print(json.dumps({
            "decision": "block",
            "reason": NOTICE + masked,
            "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True},
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
