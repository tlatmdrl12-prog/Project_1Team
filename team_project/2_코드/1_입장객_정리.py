# ============================================================================
#  STEP 1. 입장객 엑셀 16개 → 표 하나로 합치기
# ============================================================================
#  읽는 파일 : 1_원본/입장객/*.xls  (시·도별 주요관광지점 입장객 통계)
#  만드는 파일: 3_결과/1_월별_입장객.csv
#              칸 = region(지역), gungu(군구), place(관광지), year(연도), month(월), visitors(방문객수)
#
#  [실행] 2_코드 폴더에서:  python 1_입장객_정리.py
#
#  [처음 보는 말]
#     표(DataFrame) : 엑셀 시트처럼 줄과 칸이 있는 데이터. pandas 가 다뤄요.
#     리스트 [ ]    : 여러 값을 순서대로 담는 상자.        예) [1, 2, 3]
#     딕셔너리 { }  : "이름: 값" 짝을 담는 상자.           예) {"서울특별시": "서울"}
# ============================================================================

from pathlib import Path    # 폴더·파일 위치를 다루는 도구
import pandas as pd         # 표를 다루는 도구

DATA = Path(__file__).parent.parent / "1_원본"     # 원본 폴더 (이 파일의 한 단계 위 폴더 안)
AFTER = Path(__file__).parent.parent / "3_결과"    # 결과 폴더

# 시·도 이름을 짧게 바꾸는 표  ("긴 이름": "짧은 이름")
SIDO = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
        "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
        "강원특별자치도": "강원", "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북",
        "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주",
        "광주광역시": "광주", "전라남도": "전남"}    # 광주·전남은 '전남광주통합' 파일 안의 이름

all_tables = []     # 조각 표들을 모아 둘 빈 리스트

# "입장객" 폴더의 .xls 파일을 하나씩 꺼내기
xls_files = sorted((DATA / "입장객").glob("*.xls"))
for file in xls_files:
    x = pd.read_excel(file, header=None, dtype=str)   # 엑셀을 표로 읽기 (모든 칸을 글자로)

    month_names = x.iloc[1]        # 둘째 줄(0부터 세서 1번)에 '2020년 01월' 같은 달 이름이 있음
    body = x.iloc[2:].copy()       # 셋째 줄부터가 실제 숫자

    # 엑셀에서 '셀 병합'된 칸은 맨 위만 값이 있고 아래는 비어 있음 → 위 값으로 채우기(ffill)
    body[0] = body[0].ffill()      # 0번 칸: 시도
    body[1] = body[1].ffill()      # 1번 칸: 군구
    body[2] = body[2].ffill()      # 2번 칸: 관광지

    body = body[body[3] == "합계"] # 3번 칸이 '합계'인 줄만 남기기 (내국인·외국인 줄은 버림)

    # 칸을 하나씩 보면서, 달 이름이 있는 칸만 꺼내기
    for col in month_names.index:
        name = str(month_names[col])               # 예) '2020년 01월'
        if "년" not in name or "월" not in name:   # 달 칸이 아니면
            continue                               # 건너뛰기

        t = body[[0, 1, 2, col]].copy()            # 시도·군구·관광지 + 그 달 방문객 칸만
        t.columns = ["sido", "gungu", "place", "visitors"]   # 칸 이름 붙이기
        t["year"] = int(name[0:4])                 # '2020년 01월' 의 0~3번째 글자 → 2020
        t["month"] = int(name[6:8])                # '2020년 01월' 의 6~7번째 글자 → 1
        all_tables.append(t)                       # 조각 표를 리스트에 넣기

df = pd.concat(all_tables, ignore_index=True)      # 조각 표들을 위아래로 이어 붙여 표 1개로

# 글자 '1,234' → 숫자 1234 ('-' 처럼 숫자가 아니면 빈칸(NaN)이 됨)
df["visitors"] = df["visitors"].str.replace(",", "")
df["visitors"] = pd.to_numeric(df["visitors"], errors="coerce")

# 지역 이름 통일: '서울특별시' → '서울'  (위의 SIDO 표로 바꾸기)
df["region"] = df["sido"].map(SIDO)

df = df[["region", "gungu", "place", "year", "month", "visitors"]]   # 필요한 칸만, 이 순서로
df.to_csv(AFTER / "1_월별_입장객.csv", index=False, encoding="utf-8-sig")   # 엑셀에서 한글이 안 깨지게 utf-8-sig

# 결과 확인
place_count = len(df[["region", "gungu", "place"]].drop_duplicates())   # 겹치지 않는 관광지 수
print("관광지 수:", place_count)
print("줄 수:", len(df), "/ 빈칸:", df["visitors"].isna().sum())
print(df.head())     # 앞의 5줄 보기
