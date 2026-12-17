# 시간 순서 검증과 랜덤 탐색
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import RandomizedSearchCV, PredefinedSplit

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]
X_predict = predict[X_COLS]

# 정답 1: np.where 조건으로 2023년은 0, 나머지는 -1 설정 / PredefinedSplit(fold) 생성 / 0은 검증, -1은 항상 훈련
fold = np.where(train["year"] == 2023, 0, -1)
cv = PredefinedSplit(fold)
# 정답 끝
# 정답 2: RandomizedSearchCV에 나무 80개의 모델과 max_features 후보 0.5, 1.0 및 min_samples_leaf 후보 3, 10 지정 / n_iter=4, cv=cv, scoring=음수 MAE, random_state=42 / fit 후 최적 모델 선택
search = RandomizedSearchCV(RandomForestRegressor(n_estimators=80, random_state=42, n_jobs=2),
    {"max_features": [0.5, 1.0], "min_samples_leaf": [3, 10]}, n_iter=4,
    cv=cv, scoring="neg_mean_absolute_error", random_state=42)
search.fit(X_train, y_train)
model = search.best_estimator_
# 정답 끝
print("검증 MAE:", -search.best_score_, "최적 설정:", search.best_params_)
# 정답 3: 학습된 모델의 predict로 X_test와 X_predict 예측 / evaluate_reg에 y_test와 시험 예측 전달
pred_test = model.predict(X_test)
pred_future = model.predict(X_predict)
scores = evaluate_reg(y_test, pred_test)
# 정답 끝
# 정답 4: save_result에 결과 경로, 모델명, 회귀, X_COLS, 학습 모델, test/predict 표, 성적, 시험값, 미래값을 순서대로 전달
save_result(RESULT, "RandomForest_CV", "회귀", X_COLS, model, test, predict, scores, pred_test, pred_future, memo="profile_experimental; 2023 시간 검증")
# 정답 끝
# 생각하기: 시험 점수가 좋아도 미래 여행 만족도까지 예측할 수 있을까요?
