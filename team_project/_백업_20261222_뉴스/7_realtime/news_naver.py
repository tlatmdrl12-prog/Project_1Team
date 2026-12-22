# ============================================================================
#  news_naver.py — 네이버 뉴스 검색 API 로 관광지 '최근 기사'를 가져오는 모듈 (12/19)
# ============================================================================
#  켜고 끄기 : 5_RAG\.env 의  NEWS_REALTIME=on  (켜기)  /  NEWS_REALTIME=off  (끄기, 기본)
#              매번 .env 를 다시 읽으므로 Flask 를 다시 켜지 않아도 바로 바뀝니다.
#  키        : 5_RAG\.env 의 NAVER_CLIENT_ID, NAVER_CLIENT_SECRET (이미 있음)
#
#  쓰는 곳
#    1) realtime_routes.py  →  /api/realtime/news/<관광지>   (React '뉴스' 탭)
#    2) rag_realtime.py     →  AI 답변 프롬프트에 "[최근 뉴스]" 몇 줄 추가
#
#  오매칭 줄이기 (예: '수원화성' 검색에 '화성시' 기사, '이태원' 에 참사 기사)
#    - 검색어에 지역 이름을 같이 넣음   예) "도담삼봉 단양"
#    - 기사 제목/요약에 관광지 이름이 '통째로' 들어 있는 것만 남김
#    - EXCLUDE_WORDS(사고·참사 등) 가 들어간 기사는 뺌  → 아래 목록에서 고치면 됨
# ============================================================================
import os
import re
import time
import html
import email.utils
from pathlib import Path

import requests

import realtime_api as ra          # .env 읽기, 관광지 표(find_spot), 한국 시간(now_kst) 재사용

ENV_FILE = Path(__file__).resolve().parent.parent / "5_RAG" / ".env"
NAVER_URL = "https://openapi.naver.com/v1/search/news.json"
CACHE_SECONDS = 30 * 60            # 같은 관광지는 30분 동안 다시 부르지 않음
EXCLUDE_WORDS = ["참사", "사망", "숨져", "숨진", "부고", "살인", "추모", "압사", "실종", "시신"]

_cache = {}                        # {관광지: (저장시각, 기사 리스트)}


def is_on():
    """.env 의 NEWS_REALTIME 이 on 이면 True. 줄이 없으면 off."""
    value = "off"
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("NEWS_REALTIME="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
    return value.lower() in ("on", "true", "1", "yes")


def _clean(text):
    """네이버가 주는 <b>굵게</b>, &quot; 같은 표시를 지우고 보통 글로"""
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _nospace(text):
    return re.sub(r"\s", "", text)


def make_query(spot):
    """관광지 표 한 줄 → (검색어, 전체 이름들, 짧은 이름 또는 None, 지역 단어들)
    예) 단양도담삼봉(단양군) → 검색어 '도담삼봉 단양', 짧은 이름 '도담삼봉'"""
    name = spot["spot"]
    town = re.sub(r"(특별자치시|특별자치도|광역시|특별시|시|군|구)$", "", str(spot.get("sigungu", "")))
    region = str(spot.get("region", ""))
    names = [name] + [n for n in str(spot.get("cnctr_names", "")).split("|") if n and n != name]

    core = name
    for prefix in (town, region):
        if prefix and name.startswith(prefix) and len(name) - len(prefix) >= 3:
            core = name[len(prefix):]          # '경주양동마을' → '양동마을' (3글자 이상일 때만)
            break                              # '수원화성' → '화성'(2글자)은 너무 넓어서 그대로 둠
    place = town or region
    query = core if place and place in core else f"{core} {place}".strip()
    return query, names, (core if core != name else None), [w for w in (town, region) if w]


def _match(article, names, core, places):
    """기사가 이 관광지 얘기인지 간단히 검사"""
    text = _nospace(article["title"] + " " + article["summary"])
    if any(w in text for w in EXCLUDE_WORDS):
        return False
    for n in names:                            # 전체 이름이 있으면 통과
        # 단, 바로 뒤에 시·군·구가 붙으면 다른 곳 ('수원화성시' 처럼 화성시 얘기)
        if re.search(re.escape(_nospace(n)) + "(?![시군구읍면])", text):
            return True
    # 짧은 이름(예: 양동마을)만 있으면 지역 단어(경주)도 같이 있어야 통과
    return bool(core) and bool(re.search(re.escape(core) + "(?![시군구읍면])", text)) \
        and any(p in text for p in places)


def get_news(spot_name, count=5):
    """받는 것: 관광지 이름  →  돌려주는 것: dict
    {'enabled': True/False, 'spot', 'query', 'articles': [{title, summary, link, date}], 'message'}"""
    if not is_on():
        return {"enabled": False, "spot": spot_name, "articles": [],
                "message": "뉴스 연동이 꺼져 있어요 (.env 에서 NEWS_REALTIME=on)"}
    spot = ra.find_spot(spot_name) or {"spot": spot_name}
    query, names, core, places = make_query(spot)
    result = {"enabled": True, "spot": spot["spot"], "query": query, "articles": [], "message": None}

    hit = _cache.get(spot["spot"])
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        result["articles"] = hit[1][:count]
        return result

    cid, secret = os.getenv("NAVER_CLIENT_ID", ""), os.getenv("NAVER_CLIENT_SECRET", "")
    if not cid or not secret:
        result["message"] = "네이버 키가 없어요 (.env 의 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET)"
        return result
    try:
        r = requests.get(NAVER_URL, params={"query": query, "display": 30, "sort": "date"},
                         headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": secret},
                         timeout=5)
        if r.status_code != 200:
            result["message"] = f"네이버 응답 오류 (HTTP {r.status_code})"
            return result
        items = r.json().get("items", [])
    except Exception as e:                     # 인터넷 문제 등 → 빈 목록, 앱은 계속
        result["message"] = "뉴스를 가져오지 못했어요 (" + type(e).__name__ + ")"
        return result

    articles, seen = [], set()
    for it in items:
        a = {"title": _clean(it.get("title")), "summary": _clean(it.get("description")),
             "link": it.get("originallink") or it.get("link"), "date": ""}
        try:
            a["date"] = email.utils.parsedate_to_datetime(it["pubDate"]).strftime("%Y-%m-%d")
        except Exception:
            pass
        key = ra._norm(a["title"])[:15]          # 같은 기사(제목 거의 같음)는 하나만
        if key in seen or not _match(a, names, core, places):
            continue
        seen.add(key)
        articles.append(a)

    _cache[spot["spot"]] = (time.time(), articles)
    result["articles"] = articles[:count]
    if not articles:
        result["message"] = "최근 관련 기사가 없어요"
    return result


def news_text(spot_names, count=3):
    """AI 프롬프트에 붙일 글. 꺼져 있거나 기사가 없으면 '' """
    if not is_on():
        return ""
    lines = []
    for name in spot_names:
        arts = get_news(name, count)["articles"]
        for a in arts:
            lines.append(f"- {name} | {a['date']} | {a['title']}")
    if not lines:
        return ""
    return ("\n[최근 뉴스 (네이버 뉴스 검색, 참고용 · 사실 확인 필요)]\n" + "\n".join(lines))


if __name__ == "__main__":         # python news_naver.py 경복궁  → 바로 확인
    import sys
    for name in sys.argv[1:] or ["경복궁", "수원화성", "이태원"]:
        res = get_news(name)
        print(f"\n== {res['spot']}  (검색어: {res.get('query')})  {res['message'] or ''}")
        for a in res["articles"]:
            print(" ", a["date"], a["title"])
