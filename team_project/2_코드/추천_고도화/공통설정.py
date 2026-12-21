"""추천 고도화 코드들이 같이 쓰는 설정과 '데이터 읽기' 함수

다른 파일에서 이렇게 씁니다:
    from 공통설정 import read_sheet, OUT_DIR
    rag = read_sheet("rag_문서")
"""
from pathlib import Path
import pandas as pd

# ── 폴더 위치 ──────────────────────────────────────────────
HERE = Path(__file__).resolve().parent            # 이 파일이 있는 폴더 (2_코드/추천_고도화)
TEAM = HERE.parents[1]                            # 프로젝트 맨 위 폴더 (team_project)
DATA_FILE = TEAM / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"   # 머신러닝·RAG 공용 최종 파일

OUT_DIR = HERE / "결과"                            # 이 폴더의 코드가 만든 결과가 모이는 곳
CACHE_DIR = OUT_DIR / "캐시"                       # 엑셀 시트를 CSV로 저장해 두는 곳 (두 번째부터 빠름)
OUT_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)

META_FILE = OUT_DIR / "관광지_메타_보완.csv"        # 태그보완.py 가 만듦
CROWD_FILE = OUT_DIR / "월별_붐빔예측.csv"           # 모델_재비교.py 가 만듦
WEIGHT_FILE = OUT_DIR / "결합_가중치.json"          # 점수결합.py 가 만듦


def read_sheet(name):
    """최종 엑셀의 시트 하나를 표(DataFrame)로 읽어 줌.

    엑셀은 읽는 데 오래 걸려서, 처음 한 번 읽은 뒤 CSV로 저장해 두고
    다음부터는 CSV를 읽습니다. (엑셀이 바뀌면 결과/캐시 폴더를 지우세요)
    """
    cache = CACHE_DIR / f"{name}.csv"
    if cache.exists():
        return pd.read_csv(cache, encoding="utf-8-sig")
    df = pd.read_excel(DATA_FILE, sheet_name=name)
    df.to_csv(cache, index=False, encoding="utf-8-sig")
    return df
