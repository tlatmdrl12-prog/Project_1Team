from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.model_selection import GridSearchCV
from 공통 import load_data, evaluate_cls, evaluate_reg, save_result, X_COLS

MY_NAME = "내이름"

train, test, predict = load_data()
X_train, X_test, X_predict = train[X_COLS], test[X_COLS], predict[X_COLS]

# ── 회귀: Ridge (alpha가 아주 작으면 선형 회귀와 거의 같음) ──
reg = make_pipeline(StandardScaler(), Ridge())
grid_reg = GridSearchCV(
    reg,
    {"ridge__alpha": [0.001, 0.01, 0.1, 1, 10, 100, 1000]},
    cv=5,
    scoring="neg_mean_absolute_error",   # 팀 기준 MAE
    n_jobs=-1,
)
grid_reg.fit(X_train, train["score"])
reg = grid_reg.best_estimator_           # 이미 train 전체로 다시 학습된 상태

print("회귀 최적 파라미터:", grid_reg.best_params_)
print(f"교차검증 MAE: {-grid_reg.best_score_:.2f}")

scores_reg = evaluate_reg(test["score"], reg.predict(X_test))
print("회귀 평가:", scores_reg)
save_result(MY_NAME, "Ridge회귀", "회귀", scores_reg, predict, reg.predict(X_predict))

'''
# ── 분류: 로지스틱 회귀 (C가 작을수록 규제가 강함) ──
clf = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=500))
grid_clf = GridSearchCV(
    clf,
    {"logisticregression__C": [0.001, 0.01, 0.1, 1, 10, 100]},
    cv=5,
    scoring="roc_auc",                   # 팀 기준 AUC
    n_jobs=-1,
)
grid_clf.fit(X_train, train["label"])
clf = grid_clf.best_estimator_

print("분류 최적 파라미터:", grid_clf.best_params_)
print(f"교차검증 AUC: {grid_clf.best_score_:.3f}")

scores_clf = evaluate_cls(test["label"],
                          clf.predict(X_test),
                          clf.predict_proba(X_test)[:, 1])
print("분류 평가:", scores_clf)
save_result(MY_NAME, "로지스틱회귀", "분류", scores_clf, predict,
            clf.predict_proba(X_predict)[:, 1])
'''