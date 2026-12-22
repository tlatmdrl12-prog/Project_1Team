// 연도별 기사 수 꺾은선 그래프 (SVG 로 직접 그림, 라이브러리 없음)
// years: { "2020": 141, "2021": 233, ... }
import { comma } from './helpers.js'

export default function YearChart({ years }) {
  const list = Object.entries(years) // [['2020', 141], ...]
  const max = Math.max(...list.map(([, count]) => count), 1)

  // 그림 크기 400 x 150 안에서 점의 위치
  const toX = (i) => 30 + (i / Math.max(list.length - 1, 1)) * 340
  const toY = (count) => 118 - (count / max) * 84
  const points = list.map(([, count], i) => toX(i) + ',' + toY(count)).join(' ')

  return (
    <svg viewBox="0 0 400 150" className="year-chart" role="img" aria-label="연도별 기사 수">
      <polyline points={points} />
      {list.map(([year, count], i) => (
        <g key={year}>
          <circle cx={toX(i)} cy={toY(count)} r="4.5" />
          <text x={toX(i)} y={toY(count) - 12} className="year-count">{comma(count)}</text>
          <text x={toX(i)} y="143" className="year-label">{year}</text>
        </g>
      ))}
    </svg>
  )
}
