// Flask 서버와 통신하는 함수 모음
// (vite.config.js 의 proxy 덕분에 '/api/...' 만 적으면 Flask 로 전달됩니다)

// 1) 질문을 보내고 AI 답변 + 검색된 관광지 목록을 받아옵니다.
//    돌려받는 모양: { result: "답변 글", sources: [ { spot, region, score, content, rt }, ... ] }
//    rt = 실시간 카드 (날짜별 날씨·집중률, 미세먼지, 근처 축제, 점수 보정). 7_realtime/rag_realtime.py 가 만듦
export async function searchRag(question) {
  const res = await fetch('/api/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content: question }),
  })
  if (res.status === 500) {
    throw new Error('서버 오류가 났어요 (500). Flask 터미널에 429 가 보이면 AI 하루 사용량을 다 쓴 거예요.')
  }
  if (!res.ok) {
    throw new Error('서버 오류가 났어요 (' + res.status + ')')
  }
  return res.json()
}

// 2) 관광지 최근 뉴스 (네이버). '뉴스' 탭에서 버튼을 누를 때만 부름
//      돌려받는 모양: { enabled, spot, query, articles: [ { title, summary, link, date } ], message }
//      enabled=false 면 서버 .env 의 NEWS_REALTIME 이 꺼져 있는 것
export async function getNews(spot) {
  try {
    const res = await fetch('/api/realtime/news/' + encodeURIComponent(spot))
    if (!res.ok) return { enabled: true, articles: [], message: '서버 오류 (' + res.status + ')' }
    return await res.json()
  } catch (e) {
    return { enabled: true, articles: [], message: '서버에 연결하지 못했어요' }
  }
}

// 3) public 폴더의 JSON 파일을 읽어옵니다. 없으면 null.
//    getJson('/monthly.json') → { "관광지명": [1월..12월 붐빔 점수] }   (make_monthly_json.py 가 만듦)
//    getJson('/spots.json')   → { "관광지명": { lat, lon, address, photos, ... } } (make_spots_json.py 가 만듦)
//    getJson('/news.json')    → { "관광지명": { total, years: { "2020": 기사 수, ... } } } (make_news_json.py 가 만듦)
export async function getJson(path) {
  try {
    const res = await fetch(path)
    if (!res.ok) return null
    return await res.json()
  } catch (e) {
    return null
  }
}
