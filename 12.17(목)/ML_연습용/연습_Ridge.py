# 연습_Ridge.py — 규제(벌칙) 세기 고르기
from 공통 import load_data, evaluate_reg, evaluate_cls, X_COLS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.model_selection import GridSearchCV

train, test, predict = load_data()
X_train, X_test = train[X_COLS], test[X_COLS]

# 회귀
reg = GridSearchCV(make_pipeline(StandardScaler(), Ridge()),
                   {"ridge__alpha": [___]}, cv=5, scoring="neg_mean_absolute_error")
reg.fit(X_train, train["score"])
print("alpha:", reg.best_params_)
print(evaluate_reg(test["score"], reg.predict(X_test)))

# 분류
clf = GridSearchCV(make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=500)),
                   {"logisticregression__C": [___]}, cv=5, scoring=___)   # 팀 분류 기준 = AUC
clf.fit(X_train, train["label"])
print("C:", clf.best_params_)
print(evaluate_cls(test["label"], clf.predict(X_test), clf.predict_proba(X_test)[:, 1]))

# [생각해보기]
# - Ridge 의 alpha 를 키우면 벌칙이 세질까 약해질까? 로지스틱의 C 는?
# - 1등 alpha 가 0.001 이면 Lineer.py(선형 회귀)와 결과가 비슷할까?
