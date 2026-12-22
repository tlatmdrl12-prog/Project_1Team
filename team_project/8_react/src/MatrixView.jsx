// 매트릭스 비교 (그림은 SVG 로 직접 그림, 라이브러리 없음)
//  가로(→) = 여유도 : 오른쪽일수록 한적
//  세로(↑) = 적합도 : 위쪽일수록 질문에 잘 맞음
//  동그라미 크기 = 빅카인즈 뉴스 화제성 (news.json 이 없으면 모두 같은 크기)
// 오른쪽 위에 있을수록 '지금 가기 좋은 곳' 입니다.
// 점들이 한쪽에 몰리지 않게, 축 범위는 결과의 가장 작은 값 ~ 가장 큰 값으로 맞춥니다.
const W = 640 // 그림 폭
const H = 360 // 그림 높이
const PAD = 56 // 바깥 여백

export default function MatrixView({ places, selectedName, onSelect }) {
  const list = places.filter((p) => p.calm != null) // 집중률이 있는 곳만 그릴 수 있음
  if (list.length === 0) return <div className="view-empty">집중률 정보가 없어서 비교 그림을 그릴 수 없어요.</div>

  // 축 범위 (앞뒤로 10 씩 여유)
  const calms = list.map((p) => p.calm)
  const fits = list.map((p) => p.fit)
  const x0 = Math.max(0, Math.min(...calms) - 10)
  const x1 = Math.min(100, Math.max(...calms) + 10)
  const y0 = Math.max(0, Math.min(...fits) - 10)
  const y1 = Math.max(...fits) + 10

  // 점수 → 그림 위 좌표
  const toX = (v) => PAD + ((v - x0) / (x1 - x0)) * (W - PAD * 2)
  const toY = (v) => H - PAD - ((v - y0) / (y1 - y0)) * (H - PAD * 2)
  const midX = (x0 + x1) / 2
  const midY = (y0 + y1) / 2

  return (
    <div className="matrix">
      <div className="matrix-head">
        <div>
          <h2>여유도 · 적합도 · 화제성 매트릭스</h2>
          <p className="sub">가로: 여유도 · 세로: 적합도{list[0].buzz != null && ' · 크기: 2020~2025 뉴스 기사 수'}</p>
        </div>
        <span className="soft-badge">동그라미를 누르면 상세가 바뀌어요</span>
      </div>
      <svg viewBox={'0 0 ' + W + ' ' + H} role="img" aria-label="여유도와 적합도 비교 그림">
        {/* 오른쪽 위 칸 = 지금 가기 좋은 곳 */}
        <rect x={toX(midX)} y={toY(y1)} width={toX(x1) - toX(midX)} height={toY(midY) - toY(y1)} className="best-zone" />
        <text x={toX(x1) - 8} y={toY(midY) - 10} textAnchor="end" className="zone-label">지금 가기 좋은 곳</text>
        <line x1={toX(midX)} y1={toY(y0)} x2={toX(midX)} y2={toY(y1)} className="mid-line" />
        <line x1={toX(x0)} y1={toY(midY)} x2={toX(x1)} y2={toY(midY)} className="mid-line" />

        {/* 축 */}
        <line x1={toX(x0)} y1={toY(y0)} x2={toX(x1)} y2={toY(y0)} className="axis" />
        <line x1={toX(x0)} y1={toY(y0)} x2={toX(x0)} y2={toY(y1)} className="axis" />
        <text x={toX(x0)} y={toY(y0) + 22} className="tick">붐빔 {Math.round(x0)}</text>
        <text x={toX(x1)} y={toY(y0) + 22} textAnchor="end" className="tick">한적 {Math.round(x1)}</text>
        <text x={W / 2} y={H - 12} textAnchor="middle" className="axis-label">여유도 →</text>
        <text x={toX(x0)} y={toY(y1) - 14} className="axis-label">↑ 적합도</text>

        {/* 관광지 동그라미 + 이름 (이름은 옆에) */}
        {list.map((p, i) => {
          const r = p.buzz == null ? 15 : 11 + (p.buzz / 100) * 15
          const on = p.name === selectedName
          const cx = toX(p.calm)
          const cy = toY(p.fit)
          // 앞 동그라미와 가까우면 이름이 겹치니까 왼쪽에 씀
          const near = list.slice(0, i).some((q) => Math.abs(toX(q.calm) - cx) < 90 && Math.abs(toY(q.fit) - cy) < 22)
          return (
            <g key={p.name} className={'bubble ' + p.status.tone + (on ? ' on' : '')} onClick={() => onSelect(p.name)}>
              <circle cx={cx} cy={cy} r={r} />
              <text x={cx} y={cy + 5} textAnchor="middle" className="bubble-rank">{p.rank}</text>
              <text x={near ? cx - r - 6 : cx + r + 6} y={cy + 5} textAnchor={near ? 'end' : 'start'} className="bubble-name">{p.name}</text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}
