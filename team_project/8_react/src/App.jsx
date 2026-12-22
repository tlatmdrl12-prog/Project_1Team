// 메인 화면 (여유트립 AI)
//  처음: 큰 검색창
//  검색 후: [위] 검색창 + 정렬 버튼 + 지도/매트릭스 전환
//           [왼쪽] AI 브리핑 + 관광지 목록   [가운데] 지도 또는 (매트릭스 + 점수표)   [오른쪽] 상세
//  오른쪽 아래 버튼으로 좌표를 복사하면 잠깐 알림(toast)이 뜹니다.
//  어느 쪽에서 관광지를 눌러도 세 곳이 함께 바뀝니다. (selectedName 하나로 관리)
import { useState, useEffect } from 'react'
import { searchRag, getJson } from './api.js'
import { makePlaces, sortPlaces, briefing } from './helpers.js'
import Icon from './Icon.jsx'
import Answer from './Answer.jsx'
import SpotList from './SpotList.jsx'
import MapView from './MapView.jsx'
import MatrixView from './MatrixView.jsx'
import ScoreTable from './ScoreTable.jsx'
import SpotDetail from './SpotDetail.jsx'

const EXAMPLES = [
  '이번 주말 서울에서 덜 붐비는 곳 추천해줘',
  '10월에 단풍 보기 좋은 경북 관광지',
  '아이와 함께 가기 좋은 실내 여행지',
  '크리스마스에 축제 있는 곳 추천해줘',
]

const FILTERS = [
  { id: 'all', label: '전체' },
  { id: 'quiet', label: '한적한 곳 우선' },
  { id: 'festival', label: '축제 우선' },
  { id: 'indoor', label: '실내 우선' },
]

export default function App() {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState('')        // AI 답변
  const [sources, setSources] = useState([])      // 검색된 관광지
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [selectedName, setSelectedName] = useState('') // 고른 관광지 이름
  const [filter, setFilter] = useState('all')     // 정렬 버튼
  const [view, setView] = useState('map')         // 'map' 지도 / 'matrix' 매트릭스
  const [showFull, setShowFull] = useState(false) // AI 답변 전체 보기

  const [toast, setToast] = useState('')          // 아래에 잠깐 뜨는 알림

  // public 폴더의 JSON 파일 3개 (처음 한 번만 불러옴)
  const [spots, setSpots] = useState(null)
  const [monthly, setMonthly] = useState(null)
  const [news, setNews] = useState(null)
  useEffect(() => {
    getJson('/spots.json').then(setSpots)
    getJson('/monthly.json').then(setMonthly)
    getJson('/news.json').then(setNews)
  }, [])

  async function runSearch(text) {
    const q = text.trim()
    if (!q) return
    setQuestion(q)
    setLoading(true)
    setError('')
    setResult('')
    setSources([])
    setShowFull(false)
    try {
      const data = await searchRag(q)
      setResult(data.result || '')
      setSources(data.sources || [])
      setSelectedName(data.sources && data.sources[0] ? data.sources[0].spot : '')
    } catch (e) {
      setError(e.message + ' (Flask 서버 App.py 가 켜져 있는지도 확인해 주세요)')
    }
    setLoading(false)
  }

  // 선택한 곳의 이름·주소·좌표를 복사
  async function copyCoord() {
    const { lat, lon, address } = selected.info
    try {
      await navigator.clipboard.writeText(selected.name + ' (' + address + ') | ' + lat + ', ' + lon)
      setToast(selected.name + ' 좌표를 복사했어요')
    } catch (e) {
      setToast('복사하지 못했어요. 브라우저 권한을 확인해 주세요')
    }
    setTimeout(() => setToast(''), 2200)
  }

  function handleSubmit(e) {
    e.preventDefault()
    runSearch(question)
  }

  const places = sortPlaces(makePlaces(sources, spots, monthly, news), filter)
  const selected = places.find((p) => p.name === selectedName) || places[0]
  const searched = loading || result || error || sources.length > 0

  // ===== 처음 화면 =====
  if (!searched) {
    return (
      <div className="landing">
        <span className="logo-mark big"><Icon name="sun" size={30} /></span>
        <p className="brand-tag">AI 여행 타이밍 추천 · 297곳</p>
        <h1>여유트립 AI</h1>
        <p className="landing-sub">가고 싶은 지역·시기·분위기를 적으면, 실시간 붐빔·날씨·뉴스까지 보고 골라 드려요.</p>
        <form className="search big" onSubmit={handleSubmit}>
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="예) 다음 주 부산에서 사람 적은 바다 보러 가고 싶어" />
          <button type="submit">검색</button>
        </form>
        <div className="examples">
          {EXAMPLES.map((ex) => (
            <button key={ex} className="example" onClick={() => runSearch(ex)}>{ex}</button>
          ))}
        </div>
      </div>
    )
  }

  // ===== 검색 후 화면 =====
  return (
    <div className="app">
      <header className="topbar">
        <div className="logo">
          <span className="logo-mark"><Icon name="sun" /></span>
          <b>여유트립 AI</b>
          <span className="soft-badge">ES 하이브리드 · 빅카인즈 2020-2025</span>
        </div>
        <form className="search" onSubmit={handleSubmit}>
          <Icon name="search" />
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="지역, 시기, 붐빔 선호를 적어 주세요" />
          <button type="submit" disabled={loading}>{loading ? '찾는 중…' : '검색'}</button>
        </form>
        <div className="segment filters">
          {FILTERS.map((f) => (
            <button key={f.id} className={filter === f.id ? 'on' : ''} onClick={() => setFilter(f.id)}>{f.label}</button>
          ))}
        </div>
        <div className="segment">
          <button className={view === 'map' ? 'on' : ''} onClick={() => setView('map')}><Icon name="map" size={17} />지도 탐색</button>
          <button className={view === 'matrix' ? 'on' : ''} onClick={() => setView('matrix')}><Icon name="chart" size={17} />매트릭스 비교</button>
        </div>
      </header>

      {loading && (
        <div className="loading">
          <div className="spinner" />
          <p>관광지를 찾고 AI가 답변을 쓰고 있어요. 30초~1분 정도 걸려요.</p>
        </div>
      )}
      {error && <div className="error">{error}</div>}

      {!loading && places.length > 0 && (
        <main className="workspace">
          {/* 왼쪽: 브리핑 + 목록 */}
          <section className="col left">
            {result && (
              <div className="briefing">
                <div className="briefing-head">
                  <span className="ai-mark">AI</span>
                  <h2>핵심 타이밍 브리핑</h2>
                  <button className="text-btn" onClick={() => setShowFull(!showFull)}>
                    {showFull ? '접기' : '전체 보기'}
                    <Icon name={showFull ? 'up' : 'down'} size={16} />
                  </button>
                </div>
                {showFull ? <Answer text={result} /> : <p>{briefing(result)}</p>}
              </div>
            )}
            <div className="list-head">
              <b>추천 관광지 <em>{places.length}</em>곳</b>
              <span>{filter === 'all' ? '전체 (적합도 순)' : FILTERS.find((f) => f.id === filter).label}</span>
            </div>
            <SpotList places={places} selectedName={selected.name} onSelect={setSelectedName} />
          </section>

          {/* 가운데: 지도 또는 매트릭스 + 점수표 */}
          <section className="col center">
            {view === 'map' ? (
              <MapView places={places} selectedName={selected.name} onSelect={setSelectedName} />
            ) : (
              <div className="matrix-page">
                <MatrixView places={places} selectedName={selected.name} onSelect={setSelectedName} />
                <ScoreTable places={places} selectedName={selected.name} onSelect={setSelectedName} />
              </div>
            )}
          </section>

          {/* 오른쪽: 상세 + 아래 고정 버튼 */}
          <section className="col right">
            <div className="detail-scroll">
              <SpotDetail place={selected} />
            </div>
            {selected.info && (
              <div className="detail-action">
                <button onClick={copyCoord}><Icon name="copy" />선택한 장소 길찾기 좌표 복사</button>
              </div>
            )}
          </section>
        </main>
      )}
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}
