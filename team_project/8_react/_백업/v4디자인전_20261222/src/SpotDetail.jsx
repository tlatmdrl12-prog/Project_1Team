// 오른쪽 상세: 사진 + 이름 + 탭 5개 (요약 / 실시간 / 붐빔 예측 / 뉴스 / 이용 안내)
// 정보가 많아서 탭으로 나눠 '보고 싶은 것만' 눌러 보게 했습니다.
import { useState, useEffect } from 'react'
import PhotoGallery from './PhotoGallery.jsx'
import MonthChart from './MonthChart.jsx'
import { getNews } from './api.js'
import { crowdStatus, comma } from './helpers.js'

const TABS = ['요약', '실시간', '붐빔 예측', '뉴스', '이용 안내']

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
  const [tab, setTab] = useState('요약')
  const [naver, setNaver] = useState(null) // 네이버 최근 뉴스 (null = 아직 안 불러옴)
  const [naverLoading, setNaverLoading] = useState(false)

  // 다른 관광지를 고르면 첫 탭으로, 뉴스는 비움
  useEffect(() => {
    setTab('요약')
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

  return (
    <article className="detail">
      <div className="detail-photo">
        <PhotoGallery photos={info ? info.photos : []} name={place.name} />
        <span className={'photo-badge ' + place.status.tone}>지금 {place.status.label}</span>
      </div>

      <div className="detail-head">
        <span className="rank big">{place.rank}</span>
        <div>
          <h2>{place.name}</h2>
          <p className="sub">{info && info.address ? info.address : place.region}</p>
        </div>
      </div>

      <div className="tabs">
        {TABS.map((t) => (
          <button key={t} className={t === tab ? 'tab on' : 'tab'} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {/* 1) 요약 */}
      {tab === '요약' && (
        <div className="tab-body">
          <div className="tiles">
            <div className="tile">
              <span>여유도</span>
              <b className={place.status.tone}>{place.calm == null ? '-' : place.calm}</b>
              <small>{place.crowd == null ? '집중률 정보 없음' : '집중률 ' + place.crowd}</small>
            </div>
            <div className="tile">
              <span>날씨 · 미세먼지</span>
              <b>{today && today.weather ? today.weather : '-'}</b>
              <small>{air ? '초미세먼지 ' + air.pm25_grade : today && today.tmin != null ? today.tmin + '℃ ~ ' + today.tmax + '℃' : ''}</small>
            </div>
            <div className="tile">
              <span>뉴스 화제성</span>
              <b>{news ? comma(news.total) : '-'}</b>
              <small>{news ? '2020~2025 기사' : '자료 없음'}</small>
            </div>
          </div>

          {rt && rt.reasons.length > 0 && (
            <div className="why">
              <h4>지금 추천하는 이유</h4>
              <ul>{rt.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
            </div>
          )}

          <dl className="rows">
            <Row label="제철" value={info && info.season} />
            <Row label="한적한 달" value={info && info.quiet_months} />
            <Row label="근처 축제" value={rt && rt.festivals.length > 0 ? rt.festivals.map((f) => f.title + ' (' + f.distance_km + 'km)').join(', ') : ''} />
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

          <details className="fold">
            <summary>소개글 보기</summary>
            <p className="desc">{place.source.content}</p>
          </details>
          {rt && (
            <details className="fold">
              <summary>추천 점수 계산 보기</summary>
              <p>검색 점수 {rt.base_score} + 실시간 보정 {rt.delta} = <b>{rt.final_score}</b> (1위 = 적합도 100)</p>
            </details>
          )}
        </div>
      )}

      {/* 2) 실시간 */}
      {tab === '실시간' && (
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
                      <span className="day-label">{d.label}</span>
                      <b>{d.tmin != null ? d.tmin + '℃ ~ ' + d.tmax + '℃' : '-'}</b>
                      <span className="sub">{d.weather || '날씨 정보 없음'}{d.pop != null && ' · 강수 ' + d.pop + '%'}</span>
                      <div className="crowd-line">
                        <span>집중률 {d.concentration != null ? d.concentration : '-'}</span>
                        <span className={'status ' + st.tone}>{st.label}</span>
                      </div>
                      <div className={'meter ' + st.tone}><div style={{ width: (d.concentration || 0) + '%' }} /></div>
                    </div>
                  )
                })}
              </div>
              <dl className="rows">
                {air && <Row label="미세먼지" value={'PM10 ' + air.pm10_grade + ' · PM2.5 ' + air.pm25_grade + ' (' + air.station + ' 측정소)'} />}
                <Row label="근처 축제" value={rt.festivals.length > 0 ? rt.festivals.map((f) => f.title + ' (' + f.distance_km + 'km)').join(', ') : '없음'} />
              </dl>
            </>
          )}
        </div>
      )}

      {/* 3) 붐빔 예측 (머신러닝) */}
      {tab === '붐빔 예측' && (
        <div className="tab-body">
          {place.monthly ? <MonthChart values={place.monthly} /> : <p className="empty">예측 데이터가 없어요.</p>}
          {info && (
            <dl className="rows">
              <Row label="한적한 달" value={info.quiet_months} />
              <Row label="붐비는 달" value={info.busy_months} />
            </dl>
          )}
        </div>
      )}

      {/* 4) 뉴스: 빅카인즈 연도별 기사 수 + 네이버 최근 뉴스(버튼) */}
      {tab === '뉴스' && (
        <div className="tab-body">
          {news ? (
            <div className="year-bars">
              <h4>빅카인즈 연도별 기사 수 (총 {comma(news.total)}건)</h4>
              {Object.entries(news.years).map(([year, count]) => (
                <div key={year} className="year-row">
                  <span>{year}</span>
                  <div className="meter"><div style={{ width: (count / Math.max(...Object.values(news.years), 1)) * 100 + '%' }} /></div>
                  <b>{comma(count)}</b>
                </div>
              ))}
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

      {/* 5) 이용 안내 */}
      {tab === '이용 안내' && (
        <div className="tab-body">
          {!info ? (
            <p className="empty">이용 정보가 없어요.</p>
          ) : (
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
          )}
        </div>
      )}
    </article>
  )
}
