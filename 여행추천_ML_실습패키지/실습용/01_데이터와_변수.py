# 데이터 읽기 + 독립변수와 종속변수 이해
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 연습.공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: load_data()가 반환하는 세 표를 train, test, predict에 순서대로 받기
# 큰 힌트: validate_features에 X_COLS와 세 표 넣어서 검사
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("독립변수 24개:", X_COLS)
print("학습 기간:", sorted(train.year.unique()))
print("시험 기간:", sorted(test.year.unique()))
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: train[X_COLS]로 X_train 생성
# 큰 힌트: train["score"]로 y_train 생성
# 큰 힌트: 시험 X_test, y_test도 같은 방법
# 큰 힌트: predict에는 정답이 없으므로 X_predict만 추출
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print(X_train.shape, y_train.shape, X_test.shape, X_predict.shape)
print(X_train.head())
print("고수요 label 비율:", train["label"].value_counts(normalize=True))
RESULT.mkdir(exist_ok=True)
pd.DataFrame({"독립변수": X_COLS, "결측수": X_train.isna().sum().values}).to_csv(RESULT / "독립변수_점검.csv", index=False, encoding="utf-8-sig")
# 생각하기: visitors를 X에 넣으면 왜 답을 미리 보는 셈일까?
