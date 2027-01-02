# 사용성 테스트와 설문 페이지

참여자가 주소 하나로 과업을 하고 설문에 답하는 페이지예요.
문항은 `questions/questions.json`에만 있어서, 문항을 바꿀 때 코드는 고치지 않아요.

## 폴더

| 폴더 | 역할 |
| --- | --- |
| `questions/` | 문항 파일 |
| `survey-web/` | 문항 파일을 읽어 그리는 페이지 |

## 문항 바꾸기

`questions/questions.json`의 `pages` 안에 쪽과 문항을 적어요.
문항마다 `id`, `type`, `label`, `required`를 쓰고, `id`는 겹치지 않게 해요.

| `type` | 화면 | 더 필요한 값 |
| --- | --- | --- |
| `single` | 하나 고르기 | `options` |
| `multi` | 여러 개 고르기 | `options` |
| `scale` | 1점부터 5점까지 고르기 | 없음 |
| `text` | 짧은 글 | `hint`는 선택 |
| `task` | 과업. 시작과 끝 사이의 시간을 초로 기록 | 없음 |

- `prototypeUrl`에 주소를 넣으면 과업의 시작하기를 누를 때 새 창으로 열려요.
- 문항을 바꾸면 `version`도 바꿔요.
- `version`은 응답마다 함께 저장돼요.
- 지금 들어 있는 문항은 임시예요.

## 실행과 확인

```bash
cd survey
python3 -m http.server 8765
```

브라우저에서 `http://localhost:8765/survey-web/`을 열어요.
페이지가 `../questions/questions.json`을 읽기 때문에 `survey` 폴더에서 실행해야 해요.

```bash
node --test "survey/survey-web/*.test.js"
```

저장소 최상위에서 실행해요.
Node 22.7 이상이 필요해요.

## 아직 안 되는 것

제출하면 저장하지 못했다는 안내가 나와요.
응답 저장은 이슈 #32에서 연결해요.
