# ============================================================================
#  news_common.py — 뉴스 스크립트들이 같이 쓰는 것 (관광지 목록, 검색어, 매칭 규칙)
# ============================================================================
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TEAM = HERE.parent
SPOTS_FILE = TEAM / "7_realtime" / "spots_realtime.csv"         # 297곳 (spot_id, spot, region, sigungu …)
RAW_DIR = HERE / "raw"                                          # 빅카인즈 엑셀을 넣는 곳

# 시도 이름 → 기사에서 찾을 지역 단어
REGION_WORDS = {
    "서울": ["서울"], "부산": ["부산"], "대구": ["대구"], "인천": ["인천"], "광주": ["광주"], "대전": ["대전"],
    "울산": ["울산"], "세종": ["세종"], "경기": ["경기"], "강원": ["강원"], "충북": ["충북", "충청북도"],
    "충남": ["충남", "충청남도"], "전북": ["전북", "전라북도"], "전남": ["전남", "전라남도"],
    "경북": ["경북", "경상북도"], "경남": ["경남", "경상남도"], "제주": ["제주"],
}

# 이름이 흔해서 다른 지역 기사에도 나오는 곳 → 지역명이 같이 있어야 인정
# (2글자 이하 이름은 자동으로 포함)
COMMON_NAMES = {"한강공원", "홍대거리", "동백섬", "대청호", "남산", "대공원", "에코랜드", "독일마을",
                "주상절리대", "용두암", "시민공원", "수목원", "중앙시장", "벽화마을", "출렁다리", "케이블카",
                "명동", "해금강", "홍대", "가천다랭이마을", "다랭이마을", "장호항", "매물도"}

# [2026-12-19 추가] 오매칭 줄이기
# ① 이런 단어가 제목·본문에 있으면 관광 기사가 아니라서 빼기 (예: 이태원 참사 기사 3만여 건)
EXCLUDE_WORDS = ["참사", "압사", "유가족", "유족", "희생자", "분향소", "클라쓰"]
# ② 관광지마다 따로 빼는 단어 (그 관광지에만 적용, 제목 기준)
SPOT_EXCLUDE_WORDS = {
    "독도": ["영유권", "교과서", "방위백서", "외교청서", "다케시마", "침탈"],   # 영토 분쟁 기사
    "이태원": ["감염", "확진", "클럽발", "클럽發", "사고"],                  # 2020 클럽 집단감염, 2022 사고 기사
}
# ③ 이름이 도시 이름 두 개처럼 읽히는 곳 → 이 단어 중 하나가 기사에 있어야 인정
#    (예: '수원 화성 오산 아파트값' 같은 부동산 기사가 '수원화성'으로 잡히던 문제)
SPOT_NEED_WORDS = {
    "수원화성": ["수원화성", "화성행궁", "행궁", "성곽", "팔달문", "장안문", "화홍문", "화서문", "방화수류정",
               "세계문화유산", "세계유산", "문화제", "관광"],
}
# ④ 이름이 제목에 없고 본문에만 있으면, 아래 '관광 관련 단어'가 같이 있어야 인정
#    (날씨 예보의 '울릉도·독도 강풍', 부동산 기사의 '해운대' 처럼 지나가며 언급한 기사 빼기)
TOUR_WORDS = ["관광", "여행", "명소", "나들이", "방문객", "관람객", "축제", "페스티벌", "박람회", "전시", "공연",
              "개장", "개방", "탐방", "산책", "인파", "북적", "붐비", "핫플", "볼거리", "체험", "야경",
              "단풍", "벚꽃", "꽃구경", "해수욕", "피서", "캠핑", "등산", "입장"]

# ⑤ 너무 흔해서 별칭으로 쓰면 안 되는 말 (예: 한강공원의 별칭 '한강' → 한강 관련 모든 기사가 걸림)
BAD_ALIASES = {"한강"}

# 기사 유형 단어 (가이드 문서 기준)
FESTIVAL_WORDS = ["축제", "행사", "페스티벌", "개막"]
CROWD_WORDS = ["인파", "북적", "몸살", "혼잡", "정체", "만석"]
NEG_WORDS = ["사고", "폐쇄", "통제", "휴장", "안전"]


def norm(s):
    return re.sub(r"\s+", "", str(s))


def is_common(name):
    return norm(name) in {norm(n) for n in COMMON_NAMES} or len(norm(name)) <= 2


def load_spots():
    """관광지 표 + 매칭용 이름(aliases)과 지역 단어(region_words)"""
    d = pd.read_csv(SPOTS_FILE, dtype=str)
    rows = []
    for r in d.itertuples(index=False):
        aliases = [r.spot]
        for n in str(r.cnctr_names).split("|"):
            n = n.strip()
            # 별칭 중 너무 짧거나 '[유네스코…]' 같은 꼬리표가 붙은 이름은 빼고, 괄호는 떼어 냄
            n = re.sub(r"[\(\[].*?[\)\]]", "", n).strip()
            if len(norm(n)) >= 2 and n not in aliases and n != "nan" and n not in BAD_ALIASES:
                aliases.append(n)
        sg = str(r.sigungu) if str(r.sigungu) != "nan" else ""
        sg_base = sg[:-1] if len(sg) > 2 and sg[-1] in "시군구" else sg
        words = REGION_WORDS.get(r.region, [r.region]) + ([sg_base] if sg_base else [])
        common = is_common(r.spot)
        # '구례화엄사'처럼 지역명이 앞에 붙은 이름은 기사에서 '화엄사'로만 나오는 경우가 많음
        # → 지역명을 뗀 이름(core)을 별칭에 추가하되, 기사에 지역명이 같이 있어야 인정
        core = ""
        for w in [sg_base, *REGION_WORDS.get(r.region, [])]:
            # '순천만…'의 '만'처럼 지명의 일부인 경우는 떼지 않음
            if w and r.spot.startswith(w) and len(r.spot) - len(w) >= 2 and r.spot[len(w)] != "만":
                core = r.spot[len(w):]
                break
        alias_common = [is_common(a) for a in aliases]
        alias_words = [words for a in aliases]      # 별칭마다 '같이 있어야 하는 지역 단어'
        if core and core not in aliases:
            aliases.append(core)
            alias_common.append(True)
            # [12/19] '수원화성' → '화성' 처럼 지역명을 뗀 이름은 시도('경기')만으로는 부족 → 시군구('수원')가 있어야 인정
            #         (예전: '경기' + '화성시' 기사가 모두 수원화성으로 잡혀 12만 건)
            alias_words.append([sg_base] if sg_base else words)
        rows.append({"spot_id": int(r.spot_id), "spot": r.spot, "region": r.region, "sigungu": sg,
                     "aliases": aliases, "region_words": words, "common": common,
                     # 별칭마다 '지역명이 같이 있어야 하는지' 표시 (예: 남해독일마을의 별칭 '독일마을'은 흔한 이름)
                     "alias_common": alias_common, "alias_words": alias_words,
                     "search": core or r.spot, "core": core})
    # 지역명을 뗀 이름이 다른 관광지와 겹치면(예: 목포/여수 '해상케이블카') 원래 이름을 씀
    from collections import Counter
    cnt = Counter(x["core"] for x in rows if x["core"])
    for x in rows:
        if x["core"] and cnt[x["core"]] > 1:
            i = x["aliases"].index(x["core"])
            del x["aliases"][i], x["alias_common"][i], x["alias_words"][i]
            x["search"] = x["spot"]
    return rows


def match_spots(text, spots, title=""):
    """기사 글(제목+본문)에 나오는 관광지 spot_id 리스트

    [12/19 수정]
    - 제목·본문에 EXCLUDE_WORDS(참사 등)가 있으면 어떤 관광지에도 연결하지 않음
    - 이름 바로 뒤에 시/군/구가 붙은 경우('화성시', '해운대구')는 행정구역 이름이라 빼고 봄
    - 지역명을 뗀 별칭('화성')은 시군구 이름('수원')이 같이 있어야 인정
    - 이름이 제목에 없으면 관광 관련 단어(TOUR_WORDS)가 같이 있어야 인정
    """
    if any(w in str(text) for w in EXCLUDE_WORDS):     # 제목·본문 앞부분 어디든
        return []
    t = norm(text)
    hits = []
    for s in spots:
        bad = SPOT_EXCLUDE_WORDS.get(s["spot"])
        if bad and any(w in str(title) for w in bad):
            continue
        need = SPOT_NEED_WORDS.get(s["spot"])
        if need and not any(w in str(text) for w in need):
            continue
        for a, common, words in zip(s["aliases"], s["alias_common"], s["alias_words"]):
            a = norm(a)
            if a not in t:
                continue
            t2 = re.sub(re.escape(a) + "[시군구]", "", t)        # '화성시', '해운대구' 지우기
            if a not in t2:
                continue
            if common and not any(w in t2 for w in words):    # 흔한 이름은 지역명이 같이 있어야 인정
                continue
            if a not in norm(title) and not any(w in str(text) for w in TOUR_WORDS):   # 본문에만 있으면 관광 단어 필요
                continue
            hits.append(s["spot_id"])
            break
    return hits


# 빅카인즈 엑셀 열 이름이 조금씩 달라도 읽을 수 있게 후보를 둠
COLUMN_CANDIDATES = {
    "date": ["일자", "날짜", "date"],
    "press": ["언론사", "매체", "press"],
    "title": ["제목", "title"],
    "body": ["본문", "내용", "body"],
    "keywords": ["키워드", "특성추출(가중치순 상위 50개)", "keywords"],
    "url": ["URL", "url", "링크"],
    "news_id": ["뉴스 식별자", "뉴스식별자", "id"],
}


def read_bigkinds(raw_dir=RAW_DIR):
    """raw 폴더의 빅카인즈 엑셀(.xlsx)을 모두 읽어 표준 열(date, press, title, body, keywords, url, news_id)로"""
    files = sorted(Path(raw_dir).glob("*.xlsx"))
    frames = []
    for f in files:
        try:                                     # calamine 이 있으면 훨씬 빠르게 읽음 (pip install python-calamine)
            x = pd.read_excel(f, dtype=str, engine="calamine")
        except ImportError:
            x = pd.read_excel(f, dtype=str)
        out = pd.DataFrame()
        for std, cands in COLUMN_CANDIDATES.items():
            col = next((c for c in cands if c in x.columns), None)
            out[std] = x[col] if col else ""
        out["file"] = f.name
        frames.append(out)
    if not frames:
        return pd.DataFrame(columns=list(COLUMN_CANDIDATES) + ["file"])
    news = pd.concat(frames, ignore_index=True).fillna("")
    news["date"] = pd.to_datetime(news["date"].astype(str).str[:8], format="%Y%m%d", errors="coerce")
    news = news.dropna(subset=["date"])
    # 같은 기사가 여러 파일에 들어 있으면 하나만 (식별자 → 없으면 제목+날짜)
    key = news["news_id"].where(news["news_id"] != "", news["title"] + news["date"].astype(str))
    news = news.loc[~key.duplicated()].reset_index(drop=True)
    return news
