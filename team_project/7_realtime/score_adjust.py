# ============================================================================
#  score_adjust.py — 날씨·미세먼지·붐빔·축제에 따라 추천 점수를 더하고 빼는 규칙
# ============================================================================
#  ※ 12/22 에 새로 만든 파일입니다. (12/18 원본의 규칙 숫자를 그대로 따름)
#
#   비/눈 (강수확률 60% 이상)   실외 -0.3   실내 +0.2
#   초미세먼지 나쁨 (35 초과)   실외 -0.2
#   집중률 80 이상              '붐빔 주의' 표시, 한산한 곳을 원하면 -0.2
#   10km 안에 축제              축제를 원하면 +0.2, 한산한 곳을 원하면 -0.1
#
#  숫자를 바꾸고 싶으면 아래 adjust_one() 안의 값만 고치면 됩니다.
# ============================================================================
import datetime as dt

import realtime_api as ra


def adjust_one(indoor, day, pm25, cnctr, fests, prefer):
    """관광지 1곳, 하루치 점수 보정
    받는 것   : 실내 여부, 그날 날씨 dict, 초미세먼지, 집중률, 축제 리스트, 선호('quiet'/'festival'/None)
                (모르는 값은 None → 그 규칙은 건너뜀)
    돌려주는 것: {'delta': 더할 점수, 'reasons': 이유 글 리스트, 'badges': 표시 리스트}"""
    indoor = int(indoor or 0) == 1
    delta, reasons, badges = 0.0, [], []

    # 1) 비·눈
    if day:
        pop = day.get("pop") or 0
        weather = day.get("weather") or ""
        if pop >= 60 or "비" in weather or "눈" in weather or "소나기" in weather:
            if indoor:
                delta += 0.2
                reasons.append("비/눈 예보, 실내라서 +0.2")
            else:
                delta -= 0.3
                reasons.append("비/눈 예보, 실외라서 -0.3")

    # 2) 초미세먼지
    if pm25 is not None and pm25 > 35 and not indoor:
        delta -= 0.2
        reasons.append("초미세먼지 나쁨, 실외라서 -0.2")

    # 3) 붐빔
    if cnctr is not None and cnctr >= 80:
        badges.append("붐빔 주의")
        if prefer == "quiet":
            delta -= 0.2
            reasons.append(f"집중률 {cnctr}, 붐벼서 -0.2")

    # 4) 근처 축제
    if fests and prefer == "festival":
        delta += 0.2
        reasons.append("근처 축제 있음 +0.2")
    elif fests and prefer == "quiet":
        delta -= 0.1
        reasons.append("근처 축제로 붐빌 수 있음 -0.1")

    return {"delta": round(delta, 2), "reasons": reasons, "badges": badges}


def adjust_spots(names, date=None, prefer=None):
    """여러 관광지를 한 번에 보정 (/api/realtime/adjust 주소에서 사용). date 는 '20261225' 모양, 없으면 오늘"""
    today = ra.now_kst().strftime("%Y%m%d")
    ymd = date or today
    dt.datetime.strptime(ymd, "%Y%m%d")            # 날짜 모양이 틀리면 여기서 오류

    results = []
    for name in names:
        spot = ra.find_spot(name)
        if spot is None:
            results.append({"spot": name, "found": False})
            continue
        forecast = {d["date"]: d for d in ra.get_daily_forecast(spot, 10) or []}
        air = ra.get_air(spot) if ymd == today else None      # 미세먼지는 '지금' 값만 있음
        cnctr = ra.concentration_on(ra.get_concentration(spot), ymd)
        fests = ra.get_nearby_festivals(spot, ymd, 10) or []
        res = adjust_one(spot["indoor"], forecast.get(ymd), air["pm25"] if air else None, cnctr, fests, prefer)
        results.append({"spot": spot["spot"], "found": True, "concentration": cnctr,
                        "weather": forecast.get(ymd), **res})
    results.sort(key=lambda r: r.get("delta", -99), reverse=True)     # 점수 높은 순
    return {"date": ymd, "prefer": prefer, "results": results}
