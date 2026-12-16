from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, LinearRegression
from Common import load_data, evaluate_reg, X_COLS

clf = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=500))
reg = make_pipeline(StandardScaler(), LinearRegression(), Ridge())

train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# 하이퍼파라미터 탐색 범위
param_grid = {
    "ridge__alpha": [0.001, 0.01, 0.1, 1, 10, 100, 1000]
}

# 최적의 파라미터 탐색
grid = GridSearchCV(
    reg,
    param_grid,
    cv=5,
    scoring="neg_mean_squared_error",
    n_jobs=-1
)

# 모델 학습
grid.fit(X_train, train["score"])

reg = grid.best_estimator_

print("최적 파라미터:", grid.best_params_)

reg.fit(X_train, train["score"])                 # 공부하기 (문제지, 점수)
pred_reg = reg.predict(X_test)                   # 시험 보기 → 점수

scores_reg = evaluate_reg(test["score"], pred_reg)
predict_score = reg.predict(X_predict)

print("평가 결과:", scores_reg)