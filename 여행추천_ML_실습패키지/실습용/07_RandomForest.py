# 랜덤포레스트 회귀: 나무 여러 개로 방문수요 예측
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.ensemble import RandomForestRegressor

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]
X_predict = predict[X_COLS]

# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: RandomForestRegressor 객체 생성
# 큰 힌트: n_estimators=150, min_samples_leaf=3, random_state=42, n_jobs=2로 지정
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: fit으로 훈련 X_train과 y_train 학습
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 3: 직접 작성할 부분 =====
# 큰 힌트: model.predict(X_test)를 pred_test에, model.predict(X_predict)를 pred_future에 저장
# 큰 힌트: evaluate_reg(y_test, pred_test)의 반환값을 scores에 저장
raise NotImplementedError("실습 3: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 4: 직접 작성할 부분 =====
# 큰 힌트: save_result(RESULT, 모델명_문자열, "회귀", X_COLS, model, test, predict, scores, pred_test, pred_future) 형태로 작성
raise NotImplementedError("실습 4: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# 생각하기: 시험 점수가 좋아도 미래 여행 만족도까지 예측할 수 있을까요?
