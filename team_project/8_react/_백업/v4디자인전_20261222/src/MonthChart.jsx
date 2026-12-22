// 월별 붐빔 예측 막대그래프 (라이브러리 없이 div 높이로 그림)
// values: 1월~12월 값 12개가 든 배열 (숫자가 클수록 붐빔, 머신러닝 예측)
export default function MonthChart({ values }) {
  const max = Math.max(...values, 1)          // 가장 큰 값 (막대 높이 기준)
  const thisMonth = new Date().getMonth()     // 이번 달 (0 = 1월)

  return (
    <div className="chart">
      <div className="bars">
        {values.map((v, i) => (
          <div key={i} className="bar-wrap" title={i + 1 + '월: ' + v}>
            <span className="bar-value">{Math.round(v)}</span>
            <div
              className={i === thisMonth ? 'bar now' : 'bar'}
              style={{ height: (v / max) * 100 + '%' }}
            />
            <span className="bar-month">{i + 1}월</span>
          </div>
        ))}
      </div>
      <p className="chart-note">주황 막대 = 이번 달 · 숫자가 클수록 붐빔</p>
    </div>
  )
}
