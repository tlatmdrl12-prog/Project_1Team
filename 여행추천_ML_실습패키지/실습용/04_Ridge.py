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

# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: scaler와 Ridge를 파이프라인으로 만들기
# 큰 힌트: alpha 후보 0.1, 1, 10, 100을 ridge__alpha라는 키로 설정
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: GridSearchCV에 base와 params, scoring="neg_mean_absolute_error", cv=time_cv(train) 전달
# 큰 힌트: fit으로 학습 후 best_estimator_로 최적 모델 받기
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("최적 alpha:", search.best_params_)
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
