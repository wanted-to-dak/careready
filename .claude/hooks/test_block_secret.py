"""python3 .claude/hooks/test_block_secret.py"""
import json
import pathlib
import subprocess
import sys
import time

from block_secret import MASK, mask
from record import OMITTED, safe

# 가짜 키도 GitHub 비밀 값 검사에 걸릴 수 있어 실행할 때 이어 붙인다
R = "a1B2" * 9
PEM = "-----BEGIN RSA PRIVATE " + "KEY-----\nMIIabc\ndef==\n-----END RSA PRIVATE " + "KEY-----"
for before, secret, after in [
    ("이 키 ", "ghp_" + R, " 로 해줘"),
    ("키는", "github_pat_" + R, "입니다"),
    ("", "AKIA" + "ABCDEFGHIJ234567", ""),
    ("", "AIza" + R, ""),
    ("", "xoxb-" + "123456789012-abcdef", " 봇"),
    ("", "xapp-" + "1-A123-456-abcdef", ""),
    ("https://", "hooks.slack.com/services/" + "T000/B000/abcd1234", " 등록"),
    ("", "sk_live_" + R, ""),
    ("키는", "sk-ant-api03-" + R, "입니다"),
    ("", "sb_secret_" + R, ""),
    ("", "eyJhbGciOiJIUzI1NiJ9" + ".eyJyb2xlIjoiYW5vbiJ9.c2lnbmF0dXJl", " 만료됐어?"),
    ("postgres://app:", "pa55@word", "@db.example.com/care"),
    ("키\n", PEM, "\n끝"),
    ("OPENAI_API_KEY=", "abcd1234efgh", " 이 키로 연결이 안 돼"),
    ('{"client_secret": "', "abcd1234efgh", '"}'),
    ("password: ", "hunter2hunter", ""),
    ("비밀번호는 ", "abcd1234!", " 이야"),
    ("비밀번호: ", "12345678", ""),
    ("API 키: ", "Zx81abcdQQ", ""),
    ("토큰 ", "f1" * 20, " 로 확인"),
    ("", "a1" * 32, ""),
]:
    text = before + secret + after
    assert mask(text) == before + MASK + after, (mask(text), before, after)
    assert safe(text) == OMITTED, text  # 막는 것은 원문 기록에도 남지 않아야 한다

two = mask("A_TOKEN=" + "abcd1234efgh" + "\nB_TOKEN=" + "zzzz9999yyyy")
assert two == f"A_TOKEN={MASK}\nB_TOKEN={MASK}"

for plain in [
    "", "커밋하고 PR 올려줘",
    "bot-token과 app token은 각각 secrets and variable에 어떻게 등록하지?",
    "Name: SLACK_WEBHOOK_URL, client id와 secret id",
    "WORKER_SECRET= 은 비워 두면 거부한다", f"API_KEY={MASK} 로 가렸어요", "API_KEY=your-api-key-here",
    "<li key={item1.id}>", '<Card key="section-header-1" />', "const token = getToken(user1)",
    "apiKey: process.env.API_KEY_2,", 'const STORAGE_KEY = "todo-list-v1";', "model_key: claude-opus-5-6",
    "max_tokens: 100000000", "토큰 100000000개 사용", "비밀번호 재설정 화면 만들어줘", "token_url: https://a.com/oauth2",
    "postgres://user:password@localhost:5432/db", "http://localhost:3000/a@b", "커밋 " + "a1b2" * 10 + " 확인해줘",
]:
    assert mask(plain) == plain, (plain, mask(plain))


for part in ("a-", "a", "a.", "토큰 ", "a://", "a://b:", "비밀번호" + " " * 50, "const itemKey = props.items[index1];\n"):
    long = part * (100_000 // len(part))
    started = time.perf_counter()
    mask(long)
    assert time.perf_counter() - started < 3, part  # 훅 제한 시간은 10초다


def hook(prompt):
    script = pathlib.Path(__file__).with_name("block_secret.py")
    out = subprocess.run([sys.executable, "-X", "utf8", str(script)], input=json.dumps({"prompt": prompt}),
                         capture_output=True, encoding="utf-8", check=True)
    return out.stdout


assert hook("안녕") == ""
key = "ghp_" + R
out = hook(f"이 키 {key} 로 해줘")
assert key not in out
assert json.loads(out)["decision"] == "block" and f"이 키 {MASK} 로 해줘" in json.loads(out)["reason"]
assert json.loads(out)["hookSpecificOutput"]["suppressOriginalPrompt"] is True

print("ok")
