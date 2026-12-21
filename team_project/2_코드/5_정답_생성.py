# ============================================================================
#  STEP 5. 정답(라벨) 만들기: "이 달에 이 관광지에 사람이 많이 갔나?"
# ============================================================================
#  규칙: 관광지·연도마다 가장 붐빈 달 = 100점 → 70점 이상이면 추천(1), 아니면 0
#
#  읽는 파일 : 3_결과/1_월별_입장객.csv
#              3_결과/2_관광지_사진비율.csv
#              1_원본/관광지_입장객_짝표.csv  (사진 관광지 ↔ 입장객 관광지, 사람이 확인한 표)
#  만드는 파일: 3_결과/5_정답.csv
#
#  [실행] 2_코드 폴더에서:  python 5_정답_생성.py
# ============================================================================

from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).parent.parent / "1_원본"
AFTER = Path(__file__).parent.parent / "3_결과"

visit = pd.read_csv(AFTER / "1_월별_입장객.csv")
spots = pd.read_csv(AFTER / "2_관광지_사진비율.csv")
spots = spots[["spot_id", "spot"]]

# 짝표 읽기 → 사람이 확인해서 use=1 인 줄만 사용
m = pd.read_csv(DATA / "관광지_입장객_짝표.csv")
m = m[m["use"] == 1]
m = m.rename(columns={"tourist_spot": "spot"})
m = m.merge(spots, on="spot")             # merge : 두 표를 같은 칸(spot) 기준으로 옆에 붙이기
m = m[["spot_id", "spot", "region", "gungu", "place"]]

# 짝표로 입장객 자료에 관광지 번호 붙이기
v = visit.merge(m, on=["region", "gungu", "place"])
v = v[(v["year"] >= 2021) & (v["year"] <= 2025)]     # 2020년(코로나)은 빼기
v.loc[v["visitors"] == 0, "visitors"] = np.nan        # 0명 = 휴관·미집계일 수 있어서 빈칸으로

# 한 관광지에 입구가 여러 개면 방문객 수를 더하기
#   min_count=1 : 전부 빈칸이면 0이 아니라 빈칸으로 두기
v = v.groupby(["spot_id", "spot", "year", "month"], as_index=False)["visitors"].sum(min_count=1)

# transform : 같은 (관광지, 연도) 묶음에서 계산한 값을 줄마다 옆에 붙여 줌
v["year_max"] = v.groupby(["spot_id", "year"])["visitors"].transform("max")    # 그 해 가장 많은 달의 방문객
v["n_months"] = v.groupby(["spot_id", "year"])["visitors"].transform("count")  # 그 해 기록이 있는 달 수

# 점수 = 그 해 가장 붐빈 달 대비 몇 %
v["score"] = (v["visitors"] / v["year_max"] * 100).round(1)
v.loc[v["n_months"] < 8, "score"] = np.nan              # 기록이 8달 미만인 해는 믿기 어려워 빼기

v["label"] = (v["score"] >= 70).astype(int)            # 70점 이상 → 1, 아니면 0  (True/False → 1/0)
v = v.dropna(subset=["score"])                         # 점수가 빈칸인 줄은 정답이 없으니 버림

v = v[["spot_id", "spot", "year", "month", "visitors", "score", "label"]]
v.to_csv(AFTER / "5_정답.csv", index=False, encoding="utf-8-sig")

# 결과 확인
print("짝표에서 확인된 관광지:", m["spot_id"].nunique(), "곳 → 정답이 있는 관광지:", v["spot_id"].nunique(), "곳")
print("정답 줄:", len(v), "/ 추천(1):", v["label"].sum(), "(", round(v["label"].mean() * 100), "% )")
print("연도별 줄 수:", v.groupby("year").size().to_dict())
