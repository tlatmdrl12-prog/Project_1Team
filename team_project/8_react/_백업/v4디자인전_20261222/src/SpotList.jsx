// 왼쪽 목록: 관광지 카드 (사진 · 순위 · 이름 · 여유 상태 · 적합도)
// 누르면 가운데 지도·표와 오른쪽 상세가 함께 바뀝니다.
export default function SpotList({ places, selectedName, onSelect }) {
  return (
    <div className="spot-list">
      {places.map((p) => {
        const photo = p.info && p.info.photos.length > 0 ? p.info.photos[0] : null
        const badges = p.source.rt && p.source.rt.badges ? p.source.rt.badges : []
        return (
          <button
            key={p.name}
            className={p.name === selectedName ? 'spot-item on' : 'spot-item'}
            onClick={() => onSelect(p.name)}
          >
            <div className="spot-thumb">
              {photo ? <img src={photo} alt={p.name} loading="lazy" /> : <span>{p.name.slice(0, 2)}</span>}
              <span className="rank">{p.rank}</span>
            </div>
            <div className="spot-text">
              <div className="spot-title">
                <h3>{p.name}</h3>
                <span className={'status ' + p.status.tone}>{p.status.label}</span>
              </div>
              <p className="sub">
                {p.region} · {p.info && p.info.indoor ? '실내' : '실외'}
                {p.crowd != null && ' · 집중률 ' + p.crowd}
              </p>
              <div className="fit-line">
                <span>적합도</span>
                <div className="meter"><div style={{ width: p.fit + '%' }} /></div>
                <b>{p.fit}</b>
              </div>
              {badges.length > 0 && (
                <div className="badges">
                  {badges.map((b) => (
                    <span key={b} className={b.includes('축제') ? 'badge good' : 'badge warn'}>{b}</span>
                  ))}
                </div>
              )}
            </div>
          </button>
        )
      })}
    </div>
  )
}
