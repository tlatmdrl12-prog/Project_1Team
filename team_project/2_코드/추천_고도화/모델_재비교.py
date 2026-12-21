"""[2-1단계] 의사결정나무(DT)와 랜덤포레스트(RF)를 '같은 방법'으로 다시 비교

예전 문제: DT는 랜덤 KFold(연도가 섞임), RF는 연도 기반 검증 → 공정한 비교가 아니었음
이번 규칙 (두 모델 똑같이):
  - 튜닝 : train(2021~2023) 안에서 2021~2022로 공부 → 2023으로 채점 (PredefinedSplit)
  - 시험 : test(2024~2025)로 MAE(평균 오차, 작을수록 좋음)와 R²(1에 가까울수록 좋음) 계산
  - 힌트 : 팀 공통 X_COLS 30칸 (머신러닝/공통.py 와 같은 칸)
  - 대표 모델로 뽑힌 모델은 2021~2025 전체로 다시 공부해서 297곳 × 12달 붐빔점수를 예측

실행:  python 모델_재비교.py   (1~3분 정도 걸려요)
결과:  결과/모델_재비교.csv, 결과/월별_붐빔예측.csv
"""
import sys
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, PredefinedSplit
from sklearn.metrics import mean_absolute_error, r2_score
from 공통설정 import read_sheet, TEAM, OUT_DIR, CROWD_FILE

sys.path.insert(0, str(TEAM / "2_코드" / "머신러닝"))
from 공통 import X_COLS                                   # 팀이 같이 쓰는 힌트 30칸

# ── ① 데이터 읽기 ──
train = read_sheet("train")
test = read_sheet("test")
predict = read_sheet("predict")
print(f"학습 {len(train)}줄(2021~2023) / 시험 {len(test)}줄(2024~2025) / 예측표 {len(predict)}줄")

# 튜닝용 나누기: 2023년 줄은 채점용(0), 나머지는 공부용(-1)
fold = PredefinedSplit(np.where(train["year"] == 2023, 0, -1))

# ── ② 두 모델 튜닝 (같은 검증 방법) ──
dt_search = GridSearchCV(
    DecisionTreeRegressor(random_state=42),
    {"max_depth": [3, 4, 5, 6, 8, 10, None], "min_samples_leaf": [1, 5, 10, 20, 50]},
    scoring="neg_mean_absolute_error", cv=fold, n_jobs=-1,
)
rf_search = RandomizedSearchCV(
    RandomForestRegressor(n_estimators=500, random_state=42, n_jobs=-1),
    {"max_features": [0.3, 0.5, 0.7, 1.0], "min_samples_leaf": [3, 5, 10, 20, 40],
     "max_depth": [None, 10, 15, 20], "max_samples": [0.5, 0.7, None]},
    n_iter=40, scoring="neg_mean_absolute_error", cv=fold, random_state=42,
)

rows, models = [], {}
for name, search in [("의사결정나무", dt_search), ("랜덤포레스트", rf_search)]:
    print(f"\n[{name}] 튜닝 중...")
    search.fit(train[X_COLS], train["score"])
    pred = search.best_estimator_.predict(test[X_COLS])     # 2024~2025 시험
    rows.append({
        "모델": name,
        "검증MAE(2023)": round(-search.best_score_, 2),
        "시험MAE(2024~25)": round(mean_absolute_error(test["score"], pred), 2),
        "시험R2(2024~25)": round(r2_score(test["score"], pred), 3),
        "최적설정": str(search.best_params_),
    })
    models[name] = search
    print("  최적설정:", search.best_params_)

result = pd.DataFrame(rows)
result.to_csv(OUT_DIR / "모델_재비교.csv", index=False, encoding="utf-8-sig")
print("\n" + result.drop(columns="최적설정").to_string(index=False))

# ── ③ 대표 모델 고르기: '검증(2023) MAE'가 더 작은 모델 ──
# 시험(2024~25) 점수로 고르면 시험 문제를 보고 고르는 셈이라, 고르기는 검증 점수로 하고
# 시험 점수는 '최종 성적표'로만 씁니다.
best_name = result.sort_values("검증MAE(2023)").iloc[0]["모델"]
print(f"\n대표 모델: {best_name} (검증 MAE가 더 작음)")

# ── ④ 대표 모델을 2021~2025 전체로 다시 공부 → 297곳 × 12달 예측 ──
all_years = pd.concat([train, test])
final_model = models[best_name].best_estimator_
final_model.fit(all_years[X_COLS], all_years["score"])
crowd = predict[["spot_id", "spot", "region", "month"]].rename(columns={"month": "월"})
crowd["붐빔점수"] = np.clip(final_model.predict(predict[X_COLS]), 0, 100).round(1)   # 0~100, 높을수록 붐빔
crowd["모델"] = best_name
crowd.to_csv(CROWD_FILE, index=False, encoding="utf-8-sig")
print(f"저장: {CROWD_FILE} ({len(crowd)}줄)")
