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

## 작업 브랜치

- 작업은 항상 최신 develop에서 새 작업 브랜치를 만들어 진행한다
- 브랜치 이름: `{접두어}/{유형}/{기능명}`. 예: `gayoung/feat/prescription-ocr`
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
  - 이슈 번호를 모르면 `gh issue list --assignee @me`로 확인한다
  - `gh pr create --body`로 만들면 양식이 적용되지 않으니 위 항목을 직접 넣는다
- 테이블 구조 변경은 migration, `db.md`, 그 테이블을 쓰는 코드를 같은 PR에 담는다
- `CLAUDE.md`, `PRD.md`, `db.md`, `git.md`와 `docs/` 수정은 팀 합의 후 PR로 반영한다

## 팀원별 기록 파일

- 위임 로그는 `docs/위임로그/본인이름.md`에, 프롬프트 변경 기록은 `prompts/본인이름.md`에 적는다
- 본인 이름의 파일은 팀 합의 없이 본인이 PR을 만들어 바로 머지한다
- 다른 팀원의 파일은 고치지 않는다
- 팀이 함께 맡긴 일은 `docs/위임로그/팀.md`에 적고, 이 파일은 팀 합의 후 고친다
