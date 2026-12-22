// 한눈에 비교하는 점수표. 줄을 누르면 그 관광지가 선택됩니다.
import { comma } from './helpers.js'

export default function ScoreTable({ places, selectedName, onSelect }) {
  const hasNews = places.some((p) => p.news)

  return (
    <div className="table-wrap">
      <table className="score-table">
        <thead>
          <tr>
            <th>관광지</th>
            <th>적합도</th>
            <th>여유도</th>
            <th>날씨</th>
            {hasNews && <th>뉴스 (6년)</th>}
          </tr>
        </thead>
        <tbody>
          {places.map((p) => {
            const day = p.source.rt && p.source.rt.found ? p.source.rt.days[0] : null
            return (
              <tr key={p.name} className={p.name === selectedName ? 'on' : ''} onClick={() => onSelect(p.name)}>
                <td>
                  <span className="rank small">{p.rank}</span> <b>{p.name}</b>
                </td>
                <td>
                  <div className="cell-meter">
                    <div className="meter"><div style={{ width: p.fit + '%' }} /></div>
                    <span>{p.fit}</span>
                  </div>
                </td>
                <td>
                  {p.calm == null ? '-' : <span className={'status ' + p.status.tone}>{p.calm} · {p.status.label}</span>}
                </td>
                <td>{day && day.weather ? day.weather + (day.tmin != null ? ' ' + day.tmin + '℃ ~ ' + day.tmax + '℃' : '') : '-'}</td>
                {hasNews && <td>{p.news ? comma(p.news.total) + '건' : '-'}</td>}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
