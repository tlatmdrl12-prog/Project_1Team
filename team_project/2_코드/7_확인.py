# ============================================================================
#  STEP 7. 머신러닝 전에 학습표를 한 번 더 점검하기
# ============================================================================
#  "통과" / "주의" 만 보면 돼요. "주의" 가 나오면 그 줄을 읽어 보세요.
#
#  [실행] 2_코드 폴더에서:  python 7_확인.py
# ============================================================================

from pathlib import Path
import pandas as pd

AFTER = Path(__file__).parent.parent / "3_결과"
ml = pd.read_csv(AFTER / "6_학습데이터.csv")
grid = pd.read_csv(AFTER / "6_예측용_표.csv")
spots = pd.read_csv(AFTER / "3_관광지_위치_관측소.csv")

HINTS = ["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach",
         "temp", "rain", "sun", "snow_days"]


def check(ok, text):
    """ok 가 True 면 '통과', False 면 '주의' 를 앞에 붙여서 출력"""
    if ok:
        print("  통과  " + text)
    else:
        print("  주의  " + text)


# ============================================================================
print("① 표 모양")
# ============================================================================
empty_ml = ml[HINTS].isna().sum().sum()          # 학습표 힌트 칸의 빈칸 수
empty_grid = grid[HINTS].isna().sum().sum()      # 예측표 힌트 칸의 빈칸 수
check(empty_ml == 0, "학습표 힌트 칸에 빈칸 없음")
check(empty_grid == 0, "예측표 힌트 칸에 빈칸 없음")

dup = ml.duplicated(["spot_id", "year", "month"]).sum()   # 같은 (관광지, 연도, 달) 이 또 나온 줄 수
check(dup == 0, "같은 관광지·연도·달이 두 번 나오지 않음")

check(len(grid) == spots["spot_id"].nunique() * 12, "예측표 = 관광지 수 × 12달")


# ============================================================================
print("② 값의 범위")
# ============================================================================
check(ml["month"].min() >= 1 and ml["month"].max() <= 12, "달은 1~12")
check(ml["score"].min() >= 0 and ml["score"].max() <= 100, "점수는 0~100")
check(ml["label"].isin([0, 1]).all(), "정답은 0 또는 1")

rule_ok = ((ml["score"] >= 70) == (ml["label"] == 1)).all()   # 줄마다 규칙이 맞는지 → 전부 맞으면 True
check(rule_ok, "70점 이상 = 정답 1 (규칙과 일치)")

t_min = ml["temp"].min()
t_max = ml["temp"].max()
check(t_min >= -15 and t_max <= 35, "평균기온이 상식 범위 (" + str(t_min) + " ~ " + str(t_max) + "℃)")
check(ml["rain"].min() >= 0 and ml["sun"].min() >= 0, "비·햇빛은 0 이상")

ratio_ok = True
for col in ["flower", "autumn", "snow", "beach", "photo_share"]:
    if ml[col].min() < 0 or ml[col].max() > 1:
        ratio_ok = False
check(ratio_ok, "사진 비율은 0~1")


# ============================================================================
print("③ 정답 균형")
# ============================================================================
rate = ml["label"].mean()                         # 1 의 비율
check(rate > 0.15 and rate < 0.5, "추천(1) 비율 " + str(round(rate * 100)) + "% — 너무 한쪽으로 쏠리지 않음")
print("        연도별 추천 비율:", ml.groupby("year")["label"].mean().round(2).to_dict())

per_year = ml.groupby(["spot_id", "year"])["label"].sum()     # 관광지·연도마다 추천 달 수
check(per_year.min() >= 1, "관광지·연도마다 추천 달이 최소 1개 (가장 붐빈 달 = 100점이니까)")


# ============================================================================
print("④ 커닝(데이터 누수) 점검")
# ============================================================================
# 상관계수: 두 칸이 얼마나 같이 움직이나 (-1 ~ 1, 0이면 관계 없음)
corr = ml[HINTS + ["score"]].corr()["score"].drop("score").abs().sort_values(ascending=False)
top_name = corr.index[0]
top_value = round(corr.iloc[0], 2)
check(corr.max() < 0.8, "점수와 너무 똑같이 움직이는 힌트 없음 (가장 높은 것: " + top_name + " " + str(top_value) + ")")
check("visitors" not in HINTS and "score" not in HINTS, "visitors·score는 힌트 목록에 없음")


# ============================================================================
print("⑤ 학습/시험 나누기")
# ============================================================================
train = ml[ml["year"] <= 2023]
test = ml[ml["year"] >= 2024]
test_rate = len(test) / len(ml)
check(test_rate > 0.2, "시험 비율 " + str(round(test_rate * 100)) + "%")

new_spots = set(test["spot_id"]) - set(train["spot_id"])    # 시험에만 있는 관광지 (set 끼리 빼기)
check(len(new_spots) < 10, "시험에만 나오는 관광지 " + str(len(new_spots)) + "곳")


print("\n힌트와 점수의 관계(상관계수, 0에 가까우면 관계 약함):")
print(ml[HINTS + ["score"]].corr()["score"].drop("score").round(2).sort_values())
