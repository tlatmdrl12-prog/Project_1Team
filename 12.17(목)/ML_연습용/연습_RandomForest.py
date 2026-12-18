# 연습_RandomForest.py — 랜덤 포레스트 회귀
from 공통 import load_data, evaluate_reg, save_result, X_COLS
from sklearn.ensemble import RandomForestRegressor

train, test, predict = load_data()
X_train, y_train = train[X_COLS], train["score"]
X_test, y_test = test[X_COLS], test["score"]

model = RandomForestRegressor(
    n_estimators=___,        # 나무 몇 그루? (예: 100, 300, 450)
    min_samples_leaf=___,    # 잎 최소 몇 줄? (예: 1, 5, 20)
    random_state=100,
)
model.fit(___, ___)
scores = evaluate_reg(y_test, model.predict(___))

save_result("내이름", "랜덤포레스트_연습", "회귀", scores, predict,
            model.predict(predict[___]), memo="")

# [생각해보기]
# - min_samples_leaf 를 1 로 하면 MAE 가 좋아질까 나빠질까? 직접 바꿔 보기
# - 나무를 10그루 / 1000그루로 바꾸면 점수와 시간이 어떻게 변할까?
# - random_state 를 지우고 두 번 돌리면 결과가 같을까?
