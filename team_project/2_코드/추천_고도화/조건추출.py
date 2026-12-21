"""[1-1단계] 질문에서 조건(지역·월·테마·동행·편의조건·한적)을 뽑아요.

LLM 없이 '사전 + 정규식'만 씁니다. 규칙이 눈에 보이니 고치기 쉬워요.
    예) "가을에 경북에서 단풍 보기 좋은 한적한 곳"
     → {"지역": "경북", "월": [9, 10, 11], "테마": ["단풍"], "한적": True, ...}

혼자 실행해 보기:  python 조건추출.py
"""
import re
from 공통설정 import read_sheet

# ── 1. 지역 사전 ──────────────────────────────────────────
# 데이터에 있는 광역 지역 이름(서울, 경북 ...)과, 사람들이 자주 쓰는 다른 이름
REGION_ALIAS = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종시": "세종",
    "경기도": "경기", "강원도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전라북도": "전북", "전라남도": "전남", "경상북도": "경북", "경상남도": "경남", "제주도": "제주",
    "경상도": None, "전라도": None, "충청도": None,   # 남북을 모르면 지역을 정하지 않음
}

# ── 2. 계절·특별한 때 → 월 ────────────────────────────────
SEASON_MONTHS = {
    "봄": [3, 4, 5], "여름": [6, 7, 8], "가을": [9, 10, 11], "겨울": [12, 1, 2],
    "연말": [12], "크리스마스": [12], "설날": [1, 2], "추석": [9, 10], "여름휴가": [7, 8], "휴가철": [7, 8],
}

# ── 3. 테마 사전 (데이터의 '테마' 칸 이름 → 질문에 나올 만한 말) ──
# 주의: '산' 한 글자는 '부산', '울산'에도 들어 있어서 쓰지 않아요.
THEME_WORDS = {
    "단풍":      r"단풍|낙엽|은행나무|가을\s?산",
    "꽃구경":    r"꽃|벚꽃|매화|유채|진달래|철쭉|수국|튤립|코스모스|핑크뮬리|해바라기|동백",
    "바다·해변": r"바다|해변|해수욕|바닷가|해안|섬|갯벌|일출|오션",
    "산·숲·계곡": r"등산|산행|숲|계곡|폭포|트레킹|둘레길|휴양림|자연|명산|오름",
    "역사·문화": r"역사|문화재|유적|고궁|궁궐|사찰|절\b|한옥|박물관|전통|서원|왕릉",
    "체험·먹거리": r"체험|먹거리|맛집|시장|음식|먹방|공방",
    "축제·야경": r"축제|야경|밤에|불빛|조명|빛축제|페스티벌",
    "겨울 여행": r"눈꽃|설경|눈\s?구경|스키|썰매|얼음",
}

# ── 4. 누구와 가나요? (동행) ──────────────────────────────
COMPANION_WORDS = {
    "아이": r"아이|아기|어린이|키즈|유아|자녀",
    "가족": r"가족|온 가족",
    "부모님": r"부모님|어르신|엄마|아빠|효도|노인",
    "연인": r"연인|커플|데이트|애인|여자친구|남자친구",
    "친구": r"친구|동창|우정",
    "혼자": r"혼자|나홀로|혼행|1인",
    "반려동물": r"반려|강아지|애견|댕댕|멍멍",
}

# ── 5. 꼭 지켜야 하는 편의 조건 (데이터의 Y/N 칸 이름 → 질문에 나올 만한 말) ──
FLAG_WORDS = {
    "실내": r"실내|비\s?(가|오|올|와)|우천|추운 날|더운 날",
    "반려동물가능": r"반려|강아지|애견|댕댕",
    "휠체어가능": r"휠체어|장애인|거동",
    "유모차대여": r"유모차",
    "무료": r"무료|공짜|입장료 없",
}

# 동행에 따라 '있으면 좋은' 조건 (필수는 아님 → 점수에 조금 더해 줌)
COMPANION_PREFER = {"아이": ["유모차대여"], "부모님": ["휠체어가능"]}

QUIET_WORDS = r"한적|조용|덜 붐비|안 붐비|붐비지 않|사람\s?(이|도)?\s?(적|없|많지 않)|여유롭|호젓"

# 데이터에서 지역 이름 목록과 시군구 목록 만들기 (처음 한 번만)
_rag = read_sheet("rag_문서")
REGIONS = sorted(_rag["region"].dropna().unique(), key=len, reverse=True)


def _make_city_table():
    """'경주시' → '경주' 처럼 줄인 이름도 찾을 수 있게 표를 만듦. 예: {'경주': ('경북', '경주시')}"""
    table = {}
    for region, city in _rag[["region", "시군구"]].dropna().drop_duplicates().itertuples(index=False):
        names = {city}
        short = re.sub(r"(시|군|구)$", "", city)
        if len(short) >= 2:                      # '중구'→'중' 처럼 한 글자가 되면 오해가 많아서 뺌
            names.add(short)
        for name in names:
            if name not in REGIONS:              # '광주시'(경기)와 '광주'(광역시)가 겹치는 문제 피하기
                table[name] = (region, city)
    return table


CITY_TABLE = _make_city_table()


def extract_conditions(question):
    """질문 한 줄 → 조건 사전(dict)"""
    q = question.strip()

    # 지역: 광역 이름 → 별칭 → 시군구 이름 순서로 찾기
    region, city = None, None
    for alias, name in REGION_ALIAS.items():
        if alias in q:
            region = name
            break
    if region is None:
        region = next((r for r in REGIONS if r in q), None)
    for name, (r, c) in sorted(CITY_TABLE.items(), key=lambda x: -len(x[0])):
        if name in q:
            city = c
            region = region or r
            break

    # 월: "10월", "10 월" 같은 숫자 + 계절 단어
    months = [int(m) for m in re.findall(r"(\d{1,2})\s*월", q) if 1 <= int(m) <= 12]
    for word, ms in SEASON_MONTHS.items():
        if word in q:
            months += ms

    themes = [t for t, pat in THEME_WORDS.items() if re.search(pat, q)]
    companions = [c for c, pat in COMPANION_WORDS.items() if re.search(pat, q)]
    flags = [f for f, pat in FLAG_WORDS.items() if re.search(pat, q)]
    prefer = sorted({p for c in companions for p in COMPANION_PREFER.get(c, []) if p not in flags})

    return {
        "지역": region,
        "시군구": city,
        "월": sorted(set(months)),
        "테마": themes,
        "동행": companions,
        "필수조건": flags,        # Y/N 칸이 꼭 Y여야 하는 조건
        "선호조건": prefer,       # Y면 점수를 조금 더 주는 조건
        "한적": bool(re.search(QUIET_WORDS, q)),
    }


if __name__ == "__main__":
    examples = [
        "가을에 경북에서 단풍 보기 좋은 한적한 곳 추천해줘",
        "제주에서 10월에 한적한 곳 추천해줘",
        "비 오는 날 서울에서 아이랑 갈 만한 곳",
        "강아지랑 갈 수 있는 부산 바다",
        "부모님 모시고 경주 역사 여행",
        "휠체어로 갈 수 있는 무료 박물관",
    ]
    for ex in examples:
        print(ex)
        print("   →", extract_conditions(ex))
