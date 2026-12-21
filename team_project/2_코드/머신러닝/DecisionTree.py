# DecisionTree.py — 의사결정나무(회귀)로 붐빔 점수 예측
# 실행: 2_코드\머신러닝 폴더에서  python DecisionTree.py
#  1) 설정 조합을 바꿔 가며 5겹 교차검증으로 가장 좋은 설정 찾기 (GridSearchCV)
#  2) 그 설정으로 test(2024~2025) 채점 → 결과 폴더에 저장
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import GridSearchCV, KFold
from 공통 import load_data, save_result, X_COLS, evaluate_reg

MY_NAME = "1팀"
MODEL_NAME = "의사결정나무CV"

train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# 시험해 볼 설정들 (7 × 5 × 3 = 105가지)
param_grid_reg = {
    "max_depth":         [3, 4, 5, 6, 8, 10, None],   # 나무 깊이
    "min_samples_leaf":  [1, 5, 10, 20, 50],          # 잎 하나에 최소 몇 줄
    "min_samples_split": [2, 10, 20],                 # 가지를 나누려면 최소 몇 줄
}
gs_reg = GridSearchCV(
    DecisionTreeRegressor(random_state=42),
    param_grid_reg,
    scoring="neg_mean_absolute_error",   # MAE는 작을수록 좋아서 음수로 계산됨
    cv=KFold(n_splits=5, shuffle=True, random_state=42),
    n_jobs=-1,
)
gs_reg.fit(X_train, train["score"])

print("베스트 파라미터:", gs_reg.best_params_)
print(f"교차검증 MAE: {-gs_reg.best_score_:.2f}")   # 부호를 뒤집어서 출력

model_reg = gs_reg.best_estimator_      # 가장 좋은 설정으로 train 전체를 다시 학습한 모델
scores_reg = evaluate_reg(test["score"], model_reg.predict(X_test))
print(scores_reg)
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, model_reg.predict(X_predict))
