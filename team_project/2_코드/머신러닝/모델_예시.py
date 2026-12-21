# ============================================================================
#  모델_예시.py — 공통.py 를 쓰는 개인 코드 예시
# ============================================================================
#  [내 파일 만들기]
#     1) 이 파일을 복사해서 '모델_내이름.py' 로 저장 (이 머신러닝 폴더 안에)
#     2) MY_NAME, MODEL_NAME 바꾸기
#     3) "내 마음대로" 부분에서 모델을 바꾸거나 설정을 바꿔 보기
#     4) 실행:  python 모델_내이름.py
#
#  ①, ②, ③ 이 붙은 줄(공통 함수)은 지우지 말고 꼭 쓰세요.
#  분류만 맡았다면 회귀 부분은 지워도 되고, 반대도 마찬가지예요.
# ============================================================================

# 공통.py 에서 함수와 힌트 칸 이름 가져오기
from 공통 import load_data, evaluate_cls, evaluate_reg, save_result, X_COLS

# 이번에 쓸 모델 가져오기 (랜덤 포레스트: 나무 여러 그루가 투표해서 답을 정하는 모델)
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

MY_NAME = "예시"                 # ← 내 이름
MODEL_NAME = "랜덤포레스트"      # ← 모델 이름 (성적표에 남음)


# ① 데이터 읽기 (공통)
train, test, predict = load_data()

X_train = train[X_COLS]          # 학습용 문제지 (힌트 30칸)
X_test = test[X_COLS]            # 시험용 문제지
X_predict = predict[X_COLS]      # 점수 매길 문제지


# ============================================================================
#  여기부터 내 마음대로 ─────────────────────────────────────────────────
# ============================================================================

# ── 분류: 이 달에 추천할까? (1 / 0) ──
clf = RandomForestClassifier(
    n_estimators=300,           # 나무 300그루
    min_samples_leaf=20,        # 나뭇잎 하나에 최소 20줄 (너무 자세히 외우지 않게)
    class_weight="balanced",    # 추천(1)이 28%로 적어서 1을 더 신경 쓰게
    random_state=42,            # 실행할 때마다 같은 결과가 나오게
)
clf.fit(X_train, train["label"])                 # 공부하기 (문제지, 정답)

pred_cls = clf.predict(X_test)                   # 시험 보기 → 0 또는 1
prob_cls = clf.predict_proba(X_test)[:, 1]       # 1일 확률 (0~1)

# ── 회귀: 붐빔 점수는 몇 점? (0~100) ──
reg = RandomForestRegressor(
    n_estimators=300,
    min_samples_leaf=20,
    random_state=42,
)
reg.fit(X_train, train["score"])                 # 공부하기 (문제지, 점수)

pred_reg = reg.predict(X_test)                   # 시험 보기 → 점수

# ============================================================================
#  여기까지 내 마음대로 ─────────────────────────────────────────────────
# ============================================================================


# ② 채점 (공통)
scores_cls = evaluate_cls(test["label"], pred_cls, prob_cls)
scores_reg = evaluate_reg(test["score"], pred_reg)

# ③ 저장 (공통) — predict 표에도 점수를 매겨서 같이 저장
predict_prob = clf.predict_proba(X_predict)[:, 1]     # 297곳 × 12달 추천 확률
predict_score = reg.predict(X_predict)                # 297곳 × 12달 예상 점수

save_result(MY_NAME, MODEL_NAME, "분류", scores_cls, predict, predict_prob, memo="나무 300그루, 잎 최소 20")
save_result(MY_NAME, MODEL_NAME, "회귀", scores_reg, predict, predict_score, memo="나무 300그루, 잎 최소 20")


# ============================================================================
#  [참고] 다른 모델로 바꿔 보기 — 위의 clf, reg 줄을 아래처럼 바꾸면 돼요
# ============================================================================
#
#  ※ StandardScaler: 숫자 크기를 맞춰 주는 도구.
#    로지스틱 회귀·KNN 처럼 숫자 크기에 민감한 모델은 make_pipeline 으로 같이 묶어 쓰세요.
#
#  [로지스틱 회귀 / 선형 회귀] 가장 기본 모델
#     from sklearn.pipeline import make_pipeline
#     from sklearn.preprocessing import StandardScaler
#     from sklearn.linear_model import LogisticRegression, LinearRegression
#     clf = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
#     reg = make_pipeline(StandardScaler(), LinearRegression())
#
#  [결정 나무] 스무고개처럼 질문을 이어 가며 답 찾기
#     from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
#     clf = DecisionTreeClassifier(max_depth=5, class_weight="balanced", random_state=42)
#     reg = DecisionTreeRegressor(max_depth=5, random_state=42)
#
#  [KNN] 가장 비슷한 이웃 k개의 답을 따라가기
#     from sklearn.pipeline import make_pipeline
#     from sklearn.preprocessing import StandardScaler
#     from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
#     clf = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=15))
#     reg = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=15))
#
#  [그래디언트 부스팅] 앞 나무가 틀린 것을 다음 나무가 고쳐 나가기
#     from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
#     clf = HistGradientBoostingClassifier(class_weight="balanced", random_state=42)
#     reg = HistGradientBoostingRegressor(random_state=42)
