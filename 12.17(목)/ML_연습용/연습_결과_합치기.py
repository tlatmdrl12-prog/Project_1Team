# 연습_결과_합치기.py — 결과 CSV 모아서 1등 찾기 (pandas 연습)
from pathlib import Path
import pandas as pd

결과폴더 = Path(__file__).parent / "결과"

성적_목록 = []
for 파일 in 결과폴더.glob(___):            # 힌트: "성적_*.csv"
    표 = pd.read_csv(파일)
    표["파일이름"] = 파일.stem.replace("성적_", "")
    성적_목록.___(표)                      # 목록에 추가하는 함수

성적 = pd.___(성적_목록)                   # 여러 표를 위아래로 붙이는 함수
회귀 = 성적[성적["종류"] == ___]
회귀 = 회귀.sort_values(___)               # 무엇 기준으로 줄 세울까?
print(회귀[["이름", "모델", "MAE", "R2"]])
print("1등:", 회귀["파일이름"].iloc[___])

# [생각해보기]
# - sort_values 에 ascending=False 를 주면 1등이 바뀔까?
# - 분류 결과도 순위를 매기려면 무엇을 기준으로 해야 할까? (힌트: AUC, 큰 게 좋음)
# - 최종표에서 '60점 이상 = 추천'과 공통.py 의 '70점' 기준이 다른데, 어느 게 맞을까?
