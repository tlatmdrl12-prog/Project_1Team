// 사진 보기: 큰 사진 1장 + 아래 작은 사진들 (누르면 큰 사진이 바뀜)
// photos: 사진 주소 목록. 없으면 이름이 적힌 색 상자를 보여 줌
// children: 큰 사진 위에 올릴 것 (여유/붐빔 배지)
import { useState, useEffect } from 'react'
import Icon from './Icon.jsx'

export default function PhotoGallery({ photos, name, children }) {
  const [index, setIndex] = useState(0)

  // 다른 관광지를 고르면 첫 번째 사진부터
  useEffect(() => setIndex(0), [name])

  if (!photos || photos.length === 0) {
    return <div className="gallery-main empty-photo">{name}{children}</div>
  }

  const next = () => setIndex((index + 1) % photos.length)
  const prev = () => setIndex((index - 1 + photos.length) % photos.length)

  return (
    <div className="gallery">
      <div className="gallery-main">
        <img src={photos[index]} alt={name} />
        {children}
        {photos.length > 1 && (
          <>
            <button className="nav left" onClick={prev} aria-label="이전 사진"><Icon name="left" /></button>
            <button className="nav right" onClick={next} aria-label="다음 사진"><Icon name="right" /></button>
            <span className="count">{index + 1} / {photos.length}</span>
          </>
        )}
      </div>
      {photos.length > 1 && (
        <div className="gallery-thumbs">
          {photos.map((p, i) => (
            <button key={p} className={i === index ? 'on' : ''} onClick={() => setIndex(i)} aria-label={i + 1 + '번째 사진'}>
              <img src={p} alt="" />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
