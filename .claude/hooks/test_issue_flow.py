"""python3 .claude/hooks/test_issue_flow.py"""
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

print("ok")
