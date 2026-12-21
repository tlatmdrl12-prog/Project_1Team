# RandomForest_CV.py — 팀 대표 모델. 랜덤 포레스트 회귀 + 설정 자동 탐색
# 실행: 2_코드\머신러닝 폴더에서  python RandomForest_CV.py   (몇 분 걸림)
# 결과: 결과\예측_1팀_랜덤포레스트CV_회귀.csv → 19_최종_전처리.py 가 'ML 방문 시기'로 사용
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor   # 나무 여러 그루가 투표하는 모델
from sklearn.model_selection import RandomizedSearchCV, PredefinedSplit
from 공통 import load_data, evaluate_cls, evaluate_reg, save_result, X_COLS

MY_NAME = "1팀"                    # ← 내 이름
MODEL_NAME = "랜덤포레스트CV"      # ← 모델 이름 (성적표에 남음)

# ① 데이터 읽기 (공통)
train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# ② 분류(참고용, 저장 안 함): 추천(1)인가 아닌가(0)?
clf = RandomForestClassifier(
    n_estimators=450,           # 나무 450그루
    min_samples_leaf=20,        # 나뭇잎 하나에 최소 20줄 (너무 자세히 외우지 않게)
    class_weight="balanced",    # 추천(1)이 28%로 적어서 1을 더 신경 쓰게
    random_state=100,           # 실행할 때마다 같은 결과가 나오게
)
clf.fit(X_train, train["label"])                 # 공부하기 (문제지, 정답)
pred_cls = clf.predict(X_test)                   # 시험 보기 → 0 또는 1
prob_cls = clf.predict_proba(X_test)[:, 1]       # 1일 확률 (0~1)

# ③ 회귀: 붐빔 점수는 몇 점? (0~100)
# 검증은 train 안에서만: 2021~2022로 공부 → 2023으로 채점
# (test로 튜닝하면 시험 문제 보고 공부하는 셈이라 성적이 부풀려짐)
fold = np.where(train["year"] == 2023, 0, -1)    # 0 = 검증용 줄, -1 = 늘 학습용 줄

param_grid = {
    "max_features":     [0.3, 0.5, 0.7, 1.0],    # 나무마다 볼 힌트 비율 (가장 중요)
    "min_samples_leaf": [3, 5, 10, 20, 40],      # 잎 최소 줄 수
    "max_depth":        [None, 10, 15, 20],      # 나무 깊이 제한
    "max_samples":      [0.5, 0.7, None],        # 나무마다 쓸 데이터 비율
}
search = RandomizedSearchCV(                     # 위 조합 중 40개를 골라 시험
    RandomForestRegressor(n_estimators=500, random_state=42, n_jobs=1),
    param_grid,
    n_iter=40,
    scoring="neg_mean_absolute_error",
    cv=PredefinedSplit(fold),
    random_state=42,
    n_jobs=1,
    verbose=1,
)
search.fit(X_train, train["score"])              # 공부하기 (문제지, 점수)
print("최적 설정 :", search.best_params_)
print("검증(2023)MAE:", round(-search.best_score_, 3))

reg = search.best_estimator_                     # 가장 좋은 설정으로 다시 학습된 모델
pred_reg = reg.predict(X_test)                   # 시험 보기 → 점수

# ④ 채점
scores_cls = evaluate_cls(test["label"], pred_cls, prob_cls)
scores_reg = evaluate_reg(test["score"], pred_reg)
print(scores_cls)
print(scores_reg)

# ⑤ 저장 — predict 표(297곳 × 12달)에 예상 점수를 매겨서 결과 폴더에 저장
predict_score = reg.predict(X_predict)
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, predict_score, memo="나무 500그루, 설정 40개 탐색(2023 검증)")
