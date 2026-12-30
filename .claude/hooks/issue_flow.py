#!/usr/bin/env python3
"""계획 승인부터 PR까지 이슈와 프로젝트 보드 상태를 맞춘다.

인자 없이 실행하면 훅 입력을 처리하고, 인자가 있으면 명령으로 동작한다.
  issue_flow.py create --title 제목 --body-file 파일 [--parent 번호]
  issue_flow.py start 번호 [유형 기능명]
  issue_flow.py review 번호
  issue_flow.py announce 부모번호 --body-file 파일
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
OWNER, PROJECT, PROJECT_TITLE = "wanted-to-dak", "1", "TODAK-CARE-READY"
TYPES = ("feat", "fix", "chore", "docs", "refactor", "test")
PLAN_HEADINGS = ("목표", "접근 방식", "범위", "위험 요소", "하위 작업")
PARENT_HEADINGS = ("목표", "접근 방식", "범위", "위험 요소")
SUB_HEADINGS = ("할 일", "변경 예상 파일", "완료 조건", "검증 방법", "작업 기록")
ANNOUNCE_HEADINGS = ("달라진 점", "적용 상태", "요청 사항")
ANNOUNCE_WORKFLOW = "slack-announce.yml"
LOG_PLACEHOLDER = "계획과 달라진 점과 그 이유 (작업 후 작성)"
AFTER_APPROVAL = (
    "계획이 승인됐다. 코드를 수정하기 전에 plan-issues 스킬을 불러와 부모 이슈와 하위 이슈를 "
    "만들고, 첫 하위 이슈 하나만 시작하라."
)


def run(*args, cwd=ROOT):
    out = subprocess.run(args, capture_output=True, encoding="utf-8", cwd=cwd, timeout=25)
    if out.returncode:
        hint = "\ngh auth refresh -s project 를 실행해 권한을 추가하세요." if "scope" in out.stderr else ""
        raise RuntimeError(out.stderr.strip() + hint)
    return out.stdout.strip()


# 본문 검사

def sections(text):
    parts = re.split(r"^#{1,6}[ \t]+(.+)$", re.sub(r"<!--.*?-->", "", text, flags=re.S), flags=re.M)
    return {h.strip(): body.strip() for h, body in zip(parts[1::2], parts[2::2])}


def missing(text, headings):
    found = sections(text)
    return [h for h in headings if not any(h in f for f in found)]


def unfinished(body):
    found = sections(body)
    problems = []
    for name in ("완료 조건", "검증 방법"):
        text = found.get(name, "")
        left = re.findall(r"^\s*[-*] \[ \] *(.*)$", text, re.M)
        if left:
            problems += [f"{name} 미확인: {item}" for item in left]
        elif not re.search(r"^\s*[-*] \[[xX]\]", text, re.M):
            problems.append(f"{name}에 체크한 항목이 없음")
    if found.get("작업 기록", "") in ("", LOG_PLACEHOLDER):
        problems.append("작업 기록이 비어 있음")
    return problems


# 브랜치와 경로

def issue_number(branch):
    m = re.fullmatch(rf"[^/]+/(?:{'|'.join(TYPES)})/(\d+)-.+", branch)
    return int(m[1]) if m else None


def current_issue(folder):
    folder = pathlib.Path(folder)
    while not folder.exists():
        folder = folder.parent
    return issue_number(run("git", "branch", "--show-current", cwd=folder))


def needs_issue(path):
    try:
        rel = pathlib.Path(path).resolve().relative_to(ROOT)
    except ValueError:
        return False
    return rel.suffix.lower() != ".md" and rel.parts[0] not in ("docs", "prompts", "not on git")


def branch_prefix():
    local = ROOT / "CLAUDE.local.md"
    m = re.search(r"브랜치 접두어:\s*(\S+)", local.read_text(encoding="utf-8")) if local.exists() else None
    return m[1] if m else re.sub(r"\s+", "-", run("git", "config", "user.name").lower())


# GitHub

def issue(number):
    return json.loads(run("gh", "issue", "view", str(number), "--json", "number,url,body,state,projectItems"))


def status(item):
    for p in item["projectItems"]:
        if p["title"] == PROJECT_TITLE:
            return (p.get("status") or {}).get("name")
    return None


def set_status(url, name):
    run("gh", "project", "item-add", PROJECT, "--owner", OWNER, "--url", url)
    run("gh", "project", "item-edit", PROJECT, "--owner", OWNER, "--url", url, "--field", "Status", "--value", name)


# 명령

def create(args):
    body = pathlib.Path(args.body_file).read_text(encoding="utf-8")
    lacking = missing(body, SUB_HEADINGS if args.parent else PARENT_HEADINGS)
    if lacking:
        raise RuntimeError("이슈 본문에 빠진 항목: " + ", ".join(lacking))
    parent = ["--parent", str(args.parent)] if args.parent else []
    url = run("gh", "issue", "create", "--assignee", "@me", "--title", args.title,
              "--body-file", str(pathlib.Path(args.body_file).resolve()), *parent)
    print(url, flush=True)  # 뒤에서 실패해도 같은 이슈를 또 만들지 않게 먼저 알린다
    # 보드 워크플로가 새 이슈를 Backlog로 옮긴 뒤에 바꿔야 Ready가 덮이지 않는다
    for _ in range(8):
        if status(issue(url)):
            break
        time.sleep(2)
    set_status(url, "Ready")


def start(args):
    if args.type and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.name or ""):
        raise RuntimeError("기능명은 영어 소문자, 숫자, 하이픈으로 적으세요.")
    mine = json.loads(run("gh", "issue", "list", "--assignee", "@me", "--state", "open", "--limit", "200",
                          "--json", "number,url,parent,projectItems"))
    subs = {i["number"]: i for i in mine if i["parent"]}
    if args.number not in subs:
        raise RuntimeError(f"#{args.number}은 본인이 담당하는 열린 하위 이슈가 아닙니다.")
    busy = [f"#{n} {status(i)}" for n, i in subs.items()
            if n != args.number and status(i) in ("In progress", "In review")]
    if busy:
        raise RuntimeError("먼저 끝내거나 병합할 하위 이슈가 있습니다: " + ", ".join(busy))
    if args.type:
        branch = f"{branch_prefix()}/{args.type}/{args.number}-{args.name}"
        run("git", "fetch", "origin", "develop")
        run("git", "switch", "--no-track", "-c", branch, "origin/develop")
        print(branch)
    set_status(subs[args.number]["url"], "In progress")
    set_status(subs[args.number]["parent"]["url"], "In progress")


def review(args):
    item = issue(args.number)
    problems = unfinished(item["body"])
    if problems:
        raise RuntimeError("\n".join(problems))
    set_status(item["url"], "In review")


def announce_runs(number):
    runs = json.loads(run("gh", "run", "list", "--workflow", ANNOUNCE_WORKFLOW, "--limit", "200",
                          "--json", "databaseId,displayTitle,status,conclusion,url"))
    return [r for r in runs if r["displayTitle"] == f"Slack 알림 #{number}"]


def announce(args):
    text = pathlib.Path(args.body_file).read_text(encoding="utf-8").strip()
    lacking = [h for h in ANNOUNCE_HEADINGS if f"*{h}*" not in text]
    if lacking:
        raise RuntimeError("알림 본문에 빠진 항목: " + ", ".join(lacking))
    item = json.loads(run("gh", "issue", "view", str(args.number), "--json", "stateReason,parent,subIssues"))
    if item["parent"]:
        raise RuntimeError(f"#{args.number}은 하위 이슈입니다. 부모 이슈가 끝났을 때 한 번만 보냅니다.")
    if item["stateReason"] != "COMPLETED":
        raise RuntimeError(f"#{args.number}이 아직 완료로 닫히지 않았습니다.")
    still_open = [f"#{i['number']}" for i in item["subIssues"]["nodes"] if i["state"] != "CLOSED"]
    if still_open:
        raise RuntimeError("아직 열린 하위 이슈가 있습니다: " + ", ".join(still_open))
    before = announce_runs(args.number)
    for r in before:
        if r["status"] != "completed" or r["conclusion"] == "success":
            raise RuntimeError(f"이미 보냈거나 보내는 중입니다: {r['url']}")
    run("gh", "workflow", "run", ANNOUNCE_WORKFLOW, "--ref", "develop",
        "-f", f"issue={args.number}", "-f", f"text={text}")
    known = {r["databaseId"] for r in before}
    for _ in range(20):
        time.sleep(3)
        for r in announce_runs(args.number):
            if r["databaseId"] not in known and r["status"] == "completed":
                if r["conclusion"] != "success":
                    raise RuntimeError(f"Slack 전송에 실패했습니다: {r['url']}")
                print(f"Slack에 보냈습니다: {r['url']}")
                return
    raise RuntimeError("전송 결과를 확인하지 못했습니다. 다시 보내기 전에 GitHub Actions 화면과 Slack 채널을 확인하세요.")


# 훅

def decide(decision, reason):
    return {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason}


def tell(text):
    return {"hookEventName": "PostToolUse", "additionalContext": text}


def runs_pr(command, action):
    # 따옴표 안에 적힌 글이 아니라 명령 자리에 있는 것만 잡는다
    return re.search(rf"(?:^|[;&|(=\n])\s*(?:\w+=\S*\s+)*gh\s+pr\s+(?:{action})\b", command)


def sends_slack(command):
    return re.search(r"issue_flow\.py[\"']?\s+announce\b|\bgh\s+workflow\s+run\b", command)


def before_pr(cwd):
    # shortcut: 명령 실행 전의 현재 브랜치만 본다. 한 명령에서 브랜치를 바꾸거나 --head를 쓰면 놓친다
    number = current_issue(cwd)
    problems = unfinished(issue(number)["body"]) if number else []
    if problems:
        return decide("deny", f"이슈 #{number}이 아직 끝나지 않았습니다. 실제로 확인한 뒤 이슈 본문을 고치세요.\n"
                      + "\n".join(problems))


def after_pr(cwd):
    number = current_issue(cwd)
    if not number:
        return None
    pr = json.loads(run("gh", "pr", "view", "--json", "body,baseRefName,state", cwd=cwd))
    if pr["state"] != "OPEN":
        return None
    if pr["baseRefName"] != "develop" or not re.search(rf"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):? #{number}\b", pr["body"], re.I):
        return tell(f"PR이 이슈 #{number}을 닫도록 연결되지 않아 In review로 옮기지 않았다. "
                    f"PR 대상이 develop인지 확인하고 gh pr edit으로 본문에 Closes #{number}을 넣어라.")
    set_status(issue(number)["url"], "In review")
    return tell(f"이슈 #{number}을 In review로 옮겼다. 병합은 사용자가 한다. 병합 전에는 다음 하위 이슈를 시작하지 않는다.")


def handle(d):
    pre, tool, given = d["hook_event_name"] == "PreToolUse", d["tool_name"], d.get("tool_input") or {}
    if tool == "ExitPlanMode":
        if not pre:
            return tell(AFTER_APPROVAL)
        plan = given.get("plan")
        if not plan and given.get("planFilePath"):
            plan = pathlib.Path(given["planFilePath"]).read_text(encoding="utf-8")
        lacking = missing(plan or "", PLAN_HEADINGS)
        if lacking:
            return decide("deny", "계획에 빠진 제목: " + ", ".join(lacking)
                          + ". 정보가 부족하면 추측하지 말고 AskUserQuestion으로 물은 뒤 채워라.")
    elif tool in ("Write", "Edit", "NotebookEdit"):
        # shortcut: sed 같은 셸 명령으로 고치는 파일은 보지 않는다. 우회가 잦아지면 커밋 검사를 추가한다
        path = given.get("file_path") or given.get("notebook_path") or ""
        if path and needs_issue(path) and not current_issue(pathlib.Path(path).parent):
            return decide("ask", "진행 중인 하위 이슈 브랜치가 아닙니다. 이슈 없이 이 파일을 수정할까요?")
    else:
        command = given.get("command", "")
        if pre and sends_slack(command):
            return decide("ask", "Slack 채널에 알림을 보냅니다. 승인한 초안과 같은 내용인가요?")
        if pre and runs_pr(command, "create"):
            return before_pr(d["cwd"])
        if not pre and runs_pr(command, "create|edit"):
            return after_pr(d["cwd"])


def hook():
    d = json.load(sys.stdin)
    try:
        out = handle(d)
    except Exception as e:  # 확인하지 못했을 때 조용히 통과시키지 않는다
        text = f"이슈 상태를 확인하지 못했습니다: {e}"
        out = decide("ask", text) if d.get("hook_event_name") == "PreToolUse" else tell(text)
    if out:
        print(json.dumps({"hookSpecificOutput": out}, ensure_ascii=False))


def cli():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True)
    c = commands.add_parser("create")
    c.add_argument("--title", required=True)
    c.add_argument("--body-file", required=True)
    c.add_argument("--parent", type=int)
    c.set_defaults(func=create)
    s = commands.add_parser("start")
    s.add_argument("number", type=int)
    s.add_argument("type", nargs="?", choices=TYPES)
    s.add_argument("name", nargs="?")
    s.set_defaults(func=start)
    r = commands.add_parser("review")
    r.add_argument("number", type=int)
    r.set_defaults(func=review)
    a = commands.add_parser("announce")
    a.add_argument("number", type=int)
    a.add_argument("--body-file", required=True)
    a.set_defaults(func=announce)
    args = parser.parse_args()
    try:
        args.func(args)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    cli() if len(sys.argv) > 1 else hook()
