# ============================================================================
#  rag_realtime.py — RAG 검색 결과에 실시간 정보를 붙이고 순위를 보정하는 모듈
# ============================================================================
#  5_RAG/elasticsearch_load.py 에서 이렇게 한 줄로 씁니다.
#      sources, realtime_text = add_realtime(sources, queryStr)
#
#  하는 일
#    1) 질문에서 날짜 찾기   ('오늘','내일','모레','이번 주말','다음 주말','크리스마스','12월 25일')
#                            없으면 오늘~3일 뒤
#    2) 질문에서 선호 찾기   ('덜 붐비는','한산' → 한산 선호 / '축제','행사' → 축제 선호)
#    3) 관광지마다 날씨·미세먼지·집중률·근처 축제 조회 (realtime_api.py)
#    4) score_adjust.py 규칙으로 보정 → (검색점수 ÷ 최고점) + 보정값 으로 다시 정렬
#    5) 프롬프트에 붙일 "[실시간 정보 (조회시각)]" 글 만들기
#  실패하면 원래 sources 와 빈 글("")을 돌려줘서 예전처럼 답변합니다.
# ============================================================================
import re
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import realtime_api as ra
import score_adjust as sa
import news_naver                               # (12/19 추가) .env NEWS_REALTIME=on 일 때만 동작

WEEKDAYS = "월화수목금토일"


def label(d):
    """date → '12/19(토)' 같은 글"""
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]})"


def parse_dates(question):
    """받는 것: 질문 글  →  돌려주는 것: 날짜(date) 리스트 (못 찾으면 오늘~3일 뒤 4일)"""
    today = ra.now_kst().date()
    q = question.replace(" ", "")
    dates = []
    if "오늘" in q:
        dates.append(today)
    if "내일" in q:
        dates.append(today + dt.timedelta(days=1))
    if "모레" in q:
        dates.append(today + dt.timedelta(days=2))
    saturday = today + dt.timedelta(days=(5 - today.weekday()) % 7)   # 이번 주 토요일
    if "다음주말" in q:
        dates += [saturday + dt.timedelta(days=7), saturday + dt.timedelta(days=8)]
    elif "주말" in q:
        dates += [saturday, saturday + dt.timedelta(days=1)]
    if "크리스마스" in q or "성탄절" in q:
        dates.append(dt.date(today.year, 12, 25))
    for month, day in re.findall(r"(\d{1,2})월(\d{1,2})일", q):      # '12월 25일'
        try:
            dates.append(dt.date(today.year, int(month), int(day)))
        except ValueError:
            pass
    # 이미 지난 날짜는 빼고, 겹치는 날짜는 하나만
    dates = sorted({d for d in dates if d >= today})
    return dates or [today + dt.timedelta(days=i) for i in range(4)]


def detect_prefer(question):
    """받는 것: 질문 글  →  돌려주는 것: 'quiet'(한산 선호) / 'festival'(축제 선호) / None"""
    q = question.replace(" ", "")
    if any(w in q for w in ["덜붐", "붐비지않", "한산", "한적", "조용", "사람적"]):
        return "quiet"
    if any(w in q for w in ["축제", "페스티벌", "행사"]):
        return "festival"
    return None


def spot_card(source, dates, prefer):
    """받는 것: 검색 결과 한 건, 날짜 리스트, 선호
    돌려주는 것: 화면 카드·프롬프트에 쓸 dict (실시간 표에 없는 관광지면 found=False)"""
    card = {"spot": source["spot"], "found": False, "days": [], "air": None, "festivals": [],
            "delta": 0.0, "reasons": [], "badges": []}
    spot = ra.find_spot(source["spot"])
    if spot is None:
        return card
    today = ra.now_kst().date()
    last = min(10, max(3, (dates[-1] - today).days))                 # 날씨는 최대 10일 뒤까지
    forecast = {f["date"]: f for f in (ra.get_daily_forecast(spot, last) or [])}
    conc = ra.get_concentration(spot)                                 # 집중률 (향후 30일)
    card["air"] = ra.get_air(spot) if today in dates else None        # 미세먼지는 '지금' 값만 있음
    card.update(found=True, indoor=int(spot["indoor"] or 0))

    deltas = []
    for d in dates:
        ymd = d.strftime("%Y%m%d")
        day = forecast.get(ymd)
        cnctr = ra.concentration_on(conc, ymd)
        fests = ra.get_nearby_festivals(spot, ymd, 10) or []          # 그날 10km 안 축제
        pm25 = card["air"]["pm25"] if (card["air"] and d == today) else None
        res = sa.adjust_one(spot["indoor"], day, pm25, cnctr, fests, prefer)
        deltas.append(res["delta"])
        card["reasons"] += [f"{d.month}/{d.day} {r}" for r in res["reasons"]]
        card["badges"] += [b for b in res["badges"] if b not in card["badges"]]
        for f in fests:
            if f["title"] not in [x["title"] for x in card["festivals"]]:
                card["festivals"].append(f)
        card["days"].append({"label": label(d),
                             "weather": (day or {}).get("weather"), "tmin": (day or {}).get("tmin"),
                             "tmax": (day or {}).get("tmax"), "pop": (day or {}).get("pop"),
                             "concentration": cnctr})
    card["festivals"] = card["festivals"][:3]
    card["delta"] = round(sum(deltas) / len(deltas), 2)               # 여러 날이면 평균
    return card


def card_text(c):
    """받는 것: 카드 dict  →  돌려주는 것: 프롬프트에 넣을 몇 줄짜리 글 (없는 값은 '정보 없음')"""
    if not c["found"]:
        return f"- {c['spot']}: 실시간 정보 없음"
    lines = [f"- {c['spot']} ({'실내' if c['indoor'] else '실외'})"]
    for d in c["days"]:
        if d["tmin"] is None and d["weather"] is None:
            weather = "날씨 정보 없음"
        else:
            weather = f"{d['weather'] or ''} {d['tmin']}~{d['tmax']}℃, 강수확률 {d['pop']}%"
        if d["concentration"] is None:
            crowd = "정보 없음"
        else:
            crowd = f"{d['concentration']}" + (" (붐빔 주의)" if d["concentration"] >= 80 else "")
        lines.append(f"  {d['label']} 날씨: {weather} / 집중률: {crowd}")
    if c["air"]:
        a = c["air"]
        lines.append(f"  미세먼지({a['station']} 측정소, {a['time']}): "
                     f"PM10 {a['pm10']} {a['pm10_grade']}, PM2.5 {a['pm25']} {a['pm25_grade']}")
    fests = ", ".join(f"{f['title']}({f['distance_km']}km)" for f in c["festivals"]) or "없음"
    lines.append(f"  근처 축제(10km 안): {fests}")
    if c["reasons"]:
        lines.append(f"  점수 보정 {c['delta']:+}: " + "; ".join(c["reasons"]))
    return "\n".join(lines)


def add_realtime(sources, question):
    """받는 것: 검색 결과 리스트 [{'spot','region','score','content'}, ...], 질문
    돌려주는 것: (보정 후 다시 정렬한 리스트 — 각각 'rt' 카드 포함, 프롬프트용 글)"""
    try:
        dates = parse_dates(question)
        prefer = detect_prefer(question)
        # 관광지 5곳의 API 를 하나씩 부르면 오래 걸려서 동시에 조회함 (결과 순서는 그대로)
        with ThreadPoolExecutor(max_workers=5) as pool:
            cards = list(pool.map(lambda s: spot_card(s, dates, prefer), sources))

        top = max(s["score"] for s in sources) or 1
        for s, c in zip(sources, cards):
            c["base_score"] = round(s["score"] / top, 3)              # 검색 점수를 0~1 로
            c["final_score"] = round(c["base_score"] + c["delta"], 3)
            s["rt"] = c
        sources = sorted(sources, key=lambda s: s["rt"]["final_score"], reverse=True)

        asof = ra.now_kst().strftime("%Y-%m-%d %H:%M")
        prefer_text = {"quiet": "한산한 곳", "festival": "축제"}.get(prefer, "없음")
        text = (f"\n[실시간 정보 (조회시각 {asof})]\n"
                f"날짜: {', '.join(label(d) for d in dates)} / 선호: {prefer_text} / 아래는 보정 후 순서\n"
                + "\n".join(card_text(s["rt"]) for s in sources))
        try:                                                          # (12/19 추가) 상위 3곳 최근 뉴스
            text += news_naver.news_text([s["spot"] for s in sources[:3]], count=2)
        except Exception:
            pass
        return sources, text
    except Exception as e:                                            # 실패해도 답변은 계속
        print("[실시간] 조회 실패 → 실시간 정보 없이 답변:", type(e).__name__, e)
        return sources, ""
