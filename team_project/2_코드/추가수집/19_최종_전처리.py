# ============================================================================
#  19_최종_전처리.py
#  머신러닝과 RAG 가 함께 쓰는 최종 엑셀 파일 1개 만들기
# ============================================================================
#
#  실행:  python 19_최종_전처리.py
#
#  읽는 파일 (입력)
#     data/final/최종_통합데이터.xlsx            ← 17_통합_전처리.py 결과
#     ml/결과/예측_1팀_랜덤포레스트CV_회귀.csv   ← 팀 대표 모델의 월별 예측
#        (없으면 data/input 의 사본, 둘 다 없으면 점수 없이 만듦)
#  만드는 파일 (결과)
#     data/final/최종_ML_RAG_데이터.xlsx
#
#  결과 파일의 시트
#     [머신러닝] train / test / predict  — 기존 30칸(X_COLS) 그대로 + 추가 힌트 31칸(추가칸목록 시트)
#     [RAG]      rag_문서                — document(본문) + 필터용 칸(실내/무료/주차가능 ...)
#                월별_추천               — spot_id + 월 → ML 예상 붐빔점수 (검색 후 다시 정렬할 때 사용)
#     [서비스]   관광지 / 집중률_일별 / 날씨예보_일별 / 예정축제 / 지역방문자_월별
#
#  순서
#     0. 파일 읽기 + 글자 정리
#     1. 검색 필터용 Y/N 칸 만들기
#     2. 테마 태그 보완
#     3. 월별 ML 예측 → 한적한 달 / 붐비는 달
#     4. RAG 문서 만들기
#     5. 머신러닝 추가 힌트 31칸 만들기
#     6. 저장
# ============================================================================

import re                       # 글자 패턴 찾기 (정규식)
from datetime import date
from pathlib import Path
import pandas as pd


# ============================================================================
# 0. 파일 위치 + 읽기
# ============================================================================
ROOT = Path(__file__).resolve().parent                     # 이 코드 파일이 있는 폴더
TEAM = Path(__file__).resolve().parents[2]                # E:\team_project (2_코드/추가수집 의 두 단계 위)
SRC_FILE = TEAM / "3_결과" / "최종데이터" / "최종_통합데이터.xlsx"
OUT_FILE = TEAM / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"

# 팀 대표 모델 예측: ml 폴더에서 RandomForest_CV.py 를 돌린 결과가 있으면 그것, 없으면 data/input 의 사본
ML_PRED_FILE = TEAM / "2_코드" / "머신러닝" / "결과" / "예측_1팀_랜덤포레스트CV_회귀.csv"
if not ML_PRED_FILE.exists():
    ML_PRED_FILE = TEAM / "1_원본" / "추가수집_입력" / "예측_1팀_랜덤포레스트CV_회귀.csv"

x = pd.read_excel(SRC_FILE, sheet_name=None)               # 모든 시트를 {시트이름: 표} 로 읽음
spot = x["관광지"].copy()                                  # 관광지 1곳 = 1행

# 이전 RAG 문서: spot_id → document 글
old_doc = x["rag_문서"].set_index("spot_id")["document"]

# 올바른 소개글: spot_id → 관광지 시트 overview (줄바꿈은 띄어쓰기로 바꿔 한 줄로)
intro_of = {sid: " ".join(str(ov).split()) for sid, ov in zip(spot["spot_id"], spot["overview"]) if pd.notna(ov) and str(ov).strip()}

# [2026-12-19 추가] 소개글이 엉뚱한 곳(시설·식당) 글로 받아진 관광지 → 직접 고친 소개글로 바꿈
# 덕유산: TourAPI 이름 검색이 '무주덕유산곤도라'(곤돌라 시설) 글을 가져왔음
INTRO_FIX = {
    "덕유산": "덕유산은 전북 무주·장수와 경남 거창·함양에 걸쳐 있는 산으로, 1975년 열 번째 국립공원으로 지정되었다. "
             "최고봉 향적봉(1,614m)에서 남덕유산까지 이어지는 능선이 웅장하고, 무주구천동 계곡은 33경으로 불리는 "
             "폭포와 소가 이어져 여름 피서지로 사랑받는다. 봄에는 철쭉, 가을에는 단풍이 아름답고, 겨울에는 상고대와 "
             "눈꽃이 피어 설경 산행지로 유명하다. 정상 부근에는 주목과 구상나무 군락이 자라며, 무주덕유산리조트의 "
             "곤돌라로 설천봉까지 오른 뒤 걸어서 향적봉 정상에 쉽게 닿을 수 있다.",
}
for sid, name in zip(spot["spot_id"], spot["spot"]):
    if name in INTRO_FIX:
        intro_of[sid] = INTRO_FIX[name]
        spot.loc[spot["spot_id"] == sid, "overview"] = INTRO_FIX[name]


def clean(text):
    """문서 글자 정리: 빈값 → None, 출처 꼬리표 지우기, 붙어 버린 단어 띄우기"""
    if pd.isna(text):
        return None
    text = str(text)
    if text.strip() in ("", "nan"):
        return None
    text = re.sub(r"_무장애\s*편의\S*", "", text)                    # 수집할 때 붙은 꼬리표 (_무장애 편의시설 ...) 지우기
    text = re.sub(r"가능요금\s*\((.+?)\)", r"가능 (요금 \1)", text)  # '가능요금 (무료)' → '가능 (요금 무료)'
    text = re.sub(r"\s+", " ", text)                                 # 공백 여러 개 → 1개
    return text.strip()


CLEAN_COLS = ["운영시간", "휴무일", "입장료", "주차", "문의처", "체험", "무장애_주차", "무장애_출입로", "무장애_화장실",
              "무장애_휠체어대여", "유아_유모차", "유아_수유실", "반려동물_동반", "반려동물_가능견종", "반려동물_준비사항", "주소"]
for col in CLEAN_COLS:
    spot[col] = spot[col].map(clean)                       # .map(함수) : 칸의 값마다 함수 적용


# ============================================================================
# 1. 검색 필터용 Y/N 칸   (빈칸 = 정보 없음)
# ============================================================================
def yes_or_no(text, no_pattern):
    """정보가 없으면 None, no_pattern(예: '불가|없음')이 있으면 'N', 아니면 'Y'"""
    if not isinstance(text, str):                          # 빈칸(NaN/None) = 정보 없음
        return None
    if re.search(no_pattern, text):
        return "N"
    return "Y"


# 이름에 이런 단어가 있으면 실내 관광지로 봄
INDOOR_WORDS = r"박물관|미술관|전시관|기념관|과학관|아쿠아리움|역사관|동굴|굴$|전당|뮤지엄|코엑스|형무소|타워|비엔날레"


def is_indoor(name):
    if re.search(INDOOR_WORDS, name):
        return "Y"
    return "N"


def is_free(text):
    """입장료 글에 '숫자+원'이 있으면 유료(N), '무료'가 있으면 Y, 둘 다 없으면 모름(None)"""
    if not isinstance(text, str):
        return None
    if re.search(r"\d[\d,]*\s*원", text):
        return "N"
    if "무료" in text:
        return "Y"
    return None


def parking_ok(text):
    return yes_or_no(text, r"불가|없음")


def pet_ok(text):
    return yes_or_no(text, r"불가")


def wheelchair_ok(text):
    return yes_or_no(text, r"불가|어렵|어려움")


def stroller_ok(text):
    return yes_or_no(text, r"불가|없음")


def get_sigungu(address):
    """주소의 두 번째 단어 = 시군구.  예) '강원특별자치도 원주시 ...' → '원주시'"""
    if not isinstance(address, str):
        return ""
    words = address.split()
    if len(words) >= 2:
        return words[1]
    return ""


spot["실내"] = spot["spot"].map(is_indoor)
spot["무료"] = spot["입장료"].map(is_free)
spot["주차가능"] = spot["주차"].map(parking_ok)
spot["반려동물가능"] = spot["반려동물_동반"].map(pet_ok)
spot["휠체어가능"] = spot["무장애_출입로"].map(wheelchair_ok)
spot["유모차대여"] = spot["유아_유모차"].map(stroller_ok)
spot["시군구"] = spot["주소"].map(get_sigungu)


# ============================================================================
# 2. 테마 태그 보완
#    ① 사진 30% 이상 + 사진 10장 이상이면 태그 추가
#    ② 소개글에 키워드사전의 단어가 있으면 태그 추가
# ============================================================================
# 키워드사전 → {테마 그룹: '단어1|단어2|...'} (정규식에서 | 는 '또는')
group_pattern = {}
for group_name, rows in x["키워드사전"].groupby("그룹"):
    all_words = ", ".join(rows["소개글에서 찾는 단어"]).split(", ")
    group_pattern[group_name] = "|".join(all_words)


def get_intro(spot_id):
    """관광지 소개글 꺼내기

    [2026-12-18 수정] 예전에는 이전 RAG 문서의 '소개:' 줄을 썼는데, 그 줄에 근처 식당·숙소 글이
    잘못 들어간 곳이 있었음 (예: 주왕산 → '주왕산가든'). 그래서 관광지 시트의 overview
    (content_id로 받은 올바른 소개글)를 먼저 쓰고, 비어 있을 때만 이전 문서의 줄을 씀.
    """
    text = intro_of.get(spot_id, "")
    if text:
        return text
    doc = old_doc.get(spot_id)
    if not isinstance(doc, str):
        return ""
    found = re.search(r"소개: (.*)", doc)                  # . 은 줄바꿈 전까지
    if found:
        return found.group(1)
    return ""


# 사진 칸 이름 → 붙일 태그
PHOTO_TAG = {"autumn": "단풍", "flower": "꽃구경", "snow": "겨울 여행", "beach": "바다·해변"}

themes = []
for i in spot.index:                                       # 관광지 한 곳씩
    # 이미 있던 태그 ('산·숲·계곡, 역사·문화' → ['산·숲·계곡', '역사·문화'])
    tags = []
    for t in str(spot.at[i, "theme_keywords"]).split(", "):
        if t and t != "nan":
            tags.append(t)

    # ① 사진 기준
    for photo_col, tag in PHOTO_TAG.items():
        if tag not in tags and spot.at[i, "n_photos"] >= 10 and spot.at[i, photo_col] >= 0.3:
            tags.append(tag)

    # ② 소개글 키워드 기준
    intro = get_intro(spot.at[i, "spot_id"])
    for tag, pattern in group_pattern.items():
        if tag not in tags and re.search(pattern, intro):
            tags.append(tag)

    themes.append(", ".join(tags))
spot["테마"] = themes

# 태그가 하나도 없던 관광지는 직접 지정 (소개글·사진을 보고 판단)
MANUAL_THEME = {"대청호": "산·숲·계곡", "명동": "체험·먹거리", "전동성당": "역사·문화",
                "청계천": "축제·야경", "황리단길": "체험·먹거리, 역사·문화"}
fixed = []
for name, theme in zip(spot["spot"], spot["테마"]):
    if theme:
        fixed.append(theme)
    else:
        fixed.append(MANUAL_THEME.get(name, ""))
spot["테마"] = fixed


# [2026-12-19 추가] '바다·해변' 태그 검수
# 예전 태그(theme_keywords)는 이름 끝 글자(대·도·섬·포)나 '일출·노을·물놀이' 같은 약한 단어로도 붙어서
# 첨성대, 남이섬, 이월드, 홍대거리('마포구'의 '포구') 같은 내륙 관광지에도 바다 태그가 붙었음.
# → 아래 셋 중 하나라도 맞을 때만 바다 태그를 남김
#    ① 사진 10장 이상 + 바다 사진 30% 이상
#    ② 소개글에 바다를 뜻하는 단어가 있음 ('동해안 인근', '마포구' 같은 말은 빼고 봄)
#    ③ 이름에 해수욕장·해변·항·섬·도 등이 있고 직접 확인한 바닷가 (SEA_KEEP)
#    단, 소개글에 바다가 '보인다'는 말만 있는 내륙 관광지는 SEA_NOT 으로 뺌
SEA_WORDS = r"바다|해안|해변|해수욕|등대|갯벌|포구|무인도|유인도|부속 섬|서핑"
SEA_KEEP = ["교동도", "신안퍼플섬"]                    # 실제 섬인데 소개글에 바다 단어가 없음
SEA_NOT = ["설악산", "김광석다시그리기길", "보성녹차밭", "용두산공원", "세종호수공원", "태화강국가정원",
           "우포늪", "감은사지", "미황사", "고창고인돌", "강릉중앙시장"]


def has_sea_word(text):
    text = re.sub(r"마포구|[동서남]해안|모래해변이 있는 물놀이섬", "", str(text))   # 바다가 아닌데 걸리는 말 지우기
    return re.search(SEA_WORDS, text) is not None


sea_fixed = []
for i in spot.index:
    name = spot.at[i, "spot"]
    tags = [t for t in spot.at[i, "테마"].split(", ") if t]
    photo_sea = spot.at[i, "n_photos"] >= 10 and spot.at[i, "beach"] >= 0.3
    is_sea = (photo_sea or has_sea_word(get_intro(spot.at[i, "spot_id"])) or name in SEA_KEEP) and name not in SEA_NOT
    if is_sea and "바다·해변" not in tags:
        tags.append("바다·해변")
    if not is_sea and "바다·해변" in tags:
        tags.remove("바다·해변")
    sea_fixed.append(", ".join(tags))
spot["테마"] = sea_fixed
print("바다·해변 태그:", spot["테마"].str.contains("바다·해변").sum(), "곳")


# ============================================================================
# 3. 월별 ML 예측 → 한적한 달 / 붐비는 달
# ============================================================================
p = x["predict"]
month = p[["spot_id", "spot", "region", "month", "temp", "rain", "in_season"]]
month = month.rename(columns={"month": "월", "temp": "평년기온", "rain": "평년강수량", "in_season": "제철점수"})

if ML_PRED_FILE.exists():
    ml = pd.read_csv(ML_PRED_FILE, encoding="utf-8-sig")
    ml = ml.rename(columns={"month": "월", "value": "예상붐빔점수"})
    month = month.merge(ml[["spot_id", "월", "예상붐빔점수"]], on=["spot_id", "월"], how="left")
    month["예상붐빔점수"] = month["예상붐빔점수"].round(1)

    # 관광지 안에서 점수가 낮은 순서 = 한적한 순위 (1 = 가장 한적)
    # method="first" : 점수가 같으면 표에서 먼저 나온 달이 앞 순위
    month["한적한순위"] = month.groupby("spot_id")["예상붐빔점수"].rank(method="first").astype(int)

    # 한적한 달: 순위 1~3 인 달을 월 순서대로 → '1월, 2월, 12월'
    quiet_of = {}
    top3 = month[month["한적한순위"] <= 3].sort_values("월")
    for spot_id, rows in top3.groupby("spot_id"):
        quiet_of[spot_id] = ", ".join(f"{m}월" for m in rows["월"])

    # 붐비는 달: 점수가 높은 달 3개를 월 순서대로 (2026-12-19: 1개 → 3개, RAG 문서·React 화면과 맞춤)
    busy_of = {}
    top3_busy = month[month["한적한순위"] >= 10].sort_values("월")      # 12달 중 순위 10~12 = 가장 붐비는 3달
    for spot_id, rows in top3_busy.groupby("spot_id"):
        busy_of[spot_id] = ", ".join(f"{m}월" for m in rows["월"])

    spot["한적한달_ML"] = spot["spot_id"].map(quiet_of)     # 없는 관광지는 빈칸
    spot["붐비는달_ML"] = spot["spot_id"].map(busy_of)
else:
    spot["한적한달_ML"] = None
    spot["붐비는달_ML"] = None
    print("[알림] ML 예측 파일이 없어 점수 없이 만듭니다:", ML_PRED_FILE)


# ============================================================================
# 4. RAG 문서 만들기
# ============================================================================
def mark_far_station(found):
    """'평년 날씨(OO 관측소, 45.2km)' 에서 거리가 30km 보다 멀면 뒤에 참고용 표시 붙이기"""
    text = found.group(1)
    km = float(found.group(3))
    if km > 30:
        return text + " ※ 관측소가 멀어 참고용"
    return text


def make_doc(r):
    """관광지 1곳(r)의 RAG 문서 = 이전 문서 앞부분(위치·사진·날씨·소개) + 새 이용정보"""
    # 이전 문서에서 '이용 정보:' 앞부분만 사용
    head = str(old_doc.get(r.spot_id, "")).split("\n이용 정보:")[0]

    # 소개 줄: 이전 문서의 소개(식당 글이 섞인 곳이 있음) 대신 올바른 소개글로 바꿈
    intro = get_intro(r.spot_id)
    if intro and "소개:" in head:
        head = re.sub(r"소개:[^\n]*", lambda m: "소개: " + intro, head)
    elif intro:
        head = head + "\n소개: " + intro

    # 테마 줄: 보완한 테마로 바꾸고, 테마 줄이 없던 문서에는 두 번째 줄에 새로 넣음
    if "테마 키워드:" in head:
        head = re.sub(r"테마 키워드:[^\n]*", f"테마 키워드: {r.테마}", head)
    elif r.테마 and "\n" in head:
        head = head.replace("\n", f"\n테마 키워드: {r.테마}\n", 1)     # 첫 줄바꿈 1번만 바꿈

    # 관측소가 30km 보다 멀면 참고용이라고 표시
    head = re.sub(r"(평년 날씨\((.+?) 관측소, ([\d.]+)km\))", mark_far_station, head)

    # 이용 정보 (값이 있는 것만 '항목: 값' 한 줄씩)
    info = [("주소", r.주소), ("운영시간", r.운영시간), ("휴무일", r.휴무일), ("입장료", r.입장료), ("주차", r.주차),
            ("문의", r.문의처), ("홈페이지", r.홈페이지), ("체험", r.체험),
            ("장애인 주차", r.무장애_주차), ("휠체어 출입", r.무장애_출입로), ("장애인 화장실", r.무장애_화장실),
            ("휠체어 대여", r.무장애_휠체어대여), ("유모차", r.유아_유모차), ("수유실", r.유아_수유실),
            ("반려동물 동반", r.반려동물_동반), ("반려동물 가능 견종", r.반려동물_가능견종), ("반려동물 준비사항", r.반려동물_준비사항)]
    lines = []
    for title, value in info:
        if isinstance(value, str) and value.strip():
            lines.append(f"{title}: {value}")

    if r.실내 == "Y":
        lines.append("실내 관광지: 비 오는 날에도 방문하기 좋음")

    # 주변 시설: 0곳은 '없음'이 아니라 '못 찾음'일 수 있어서 쓰지 않음
    near = []
    if r.주변_주차장수 > 0:
        near.append(f"주차장 {r.주변_주차장수}곳")
    if r.주변_공중화장실수 > 0:
        near.append(f"공중화장실 {r.주변_공중화장실수}곳")
    if near:
        lines.append("주변 시설(근처, 관광지 자체 시설 아닐 수 있음): " + ", ".join(near))

    if pd.notna(r.검색_최고달):
        lines.append(f"검색 관심이 가장 높은 달: {int(r.검색_최고달)}월")
    if isinstance(r.한적한달_ML, str):
        lines.append(f"방문 시기 참고(ML 예측, 실제 혼잡도 아님): 한적한 달 {r.한적한달_ML} / 붐비는 달 {r.붐비는달_ML}")
    if not lines:
        lines.append("이용 정보 없음 (방문 전 확인 필요)")

    return head + "\n이용 정보:\n" + "\n".join(lines)


docs = []
for r in spot.itertuples():                                # 한 줄씩 (r.칸이름 으로 값 꺼냄)
    docs.append(make_doc(r))
spot["document"] = docs

# rag_문서 시트: 필터용 칸 + document
META_COLS = ["spot_id", "spot", "region", "시군구", "테마", "제철달", "실내", "무료", "주차가능", "반려동물가능", "휠체어가능", "유모차대여"]
rag = spot.rename(columns={"season_months": "제철달"})[META_COLS + ["document"]]
rag = rag.fillna({"테마": "", "제철달": "", "시군구": ""})


# ============================================================================
# 5. 머신러닝 추가 힌트 31칸 (숫자만, 빈칸 없음, 미래 정보가 섞이지 않게)
# ============================================================================
# 5-1. 관광지마다 1줄인 힌트 표 f
f = pd.DataFrame()
f["spot_id"] = spot["spot_id"]
f["lat"] = spot["lat"]
f["lon"] = spot["lon"]
f["n_photos"] = spot["n_photos"].fillna(0)

# Y/N 칸 → 1/0 숫자
YN_TO_ENGLISH = {"실내": "is_indoor", "무료": "is_free", "주차가능": "has_parking", "반려동물가능": "pet_ok",
                 "휠체어가능": "wheelchair_ok", "유모차대여": "stroller_ok"}
for kor, eng in YN_TO_ENGLISH.items():
    f[eng] = (spot[kor] == "Y").astype(int)

f["near_parking"] = spot["주변_주차장수"]
f["near_toilet"] = spot["주변_공중화장실수"]
f["near_festival"] = spot["주변_축제수"]
f["cnctr_30d"] = spot["향후30일_평균집중률"].fillna(spot["향후30일_평균집중률"].mean())   # 빈칸은 전체 평균으로
f["cnctr_estimated"] = (spot["집중률_추정여부"] == "추정").astype(int)

# 분류코드 앞 2글자 → 칸마다 1/0  (NA=자연, HS=역사 ...)
category = spot["분류코드"].fillna("").str[:2]
for code in ["NA", "HS", "VE", "EX", "LS", "SH"]:
    f["cat_" + code] = (category == code).astype(int)

# 테마 → 칸마다 1/0
THEME_TO_ENGLISH = {"산·숲·계곡": "nature", "역사·문화": "culture", "꽃구경": "flower", "겨울 여행": "winter",
                    "바다·해변": "sea", "체험·먹거리": "activity", "단풍": "foliage", "축제·야경": "festival"}
for kor, eng in THEME_TO_ENGLISH.items():
    f["theme_" + eng] = spot["테마"].str.contains(kor, regex=False).astype(int)

# 5-2. 관광지 × 달 힌트: 검색 관심도
#      학습 기간(2023년까지) 평균만 사용 → 시험 기간 정보가 섞이지 않음
tr = x["검색트렌드_월별"]
search = tr[tr["year"] <= 2023].groupby(["spot_id", "month"], as_index=False)["검색비율"].mean()
search = search.rename(columns={"검색비율": "search_month_avg"})

# 관광지마다 검색이 가장 많은 달 = 1
peak = search.loc[search.groupby("spot_id")["search_month_avg"].idxmax(), ["spot_id", "month"]]
peak["search_peak_month"] = 1

# 5-3. 관광지 × 달 힌트: 그 달에 열리는 주변 축제 수
fest_rows = []                                             # (spot_id, 월) 을 모을 목록
for spot_id, start, end in zip(x["주변축제"]["spot_id"], x["주변축제"]["시작일"], x["주변축제"]["종료일"]):
    start_month = pd.to_datetime(start, errors="coerce").month
    end_month = pd.to_datetime(end, errors="coerce").month
    if pd.isna(start_month) or pd.isna(end_month):         # 날짜가 이상하면 건너뜀
        continue
    start_month = int(start_month)
    end_month = int(end_month)
    if start_month <= end_month:                           # 예) 4월~6월 → 4, 5, 6
        months = list(range(start_month, end_month + 1))
    else:                                                  # 예) 12월~2월 (해를 넘김) → 12, 1, 2
        months = list(range(start_month, 13)) + list(range(1, end_month + 1))
    for m in months:
        fest_rows.append((spot_id, m))
fest = pd.DataFrame(fest_rows, columns=["spot_id", "month"])
fest = fest.groupby(["spot_id", "month"]).size().reset_index(name="festival_in_month")   # 같은 (관광지, 달) 개수


def add_features(df):
    """train / test / predict 표에 추가 힌트 칸을 붙이기"""
    out = df.copy()
    if "검색비율" in out.columns:                         # 같은 달 검색값은 정답과 겹쳐서 빼기
        out = out.drop(columns=["검색비율"])
    out = out.merge(f, on="spot_id", how="left")
    out = out.merge(search, on=["spot_id", "month"], how="left")
    out = out.merge(peak, on=["spot_id", "month"], how="left")
    out = out.merge(fest, on=["spot_id", "month"], how="left")
    # 검색 평균이 빈칸이면 → 같은 달 전체 관광지 평균으로 채움
    out["search_month_avg"] = out["search_month_avg"].fillna(out.groupby("month")["search_month_avg"].transform("mean"))
    # 최고달이 아니거나 축제가 없으면 빈칸 → 0
    out["search_peak_month"] = out["search_peak_month"].fillna(0).astype(int)
    out["festival_in_month"] = out["festival_in_month"].fillna(0).astype(int)
    assert len(out) == len(df)                             # 붙이다가 행 수가 바뀌면 안 됨
    return out


train = add_features(x["train"])
test = add_features(x["test"])
predict = add_features(x["predict"])

# 새로 생긴 칸 이름 목록 (= 추가 힌트 31칸)
NEW_COLS = []
for col in train.columns:
    if col not in x["train"].columns and col != "검색비율":
        NEW_COLS.append(col)
assert train[NEW_COLS].isna().sum().sum() == 0, "train 추가 힌트에 빈칸이 있습니다"
assert predict[NEW_COLS].isna().sum().sum() == 0, "predict 추가 힌트에 빈칸이 있습니다"


# ============================================================================
# 6. 저장
# ============================================================================
# 6-1. 관광지 시트 (서비스 화면용 칸만, 한글 이름으로)
spot_sheet = spot.rename(columns={"season_months": "제철달", "busy_months": "입장객많은달", "photo_months": "사진많은달",
                                  "overview": "소개", "향후30일_평균집중률": "향후30일_집중률"})
spot_sheet["대표사진"] = spot_sheet["대표사진"].fillna(spot_sheet["photo_url"])   # 대표사진이 없으면 photo_url
SPOT_COLS = ["spot_id", "spot", "region", "시군구", "lat", "lon", "content_id", "주소", "테마", "제철달", "입장객많은달",
             "사진많은달", "한적한달_ML", "붐비는달_ML", "검색_최고달", "실내", "무료", "주차가능", "반려동물가능",
             "휠체어가능", "유모차대여", "운영시간", "휴무일", "입장료", "주차", "문의처", "홈페이지", "대표사진",
             "무장애_출입로", "무장애_화장실", "반려동물_동반", "반려동물_준비사항", "향후30일_집중률", "집중률_추정여부", "소개"]
spot_sheet = spot_sheet[SPOT_COLS]

# 6-2. 예정축제: 오늘 이후에 끝나는 축제만
end_date = pd.to_datetime(x["주변축제"]["종료일"], errors="coerce")
fest_next = x["주변축제"][end_date >= pd.Timestamp(date.today())]

# 6-3. 읽어보기 / 칸설명
guide = pd.DataFrame({"안내": [
    "19_최종_전처리.py 가 만든 파일입니다. 직접 고치지 말고 코드를 다시 실행하세요.",
    "[머신러닝] train/test/predict — 기존 30칸(X_COLS) + 추가칸목록 31칸. 공통.py load_data()로 읽힘",
    "[RAG] rag_문서 — document는 임베딩 본문, 나머지 칸은 필터용 메타데이터 / 월별_추천 — ML 점수 재정렬용",
    "Y/N 빈칸 = 정보 없음. 예상붐빔점수는 상대적 붐빔 예측(실제 혼잡도·만족도 아님). 집중률 추정여부 확인.",
    "평년 날씨(월별)와 단기예보(날씨예보_일별)는 다른 값입니다.",
]})
desc_new = pd.DataFrame({"칸": ["추가칸목록 시트"], "뜻": ["머신러닝 추가 힌트 31칸"], "어디에 쓰나": ["X_COLS에 더해서 사용"]})
desc = pd.concat([x["칸설명"], desc_new])

# 6-4. 시트 이름 : 저장할 표   (이 순서대로 엑셀에 들어감)
sheets = {
    "읽어보기": guide,
    "train": train,
    "test": test,
    "predict": predict,
    "rag_문서": rag,
    "월별_추천": month,
    "관광지": spot_sheet,
    "집중률_일별": x["집중률_일별"],
    "날씨예보_일별": x["날씨예보_일별"],
    "예정축제": fest_next,
    "지역방문자_월별": x["지역방문자_월별"],
    "칸설명": desc,
    "추가칸목록": pd.DataFrame({"X_COLS_NEW": NEW_COLS}),
}
with pd.ExcelWriter(OUT_FILE) as writer:
    for sheet_name, table in sheets.items():
        table.to_excel(writer, sheet_name=sheet_name, index=False)
        print(f"  {sheet_name}: {len(table)}행 x {table.shape[1]}칸")
print("저장:", OUT_FILE)
