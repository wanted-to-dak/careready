"""python3 .claude/hooks/test_issue_flow.py"""
import argparse
import json
import pathlib
import tempfile

import issue_flow as f

PLAN = "# 제목\n## 목표\nㄱ\n## 접근 방식\nㄴ\n## 범위\nㄷ\n## 위험 요소 / 확인할 것\nㄹ\n## 하위 작업\nㅁ\n"
assert f.missing(PLAN, f.PLAN_HEADINGS) == []
assert f.missing(PLAN.replace("## 범위", "범위"), f.PLAN_HEADINGS) == ["범위"]
assert f.missing("", f.PLAN_HEADINGS) == list(f.PLAN_HEADINGS)

DONE = "## 완료 조건\n- [x] 저장된다\n\n## 검증 방법\n- [X] 테스트\n\n## 작업 기록\n계획대로 진행\n"
assert f.unfinished(DONE) == []
assert f.unfinished(DONE.replace("\n", "\r\n")) == []  # GitHub 화면에서 고친 본문은 CRLF다
assert f.unfinished(DONE.replace("[x]", "[ ]")) == ["완료 조건 미확인: 저장된다"]
assert f.unfinished(DONE.replace("- [X] 테스트", "")) == ["검증 방법에 체크한 항목이 없음"]
for empty in ("", f.LOG_PLACEHOLDER, "<!-- 나중에 -->"):
    assert f.unfinished(DONE.replace("계획대로 진행", empty)) == ["작업 기록이 비어 있음"], empty
assert len(f.unfinished("")) == 3

assert f.issue_number("elvinleeys/feat/12-prescription-ocr") == 12
for branch in ("develop", "", "gayoung/feat/prescription-ocr", "gayoung/docs/log-2026-12-30", "gayoung/hotfix/12-login"):
    assert f.issue_number(branch) is None, branch

for path in ("src/app.ts", ".claude/settings.json", "docs.py"):
    assert f.needs_issue(f.ROOT / path), path
for path in ("PRD.md", "docs/a.png", "prompts/a.txt", "not on git/a.json", "../other/app.ts"):
    assert not f.needs_issue(f.ROOT / path), path

for command in ("gh pr create --fill", "git push && gh pr create", "url=$(gh pr create)", "GH_TOKEN=x gh pr create", "git push\n  gh pr create"):
    assert f.runs_pr(command, "create"), command
for command in ("grep 'gh pr create' git.md", 'echo "gh pr create"', "gh pr view", "gh pr created"):
    assert not f.runs_pr(command, "create"), command


def edit(branch):
    f.run = lambda *a, **k: branch
    return f.handle({"hook_event_name": "PreToolUse", "tool_name": "Edit",
                     "tool_input": {"file_path": str(f.ROOT / "src/new/app.ts")}})


assert edit("develop")["permissionDecision"] == "ask"
assert edit("a/feat/3-x") is None

for command in ("python3 .claude/hooks/issue_flow.py announce 10 --body-file a.md",
                'python "C:/x/issue_flow.py" announce 10', "gh workflow run slack-announce.yml"):
    out = f.handle({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})
    assert out["permissionDecision"] == "ask", command
assert not f.sends_slack("python3 .claude/hooks/issue_flow.py review 10")

TEXT = "*제목*\n\n*달라진 점*\n• \"가\" & <!channel>\n\n*적용 상태*\n나\n\n*요청 사항*\n없어요"
f.time.sleep = lambda s: None


def announce(text=TEXT, reason="COMPLETED", parent=None, sub="CLOSED", before=(), result="success"):
    """보낸 명령과 오류 문구를 돌려준다"""
    sent = []

    def row(i, status, conclusion, number=10):
        return {"databaseId": i, "displayTitle": f"Slack 알림 #{number}", "status": status,
                "conclusion": conclusion, "url": f"run/{i}"}

    def fake(*a, **k):
        if a[1] == "issue":
            return json.dumps({"stateReason": reason, "parent": parent,
                               "subIssues": {"nodes": [{"number": 11, "state": sub}]}})
        if a[1:3] == ("workflow", "run"):
            sent.append(a)
            return ""
        rows = [row(99, "completed", "success", 1)] + [row(i, *b) for i, b in enumerate(before)]
        return json.dumps(rows + ([row(50, "completed", result)] if sent and result else []))

    f.run = fake
    with tempfile.TemporaryDirectory() as folder:
        body = pathlib.Path(folder) / "body.md"
        body.write_text(text, encoding="utf-8")
        try:
            f.announce(argparse.Namespace(number=10, body_file=str(body)))
        except RuntimeError as e:
            return sent, str(e)
    return sent, ""


sent, error = announce()
assert len(sent) == 1 and not error and f"text={TEXT}" in sent[0] and "issue=10" in sent[0]
for given, expected in (
    ({"text": TEXT.replace("*요청 사항*", "")}, "요청 사항"),
    ({"reason": "NOT_PLANNED"}, "완료로 닫히지"),
    ({"reason": ""}, "완료로 닫히지"),
    ({"parent": {"number": 5}}, "하위 이슈입니다"),
    ({"sub": "OPEN"}, "#11"),
    ({"before": [("completed", "success")]}, "이미 보냈거나"),
    ({"before": [("in_progress", "")]}, "이미 보냈거나"),
):
    sent, error = announce(**given)
    assert not sent and expected in error, (given, error)
sent, error = announce(before=[("completed", "failure")])  # 실패한 전송은 다시 보낼 수 있다
assert len(sent) == 1 and not error
assert "실패" in announce(result="failure")[1]
assert "확인하지 못했습니다" in announce(result=None)[1]

print("ok")
