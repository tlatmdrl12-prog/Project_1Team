# 연습_DecisionTree.py — GridSearchCV 로 설정 자동 찾기
from 공통 import load_data, evaluate_reg, X_COLS
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import GridSearchCV, KFold

train, test, predict = load_data()
X_train, y_train = train[X_COLS], train["score"]

candidates = {
    "max_depth": [___],            # 후보 몇 개 적어 보기 (예: 3, 5, None)
    "min_samples_leaf": [___],
}
search = GridSearchCV(
    DecisionTreeRegressor(random_state=42),
    candidates,
    scoring="neg_mean_absolute_error",
    cv=KFold(n_splits=___, shuffle=True, random_state=42),
)
search.fit(X_train, y_train)

print("고른 설정:", search.___)    # 1등 설정이 들어 있는 속성
model = search.___                 # 1등 모델이 들어 있는 속성
print(evaluate_reg(test["score"], model.predict(test[X_COLS])))

# [생각해보기]
# - 후보가 4개 × 3개이고 5겹이면 모델을 몇 번 학습할까?
# - scoring 에 왜 'neg'(음수)가 붙을까?
# - max_depth=None 이 1등이면 과적합일 가능성은?
