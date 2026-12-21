# ============================================================================
#  STEP 8. 분류: "이 달에 이 관광지를 추천할까? (1 / 0)"
# ============================================================================
#  학습 = 2021~2023년,  시험 = 2024~2025년  (과거로 공부해서 미래를 맞히는지 보기)
#  만드는 파일: 3_결과/8_분류_추천확률.csv  (297곳 × 12달 추천 확률)
#
#  [실행] 2_코드 폴더에서:  python 8_분류모델_시작코드.py
#
#  [머신러닝 순서]  공부하기 fit → 시험 보기 predict → 채점하기
# ============================================================================

from pathlib import Path
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_score

AFTER = Path(__file__).parent.parent / "3_결과"
ml = pd.read_csv(AFTER / "6_학습데이터.csv")
grid = pd.read_csv(AFTER / "6_예측용_표.csv")

HINTS = ["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach",
         "temp", "rain", "sun", "snow_days"]


# ============================================================================
# ① 문제지(X)와 정답(y) 나누기
# ============================================================================
train = ml[ml["year"] <= 2023]       # 학습용
test = ml[ml["year"] >= 2024]        # 시험용

X_train = train[HINTS]               # 학습 문제지
y_train = train["label"]             # 학습 정답
X_test = test[HINTS]                 # 시험 문제지
y_test = test["label"]               # 시험 정답


# ============================================================================
# ② 모델 3개 만들기
# ============================================================================
#   찍기          : 항상 많은 쪽(0)으로 답함 → 이것보다 못하면 의미 없음
#   로지스틱 회귀 : 가장 기본 모델 (숫자 크기를 맞추려고 StandardScaler 를 먼저)
#   랜덤 포레스트 : 나무(규칙) 여러 개가 투표하는 모델
#   class_weight="balanced" : 추천(1)이 28%로 적어서, 1을 더 신경 쓰게 함
dummy = DummyClassifier(strategy="most_frequent")
logistic = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=20,
                            class_weight="balanced", random_state=42)

model_names = ["찍기(항상 0)", "로지스틱 회귀", "랜덤 포레스트"]
models = [dummy, logistic, rf]


# ============================================================================
# ③ 모델마다 공부 → 시험 → 채점
# ============================================================================
rows = []
for i in range(len(models)):
    name = model_names[i]
    model = models[i]

    model.fit(X_train, y_train)                  # 공부하기
    pred = model.predict(X_test)                 # 시험 보기 (0 또는 1)
    prob = model.predict_proba(X_test)[:, 1]     # 1일 확률 ([:, 1] = 두 번째 칸 = '1' 의 확률)

    row = {}
    row["모델"] = name
    row["정확도"] = accuracy_score(y_test, pred)                    # 전체 중 맞힌 비율
    row["정밀도"] = precision_score(y_test, pred, zero_division=0)  # '추천'이라 한 것 중 진짜 추천
    row["재현율"] = recall_score(y_test, pred)                      # 진짜 추천 중 찾아낸 비율
    row["F1"] = f1_score(y_test, pred)                              # 정밀도·재현율의 균형
    row["AUC"] = roc_auc_score(y_test, prob)                        # 0.5=찍기, 1=완벽
    rows.append(row)

result = pd.DataFrame(rows).round(3)
print("시험(2024~2025) 성적")
print(result.to_string(index=False))


# ============================================================================
# ④ 가장 좋은 모델(랜덤 포레스트)이 중요하게 본 힌트
# ============================================================================
importance = pd.Series(rf.feature_importances_, index=HINTS)
importance = importance.sort_values(ascending=False).round(3)
print("\n랜덤 포레스트가 중요하게 본 힌트:")
print(importance)


# ============================================================================
# ⑤ 처음 보는 관광지도 맞힐까?
# ============================================================================
#  관광지를 5묶음으로 나눠서, 한 묶음씩 빼고 공부 → 뺀 묶음으로 시험 (5번 반복)
#  입장객 자료가 없는 관광지에도 점수를 매길 거라 이 점수가 중요해요
auc = cross_val_score(rf, ml[HINTS], ml["label"], groups=ml["spot_id"],
                      cv=GroupKFold(5), scoring="roc_auc")
print("\n처음 보는 관광지 AUC:", round(auc.mean(), 3), " (5번 시험:", list(auc.round(3)), ")")


# ============================================================================
# ⑥ 전체 데이터로 다시 공부한 뒤, 297곳 × 12달에 추천 확률 매기기
# ============================================================================
rf.fit(ml[HINTS], ml["label"])
grid["recommend_prob"] = rf.predict_proba(grid[HINTS])[:, 1].round(3)

out = grid[["spot_id", "spot", "region", "month", "recommend_prob"]]
out.to_csv(AFTER / "8_분류_추천확률.csv", index=False, encoding="utf-8-sig")

print("\n예시) 4월에 추천 확률이 높은 곳 5개:")
april = grid[grid["month"] == 4]
top5 = april.sort_values("recommend_prob", ascending=False).head(5)
print(top5[["spot", "region", "recommend_prob"]].to_string(index=False))
