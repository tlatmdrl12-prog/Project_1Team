import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score
from 공통 import load_data, evaluate_reg, save_result, X_COLS

MY_NAME = "1팀"
MODEL_NAME = "선형회귀"

train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# 표준화 + 선형 회귀 (표준화는 계수끼리 크기를 비교하려고 넣음)
reg = make_pipeline(StandardScaler(), LinearRegression())

# 참고용: train 안에서 5겹 교차검증 MAE
cv_mae = -cross_val_score(reg, X_train, train["score"],
                          cv=5, scoring="neg_mean_absolute_error").mean()
print(f"교차검증 MAE: {cv_mae:.2f}")

# 학습 → test 채점 → 저장
reg.fit(X_train, train["score"])
scores_reg = evaluate_reg(test["score"], reg.predict(X_test))
print("회귀 평가:", scores_reg)
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, reg.predict(X_predict))

# 발표용: 힌트별 계수 (힌트가 1표준편차 늘 때 점수가 몇 점 변하는지)
coef = pd.Series(reg[-1].coef_, index=X_COLS).sort_values()
print(coef.round(2))