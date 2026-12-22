// 지도 (Leaflet + OpenStreetMap, 키 필요 없음)
// Leaflet 은 index.html 에서 인터넷 주소로 불러와서 window.L 로 씁니다. (npm 설치 필요 없음)
// 핀 색: 청록 = 여유, 회색 = 보통, 주황 = 붐빔.  선택한 곳은 크게.
import { useEffect, useRef } from 'react'

export default function MapView({ places, selectedName, onSelect }) {
  const boxRef = useRef(null) // 지도를 그릴 <div>
  const withXY = places.filter((p) => p.info) // 좌표가 있는 곳만

  // 목록이나 선택이 바뀔 때마다 지도를 새로 그립니다. (간단하게!)
  const key = withXY.map((p) => p.name).join(',') + '|' + selectedName
  useEffect(() => {
    const L = window.L
    if (!L || withXY.length === 0) return

    const map = L.map(boxRef.current, { scrollWheelZoom: false })
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '© OpenStreetMap',
    }).addTo(map)

    withXY.forEach((p) => {
      const on = p.name === selectedName
      const icon = L.divIcon({
        className: '',
        html: '<div class="pin ' + p.status.tone + (on ? ' on' : '') + '">' + p.rank + '</div>',
        iconSize: [34, 34],
        iconAnchor: [17, 17],
      })
      const marker = L.marker([p.info.lat, p.info.lon], { icon, zIndexOffset: on ? 1000 : 0 }).addTo(map)
      marker.bindTooltip(p.name + ' · ' + p.status.label, { direction: 'top', offset: [0, -14] })
      marker.on('click', () => onSelect(p.name))
    })

    // 핀이 1개면 가까이, 여러 개면 모두 보이게
    if (withXY.length === 1) map.setView([withXY[0].info.lat, withXY[0].info.lon], 13)
    else map.fitBounds(withXY.map((p) => [p.info.lat, p.info.lon]), { padding: [50, 50], maxZoom: 13 })

    return () => map.remove() // 다시 그리기 전에 이전 지도 지우기
  }, [key])

  if (!window.L) return <div className="view-empty">지도를 불러오지 못했어요 (인터넷 연결 확인)</div>
  return (
    <div className="map-wrap">
      <div ref={boxRef} className="map" />
      <div className="legend">
        <span><i className="dot calm" />여유</span>
        <span><i className="dot mid" />보통</span>
        <span><i className="dot warn" />붐빔</span>
      </div>
    </div>
  )
}
