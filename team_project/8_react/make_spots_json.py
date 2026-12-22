# 관광지 상세 정보(엑셀) → React 화면용 public/spots.json 만들기
#
# 실행 (8_react 폴더에서):
#   ..\.venv\Scripts\python.exe make_spots_json.py            ← 엑셀만 사용 (사진 1장씩)
#   ..\.venv\Scripts\python.exe make_spots_json.py --photos   ← 관광공사 API 로 사진을 더 받아옴 (약 5분, 키 필요)
#
# 읽는 곳: 3_결과\최종데이터\최종_ML_RAG_데이터.xlsx 의 '관광지' 시트 (297곳)
#          (2026-12-19: 루트 v3 파일 대신 최신 파일로 통일. --photos 없이 돌리면 예전 spots.json 의 사진은 그대로 둠)
# 만드는 것: public/spots.json → { "관광지명": { lat, lon, address, photos: [...], hours, ... }, ... }
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent                     # 8_react 폴더
EXCEL = HERE.parent / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"   # 머신러닝·RAG 공용 최신 파일
OUT = HERE / "public" / "spots.json"


def text(v):
    """엑셀 빈칸(NaN)은 빈 글자로 바꿔 줌"""
    return "" if pd.isna(v) else str(v).strip()


def more_photos(content_id):
    """관광공사 API(detailImage2)로 사진 주소 목록을 받아옴. 실패하면 빈 목록"""
    sys.path.append(str(HERE.parent / "7_realtime"))
    import realtime_api as ra                               # 키 읽기·호출은 기존 코드 그대로 사용
    try:
        items = ra._call(ra.TOUR + "KorService2/detailImage2",
                         {"_type": "json", "MobileOS": "ETC", "MobileApp": "TourRec",
                          "contentId": content_id, "imageYN": "Y", "numOfRows": 10}, "tour")
        return [it["originimgurl"] for it in items if it.get("originimgurl")]
    except Exception as e:
        print("  사진 못 받음:", content_id, type(e).__name__)
        return []


df = pd.read_excel(EXCEL, sheet_name="관광지")

# 테마는 손으로 더 검수한 5_RAG\data\RAG 문서.xlsx 것을 우선 사용 (검색 결과와 화면 태그를 똑같이)
RAG_DOC = HERE.parent / "5_RAG" / "data" / "RAG 문서.xlsx"
if RAG_DOC.exists():
    rag_theme = pd.read_excel(RAG_DOC).set_index("spot")["테마"]
    df["테마"] = df["spot"].map(rag_theme).fillna(df["테마"])
use_api = "--photos" in sys.argv

# 예전에 --photos 로 받아 둔 사진이 있으면 다시 받지 않고 그대로 씀
old_photos = {}
if OUT.exists():
    for name, info in json.loads(OUT.read_text(encoding="utf-8")).items():
        old_photos[name] = info.get("photos", [])

spots = {}
for i, row in df.iterrows():
    photos = [text(row["대표사진"])] if text(row["대표사진"]) else []
    if use_api and text(row["content_id"]):
        for url in more_photos(int(row["content_id"])):
            if url not in photos:
                photos.append(url)
        print(f"{i + 1}/{len(df)} {row['spot']} 사진 {len(photos)}장")
    elif len(old_photos.get(row["spot"], [])) > len(photos):
        photos = old_photos[row["spot"]]

    spots[row["spot"]] = {
        "lat": float(row["lat"]),
        "lon": float(row["lon"]),
        "address": text(row["주소"]),
        "photos": photos[:8],                               # 최대 8장
        "theme": text(row["테마"]),
        "season": text(row["제철달"]),
        "quiet_months": text(row["한적한달_ML"]),
        "busy_months": text(row["붐비는달_ML"]),
        "hours": text(row["운영시간"]),
        "closed": text(row["휴무일"]),
        "fee": text(row["입장료"]),
        "parking": text(row["주차"]),
        "tel": text(row["문의처"]),
        "homepage": text(row["홈페이지"]),
        "indoor": text(row["실내"]) == "Y",
        "free": text(row["무료"]) == "Y",
        "pet": text(row["반려동물_동반"]),
        "wheelchair": text(row["무장애_출입로"]),
        "toilet": text(row["무장애_화장실"]),
        "stroller": text(row["유모차대여"]) == "Y",
    }

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(spots, ensure_ascii=False), encoding="utf-8")
print(f"완료: 관광지 {len(spots)}곳 → {OUT}")
