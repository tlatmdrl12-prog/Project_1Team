// 한눈에 비교하는 점수표. 줄을 누르면 그 관광지가 선택됩니다.
import { comma, tempText, bestDay } from './helpers.js'

export default function ScoreTable({ places, selectedName, onSelect }) {
  const hasNews = places.some((p) => p.news)

  return (
    <div className="table-wrap">
      <table className="score-table">
        <thead>
          <tr>
            <th>관광지</th>
            <th className="num">적합도</th>
            <th>집중률</th>
            <th>날씨</th>
            {hasNews && <th className="num">뉴스 (6년)</th>}
            <th>덜 붐비는 날</th>
          </tr>
        </thead>
        <tbody>
          {places.map((p) => {
            const day = p.source.rt && p.source.rt.found ? p.source.rt.days[0] : null
            const best = bestDay(p.source.rt)
            return (
              <tr key={p.name} className={p.name === selectedName ? 'on' : ''} onClick={() => onSelect(p.name)}>
                <td><i className={'dot ' + p.status.tone} /> <b>{p.name}</b></td>
                <td className="num strong">{p.fit}</td>
                <td><span className={'status ' + p.status.tone}>{p.status.label}{p.crowd != null && ' ' + p.crowd}</span></td>
                <td>{day && day.weather ? day.weather + ' ' + tempText(day) : '-'}</td>
                {hasNews && <td className="num">{p.news ? comma(p.news.total) + '건' : '-'}</td>}
                <td className="strong">{best ? best.label : '-'}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
