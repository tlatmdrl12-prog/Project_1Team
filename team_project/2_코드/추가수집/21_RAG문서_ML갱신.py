# ============================================================================
#  21_RAG문서_ML갱신.py
#  손으로 검수한 5_RAG\data\RAG 문서.xlsx 의 'ML 방문 시기' 줄만 최신 예측으로 바꾸기
# ============================================================================
#
#  왜 필요한가?
#     RAG 문서.xlsx 는 태그·소개글을 손으로 더 고친 파일이라 19_최종_전처리.py 결과로 덮어쓰면 안 됨.
#     그래서 머신러닝을 다시 돌린 뒤에는 이 코드로 '방문 시기 참고(ML 예측 ...)' 한 줄만 바꿈.
#
#  실행 순서:  RandomForest_CV.py → 19_최종_전처리.py → 이 파일 → (5_RAG) elasticsearch_insert.py
#  실행:      python 21_RAG문서_ML갱신.py
#  백업:      실행 전 파일을 RAG 문서_백업_날짜.xlsx 로 복사해 둠
# ============================================================================
import re
import shutil
from datetime import date
from pathlib import Path

import openpyxl                     # 엑셀 서식을 그대로 두고 칸 값만 바꾸려고 사용
import pandas as pd

TEAM = Path(__file__).resolve().parents[2]
ML_FILE = TEAM / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"     # 19단계 결과
RAG_FILE = TEAM / "5_RAG" / "data" / "RAG 문서.xlsx"

# 1) 관광지별 한적한 달 / 붐비는 달 (19단계가 계산해 둔 값)
spot = pd.read_excel(ML_FILE, sheet_name="관광지").set_index("spot")

# 2) 백업
backup = RAG_FILE.with_name(f"RAG 문서_백업_{date.today():%Y%m%d}.xlsx")
if not backup.exists():
    shutil.copy(RAG_FILE, backup)
    print("백업:", backup.name)

# 3) document 칸에서 '방문 시기 참고(ML 예측 ...)' 줄만 바꾸기
wb = openpyxl.load_workbook(RAG_FILE)
ws = wb.active
header = [c.value for c in ws[1]]
col_spot = header.index("spot") + 1
col_doc = header.index("document") + 1

changed = 0
for row in range(2, ws.max_row + 1):
    name = ws.cell(row, col_spot).value
    if name not in spot.index or pd.isna(spot.at[name, "한적한달_ML"]):
        continue
    new_line = (f"방문 시기 참고(ML 예측, 실제 혼잡도 아님): "
                f"한적한 달 {spot.at[name, '한적한달_ML']} / 붐비는 달 {spot.at[name, '붐비는달_ML']}")
    cell = ws.cell(row, col_doc)
    new_doc = re.sub(r"방문 시기 참고\(ML 예측[^\n]*", lambda m: new_line, str(cell.value))
    if new_doc != cell.value:
        cell.value = new_doc
        changed += 1

wb.save(RAG_FILE)
print(f"완료: {changed}곳의 ML 방문 시기 줄을 바꿈 → {RAG_FILE}")
print("Elasticsearch 에 반영하려면 5_RAG 에서 python elasticsearch_insert.py")
