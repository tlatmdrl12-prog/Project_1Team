# ============================================================================
#  17_통합_전처리.py
#  이전 전처리 결과 + 추가로 수집한 데이터 → 엑셀 파일 1개로 합치기
# ============================================================================
#
#  실행:  python 17_통합_전처리.py
#
#  읽는 파일 (입력)
#     1_원본/추가수집_입력/전처리_결과_한파일.xlsx   ← 이전 전처리 결과 (train/test/predict/관광지/rag_문서 ...)
#     3_결과/추가수집_결과/*.csv                     ← 00~11번 코드로 수집한 결과
#  만드는 파일 (결과)
#     3_결과/최종데이터/최종_통합데이터.xlsx
#
#  두 데이터 모두 관광지 번호(spot_id 1~297)가 같아서, spot_id 를 기준으로 붙입니다.
#  원본 CSV 는 고치지 않습니다. 수집을 다시 했으면 이 파일만 다시 실행하면 됩니다.
#
#  [처음 보는 말]
#     표(DataFrame) : 엑셀 시트처럼 줄과 칸이 있는 데이터
#     df["칸이름"]   : 표에서 칸 하나 꺼내기
#     merge / join  : 두 표를 같은 번호(spot_id)끼리 옆으로 붙이기 (엑셀 VLOOKUP 과 비슷)
#     groupby       : 같은 값끼리 묶어서 계산하기 (엑셀 피벗 테이블과 비슷)
# ============================================================================

import re                       # 글자 패턴 찾기 (정규식)
import sys
from pathlib import Path        # 파일 경로 다루기
import pandas as pd


# ----------------------------------------------------------------------------
# 0. 파일 위치
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent                 # 이 코드 파일이 있는 폴더
TEAM = Path(__file__).resolve().parents[2]                # E:\team_project (2_코드/추가수집 의 두 단계 위)
OUTPUT_DIR = TEAM / "3_결과" / "추가수집_결과"                  # 수집 결과 CSV 폴더

# 이전 전처리 파일: 실행할 때 경로를 주면 그 파일, 안 주면 기본 위치
if len(sys.argv) > 1:
    PREV_FILE = Path(sys.argv[1])
else:
    PREV_FILE = TEAM / "1_원본" / "추가수집_입력" / "전처리_결과_한파일.xlsx"

FINAL_FILE = TEAM / "3_결과" / "최종데이터" / "최종_통합데이터.xlsx"
FINAL_FILE.parent.mkdir(parents=True, exist_ok=True)   # final 폴더가 없으면 만들기


# ----------------------------------------------------------------------------
# 자주 쓰는 작은 함수들
# ----------------------------------------------------------------------------
def read_csv(file_name):
    """수집 결과 CSV 읽기.
    dtype=str        : 모든 값을 글자로 읽음 (전화번호 앞자리 0 이 사라지지 않게)
    keep_default_na  : 빈칸을 NaN 이 아니라 빈 글자("")로 읽음
    """
    return pd.read_csv(OUTPUT_DIR / file_name, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def first_filled(df, col_list):
    """여러 칸 중에서 '처음으로 값이 있는 칸'의 값을 고름.
    관광지 유형(관광지/문화시설/레포츠...)마다 같은 정보가 다른 칸 이름에 들어 있어서 필요함.
    예) 문의처가 infocenter 칸에 없으면 infocenterculture 칸을 봄
    """
    result = pd.Series("", index=df.index)             # 처음엔 모두 빈칸
    for col in col_list:
        if col not in df.columns:                      # 없는 칸은 건너뜀
            continue
        values = df[col].fillna("")
        # 아직 빈칸인 곳만 이 칸의 값으로 채움
        result = result.where(result != "", values)
    return result


def clean(text):
    """HTML 태그(<br> 같은 것)를 지우고, 여러 칸 공백을 한 칸으로."""
    text = str(text)
    text = re.sub(r"<[^>]+>", " ", text)               # <...> 모양을 공백으로
    text = re.sub(r"\s+", " ", text)                   # 공백 여러 개 → 1개
    return text.strip()                                # 앞뒤 공백 제거


def only_letters(text):
    """이름 비교용: 소문자로 바꾸고 숫자·영어·한글만 남김. 예) '경복궁 (서울)' → '경복궁서울'"""
    text = str(text).lower()
    return re.sub(r"[^0-9a-z가-힣]", "", text)


def get_homepage(text):
    """홈페이지 칸에서 주소(URL)만 뽑기.
    ① <a href="주소"> 모양이면 그 주소
    ② 아니면 http:// 또는 https:// 로 시작하는 부분
    ③ 둘 다 없으면 빈칸
    """
    found = re.search(r'href="([^"]+)"', text)
    if found:
        return found.group(1)
    found = re.search(r"(https?://\S+)", text)
    if found:
        return found.group(1)
    return ""


# ----------------------------------------------------------------------------
# 이전 전처리 파일 읽기
# ----------------------------------------------------------------------------
if not PREV_FILE.exists():
    print("이전 전처리 파일이 없습니다:", PREV_FILE)
    print("1_원본/추가수집_입력 폴더에 전처리_결과_한파일.xlsx 를 넣거나, 경로를 인자로 주세요.")
    raise SystemExit

prev = pd.read_excel(PREV_FILE, sheet_name=None)       # sheet_name=None → 모든 시트를 {시트이름: 표} 로 읽음
old_spots = prev["관광지"]
print("이전 전처리: 관광지", len(old_spots), "곳, train", len(prev["train"]), "행")


# ============================================================================
# 1. 관광지 1곳 = 1행 속성 (TourAPI 상세 + 무장애 + 반려동물)
# ============================================================================
m = read_csv("tour_details_merged.csv")                # 13_merge.py 결과

attr = pd.DataFrame()                                  # 새 속성을 담을 빈 표
attr["spot_id"] = m["spot_id"].astype(int)             # 글자 → 숫자
attr["content_id"] = m["content_id"]
if "tour_detailCommon2_lclsSystm3" in m.columns:
    attr["분류코드"] = m["tour_detailCommon2_lclsSystm3"]
else:
    attr["분류코드"] = ""
attr["주소"] = first_filled(m, ["tour_detailCommon2_addr1", "address"])
attr["홈페이지"] = m["tour_detailCommon2_homepage"].map(get_homepage)    # .map(함수) : 칸의 값마다 함수 적용
attr["대표사진"] = m["tour_detailCommon2_firstimage"]

# 이용 안내
attr["운영시간"] = m["운영시간"].map(clean)
attr["휴무일"] = m["휴무일"].map(clean)
attr["입장료"] = m["입장료"].map(clean)
attr["주차"] = m["주차"].map(clean)
문의처_칸들 = ["tour_detailIntro2_infocenter", "tour_detailIntro2_infocenterculture",
           "tour_detailIntro2_infocenterleports", "tour_detailIntro2_infocentershopping",
           "tour_detailIntro2_infocenterfood"]
attr["문의처"] = first_filled(m, 문의처_칸들).map(clean)
attr["체험"] = m["체험"].map(clean)

# 무장애(장애인·유아 편의) — 채워진 비율이 높은 항목만
attr["무장애_주차"] = m["access_detailWithTour2_parking"].map(clean)
attr["무장애_출입로"] = first_filled(m, ["access_detailWithTour2_route", "access_detailWithTour2_exit"]).map(clean)
attr["무장애_화장실"] = m["access_detailWithTour2_restroom"].map(clean)
attr["무장애_휠체어대여"] = m["access_detailWithTour2_wheelchair"].map(clean)
attr["유아_유모차"] = m["access_detailWithTour2_stroller"].map(clean)
attr["유아_수유실"] = m["access_detailWithTour2_lactationroom"].map(clean)

# 반려동물
attr["반려동물_동반"] = m["pet_detailPetTour2_acmpyTypeCd"].map(clean)
attr["반려동물_가능견종"] = m["pet_detailPetTour2_acmpyPsblCpam"].map(clean)
attr["반려동물_준비사항"] = m["pet_detailPetTour2_acmpyNeedMtr"].map(clean)

# TourAPI 소개글 (5번에서 이전 소개글이 빈 곳을 채울 때 사용)
tour_overview = m["tour_detailCommon2_overview"].map(clean)


# ============================================================================
# 2. 관광지 주변 정보는 '개수'만 관광지 표에 넣음 (자세한 목록은 별도 시트)
# ============================================================================
def count_by_spot(file_name, new_col_name):
    """CSV 에서 관광지(spot_id)마다 몇 줄인지 세기 → 주변 주차장 몇 곳 같은 숫자"""
    d = read_csv(file_name)
    d["spot_id"] = d["spot_id"].astype(int)
    counts = d.groupby("spot_id").size()               # spot_id 별 줄 수
    counts.name = new_col_name
    return counts


attr = attr.set_index("spot_id")                       # spot_id 를 줄 이름으로 → join 으로 붙이기 쉬움
attr = attr.join(count_by_spot("08_parking.csv", "주변_주차장수"))
attr = attr.join(count_by_spot("09_toilet.csv", "주변_공중화장실수"))
attr = attr.join(count_by_spot("05_festival.csv", "주변_축제수"))

# 하나도 없는 관광지는 빈칸이 되므로 0 으로 채우고 정수로
for col in ["주변_주차장수", "주변_공중화장실수", "주변_축제수"]:
    attr[col] = attr[col].fillna(0).astype(int)


# ============================================================================
# 3. 관광지 집중률 (향후 30일)
#    한 관광지에 API 관광지 이름이 여러 개 걸려 있으면 1개만 고름
# ============================================================================
cc = read_csv("01_tour_concentration.csv")
cc["rate"] = pd.to_numeric(cc["cnctrRate"], errors="coerce")   # 글자 → 숫자 (안 되면 빈칸)

picked = []                                            # 관광지마다 고른 결과를 모아 둘 목록
for spot_id, group in cc.groupby("spot_id"):           # 관광지 하나씩
    # 이 관광지에 걸린 API 관광지 이름들 (빈칸 제외, 중복 제외)
    names = group["tAtsNm"].replace("", pd.NA).dropna().unique()

    if len(names) > 1:
        # 우리 관광지 이름과 '글자 수가 가장 비슷한' 이름 1개만 사용
        # 예) '경복궁' ↔ ['경복궁', '경복궁역'] 이면 '경복궁'
        my_name = only_letters(group["query_spot_name"].iloc[0])
        best_name = None
        best_key = None
        for name in names:
            # (글자 수 차이, 이름) 이 가장 작은 것 → 차이가 같으면 가나다순으로 앞선 이름
            key = (abs(len(only_letters(name)) - len(my_name)), name)
            if best_key is None or key < best_key:
                best_key = key
                best_name = name
        group = group[group["tAtsNm"] == best_name]

    picked.append(group)

cc = pd.concat(picked)                                 # 모아 둔 조각들을 다시 하나의 표로


def real_or_estimated(status):
    """match_status 가 estimated 로 시작하면 '추정', 아니면 '실측'"""
    if status.startswith("estimated"):
        return "추정"
    return "실측"


cc["추정여부"] = cc["match_status"].map(real_or_estimated)

# 근거: 추정이면 어디서 추정했는지(fill_source), 실측이면 API 관광지 이름
근거 = []
for status, source, api_name in zip(cc["추정여부"], cc["fill_source"], cc["tAtsNm"]):
    if status == "추정":
        근거.append(source)
    else:
        근거.append("API 관광지명: " + api_name)

conc = pd.DataFrame()
conc["spot_id"] = cc["spot_id"].astype(int)
conc["날짜"] = pd.to_datetime(cc["baseYmd"], format="%Y%m%d").dt.date   # '20261217' → 2026-12-17
conc["집중률"] = cc["rate"].round(2)
conc["추정여부"] = cc["추정여부"]
conc["근거"] = 근거
conc = conc.sort_values(["spot_id", "날짜"])

# 같은 관광지·같은 날짜가 여러 줄이면 첫 줄만 (하루 1행)
conc = conc.groupby(["spot_id", "날짜"], as_index=False).first()

# 관광지별 30일 평균 집중률, 추정여부
avg_rate = conc.groupby("spot_id")["집중률"].mean().round(1)
avg_rate.name = "향후30일_평균집중률"
first_status = conc.groupby("spot_id")["추정여부"].first()
first_status.name = "집중률_추정여부"
attr = attr.join(avg_rate)
attr = attr.join(first_status)


# ============================================================================
# 4. 검색 트렌드 (월별, 관광지별 0~100 상대값)
# ============================================================================
raw_trend = read_csv("11_search_trend.csv")
period = pd.to_datetime(raw_trend["period"])           # '2021-01-01' → 날짜

tr = pd.DataFrame()
tr["spot_id"] = raw_trend["spot_id"].astype(int)
tr["year"] = period.dt.year
tr["month"] = period.dt.month
tr["검색비율"] = pd.to_numeric(raw_trend["ratio"], errors="coerce").round(2)

# 관광지·달 별 평균 (2021~2025 같은 달끼리 평균)
month_avg = tr.groupby(["spot_id", "month"], as_index=False)["검색비율"].mean().round(2)

# 관광지마다 평균 검색비율이 가장 높은 달
best_rows = month_avg.groupby("spot_id")["검색비율"].idxmax()      # 관광지마다 최고값이 있는 줄 번호
peak = month_avg.loc[best_rows].set_index("spot_id")["month"]
peak.name = "검색_최고달"
attr = attr.join(peak)


# ============================================================================
# 5. 관광지 시트 = 이전 관광지 시트 + 새 속성
# ============================================================================
attr = attr.reset_index()                              # spot_id 를 다시 일반 칸으로
spots = old_spots.merge(attr, on="spot_id", how="left", validate="one_to_one")

# 소개글: 이전 전처리 소개글이 비어 있으면 TourAPI 소개글로 채움
tour_ov = pd.Series(tour_overview.values, index=m["spot_id"].astype(int))   # spot_id → TourAPI 소개글
new_overview = []
for spot_id, text in zip(spots["spot_id"], spots["overview"].fillna("").astype(str)):
    if text.strip() == "":
        new_overview.append(tour_ov.get(spot_id))      # 없으면 None(빈칸)
    else:
        new_overview.append(text)
spots["overview"] = new_overview

assert len(spots) == len(old_spots) == 297, "관광지 수가 297이 아닙니다"


# ============================================================================
# 6. 머신러닝 표에 검색비율 칸 추가
#    (모델이 쓰는 X_COLS 에는 없으니 기존 모델 결과는 그대로)
#    train/test : 같은 연·월 값    predict : 2021~2025 같은 달 평균
# ============================================================================
train = prev["train"].merge(tr, on=["spot_id", "year", "month"], how="left")
test = prev["test"].merge(tr, on=["spot_id", "year", "month"], how="left")
predict = prev["predict"].merge(month_avg, on=["spot_id", "month"], how="left")

# 붙이다가 행 수가 바뀌면 안 됨 (중복 붙음 확인)
assert len(train) == len(prev["train"]), "train 행 수가 바뀌었습니다"
assert len(test) == len(prev["test"]), "test 행 수가 바뀌었습니다"
assert len(predict) == len(prev["predict"]), "predict 행 수가 바뀌었습니다"


# ============================================================================
# 7. 1:N 상세 시트 (관광지 1곳에 여러 줄)
# ============================================================================
# 7-1. 날씨 예보 (일별)
w = read_csv("04_weather_daily.csv")
weather = pd.DataFrame()
weather["spot_id"] = w["spot_id"].astype(int)
weather["날짜"] = pd.to_datetime(w["fcst_date"], format="%Y%m%d").dt.date
weather["최저기온"] = pd.to_numeric(w["min_temp"], errors="coerce")
weather["최고기온"] = pd.to_numeric(w["max_temp"], errors="coerce")
weather["강수확률"] = pd.to_numeric(w["max_rain_prob"], errors="coerce")
weather["비예보"] = w["rain_expected"]
weather["하늘"] = w["sky"]
weather["수집시각"] = w["collected_at"]

# 7-2. 주변 축제
f = read_csv("05_festival.csv")
festival = pd.DataFrame()
festival["spot_id"] = f["spot_id"].astype(int)
festival["축제명"] = f["축제명"]
festival["개최장소"] = f["개최장소"]
festival["시작일"] = f["축제시작일자"]
festival["종료일"] = f["축제종료일자"]
festival["관광지와_거리km"] = pd.to_numeric(f["distance_km"], errors="coerce")
# 도로명주소가 있으면 도로명, 없으면 지번주소
festival["주소"] = f["소재지도로명주소"].where(f["소재지도로명주소"] != "", f["소재지지번주소"])
festival["내용"] = f["fstvlCo"].map(clean)
festival = festival.sort_values(["spot_id", "시작일"])

# 7-3. 지역 방문자 (시·도 × 월, 현지인/외지인/외국인 칸으로 펼치기)
rv = read_csv("10_regional_visitors.csv")
rv["touNum"] = pd.to_numeric(rv["touNum"], errors="coerce")
rv["월"] = rv["baseYmd"].str[:4] + "-" + rv["baseYmd"].str[4:6]       # '20250115' → '2025-01'
region_month = rv.pivot_table(index=["areaNm", "월"], columns="touDivNm", values="touNum", aggfunc="sum")
region_month = region_month.round(0).reset_index()
region_month.columns.name = None                        # 칸 묶음 이름 지우기 (엑셀에 안 보이게)

# 7-4. 검색 트렌드 시트
trend = tr.copy()

# 각 시트 두 번째 칸에 관광지 이름(spot) 넣기
name_of = spots.set_index("spot_id")["spot"]            # spot_id → 관광지 이름
for sheet in [conc, weather, festival, trend]:
    sheet.insert(1, "spot", sheet["spot_id"].map(name_of))


# ============================================================================
# 8. RAG 문서 = 이전 문서 + 새 이용정보 문장
# ============================================================================
def extra_lines(r):
    """관광지 1곳(r)의 이용정보를 '항목: 값' 문장 여러 줄로 만들기"""
    parts = [("운영시간", r["운영시간"]), ("휴무일", r["휴무일"]), ("입장료", r["입장료"]), ("주차", r["주차"]),
             ("문의", r["문의처"]), ("체험", r["체험"]), ("장애인 주차", r["무장애_주차"]),
             ("휠체어 출입", r["무장애_출입로"]), ("장애인 화장실", r["무장애_화장실"]),
             ("유모차", r["유아_유모차"]), ("수유실", r["유아_수유실"]),
             ("반려동물 동반", r["반려동물_동반"]), ("반려동물 준비사항", r["반려동물_준비사항"])]
    lines = ["이용 정보:"]
    for title, value in parts:
        if str(value).strip() not in ("", "nan"):      # 값이 있을 때만 한 줄 추가
            lines.append(title + ": " + str(value))
    lines.append(f"주변 시설: 주차장 {r['주변_주차장수']}곳, 공중화장실 {r['주변_공중화장실수']}곳 (관광지 자체 시설이 아닐 수 있음)")
    if pd.notna(r["검색_최고달"]):
        lines.append(f"검색 관심이 가장 높은 달: {int(r['검색_최고달'])}월")
    return "\n".join(lines)                            # 줄바꿈으로 이어 붙이기


# 관광지마다 이용정보 문장 만들기 → {spot_id: 문장}
extra_of = {}
for _, row in spots.iterrows():
    extra_of[row["spot_id"]] = extra_lines(row)

rag = prev["rag_문서"].copy()
rag["document"] = rag["document"].astype(str) + "\n" + rag["spot_id"].map(extra_of)


# ============================================================================
# 9. 칸설명·읽어보기 + 저장
# ============================================================================
new_desc = pd.DataFrame([
    ("content_id / 분류코드", "TourAPI 관광지 번호 / 분류(lclsSystm3)", "구분용"),
    ("주소 / 홈페이지 / 대표사진 / 문의처", "TourAPI 기본정보", "서비스 화면·RAG"),
    ("운영시간 / 휴무일 / 입장료 / 주차 / 체험", "TourAPI 이용안내 (유형별 칸을 하나로 합침)", "서비스 화면·RAG"),
    ("무장애_* / 유아_*", "무장애 여행정보 (빈칸 = 정보 없음)", "필터·RAG"),
    ("반려동물_*", "반려동물 동반여행 정보 (빈칸 = 정보 없음)", "필터·RAG"),
    ("주변_주차장수 / 주변_공중화장실수 / 주변_축제수", "관광지 근처에서 찾은 개수 (관광지 자체 시설 아님)", "참고"),
    ("향후30일_평균집중률 / 집중률_추정여부", "관광지 집중률 30일 평균. 광주·전남 등은 이웃 지역 평균으로 추정", "혼잡도 안내"),
    ("검색_최고달", "네이버 검색량이 가장 높은 달(2021~2025 평균)", "추천 시기 참고"),
    ("검색비율 (train/test/predict)", "그 달의 네이버 검색 상대값(관광지별 최고=100). predict는 같은 달 평균. X_COLS에는 없음 — 쓰려면 직접 추가",
     "추가 힌트 후보"),
], columns=["칸", "뜻", "어디에 쓰나"])
desc = pd.concat([prev["칸설명"], new_desc], ignore_index=True)     # 이전 칸설명 아래에 이어 붙임

guide = pd.DataFrame({"안내": [
    "이 파일은 17_통합_전처리.py 가 만든 결과입니다. 직접 고치지 말고 코드를 다시 실행하세요.",
    "이전 전처리(전처리_결과_한파일.xlsx)와 추가 수집 데이터를 spot_id로 합쳤습니다.",
    "",
    "[시트]",
    "train / test / predict : 이전과 같음 + 검색비율 칸 추가 (기존 모델 결과는 바뀌지 않음)",
    "관광지 : 관광지 1곳 = 1행. 이전 속성 + 이용정보·무장애·반려동물·주변시설 수·집중률·검색 최고달",
    "집중률_일별 : 향후 30일 집중률. 추정여부='추정'인 행은 실측이 아님",
    "날씨예보_일별 : 단기예보(수집일 기준 약 5일). 시연 전에 다시 수집 권장",
    "검색트렌드_월별 : 2021~2025 월별 네이버 검색 상대값",
    "주변축제 : 관광지 근처 축제 (같은 장소 아님)",
    "지역방문자_월별 : 2025년 시·도별 방문자 수(현지인/외지인/외국인)",
    "rag_문서 : 이전 문서 + 이용정보 문장",
    "키워드사전 / 칸설명 : 칸 뜻",
    "",
    "읽는 법: pd.read_excel('최종_통합데이터.xlsx', sheet_name='관광지')",
]})

# 시트 이름 : 저장할 표   (이 순서대로 엑셀에 들어감)
sheets = {
    "읽어보기": guide,
    "train": train,
    "test": test,
    "predict": predict,
    "관광지": spots,
    "집중률_일별": conc,
    "날씨예보_일별": weather,
    "검색트렌드_월별": trend,
    "주변축제": festival,
    "지역방문자_월별": region_month,
    "rag_문서": rag,
    "키워드사전": prev["키워드사전"],
    "칸설명": desc,
}
with pd.ExcelWriter(FINAL_FILE) as writer:
    for sheet_name, table in sheets.items():
        table.to_excel(writer, sheet_name=sheet_name, index=False)
        print(f"  {sheet_name}: {len(table)}행 x {table.shape[1]}칸")
print("저장:", FINAL_FILE)
