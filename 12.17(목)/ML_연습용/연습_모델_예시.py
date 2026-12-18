# 연습_모델_예시.py — 분류와 회귀를 한 번에
from 공통 import load_data, evaluate_cls, evaluate_reg, X_COLS
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

train, test, predict = load_data()
X_train, X_test = train[X_COLS], test[X_COLS]

clf = RandomForestClassifier(n_estimators=300, class_weight=___, random_state=42)
reg = RandomForestRegressor(n_estimators=300, random_state=42)

clf.fit(X_train, train[___])     # 분류 정답 칸 (0/1)
reg.fit(X_train, train[___])     # 회귀 정답 칸 (0~100)

pred_cls = clf.predict(X_test)
prob_cls = clf.___(X_test)[:, 1]  # 1일 확률을 주는 함수
pred_reg = reg.predict(X_test)

print(evaluate_cls(test["label"], pred_cls, prob_cls))
print(evaluate_reg(test["score"], pred_reg))

# [생각해보기]
# - class_weight="balanced" 를 빼면 재현율이 어떻게 변할까?
# - predict 와 predict_proba 는 무엇이 다를까?
# - [:, 1] 에서 1 대신 0 을 쓰면 무슨 값일까?
