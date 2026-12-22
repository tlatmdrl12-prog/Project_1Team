// 왼쪽 목록: 관광지 카드 (사진 · 순위 · 이름 · 적합도 · 집중률 · 날씨 · 태그 1개)
// 누르면 가운데 지도·표와 오른쪽 상세가 함께 바뀝니다.
import { tempText } from './helpers.js'

// 카드 맨 아래 태그 1개 고르기: 붐빔 주의 > 가까운 축제 > 없음
function pickTag(rt) {
  if (!rt || !rt.found) return null
  if (rt.badges.length > 0) return { text: rt.badges[0], tone: 'warn' }
  if (rt.festivals.length > 0) return { text: rt.festivals[0].title + ' ' + rt.festivals[0].distance_km + 'km', tone: 'calm' }
  return null
}

export default function SpotList({ places, selectedName, onSelect }) {
  return (
    <div className="spot-list">
      {places.map((p) => {
        const photo = p.info && p.info.photos.length > 0 ? p.info.photos[0] : null
        const rt = p.source.rt && p.source.rt.found ? p.source.rt : null
        const day = rt ? rt.days[0] : null
        const tag = pickTag(rt)
        return (
          <button
            key={p.name}
            className={'spot-item ' + p.status.tone + (p.name === selectedName ? ' on' : '')}
            onClick={() => onSelect(p.name)}
          >
            <div className="spot-thumb">
              {photo ? <img src={photo} alt={p.name} loading="lazy" /> : <span>{p.name.slice(0, 2)}</span>}
              <span className="rank">{p.rank}</span>
            </div>
            <div className="spot-text">
              <div className="spot-title">
                <h3>{p.name}</h3>
                <span className="fit" title={rt ? '검색 ' + rt.base_score + ' + 실시간 보정 ' + rt.delta + ' = ' + rt.final_score : ''}>
                  적합도 {p.fit}
                </span>
              </div>
              <p className="sub">{p.region} · {p.info && p.info.indoor ? '실내' : '실외'}</p>
              <div className="chips">
                <span className="chip"><i className={'dot ' + p.status.tone} />{p.status.label}{p.crowd != null && ' ' + p.crowd}</span>
                {day && day.weather && <span className="chip">{day.weather} {tempText(day)}</span>}
              </div>
              {tag && <span className={'tag ' + tag.tone}>{tag.text}</span>}
            </div>
          </button>
        )
      })}
    </div>
  )
}
