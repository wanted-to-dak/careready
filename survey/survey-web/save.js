// 응답을 저장하는 곳. 화면은 이 함수만 부르고, 어디에 저장하는지는 모른다.
// shortcut: 저장소가 아직 연결되지 않았다. 이슈 #32에서 Supabase 저장으로 바꾼다.
export async function save(response) {
  throw new Error('저장소가 연결되지 않았어요')
}
