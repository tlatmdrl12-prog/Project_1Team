# ============================================================================
#  STEP 4. 하루 날씨(2021~2025) → 달 날씨 → '보통 그 달 날씨(평년)'
# ============================================================================
#  읽는 파일 : 1_원본/기상청_일별날씨_2021-2025.csv  (관측소 × 하루 = 1줄)
#  만드는 파일:
#     3_결과/4_월별_날씨.csv : 관측소 × 연도 × 달
#     3_결과/4_평년_날씨.csv : 관측소 × 12달 (5년 평균)
#
#  [실행] 2_코드 폴더에서:  python 4_날씨_정리.py
# ============================================================================

from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent.parent / "1_원본"
AFTER = Path(__file__).parent.parent / "3_결과"

# 기상청 파일은 한글 인코딩이 cp949.  필요한 칸 6개만 읽기
w = pd.read_csv(DATA / "기상청_일별날씨_2021-2025.csv", encoding="cp949",
                usecols=["지점", "일시", "평균기온(°C)", "일강수량(mm)", "합계 일조시간(hr)", "일 최심적설(cm)"])
w.columns = ["station_id", "date", "temp", "rain", "sun", "snow_cm"]   # 칸 이름을 영어로

w["date"] = pd.to_datetime(w["date"])       # 글자 '2021-01-01' → 날짜
w["year"] = w["date"].dt.year               # 날짜에서 연도만
w["month"] = w["date"].dt.month             # 날짜에서 달만

w["rain"] = w["rain"].fillna(0)             # 강수량 빈칸 = 비가 안 온 날 → 0
w["snow_day"] = w["snow_cm"].fillna(0) > 0  # 눈이 쌓인 날이면 True


# ============================================================================
# ① 달 날씨: (관측소, 연도, 달) 로 묶어서 계산
# ============================================================================
group = w.groupby(["station_id", "year", "month"])

month = group["date"].count().reset_index()             # 기록된 날 수
month = month.rename(columns={"date": "days"})
month["temp"] = group["temp"].mean().values             # 평균기온 (한 달 평균)
month["rain"] = group["rain"].sum().values              # 한 달 비 양 (합계)
month["sun"] = group["sun"].sum().values                # 한 달 햇빛 시간 (합계)
month["snow_days"] = group["snow_day"].sum().values     # 눈 쌓인 날 수 (True 의 개수)

month = month[month["days"] >= 28]          # 기록이 28일 미만인 달은 믿기 어려워서 버림
month = month.round(1)                      # 소수점 1자리로


# ============================================================================
# ② 평년 달 날씨: 5년 동안 같은 달끼리 평균
# ============================================================================
normal = month.groupby(["station_id", "month"])[["temp", "rain", "sun", "snow_days"]].mean()
normal = normal.round(1).reset_index()


# ============================================================================
# 저장 + 확인
# ============================================================================
month.to_csv(AFTER / "4_월별_날씨.csv", index=False, encoding="utf-8-sig")
normal.to_csv(AFTER / "4_평년_날씨.csv", index=False, encoding="utf-8-sig")

print("하루 날씨:", len(w), "줄 / 관측소:", w["station_id"].nunique(), "곳 /",
      w["date"].min().date(), "~", w["date"].max().date())
print("달 날씨:", len(month), "줄 → 평년 날씨:", len(normal), "줄")
print("서울(108) 평년 날씨 앞부분:")
print(normal[normal["station_id"] == 108].head(3))
