// 오른쪽 상세: 사진 + 이름 + 탭 5개 (핵심 요약 / 실시간·날씨 / 붐빔 예측 / 뉴스·이슈 / 점수 근거)
// 정보가 많아서 탭으로 나눠 '보고 싶은 것만' 눌러 보게 했습니다.
import { useState, useEffect } from 'react'
import PhotoGallery from './PhotoGallery.jsx'
import MonthChart from './MonthChart.jsx'
import { getNews } from './api.js'
import YearChart from './YearChart.jsx'
import Icon, { weatherIcon } from './Icon.jsx'
import { crowdStatus, comma, tempText, bestDay } from './helpers.js'

const TABS = ['핵심 요약', '실시간·날씨', '붐빔 예측', '뉴스·이슈', '점수 근거']

// 글 안에서 첫 번째 http 주소만 꺼냄 (홈페이지 칸에 HTML 이 섞여 있을 때가 있어서)
function firstUrl(s) {
  const m = (s || '').match(/https?:\/\/[^\s"'<>]+/)
  return m ? m[0] : ''
}

// '이름 : 값' 한 줄 (값이 비어 있으면 안 보임)
function Row({ label, value }) {
  if (!value) return null
  return (
    <div className="row">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  )
}

export default function SpotDetail({ place }) {
  const [tab, setTab] = useState('핵심 요약')
  const [naver, setNaver] = useState(null) // 네이버 최근 뉴스 (null = 아직 안 불러옴)
  const [naverLoading, setNaverLoading] = useState(false)

  // 다른 관광지를 고르면 첫 탭으로, 뉴스는 비움
  useEffect(() => {
    setTab('핵심 요약')
    setNaver(null)
  }, [place.name])

  async function loadNaver() {
    setNaverLoading(true)
    setNaver(await getNews(place.name))
    setNaverLoading(false)
  }

  const { info, news } = place
  const rt = place.source.rt && place.source.rt.found ? place.source.rt : null
  const homepage = info ? firstUrl(info.homepage) : ''
  const air = rt && rt.air ? rt.air : null
  const today = rt ? rt.days[0] : null
  const best = bestDay(rt) // 집중률이 가장 낮은 날

  return (
    <article className="detail">
      <PhotoGallery photos={info ? info.photos : []} name={place.name}>
        <span className={'photo-badge ' + place.status.tone}>검색한 날짜 기준 · {place.status.label}</span>
      </PhotoGallery>

      <div className="detail-head">
        <div className="detail-title">
          <span className={'rank ' + place.status.tone}>{place.rank}</span>
          <h2>{place.name}</h2>
          <span className="chip">{info && info.indoor ? '실내' : '실외'}</span>
        </div>
        <p className="sub">{info && info.address ? info.address : place.region}</p>
      </div>

      <div className="tabs">
        {TABS.map((t) => (
          <button key={t} className={t === tab ? 'tab on' : 'tab'} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {/* 1) 핵심 요약 */}
      {tab === '핵심 요약' && (
        <div className="tab-body">
          {best && (
            <div className="why">
              <h4>언제 가면 좋을까</h4>
              <p><b>{best.label}</b>에 가장 덜 붐벼요 (집중률 {Math.round(best.concentration)}, {crowdStatus(best.concentration).label})</p>
            </div>
          )}

          <div className="tiles">
            <div className="tile">
              <span>여유도</span>
              <b className={place.status.tone}>{place.calm == null ? '-' : place.calm}</b>
              <small>{place.crowd == null ? '집중률 없음' : '집중률 ' + place.crowd}</small>
            </div>
            <div className="tile">
              <span>날씨</span>
              <b>{today && today.weather ? today.weather : '-'}</b>
              <small>{air ? '초미세먼지 ' + air.pm25_grade : tempText(today)}</small>
            </div>
            <div className="tile">
              <span>뉴스 화제성</span>
              <b>{news ? comma(news.total) + '건' : '-'}</b>
              <small>{news ? '2020~2025' : '자료 없음'}</small>
            </div>
          </div>

          <dl className="rows box">
            <Row label="제철" value={info && info.season} />
            <Row label="한적한 달" value={info && info.quiet_months} />
            {info && <Row label="좌표" value={info.lat.toFixed(4) + ', ' + info.lon.toFixed(4)} />}
            {info && (
              <Row
                label="길찾기"
                value={
                  <a href={'https://map.kakao.com/link/to/' + place.name + ',' + info.lat + ',' + info.lon} target="_blank" rel="noreferrer">
                    카카오맵에서 길찾기 ↗
                  </a>
                }
              />
            )}
          </dl>

          {info && (
            <details className="fold">
              <summary>이용 안내 (시간 · 요금 · 주차)</summary>
              <dl className="rows">
                <Row label="운영 시간" value={info.hours} />
                <Row label="쉬는 날" value={info.closed} />
                <Row label="입장료" value={info.free ? '무료' : info.fee} />
                <Row label="주차" value={info.parking} />
                <Row label="문의" value={info.tel} />
                <Row label="휠체어" value={info.wheelchair} />
                <Row label="장애인 화장실" value={info.toilet} />
                <Row label="반려동물" value={info.pet} />
                <Row label="유모차" value={info.stroller ? '대여 가능' : ''} />
                {homepage && <Row label="홈페이지" value={<a href={homepage} target="_blank" rel="noreferrer">{homepage}</a>} />}
              </dl>
            </details>
          )}
          <details className="fold">
            <summary>소개글</summary>
            <p className="desc">{place.source.content}</p>
          </details>
        </div>
      )}

      {/* 2) 실시간·날씨 */}
      {tab === '실시간·날씨' && (
        <div className="tab-body">
          {!rt ? (
            <p className="empty">실시간 정보가 없어요.</p>
          ) : (
            <>
              <div className="day-cards">
                {rt.days.map((d) => {
                  const st = crowdStatus(d.concentration)
                  return (
                    <div key={d.label} className="day-card">
                      <div className="day-label">{d.label}{d.weather && <Icon name={weatherIcon(d.weather)} size={20} />}</div>
                      <b>{tempText(d) || '-'}</b>
                      <span className="sub">{d.weather || '날씨 정보 없음'}{d.pop != null && ' · 강수 ' + d.pop + '%'}</span>
                      <div className="crowd-line">
                        <span>집중률</span>
                        <b className={st.tone}>{d.concentration != null && Math.round(d.concentration)} {st.label}</b>
                      </div>
                      <div className={'meter ' + st.tone}><div style={{ width: (d.concentration || 0) + '%' }} /></div>
                    </div>
                  )
                })}
              </div>
              {air && (
                <div className="box">
                  <h4>미세먼지 ({air.station} 측정소)</h4>
                  <div className="air">
                    <span>PM10 <b>{air.pm10 == null ? '-' : air.pm10 + '㎍/㎥'}</b> ({air.pm10_grade})</span>
                    <span>PM2.5 <b>{air.pm25 == null ? '-' : air.pm25 + '㎍/㎥'}</b> ({air.pm25_grade})</span>
                  </div>
                </div>
              )}
              <div className="box">
                <h4>근처 축제 · 행사 (10km 안)</h4>
                {rt.festivals.length === 0 && <p className="empty">검색한 날짜에 열리는 축제가 없어요.</p>}
                {rt.festivals.map((f) => <p key={f.title}><b>{f.title}</b> · {f.distance_km}km</p>)}
              </div>
            </>
          )}
        </div>
      )}

      {/* 3) 붐빔 예측: 덜 붐비는 날(집중률) + 월별 예측(머신러닝) */}
      {tab === '붐빔 예측' && (
        <div className="tab-body">
          {best && (
            <div className="why best">
              <div>
                <h4>검색한 날짜 중 가장 덜 붐비는 날</h4>
                <b>{best.label} · 집중률 {Math.round(best.concentration)} ({crowdStatus(best.concentration).label})</b>
              </div>
            </div>
          )}
          <div className="box">
            <h4>월별 붐빔 예측 (머신러닝)</h4>
            {place.monthly ? <MonthChart values={place.monthly} /> : <p className="empty">예측 데이터가 없어요.</p>}
          </div>
          {info && (
            <dl className="rows box">
              <Row label="한적한 달" value={info.quiet_months} />
              <Row label="붐비는 달" value={info.busy_months} />
            </dl>
          )}
        </div>
      )}

      {/* 4) 뉴스: 빅카인즈 연도별 기사 수 + 네이버 최근 뉴스(버튼) */}
      {tab === '뉴스·이슈' && (
        <div className="tab-body">
          {news ? (
            <div className="box">
              <h4>빅카인즈 기사 수 <em>총 {comma(news.total)}건</em></h4>
              <YearChart years={news.years} />
            </div>
          ) : (
            <p className="empty">빅카인즈 기사 집계가 없어요.</p>
          )}

          <button className="news-btn" onClick={loadNaver} disabled={naverLoading}>
            {naverLoading ? '불러오는 중…' : naver ? '다시 불러오기' : '네이버 최근 뉴스 불러오기'}
          </button>
          {naver && naver.articles.length > 0 && <p className="sub">네이버 뉴스 검색 결과</p>}
          {naver && !naver.enabled && <p className="empty">{naver.message}</p>}
          {naver && naver.enabled && naver.articles.length === 0 && <p className="empty">{naver.message || '최근 관련 기사가 없어요.'}</p>}
          {naver && naver.articles.length > 0 && (
            <ul className="news-list">
              {naver.articles.map((a) => (
                <li key={a.link}>
                  <a href={a.link} target="_blank" rel="noreferrer">{a.title}</a>
                  <span className="news-date">{a.date}</span>
                  <p>{a.summary}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* 5) 점수 근거: 7_realtime/rag_realtime.py 가 계산한 값 그대로 */}
      {tab === '점수 근거' && (
        <div className="tab-body">
          <div className="box">
            <span className="sub">적합도 (1위 = 100)</span>
            <div className="big-score">{place.fit}<small> / 100</small></div>
            <div className="meter"><div style={{ width: place.fit + '%' }} /></div>
          </div>
          {!rt ? (
            <p className="empty">실시간 보정 없이 검색 점수만으로 계산했어요.</p>
          ) : (
            <>
              <dl className="rows box">
                <Row label="검색 점수" value={<b>{rt.base_score}</b>} />
                <Row label="실시간 보정" value={<b>{rt.delta > 0 ? '+' : ''}{rt.delta}</b>} />
                <Row label="합계" value={<b>{rt.final_score}</b>} />
              </dl>
              <div className="box">
                <h4>보정 이유</h4>
                {rt.reasons.length === 0 && <p className="empty">더하거나 뺀 점수가 없어요.</p>}
                {rt.reasons.length > 0 && <ul>{rt.reasons.map((r) => <li key={r}>{r}</li>)}</ul>}
              </div>
            </>
          )}
        </div>
      )}
    </article>
  )
}
