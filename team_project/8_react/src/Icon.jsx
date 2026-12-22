// 작은 선 아이콘 모음.  쓰는 법: <Icon name="map" />
// 글자색을 그대로 따라가고, 크기는 size 로 바꿉니다.
const PATHS = {
  sun: 'M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z',
  cloud: 'M3 15a4 4 0 004 4h9a5 5 0 10-.1-9.999 5.002 5.002 0 10-9.78 2.096A4.001 4.001 0 003 15z',
  rain: 'M4 13a4 4 0 004 3h8a4.5 4.5 0 10-.1-8.999 5 5 0 10-9.78 2.096A4 4 0 004 13zM8 19l-1 2m6-2l-1 2m6-2l-1 2',
  search: 'M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z',
  map: 'M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7',
  chart: 'M4 4v16h16M8 14l3-3 3 3 5-6',
  down: 'M19 9l-7 7-7-7',
  up: 'M5 15l7-7 7 7',
  left: 'M15 19l-7-7 7-7',
  right: 'M9 5l7 7-7 7',
  copy: 'M8 8V6a2 2 0 012-2h8a2 2 0 012 2v8a2 2 0 01-2 2h-2M6 8h8a2 2 0 012 2v8a2 2 0 01-2 2H6a2 2 0 01-2-2v-8a2 2 0 012-2z',
}

export default function Icon({ name, size = 18 }) {
  return (
    <svg className={'icon icon-' + name} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  )
}

// 날씨 글('맑음', '구름많음', '비' …) → 아이콘 이름
export function weatherIcon(weather) {
  if (/비|눈|소나기/.test(weather || '')) return 'rain'
  if (/맑/.test(weather || '')) return 'sun'
  return 'cloud'
}
