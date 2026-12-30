# CareReady

팀 To-dak의 CareReady 프로젝트 저장소예요.
내용은 정리한 뒤에 올려요.

## AI 사용 지도

Claude Code로 작업할 때 어느 시점에 무엇이 작동하고, 어디서 사람이 결정하는지 정리했어요.

![요청, 계획, 구현, 커밋과 PR, 마무리 단계마다 훅과 스킬과 사람이 하는 일을 나눈 지도. 자세한 내용은 아래 표에 있어요.](.github/assets/ai-usage-map.svg)

- **훅**은 정해진 시점에 자동으로 실행되는 검사 프로그램이에요. AI가 판단하지 않고 정해진 규칙대로 움직여요.
- **스킬**은 AI가 읽고 따르는 작업 순서예요. 사람이 요청하거나 훅이 알려 줄 때 시작해요.

### 훅

차단은 실행을 멈추는 것이고, 확인은 계속할지 사람에게 묻는 것이에요.

| 단계 | 작동 시점 | 하는 일 | 목적 | 파일 |
| --- | --- | --- | --- | --- |
| 요청 | 요청을 보낼 때 | **차단** 비밀키로 보이는 값이 있으면 보내지 않고, 그 부분을 가린 글을 보여 줘요 | 비밀키가 AI에게 전달되지 않게 해요 | [`block_secret.py`](.claude/hooks/block_secret.py) |
| 요청 | 요청을 보낼 때 | **기록** 요청 내용을 내 컴퓨터에 남겨요. **안내** 정리하지 않은 지난 기록이 있으면 AI에게 알려요 | 위임 로그를 쓸 근거를 모아요 | [`record.py`](.claude/hooks/record.py) |
| 계획 | 계획을 제출할 때 | **차단** 목표, 접근 방식, 범위, 위험 요소, 하위 작업 중 빠진 제목이 있으면 돌려보내요 | 필요한 내용을 갖춘 계획만 검토해요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |
| 계획 | 계획을 승인한 뒤 | **안내** 코드를 고치기 전에 이슈부터 만들라고 AI에게 알려요 | 승인한 계획을 이슈로 남겨요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |
| 구현 | 파일을 고치기 전 | **확인** 이슈 번호가 없는 브랜치면 수정할지 물어요. 문서는 묻지 않아요 | 이슈 없이 코드가 바뀌지 않게 해요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |
| 구현 | 명령 실행, 파일 수정, 응답이 끝난 뒤 | **기록** 실행한 명령, 바뀐 파일, 응답을 내 컴퓨터에 남겨요 | 위임 로그를 쓸 근거를 모아요 | [`record.py`](.claude/hooks/record.py) |
| 커밋과 PR | `git add`, 커밋, 푸시 전 | **차단** `.env` 파일이 들어 있으면 멈춰요. `.env.example`은 통과해요 | 비밀 값이 GitHub에 올라가지 않게 해요 | [`block-env.mjs`](.claude/hooks/block-env.mjs) |
| 커밋과 PR | 커밋, 푸시 전 | **확인** 위임 로그나 프롬프트 문서가 들어 있으면 올릴지 물어요 | 작성자가 확인한 문서만 올려요 | [`guard.py`](.claude/hooks/guard.py) |
| 커밋과 PR | PR을 만들기 전 | **차단** 이슈에 체크하지 않은 항목이 있거나 작업 기록이 비어 있으면 멈춰요 | 검증을 마친 작업만 PR로 올려요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |
| 커밋과 PR | PR을 만든 뒤 | **이동** 이슈의 보드 상태를 In review로 옮겨요 | 병합을 기다리는 일을 보드에서 볼 수 있어요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |
| 마무리 | `git pull`, `git fetch` 뒤 | **정리** GitHub에서 지워졌고 병합도 끝난 로컬 브랜치를 지워요. main과 develop은 지우지 않아요 | 끝난 브랜치가 쌓이지 않게 해요 | [`prune-merged-branches.mjs`](.claude/hooks/prune-merged-branches.mjs) |
| 마무리 | Slack 알림을 보내기 전 | **확인** 승인한 초안과 같은 내용인지 물어요 | 승인하지 않은 글이 나가지 않게 해요 | [`issue_flow.py`](.claude/hooks/issue_flow.py) |

### 스킬

| 스킬 | 단계 | AI가 하는 일 | 목적 | 사람이 정하는 것 |
| --- | --- | --- | --- | --- |
| [`plan-issues`](.claude/skills/plan-issues/SKILL.md) | 계획 | 승인된 계획을 부모 이슈와 하위 이슈로 나눠 등록해요 | 할 일과 범위를 팀이 함께 봐요 | 계획 승인 |
| [`plan-issues`](.claude/skills/plan-issues/SKILL.md) | 구현 | 하위 이슈를 하나씩 구현하고 검증한 뒤 작업 기록을 써요 | 작게 나눠 진행하고 바뀐 이유를 남겨요 | 화면과 결과 확인 |
| [`plan-issues`](.claude/skills/plan-issues/SKILL.md) | 커밋과 PR | 이슈와 연결된 PR을 만들고 병합을 요청해요 | 변경 내용과 확인 방법을 함께 전달해요 | 병합 |
| [`plan-issues`](.claude/skills/plan-issues/SKILL.md) | 마무리 | 부모 이슈가 끝나면 Slack 알림 초안을 쓰고, 승인받은 글만 보내요 | 달라진 점을 쉬운 말로 알려요 | 알림 내용과 전송 승인 |
| [`submit-docs`](.claude/skills/submit-docs/SKILL.md) | 요청 | 지난 기록이 남아 있거나 정리를 요청하면 위임 로그와 프롬프트 문서의 초안을 써요 | 원문 대신 정리한 내용만 제출해요 | 초안 확인, GitHub에 올릴지 |

### 알아 둘 점

- 훅과 스킬은 Claude Code로 작업할 때만 작동해요. 직접 작업할 때는 [`git.md`](git.md)의 순서를 따라요.
- 비밀키 검사는 알려진 형식과 이름을 기준으로 해서 모든 키를 찾지는 못해요. 키는 처음부터 입력하지 않는 것이 안전해요.
- 훅이나 스킬을 바꾸면 이 지도와 표도 함께 고쳐요. 그림은 [`ai-usage-map.svg`](.github/assets/ai-usage-map.svg)의 글자를 고치면 돼요.
