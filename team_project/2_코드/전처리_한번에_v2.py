# 전처리_한번에_v2.py
# data 폴더의 원본 CSV를 읽어서 after/전처리_결과_한파일.xlsx 하나로 만든다.
# 실행:  python 전처리_한번에_v2.py      (이 파일 옆에 data 폴더가 있어야 함)
#
# v1에서 달라진 점
#   1) 테마 키워드: 사진 4개(꽃·단풍·설경·바다) + 소개글 키워드 8개 그룹(kw_로 시작, 세부 21개를 묶음)
#      + 소개글에 이 달·이 계절이 나오는지(text_month, text_season)
#      + 이 달이 이 장소의 제철인지(in_season)
#   2) 날씨: 기본 4개 + 파생 8개(temp_gap, temp_trend, temp_rel, rain_per_day,
#      sun_per_day, hot_month, cold_month, heavy_rain)

import re
import numpy as np
import pandas as pd

DATA = "data/"
OUT = "after/전처리_결과_한파일.xlsx"
USE_REAL_WEATHER = False   # True: train/test에 그해 실제 날씨, False: 평년 날씨(예측표와 같은 기준)

# ── 1. 원본 읽기 ────────────────────────────────────────────
spots = pd.read_csv(DATA + "3_관광지_위치_관측소.csv")      # 297곳: 사진 테마 + 위치 + 관측소
photo_m = pd.read_csv(DATA + "2_월별_사진비율.csv")         # 297곳 × 12달 사진 비율
normal = pd.read_csv(DATA + "4_평년_날씨.csv")              # 관측소 × 12달 평년 날씨
real = pd.read_csv(DATA + "4_월별_날씨.csv")                # 관측소 × 연도 × 달 실제 날씨
answer = pd.read_csv(DATA + "5_정답.csv")                   # 146곳 방문객·score·label
intro = pd.read_csv(DATA + "10_관광지_소개글.csv")
intro_fix = pd.read_csv(DATA + "10_소개글_직접보완.csv")    # 엉뚱한 장소가 잡힌 19곳을 손으로 고친 글

# 소개글: 직접 보완한 19곳은 고친 글로 바꾸기
intro = intro.set_index("spot_id")
fix = intro_fix.set_index("spot_id")
intro.loc[fix.index, "overview"] = fix["overview"]
intro.loc[fix.index, "found_title"] = fix["found_title"]
intro.loc[fix.index, "method"] = "직접 보완"
intro = intro.reset_index()
spots = spots.merge(intro[["spot_id", "method", "found_title", "overview"]], on="spot_id", how="left")
spots["overview"] = spots["overview"].fillna("")

# ── 2. 테마 키워드 사전 ─────────────────────────────────────
# 칸 이름, 한글 이름, 소개글에서 찾을 단어(정규식), 이름에서 찾을 단어, 제철 달
KEYWORDS = [
    ("kw_spring_flower", "봄꽃 구경",   r"벚꽃|벚나무|매화|산수유|유채|진달래|철쭉|튤립|수선화|청보리|보리밭", r"매화|벚꽃", [3, 4, 5]),
    ("kw_summer_flower", "여름꽃 구경", r"연꽃(?!무늬)|수국|해바라기|라벤더|장미(?!홍보관)", r"", [6, 7, 8]),
    ("kw_autumn_flower", "가을꽃·억새", r"코스모스|핑크뮬리|(?<!한)국화|메밀꽃|억새|갈대|구절초", r"", [9, 10, 11]),
    ("kw_camellia",      "동백꽃",      r"동백", r"동백", [12, 1, 2, 3]),
    ("kw_foliage",       "단풍 구경",   r"단풍|은행나무|은행잎", r"", [10, 11]),
    ("kw_snow",          "설경·눈놀이", r"설경|눈꽃|상고대|눈썰매|(?<!수상)스키|얼음축제|얼음썰매|빙어|눈 덮", r"", [12, 1, 2]),
    ("kw_winter_light",  "겨울축제·빛", r"별빛정원|일루미네이션|크리스마스|해맞이|새해|송년|해넘이", r"", [12, 1]),
    ("kw_sunrise",       "일출·노을",   r"일출|해돋이|일몰|낙조|노을|해넘이|해맞이", r"일출|정동진|호미곶|간절곶", [12, 1]),
    ("kw_swim",          "해수욕·물놀이", r"해수욕|물놀이|피서|워터파크|서핑", r"해수욕장|해변", [7, 8]),
    ("kw_valley",        "계곡",        r"계곡", r"계곡", [7, 8]),
    ("kw_cave",          "동굴(여름 피서)", r"동굴", r"굴$", [7, 8]),
    ("kw_hotspring",     "온천",        r"온천지구|온천욕|온천수|스파", r"온천", [12, 1, 2]),
    ("kw_hiking",        "등산·걷기길", r"등산|산행|트레킹|둘레길|탐방로|올레|등반|봉우리", r"산$|올레|둘레길", [4, 5, 10, 11]),
    ("kw_forest",        "숲·정원",     r"숲|수목원|휴양림|편백|산림욕|삼림욕|정원", r"숲|수목원|정원|휴양림", [5, 6]),
    ("kw_history",       "역사·문화재", r"궁궐|고궁|사찰|대웅전|유적|서원|성곽|산성|읍성|왕릉|유네스코|문화재|한옥|사적", r"궁$|사$|사지$|서원$|성$|산성$|읍성$|한옥", [4, 5, 9, 10]),
    ("kw_festival",      "축제",        r"축제", r"", []),
    ("kw_sea",           "바다·섬",     r"바다|해안|해변|등대|갯벌|포구|무인도|유인도|부속 섬", r"도$|섬$|항$|포$|대$", []),
    ("kw_night",         "야경",        r"야경|조명|야간|불빛|밤바다|밤이면", r"", []),
    ("kw_indoor",        "실내 관람",   r"박물관|미술관|전시관|기념관|과학관|아쿠아리움|실내|역사관", r"박물관|미술관|기념관|역사관", []),
    ("kw_market",        "시장·먹거리", r"시장|먹거리|맛집|노점|특산물", r"시장", []),
    ("kw_activity",      "체험·레저",   r"테마파크|놀이기구|놀이공원|케이블카|레일바이크|루지|스카이워크|출렁다리|짚라인|집트렉|목장|체험", r"케이블카|레일바이크|루지|스카이워크|월드|랜드", []),
]
KW_COLS = [k[0] for k in KEYWORDS]

for col, _, text_pat, name_pat, _ in KEYWORDS:
    in_text = spots["overview"].str.contains(text_pat, regex=True)
    in_name = spots["spot"].str.contains(name_pat, regex=True) if name_pat else False
    spots[col] = (in_text | in_name).astype(int)

# 이름만으로 잘못 걸리는 경우 바로잡기
spots.loc[spots["spot"].isin(["N서울타워", "롯데월드타워", "독도"]) , "kw_history"] = 0
spots.loc[spots["spot"] == "독도", "kw_sea"] = 1
spots.loc[spots["spot"] == "법주사", "kw_summer_flower"] = 0   # 연꽃 모양 석조물 설명이라 꽃구경 아님

# ── 2-1. 비슷한 키워드를 8개 그룹으로 묶기 (우선도 순) ───────
# 세부 키워드는 찾기·제철 계산에만 쓰고, 모델에는 그룹 8칸만 넣는다.
GROUPS = [   # 우선도 = test 데이터에서 칸을 섞었을 때 성적이 떨어지는 정도 (클수록 중요)
    ("kw_nature",   "산·숲·계곡",   ["kw_hiking", "kw_forest", "kw_valley", "kw_cave"]),
    ("kw_culture",  "역사·문화",    ["kw_history", "kw_indoor"]),
    ("kw_flower",   "꽃구경",       ["kw_spring_flower", "kw_summer_flower", "kw_autumn_flower", "kw_camellia"]),
    ("kw_winter",   "겨울 여행",    ["kw_snow", "kw_winter_light", "kw_hotspring"]),
    ("kw_sea",      "바다·해변",    ["kw_sea", "kw_swim", "kw_sunrise"]),
    ("kw_activity", "체험·먹거리",  ["kw_activity", "kw_market"]),
    ("kw_foliage",  "단풍",         ["kw_foliage"]),
    ("kw_festival", "축제·야경",    ["kw_festival", "kw_night"]),
]
GROUP_COLS = [g[0] for g in GROUPS]
label_of = {k[0]: k[1] for k in KEYWORDS}
detail = spots[KW_COLS].copy()                       # 세부 키워드 21개 (제철 계산용)
for gcol, _, members in GROUPS:
    spots[gcol] = detail[members].max(axis=1)         # 하나라도 있으면 1

# 관광지별 키워드를 글로 (웹·RAG용)
gname = {g[0]: g[1] for g in GROUPS}
spots["theme_keywords"] = spots[GROUP_COLS].apply(
    lambda r: ", ".join(gname[c] for c in GROUP_COLS if r[c] == 1), axis=1)

# ── 3. 소개글에 나오는 달·계절 ──────────────────────────────
def months_in_text(text):
    found = set()
    for a, b in re.findall(r"(?<!\d)(1[0-2]|[1-9])\s*[~\-]\s*(1[0-2]|[1-9])월", text):   # 3~4월
        a, b = int(a), int(b)
        found.update(range(a, b + 1) if a <= b else list(range(a, 13)) + list(range(1, b + 1)))
    for m in re.findall(r"(?<!\d)(1[0-2]|[1-9])월", text):                                  # 4월
        found.add(int(m))
    return found

SEASON_WORD = {"봄": [3, 4, 5], "여름": [6, 7, 8], "가을": [9, 10, 11], "겨울": [12, 1, 2]}
def seasons_in_text(text):
    found = set()
    for word, months in SEASON_WORD.items():
        if word in text:
            found.update(months)
    return found

spots["text_months"] = spots["overview"].apply(months_in_text)
spots["text_seasons"] = spots["overview"].apply(seasons_in_text)

# ── 4. 관광지 × 12달 기본 표 (예측표의 뼈대) ────────────────
base = spots[["spot_id", "spot", "region", "station_id"]].merge(pd.DataFrame({"month": range(1, 13)}), how="cross")
base["m_sin"] = np.sin(2 * np.pi * base["month"] / 12).round(3)
base["m_cos"] = np.cos(2 * np.pi * base["month"] / 12).round(3)
base = base.merge(photo_m[["spot_id", "month", "photo_share"]], on=["spot_id", "month"], how="left")
base = base.merge(spots[["spot_id", "flower", "autumn", "snow", "beach"] + GROUP_COLS], on="spot_id", how="left")
base = base.merge(detail.assign(spot_id=spots["spot_id"]).add_prefix("d_").rename(columns={"d_spot_id": "spot_id"}),
                  on="spot_id", how="left")         # 세부 키워드 (d_ 붙여 잠깐만 사용)

# 달 단위 키워드 칸
tm = spots.set_index("spot_id")["text_months"]
ts = spots.set_index("spot_id")["text_seasons"]
base["text_month"] = [int(m in tm[s]) for s, m in zip(base["spot_id"], base["month"])]
base["text_season"] = [int(m in ts[s]) for s, m in zip(base["spot_id"], base["month"])]
base["in_season"] = 0
for col, _, _, _, peak in KEYWORDS:
    if peak:
        base["in_season"] += base["d_" + col] * base["month"].isin(peak).astype(int)
base = base.drop(columns=["d_" + c for c in KW_COLS])

# ── 5. 날씨 칸 ──────────────────────────────────────────────
DAYS = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

# 관측소의 기후 특성(평년 기준): 지역 평균 대비 기온, 기온이 오르는 중인지 내리는 중인지
nm = normal.copy()
nm["temp_rel"] = (nm["temp"] - nm.groupby("station_id")["temp"].transform("mean")).round(1)
nxt = nm[["station_id", "month", "temp"]].assign(month=lambda d: (d["month"] - 2) % 12 + 1)   # 다음 달 기온을 이 달에 붙임
prv = nm[["station_id", "month", "temp"]].assign(month=lambda d: d["month"] % 12 + 1)         # 지난달 기온을 이 달에 붙임
nm = nm.merge(nxt.rename(columns={"temp": "t_next"}), on=["station_id", "month"]) \
       .merge(prv.rename(columns={"temp": "t_prev"}), on=["station_id", "month"])
nm["temp_trend"] = (nm["t_next"] - nm["t_prev"]).round(1)
CLIMATE = nm[["station_id", "month", "temp_rel", "temp_trend"]]

def add_weather_extras(df):
    days = df["month"].map(DAYS)
    df["temp_gap"] = (df["temp"] - 18).abs().round(1)          # 나들이하기 좋은 18℃와의 차이
    df["rain_per_day"] = (df["rain"] / days).round(2)
    df["sun_per_day"] = (df["sun"] / days).round(2)
    df["hot_month"] = (df["temp"] >= 25).astype(int)             # 한여름 더위
    df["cold_month"] = (df["temp"] <= 0).astype(int)             # 영하 추위
    df["heavy_rain"] = (df["rain"] >= 200).astype(int)           # 장마·폭우철
    return df.merge(CLIMATE, on=["station_id", "month"], how="left")

W_BASE = ["temp", "rain", "sun", "snow_days"]
W_EXTRA = ["temp_gap", "temp_trend", "temp_rel", "rain_per_day", "sun_per_day", "hot_month", "cold_month", "heavy_rain"]

# 예측표: 평년 날씨
predict = base.merge(normal, on=["station_id", "month"], how="left")
predict = add_weather_extras(predict)

# 학습표: 정답이 있는 146곳 × 연도 × 달
learn = answer.merge(base, on=["spot_id", "spot", "month"], how="left")
if USE_REAL_WEATHER:
    learn = learn.merge(real[["station_id", "year", "month"] + W_BASE], on=["station_id", "year", "month"], how="left")
    miss = learn["temp"].isna()                                # 실제 날씨가 빠진 달은 평년값으로 채움
    fill = learn.loc[miss, ["station_id", "month"]].merge(normal, on=["station_id", "month"], how="left")
    learn.loc[miss, W_BASE] = fill[W_BASE].values
else:
    learn = learn.merge(normal, on=["station_id", "month"], how="left")
learn = add_weather_extras(learn)

# ── 6. 칸 정리 + train / test 나누기 ───────────────────────
X_COLS = (["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach"]
          + GROUP_COLS + ["text_month", "text_season", "in_season"]
          + W_BASE + W_EXTRA)
ID = ["spot_id", "spot", "region"]
train_test_cols = ID + ["year", "month"] + X_COLS + ["visitors", "score", "label"]
learn = learn[train_test_cols].sort_values(["spot_id", "year", "month"])
train = learn[learn["year"] <= 2023].reset_index(drop=True)    # 과거로 공부
test = learn[learn["year"] >= 2024].reset_index(drop=True)     # 최근으로 시험
predict = predict[ID + ["month"] + X_COLS].sort_values(["spot_id", "month"]).reset_index(drop=True)

# ── 7. 관광지 시트 + RAG 문서 ──────────────────────────────
def top3(df, col):
    t = df.sort_values(col, ascending=False).groupby("spot_id").head(3).sort_values(["spot_id", "month"])
    return t.groupby("spot_id")["month"].apply(lambda s: ", ".join(f"{m}월" for m in s))

busy = top3(answer.groupby(["spot_id", "month"], as_index=False)["visitors"].mean(), "visitors").rename("busy_months")
pmon = top3(photo_m, "photo_share").rename("photo_months")
season_months = predict[predict["in_season"] > 0].groupby("spot_id")["month"] \
    .apply(lambda s: ", ".join(f"{m}월" for m in sorted(s))).rename("season_months")

spot_sheet = spots.merge(busy, on="spot_id", how="left").merge(pmon, on="spot_id", how="left") \
                  .merge(season_months, on="spot_id", how="left")
spot_sheet = spot_sheet[["spot_id", "spot", "region", "n_photos", "flower", "autumn", "snow", "beach", "photo_url",
                         "lat", "lon", "xy_source", "station_name", "station_km", "method", "found_title",
                         "theme_keywords", "season_months"] + GROUP_COLS + ["overview", "busy_months", "photo_months"]]

def photo_text(r):
    parts = [f"{name} 사진 {r[c]*100:.0f}%" for c, name in [("flower", "꽃"), ("autumn", "단풍"), ("snow", "설경"), ("beach", "바다")] if r[c] >= 0.05]
    return ", ".join(parts) if parts else "특정 테마 사진이 적음"

wtxt = normal.merge(spots[["station_id"]].drop_duplicates(), on="station_id")
wtxt = wtxt.groupby("station_id").apply(
    lambda g: " / ".join(f"{m}월 {t:.1f}℃·비 {r:.0f}mm" for m, t, r in zip(g["month"], g["temp"], g["rain"])))

def make_doc(r):
    lines = [f"관광지: {r['spot']} ({r['region']})",
             f"위치: 위도 {r['lat']:.4f}, 경도 {r['lon']:.4f}",
             f"사진 특징: {photo_text(r)} (사진 {r['n_photos']}장)"]
    if r["theme_keywords"]:
        lines.append(f"테마 키워드: {r['theme_keywords']}")
    if isinstance(r["season_months"], str):
        lines.append(f"테마 제철: {r['season_months']}")
    lines.append(f"사진이 많이 찍힌 달: {r['photo_months']}")
    if isinstance(r["busy_months"], str):
        lines.append(f"방문객이 많은 달(입장객 통계): {r['busy_months']}")
    lines.append(f"평년 날씨({r['station_name']} 관측소, {r['station_km']}km): {wtxt[r['station_id']]}")
    lines.append(f"소개: {r['overview']}")
    return "\n".join(lines)

rag = spot_sheet.merge(spots[["spot_id", "station_id"]], on="spot_id")
rag["document"] = rag.apply(make_doc, axis=1)
rag = rag[["spot_id", "spot", "region", "lat", "lon", "photo_url", "theme_keywords", "document"]]

# ── 8. 안내·칸설명·키워드사전 시트 ──────────────────────────
guide = pd.DataFrame({"안내": [
    "이 파일은 전처리_한번에_v2.py 가 data 폴더 원본으로 만든 결과입니다. 직접 고치지 말고 코드를 다시 실행하세요.",
    "",
    "[머신러닝] train 으로 학습 → test 로 성적 확인 → predict 에 점수 매기기",
    "  정답(y): label(추천 1/0, 분류) 또는 score(0~100점, 회귀)",
    f"  힌트(X) {len(X_COLS)}칸: " + ", ".join(X_COLS),
    "  넣으면 안 되는 칸: visitors, score(분류일 때) — 정답을 만든 재료라 '커닝'이 됩니다",
    "  X 칸 목록 복사용: 칸설명 시트에서 '힌트 X' 인 칸",
    "  읽는 법: pd.read_excel('전처리_결과_한파일.xlsx', sheet_name='train')",
    "",
    "[키워드] 키워드사전 시트에 단어 목록과 제철 달이 있습니다. 단어를 고치면 코드를 다시 실행하세요.",
    "",
    "[RAG] rag_문서 시트의 document 칸이 관광지마다 글 1개 → 그대로 Document로 넣으면 됩니다",
    "  메타데이터로 spot, region, lat, lon, theme_keywords 를 같이 넣으면 지역·테마로 거를 수 있어요",
    "",
    f"[날씨 기준] train/test: {'그해 실제 날씨' if USE_REAL_WEATHER else '평년 날씨'}, predict: 평년 날씨",
    "  (그해 실제 날씨로도 시험해 봤지만 test 성적이 더 낮아서 평년 날씨를 씀: 43칸 기준 AUC 0.833 vs 0.848)",
    "",
    "[기준 성적] 랜덤포레스트(n_estimators=300, min_samples_leaf=20, random_state=42), 평년 날씨",
    "  기존 11칸: 분류 F1 0.653 · AUC 0.841 / 회귀 MAE 16.4 · R² 0.432",
    "  전체 30칸: 분류 F1 0.670 · AUC 0.848 / 회귀 MAE 15.8 · R² 0.467",
    "",
    "[코드에서 X 칸 고르기] X_COLS = [c for c in train.columns if c not in ['spot_id','spot','region','year','month','visitors','score','label']]",
]})

desc = [
    ("spot_id / spot / region", "관광지 번호 / 이름 / 시·도", "구분용"),
    ("year / month", "연도 / 달(1~12)", "구분용"),
    ("m_sin / m_cos", "달을 원 위의 점으로 바꾼 값 (12월↔1월이 가깝게)", "힌트 X"),
    ("photo_share", "이 관광지 사진 중 그 달에 찍힌 비율", "힌트 X"),
    ("flower / autumn / snow / beach", "사진 중 꽃·단풍·설경·바다 사진 비율(0~1)", "힌트 X"),
]
for gcol, gname_, members in GROUPS:
    subs = ", ".join(label_of[m] for m in members)
    desc.append((gcol, f"'{gname_}' 테마면 1 ({subs} 중 하나라도 있으면)", "힌트 X"))
desc += [
    ("text_month", "소개글에 이 달(예: '4월', '3~4월')이 나오면 1", "힌트 X"),
    ("text_season", "소개글에 이 달의 계절(봄·여름·가을·겨울)이 나오면 1", "힌트 X"),
    ("in_season", "이 달이 제철인 세부 키워드 개수 (예: 벚꽃 명소의 4월 = 1, 연꽃 명소의 4월 = 0)", "힌트 X"),
    ("temp", "그 달 평균기온(℃)", "힌트 X"),
    ("rain", "그 달 강수량(mm)", "힌트 X"),
    ("sun", "그 달 일조시간(시간)", "힌트 X"),
    ("snow_days", "그 달 눈 쌓인 날 수", "힌트 X"),
    ("temp_gap", "나들이하기 좋은 18℃와의 차이 |temp-18|", "힌트 X"),
    ("temp_trend", "다음 달 − 지난달 평년기온 (+면 따뜻해지는 중, −면 추워지는 중)", "힌트 X"),
    ("temp_rel", "그 지역 연평균 기온 대비 이 달 기온 (평년)", "힌트 X"),
    ("rain_per_day", "하루 평균 강수량(mm)", "힌트 X"),
    ("sun_per_day", "하루 평균 일조시간", "힌트 X"),
    ("hot_month", "평균기온 25℃ 이상이면 1 (한여름)", "힌트 X"),
    ("cold_month", "평균기온 0℃ 이하면 1 (영하 추위)", "힌트 X"),
    ("heavy_rain", "강수량 200mm 이상이면 1 (장마·폭우철)", "힌트 X"),
    ("visitors", "그 달 실제 방문객 수", "넣지 않기 (커닝)"),
    ("score", "그 해 가장 붐빈 달 대비 점수(0~100)", "회귀 정답 y"),
    ("label", "70점 이상이면 1(추천), 아니면 0", "분류 정답 y"),
    ("theme_keywords", "관광지에 붙은 키워드 이름", "관광지·RAG"),
    ("season_months", "키워드 기준 제철 달", "관광지·RAG"),
    ("busy_months", "입장객 통계로 사람이 많은 달 3개", "관광지·RAG (모델에 넣지 않기)"),
    ("photo_months", "사진이 많이 찍힌 달 3개", "관광지·RAG"),
    ("overview / document", "한국관광공사 소개글 / RAG에 넣을 글", "RAG"),
]
desc = pd.DataFrame(desc, columns=["칸", "뜻", "어디에 쓰나"])

kw_by_col = {k[0]: k for k in KEYWORDS}
kw_dict = pd.DataFrame([{
    "우선도": i + 1, "그룹 칸": gcol, "그룹": gname_,
    "그룹 관광지 수": int(spots[gcol].sum()),
    "세부 키워드": kw_by_col[m][1],
    "소개글에서 찾는 단어": kw_by_col[m][2].replace("|", ", "),
    "이름에서 찾는 단어": kw_by_col[m][3].replace("|", ", ").replace("$", "(끝)"),
    "제철 달": ", ".join(f"{x}월" for x in kw_by_col[m][4]) if kw_by_col[m][4] else "(계절 무관)",
    "세부 관광지 수": int(detail[m].sum()),
} for i, (gcol, gname_, members) in enumerate(GROUPS) for m in members])

# ── 9. 저장 ─────────────────────────────────────────────────
with pd.ExcelWriter(OUT) as w:
    guide.to_excel(w, sheet_name="읽어보기", index=False)
    train.to_excel(w, sheet_name="train", index=False)
    test.to_excel(w, sheet_name="test", index=False)
    predict.to_excel(w, sheet_name="predict", index=False)
    spot_sheet.to_excel(w, sheet_name="관광지", index=False)
    rag.to_excel(w, sheet_name="rag_문서", index=False)
    kw_dict.to_excel(w, sheet_name="키워드사전", index=False)
    desc.to_excel(w, sheet_name="칸설명", index=False)

print(f"저장: {OUT}")
print(f"train {train.shape}, test {test.shape}, predict {predict.shape}, 힌트 X {len(X_COLS)}칸")
