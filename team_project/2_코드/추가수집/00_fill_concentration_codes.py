"""실행: python 00_fill_concentration_codes.py

집중률 API에 넣을 지역코드(areaCd, signguCd)를 자동으로 채웁니다. (API 키 필요 없음)

- 집중률 API 예시값: areaCd=51, signguCd=51130 (간현관광지, 강원 원주시)
  → 법정동 시도코드 2자리 + 시군구코드 3자리. TourAPI의 lDongRegnCd + lDongSignguCd 와 같은 체계.
- 매칭된 관광지(00_spot_mapping.csv)는 매칭된 TourAPI 항목의 코드를 그대로 사용.
- 매칭 안 된 관광지는 좌표로 가장 가까운 TourAPI 장소(3km 이내)의 코드를 사용.
- 결과: data/input/concentration_codes.csv (code_source, code_note 열로 근거 표시, alt_names: 이름 비교용 다른 이름)
"""
from pathlib import Path
import pandas as pd
from collector import IN, OUT, read_csv, haversine

BASE_DIR = Path(__file__).resolve().parent
MAX_KM = 3.0

spots = read_csv(IN / "spots.csv")
mapping = read_csv(OUT / "00_spot_mapping.csv").set_index("spot_id")
ref = read_csv(IN / "tourapi_reference.csv")
ref = ref[(ref.lDongRegnCd != "") & (ref.lDongSignguCd != "") & (ref.mapx != "") & (ref.mapy != "")].copy()
ref["lat"] = ref.mapy.astype(float)
ref["lon"] = ref.mapx.astype(float)

def make_codes(regn, signgu):
    """(시도 2자리, 시군구 5자리). 세종은 TourAPI에 36110/36110으로 들어 있어 따로 처리."""
    if len(signgu) == 5:
        return regn[:2], signgu
    return regn[:2], regn[:2] + signgu

# 전남·광주가 '전남광주통합특별시'(코드 12)로 합쳐졌지만, 집중률 API는 아직 예전 코드
# (광주광역시 29, 전라남도 46)만 알아듣는다. 12로 조회하면 응답이 0건이라 주소의 시군구 이름으로 예전 코드를 찾아 바꾼다.
OLD_CODES = {
    # 옛 광주광역시
    "동구": ("29", "29110"), "서구": ("29", "29140"), "남구": ("29", "29155"),
    "북구": ("29", "29170"), "광산구": ("29", "29200"),
    # 옛 전라남도
    "목포시": ("46", "46110"), "여수시": ("46", "46130"), "순천시": ("46", "46150"),
    "나주시": ("46", "46170"), "광양시": ("46", "46230"), "담양군": ("46", "46710"),
    "곡성군": ("46", "46720"), "구례군": ("46", "46730"), "고흥군": ("46", "46770"),
    "보성군": ("46", "46780"), "화순군": ("46", "46790"), "장흥군": ("46", "46800"),
    "강진군": ("46", "46810"), "해남군": ("46", "46820"), "영암군": ("46", "46830"),
    "무안군": ("46", "46840"), "함평군": ("46", "46860"), "영광군": ("46", "46870"),
    "장성군": ("46", "46880"), "완도군": ("46", "46890"), "진도군": ("46", "46900"),
    "신안군": ("46", "46910"),
}

def to_old_code(row):
    """areaCd가 12(전남광주통합특별시)면 주소의 시군구 이름으로 예전 코드로 바꾼다."""
    if row["areaCd"] != "12":
        return row
    words = row["code_note"].split(" / ")[-1].split()
    for w in words:
        if w in OLD_CODES:
            row["areaCd"], row["signguCd"] = OLD_CODES[w]
            row["code_source"] += " (통합시 코드 12→예전 코드 변환)"
            return row
    row["code_source"] += " (코드 12 변환 실패 - 직접 입력)"
    return row

rows = []
for s in spots.to_dict("records"):
    row = {"spot_id": s["spot_id"], "tAtsNm": s["spot"], "areaCd": "", "signguCd": "", "code_source": "", "code_note": ""}
    names = [s.get("found_title", "")]   # 집중률 응답과 이름을 비교할 때 쓸 다른 이름들
    m = mapping.loc[s["spot_id"]] if s["spot_id"] in mapping.index else None
    if m is not None and m["ldong_regn"] and m["ldong_signgu"]:
        row["areaCd"], row["signguCd"] = make_codes(m["ldong_regn"], m["ldong_signgu"])
        row["code_source"] = "매칭된 TourAPI 항목"
        row["code_note"] = m["address"]
        names.append(m["matched_title"])
    else:
        lat, lon = float(s["lat"]), float(s["lon"])
        near = ref[(abs(ref.lat - lat) < 0.05) & (abs(ref.lon - lon) < 0.06)].copy()
        if not near.empty:
            near["km"] = [haversine(lat, lon, a, b) for a, b in zip(near.lat, near.lon)]
            best = near.sort_values("km").iloc[0]
            if best.km <= MAX_KM:
                row["areaCd"], row["signguCd"] = make_codes(best.lDongRegnCd, best.lDongSignguCd)
                row["code_source"] = f"가장 가까운 장소 {best.km:.2f}km"
                row["code_note"] = f"{best.title} / {best.addr1}"
                if best.km <= 0.3:
                    names.append(best.title)   # 거의 같은 위치면 같은 곳의 다른 이름일 가능성이 높음
        if not row["areaCd"]:
            row["code_source"] = "찾지 못함 - 직접 입력"
    row = to_old_code(row)
    row["alt_names"] = "|".join(dict.fromkeys(n for n in names if n and n != s["spot"]))
    rows.append(row)

out = pd.DataFrame(rows)
out.to_csv(IN / "concentration_codes.csv", index=False, encoding="utf-8-sig")
print(out.code_source.str.split(" ").str[0].value_counts().to_string())
print(f"코드 입력 완료: {(out.areaCd != '').sum()} / {len(out)}곳 → data/input/concentration_codes.csv")
