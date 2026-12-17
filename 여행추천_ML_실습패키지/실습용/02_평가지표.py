# MAE, RMSE, R²를 직접 계산하고 기준선 만들기
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

train, test, predict = load_data()
# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: mean()으로 학습 score 평균 구하기
# 큰 힌트: np.full(시험 행수, 평균)으로 모든 시험 행에 같은 점수 예측
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
y_true = test["score"].to_numpy()
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: 실제값-예측값 오차 계산
# 큰 힌트: np.abs(...).mean()은 MAE
# 큰 힌트: np.sqrt((오차 ** 2).mean())은 RMSE
# 큰 힌트: R²는 1 - 잔차제곱합
# 큰 힌트: 실제값과 실제 평균 차이의 제곱합
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("직접 계산:", mae, rmse, r2)
scores = evaluate_reg(y_true, pred)
print("라이브러리 계산:", scores)
assert np.allclose([mae, rmse, r2], [scores["MAE"], scores["RMSE"], scores["R2"]])
RESULT.mkdir(exist_ok=True)
pd.DataFrame([{"모델": "평균기준선", "종류": "회귀", "독립변수수": 0, **scores}]).to_csv(RESULT / "성적_평균기준선.csv", index=False, encoding="utf-8-sig")
# 생각하기: 기준선보다 성적이 나쁜 모델을 사용할 이유가 있을까?
