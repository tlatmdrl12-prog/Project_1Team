# 월별 붐빔 예측 데이터(엑셀) → React 화면용 public/monthly.json 만들기
#
# 실행:  E:\team_project\.venv\Scripts\python.exe make_monthly_json.py   (8_react 폴더에서)
#
# 읽는 곳: 3_결과\최종데이터\최종_ML_RAG_데이터.xlsx 의 '월별_추천' 시트
#          (2026-12-19: 예전 루트 최종_ML_RAG_결과_v3.xlsx(12/17) 대신 최신 파일 하나로 통일)
#          (관광지 297곳 x 12개월, '예상붐빔점수' = 머신러닝이 예측한 붐빔 점수)
# 만드는 것: public/monthly.json  →  { "관광지명": [1월, 2월, ..., 12월], ... }
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent                     # 8_react 폴더
EXCEL = HERE.parent / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"   # 머신러닝·RAG 공용 최신 파일
OUT = HERE / "public" / "monthly.json"

# 1) 엑셀에서 필요한 칸 3개만 읽기
df = pd.read_excel(EXCEL, sheet_name="월별_추천", usecols=["spot", "월", "예상붐빔점수"])

# 2) 관광지마다 1월~12월 점수를 순서대로 모으기
monthly = {}
for spot, group in df.groupby("spot"):
    group = group.sort_values("월")
    scores = [round(float(v), 1) for v in group["예상붐빔점수"]]
    if len(scores) == 12:                                   # 12개월이 다 있는 곳만
        monthly[spot] = scores

# 3) JSON 파일로 저장 (한글 그대로)
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(monthly, ensure_ascii=False), encoding="utf-8")
print(f"완료: 관광지 {len(monthly)}곳 → {OUT}")
