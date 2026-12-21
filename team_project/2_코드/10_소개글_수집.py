# ============================================================================
#  STEP 10. 관광지 소개글(overview) 모으기 — 한국관광공사 TourAPI
# ============================================================================
#  하는 일 (관광지 1곳마다)
#     ⓪ 매핑표(3_결과/추가수집_결과/00_spot_mapping.csv)에 그 관광지의 번호(content_id)가
#        있으면 → 검색하지 않고 그 번호로 바로 소개글을 받음  ← 가장 정확
#     ① 번호가 없으면 이름으로 검색(searchKeyword2) — 단, '관광지 종류'만 요청함
#        (관광지 12 · 문화시설 14 · 레포츠 28 · 쇼핑(전통시장) 38)
#     ② 그래도 못 찾으면 우리 좌표 근처 목록(locationBasedList2)에서 같은 종류만 봄
#     ③ 고른 곳의 번호(contentid)로 소개글(detailCommon2)을 받음
#     ④ 확신이 없으면 소개글을 비워 두고 method/review 칸에 '검수필요'라고 남김
#
#  [예전 버그 — 2026-12-18 수정]
#     예전에는 이름으로 검색한 결과 중 '이름이 가장 비슷한 곳'을 종류 구분 없이 골랐어요.
#     그래서 "주왕산" → "주왕산가든"(식당), "해운대" → "해운대밀면"(식당),
#     "채석강" → "채석강리조트"(숙박) 처럼 근처 식당·숙소 소개글이 들어갔어요.
#     이제는 식당(39)·숙박(32)·축제(15)·여행코스(25)는 아예 고르지 않고,
#     이름이 같거나(띄어쓰기 무시) 이름을 품고 있는 곳만 고릅니다.
#
#  읽는 파일 : 3_결과/3_관광지_위치_관측소.csv            (관광지 목록)
#              3_결과/추가수집_결과/00_spot_mapping.csv    (관광지 번호표, 있으면 사용)
#              3_결과/추가수집_결과/02_tour_detail.csv     (--local 일 때만: 미리 받아 둔 소개글)
#  만드는 파일: 3_결과/10_관광지_소개글.csv
#              (칸: spot_id, spot, region, method, found_title, contentid, km, overview,
#                   contenttypeid, review)  ← 뒤의 두 칸이 새로 생김
#
#  [실행 전 준비]
#     1. pip install requests pandas
#     2. 2_코드 폴더에 .env 파일을 만들고 한 줄 적기:   TOUR_API_KEY=발급받은_인증키
#        (공공데이터포털의 'Decoding' 인증키. .env 는 팀원과 공유하지 않기!)
#     3. 2_코드 폴더에서:
#          python 10_소개글_수집.py              → 아직 안 받은 곳만 받기 (이어 받기)
#          python 10_소개글_수집.py --recheck    → 이미 받은 곳 중 '잘못 잡혔을 수 있는 곳'만 다시 받기
#          python 10_소개글_수집.py --recheck --local
#                                                → 인터넷(API) 없이, 02_tour_detail.csv 에 받아 둔 소개글로 고치기
#
#  중간에 끊겨도(하루 호출 제한 등) 다시 실행하면 이미 받은 곳은 건너뛰고 이어서 받아요.
#  --recheck 를 쓰면 덮어쓰기 전에 결과 파일을 '10_관광지_소개글_백업_날짜시간.csv' 로 복사해 둬요.
#  ※ 그래도 엉뚱한 곳의 소개글이 붙은 곳은 1_원본/관광지_소개글_보완.csv 에 고쳐 적으면
#    전처리_한번에.py / 전처리_ML_RAG_한번에.py 가 그 내용으로 바꿔 줘요.
# ============================================================================

import argparse                     # 실행할 때 붙이는 옵션(--recheck 등) 읽기
import math                         # 거리 계산
import os                           # 환경변수 읽기
import re                           # 글자 패턴 찾기 (HTML 태그 지우기)
import shutil                       # 파일 복사 (백업)
import time                         # 잠깐 쉬기
from datetime import datetime       # 백업 파일 이름에 날짜 넣기
from difflib import SequenceMatcher # 두 글자가 얼마나 비슷한지 재기
from pathlib import Path
import pandas as pd
import requests                     # 인터넷으로 API 부르기

HERE = Path(__file__).resolve().parent                                   # 2_코드 폴더
SPOTS_FILE = HERE.parent / "3_결과" / "3_관광지_위치_관측소.csv"  # 관광지 목록 (읽기만 함)
OUT_FILE = HERE.parent / "3_결과" / "10_관광지_소개글.csv"        # 결과 파일
MAPPING_FILE = HERE.parent / "3_결과" / "추가수집_결과" / "00_spot_mapping.csv"   # 관광지 번호표 (읽기만 함)
LOCAL_DETAIL_FILE = HERE.parent / "3_결과" / "추가수집_결과" / "02_tour_detail.csv"  # 받아 둔 소개글 (읽기만 함)
URL = "https://apis.data.go.kr/B551011/KorService2/"

# 관광공사 '콘텐츠 종류' 번호
#   12 관광지 / 14 문화시설 / 15 축제·행사 / 25 여행코스 / 28 레포츠 / 32 숙박 / 38 쇼핑 / 39 음식점
GOOD_TYPES = ["12", "14", "28", "38"]      # 우리가 찾는 종류 (앞에 있을수록 먼저 찾음)
BAD_TYPES = ["15", "25", "32", "39"]       # 절대 고르면 안 되는 종류

# 이름을 품고 있어도 '그 장소가 아니라 근처 가게'라는 뜻이 되는 말들
#   예) 강화고인돌 + "캠핑장", 동백섬 + "횟집", 홍대거리 + "점"(가게 지점)
SHOP_WORDS = ["식당", "가든", "횟집", "밀면", "국밥", "고기집", "카페", "맛집", "리조트", "호텔",
              "펜션", "모텔", "캠핑장", "축제", "유람선", "주차장", "도서관"]

# 지역 이름 → 주소에 나올 수 있는 글자 (주소로 지역이 맞는지 확인할 때 씀)
REGION_WORDS = {"서울": ["서울"], "부산": ["부산"], "대구": ["대구"], "인천": ["인천"],
                "광주": ["광주"], "대전": ["대전"], "울산": ["울산"], "세종": ["세종"],
                "경기": ["경기"], "강원": ["강원"], "충북": ["충청북도", "충북"],
                "충남": ["충청남도", "충남"], "전북": ["전라북도", "전북"],
                "전남": ["전라남도", "전남"], "경북": ["경상북도", "경북"],
                "경남": ["경상남도", "경남"], "제주": ["제주"]}


# ============================================================================
# 실행 옵션 읽기
# ============================================================================
parser = argparse.ArgumentParser()
parser.add_argument("--recheck", action="store_true",
                    help="이미 받은 곳 중 잘못 잡혔을 수 있는 곳만 다시 받기")
parser.add_argument("--local", action="store_true",
                    help="API 대신 02_tour_detail.csv 에 받아 둔 소개글 사용 (인터넷 불필요)")
ARGS = parser.parse_args()


# ============================================================================
# 인증키 읽기 (.env 파일 → 없으면 환경변수)
# ============================================================================
#  ※ 인증키는 화면에 절대 출력하지 않아요.
def read_key():
    env = HERE / ".env"
    if env.exists():
        lines = env.read_text(encoding="utf-8").splitlines()     # 파일을 줄 단위로
        for line in lines:
            if line.startswith("TOUR_API_KEY="):
                return line.split("=", 1)[1].strip()             # '=' 뒤의 글자 = 인증키
    return os.getenv("TOUR_API_KEY")


KEY = read_key()
if not KEY and not ARGS.local:                                   # --local 이면 인증키가 없어도 됨
    print("2_코드/.env 파일에 TOUR_API_KEY=인증키 를 적어 주세요.")
    exit()


# ============================================================================
# API 한 번 부르기
# ============================================================================
#  돌려주는 값:  결과 목록(리스트)  /  하루 호출 제한에 걸리면 "한도초과"
def call(operation, params):
    params["serviceKey"] = KEY
    params["MobileOS"] = "ETC"
    params["MobileApp"] = "TravelProject"
    params["_type"] = "json"

    try:
        r = requests.get(URL + operation, params=params, timeout=30)   # 인터넷으로 요청 보내기
    except requests.RequestException as e:
        # 오류 메시지에는 인증키가 든 주소가 들어 있어서, 오류 '종류'만 알려 줌
        raise requests.RequestException(type(e).__name__) from None
    text = r.text

    if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in text:               # 오늘 호출 횟수를 다 씀
        return "한도초과"

    if '"response"' not in text:                                   # 정상 응답이 아니면
        print("API 오류:", operation, text[:200].replace(KEY, "(인증키)"))
        print("→ 인증키(.env)가 맞는지, 활용신청이 승인됐는지 확인하세요.")
        exit()

    data = r.json()                                                # 글자 → 파이썬 딕셔너리
    header = data["response"]["header"]
    if header["resultCode"] != "0000":                             # 0000 = 성공
        print("API 실패:", operation, header)
        exit()

    items = data["response"]["body"]["items"]
    if not items:                                                  # 결과가 0개면 "" 가 옴
        return []
    item = items["item"]
    if isinstance(item, list):                                     # 여러 개면 리스트
        return item
    return [item]                                                  # 1개면 딕셔너리로 와서 리스트로 감싸기


def distance_km(lat1, lon1, lat2, lon2):
    """두 위치 사이 거리(km) — 하버사인 공식"""
    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def norm(name):
    """이름 비교용으로 다듬기: [유네스코 세계유산], (합천) 같은 괄호 부분과 띄어쓰기를 없앰
    예) '해인사(합천)' → '해인사',  '경주 불국사 [유네스코 세계유산]' → '경주불국사'"""
    name = re.sub(r"\[.*?\]|\(.*?\)", "", str(name))
    return name.replace(" ", "").strip()


def similar(a, b):
    """두 이름이 얼마나 비슷한지 0~1 (띄어쓰기 무시)"""
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def region_ok(region, addr):
    """주소(addr)가 우리 관광지 지역(region)과 맞는지. 주소가 비어 있으면 판단 못 하니 True"""
    if not addr:
        return True
    for word in REGION_WORDS.get(region, [region]):
        if word in addr:
            return True
    return False


def name_check(spot_name, title):
    """관광지 이름과 찾은 제목을 비교해서
         "같음"  : 띄어쓰기·괄호 빼면 똑같음            (예: 해인사 ↔ 해인사(합천))
         "포함"  : 한쪽이 다른 쪽 이름을 품고 있고, 가게 이름이 아님 (예: 영주부석사 ↔ 부석사)
         "다름"  : 그 밖 (예: 주왕산 ↔ 주왕산가든 → '가든' 때문에 다름)"""
    a = norm(spot_name)
    b = norm(title)
    if a == "" or b == "":
        return "다름"
    if a == b:
        return "같음"
    if a in b or b in a:
        longer = b if a in b else a
        shorter = a if a in b else b
        leftover = longer.replace(shorter, "")      # 겹치는 부분을 빼고 남은 글자
        for word in SHOP_WORDS:
            if word in leftover:                    # 남은 글자에 '식당', '리조트' 등이 있으면 가게
                return "다름"
        if b.endswith("점") and not a.endswith("점"):   # '○○점' = 가게 지점 (예: 렌즈미 홍대거리점)
            return "다름"
        return "포함"
    return "다름"


def add_info(items, spot_name, spot_lat, spot_lon, region):
    """검색 결과마다 [번호, 이름, 거리(km), 비슷한 정도, 종류, 이름비교, 지역맞음] 리스트를 만듦
    - 좌표가 없거나, 식당·숙박 같은 '고르면 안 되는 종류'는 여기서 버림"""
    rows = []
    for it in items:
        if not it.get("mapx") or not it.get("mapy"):      # 좌표가 없는 결과는 버림
            continue
        ctype = str(it.get("contenttypeid", ""))
        if ctype not in GOOD_TYPES:                       # 식당(39)·숙박(32)·축제(15) 등은 버림
            continue
        km = distance_km(spot_lat, spot_lon, float(it["mapy"]), float(it["mapx"]))
        sim = similar(spot_name, it["title"])
        rows.append([str(it["contentid"]), it["title"], round(km, 2), round(sim, 2), ctype,
                     name_check(spot_name, it["title"]), region_ok(region, it.get("addr1", ""))])
    return rows


def pick_best(rows, max_km):
    """고르는 순서
       1) 거리 max_km 안 + 이름이 '같음'          → 그중 가장 가까운 것
       2) 거리 max_km 안 + 이름 '포함' + 지역 맞음 → 그중 이름이 가장 비슷한 것(같으면 가까운 것)
       돌려주는 값: (고른 줄, 판단)  /  못 고르면 (None, 가장 그럴듯했던 후보 제목)"""
    near = [row for row in rows if row[2] <= max_km]

    same = [row for row in near if row[5] == "같음"]
    if len(same) > 0:
        same.sort(key=lambda row: row[2])                 # 가까운 순
        return same[0], "이름 같음"

    contain = [row for row in near if row[5] == "포함" and row[6]]
    if len(contain) > 0:
        contain.sort(key=lambda row: (-row[3], row[2]))   # 비슷한 순 → 가까운 순
        return contain[0], "이름 포함"

    # 못 고름 → 사람이 볼 수 있게 가장 비슷했던 후보 이름만 남김
    if len(near) > 0:
        near.sort(key=lambda row: (-row[3], row[2]))
        return None, near[0][1]
    return None, ""


def find_content(spot_name, spot_lat, spot_lon, region):
    """관광지 1곳의 [번호, 이름, 거리, ...] 와 찾은 방법, 메모를 돌려줌"""
    # ① 이름으로 검색 — 관광지 종류별로 따로 요청 (식당·숙박은 처음부터 안 받음)
    found = []
    for ctype in GOOD_TYPES:
        items = call("searchKeyword2", {"keyword": spot_name, "contentTypeId": ctype, "numOfRows": 50})
        if items == "한도초과":
            return "한도초과", "", ""
        found = found + items
    best, note = pick_best(add_info(found, spot_name, spot_lat, spot_lon, region), max_km=5)
    if best is not None:
        return best, "이름 검색", note
    candidate = note

    # ② 우리 좌표 반경 3km 목록 (같은 종류만)
    found = []
    for ctype in GOOD_TYPES:
        items = call("locationBasedList2", {"mapX": spot_lon, "mapY": spot_lat, "contentTypeId": ctype,
                                            "radius": 3000, "numOfRows": 100})
        if items == "한도초과":
            return "한도초과", "", ""
        found = found + items
    best, note = pick_best(add_info(found, spot_name, spot_lat, spot_lon, region), max_km=999)
    if best is not None:
        return best, "좌표 근처", note
    if candidate == "":
        candidate = note

    # ③ 확신이 없으면 비워 둠 (엉뚱한 소개글보다 빈칸이 낫다)
    memo = "검수필요: 이름이 맞는 관광지를 못 찾음"
    if candidate != "":
        memo = memo + " (가장 비슷한 후보: " + candidate + ")"
    return None, "검수필요", memo


def clean(text):
    """소개글의 <br> 같은 HTML 태그와 여러 칸 공백 없애기"""
    text = re.sub(r"<[^>]+>", " ", str(text))   # <...> 모양을 공백으로
    text = re.sub(r"\s+", " ", text)            # 공백 여러 개를 하나로
    return text.strip()                         # 앞뒤 공백 지우기


# ============================================================================
# 번호표(매핑표)와 받아 둔 소개글 읽기
# ============================================================================
mapping = {}                                    # spot_id → {content_id, type, title, km}
if MAPPING_FILE.exists():
    mp = pd.read_csv(MAPPING_FILE, dtype=str, keep_default_na=False)
    for _, m in mp.iterrows():
        if m["content_id"] != "" and m["content_type_id"] not in BAD_TYPES:
            mapping[int(m["spot_id"])] = {"content_id": m["content_id"], "type": m["content_type_id"],
                                          "title": m["matched_title"], "km": m["distance_km"]}
    print("번호표(00_spot_mapping.csv)에서 번호를 아는 관광지:", len(mapping), "곳")
else:
    print("번호표(00_spot_mapping.csv)가 없어서 이름 검색만 합니다.")

local_detail = {}                               # content_id → {title, type, overview}
if ARGS.local:
    if not LOCAL_DETAIL_FILE.exists():
        print("--local 을 쓰려면", LOCAL_DETAIL_FILE, "파일이 필요해요.")
        exit()
    ld = pd.read_csv(LOCAL_DETAIL_FILE, dtype=str, keep_default_na=False)
    for _, d in ld.iterrows():
        local_detail[d["detailCommon2_contentid"]] = {"title": d["detailCommon2_title"],
                                                      "type": d["detailCommon2_contenttypeid"],
                                                      "overview": d["detailCommon2_overview"]}


def get_detail(content_id):
    """번호 → (제목, 종류, 소개글).  --local 이면 받아 둔 파일에서, 아니면 API 에서.
    못 받으면 None, 한도초과면 "한도초과" """
    if ARGS.local:
        d = local_detail.get(content_id)
        if d is None:
            return None
        return d["title"], d["type"], clean(d["overview"])
    detail = call("detailCommon2", {"contentId": content_id})
    if detail == "한도초과":
        return "한도초과"
    if len(detail) == 0:
        return None
    return detail[0].get("title", ""), str(detail[0].get("contenttypeid", "")), clean(detail[0].get("overview", ""))


def needs_recheck(old, spot_id):
    """이미 받은 줄(old)을 다시 받아야 하는지 (--recheck 일 때만 씀)"""
    m = mapping.get(spot_id)
    if m is not None:
        return str(old.get("contentid", "")) != m["content_id"]     # 번호표와 번호가 다르면 다시
    if str(old.get("contenttypeid", "")) in BAD_TYPES:               # 식당·숙박 등이면 다시
        return True
    if str(old.get("overview", "")) == "":                           # 소개글이 비었으면 다시
        return True
    return name_check(old["spot"], old.get("found_title", "")) == "다름"   # 이름이 안 맞으면 다시


# ============================================================================
# 실행
# ============================================================================
spots = pd.read_csv(SPOTS_FILE)

# 이어 받기: 이미 받은 파일이 있으면 읽어 두기
rows = []
done_ids = []
old_rows = {}                                   # --recheck 때 원래 줄을 기억해 둘 곳
if OUT_FILE.exists():
    done = pd.read_csv(OUT_FILE, dtype={"contentid": str}, keep_default_na=False)
    for col in ["contenttypeid", "review"]:     # 예전 파일에는 없는 새 칸 → 빈칸으로 추가
        if col not in done.columns:
            done[col] = ""
    rows = done.to_dict("records")              # 표 → 딕셔너리들의 리스트
    done_ids = list(done["spot_id"])

if ARGS.recheck and len(rows) > 0:
    # 다시 받을 줄은 목록에서 빼서 '아직 안 받은 곳'으로 돌림
    redo_ids = [r["spot_id"] for r in rows if needs_recheck(r, int(r["spot_id"]))]
    backup = OUT_FILE.with_name("10_관광지_소개글_백업_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")
    shutil.copy2(OUT_FILE, backup)              # 덮어쓰기 전에 백업
    print("다시 받을 곳:", len(redo_ids), "곳 / 원래 파일 백업:", backup.name)
    old_rows = {r["spot_id"]: r for r in rows}  # 원래 순서 유지를 위해 기억
    rows = [r for r in rows if r["spot_id"] not in redo_ids]
    done_ids = [i for i in done_ids if i not in redo_ids]

todo = spots[~spots["spot_id"].isin(done_ids)]  # 아직 안 받은 관광지만
print("전체", len(spots), "곳 / 이미 받음", len(done_ids), "곳 / 이번에 받을 곳", len(todo), "곳")


def save(rows):
    """spot_id 순서로 정렬해서 저장 (중간에 끊겨도 여기까지는 남음)"""
    out = pd.DataFrame(rows)
    out = out.sort_values("spot_id")
    cols = ["spot_id", "spot", "region", "method", "found_title", "contentid", "km", "overview",
            "contenttypeid", "review"]
    out[cols].to_csv(OUT_FILE, index=False, encoding="utf-8-sig")


n = 0
for i in todo.index:
    n = n + 1
    spot_id = int(todo.loc[i, "spot_id"])
    spot_name = todo.loc[i, "spot"]
    spot_lat = todo.loc[i, "lat"]
    spot_lon = todo.loc[i, "lon"]
    region = todo.loc[i, "region"]

    row = {"spot_id": spot_id, "spot": spot_name, "region": region,
           "method": "", "found_title": "", "contentid": "", "km": "", "overview": "",
           "contenttypeid": "", "review": ""}

    try:
        m = mapping.get(spot_id)
        if m is not None:
            # ⓪ 번호를 이미 알면 검색 없이 그 번호 사용
            best = [m["content_id"], m["title"], m["km"]]
            method = "번호표(content_id)"
            memo = ""
        elif ARGS.local:
            # 인터넷 없이 실행 중이라 검색을 못 함 → 사람이 확인
            best = None
            method = "검수필요"
            memo = "검수필요: 번호표에 번호가 없음 (--local 이라 검색 안 함)"
        else:
            best, method, memo = find_content(spot_name, spot_lat, spot_lon, region)
            if best == "한도초과":
                print("\n오늘 호출 제한에 걸렸습니다. 내일 다시 실행하면 이어서 받습니다.")
                break

        if best is not None:                     # 찾았으면 소개글 받기
            got = get_detail(best[0])
            if got == "한도초과":
                print("\n오늘 호출 제한에 걸렸습니다. 내일 다시 실행하면 이어서 받습니다.")
                break
            if got is None:
                method = "검수필요"
                memo = "검수필요: 번호 " + best[0] + " 의 소개글을 못 받음"
            elif got[1] in BAD_TYPES:            # 마지막 안전장치: 식당·숙박이면 버림
                method = "검수필요"
                memo = "검수필요: " + got[0] + " 은(는) 종류 " + got[1] + " (식당·숙박 등)"
            else:
                row["found_title"] = got[0] if got[0] else best[1]
                row["contentid"] = best[0]
                row["km"] = best[2]
                row["overview"] = got[2]
                row["contenttypeid"] = got[1]
    except requests.RequestException as e:      # 인터넷 연결 문제 (인증키가 보이지 않게 종류만 출력)
        print("\n인터넷 연결 문제:", e, "\n다시 실행하면 이어서 받습니다. (인터넷 없이 고치려면 --local)")
        break

    row["method"] = method
    row["review"] = memo
    rows.append(row)

    save(rows)
    print("[" + str(n) + "/" + str(len(todo)) + "]", spot_name, "→", method, row["found_title"],
          "(" + str(len(row["overview"])) + "자)", memo)
    if not ARGS.local:
        time.sleep(0.2)                          # 서버에 무리 주지 않게 0.2초 쉬기

# --recheck 중에 끊겼으면, 아직 못 다시 받은 곳은 예전 줄을 그대로 돌려놓음 (데이터가 사라지지 않게)
if ARGS.recheck and OUT_FILE.exists():
    have = [r["spot_id"] for r in rows]
    for sid, old in old_rows.items():
        if sid not in have:
            rows.append(old)
    save(rows)


# ============================================================================
# 요약
# ============================================================================
result = pd.DataFrame(rows)
if len(result) > 0:
    has_text = result["overview"].fillna("").astype(str).str.len() > 0
    print("\n찾은 방법:", result["method"].value_counts().to_dict())
    print("소개글 있는 곳:", has_text.sum(), "/", len(spots))
    review = result[result["review"].fillna("").astype(str).str.startswith("검수필요")]
    if len(review) > 0:
        print("\n[검수필요]", len(review), "곳 — 1_원본/관광지_소개글_보완.csv 에 직접 소개글을 적어 주세요.")
        for _, r in review.iterrows():
            print("   ", r["spot_id"], r["spot"], "→", r["review"])
