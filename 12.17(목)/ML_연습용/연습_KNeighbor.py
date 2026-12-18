# 연습_KNeighbor.py — 크기 맞추기 + KNN
from 공통 import load_data, evaluate_reg, X_COLS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsRegressor
from sklearn.model_selection import GridSearchCV

train, test, predict = load_data()
X_train, y_train = train[X_COLS], train["score"]

model = make_pipeline(___(), KNeighborsRegressor())   # 크기 맞추는 도구

candidates = {
    "kneighborsregressor__n_neighbors": [___],        # 이웃 수 후보
}
search = GridSearchCV(model, candidates, cv=5, scoring="neg_mean_absolute_error")
search.fit(X_train, y_train)
print(search.best_params_)
print(evaluate_reg(test["score"], search.best_estimator_.predict(test[X_COLS])))

# [생각해보기]
# - 설정 이름 앞에 왜 'kneighborsregressor__' 가 붙을까?
# - n_neighbors=1 이면 어떤 일이 생길까? 300 이면?
# - StandardScaler 를 빼고 돌려서 MAE 를 비교해 보기
