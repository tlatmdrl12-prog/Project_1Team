# KNN 회귀: 스케일링과 이웃 수
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GridSearchCV

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]
X_predict = predict[X_COLS]

# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: make_pipeline에 StandardScaler와 KNeighborsRegressor를 넣기
# 큰 힌트: kneighborsregressor__n_neighbors 후보 5, 15, 30
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: GridSearchCV에서 MAE 최소화, time_cv(train) 사용
# 큰 힌트: fit 후 최적 모델 꺼내기
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("최적 이웃 수:", search.best_params_)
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
