# ============================================================================
#  build_spots.py — 관광지 297곳의 실시간 조회용 표(spots_realtime.csv) 만들기
# ============================================================================
#  ※ 12/22 에 새로 만든 파일입니다. (12/18 원본과 내용이 조금 다를 수 있음)
#  실행 : python build_spots.py      (보통은 다시 할 필요 없음, 인터넷·설치 필요 없음)
#  읽는 파일 : 1_원본, 2_코드, 3_결과 에 이미 있는 CSV 3개
# ============================================================================
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# 중기예보 구역코드 : 시도 → (날씨 구역, 기온 대표 도시)
# 기온은 시도마다 대표 도시 1곳을 씁니다. (예: 충남·세종은 대전 기온)
MID_CODES = {
    "서울": ("11B00000", "11B10101"), "인천": ("11B00000", "11B20201"), "경기": ("11B00000", "11B20601"),
    "충북": ("11C10000", "11C10301"), "대전": ("11C20000", "11C20401"), "세종": ("11C20000", "11C20401"),
    "충남": ("11C20000", "11C20401"), "전북": ("11F10000", "11F10201"), "광주": ("11F20000", "11F20501"),
    "전남": ("11F20000", "11F20401"), "대구": ("11H10000", "11H10701"), "경북": ("11H10000", "11H10501"),
    "부산": ("11H20000", "11H20201"), "울산": ("11H20000", "11H20101"), "경남": ("11H20000", "11H20701"),
    "제주": ("11G00000", "11G00201"),
}
GANGWON_WEST = ("11D10000", "11D10301")          # 강원 영서 (춘천 기온)
GANGWON_EAST = ("11D20000", "11D20501")          # 강원 영동 (강릉 기온)
EAST_CITIES = ["강릉시", "동해시", "삼척시", "속초시", "양양군", "태백시"]

# 집중률 API 의 이름 후보가 여러 개인 곳은 직접 하나를 골랐습니다.
# 빈 글("")은 맞는 이름이 없다는 뜻 → 집중률은 '정보 없음'으로 나옵니다.
PICK_NAME = {
    "마라도": "마라도(마라해양도립공원)", "산방산": "산방산(제주)", "정동진": "정동진해변",
    "종묘": "종묘 [유네스코 세계유산]", "고창고인돌": "고창 고인돌 유적 [유네스코 세계유산]",
    "마곡사": "마곡사 [유네스코 세계유산]", "하조대": "하조대(전망대)", "오대산": "오대산국립공원",
    "월정사": "월정사·월정사 전나무숲", "덕유산": "향적봉(덕유산)", "울릉도": "",
    "해운대": "해운대해수욕장", "우도": "우도(해양도립공원)",
    "함덕해수욕장": "함덕 서우봉 해변 (함덕해수욕장)", "속리산": "", "설악산": "설악산 대청봉",
    "수원화성": "수원 화성 [유네스코 세계유산]", "한강공원": "여의도한강공원",
    "오륙도": "오륙도 (부산 국가지질공원)", "정선레일바이크": "정선레일바이크",
    "주왕산": "주왕산국립공원", "통영소매물도": "소매물도", "제주동문시장": "",
}


def read(path):
    with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_grid(lat, lon):
    """위도·경도 → 기상청 격자 번호(nx, ny). 기상청이 공개한 계산식 그대로"""
    r = 6371.00877 / 5.0
    lat1, lat2 = math.radians(30), math.radians(60)
    lon0, lat0 = math.radians(126), math.radians(38)

    def t(angle):
        return math.tan(math.pi / 4 + angle / 2)

    sn = math.log(math.cos(lat1) / math.cos(lat2)) / math.log(t(lat2) / t(lat1))
    sf = t(lat1) ** sn * math.cos(lat1) / sn
    ro = r * sf / t(lat0) ** sn
    ra = r * sf / t(math.radians(lat)) ** sn
    theta = (math.radians(lon) - lon0) * sn
    return int(ra * math.sin(theta) + 43.5), int(ro - ra * math.cos(theta) + 136.5)


def main():
    spots = read("1_원본/추가수집_입력/spots.csv")
    meta = {m["spot_id"]: m for m in read("2_코드/추천_고도화/결과/관광지_메타_보완.csv")}

    # 집중률 : 이미 받아 둔 결과에서 '실제로 찾은 이름'과 지역코드만 가져옴 (추정값은 안 씀)
    names, codes = {}, {}
    for r in read("3_결과/추가수집_결과/01_tour_concentration.csv"):
        codes[r["spot_id"]] = (r["query_areaCd"], r["query_signguCd"])
        if r["fill_source"] == "원본" and r["tAtsNm"] not in names.setdefault(r["spot_id"], []):
            names[r["spot_id"]].append(r["tAtsNm"])

    rows = []
    for s in spots:
        m = meta.get(s["spot_id"], {})
        region, sigungu = s["region"], m.get("시군구", "")
        lat, lon = float(s["lat"]), float(s["lon"])
        nx, ny = to_grid(lat, lon)

        if region == "강원":
            land, temp = GANGWON_EAST if sigungu in EAST_CITIES else GANGWON_WEST
        else:
            land, temp = MID_CODES[region]
        if sigungu == "울릉군":                    # 울릉도·독도는 육지와 날씨가 달라 날씨 구역은 비워 둠
            land, temp = "", "11E00101"

        found = names.get(s["spot_id"], [])
        cnctr = PICK_NAME.get(s["spot"], found[0] if found else "")
        area, signgu = codes.get(s["spot_id"], ("", ""))

        rows.append({"spot_id": s["spot_id"], "spot": s["spot"], "region": region, "sigungu": sigungu,
                     "lat": lat, "lon": lon, "nx": nx, "ny": ny, "mid_land": land, "mid_temp": temp,
                     "indoor": 1 if m.get("실내") == "Y" else 0,
                     "area_cd": area, "signgu_cd": signgu, "cnctr_names": cnctr})

    with open(HERE / "spots_realtime.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"spots_realtime.csv : {len(rows)}곳 저장, 집중률 이름 없는 곳 "
          f"{sum(not r['cnctr_names'] for r in rows)}곳")


if __name__ == "__main__":
    main()
