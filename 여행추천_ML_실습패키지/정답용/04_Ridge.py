# 릿지 회귀: 규제 세기 선택
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GridSearchCV

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]
X_predict = predict[X_COLS]

# 정답 1: scaler와 Ridge를 파이프라인으로 만들기 / alpha 후보 0.1, 1, 10, 100을 ridge__alpha라는 키로 설정
base = make_pipeline(StandardScaler(), Ridge())
params = {"ridge__alpha": [0.1, 1, 10, 100]}
# 정답 끝
# 정답 2: GridSearchCV에 base와 params, scoring="neg_mean_absolute_error", cv=time_cv(train) 전달 / fit으로 학습 후 best_estimator_로 최적 모델 받기
search = GridSearchCV(base, params, scoring="neg_mean_absolute_error", cv=time_cv(train))
search.fit(X_train, y_train)
model = search.best_estimator_
# 정답 끝
print("최적 alpha:", search.best_params_)
# 정답 3: 학습된 모델의 predict로 X_test와 X_predict 예측 / evaluate_reg에 y_test와 시험 예측 전달
pred_test = model.predict(X_test)
pred_future = model.predict(X_predict)
scores = evaluate_reg(y_test, pred_test)
# 정답 끝
# 정답 4: save_result에 결과 경로, 모델명, 회귀, X_COLS, 학습 모델, test/predict 표, 성적, 시험값, 미래값을 순서대로 전달
save_result(RESULT, "Ridge", "회귀", X_COLS, model, test, predict, scores, pred_test, pred_future, memo="profile_experimental; 2023 검증으로 alpha 선택")
# 정답 끝
# 생각하기: 시험 점수가 좋아도 미래 여행 만족도까지 예측할 수 있을까요?
