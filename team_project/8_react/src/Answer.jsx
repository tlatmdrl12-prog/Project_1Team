// AI 답변을 읽기 좋게 보여 주는 부품
//  - **글자**  → 굵게
//  - '1. '    → 추천 항목 (파란 상자)
//  - '- '     → 점 목록
//  - '# '     → 소제목
//  - 길면 처음 8줄만 보여 주고 '답변 전체 보기' 버튼
import { useState } from 'react'

// "**서울숲** 추천" → ['', <b>서울숲</b>, ' 추천']
function withBold(line) {
  return line.split(/\*\*(.+?)\*\*/g).map((part, i) => (i % 2 === 1 ? <b key={i}>{part}</b> : part))
}

export default function Answer({ text }) {
  const [open, setOpen] = useState(false)

  const lines = text.split('\n').map((l) => l.trim()).filter((l) => l !== '')
  const isLong = lines.length > 10
  const shown = isLong && !open ? lines.slice(0, 8) : lines

  return (
    <div className={isLong && !open ? 'answer-body faded' : 'answer-body'}>
      {shown.map((t, i) => {
        if (/^#+\s/.test(t)) return <h3 key={i}>{withBold(t.replace(/^#+\s/, ''))}</h3>
        if (/^\d+[.)]\s/.test(t)) return <p key={i} className="pick">{withBold(t)}</p>
        if (/^[-*•]\s/.test(t)) return <p key={i} className="dot">{withBold(t.replace(/^[-*•]\s+/, ''))}</p>
        return <p key={i}>{withBold(t)}</p>
      })}
      {isLong && (
        <button className="more-btn" onClick={() => setOpen(!open)}>
          {open ? '답변 접기 ▴' : '답변 전체 보기 ▾'}
        </button>
      )}
    </div>
  )
}
