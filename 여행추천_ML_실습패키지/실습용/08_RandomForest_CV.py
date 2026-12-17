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

# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: np.where 조건으로 2023년은 0, 나머지는 -1 설정
# 큰 힌트: PredefinedSplit(fold) 생성
# 큰 힌트: 0은 검증, -1은 항상 훈련
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: RandomizedSearchCV에 나무 80개의 모델과 max_features 후보 0.5, 1.0 및 min_samples_leaf 후보 3, 10 지정
# 큰 힌트: n_iter=4, cv=cv, scoring=음수 MAE, random_state=42
# 큰 힌트: fit 후 최적 모델 선택
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("검증 MAE:", -search.best_score_, "최적 설정:", search.best_params_)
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
