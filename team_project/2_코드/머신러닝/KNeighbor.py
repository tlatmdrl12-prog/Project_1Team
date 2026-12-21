# KNeighbor.py — K-최근접 이웃(회귀)으로 붐빔 점수 예측
# 실행: 2_코드\머신러닝 폴더에서  python KNeighbor.py
#  '비슷한 관광지·달' K개의 점수 평균으로 예측. 거리 계산 전에 힌트 크기를 맞춤(StandardScaler)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsRegressor
from sklearn.model_selection import GridSearchCV
from 공통 import load_data, evaluate_reg, save_result, X_COLS

MY_NAME = "1팀"         # ← 내 이름
MODEL_NAME = "KNN"      # ← 모델 이름 (성적표에 남음)

# ① 데이터 읽기 (공통)
train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# ② 시험해 볼 설정들 (이름 앞의 'kneighborsregressor__' 는 파이프라인 안 모델 이름)
param_grid_reg = {
    "kneighborsregressor__n_neighbors": [3, 5, 7, 11, 15, 21, 31, 51],  # 이웃 수
    "kneighborsregressor__weights": ["uniform", "distance"],            # 가까운 이웃에 가중치를 줄지
    "kneighborsregressor__p": [1, 2],                                   # 1=맨해튼, 2=유클리드 거리
}

reg = make_pipeline(StandardScaler(), KNeighborsRegressor())
grid_reg = GridSearchCV(reg, param_grid_reg, cv=5,
                        scoring="neg_mean_absolute_error", n_jobs=-1)
grid_reg.fit(X_train, train["score"])
reg = grid_reg.best_estimator_

print("회귀 최적 파라미터:", grid_reg.best_params_)
print(f"교차검증 MAE: {-grid_reg.best_score_:.2f}")

# ③ 채점 → 저장
scores_reg = evaluate_reg(test["score"], reg.predict(X_test))
print("회귀 평가:", scores_reg)
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, reg.predict(X_predict))
