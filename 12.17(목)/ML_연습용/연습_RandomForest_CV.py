# 연습_RandomForest_CV.py — 연도로 나눠 검증하기 (시간 오래 걸려요 → n_iter 작게!)
import numpy as np
from 공통 import load_data, evaluate_reg, X_COLS
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import RandomizedSearchCV, PredefinedSplit

train, test, predict = load_data()
X_train, y_train = train[X_COLS], train["score"]

# 2023년 줄은 0(미니 시험), 나머지는 -1(항상 공부)
fold = np.where(train["year"] == ___, 0, -1)

search = RandomizedSearchCV(
    RandomForestRegressor(n_estimators=100, random_state=42),
    {"max_features": [0.3, 0.5, 1.0], "min_samples_leaf": [3, 10, 20]},
    n_iter=___,                          # 몇 개 조합만 시험할지 (연습은 5 정도)
    scoring="neg_mean_absolute_error",
    cv=PredefinedSplit(___),
    random_state=42,
)
search.fit(X_train, y_train)
print(search.best_params_, round(-search.best_score_, 2))
print(evaluate_reg(test["score"], search.best_estimator_.predict(test[X_COLS])))

# [생각해보기]
# - 왜 test(2024~2025)로 설정을 고르면 안 될까?
# - 왜 무작위 5겹 대신 '2023년'으로 미니 시험을 볼까? (힌트: 미래 예측)
# - GridSearchCV 와 RandomizedSearchCV 는 무엇이 다를까?
