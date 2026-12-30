"""python3 .claude/hooks/test_record.py"""
from record import OMITTED, safe

for secret in [
    "WORKER_SECRET=" + "a1" * 32 + " 앞서 보내 드린 값",
    "QDRANT_API_KEY: abcd1234efgh5678",
    "키는 sk-proj-abcdefghijklmnop1234 입니다",
    "eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoiYW5vbiJ9.sig",
    "토큰 " + "f" * 40 + " 로 확인",
]:
    assert safe(secret) == OMITTED, secret

for plain in [
    "커밋하고 PR 올려줘",
    "WORKER_SECRET까지 넣고 main으로 재배포했습니다.",
    "WORKER_SECRET= 은 비워 두면 거부한다",
    "QDRANT_URL, QDRANT_API_KEY, EMBEDDING_API_KEY를 넣어 주세요",
    "WORKER_SECRET=**** 로 가렸어요",
    "커밋 4313c60 확인해줘",
]:
    assert safe(plain) == plain, plain

print("ok")
