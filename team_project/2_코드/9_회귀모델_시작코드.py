# ============================================================================
#  STEP 9. 회귀: "이 달 붐빔 점수(0~100)는 몇 점일까?"
# ============================================================================
#  분류는 1/0만 맞히지만, 회귀는 점수 자체를 맞혀요 → 순위 매기기에 편함
#  학습 = 2021~2023년,  시험 = 2024~2025년
#  만드는 파일: 3_결과/9_회귀_예상점수.csv  (297곳 × 12달 예상 점수)
#
#  [실행] 2_코드 폴더에서:  python 9_회귀모델_시작코드.py
# ============================================================================

from pathlib import Path
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, f1_score

AFTER = Path(__file__).parent.parent / "3_결과"
ml = pd.read_csv(AFTER / "6_학습데이터.csv")
grid = pd.read_csv(AFTER / "6_예측용_표.csv")

HINTS = ["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach",
         "temp", "rain", "sun", "snow_days"]


# ============================================================================
# ① 문제지(X)와 정답(y) 나누기 — 이번 정답은 점수(score)
# ============================================================================
train = ml[ml["year"] <= 2023]
test = ml[ml["year"] >= 2024]

X_train = train[HINTS]
y_train = train["score"]
X_test = test[HINTS]
y_test = test["score"]


# ============================================================================
# ② 모델 3개 만들기
# ============================================================================
#   찍기(평균 점수) : 항상 학습 데이터의 평균 점수로 답함
#   선형 회귀       : 힌트마다 가중치를 곱해서 더하는 가장 기본 모델
#   랜덤 포레스트   : 나무(규칙) 여러 개의 답을 평균내는 모델
dummy = DummyRegressor(strategy="mean")
linear = LinearRegression()
rf = RandomForestRegressor(n_estimators=300, min_samples_leaf=20, random_state=42)

model_names = ["찍기(평균 점수)", "선형 회귀", "랜덤 포레스트"]
models = [dummy, linear, rf]


# ============================================================================
# ③ 모델마다 공부 → 시험 → 채점
# ============================================================================
rows = []
for i in range(len(models)):
    name = model_names[i]
    model = models[i]

    model.fit(X_train, y_train)                 # 공부하기
    pred = model.predict(X_test)                # 시험 보기 (점수)

    row = {}
    row["모델"] = name
    row["MAE"] = mean_absolute_error(y_test, pred)            # 평균 몇 점 틀렸나 (작을수록 좋음)
    row["RMSE"] = mean_squared_error(y_test, pred) ** 0.5     # 크게 틀린 것에 벌점 더 (작을수록 좋음)
    row["R2"] = r2_score(y_test, pred)                        # 0=찍기 수준, 1=완벽
    row["F1(70점↑)"] = f1_score(test["label"], pred >= 70)    # 예상 점수 70↑ 을 추천으로 보면?
    rows.append(row)

print("시험(2024~2025) 성적")
print(pd.DataFrame(rows).round(3).to_string(index=False))


# ============================================================================
# ④ 70점 기준은 분류용이라 회귀 점수에는 조금 높을 수 있음 → 기준을 바꿔 보기
# ============================================================================
pred = rf.predict(X_test)
print("\n추천 기준 점수를 바꾸면 F1이 어떻게 달라지나:")
for cut in [50, 55, 60, 65, 70]:
    f1 = f1_score(test["label"], pred >= cut)
    print("  ", cut, "점 이상 추천 → F1", round(f1, 3))


# ============================================================================
# ⑤ 전체 데이터로 다시 공부 → 297곳 × 12달 예상 점수
# ============================================================================
rf.fit(ml[HINTS], ml["score"])
grid["pred_score"] = rf.predict(grid[HINTS]).round(1)

out = grid[["spot_id", "spot", "region", "month", "pred_score"]]
out.to_csv(AFTER / "9_회귀_예상점수.csv", index=False, encoding="utf-8-sig")

print("\n예시) 10월 예상 점수가 높은 곳 5개:")
october = grid[grid["month"] == 10]
top5 = october.sort_values("pred_score", ascending=False).head(5)
print(top5[["spot", "region", "pred_score"]].to_string(index=False))
