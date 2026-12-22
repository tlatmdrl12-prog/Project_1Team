// 지도 (Leaflet + OpenStreetMap, 키 필요 없음)
// Leaflet 은 index.html 에서 인터넷 주소로 불러와서 window.L 로 씁니다. (npm 설치 필요 없음)
// 핀 색: 청록 = 여유, 회색 = 보통, 주황 = 붐빔.  선택한 곳은 크게.
import { useEffect, useRef, useState } from 'react'

const FESTIVAL_KM = 10 // 서버(realtime_api.py)가 축제를 찾는 거리와 같은 값

// 켜고 끄는 스위치
function Switch({ label, on, onClick }) {
  return (
    <button type="button" className={on ? 'switch on' : 'switch'} role="switch" aria-checked={on} onClick={onClick}>
      {label}
      <i />
    </button>
  )
}

export default function MapView({ places, selectedName, onSelect }) {
  const boxRef = useRef(null)   // 지도를 그릴 <div>
  const mapRef = useRef(null)   // 만들어진 지도
  const layerRef = useRef(null) // 핀과 원을 담는 층 (바뀔 때마다 비우고 다시 그림)
  const [showHeat, setShowHeat] = useState(false)        // 붐빔 히트존
  const [showFestival, setShowFestival] = useState(false) // 축제 반경

  const withXY = places.filter((p) => p.info) // 좌표가 있는 곳만
  const selected = withXY.find((p) => p.name === selectedName)
  const names = withXY.map((p) => p.name).sort().join(',')

  // 1) 지도 만들기: 검색 결과가 바뀔 때만
  useEffect(() => {
    const L = window.L
    if (!L || withXY.length === 0) return
    const map = L.map(boxRef.current, { zoomControl: false })
    L.control.zoom({ position: 'topright' }).addTo(map)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '© OpenStreetMap',
    }).addTo(map)
    // 핀이 모두 보이게 (1곳뿐이어도 됨)
    map.fitBounds(withXY.map((p) => [p.info.lat, p.info.lon]), { padding: [90, 90], maxZoom: 13 })
    mapRef.current = map
    layerRef.current = L.layerGroup().addTo(map)
    return () => map.remove()
  }, [names])

  // 2) 핀과 원 그리기: 선택이나 스위치가 바뀔 때마다
  useEffect(() => {
    const L = window.L
    if (!L || withXY.length === 0) return
    const layer = layerRef.current
    layer.clearLayers()

    // 붐빔 히트존: 집중률이 높을수록 큰 번짐
    if (showHeat) {
      withXY.filter((p) => p.crowd != null).forEach((p) => {
        const size = 130 + p.crowd * 1.3
        const icon = L.divIcon({ className: 'heat ' + p.status.tone, iconSize: [size, size] })
        L.marker([p.info.lat, p.info.lon], { icon, interactive: false, zIndexOffset: -1000 }).addTo(layer)
      })
    }

    // 선택한 곳 주변 축제 반경 (켜면 원이 다 보이게 지도를 맞춤)
    if (showFestival && selected) {
      const circle = L.circle([selected.info.lat, selected.info.lon], {
        radius: FESTIVAL_KM * 1000, color: '#0f766e', weight: 1.5, dashArray: '6 6', fillOpacity: 0.05, interactive: false,
      }).addTo(layer)
      mapRef.current.fitBounds(circle.getBounds())
    }

    // 번호 핀 + 이름표
    withXY.forEach((p) => {
      const on = p.name === selectedName
      const icon = L.divIcon({
        className: '',
        html: '<div class="pin ' + p.status.tone + (on ? ' on' : '') + '"><b>' + p.rank + '</b><span>' + p.name + '</span></div>',
        iconSize: [36, 36],
      })
      const marker = L.marker([p.info.lat, p.info.lon], { icon, zIndexOffset: on ? 1000 : 0 }).addTo(layer)
      const crowdText = p.crowd == null ? '집중률 정보 없음' : '집중률 ' + p.crowd
      marker.bindTooltip(crowdText + ' · 적합도 ' + p.fit, { direction: 'top', offset: [0, -20] })
      marker.on('click', () => onSelect(p.name))
    })
  }, [names, selectedName, showHeat, showFestival])

  if (!window.L) return <div className="view-empty">지도를 불러오지 못했어요 (인터넷 연결 확인)</div>
  if (withXY.length === 0) return <div className="view-empty">지도에 표시할 좌표가 없어요.</div>
  return (
    <div className="map-wrap">
      <div ref={boxRef} className="map" />
      <div className="map-title">
        <i className="dot calm" />여유<i className="dot mid" />보통<i className="dot warn" />붐빔
      </div>
      <div className="map-bar">
        <Switch label="붐빔 히트존" on={showHeat} onClick={() => setShowHeat(!showHeat)} />
        <Switch label={'축제 반경 ' + FESTIVAL_KM + 'km'} on={showFestival} onClick={() => setShowFestival(!showFestival)} />
        {selected && (
          <span className="map-selected">
            <b>{selected.name}</b> {selected.info.lat.toFixed(4)}, {selected.info.lon.toFixed(4)}
          </span>
        )}
      </div>
    </div>
  )
}
