# MAE, RMSE, R²를 직접 계산하고 기준선 만들기
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

train, test, predict = load_data()
# 정답 1: mean()으로 학습 score 평균 구하기 / np.full(시험 행수, 평균)으로 모든 시험 행에 같은 점수 예측
baseline = train["score"].mean()
pred = np.full(len(test), baseline)
# 정답 끝
y_true = test["score"].to_numpy()
# 정답 2: 실제값-예측값 오차 계산 / np.abs(...).mean()은 MAE / np.sqrt((오차 ** 2).mean())은 RMSE / R²는 1 - 잔차제곱합 / 실제값과 실제 평균 차이의 제곱합
error = y_true - pred
mae = np.abs(error).mean()
rmse = np.sqrt((error ** 2).mean())
r2 = 1 - (error ** 2).sum() / ((y_true - y_true.mean()) ** 2).sum()
# 정답 끝
print("직접 계산:", mae, rmse, r2)
scores = evaluate_reg(y_true, pred)
print("라이브러리 계산:", scores)
assert np.allclose([mae, rmse, r2], [scores["MAE"], scores["RMSE"], scores["R2"]])
RESULT.mkdir(exist_ok=True)
pd.DataFrame([{"모델": "평균기준선", "종류": "회귀", "독립변수수": 0, **scores}]).to_csv(RESULT / "성적_평균기준선.csv", index=False, encoding="utf-8-sig")
# 생각하기: 기준선보다 성적이 나쁜 모델을 사용할 이유가 있을까?
