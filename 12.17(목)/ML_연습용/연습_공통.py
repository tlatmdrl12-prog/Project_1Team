# 연습_공통.py — 채점 함수를 내 손으로 만들어 보기
# (실행해도 다른 파일에 영향 없어요. 진짜 공통.py 는 그대로 두세요)

from sklearn.metrics import mean_absolute_error, r2_score

y_true = [80, 50, 30, 90]     # 진짜 점수
y_pred = [70, 55, 40, 85]     # 내 모델 점수

# 1) MAE 를 sklearn 없이 직접 계산해 보기
#    MAE = |진짜 - 예측| 의 평균
diffs = []
for t, p in zip(y_true, y_pred):
    diffs.append(___)          # 힌트: abs()
my_mae = ___                   # 힌트: sum(diffs) / len(diffs)

print("내가 만든 MAE :", my_mae)
print("sklearn MAE  :", mean_absolute_error(y_true, y_pred))

# 2) 채점 함수로 만들어 보기
def evaluate_reg(y_true, y_pred):
    scores = {}
    scores["MAE"] = round(___, 3)
    scores["R2"] = round(___, 3)
    return ___

print(evaluate_reg(y_true, y_pred))

# [생각해보기]
# - MAE 는 작을수록 좋을까, 클수록 좋을까? R2 는?
# - X_COLS 에 score 나 visitors 를 넣으면 왜 '커닝'일까?
# - load_data() 가 표를 3개(train/test/predict) 돌려주는 이유는?
