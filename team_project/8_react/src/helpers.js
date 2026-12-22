// 화면에 보여줄 숫자를 계산하는 작은 함수 모음 (모두 0~100 점수)
//  - 여유도   : 100 - 집중률 평균   (집중률이 낮을수록 한적 → 여유도 높음)
//  - 적합도   : 검색 + 실시간 보정 점수(final_score)를 1위 = 100 으로 맞춘 값
//  - 화제성   : 빅카인즈 기사 수를 결과 중 가장 많은 곳 = 100 으로 맞춘 값

// 집중률 평균 (없으면 null)
export function avgCrowd(rt) {
  if (!rt || !rt.found) return null
  const list = rt.days.map((d) => d.concentration).filter((c) => c != null)
  if (list.length === 0) return null
  return Math.round(list.reduce((a, b) => a + b, 0) / list.length)
}

// 집중률 → '여유' / '보통' / '붐빔'
export function crowdStatus(crowd) {
  if (crowd == null) return { label: '정보 없음', tone: 'gray' }
  if (crowd >= 80) return { label: '붐빔', tone: 'warn' }
  if (crowd >= 60) return { label: '보통', tone: 'mid' }
  return { label: '여유', tone: 'calm' }
}

// 검색 결과 + JSON 파일 3개를 합쳐서 화면용 목록을 만듦
// 한 곳의 모양: { rank, name, region, source, info, monthly, news, crowd, calm, fit, buzz, status }
export function makePlaces(sources, spots, monthly, news) {
  const finals = sources.map((s) => (s.rt && s.rt.final_score != null ? s.rt.final_score : s.score))
  const maxFinal = Math.max(...finals, 0.0001)
  const counts = sources.map((s) => (news && news[s.spot] ? news[s.spot].total : 0))
  const maxCount = Math.max(...counts, 1)

  return sources.map((s, i) => {
    const crowd = avgCrowd(s.rt)
    return {
      rank: i + 1,
      name: s.spot,
      region: s.region,
      source: s,
      info: (spots && spots[s.spot]) || null,
      monthly: (monthly && monthly[s.spot]) || null,
      news: (news && news[s.spot]) || null,
      crowd: crowd,
      calm: crowd == null ? null : 100 - crowd,
      fit: Math.max(0, Math.round((finals[i] / maxFinal) * 100)),
      buzz: news ? Math.round((counts[i] / maxCount) * 100) : null,
      status: crowdStatus(crowd),
    }
  })
}

// 위쪽 버튼(전체 / 한적한 곳 / 축제 / 실내)에 따라 순서 바꾸기 (원래 순위 번호는 그대로)
export function sortPlaces(places, filter) {
  const list = [...places]
  if (filter === 'quiet') list.sort((a, b) => (b.calm == null ? -1 : b.calm) - (a.calm == null ? -1 : a.calm))
  if (filter === 'festival') list.sort((a, b) => festivalCount(b) - festivalCount(a))
  if (filter === 'indoor') list.sort((a, b) => isIndoor(b) - isIndoor(a))
  return list
}

export function festivalCount(p) {
  return p.source.rt && p.source.rt.festivals ? p.source.rt.festivals.length : 0
}

export function isIndoor(p) {
  return p.info && p.info.indoor ? 1 : 0
}

// AI 답변의 앞 두 줄(목록이 아닌 문장)을 '브리핑'으로 씀 (** 같은 기호는 지우고, 너무 길면 자름)
export function briefing(text) {
  const lines = text
    .split('\n')
    .map((l) => l.replace(/\*\*/g, '').replace(/^[#\-*•\s]+/, '').trim())
    .filter((l) => l !== '' && !/^\d+[.)]/.test(l)) // '1. 서울숲' 같은 목록 줄은 빼고
    .filter((l) => !/^\[?(적용 필터|조회 ?시각)/.test(l)) // '적용 필터', '조회시각' 줄도 빼고
  const short = lines.slice(0, 2).join(' ')
  return short.length > 160 ? short.slice(0, 160) + '…' : short
}

// 숫자에 쉼표 (12345 → '12,345')
export function comma(n) {
  return Number(n).toLocaleString('ko-KR')
}

// 하루치 기온 글 ({tmin, tmax} → '-3℃ ~ 4℃', 없으면 '')
export function tempText(day) {
  return day && day.tmin != null ? day.tmin + '℃ ~ ' + day.tmax + '℃' : ''
}

// 검색한 날짜 중 집중률이 가장 낮은 날 (비교할 날이 2일보다 적으면 null)
export function bestDay(rt) {
  if (!rt || !rt.found) return null
  const list = rt.days.filter((d) => d.concentration != null)
  if (list.length < 2) return null
  return list.reduce((a, b) => (b.concentration < a.concentration ? b : a))
}
