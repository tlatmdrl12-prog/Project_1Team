"""광주·전남 관광지의 집중률을 '추정값'으로 채웁니다.

왜 필요한가:
  집중률 API가 광주광역시(29)·전라남도(46) 데이터를 돌려주지 않아서
  이 지역 30곳은 01_tour_concentration.csv에 한 줄도 없습니다.

어떻게 채우나 (추정):
  날짜별로 이웃 지역인 전북(52)·경남(48)의 모든 관광지 집중률을 평균 내서 넣습니다.
  match_status = estimated_neighbor_mean, fill_source 열에 근거를 적어 원본과 구분합니다.
  분석·발표 때는 반드시 '실측이 아닌 추정값'이라고 밝히세요.

실행:  python 16_집중률_추정채우기.py
순서:  01_collect_concentration.py를 다시 돌리면 이 추정값이 지워지므로, 그 뒤에 이 파일을 다시 실행하세요.
"""
import pandas as pd
import collector as c

TARGET_REGIONS = {"광주", "전남"}          # spots.csv의 region 값
NEIGHBOR_AREAS = {"52": "전북", "48": "경남"}  # 평균에 쓸 이웃 시도 코드
STATUS = "estimated_neighbor_mean"

spots = c.master()
codes = c.read_csv(c.IN / "concentration_codes.csv").set_index("spot_id")
result_path = c.OUT / "01_tour_concentration.csv"
region_path = c.OUT / "01_concentration_region_all.csv"

result = c.read_csv(result_path)
result = result[result.match_status != STATUS]      # 다시 실행해도 중복되지 않게 예전 추정값은 지움
region = c.read_csv(region_path)

# 1) 이웃 지역 날짜별 평균
region["rate"] = pd.to_numeric(region["cnctrRate"], errors="coerce")
near = region[region.areaCd.isin(NEIGHBOR_AREAS)].dropna(subset=["rate"])
if near.empty:
    raise SystemExit("이웃 지역(전북·경남) 집중률 데이터가 없습니다. 01_collect_concentration.py를 먼저 실행하세요.")
daily = near.groupby("baseYmd").agg(rate=("rate", "mean"), n=("tAtsNm", "nunique")).reset_index()

# 2) 집중률이 한 줄도 없는 광주·전남 관광지
have = set(result.spot_id)
targets = spots[spots.region.isin(TARGET_REGIONS) & ~spots.spot_id.isin(have)]

rows = []
for s in targets.to_dict("records"):
    code = codes.loc[s["spot_id"]] if s["spot_id"] in codes.index else {}
    for d in daily.itertuples():
        rows.append({
            "spot_id": s["spot_id"], "query_spot_name": s["spot"],
            "query_areaCd": code.get("areaCd", ""), "query_signguCd": code.get("signguCd", ""),
            "match_status": STATUS, "baseYmd": d.baseYmd,
            "areaCd": "", "areaNm": "", "signguCd": "", "signguNm": "", "tAtsNm": "",
            "cnctrRate": round(d.rate, 2),
            "fill_source": f"추정: 광주·전남 데이터 미제공 → 이웃 지역(전북·경남) 관광지 {d.n}곳 평균",
            "collected_at": c.now(),
        })

out = pd.concat([result, pd.DataFrame(rows)], ignore_index=True)
c.save("01_tour_concentration.csv", out)
print(f"추정값으로 채운 관광지: {len(targets)}곳 x {len(daily)}일 = {len(rows)}행")
print(f"집중률이 있는 관광지: {out.spot_id.nunique()} / {len(spots)}곳")
