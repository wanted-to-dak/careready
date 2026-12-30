# Git 규칙

## 브랜치 구조

| 브랜치 | 용도 | 직접 커밋과 푸시 | 삭제 |
|---|---|---|---|
| main | 배포 브랜치. develop의 배포 PR과 hotfix의 긴급 수정 PR만 받는다 | 금지 | 금지 |
| develop | 개발 통합 브랜치이자 GitHub 기본 브랜치. 작업 브랜치의 PR이 모이는 곳 | 금지 | 금지 |
| 작업 브랜치 | 기능이나 수정 단위의 개인 작업. develop에서 만든다 | 허용 | PR 머지 후 삭제 |
| hotfix 브랜치 | 배포된 main의 긴급 수정. main에서 만든다 | 허용 | PR 머지 후 삭제 |

- main과 develop은 GitHub ruleset으로 삭제와 강제 푸시가 막혀 있고 PR로만 머지된다

## 올리면 안 되는 것

- API 키와 비밀번호는 코드에 넣지 않고 환경변수로 관리한다
- `.env`는 올리지 않고 `.env.example`만 올린다
- 실제 증상, 약 정보, 처방전은 올리지 않고 가상 자료만 쓴다
- `not on git/` 폴더와 `CLAUDE.local.md`는 각자 컴퓨터에만 둔다

## 최초 설정

팀원마다 한 번만 한다. 이슈 훅은 GitHub CLI와 Python으로 동작한다.

1. GitHub CLI(`gh`)를 설치한다. 터미널에서 이슈, PR, 프로젝트 보드를 다루는 프로그램이고 `git`과는 따로 설치한다
   - Windows: `winget install --id GitHub.cli`
   - Mac: `brew install gh`
   - 위 명령을 쓸 수 없으면 https://cli.github.com 에서 설치 파일을 받는다
   - 터미널을 새로 열고 `gh --version`으로 확인한다
2. Python 3을 설치한다. `python3 --version`으로 확인하고, `python3`이 없으면 `python --version`으로 확인한다
3. `gh auth login`을 실행하고 안내에 따라 브라우저에서 본인 GitHub 계정으로 로그인한다
4. `gh auth refresh -s project`로 프로젝트 보드 권한을 추가한다
5. `gh project item-list 1 --owner wanted-to-dak`이 오류 없이 끝나는지 확인한다. 이 명령은 읽기만 확인하므로, 나중에 상태를 옮길 때 권한 오류가 나면 보드 쓰기 권한을 팀에 요청한다
6. `CLAUDE.local.example.md`를 `CLAUDE.local.md`로 복사하고 브랜치 접두어를 자기 값으로 바꾼다

## 이슈

- Claude Code의 plan mode에서 계획을 승인하면 코드를 고치기 전에 부모 이슈 하나와 하위 이슈를 만든다. 양식과 자세한 순서는 `.claude/skills/plan-issues/SKILL.md`에 있다
- 이슈는 공개된다. 비밀 값, 개인정보, 실제 건강정보를 쓰지 않는다
- 기획서와 디자인 작업도 같은 흐름을 쓴다

| 보드 상태 | 뜻 | 옮기는 방법 |
|---|---|---|
| Backlog | 아직 계획하지 않은 일 | 직접 만든 이슈가 자동으로 들어간다 |
| Ready | 계획이 승인된 일 | `issue_flow.py create` |
| In progress | 진행 중인 일 | `issue_flow.py start` |
| In review | 병합이나 확인을 기다리는 일 | PR을 만들면 훅이 옮긴다. PR이 없으면 `issue_flow.py review` |
| Done | 끝난 일 | 이슈가 닫히면 자동으로 옮겨진다 |

- 하위 이슈는 한 사람이 한 번에 하나만 진행한다. 앞의 PR이 병합된 뒤 다음 하위 이슈를 시작한다
- 하위 이슈마다 브랜치 하나와 PR 하나를 만든다
- 완료 조건과 검증 방법을 모두 체크하고 작업 기록을 써야 PR을 만들 수 있다. 실제로 확인한 항목만 체크한다
- 계획이 바뀌면 이슈의 작업 기록에 이유를 남긴다
- 이슈 번호가 없는 브랜치에서 Claude가 코드를 고치려 하면 확인 창이 뜬다. 오타처럼 작은 수정이면 허용한다. `.md` 파일과 `docs/`, `prompts/`는 묻지 않는다
- 이 훅은 Claude Code로 작업할 때만 동작한다. 직접 작업할 때는 아래 명령을 쓰고 PR을 만든 뒤 `review`를 실행한다. `python3`이 없으면 `python`을 쓴다

```
python3 .claude/hooks/issue_flow.py create --title "제목" --body-file 파일
python3 .claude/hooks/issue_flow.py create --title "제목" --body-file 파일 --parent 부모번호
python3 .claude/hooks/issue_flow.py start 번호 유형 기능명
python3 .claude/hooks/issue_flow.py review 번호
```

- `start`는 최신 develop에서 브랜치까지 만든다. 저장소 파일이 바뀌지 않는 작업은 `start 번호`만 쓰고, 끝나면 `review 번호`를 실행한 뒤 담당자가 이슈를 닫는다

## 작업 브랜치

- 작업은 항상 최신 develop에서 새 작업 브랜치를 만들어 진행한다
- 브랜치 이름: `{접두어}/{유형}/{이슈번호}-{기능명}`. 예: `gayoung/feat/12-prescription-ocr`
  - 훅은 이 번호로 진행 중인 하위 이슈를 알아본다
  - 이슈가 없는 작업(긴급 수정, 위임 로그)은 번호를 빼고 `{접두어}/{유형}/{기능명}`으로 쓴다
  - 유형은 커밋 접두어와 같다: feat, fix, chore, docs, refactor, test
  - 긴급 수정 브랜치만 유형을 hotfix로 쓰고, 그 커밋 접두어는 fix로 쓴다
  - 기능명은 영어 소문자와 하이픈으로 쓴다
  - 접두어는 `CLAUDE.local.md`의 브랜치 접두어 값을 쓴다
  - 값이 없으면 `git config user.name`을 소문자로 바꾸고 공백을 하이픈으로 바꿔 쓴다
  - 접두어를 알 수 없으면 브랜치를 만들기 전에 사용자에게 물어본다
- PR이 머지되면 작업 브랜치는 GitHub에서 자동 삭제된다. 로컬 브랜치도 함께 정리한다
- main과 develop은 어떤 경우에도 삭제하지 않는다

## 배포

- develop에서 main으로 PR을 만든다. 제목: `release: YYYY-MM-DD`
- 머지 방식은 merge commit만 쓴다. squash와 rebase는 두 브랜치의 기록이 어긋나서 쓰지 않는다
- main ruleset이 merge commit만 허용한다
- develop은 ruleset으로 보호되어 머지 후에도 삭제되지 않는다

## 긴급 수정

- 배포된 main에 바로 고쳐야 할 문제가 있을 때만 쓴다. 일반 수정은 develop으로 보낸다
- 최신 main에서 `{접두어}/hotfix/{기능명}` 브랜치를 만든다
- hotfix 브랜치에서 main으로 PR을 만들고 merge commit으로 머지한다
- 머지되면 hotfix 브랜치는 자동 삭제된다. 이어서 main에서 develop으로 PR을 올려 develop에도 반영한다
- main은 기본 브랜치가 아니라 `Closes #번호`가 동작하지 않는다. 관련 이슈는 main에서 develop으로 가는 PR 설명에 적는다

## 커밋

- 커밋 메시지: 유형 접두어와 한국어 설명. 예: `feat: 처방전 사진에서 약 이름 추출 추가`
- 커밋 전에 그 코드의 검사와 테스트를 통과시킨다. 검사 명령은 코드 구조가 정해지면 이 자리에 적는다

## PR

- 작업 브랜치에서 develop으로 PR을 만든다
- 리뷰 승인 없이 팀원 누구나 머지할 수 있다. 리뷰가 필요하면 PR에서 요청한다
- PR 설명에 변경 내용, 변경 이유, 확인 방법을 적는다. 양식은 `.github/pull_request_template.md`에 있다
- 관련 이슈는 PR 설명에 `Closes #번호`로 연결한다. develop에 머지되면 이슈가 닫힌다
  - 부모 이슈의 마지막 하위 이슈면 `Closes #부모번호`도 적는다
  - 이슈가 없는 PR(배포, 긴급 수정, 위임 로그)은 관련 이슈에 `없음`이라고 적는다. 이슈 번호가 없는 브랜치는 훅이 검사하지 않는다
  - 이슈 번호를 모르면 `gh issue list --assignee @me`로 확인한다
  - `gh pr create --body`로 만들면 양식이 적용되지 않으니 위 항목을 직접 넣는다
- 테이블 구조 변경은 migration, `db.md`, 그 테이블을 쓰는 코드를 같은 PR에 담는다
- `CLAUDE.md`, `PRD.md`, `db.md`, `git.md`와 `docs/` 수정은 팀 합의 후 PR로 반영한다

## 팀원별 기록 파일

- 위임 로그는 `docs/위임로그/본인이름.md`에, 프롬프트 변경 기록은 `prompts/본인이름.md`에 적는다
- 본인 이름의 파일은 팀 합의 없이 본인이 PR을 만들어 바로 머지한다
- 다른 팀원의 파일은 고치지 않는다
- 팀이 함께 맡긴 일은 `docs/위임로그/팀.md`에 적고, 이 파일은 팀 합의 후 고친다
