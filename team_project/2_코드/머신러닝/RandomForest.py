# RandomForest.py — 랜덤 포레스트 연습용 (분류 + 회귀). 결과 파일은 저장하지 않고 성적만 출력
# 실행: 2_코드\머신러닝 폴더에서  python RandomForest.py
#  저장까지 하려면 맨 아래 save_result 두 줄의 # 을 지우세요. 팀 대표 모델은 RandomForest_CV.py
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor   # 나무 여러 그루가 투표하는 모델
from 공통 import load_data, evaluate_cls,save_result, evaluate_reg, X_COLS

MY_NAME = "심승기"               # ← 내 이름
MODEL_NAME = "랜덤포레스트"      # ← 모델 이름 (성적표에 남음)

# ① 데이터 읽기 (공통)
train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지

# ② 분류: 추천(1)인가 아닌가(0)?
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
reg = RandomForestRegressor(n_estimators=450, min_samples_leaf=20, random_state=100)
reg.fit(X_train, train["score"])                 # 공부하기 (문제지, 점수)
pred_reg = reg.predict(X_test)                   # 시험 보기 → 점수

# ④ 채점
scores_cls = evaluate_cls(test["label"], pred_cls, prob_cls)
scores_reg = evaluate_reg(test["score"], pred_reg)
print(scores_cls)
print(scores_reg)

# ⑤ (선택) 저장 — predict 표(297곳 × 12달)에도 점수를 매겨서 같이 저장
predict_prob = clf.predict_proba(X_predict)[:, 1]     # 추천 확률
predict_score = reg.predict(X_predict)                # 예상 점수
# from 공통 import save_result
# save_result(MY_NAME, MODEL_NAME, "분류", scores_cls, predict, predict_prob, memo="나무 450그루, 잎 최소 20")
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, predict_score, memo="나무 450그루, 잎 최소 20")
