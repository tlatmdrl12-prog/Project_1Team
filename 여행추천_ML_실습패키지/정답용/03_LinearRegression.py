# 선형회귀: fit과 predict 기본 흐름
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]
X_predict = predict[X_COLS]

# 정답 1: make_pipeline에 StandardScaler와 LinearRegression 객체를 순서대로 전달 / 데이터의 단위 차이를 줄이고 선형 회귀 준비
model = make_pipeline(StandardScaler(), LinearRegression())
# 정답 끝
# 정답 2: model.fit에 X_train과 y_train을 넣어 학습
model.fit(X_train, y_train)
# 정답 끝
# 정답 3: 학습된 모델의 predict로 X_test와 X_predict 예측 / evaluate_reg에 y_test와 시험 예측 전달
pred_test = model.predict(X_test)
pred_future = model.predict(X_predict)
scores = evaluate_reg(y_test, pred_test)
# 정답 끝
# 정답 4: save_result에 결과 경로, 모델명, 회귀, X_COLS, 학습 모델, test/predict 표, 성적, 시험값, 미래값을 순서대로 전달
save_result(RESULT, "LinearRegression", "회귀", X_COLS, model, test, predict, scores, pred_test, pred_future, memo="profile_experimental 24개; 선형회귀")
# 정답 끝
# 생각하기: 시험 점수가 좋아도 미래 여행 만족도까지 예측할 수 있을까요?
