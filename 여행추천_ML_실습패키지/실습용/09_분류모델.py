# 고수요 여부 분류: RF와 로지스틱 회귀 비교
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GridSearchCV

train, test, predict = load_data()
validate_features(X_COLS, train, test, predict)
# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: X는 24개 독립변수
# 큰 힌트: y는 회귀 score가 아니라 label
# 큰 힌트: 시험과 예측 X도 생성
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: RandomForestClassifier 나무 150, min_samples_leaf=3, class_weight="balanced", random_state=42, n_jobs=2
# 큰 힌트: fit 실행
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
lr = GridSearchCV(make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced")),
    {"logisticregression__C": [0.01, 0.1, 1, 10]}, scoring="roc_auc", cv=time_cv(train))
lr.fit(X_train, y_train)
print("최적 C:", lr.best_params_)
for name, model in [("RF_분류", rf), ("LogisticRegression", lr.best_estimator_)]:
    # ===== 실습 3: 직접 작성할 부분 =====
    # 큰 힌트: predict로 0/1 예측
    # 큰 힌트: predict_proba(X)[:, 1]로 클래스1 확률
    # 큰 힌트: 시험과 미래 각각 만들기
    # 큰 힌트: evaluate_cls에 실제, 예측, 확률 전달
    raise NotImplementedError("실습 3: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
    # ===== 실습 끝 =====
    save_result(RESULT, name, "분류", X_COLS, model, test, predict, scores,
                pred_test, pred_future, test_prob=prob_test, future_prob=prob_future,
                memo="고수요 70점 기준; 개인 만족도 아님")
# 생각하기: 정확도와 AUC의 차이는 무엇인가요?
