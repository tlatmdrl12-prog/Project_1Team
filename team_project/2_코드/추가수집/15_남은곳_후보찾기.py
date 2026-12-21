"""TourAPI 번호(content_id)를 아직 못 찾은 관광지를 이름으로 검색해서 후보를 보여 줍니다.

실행:  python 15_남은곳_후보찾기.py
결과:  data/output/15_남은곳_후보.csv

사용법:
  1. 결과 파일에서 관광지마다 맞는 후보 한 줄을 고릅니다 (이름과 주소, 거리(km)를 보고 판단).
  2. 고른 줄을 data/input/manual_mapping.csv 맨 아래에 같은 열 순서로 붙여 넣습니다.
  3. python 00_prepare.py --online  →  02, 06, 07, 13, 14 순서로 다시 실행합니다.
"""
import math
import pandas as pd
import collector as c

# 정식 이름으로 검색이 안 될 때 함께 검색해 볼 짧은 이름
EXTRA_WORDS = {
    "사려니숲길": ["사려니숲", "사려니"],
    "산막이옛길": ["산막이"],
    "정선레일바이크": ["레일바이크", "정선레일"],
    "제주동문시장": ["동문시장", "동문재래시장"],
    "제주올레길": ["제주올레", "올레"],
    "허브아일랜드": ["허브아일랜드"],
    "환선굴": ["환선굴"],
    "헤이리예술마을": ["헤이리", "헤이리마을", "파주 헤이리"],
    "홍대거리": ["홍대", "홍대 걷고싶은거리", "홍익대학교"],
}


def distance_km(lat1, lon1, lat2, lon2):
    """두 좌표 사이 거리(km). 좌표가 비어 있으면 빈칸."""
    try:
        a, b, x, y = map(math.radians, map(float, (lat1, lon1, lat2, lon2)))
    except (TypeError, ValueError):
        return ""
    h = math.sin((x - a) / 2) ** 2 + math.cos(a) * math.cos(x) * math.sin((y - b) / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(min(1, h))), 2)


c.BUDGET = 100  # 이 스크립트가 쓸 수 있는 최대 호출 수
mapping = c.read_csv(c.OUT / "00_spot_mapping.csv")
left = mapping[mapping.match_status != "matched"]
print(f"아직 못 찾은 관광지: {len(left)}곳")

rows = []
for s in left.to_dict("records"):
    words = [s["spot"], *EXTRA_WORDS.get(s["spot"], [])]
    seen = set()
    for word in dict.fromkeys(words):
        try:
            found = c.public_pages("KorService2", "searchKeyword2", {"keyword": word},
                                   c.key("TOUR_API_KEY"), rows=100, max_pages=2, ttl=30 * 86400)
        except RuntimeError as e:
            print(f"  {s['spot']} / '{word}' 검색 실패: {e}")
            continue
        for f in found:
            if f.get("contentid") in seen:
                continue
            seen.add(f.get("contentid"))
            rows.append({
                "spot_id": s["spot_id"], "spot": s["spot"], "검색어": word,
                "content_id": f.get("contentid", ""), "content_type_id": f.get("contenttypeid", ""),
                "matched_title": f.get("title", ""), "address": f.get("addr1", ""),
                "ldong_regn": f.get("lDongRegnCd", ""), "ldong_signgu": f.get("lDongSignguCd", ""),
                "distance_km": distance_km(s["lat"], s["lon"], f.get("mapy"), f.get("mapx")),
                "match_basis": "수동 검수(키워드 검색)",
            })
    print(f"  {s['spot']}: 후보 {len(seen)}개")

result = pd.DataFrame(rows)
if not result.empty:
    # 관광지별로 가까운 후보가 위에 오도록 정렬 (좌표가 틀린 관광지도 있어 거리만 믿지는 말 것)
    result["_d"] = pd.to_numeric(result["distance_km"], errors="coerce")
    result = result.sort_values(["spot_id", "_d"]).drop(columns="_d")
c.save("15_남은곳_후보.csv", result,
       ["spot_id", "spot", "검색어", "content_id", "content_type_id", "matched_title", "address",
        "ldong_regn", "ldong_signgu", "distance_km", "match_basis"])
print(f"실제 HTTP 호출: {c.CALLS}회 → data/output/15_남은곳_후보.csv 에서 맞는 줄을 골라 manual_mapping.csv에 추가하세요.")
