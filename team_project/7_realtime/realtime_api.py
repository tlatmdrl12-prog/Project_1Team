# ============================================================================
#  realtime_api.py — 날씨·미세먼지·집중률·축제를 공공데이터 API 로 가져오는 모듈
# ============================================================================
#  ※ 12/22 에 새로 만든 파일입니다. (12/18 원본이 없어져서 같은 역할로 다시 작성)
#  키   : 5_RAG\.env 의 DATA_GO_KR_KEY  (data.go.kr 의 '일반 인증키 Decoding')
#  확인 : python realtime_api.py 경복궁
#  인터넷이나 키에 문제가 있으면 None 을 돌려주고, 앱은 멈추지 않습니다.
# ============================================================================
import csv
import datetime as dt
import json
import math
import os
import re
import threading
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / "5_RAG" / ".env")

BASE = "https://apis.data.go.kr/"
SHORT_URL = BASE + "1360000/VilageFcstInfoService_2.0/getVilageFcst"              # 단기예보 (오늘~3일 뒤)
MID_LAND_URL = BASE + "1360000/MidFcstInfoService/getMidLandFcst"                 # 중기예보 날씨 (4~10일 뒤)
MID_TEMP_URL = BASE + "1360000/MidFcstInfoService/getMidTa"                       # 중기예보 기온
CROWD_URL = BASE + "B551011/TatsCnctrRateService/tatsCnctrRatedList"              # 관광지 집중률
FESTIVAL_URL = BASE + "B551011/KorService2/searchFestival2"                       # 축제
STATION_URL = BASE + "B552584/MsrstnInfoInqireSvc/getMsrstnList"                  # 미세먼지 측정소 목록
AIR_URL = BASE + "B552584/ArpltnInforInqireSvc/getMsrstnAcctoRltmMesureDnsty"     # 측정소의 지금 미세먼지


# ---------------------------------------------------------------- 공통 도구
def now_kst():
    """한국 시간"""
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))


def to_number(text):
    """'12.5' → 12.5   숫자가 아니면('-' 등) None"""
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def distance_km(lat1, lon1, lat2, lon2):
    """두 지점 사이의 직선 거리(km)"""
    lat1, lon1, lat2, lon2 = [math.radians(float(v)) for v in (lat1, lon1, lat2, lon2)]
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


_cache = {}      # {요청: (이 시각까지 재사용, 결과)}  같은 요청을 반복하지 않으려고 저장
_locks = {}      # {요청: 자물쇠}  5곳을 동시에 조회할 때 같은 요청은 한 번만 보내려고 사용


def call_api(url, params, minutes):
    """공공데이터 API 호출 → 결과 리스트. 실패하면 None. 성공한 결과는 minutes 분 동안 재사용"""
    cache_key = url + str(sorted(params.items()))
    with _locks.setdefault(cache_key, threading.Lock()):
        if cache_key in _cache and time.time() < _cache[cache_key][0]:
            return _cache[cache_key][1]
        items = request_items(url, params)
        if items is None:
            minutes = 1                          # 실패하면 1분 뒤에 다시 시도
        _cache[cache_key] = (time.time() + minutes * 60, items)
        return items


def request_items(url, params):
    """실제로 인터넷에 요청하는 부분. 응답이 늦으면 한 번 더 시도"""
    api_key = os.getenv("DATA_GO_KR_KEY") or os.getenv("WEATHER_API_KEY") or os.getenv("TOUR_API_KEY")
    if not api_key:
        print("[실시간] 5_RAG\\.env 에 DATA_GO_KR_KEY 를 넣어 주세요")
        return None

    error = ""
    for _ in range(2):
        try:
            res = requests.get(url, params={"serviceKey": api_key, "pageNo": 1, **params}, timeout=7)
            data = res.json()["response"]
            if data.get("header", {}).get("resultCode") == "03":   # 03 = 아직 자료가 없음 (오류 아님)
                return []
            items = data["body"]["items"] or []
            if isinstance(items, dict):                  # 서비스마다 모양이 달라 리스트로 맞춤
                items = items["item"]
            return [items] if isinstance(items, dict) else items
        except requests.Timeout:
            error = "응답 시간 초과"
        except Exception as e:                           # 키가 화면에 찍히지 않게 오류 종류만 남김
            error = type(e).__name__
            break
    print(f"[실시간] {url.split('/')[-1]} 조회 실패 ({error})")
    return None


# ---------------------------------------------------------------- 관광지 찾기
def _norm(text):
    """띄어쓰기와 기호를 없앤 글 (이름 비교용)"""
    return re.sub(r"[\W_]", "", str(text or "")).lower()


with open(HERE / "spots_realtime.csv", encoding="utf-8-sig", newline="") as f:
    SPOTS = list(csv.DictReader(f))


def find_spot(name):
    """관광지 이름 또는 번호 → spots_realtime.csv 의 한 줄(dict). 없으면 None"""
    for s in SPOTS:
        if str(name).strip() == s["spot_id"] or _norm(name) == _norm(s["spot"]):
            return s
    return None


# ---------------------------------------------------------------- 날씨
def short_forecast(spot):
    """단기예보 → {날짜: {date, weather, tmin, tmax, pop}}"""
    t = now_kst() - dt.timedelta(minutes=15)                    # 발표 후 조금 지나야 조회됨
    hours = [h for h in (2, 5, 8, 11, 14, 17, 20, 23) if h <= t.hour]
    if not hours:                                               # 새벽 2시 전이면 어제 23시 발표 사용
        t, hours = t - dt.timedelta(days=1), [23]
    items = call_api(SHORT_URL, {"dataType": "JSON", "numOfRows": 1000, "nx": spot["nx"], "ny": spot["ny"],
                                 "base_date": t.strftime("%Y%m%d"), "base_time": f"{hours[-1]:02d}00"}, 30)
    # 날짜별로 값 모으기.  TMP 기온, TMN/TMX 최저/최고, POP 강수확률, SKY 하늘, PTY 비·눈
    by_day = {}
    for it in items or []:
        value = to_number(it["fcstValue"])
        if value is not None:
            by_day.setdefault(it["fcstDate"], {}).setdefault(it["category"], []).append(value)

    result = {}
    today = now_kst().strftime("%Y%m%d")
    for ymd, v in by_day.items():
        temps = v.get("TMP", [])
        if not temps or (ymd != today and len(temps) < 8):      # 몇 시간치만 있는 마지막 날은 뺌
            continue
        rain = [p for p in v.get("PTY", []) if p > 0]
        if rain:
            weather = "눈" if all(p == 3 for p in rain) else "비" if all(p in (1, 4) for p in rain) else "비/눈"
        else:
            weather = {1: "맑음", 3: "구름많음", 4: "흐림"}.get(max(v.get("SKY", [0])))
        result[ymd] = {"date": ymd, "weather": weather, "pop": int(max(v.get("POP", [0]))),
                       "tmin": int(min(v.get("TMN", temps))), "tmax": int(max(v.get("TMX", temps)))}
    return result


def mid_forecast(spot):
    """중기예보 → {날짜: {date, weather, tmin, tmax, pop}}"""
    today = now_kst().date()
    # 오늘 아침 6시 발표를 먼저 보고, 아직 안 올라왔으면 어제 저녁 6시 발표를 사용
    for base, hhmm in [(today, "0600"), (today - dt.timedelta(days=1), "1800")]:
        params = {"dataType": "JSON", "numOfRows": 10, "tmFc": base.strftime("%Y%m%d") + hhmm}
        temp = call_api(MID_TEMP_URL, {**params, "regId": spot["mid_temp"]}, 30)
        land = call_api(MID_LAND_URL, {**params, "regId": spot["mid_land"]}, 30) if spot["mid_land"] else None
        if temp or land:
            break
    land, temp = (land or [{}])[0], (temp or [{}])[0]

    result = {}
    for n in range(4, 11):                                      # n일 뒤
        # 날씨는 7일 뒤까지 오전(Am)·오후(Pm)로 나뉘고, 8일 뒤부터는 하루에 하나
        weather = land.get(f"wf{n}Pm") or land.get(f"wf{n}")
        pops = [to_number(land.get(k)) for k in (f"rnSt{n}Am", f"rnSt{n}Pm", f"rnSt{n}")]
        pops = [p for p in pops if p is not None]
        tmin, tmax = to_number(temp.get(f"taMin{n}")), to_number(temp.get(f"taMax{n}"))
        if weather is None and tmin is None:
            continue
        ymd = (base + dt.timedelta(days=n)).strftime("%Y%m%d")
        result[ymd] = {"date": ymd, "weather": weather, "pop": int(max(pops)) if pops else None,
                       "tmin": None if tmin is None else int(tmin), "tmax": None if tmax is None else int(tmax)}
    return result


def get_daily_forecast(spot, days=3):
    """오늘부터 days일 뒤까지 날씨 리스트 (날짜순). 하나도 못 가져오면 None"""
    result = mid_forecast(spot) if days > 3 else {}
    result.update(short_forecast(spot))                         # 겹치는 날은 더 정확한 단기예보 사용
    today = now_kst().date()
    first, last = today.strftime("%Y%m%d"), (today + dt.timedelta(days=days)).strftime("%Y%m%d")
    return [result[d] for d in sorted(result) if first <= d <= last] or None


# ---------------------------------------------------------------- 집중률 (붐빔 정도)
def get_concentration(spot):
    """앞으로 30일 집중률 → {날짜: 숫자}. 집중률 이름이 없는 관광지는 None"""
    if not spot["cnctr_names"]:
        return None
    items = call_api(CROWD_URL, {"MobileOS": "ETC", "MobileApp": "TourRec", "_type": "json", "numOfRows": 100,
                                 "areaCd": spot["area_cd"], "signguCd": spot["signgu_cd"],
                                 "tAtsNm": spot["cnctr_names"]}, 360)
    result = {}
    for it in items or []:
        rate = to_number(it.get("cnctrRate"))
        if _norm(it.get("tAtsNm")) == _norm(spot["cnctr_names"]) and rate is not None:
            result[str(it["baseYmd"])] = rate
    return result or None


def concentration_on(conc, ymd):
    """get_concentration 결과에서 하루 값만 꺼냄. 없으면 None"""
    return (conc or {}).get(ymd)


# ---------------------------------------------------------------- 미세먼지
def grade(value, limits):
    """숫자 → 좋음/보통/나쁨/매우나쁨"""
    if value is None:
        return "정보 없음"
    for limit, word in zip(limits, ["좋음", "보통", "나쁨"]):
        if value <= limit:
            return word
    return "매우나쁨"


# 측정소 목록은 거의 안 바뀌고 조회가 느려서, 한 번 받아 파일로 저장해 두고 씁니다.
# 다시 받기 : python realtime_api.py --stations
STATION_FILE = HERE / "stations.json"
STATIONS = json.loads(STATION_FILE.read_text(encoding="utf-8")) if STATION_FILE.exists() else None


def get_air(spot):
    """가장 가까운 측정소의 지금 미세먼지. 못 가져오면 None"""
    stations = STATIONS or call_api(STATION_URL, {"returnType": "json", "numOfRows": 1000}, 1440)
    near = []
    for s in stations or []:
        x, y = to_number(s.get("dmX")), to_number(s.get("dmY"))
        if x and y:                                             # 우리나라는 위도(33~39) < 경도(124~132)
            near.append((distance_km(spot["lat"], spot["lon"], min(x, y), max(x, y)), s["stationName"]))
    if not near:
        return None
    station = min(near)[1]
    items = call_api(AIR_URL, {"returnType": "json", "numOfRows": 1, "stationName": station,
                               "dataTerm": "DAILY", "ver": "1.3"}, 30)
    if not items:
        return None
    pm10, pm25 = to_number(items[0].get("pm10Value")), to_number(items[0].get("pm25Value"))
    return {"station": station, "time": items[0].get("dataTime"),
            "pm10": pm10, "pm10_grade": grade(pm10, [30, 80, 150]),
            "pm25": pm25, "pm25_grade": grade(pm25, [15, 35, 75])}


# ---------------------------------------------------------------- 축제
def get_nearby_festivals(spot, ymd, km=10):
    """그날 열리는 km 안의 축제 → [{title, distance_km, start, end}] 가까운 순. 조회 실패면 None"""
    start = (now_kst() - dt.timedelta(days=60)).strftime("%Y%m%d")   # 두 달 전부터 시작한 축제까지 조회
    items = call_api(FESTIVAL_URL, {"MobileOS": "ETC", "MobileApp": "TourRec", "_type": "json",
                                    "numOfRows": 1000, "eventStartDate": start}, 360)
    if items is None:
        return None
    result = []
    for it in items:
        lat, lon = to_number(it.get("mapy")), to_number(it.get("mapx"))
        if not lat or not lon or not (it["eventstartdate"] <= ymd <= it["eventenddate"]):
            continue
        far = distance_km(spot["lat"], spot["lon"], lat, lon)
        if far <= km:
            result.append({"title": it["title"], "distance_km": round(far, 1),
                           "start": it["eventstartdate"], "end": it["eventenddate"]})
    return sorted(result, key=lambda f: f["distance_km"])


# ---------------------------------------------------------------- 한 번에 모아 보기
def spot_realtime(spot, days=3):
    """관광지 1곳의 실시간 정보 전부 (/api/realtime/<관광지> 주소에서 사용)"""
    today = now_kst().strftime("%Y%m%d")
    conc = get_concentration(spot)
    return {"spot_id": int(spot["spot_id"]), "spot": spot["spot"], "indoor": int(spot["indoor"]),
            "asof": now_kst().strftime("%Y-%m-%d %H:%M"), "forecast": get_daily_forecast(spot, days),
            "air": get_air(spot), "concentration": concentration_on(conc, today),
            "concentration_30days": conc, "festivals": get_nearby_festivals(spot, today, 10)}


if __name__ == "__main__":          # python realtime_api.py 경복궁  → 바로 확인
    import sys
    if "--stations" in sys.argv:    # 측정소 목록을 새로 받아 저장
        found = call_api(STATION_URL, {"returnType": "json", "numOfRows": 1000}, 1440)
        if found:
            STATION_FILE.write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
        sys.exit(f"측정소 {len(found or [])}곳 저장")
    for name in sys.argv[1:] or ["경복궁"]:
        s = find_spot(name)
        print(json.dumps(spot_realtime(s), ensure_ascii=False, indent=2) if s else f"{name}: 표에 없는 관광지")
