# ============================================================================
#  전처리_ML_RAG_한번에.py
#  전처리(원본 정리 → 기본 전처리 → 추가수집 통합 → 최종 전처리) + 머신러닝 + RAG 를 한 파일로 실행
# ============================================================================
#
#  기준 문서
#    ① ML_RAG_관광데이터_칼럼_및_활용키워드.docx   (칼럼 사전·검색 키워드·RAG 설계·데이터 검증)
#    ② 관광지_추천_시스템_고도화_요약.docx          (ML·RAG 통합, 검색 품질 60문항 평가, 일정)
#
#  이 파일 하나가 아래 파일들을 대신합니다 (원래 파일은 그대로 두고 지우지 않음)
#    [0단계 원본 정리]  1_입장객_정리 / 2_사진_정리 / 3_위치_관측소 / 4_날씨_정리 / 5_정답_생성   (--from raw 일 때만)
#    [1단계 기본 전처리] 전처리_한번에_v2.py      → train / test / predict / 관광지 / rag_문서 (X_COLS 30칸)
#    [2단계 추가수집 통합] 추가수집/17_통합_전처리.py → 상세정보·무장애·반려동물·집중률·검색량·예보·축제 결합
#    [3단계 최종 전처리] 추가수집/19_최종_전처리.py   → 검색 필터 Y/N, 테마 보완, RAG 문서, 추가 힌트 31칸
#    [4단계 머신러닝]    ML_RAG_한번에.py 의 ML  + 머신러닝/RandomForest_CV.py·DecisionTree.py 재비교
#    [5단계 RAG]        ML_RAG_한번에.py 의 RAG + RAG/faiss_index_load.py 검색 흐름
#    (API 수집 00~16번은 인증키·호출 한도가 있어 여기 넣지 않음 → 2_코드/추가수집/run_all.py 로 따로 실행)
#
#  [실행]  (E:\team_project 에서 .venv 를 켠 뒤)
#     python 2_코드\전처리_ML_RAG_한번에.py                         → 1~5단계 전체 (기본: 3_결과 의 정리된 CSV부터)
#     python 2_코드\전처리_ML_RAG_한번에.py --from raw              → 0단계(1_원본 엑셀·CSV 정리)부터 전부 다시
#     python 2_코드\전처리_ML_RAG_한번에.py --from merge            → 1단계 생략 (1_원본/추가수집_입력/전처리_결과_한파일.xlsx 사용)
#     python 2_코드\전처리_ML_RAG_한번에.py --from final            → 1~2단계 생략 (3_결과/최종데이터/최종_통합데이터.xlsx 사용)
#     python 2_코드\전처리_ML_RAG_한번에.py --fast                  → 교차검증·실험 세트·60문항 단계비교 생략 (빠른 확인)
#     python 2_코드\전처리_ML_RAG_한번에.py --ask "4월에 제주 바다 한적한 곳"   → 실행 후 질문 답변
#     python 2_코드\전처리_ML_RAG_한번에.py --ask-only --ask "비 오는 날 서울"  → 학습 없이 저장된 결과로 검색만
#     python 2_코드\전처리_ML_RAG_한번에.py --interactive           → 질문을 계속 입력 (빈 줄이면 종료)
#     python 2_코드\전처리_ML_RAG_한번에.py --save-steps            → 중간 결과(전처리_결과_한파일·최종_통합데이터)도 저장
#     python 2_코드\전처리_ML_RAG_한번에.py --intro-fix all         → 고친 소개글로 ML 특성(kw_*·text_*)까지 다시 계산 (팀 결정 필요)
#     python 2_코드\전처리_ML_RAG_한번에.py --llm openai --embed openai   → OpenAI 답변·임베딩 (OPENAI_API_KEY 필요)
#
#  [필요 패키지]  pip install pandas numpy scikit-learn openpyxl   (+ --from raw 일 때 xlrd, 선택: xgboost, openai)
#  [소요 시간]    전체 약 3분 (60문항·청크 비교 포함) / --fast 약 20초
#
#  [결과 파일]  3_결과\최종데이터\
#     최종_ML_RAG_데이터_v3.xlsx  : 예전 최종_ML_RAG_데이터.xlsx 와 같은 시트 구성 (RAG/faiss_index.py, 머신러닝/공통.py 가 읽을 수 있음)
#     최종_ML_RAG_결과_v3.xlsx    : 모델 성능·월별 추천·RAG 검색 결과·60문항 평가·검수 시트 전부
#     (예전 파일을 덮어쓰지 않음. 팀 코드가 바로 읽게 하려면 --overwrite → 예전 이름으로 저장)
#
#  [고도화 문서 반영 내용]
#     - 소개글 교체: 예전 소개글이 엉뚱한 장소(해운대→해운대밀면 등)를 설명하는 곳을 TourAPI 소개글로 교체 (트러블슈팅 15번)
#     - 태그 검수: 태그와 본문을 함께 검사해 누락 태그 보완 (예: 경북 문경새재 단풍) → '태그_검수' 시트
#     - ML: 의사결정나무·랜덤포레스트를 '같은 검증 방식'(연도 분할·관광지 그룹 K-Fold·무작위 KFold)으로 재비교
#     - RAG 검색 흐름: 질문 조건 추출 → 지역·테마 필수 필터 → 의미/키워드(청크) 검색 → 후보 20개
#                     → 월별 ML 점수 결합(정규화, 한적 선호는 방향 반전) → 관광지 중복 제거·재정렬 → 근거 기반 답변
#     - 비 예보 시 실내 관광지 대체 후보, 근거가 부족하면 '추천 실패' 안내
#     - 60문항 평가(지역10·계절10·테마10·복합15·동의어10·실패5, 일부 최종 평가용 분리)
#       기존(의미검색 Top-5 청크) → 조건 필터 → Hybrid → 재정렬 → ML 연동 순으로
#       Precision@K, Recall@K, Hit Rate, 조건 충족률, 근거 충실도, 응답 시간 비교
#
#  [주의]
#     - score 는 실제 혼잡도·만족도가 아니라 '관광지-연도 내 상대 방문 수요'. visitors 는 입력 금지(정답 재료).
#     - 시설 정보 빈칸은 '불가'가 아니라 '미확인'. 명시적 Y 조건만 보장.
#     - X_COLS_NEW(집중률·검색량 등)는 현재 시점 스냅샷 → full_61 세트는 비교 실험만.
#     - 날씨예보·집중률은 수집 시점(2026-12-17) 스냅샷. 시연 전 04_collect_weather.py 재수집 권장.
#     - 60문항의 '정답'은 메타데이터 규칙으로 만든 자동 정답(silver label)입니다. 발표 전 사람이 일부 검수하세요.
# ============================================================================

import argparse
import math
import os
import re
import sys
import time
import warnings
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (accuracy_score, f1_score, mean_absolute_error, mean_squared_error,
                             r2_score, roc_auc_score)
from sklearn.model_selection import GroupKFold, KFold
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

warnings.filterwarnings("ignore")
try:
    sys.stdout.reconfigure(encoding="utf-8")        # 윈도우 콘솔 한글 깨짐 방지
except Exception:
    pass

try:
    from xgboost import XGBClassifier, XGBRegressor  # 있으면 사용 (없어도 실행됨)
    HAS_XGB = True
except Exception:
    HAS_XGB = False


# ----------------------------------------------------------------------------
# 0. 경로·상수
# ----------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent                         # E:\team_project\2_코드
SNAPSHOT_DAY = date(2026, 12, 17)                              # 날씨예보·집중률 수집일
SEED = 42
LABEL_CUT = 70


class Paths:
    """폴더 구조 (2_코드/추가수집/실행순서.txt 기준). --team 으로 다른 위치를 줄 수 있음"""

    def __init__(self, team):
        self.team = Path(team)
        self.raw = self.team / "1_원본"
        self.raw_in = self.raw / "추가수집_입력"
        self.res = self.team / "3_결과"
        self.collected = self.res / "추가수집_결과"
        self.final = self.res / "최종데이터"
        self.prev_xlsx = self.raw_in / "전처리_결과_한파일.xlsx"          # 1단계 결과 (팀 공유본)
        self.prev_xlsx_out = self.res / "전처리_결과_한파일.xlsx"          # --save-steps 로 다시 만든 1단계 결과
        self.merged_xlsx = self.final / "최종_통합데이터.xlsx"             # 2단계 결과
        self.data_xlsx = self.final / "최종_ML_RAG_데이터_v3.xlsx"         # 3단계 + ML 월별 점수
        self.result_xlsx = self.final / "최종_ML_RAG_결과_v3.xlsx"         # 전체 결과

    def use_standard_names(self):
        self.data_xlsx = self.final / "최종_ML_RAG_데이터.xlsx"
        self.result_xlsx = self.final / "최종_ML_RAG_결과.xlsx"


def log(msg=""):
    print(msg, flush=True)


def save_xlsx(path, sheets, widths=False):
    """시트 사전 {이름: 표} → 엑셀 1개"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name[:31], index=False)
            if widths:
                ws = w.sheets[name[:31]]
                ws.freeze_panes = "A2"
                for i, col in enumerate(df.columns, 1):
                    longest = df[col].head(200).astype(str).str.len().max() if len(df) else 0
                    width = min(60, max(8, len(str(col)) * 2, (0 if pd.isna(longest) else int(longest)) + 2))
                    ws.column_dimensions[ws.cell(1, i).column_letter].width = width if col != "document" else 80
    log(f"      저장: {path}  (시트 {len(sheets)}개)")


def only_letters(text):
    """이름 비교용: 소문자 + 숫자·영어·한글만. 예) '경복궁 (서울)' → '경복궁서울'"""
    return re.sub(r"[^0-9a-z가-힣]", "", str(text).lower())


# ============================================================================
# [0단계] 원본 정리  (1_입장객_정리 ~ 5_정답_생성 과 같은 계산)  — --from raw 일 때만
#   1_원본 의 엑셀·CSV → 3_결과 의 1~5번 CSV
# ============================================================================
SIDO = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
        "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
        "강원특별자치도": "강원", "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북",
        "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주",
        "광주광역시": "광주", "전라남도": "전남"}
REGION_CENTER = {"서울": [37.566, 126.978], "부산": [35.180, 129.075], "대구": [35.871, 128.601],
                 "인천": [37.456, 126.705], "광주": [35.160, 126.851], "대전": [36.350, 127.385],
                 "울산": [35.539, 129.311], "세종": [36.480, 127.289], "경기": [37.275, 127.009],
                 "강원": [37.885, 127.730], "충북": [36.635, 127.491], "충남": [36.659, 126.673],
                 "전북": [35.820, 127.109], "전남": [34.816, 126.463], "경북": [36.576, 128.506],
                 "경남": [35.238, 128.692], "제주": [33.489, 126.498]}


def s0_visitors(P):
    """1_입장객_정리: 시도별 입장객 .xls → 월별 입장객 (합계 줄만)"""
    tables = []
    for file in sorted((P.raw / "입장객").glob("*.xls")):
        x = pd.read_excel(file, header=None, dtype=str)            # .xls → pip install xlrd 필요
        month_names, body = x.iloc[1], x.iloc[2:].copy()
        for c in (0, 1, 2):
            body[c] = body[c].ffill()
        body = body[body[3] == "합계"]
        for col in month_names.index:
            name = str(month_names[col])
            if "년" not in name or "월" not in name:
                continue
            t = body[[0, 1, 2, col]].copy()
            t.columns = ["sido", "gungu", "place", "visitors"]
            t["year"], t["month"] = int(name[0:4]), int(name[6:8])
            tables.append(t)
    df = pd.concat(tables, ignore_index=True)
    df["visitors"] = pd.to_numeric(df["visitors"].str.replace(",", ""), errors="coerce")
    df["region"] = df["sido"].map(SIDO)
    df = df[["region", "gungu", "place", "year", "month", "visitors"]]
    df.to_csv(P.res / "1_월별_입장객.csv", index=False, encoding="utf-8-sig")
    log(f"      1_월별_입장객: {len(df):,}줄")
    return df


def s0_photos(P):
    """2_사진_정리: 관광사진 목록 → 관광지별 테마 사진 비율 + 월별 사진 비율"""
    photos = pd.read_csv(P.raw / "관광공사_관광사진목록.csv", dtype={"galPhotographyMonth": str})
    photos["month"] = photos["galPhotographyMonth"].str[4:6].astype(int)
    text = photos["galTitle"].fillna("") + " " + photos["galSearchKeyword"].fillna("")
    photos["flower"] = text.str.contains("벚꽃|유채|철쭉|진달래|코스모스|매화|꽃밭|꽃길|튤립|수국")
    photos["autumn"] = text.str.contains("단풍")
    photos["snow"] = text.str.contains("설경|눈꽃|상고대|설산")
    photos["beach"] = text.str.contains("해수욕|해변|바다|물놀이")
    g = photos.groupby(["tourist_spot", "region"])
    spots = g[["flower", "autumn", "snow", "beach"]].mean().round(3).reset_index()
    spots["n_photos"] = g["galContentId"].count().values
    spots["photo_url"] = g["galWebImageUrl"].first().values
    spots = spots.rename(columns={"tourist_spot": "spot"})
    spots["spot_id"] = range(1, len(spots) + 1)
    spots = spots[["spot_id", "spot", "region", "n_photos", "flower", "autumn", "snow", "beach", "photo_url"]]
    p = photos[~photos["galSearchKeyword"].fillna("").str.contains("공모전")]   # 공모전 사진은 달 계산에서 제외
    count = p.groupby(["tourist_spot", "month"]).size().to_dict()
    rows = []
    for sid, spot in zip(spots["spot_id"], spots["spot"]):
        mc = [count.get((spot, m), 0) + 0.5 for m in range(1, 13)]    # +0.5: 사진 없는 달도 0이 아니게
        tot = sum(mc)
        rows += [[sid, spot, m, round(mc[m - 1] / tot, 4)] for m in range(1, 13)]
    photo_month = pd.DataFrame(rows, columns=["spot_id", "spot", "month", "photo_share"])
    spots.to_csv(P.res / "2_관광지_사진비율.csv", index=False, encoding="utf-8-sig")
    photo_month.to_csv(P.res / "2_월별_사진비율.csv", index=False, encoding="utf-8-sig")
    log(f"      2_사진: 사진 {len(photos):,}장 → 관광지 {len(spots)}곳")
    return spots


def _dist_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def s0_location(P):
    """3_위치_관측소: 좌표 찾기(이름 같음 → 이름 포함 → 손검토 → 시도청) + 가장 가까운 관측소"""
    spots = pd.read_csv(P.res / "2_관광지_사진비율.csv")
    places = pd.read_csv(P.raw / "관광공사_관광지정보_좌표.csv", dtype=str, keep_default_na=False)
    places["lat"] = pd.to_numeric(places["mapy"], errors="coerce")
    places["lon"] = pd.to_numeric(places["mapx"], errors="coerce")
    code = {"11": "서울", "26": "부산", "27": "대구", "28": "인천", "30": "대전", "31": "울산", "36110": "세종",
            "41": "경기", "51": "강원", "43": "충북", "44": "충남", "52": "전북", "12": "전남광주", "47": "경북",
            "48": "경남", "50": "제주"}
    places["area"] = places["lDongRegnCd"].map(code)
    places["key"] = places["title"].str.replace(" ", "")
    P_area, P_key, P_lat, P_lon = list(places.area), list(places.key), list(places.lat), list(places.lon)

    def find(key, area):
        for j in range(len(P_key)):
            if P_area[j] == area and P_key[j] == key:
                return P_lat[j], P_lon[j], "이름 같음"
        best_j, best_len = -1, 9999
        for j, k in enumerate(P_key):
            if P_area[j] == area and len(k) >= 2 and (key in k or k in key) and len(k) < best_len:
                best_j, best_len = j, len(k)
        if best_j >= 0:
            return P_lat[best_j], P_lon[best_j], "이름 포함"
        return np.nan, np.nan, "못 찾음"

    res = [find(s.replace(" ", ""), "전남광주" if r in ("광주", "전남") else r) for s, r in zip(spots.spot, spots.region)]
    spots["lat"], spots["lon"], spots["xy_source"] = zip(*res)
    fix = pd.read_csv(P.raw / "관광지좌표_수정.csv")
    for _, f in fix.iterrows():
        t = spots["spot"] == f["spot"]
        if isinstance(f["gw_title"], str):
            found = places[places["title"] == f["gw_title"]]
            spots.loc[t, ["lat", "lon"]] = [found["lat"].iloc[0], found["lon"].iloc[0]]
            spots.loc[t, "xy_source"] = "손검토(관광정보)"
        else:
            spots.loc[t, ["lat", "lon"]] = [f["lat"], f["lon"]]
            spots.loc[t, "xy_source"] = "손검토(직접 입력)"
    for i in spots.index[spots["lat"].isna()]:
        spots.loc[i, ["lat", "lon"]] = REGION_CENTER[spots.loc[i, "region"]]
        spots.loc[i, "xy_source"] = "시도청(임시)"
    st = pd.read_csv(P.raw / "기상청_관측지점정보.csv", encoding="cp949")
    st = st[st["종료일"].isna()]
    ids = pd.read_csv(P.raw / "기상청_일별날씨_2021-2025.csv", encoding="cp949", usecols=["지점"])["지점"].unique()
    st = st[st["지점"].isin(ids)].drop_duplicates("지점")[["지점", "지점명", "위도", "경도"]]
    near = []
    for la, lo in zip(spots.lat, spots.lon):
        d = [_dist_km(la, lo, a, b) for a, b in zip(st["위도"], st["경도"])]
        k = int(np.argmin(d))
        near.append((st["지점"].iloc[k], st["지점명"].iloc[k], round(d[k], 1)))
    spots["station_id"], spots["station_name"], spots["station_km"] = zip(*near)
    spots.to_csv(P.res / "3_관광지_위치_관측소.csv", index=False, encoding="utf-8-sig")
    log(f"      3_위치_관측소: 좌표 {spots.xy_source.value_counts().to_dict()}")
    return spots


def s0_weather(P):
    """4_날씨_정리: 일별 날씨 → 월별(관측 28일 이상) + 평년(2021~2025 같은 달 평균)"""
    w = pd.read_csv(P.raw / "기상청_일별날씨_2021-2025.csv", encoding="cp949",
                    usecols=["지점", "일시", "평균기온(°C)", "일강수량(mm)", "합계 일조시간(hr)", "일 최심적설(cm)"])
    w.columns = ["station_id", "date", "temp", "rain", "sun", "snow_cm"]
    w["date"] = pd.to_datetime(w["date"])
    w["year"], w["month"] = w["date"].dt.year, w["date"].dt.month
    w["rain"] = w["rain"].fillna(0)
    w["snow_day"] = w["snow_cm"].fillna(0) > 0
    g = w.groupby(["station_id", "year", "month"])
    month = g["date"].count().reset_index().rename(columns={"date": "days"})
    month["temp"], month["rain"] = g["temp"].mean().values, g["rain"].sum().values
    month["sun"], month["snow_days"] = g["sun"].sum().values, g["snow_day"].sum().values
    month = month[month["days"] >= 28].round(1)
    normal = month.groupby(["station_id", "month"])[["temp", "rain", "sun", "snow_days"]].mean().round(1).reset_index()
    month.to_csv(P.res / "4_월별_날씨.csv", index=False, encoding="utf-8-sig")
    normal.to_csv(P.res / "4_평년_날씨.csv", index=False, encoding="utf-8-sig")
    log(f"      4_날씨: 월별 {len(month):,}줄 → 평년 {len(normal):,}줄")


def s0_answer(P):
    """5_정답_생성: 입장객 짝표로 관광지 연결 → score(그 해 최대 달 대비 0~100) / label(70점↑)"""
    visit = pd.read_csv(P.res / "1_월별_입장객.csv")
    spots = pd.read_csv(P.res / "2_관광지_사진비율.csv")[["spot_id", "spot"]]
    m = pd.read_csv(P.raw / "관광지_입장객_짝표.csv")
    m = m[m["use"] == 1].rename(columns={"tourist_spot": "spot"}).merge(spots, on="spot")
    v = visit.merge(m[["spot_id", "spot", "region", "gungu", "place"]], on=["region", "gungu", "place"])
    v = v[(v["year"] >= 2021) & (v["year"] <= 2025)]                   # 2020년(코로나) 제외
    v.loc[v["visitors"] == 0, "visitors"] = np.nan                     # 0명 = 휴관·미집계
    v = v.groupby(["spot_id", "spot", "year", "month"], as_index=False)["visitors"].sum(min_count=1)
    v["year_max"] = v.groupby(["spot_id", "year"])["visitors"].transform("max")
    v["n_months"] = v.groupby(["spot_id", "year"])["visitors"].transform("count")
    v["score"] = (v["visitors"] / v["year_max"] * 100).round(1)
    v.loc[v["n_months"] < 8, "score"] = np.nan                         # 8달 미만 기록 연도 제외
    v["label"] = (v["score"] >= LABEL_CUT).astype(int)
    v = v.dropna(subset=["score"])[["spot_id", "spot", "year", "month", "visitors", "score", "label"]]
    v.to_csv(P.res / "5_정답.csv", index=False, encoding="utf-8-sig")
    log(f"      5_정답: 관광지 {v.spot_id.nunique()}곳, {len(v):,}줄, 추천(1) {v.label.mean():.0%}")


def stage0_raw(P):
    log("\n[0단계] 원본 정리 (1_원본 → 3_결과 1~5번 CSV)")
    s0_visitors(P)
    s0_photos(P)
    s0_location(P)
    s0_weather(P)
    s0_answer(P)
    log("      (10_관광지_소개글.csv 는 API 수집이라 기존 파일 사용)")


# ============================================================================
# [1단계] 기본 전처리  (전처리_한번에_v2.py 와 같은 계산)
#   3_결과 1~5·10번 CSV → train / test / predict / 관광지 / rag_문서 / 키워드사전 / 칸설명
# ============================================================================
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
KW_DETAIL = [k[0] for k in KEYWORDS]
GROUPS = [   # 우선도 순 (test 에서 칸을 섞었을 때 성적이 떨어지는 정도)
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
W_BASE = ["temp", "rain", "sun", "snow_days"]
W_EXTRA = ["temp_gap", "temp_trend", "temp_rel", "rain_per_day", "sun_per_day", "hot_month", "cold_month", "heavy_rain"]
X_COLS = (["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach"] + GROUP_COLS
          + ["text_month", "text_season", "in_season"] + W_BASE + W_EXTRA)            # 기존 30칸
SEASON_WORD = {"봄": [3, 4, 5], "여름": [6, 7, 8], "가을": [9, 10, 11], "겨울": [12, 1, 2]}
MONTH_DAYS = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}


def detail_keywords(overview, name):
    """소개글·이름 → 세부 키워드 21개 0/1 (v2 와 같은 규칙)"""
    out = {}
    for col, _, text_pat, name_pat, _ in KEYWORDS:
        in_text = bool(re.search(text_pat, overview or ""))
        in_name = bool(re.search(name_pat, name)) if name_pat else False
        out[col] = int(in_text or in_name)
    return out


def months_in_text(text):
    found = set()
    for a, b in re.findall(r"(?<!\d)(1[0-2]|[1-9])\s*[~\-]\s*(1[0-2]|[1-9])월", text):   # 3~4월
        a, b = int(a), int(b)
        found.update(range(a, b + 1) if a <= b else list(range(a, 13)) + list(range(1, b + 1)))
    for m in re.findall(r"(?<!\d)(1[0-2]|[1-9])월", text):
        found.add(int(m))
    return found


def seasons_in_text(text):
    return {m for w, ms in SEASON_WORD.items() if w in text for m in ms}


def read_intro(P):
    """10_관광지_소개글.csv + 직접 보완 소개글 (spot_id 형식·spot 이름 형식 모두 지원)"""
    intro = pd.read_csv(P.res / "10_관광지_소개글.csv")
    fix_file = next((f for f in [P.res / "10_소개글_직접보완.csv", P.raw / "10_소개글_직접보완.csv",
                                 P.raw / "관광지_소개글_보완.csv"] if f.exists()), None)
    fixed = []
    if fix_file is not None:
        fx = pd.read_csv(fix_file)
        fx = fx[fx["overview"].fillna("").astype(str).str.strip() != ""]      # 빈 소개글(메모만 있는 줄)은 건너뜀
        if "spot_id" not in fx.columns:                                    # spot 이름으로 된 파일
            fx = fx.merge(intro[["spot_id", "spot"]], on="spot", how="inner")
        if "found_title" not in fx.columns:
            fx["found_title"] = fx["spot"] if "spot" in fx.columns else ""
        intro = intro.set_index("spot_id")
        fx = fx.set_index("spot_id")
        intro.loc[fx.index, "overview"] = fx["overview"]
        intro.loc[fx.index, "found_title"] = fx["found_title"]
        intro.loc[fx.index, "method"] = "직접 보완"
        intro = intro.reset_index()
        fixed = list(fx.index)
    return intro, fixed


def stage1_base(P, intro_override=None):
    """intro_override = {spot_id: 새 소개글} 이면 ML 특성(kw_*, text_*)까지 새 소개글로 계산 (--intro-fix all)"""
    log("\n[1단계] 기본 전처리 (전처리_한번에_v2.py)")
    R = P.res
    spots = pd.read_csv(R / "3_관광지_위치_관측소.csv")
    photo_m = pd.read_csv(R / "2_월별_사진비율.csv")
    normal = pd.read_csv(R / "4_평년_날씨.csv")
    answer = pd.read_csv(R / "5_정답.csv")
    intro, manual_ids = read_intro(P)
    if intro_override:
        intro = intro.set_index("spot_id")
        for sid, text in intro_override.items():
            intro.loc[sid, "overview"] = text
            intro.loc[sid, "method"] = "TourAPI 교체"
        intro = intro.reset_index()
    spots = spots.merge(intro[["spot_id", "method", "found_title", "overview"]], on="spot_id", how="left")
    spots["overview"] = spots["overview"].fillna("")

    # 테마 키워드 (세부 21개 → 그룹 8개)
    det = pd.DataFrame([detail_keywords(o, n) for o, n in zip(spots["overview"], spots["spot"])], index=spots.index)
    spots[KW_DETAIL] = det
    spots.loc[spots["spot"].isin(["N서울타워", "롯데월드타워", "독도"]), "kw_history"] = 0   # 이름만으로 잘못 걸리는 곳
    spots.loc[spots["spot"] == "독도", "kw_sea"] = 1
    spots.loc[spots["spot"] == "법주사", "kw_summer_flower"] = 0
    detail = spots[KW_DETAIL].copy()
    for gcol, _, members in GROUPS:
        spots[gcol] = detail[members].max(axis=1)
    gname = {g[0]: g[1] for g in GROUPS}
    spots["theme_keywords"] = spots[GROUP_COLS].apply(lambda r: ", ".join(gname[c] for c in GROUP_COLS if r[c] == 1), axis=1)
    spots["text_months"] = spots["overview"].apply(months_in_text)
    spots["text_seasons"] = spots["overview"].apply(seasons_in_text)

    # 관광지 × 12달 뼈대
    base = spots[["spot_id", "spot", "region", "station_id"]].merge(pd.DataFrame({"month": range(1, 13)}), how="cross")
    base["m_sin"] = np.sin(2 * np.pi * base["month"] / 12).round(3)
    base["m_cos"] = np.cos(2 * np.pi * base["month"] / 12).round(3)
    base = base.merge(photo_m[["spot_id", "month", "photo_share"]], on=["spot_id", "month"], how="left")
    base = base.merge(spots[["spot_id", "flower", "autumn", "snow", "beach"] + GROUP_COLS], on="spot_id", how="left")
    base = base.merge(detail.assign(spot_id=spots["spot_id"]).add_prefix("d_").rename(columns={"d_spot_id": "spot_id"}),
                      on="spot_id", how="left")
    tm, ts = spots.set_index("spot_id")["text_months"], spots.set_index("spot_id")["text_seasons"]
    base["text_month"] = [int(m in tm[s]) for s, m in zip(base["spot_id"], base["month"])]
    base["text_season"] = [int(m in ts[s]) for s, m in zip(base["spot_id"], base["month"])]
    base["in_season"] = 0
    for col, _, _, _, peak in KEYWORDS:
        if peak:
            base["in_season"] += base["d_" + col] * base["month"].isin(peak).astype(int)
    base = base.drop(columns=["d_" + c for c in KW_DETAIL])

    # 날씨 (평년 기준 + 파생 8칸)
    nm = normal.copy()
    nm["temp_rel"] = (nm["temp"] - nm.groupby("station_id")["temp"].transform("mean")).round(1)
    nxt = nm[["station_id", "month", "temp"]].assign(month=lambda d: (d["month"] - 2) % 12 + 1)
    prv = nm[["station_id", "month", "temp"]].assign(month=lambda d: d["month"] % 12 + 1)
    nm = nm.merge(nxt.rename(columns={"temp": "t_next"}), on=["station_id", "month"]) \
           .merge(prv.rename(columns={"temp": "t_prev"}), on=["station_id", "month"])
    nm["temp_trend"] = (nm["t_next"] - nm["t_prev"]).round(1)
    climate = nm[["station_id", "month", "temp_rel", "temp_trend"]]

    def add_weather_extras(df):
        days = df["month"].map(MONTH_DAYS)
        df["temp_gap"] = (df["temp"] - 18).abs().round(1)
        df["rain_per_day"] = (df["rain"] / days).round(2)
        df["sun_per_day"] = (df["sun"] / days).round(2)
        df["hot_month"] = (df["temp"] >= 25).astype(int)
        df["cold_month"] = (df["temp"] <= 0).astype(int)
        df["heavy_rain"] = (df["rain"] >= 200).astype(int)
        return df.merge(climate, on=["station_id", "month"], how="left")

    predict = add_weather_extras(base.merge(normal, on=["station_id", "month"], how="left"))
    learn = add_weather_extras(answer.merge(base, on=["spot_id", "spot", "month"], how="left")
                               .merge(normal, on=["station_id", "month"], how="left"))   # 학습도 평년 날씨 (v2 기준)
    ID = ["spot_id", "spot", "region"]
    learn = learn[ID + ["year", "month"] + X_COLS + ["visitors", "score", "label"]].sort_values(["spot_id", "year", "month"])
    train = learn[learn["year"] <= 2023].reset_index(drop=True)
    test = learn[learn["year"] >= 2024].reset_index(drop=True)
    predict = predict[ID + ["month"] + X_COLS].sort_values(["spot_id", "month"]).reset_index(drop=True)

    # 관광지 시트 + RAG 문서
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
        parts = [f"{nm_} 사진 {r[c] * 100:.0f}%" for c, nm_ in [("flower", "꽃"), ("autumn", "단풍"), ("snow", "설경"),
                                                               ("beach", "바다")] if r[c] >= 0.05]
        return ", ".join(parts) if parts else "특정 테마 사진이 적음"

    wtxt = normal.merge(spots[["station_id"]].drop_duplicates(), on="station_id").groupby("station_id").apply(
        lambda g: " / ".join(f"{m}월 {t:.1f}℃·비 {r:.0f}mm" for m, t, r in zip(g["month"], g["temp"], g["rain"])))

    def make_doc(r):
        lines = [f"관광지: {r['spot']} ({r['region']})", f"위치: 위도 {r['lat']:.4f}, 경도 {r['lon']:.4f}",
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

    label_of = {k[0]: k[1] for k in KEYWORDS}
    kw_by = {k[0]: k for k in KEYWORDS}
    kw_dict = pd.DataFrame([{
        "우선도": i + 1, "그룹 칸": gcol, "그룹": gn, "그룹 관광지 수": int(spots[gcol].sum()),
        "세부 키워드": kw_by[m][1], "소개글에서 찾는 단어": kw_by[m][2].replace("|", ", "),
        "이름에서 찾는 단어": kw_by[m][3].replace("|", ", ").replace("$", "(끝)"),
        "제철 달": ", ".join(f"{x}월" for x in kw_by[m][4]) if kw_by[m][4] else "(계절 무관)",
        "세부 관광지 수": int(detail[m].sum()),
    } for i, (gcol, gn, members) in enumerate(GROUPS) for m in members])
    desc = [("spot_id / spot / region", "관광지 번호 / 이름 / 시·도", "구분용"), ("year / month", "연도 / 달(1~12)", "구분용"),
            ("m_sin / m_cos", "달을 원 위의 점으로 바꾼 값 (12월↔1월이 가깝게)", "힌트 X"),
            ("photo_share", "이 관광지 사진 중 그 달에 찍힌 비율", "힌트 X"),
            ("flower / autumn / snow / beach", "사진 중 꽃·단풍·설경·바다 사진 비율(0~1)", "힌트 X")]
    desc += [(g, f"'{gn}' 테마면 1 ({', '.join(label_of[m] for m in ms)} 중 하나라도 있으면)", "힌트 X") for g, gn, ms in GROUPS]
    desc += [("text_month", "소개글에 이 달이 나오면 1", "힌트 X"), ("text_season", "소개글에 이 달의 계절이 나오면 1", "힌트 X"),
             ("in_season", "이 달이 제철인 세부 키워드 개수", "힌트 X"), ("temp", "그 달 평균기온(℃)", "힌트 X"),
             ("rain", "그 달 강수량(mm)", "힌트 X"), ("sun", "그 달 일조시간(시간)", "힌트 X"),
             ("snow_days", "그 달 눈 쌓인 날 수", "힌트 X"), ("temp_gap", "18℃와의 차이 |temp-18|", "힌트 X"),
             ("temp_trend", "다음 달 − 지난달 평년기온", "힌트 X"), ("temp_rel", "연평균 대비 이 달 기온", "힌트 X"),
             ("rain_per_day", "하루 평균 강수량(mm)", "힌트 X"), ("sun_per_day", "하루 평균 일조시간", "힌트 X"),
             ("hot_month", "평균기온 25℃ 이상이면 1", "힌트 X"), ("cold_month", "평균기온 0℃ 이하면 1", "힌트 X"),
             ("heavy_rain", "강수량 200mm 이상이면 1", "힌트 X"), ("visitors", "그 달 실제 방문객 수", "넣지 않기 (커닝)"),
             ("score", "그 해 가장 붐빈 달 대비 점수(0~100)", "회귀 정답 y"), ("label", "70점 이상이면 1", "분류 정답 y"),
             ("theme_keywords", "관광지에 붙은 키워드 이름", "관광지·RAG"), ("season_months", "키워드 기준 제철 달", "관광지·RAG"),
             ("busy_months", "입장객 통계로 사람이 많은 달 3개", "관광지·RAG (모델에 넣지 않기)"),
             ("photo_months", "사진이 많이 찍힌 달 3개", "관광지·RAG"), ("overview / document", "소개글 / RAG에 넣을 글", "RAG")]
    guide = pd.DataFrame({"안내": ["전처리_ML_RAG_한번에.py 1단계(전처리_한번에_v2.py 와 같은 계산) 결과",
                                  f"힌트 X {len(X_COLS)}칸: " + ", ".join(X_COLS), "train/test/predict 날씨 기준: 평년 날씨"]})
    log(f"      train {train.shape} / test {test.shape} / predict {predict.shape} / 직접 보완 소개글 {len(manual_ids)}곳")
    return {"읽어보기": guide, "train": train, "test": test, "predict": predict, "관광지": spot_sheet, "rag_문서": rag,
            "키워드사전": kw_dict, "칸설명": pd.DataFrame(desc, columns=["칸", "뜻", "어디에 쓰나"])}


# ============================================================================
# [2단계] 추가수집 통합  (추가수집/17_통합_전처리.py 와 같은 계산)
#   1단계 결과 + 3_결과/추가수집_결과/*.csv  → spot_id 로 결합
# ============================================================================
def _read_col(P, name):
    f = P.collected / name
    if not f.exists():
        raise FileNotFoundError(f"추가수집 결과가 없습니다: {f}\n  2_코드/추가수집/run_all.py (또는 13_merge.py) 를 먼저 실행하세요.")
    return pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def first_filled(df, cols):
    """여러 칸 중 처음으로 값이 있는 칸 (관광지 유형마다 같은 정보가 다른 칸에 있음)"""
    out = pd.Series("", index=df.index)
    for c in cols:
        if c in df.columns:
            out = out.where(out != "", df[c].fillna(""))
    return out


def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", str(text))
    return re.sub(r"\s+", " ", text).strip()


def get_homepage(text):
    f = re.search(r'href="([^"]+)"', text)
    if f:
        return f.group(1)
    f = re.search(r"(https?://\S+)", text)
    return f.group(1) if f else ""


def stage2_merge(P, prev):
    log("\n[2단계] 추가수집 통합 (17_통합_전처리.py)")
    old_spots = prev["관광지"]
    m = _read_col(P, "tour_details_merged.csv")

    # 1. 관광지 1곳 = 1행 속성 (TourAPI 상세 + 무장애 + 반려동물)
    a = pd.DataFrame({"spot_id": m["spot_id"].astype(int), "content_id": m["content_id"]})
    a["분류코드"] = m["tour_detailCommon2_lclsSystm3"] if "tour_detailCommon2_lclsSystm3" in m.columns else ""
    a["주소"] = first_filled(m, ["tour_detailCommon2_addr1", "address"])
    a["홈페이지"] = m["tour_detailCommon2_homepage"].map(get_homepage)
    a["대표사진"] = m["tour_detailCommon2_firstimage"]
    for c in ["운영시간", "휴무일", "입장료", "주차"]:
        a[c] = m[c].map(clean_html)
    a["문의처"] = first_filled(m, ["tour_detailIntro2_infocenter", "tour_detailIntro2_infocenterculture",
                                "tour_detailIntro2_infocenterleports", "tour_detailIntro2_infocentershopping",
                                "tour_detailIntro2_infocenterfood"]).map(clean_html)
    a["체험"] = m["체험"].map(clean_html)
    a["무장애_주차"] = m["access_detailWithTour2_parking"].map(clean_html)
    a["무장애_출입로"] = first_filled(m, ["access_detailWithTour2_route", "access_detailWithTour2_exit"]).map(clean_html)
    a["무장애_화장실"] = m["access_detailWithTour2_restroom"].map(clean_html)
    a["무장애_휠체어대여"] = m["access_detailWithTour2_wheelchair"].map(clean_html)
    a["유아_유모차"] = m["access_detailWithTour2_stroller"].map(clean_html)
    a["유아_수유실"] = m["access_detailWithTour2_lactationroom"].map(clean_html)
    a["반려동물_동반"] = m["pet_detailPetTour2_acmpyTypeCd"].map(clean_html)
    a["반려동물_가능견종"] = m["pet_detailPetTour2_acmpyPsblCpam"].map(clean_html)
    a["반려동물_준비사항"] = m["pet_detailPetTour2_acmpyNeedMtr"].map(clean_html)
    tour_overview = pd.Series(m["tour_detailCommon2_overview"].map(clean_html).values, index=a["spot_id"])
    tour_title = pd.Series(m.get("tour_detailCommon2_title", pd.Series("", index=m.index)).values, index=a["spot_id"])

    # 2. 주변 시설은 개수만
    def count_by_spot(name, col):
        d = _read_col(P, name)
        s = d.groupby(d["spot_id"].astype(int)).size()
        s.name = col
        return s

    a = a.set_index("spot_id")
    a = a.join(count_by_spot("08_parking.csv", "주변_주차장수")).join(count_by_spot("09_toilet.csv", "주변_공중화장실수")) \
         .join(count_by_spot("05_festival.csv", "주변_축제수"))
    for c in ["주변_주차장수", "주변_공중화장실수", "주변_축제수"]:
        a[c] = a[c].fillna(0).astype(int)

    # 3. 집중률 (향후 30일) — API 관광지 이름이 여러 개면 글자 수가 가장 비슷한 1개
    cc = _read_col(P, "01_tour_concentration.csv")
    cc["rate"] = pd.to_numeric(cc["cnctrRate"], errors="coerce")
    picked = []
    for sid, g in cc.groupby("spot_id"):
        names = g["tAtsNm"].replace("", pd.NA).dropna().unique()
        if len(names) > 1:
            my = only_letters(g["query_spot_name"].iloc[0])
            best = min(names, key=lambda n: (abs(len(only_letters(n)) - len(my)), n))
            g = g[g["tAtsNm"] == best]
        picked.append(g)
    cc = pd.concat(picked)
    cc["추정여부"] = cc["match_status"].map(lambda s: "추정" if s.startswith("estimated") else "실측")
    conc = pd.DataFrame({"spot_id": cc["spot_id"].astype(int),
                         "날짜": pd.to_datetime(cc["baseYmd"], format="%Y%m%d").dt.date,
                         "집중률": cc["rate"].round(2), "추정여부": cc["추정여부"],
                         "근거": [src if st == "추정" else "API 관광지명: " + nm
                                for st, src, nm in zip(cc["추정여부"], cc["fill_source"], cc["tAtsNm"])]})
    conc = conc.sort_values(["spot_id", "날짜"]).groupby(["spot_id", "날짜"], as_index=False).first()
    avg = conc.groupby("spot_id")["집중률"].mean().round(1)
    avg.name = "향후30일_평균집중률"
    stt = conc.groupby("spot_id")["추정여부"].first()
    stt.name = "집중률_추정여부"
    a = a.join(avg).join(stt)

    # 4. 검색 트렌드 (월별 0~100 상대값)
    rt = _read_col(P, "11_search_trend.csv")
    per = pd.to_datetime(rt["period"])
    tr = pd.DataFrame({"spot_id": rt["spot_id"].astype(int), "year": per.dt.year, "month": per.dt.month,
                       "검색비율": pd.to_numeric(rt["ratio"], errors="coerce").round(2)})
    month_avg = tr.groupby(["spot_id", "month"], as_index=False)["검색비율"].mean().round(2)
    peak = month_avg.loc[month_avg.groupby("spot_id")["검색비율"].idxmax()].set_index("spot_id")["month"]
    peak.name = "검색_최고달"
    a = a.join(peak)

    # 5. 관광지 시트 = 이전 + 새 속성 (빈 소개글은 TourAPI 소개글로)
    a = a.reset_index()
    spots = old_spots.merge(a, on="spot_id", how="left", validate="one_to_one")
    spots["overview"] = [tour_overview.get(s) if str(t).strip() in ("", "nan") else t
                         for s, t in zip(spots["spot_id"], spots["overview"].fillna("").astype(str))]
    assert len(spots) == len(old_spots) == 297, "관광지 수가 297이 아닙니다"

    # 6. ML 표에 검색비율 (X_COLS 에는 없음)
    train = prev["train"].merge(tr, on=["spot_id", "year", "month"], how="left")
    test = prev["test"].merge(tr, on=["spot_id", "year", "month"], how="left")
    predict = prev["predict"].merge(month_avg, on=["spot_id", "month"], how="left")
    assert len(train) == len(prev["train"]) and len(test) == len(prev["test"]) and len(predict) == len(prev["predict"])

    # 7. 1:N 상세 시트
    w = _read_col(P, "04_weather_daily.csv")
    weather = pd.DataFrame({"spot_id": w["spot_id"].astype(int),
                            "날짜": pd.to_datetime(w["fcst_date"], format="%Y%m%d").dt.date,
                            "최저기온": pd.to_numeric(w["min_temp"], errors="coerce"),
                            "최고기온": pd.to_numeric(w["max_temp"], errors="coerce"),
                            "강수확률": pd.to_numeric(w["max_rain_prob"], errors="coerce"),
                            "비예보": w["rain_expected"], "하늘": w["sky"], "수집시각": w["collected_at"]})
    f = _read_col(P, "05_festival.csv")
    festival = pd.DataFrame({"spot_id": f["spot_id"].astype(int), "축제명": f["축제명"], "개최장소": f["개최장소"],
                             "시작일": f["축제시작일자"], "종료일": f["축제종료일자"],
                             "관광지와_거리km": pd.to_numeric(f["distance_km"], errors="coerce"),
                             "주소": f["소재지도로명주소"].where(f["소재지도로명주소"] != "", f["소재지지번주소"]),
                             "내용": f["fstvlCo"].map(clean_html)}).sort_values(["spot_id", "시작일"])
    rv = _read_col(P, "10_regional_visitors.csv")
    rv["touNum"] = pd.to_numeric(rv["touNum"], errors="coerce")
    rv["월"] = rv["baseYmd"].str[:4] + "-" + rv["baseYmd"].str[4:6]
    region_month = rv.pivot_table(index=["areaNm", "월"], columns="touDivNm", values="touNum", aggfunc="sum").round(0).reset_index()
    region_month.columns.name = None
    trend = tr.copy()
    name_of = spots.set_index("spot_id")["spot"]
    for sh in [conc, weather, festival, trend]:
        sh.insert(1, "spot", sh["spot_id"].map(name_of))

    # 8. RAG 문서 = 이전 문서 + 이용정보 문장 (3단계에서 다시 정리)
    def extra_lines(r):
        parts = [("운영시간", r["운영시간"]), ("휴무일", r["휴무일"]), ("입장료", r["입장료"]), ("주차", r["주차"]),
                 ("문의", r["문의처"]), ("체험", r["체험"]), ("장애인 주차", r["무장애_주차"]),
                 ("휠체어 출입", r["무장애_출입로"]), ("장애인 화장실", r["무장애_화장실"]), ("유모차", r["유아_유모차"]),
                 ("수유실", r["유아_수유실"]), ("반려동물 동반", r["반려동물_동반"]), ("반려동물 준비사항", r["반려동물_준비사항"])]
        lines = ["이용 정보:"] + [f"{t}: {v}" for t, v in parts if str(v).strip() not in ("", "nan")]
        lines.append(f"주변 시설: 주차장 {r['주변_주차장수']}곳, 공중화장실 {r['주변_공중화장실수']}곳 (관광지 자체 시설이 아닐 수 있음)")
        if pd.notna(r["검색_최고달"]):
            lines.append(f"검색 관심이 가장 높은 달: {int(r['검색_최고달'])}월")
        return "\n".join(lines)

    extra_of = {r["spot_id"]: extra_lines(r) for _, r in spots.iterrows()}
    rag = prev["rag_문서"].copy()
    rag["document"] = rag["document"].astype(str) + "\n" + rag["spot_id"].map(extra_of)

    new_desc = pd.DataFrame([
        ("content_id / 분류코드", "TourAPI 관광지 번호 / 분류(lclsSystm3)", "구분용"),
        ("주소 / 홈페이지 / 대표사진 / 문의처", "TourAPI 기본정보", "서비스 화면·RAG"),
        ("운영시간 / 휴무일 / 입장료 / 주차 / 체험", "TourAPI 이용안내", "서비스 화면·RAG"),
        ("무장애_* / 유아_*", "무장애 여행정보 (빈칸 = 정보 없음)", "필터·RAG"),
        ("반려동물_*", "반려동물 동반여행 정보 (빈칸 = 정보 없음)", "필터·RAG"),
        ("주변_주차장수 / 주변_공중화장실수 / 주변_축제수", "관광지 근처에서 찾은 개수 (관광지 자체 시설 아님)", "참고"),
        ("향후30일_평균집중률 / 집중률_추정여부", "관광지 집중률 30일 평균. 광주·전남 등은 이웃 지역 평균으로 추정", "혼잡도 안내"),
        ("검색_최고달", "네이버 검색량이 가장 높은 달(2021~2025 평균)", "추천 시기 참고"),
        ("검색비율 (train/test/predict)", "그 달의 네이버 검색 상대값. X_COLS에는 없음", "추가 힌트 후보"),
    ], columns=["칸", "뜻", "어디에 쓰나"])
    log(f"      관광지 {len(spots)}곳 · 집중률 {len(conc):,}행 · 예보 {len(weather):,}행 · 축제 {len(festival)}행 · 검색 {len(trend):,}행")
    out = {"읽어보기": pd.DataFrame({"안내": ["전처리_ML_RAG_한번에.py 2단계(17_통합_전처리.py 와 같은 계산) 결과"]}),
           "train": train, "test": test, "predict": predict, "관광지": spots, "집중률_일별": conc,
           "날씨예보_일별": weather, "검색트렌드_월별": trend, "주변축제": festival, "지역방문자_월별": region_month,
           "rag_문서": rag, "키워드사전": prev["키워드사전"],
           "칸설명": pd.concat([prev["칸설명"], new_desc], ignore_index=True)}
    # 3단계에서 소개글 교체·태그 검수에 쓰는 TourAPI 원문 (엑셀에는 저장 안 함)
    out["_tour"] = pd.DataFrame({"spot_id": tour_overview.index, "tour_title": tour_title.values,
                                 "tour_overview": tour_overview.values})
    return out


def tour_from_collected(P):
    """--from final 일 때: TourAPI 제목·소개글만 다시 읽기 (없으면 빈 표)"""
    f = P.collected / "tour_details_merged.csv"
    if not f.exists():
        return pd.DataFrame(columns=["spot_id", "tour_title", "tour_overview"])
    m = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return pd.DataFrame({"spot_id": m["spot_id"].astype(int), "tour_title": m.get("tour_detailCommon2_title", ""),
                         "tour_overview": m["tour_detailCommon2_overview"].map(clean_html)})


# ============================================================================
# [3단계] 최종 전처리  (추가수집/19_최종_전처리.py 와 같은 계산 + 고도화)
#   + 소개글 교체(트러블슈팅 15번) + 태그·본문 함께 검수(고도화 문서 1장)
#   ML 월별 점수(한적한 달·붐비는 달)는 4단계 ML 이 끝난 뒤 채움
# ============================================================================
INDOOR_WORDS = r"박물관|미술관|전시관|기념관|과학관|아쿠아리움|역사관|동굴|굴$|전당|뮤지엄|코엑스|형무소|타워|비엔날레"
PHOTO_TAG = {"autumn": "단풍", "flower": "꽃구경", "snow": "겨울 여행", "beach": "바다·해변"}
MANUAL_THEME = {"대청호": "산·숲·계곡", "명동": "체험·먹거리", "전동성당": "역사·문화",
                "청계천": "축제·야경", "황리단길": "체험·먹거리, 역사·문화"}
THEME_EN = {"산·숲·계곡": "nature", "역사·문화": "culture", "꽃구경": "flower", "겨울 여행": "winter",
            "바다·해변": "sea", "체험·먹거리": "activity", "단풍": "foliage", "축제·야경": "festival"}
YN_EN = {"실내": "is_indoor", "무료": "is_free", "주차가능": "has_parking", "반려동물가능": "pet_ok",
         "휠체어가능": "wheelchair_ok", "유모차대여": "stroller_ok"}
# 본문(TourAPI 소개글) 검수에서 태그를 자동으로 붙이는 테마: 계절성이 뚜렷하고 단어가 분명한 테마만
# (바다·숲·역사·체험은 주변 설명에도 흔히 나와 오탐이 많아서 '검수 필요'로만 표시)
WEAK_PHOTO = (0.05, 3)     # 보조 사진 기준 (비율, 장수) — 계절 테마(단풍·꽃·설경)만
BODY_AUTO_THEMES ={"단풍", "꽃구경", "겨울 여행", "축제·야경"}
BODY_STRONG = {   # 본문 자동 태그용 '강한' 단어 (키워드사전보다 좁게)
    "단풍": r"단풍|은행나무",
    "꽃구경": r"벚꽃|유채꽃|매화|수국|연꽃(?!무늬)|코스모스|동백꽃|튤립|철쭉|진달래|핑크뮬리|해바라기|꽃축제",
    "겨울 여행": r"설경|눈꽃|상고대|눈썰매|스키장|얼음축제|온천욕",
    "축제·야경": r"야경|빛축제|불꽃축제|일루미네이션|야간 개장|야간개장",
}


def clean_text(text):
    """문서 글자 정리: 빈값 → None, 수집 꼬리표 지우기, 붙은 단어 띄우기 (19번 clean)"""
    if pd.isna(text):
        return None
    text = str(text)
    if text.strip() in ("", "nan"):
        return None
    text = re.sub(r"_무장애\s*편의\S*", "", text)
    text = re.sub(r"가능요금\s*\((.+?)\)", r"가능 (요금 \1)", text)
    return re.sub(r"\s+", " ", text).strip()


def _yes_no(text, no_pat):
    if not isinstance(text, str):
        return None
    return "N" if re.search(no_pat, text) else "Y"


def _is_free(text):
    if not isinstance(text, str):
        return None
    if re.search(r"\d[\d,]*\s*원", text):
        return "N"
    return "Y" if "무료" in text else None


def _sigungu(addr):
    w = addr.split() if isinstance(addr, str) else []
    return w[1] if len(w) >= 2 else ""


def _tags(text):
    return [t for t in str(text).split(", ") if t and t != "nan"]


def stage3_final(P, x, tour, intro_fix="rag", upgrade=True):
    """x = 2단계 결과 시트 사전, tour = TourAPI 제목·소개글 표
    intro_fix: 'rag'(기본, RAG·화면 소개글만 교체) / 'all'(1단계부터 ML 특성까지 — main 에서 처리) / 'none'
    upgrade=False 이면 19번과 똑같이 (재현 확인용)"""
    log("\n[3단계] 최종 전처리 (19_최종_전처리.py + 소개글 교체·태그 검수)")
    spot = x["관광지"].copy()
    old_doc = x["rag_문서"].set_index("spot_id")["document"]
    for c in ["운영시간", "휴무일", "입장료", "주차", "문의처", "체험", "무장애_주차", "무장애_출입로", "무장애_화장실",
              "무장애_휠체어대여", "유아_유모차", "유아_수유실", "반려동물_동반", "반려동물_가능견종", "반려동물_준비사항", "주소"]:
        spot[c] = spot[c].map(clean_text)

    # 1. 검색 필터 Y/N (빈칸 = 정보 없음)
    spot["실내"] = spot["spot"].map(lambda n: "Y" if re.search(INDOOR_WORDS, n) else "N")
    spot["무료"] = spot["입장료"].map(_is_free)
    spot["주차가능"] = spot["주차"].map(lambda t: _yes_no(t, r"불가|없음"))
    spot["반려동물가능"] = spot["반려동물_동반"].map(lambda t: _yes_no(t, r"불가"))
    spot["휠체어가능"] = spot["무장애_출입로"].map(lambda t: _yes_no(t, r"불가|어렵|어려움"))
    spot["유모차대여"] = spot["유아_유모차"].map(lambda t: _yes_no(t, r"불가|없음"))
    spot["시군구"] = spot["주소"].map(_sigungu)

    def intro_of(sid):
        doc = old_doc.get(sid)
        f = re.search(r"소개: (.*)", doc) if isinstance(doc, str) else None
        return f.group(1) if f else ""

    intro = {sid: intro_of(sid) for sid in spot["spot_id"]}
    tour = tour.drop_duplicates("spot_id").set_index("spot_id") if len(tour) else pd.DataFrame(
        columns=["tour_title", "tour_overview"])

    # 2-0. [고도화] 소개글 교체: 예전 소개글의 found_title 이 TourAPI(매핑 수정본) 제목과 다르고, 직접 보완한 곳이 아니면 교체
    replaced, swap_rows = {}, []
    if upgrade and intro_fix != "none" and len(tour):
        for r in spot.itertuples():
            if r.spot_id not in tour.index or str(r.method) == "직접 보완" or str(r.method) == "TourAPI 교체":
                continue
            t_title, t_ov = str(tour.at[r.spot_id, "tour_title"]), str(tour.at[r.spot_id, "tour_overview"])
            if len(t_ov) < 30 or only_letters(r.found_title) == only_letters(t_title):
                continue
            replaced[r.spot_id] = t_ov
            swap_rows.append({"spot_id": r.spot_id, "spot": r.spot, "region": r.region,
                              "예전_found_title": r.found_title, "TourAPI_제목": t_title,
                              "예전_소개글(앞 80자)": intro.get(r.spot_id, "")[:80], "새_소개글(앞 80자)": t_ov[:80],
                              "ML특성_반영": "예 (--intro-fix all)" if intro_fix == "all" else "아니오 (RAG·화면만)"})
        for sid, t in replaced.items():
            intro[sid] = t
    swaps = pd.DataFrame(swap_rows)

    # 2. 테마 태그 보완 ① 사진 30%↑ + 10장↑  ② 소개글 키워드  ③ [고도화] 본문(TourAPI 소개글) 검수
    group_pattern = {}
    for gname, rows in x["키워드사전"].groupby("그룹"):
        group_pattern[gname] = "|".join(", ".join(rows["소개글에서 찾는 단어"]).split(", "))
    gname_of = {g[0]: g[1] for g in GROUPS}
    themes, audit = [], []
    for i in spot.index:
        sid, name = spot.at[i, "spot_id"], spot.at[i, "spot"]
        before = _tags(spot.at[i, "theme_keywords"])
        tags, why = list(before), {}
        removed = []
        if sid in replaced and intro_fix == "rag":
            # 잘못된 소개글에서 생긴 태그는 새 소개글 기준으로 다시 계산 (ML 의 kw_* 는 그대로)
            d = detail_keywords(replaced[sid], name)
            new_groups = [gname_of[g] for g, _, ms in GROUPS if any(d[m] for m in ms)]
            removed = [t for t in tags if t not in new_groups]
            tags = [t for t in tags if t in new_groups] + [t for t in new_groups if t not in tags]
            for t in new_groups:
                if t not in before:
                    why[t] = "교체한 소개글"
        for col, tag in PHOTO_TAG.items():
            if tag not in tags and spot.at[i, "n_photos"] >= 10 and spot.at[i, col] >= 0.3:
                tags.append(tag)
                why[tag] = f"사진 {spot.at[i, col]:.0%}"
        if upgrade:   # [고도화] 보조 사진 기준: 테마 사진 5%↑ 이면서 3장↑ (예: 문경새재 단풍 59장 중 3장)
            for col, tag in PHOTO_TAG.items():
                share, n = spot.at[i, col], spot.at[i, "n_photos"]
                if col != "beach" and tag not in tags and share >= WEAK_PHOTO[0] and share * n >= WEAK_PHOTO[1]:
                    tags.append(tag)
                    why[tag] = f"사진 {share:.0%}·{share * n:.0f}장 (보조 기준)"
        for tag, pat in group_pattern.items():
            f = re.search(pat, intro[sid])
            if tag not in tags and f:
                tags.append(tag)
                why[tag] = f"소개글 '{f.group(0)}'"
        need_check = []
        if upgrade and sid in tour.index and sid not in replaced:
            body = str(tour.at[sid, "tour_overview"])
            for tag, pat in BODY_STRONG.items():
                f = re.search(pat, body)
                if tag not in tags and f:
                    tags.append(tag)
                    why[tag] = f"본문(TourAPI 소개) '{f.group(0)}'"
            for tag, pat in group_pattern.items():
                f = re.search(pat, body)
                if tag not in tags and tag not in BODY_AUTO_THEMES and f:
                    need_check.append(f"{tag}('{f.group(0)}')")
        if not tags and name in MANUAL_THEME:
            tags = _tags(MANUAL_THEME[name])
            why.update({t: "직접 지정" for t in tags})
        themes.append(", ".join(tags))
        if why or removed or need_check:
            audit.append({"spot_id": sid, "spot": name, "region": spot.at[i, "region"], "원래_태그": ", ".join(before),
                          "최종_태그": ", ".join(tags), "추가": ", ".join(why), "제거": ", ".join(removed),
                          "근거": " / ".join(f"{k}←{v}" for k, v in why.items()),
                          "검수필요(자동 추가 안 함)": ", ".join(need_check)})
    spot["테마"] = themes
    audit = pd.DataFrame(audit)
    # 지역별 테마 수 (보완 전 → 후) : 예) 경북 단풍
    reg_rows = []
    for reg, g in spot.groupby("region"):
        row = {"region": reg, "관광지수": len(g)}
        for th in THEME_EN:
            b = g["theme_keywords"].fillna("").str.contains(th, regex=False).sum()
            a_ = g["테마"].str.contains(th, regex=False).sum()
            row[th] = f"{b}→{a_}" if a_ != b else str(a_)
        reg_rows.append(row)
    region_theme = pd.DataFrame(reg_rows)

    # 3. ML 월별 표 뼈대 (점수는 4단계에서)
    p = x["predict"]
    month = p[["spot_id", "spot", "region", "month", "temp", "rain", "in_season"]].rename(
        columns={"month": "월", "temp": "평년기온", "rain": "평년강수량", "in_season": "제철점수"})
    spot["한적한달_ML"] = None
    spot["붐비는달_ML"] = None

    # 4. RAG 문서
    def mark_far(f):
        return f.group(1) + (" ※ 관측소가 멀어 참고용" if float(f.group(3)) > 30 else "")

    def make_doc(r):
        head = str(old_doc.get(r.spot_id, "")).split("\n이용 정보:")[0]
        if r.spot_id in replaced:
            head = re.sub(r"소개: .*", lambda _: f"소개: {replaced[r.spot_id]}", head)
            head += "\n(소개글 출처: TourAPI — 예전 소개글이 다른 장소를 설명해 교체)"
        if "테마 키워드:" in head:
            head = re.sub(r"테마 키워드:[^\n]*", lambda _: f"테마 키워드: {r.테마}", head)
        elif r.테마 and "\n" in head:
            head = head.replace("\n", f"\n테마 키워드: {r.테마}\n", 1)
        head = re.sub(r"(평년 날씨\((.+?) 관측소, ([\d.]+)km\))", mark_far, head)
        info = [("주소", r.주소), ("운영시간", r.운영시간), ("휴무일", r.휴무일), ("입장료", r.입장료), ("주차", r.주차),
                ("문의", r.문의처), ("홈페이지", r.홈페이지), ("체험", r.체험), ("장애인 주차", r.무장애_주차),
                ("휠체어 출입", r.무장애_출입로), ("장애인 화장실", r.무장애_화장실), ("휠체어 대여", r.무장애_휠체어대여),
                ("유모차", r.유아_유모차), ("수유실", r.유아_수유실), ("반려동물 동반", r.반려동물_동반),
                ("반려동물 가능 견종", r.반려동물_가능견종), ("반려동물 준비사항", r.반려동물_준비사항)]
        lines = [f"{t}: {v}" for t, v in info if isinstance(v, str) and v.strip()]
        if r.실내 == "Y":
            lines.append("실내 관광지: 비 오는 날에도 방문하기 좋음")
        near = ([f"주차장 {r.주변_주차장수}곳"] if r.주변_주차장수 > 0 else []) + \
               ([f"공중화장실 {r.주변_공중화장실수}곳"] if r.주변_공중화장실수 > 0 else [])
        if near:
            lines.append("주변 시설(근처, 관광지 자체 시설 아닐 수 있음): " + ", ".join(near))
        if pd.notna(r.검색_최고달):
            lines.append(f"검색 관심이 가장 높은 달: {int(r.검색_최고달)}월")
        if not lines:
            lines.append("이용 정보 없음 (방문 전 확인 필요)")
        return head + "\n이용 정보:\n" + "\n".join(lines)

    spot["document"] = [make_doc(r) for r in spot.itertuples()]
    META = ["spot_id", "spot", "region", "시군구", "테마", "제철달", "실내", "무료", "주차가능", "반려동물가능", "휠체어가능", "유모차대여"]
    rag = spot.rename(columns={"season_months": "제철달"})[META + ["document"]].fillna({"테마": "", "제철달": "", "시군구": ""})

    # 5. 머신러닝 추가 힌트 31칸 (숫자, 빈칸 없음, 미래 정보 제외)
    f = pd.DataFrame({"spot_id": spot["spot_id"], "lat": spot["lat"], "lon": spot["lon"], "n_photos": spot["n_photos"].fillna(0)})
    for ko, en in YN_EN.items():
        f[en] = (spot[ko] == "Y").astype(int)
    f["near_parking"], f["near_toilet"], f["near_festival"] = spot["주변_주차장수"], spot["주변_공중화장실수"], spot["주변_축제수"]
    f["cnctr_30d"] = spot["향후30일_평균집중률"].fillna(spot["향후30일_평균집중률"].mean())
    f["cnctr_estimated"] = (spot["집중률_추정여부"] == "추정").astype(int)
    cat = spot["분류코드"].fillna("").astype(str).str[:2]
    for code in ["NA", "HS", "VE", "EX", "LS", "SH"]:
        f["cat_" + code] = (cat == code).astype(int)
    for ko, en in THEME_EN.items():
        f["theme_" + en] = spot["테마"].str.contains(ko, regex=False).astype(int)
    tr = x["검색트렌드_월별"]
    search = tr[tr["year"] <= 2023].groupby(["spot_id", "month"], as_index=False)["검색비율"].mean() \
        .rename(columns={"검색비율": "search_month_avg"})            # 학습 기간(~2023) 평균만 → 누수 방지
    peak = search.loc[search.groupby("spot_id")["search_month_avg"].idxmax(), ["spot_id", "month"]]
    peak["search_peak_month"] = 1
    fest_rows = []
    for sid, s, e in zip(x["주변축제"]["spot_id"], x["주변축제"]["시작일"], x["주변축제"]["종료일"]):
        sm, em = pd.to_datetime(s, errors="coerce").month, pd.to_datetime(e, errors="coerce").month
        if pd.isna(sm) or pd.isna(em):
            continue
        sm, em = int(sm), int(em)
        ms = list(range(sm, em + 1)) if sm <= em else list(range(sm, 13)) + list(range(1, em + 1))
        fest_rows += [(sid, m) for m in ms]
    fest = pd.DataFrame(fest_rows, columns=["spot_id", "month"]).groupby(["spot_id", "month"]).size() \
        .reset_index(name="festival_in_month")

    def add_features(df):
        out = df.drop(columns=["검색비율"]) if "검색비율" in df.columns else df.copy()
        out = out.merge(f, on="spot_id", how="left").merge(search, on=["spot_id", "month"], how="left") \
                 .merge(peak, on=["spot_id", "month"], how="left").merge(fest, on=["spot_id", "month"], how="left")
        out["search_month_avg"] = out["search_month_avg"].fillna(out.groupby("month")["search_month_avg"].transform("mean"))
        out["search_peak_month"] = out["search_peak_month"].fillna(0).astype(int)
        out["festival_in_month"] = out["festival_in_month"].fillna(0).astype(int)
        assert len(out) == len(df)
        return out

    train, test, predict = add_features(x["train"]), add_features(x["test"]), add_features(x["predict"])
    new_cols = [c for c in train.columns if c not in x["train"].columns and c != "검색비율"]
    assert train[new_cols].isna().sum().sum() == 0 and predict[new_cols].isna().sum().sum() == 0

    # 6. 시트 정리
    sp = spot.rename(columns={"season_months": "제철달", "busy_months": "입장객많은달", "photo_months": "사진많은달",
                              "overview": "소개", "향후30일_평균집중률": "향후30일_집중률"})
    sp["대표사진"] = sp["대표사진"].replace("", np.nan).fillna(sp["photo_url"])
    if replaced:
        sp["소개"] = [replaced.get(s, t) for s, t in zip(sp["spot_id"], sp["소개"])]
    SPOT_COLS = ["spot_id", "spot", "region", "시군구", "lat", "lon", "content_id", "주소", "테마", "제철달", "입장객많은달",
                 "사진많은달", "한적한달_ML", "붐비는달_ML", "검색_최고달", "실내", "무료", "주차가능", "반려동물가능",
                 "휠체어가능", "유모차대여", "운영시간", "휴무일", "입장료", "주차", "문의처", "홈페이지", "대표사진",
                 "무장애_출입로", "무장애_화장실", "반려동물_동반", "반려동물_준비사항", "향후30일_집중률", "집중률_추정여부", "소개"]
    sp = sp[SPOT_COLS]
    end = pd.to_datetime(x["주변축제"]["종료일"], errors="coerce")
    fest_next = x["주변축제"][end >= pd.Timestamp(max(date.today(), SNAPSHOT_DAY))]
    desc = pd.concat([x["칸설명"], pd.DataFrame({"칸": ["추가칸목록 시트"], "뜻": ["머신러닝 추가 힌트 31칸"],
                                                "어디에 쓰나": ["X_COLS에 더해서 사용"]})])
    log(f"      필터 Y/N·테마·RAG 문서 {len(rag)}개 · 추가 힌트 {len(new_cols)}칸 · "
        f"소개글 교체 {len(swaps)}곳 · 태그 변경 {len(audit[audit['추가'] != ''] if len(audit) else [])}곳")
    sheets = {"train": train, "test": test, "predict": predict, "rag_문서": rag, "월별_추천": month, "관광지": sp,
              "집중률_일별": x["집중률_일별"], "날씨예보_일별": x["날씨예보_일별"], "예정축제": fest_next,
              "지역방문자_월별": x["지역방문자_월별"], "칸설명": desc, "추가칸목록": pd.DataFrame({"X_COLS_NEW": new_cols})}
    extra = {"소개글_교체": swaps, "태그_검수": audit, "지역별_테마수": region_theme, "_replaced": replaced}
    return sheets, extra


# ============================================================================
# [4단계 준비] ML·RAG 공통 상수  (ML_RAG_한번에.py 와 같음 + 고도화)
# ============================================================================
ID_COLS = ["spot_id", "spot", "region", "year", "month"]
TARGET_COLS = ["visitors", "score", "label"]

# 워드 2~3장 칼럼 사전
CORE = ["m_sin", "m_cos", "lat", "lon"]
CLIMATE = ["temp", "rain", "sun", "snow_days", "temp_gap", "temp_trend", "temp_rel",
           "rain_per_day", "sun_per_day", "hot_month", "cold_month", "heavy_rain"]
KW = ["kw_nature", "kw_culture", "kw_flower", "kw_winter", "kw_sea", "kw_activity", "kw_foliage", "kw_festival"]
THEME = ["theme_nature", "theme_culture", "theme_flower", "theme_winter", "theme_sea", "theme_activity",
         "theme_foliage", "theme_festival"]
PHOTO_TEXT = ["photo_share", "flower", "autumn", "snow", "beach", "text_month", "text_season", "in_season"]
assert X_COLS == ["m_sin", "m_cos"] + PHOTO_TEXT[:5] + KW + PHOTO_TEXT[5:] + CLIMATE    # 1단계 X_COLS(30칸)와 같은 순서
X_COLS_NEW = ["lat", "lon", "n_photos", "is_indoor", "is_free", "has_parking", "pet_ok", "wheelchair_ok",
              "stroller_ok", "near_parking", "near_toilet", "near_festival", "cnctr_30d", "cnctr_estimated",
              "cat_NA", "cat_HS", "cat_VE", "cat_EX", "cat_LS", "cat_SH"] + THEME + \
             ["search_month_avg", "search_peak_month", "festival_in_month"]              # 추가 31칸

FEATURE_SETS = {
    "x30_team": X_COLS,                                        # 팀 최종평가와 같은 30칸 (RandomForest_CV.py)
    "core": CORE,                                              # 기본: 월 주기 + 좌표 (시점 문제 없음)
    "profile_experimental": CORE + CLIMATE + KW,               # 평년 기후 + 기존 테마(kw_*)
    "profile_theme": CORE + CLIMATE + THEME,                   # kw_* 대신 theme_* (워드: 두 집합 성능 비교)
    "full_61": X_COLS + X_COLS_NEW,                            # 61개 전체 (누수 위험, 비교 실험만)
}
SERVE_SETS = ["x30_team", "core"]                              # 월별_추천에 점수를 내는 세트 (--serve 로 대표 선택)
TEAM_RF = dict(n_estimators=500, min_samples_leaf=3, max_features=1.0, max_depth=None, max_samples=None)  # 팀 RF_CV 최적값


# 워드 4장: 테마별 검색 확장 키워드
THEMES = {
    "역사·문화": ("kw_culture", "박물관 미술관 유적지 고궁 한옥 문화재 사찰 전시 역사 문화 궁 성곽 절"),
    "체험·먹거리": ("kw_activity", "전통시장 시장 먹거리 맛집 체험학습 체험 공방 레저 케이블카 자전거"),
    "산·숲·계곡": ("kw_nature", "산 산책 등산 숲길 숲 계곡 수목원 둘레길 동굴 자연 힐링 트레킹 정원"),
    "바다·해변": ("kw_sea", "바다 해변 오션뷰 해수욕장 섬 물놀이 일출 일몰 드라이브 해안 노을 바닷가"),
    "꽃구경": ("kw_flower", "꽃 꽃구경 벚꽃 유채꽃 매화 수국 연꽃 코스모스 동백꽃 튤립 핑크뮬리"),
    "축제·야경": ("kw_festival", "축제 야경 빛축제 전망대 불꽃축제 지역축제 야간 산책 밤 조명 데이트"),
    "단풍": ("kw_foliage", "단풍 단풍놀이 은행나무 가을 산책 가을 풍경 억새"),
    "겨울 여행": ("kw_winter", "겨울 눈꽃 설경 눈놀이 온천 스키 얼음축제 눈썰매"),
}
REGION_ALIAS = {"제주도": "제주", "강원도": "강원", "경기도": "경기", "경상북도": "경북", "경상남도": "경남",
                "전라북도": "전북", "전라남도": "전남", "충청북도": "충북", "충청남도": "충남",
                "서울시": "서울", "부산시": "부산", "광주시": "광주", "대구시": "대구", "대전시": "대전",
                "인천시": "인천", "울산시": "울산", "세종시": "세종"}
SEASON = {"봄": [3, 4, 5], "여름": [6, 7, 8], "가을": [9, 10, 11], "겨울": [12, 1, 2]}
FACILITY = {  # 질문 표현 → (rag 메타 칼럼, 정규식)
    "실내": ("실내", r"실내|비\s?(가|오|올|와)|우천|장마|추운 날|더운 날"),
    "무료": ("무료", r"무료|공짜|돈이?\s?(적게|안)|저렴|저비용"),
    "주차가능": ("주차가능", r"주차|차\s?(타고|끌고|로)|자가용|드라이브"),
    "반려동물가능": ("반려동물가능", r"반려|강아지|애견|댕댕|멍멍|고양이|펫"),
    "휠체어가능": ("휠체어가능", r"휠체어|장애인|거동|무장애|부모님|어르신|노약자"),
    "유모차대여": ("유모차대여", r"유모차|아기|영유아|아이|어린이|키즈"),
}
FAC_COLS = list(FACILITY)
FAC_EN = {"실내": "is_indoor", "무료": "is_free", "주차가능": "has_parking", "반려동물가능": "pet_ok",
          "휠체어가능": "wheelchair_ok", "유모차대여": "stroller_ok"}

# 워드 5장: 자연어 검색 문장 예시 (RAG 평가용)
EXAMPLE_QUERIES = [
    "4월에 꽃구경하기 좋은 곳",
    "제주도에서 바다를 보고 싶어",
    "비 오는 날 갈 만한 곳",
    "강아지와 함께 갈 곳",
    "사람이 적고 조용한 관광지",
    "부모님과 갈 만한 관광지",
    "돈이 적게 드는 여행",
    "이번 주 축제가 있는 곳",
    "사진 찍기 좋은 관광지",
    "아이와 함께하는 실내 여행",
    "10월에 경북에서 한적한 역사 여행지",
    "서울 야경 명소 추천해줘",
]


# [고도화] 동의어 → 표준 검색어 (질문 해석 전에 덧붙임)
SYNONYMS = [
    (r"트래킹|트레킹|하이킹|산행|등반", "등산 산"), (r"오션뷰|바닷가|해안가|물멍|파도", "바다 해변"),
    (r"고궁|궁궐|옛 ?궁|왕궁", "고궁 역사 문화"), (r"꽃놀이|꽃 ?나들이|벚꽃 ?엔딩|봄꽃", "꽃구경 꽃"),
    (r"불빛|야경 ?투어|밤 ?산책|밤에", "야경 야간"), (r"먹방|맛집 ?투어|길거리 ?음식|노포", "먹거리 시장"),
    (r"눈 ?구경|눈 ?쌓인|하얀 ?겨울", "설경 겨울"), (r"숲멍|피톤치드|힐링 ?숲|산림욕", "숲 숲길"),
    (r"단풍 ?구경|단풍 ?놀이|가을 ?빛|울긋불긋", "단풍 가을"), (r"애기|아기랑|꼬마|유아", "아이"),
    (r"댕댕이|멍뭉이|반려견|애완견", "강아지 반려"), (r"할머니|할아버지|노부모|어르신", "부모님"),
    (r"공짜|입장료 ?없는|입장 ?무료", "무료"), (r"소나기|폭우|우중|빗속", "비 오는"),
    (r"인생 ?샷|포토 ?존|사진 ?맛집|인스타", "사진"), (r"북적이지 ?않|붐비지 ?않|조용히|여유롭게|덜 ?붐", "한적"),
]
# 이름·본문에 꼭 있어야 하는 시설 단어 (없으면 '추천 실패' 안내)
MUST_WORDS = ["스키장", "온천", "해수욕장", "케이블카", "레일바이크", "동물원", "수목원", "박물관", "미술관", "전망대",
              "동굴", "템플스테이", "루지", "서핑", "캠핑장", "워터파크", "놀이공원", "아쿠아리움", "출렁다리", "고인돌"]
OUT_OF_SCOPE = r"해외|일본|도쿄|오사카|후쿠오카|파리|뉴욕|중국|베이징|상하이|태국|방콕|유럽|미국|하와이|괌|베트남|다낭|싱가포르|대만|타이베이|북한|평양"
# 근거 확인용 테마 단어 (본문에서 '사진 특징' 줄은 빼고 검사)
THEME_EVIDENCE = {
    "역사·문화": r"박물관|미술관|유적|사찰|고궁|궁궐|문화재|서원|한옥|성곽|산성|읍성|왕릉|유네스코|사적|역사",
    "체험·먹거리": r"시장|먹거리|맛집|체험|공방|케이블카|레일바이크|루지|테마파크|목장",
    "산·숲·계곡": r"산책|등산|숲|계곡|수목원|둘레길|동굴|휴양림|정원|탐방로|봉우리",
    "바다·해변": r"바다|해변|해수욕장|해안|섬|일출|일몰|등대|갯벌|포구",
    "꽃구경": r"꽃|벚꽃|유채|매화|수국|연꽃|코스모스|동백|튤립|철쭉|진달래",
    "축제·야경": r"축제|야경|조명|야간|불빛|빛축제|전망대",
    "단풍": r"단풍|은행나무|가을",
    "겨울 여행": r"겨울|눈꽃|설경|눈썰매|스키|온천|얼음",
}


# ============================================================================
# [4단계] 머신러닝 — 데이터 정리·학습·평가  (ML_RAG_한번에.py + DT/RF 동일 검증 재비교)
# ============================================================================
def yn_to_tri(s):
    """'Y'→1, 'N'→0, 빈칸→-1(미확인)"""
    return s.map({"Y": 1, "N": 0}).fillna(-1).astype(int)


def prepare(sheets):
    train, test, predict = sheets["train"].copy(), sheets["test"].copy(), sheets["predict"].copy()

    # (1) 관광지-연도별 관측 개월 수 → 12개월 완전 연도만 기본 학습/평가 (방문객 추정 안 함)
    for df in (train, test):
        df["observed_months"] = df.groupby(["spot_id", "year"])["month"].transform("count")
        df["complete_year"] = (df["observed_months"] == 12).astype(int)
    missing_years = pd.concat([train, test]).query("complete_year == 0")[["spot_id", "spot", "year", "observed_months"]] \
        .drop_duplicates().sort_values(["spot_id", "year"])

    # (2) 시설 정보 3단계(1/0/-1) + known 플래그  — 관광지 시트의 Y/N/빈칸 기준
    spots = sheets["관광지"].copy()
    fac = pd.DataFrame({"spot_id": spots["spot_id"]})
    for ko, en in FAC_EN.items():
        fac[en] = yn_to_tri(spots[ko])
    known_names = {"is_indoor": "indoor_known", "is_free": "free_known", "has_parking": "parking_known",
                   "pet_ok": "pet_known", "wheelchair_ok": "wheelchair_known", "stroller_ok": "stroller_known"}
    for en, kn in known_names.items():
        fac[kn] = (fac[en] >= 0).astype(int)

    # (3) 검색 최고월: predict 의 월평균 상대 검색량 최대 월 = 1 (동률이면 모두 1, 대표 월은 가장 이른 월)
    mx = predict.groupby("spot_id")["search_month_avg"].transform("max")
    predict["search_peak_month_original"] = predict["search_peak_month"]
    predict["search_peak_month"] = np.isclose(predict["search_month_avg"], mx).astype(int)
    peak = predict[predict["search_peak_month"] == 1].groupby("spot_id")["month"] \
        .agg(lambda m: (min(m), ", ".join(f"{x}월" for x in sorted(m)))).apply(pd.Series)
    peak.columns = ["검색_최고달", "검색_최고달_동률"]

    # (4) 사진 표본 충분도
    nph = predict.groupby("spot_id")["n_photos"].first()
    suff = pd.cut(nph, [-1, 9, 29, 10 ** 9], labels=["적음(0~9)", "중간(10~29)", "상대적으로 많음(30+)"]).astype(str)

    return dict(train=train, test=test, predict=predict, fac=fac, peak=peak, photo_suff=suff,
                missing_years=missing_years)


def feature_manifest():
    rows = []
    for c in ID_COLS:
        rows.append((c, "identifier", "연결/분할용; X 제외"))
    for c in TARGET_COLS:
        rows.append((c, "target_source" if c == "visitors" else "target",
                     "실제 방문객; 입력 금지" if c == "visitors" else "정답 전용"))
    seen = {r[0] for r in rows}
    for c in CORE:
        rows.append((c, "core", "월 주기 또는 지리 좌표(고정 가정); 서비스 기본 모델"))
    for c in CLIMATE + KW:
        rows.append((c, "profile_experimental", "평년 기후·테마 스냅샷; 과거 시점 미검증, 실험+참고 점수"))
    for c in THEME:
        rows.append((c, "profile_theme", "kw_* 와 96~99.7% 중복; kw 대체 비교 실험"))
    seen |= set(CORE + CLIMATE + KW + THEME)
    for c in X_COLS + X_COLS_NEW:
        if c not in seen:
            rows.append((c, "full_61_only", "현재 시점 스냅샷(집중률·검색·시설·사진); 누수 위험 → 비교 실험만"))
            seen.add(c)
    return pd.DataFrame(rows, columns=["column", "role", "reason"])


# ============================================================================
# 2. 머신러닝
# ============================================================================
def make_models(fast):
    n = 150 if fast else 300
    rf = {**TEAM_RF, "n_estimators": 150 if fast else TEAM_RF["n_estimators"]}
    models = {
        "DecisionTree": (                                       # 팀 DecisionTree CV 최적값 (깊이 제한 없음)
            lambda: DecisionTreeRegressor(random_state=SEED),
            lambda: DecisionTreeClassifier(min_samples_leaf=20, class_weight="balanced", random_state=SEED)),
        "RandomForest": (                                       # 팀 RandomForest_CV 최적값
            lambda: RandomForestRegressor(**rf, n_jobs=-1, random_state=SEED),
            lambda: RandomForestClassifier(n_estimators=n, min_samples_leaf=3, n_jobs=-1, random_state=SEED,
                                           class_weight="balanced")),
        "HistGradientBoosting": (
            lambda: HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=SEED),
            lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=SEED,
                                                   class_weight="balanced")),
    }
    if HAS_XGB:
        models["XGBoost"] = (
            lambda: XGBRegressor(n_estimators=400, max_depth=5, learning_rate=0.05, subsample=0.8,
                                 colsample_bytree=0.8, random_state=SEED, n_jobs=-1),
            lambda: XGBClassifier(n_estimators=400, max_depth=5, learning_rate=0.05, subsample=0.8,
                                  colsample_bytree=0.8, random_state=SEED, n_jobs=-1, eval_metric="logloss"))
    return models


def reg_scores(y, p):
    return dict(MAE=mean_absolute_error(y, p), RMSE=mean_squared_error(y, p) ** 0.5, R2=r2_score(y, p),
                F1_70점=f1_score(np.asarray(y) >= LABEL_CUT, np.asarray(p) >= LABEL_CUT))


def run_ml(d, fast=False, serve_main="x30_team"):
    log("\n[4단계] 머신러닝 학습·평가")
    train = d["train"].query("complete_year == 1")
    test = d["test"].query("complete_year == 1")
    full = pd.concat([train, test], ignore_index=True)
    log(f"      적격 학습 {len(train):,}행 / 적격 평가 {len(test):,}행 (12개월 완전 연도)")
    models = make_models(fast)
    sets = {k: v for k, v in FEATURE_SETS.items() if not fast or k in SERVE_SETS}
    if fast:
        models = {k: v for k, v in models.items() if k in ("RandomForest", "DecisionTree")}
    metrics, importances, test_pred = [], [], test[["spot_id", "spot", "region", "year", "month", "score", "label"]].copy()

    # 기준선: 학습 평균
    base = np.full(len(test), train["score"].mean())
    metrics.append(dict(feature_set="-", model="train_mean_baseline", split="time_holdout",
                        n_features=0, train_rows=len(train), test_rows=len(test), **reg_scores(test["score"], base)))

    for set_name, cols in sets.items():
        for m_name, (make_reg, make_cls) in models.items():
            # (a) 시간 분할: 2021~2023 학습 → 2024~2025 평가
            reg = make_reg().fit(train[cols], train["score"])
            p = np.clip(reg.predict(test[cols]), 0, 100)
            cls = make_cls().fit(train[cols], train["label"])
            prob = cls.predict_proba(test[cols])[:, 1]
            pred = (prob >= 0.5).astype(int)
            row = dict(feature_set=set_name, model=m_name, split="time_holdout", n_features=len(cols),
                       train_rows=len(train), test_rows=len(test), **reg_scores(test["score"], p),
                       accuracy=accuracy_score(test["label"], pred), F1=f1_score(test["label"], pred),
                       AUC=roc_auc_score(test["label"], prob))
            metrics.append(row)
            test_pred[f"{set_name}|{m_name}"] = p.round(2)
            log(f"      {set_name:21s} {m_name:20s} MAE {row['MAE']:5.2f}  R² {row['R2']:.3f}  "
                f"F1 {row['F1']:.3f}  AUC {row['AUC']:.3f}")
            if m_name == "RandomForest":
                for c, v in zip(cols, reg.feature_importances_):
                    importances.append(dict(feature_set=set_name, feature=c, importance=round(v, 4)))

            # (b) 관광지 그룹 K-Fold: 학습에 없던 관광지에도 통하는지 (워드 8장 일반화 검증)
            if not fast:
                gkf = GroupKFold(n_splits=3)
                for k, (tr_i, va_i) in enumerate(gkf.split(full, groups=full["spot_id"]), 1):
                    r = make_reg().fit(full.iloc[tr_i][cols], full.iloc[tr_i]["score"])
                    pv = np.clip(r.predict(full.iloc[va_i][cols]), 0, 100)
                    metrics.append(dict(feature_set=set_name, model=m_name, split=f"spot_group_fold_{k}",
                                        n_features=len(cols), train_rows=len(tr_i), test_rows=len(va_i),
                                        **reg_scores(full.iloc[va_i]["score"], pv)))

    met = pd.DataFrame(metrics)
    # 요약: 세트×모델별 시간분할 + 그룹폴드 평균
    th = met[met.split == "time_holdout"].set_index(["feature_set", "model"])
    gf = met[met.split.str.startswith("spot_group")].groupby(["feature_set", "model"])[["MAE", "R2"]].mean() \
        .rename(columns={"MAE": "group_MAE", "R2": "group_R2"})
    summary = th[["n_features", "MAE", "RMSE", "R2", "accuracy", "F1", "AUC"]].join(gf).reset_index()
    summary["비고"] = summary["feature_set"].map({
        "x30_team": "팀 30칸(최종평가 기준)", "core": "월·좌표만(시점 안전)", "profile_experimental": "실험(평년·테마)",
        "profile_theme": "kw→theme 비교", "full_61": "누수 위험, 참고만", "-": "기준선"})
    summary = summary.sort_values(["MAE"]).reset_index(drop=True)
    for c in ["MAE", "RMSE", "R2", "accuracy", "F1", "AUC", "group_MAE", "group_R2"]:
        if c in summary:
            summary[c] = summary[c].round(4)
    met = met.round(4)

    # (c) 서비스 모델 → 297곳 × 12개월 예측
    #     x30_team : 팀 대표 설정(RandomForest, TEAM_RF)을 train+test 전체로 재학습 (팀 결과와 같은 방식, 더 많은 데이터)
    #     core 등  : 세트 안에서 연도 분할 MAE 가 가장 낮은 모델
    pr = d["predict"]
    allrows = pd.concat([d["train"], d["test"]], ignore_index=True)
    serve = {}
    for set_name in [s_ for s_ in SERVE_SETS if s_ in sets]:
        cols = FEATURE_SETS[set_name]
        if set_name == "x30_team":
            m_name, data = "RandomForest", allrows
        else:
            m_name, data = summary[summary.feature_set == set_name].sort_values("MAE").iloc[0]["model"], full
        make_reg, make_cls = models[m_name]
        reg = make_reg().fit(data[cols], data["score"])
        cls = make_cls().fit(data[cols], data["label"])
        serve[set_name] = dict(model=m_name, score=np.clip(reg.predict(pr[cols]), 0, 100).round(2),
                               prob=cls.predict_proba(pr[cols])[:, 1].round(4), rows=len(data))
        log(f"      서비스 재학습 [{set_name}] → {m_name} ({len(data):,}행)")
    if serve_main not in serve:
        serve_main = next(iter(serve))
    log(f"      대표 점수(예상붐빔점수) = {serve_main} / {serve[serve_main]['model']}")
    return dict(metrics=met, summary=summary, importance=pd.DataFrame(importances), test_pred=test_pred,
                serve=serve, serve_main=serve_main, train_ids=set(train.spot_id),
                recompare=team_recompare(d, fast))


def team_recompare(d, fast=False):
    """[고도화] 의사결정나무 vs 랜덤포레스트를 '같은 검증 방식'으로 재비교 (팀 30칸, 팀 최적 설정)
    - 연도 분할 : 2021~2023 학습 → 2024~2025 평가 (팀 최종평가 방식, 전체 행)
    - 무작위 KFold : 같은 관광지·같은 해가 학습/평가에 섞임 → 성적이 부풀려짐 (예전 DecisionTree CV 방식)
    - 관광지 그룹 KFold : 평가 관광지를 학습에서 완전히 뺌 → 처음 보는 관광지 성능 (151곳 일반화)"""
    log("      DT·RF 같은 검증 방식 재비교 (팀 30칸)")
    tr, te = d["train"], d["test"]
    allrows = pd.concat([tr, te], ignore_index=True)
    rf = {**TEAM_RF, "n_estimators": 150 if fast else TEAM_RF["n_estimators"]}
    models = {"DecisionTree(팀 CV 최적)": lambda: DecisionTreeRegressor(random_state=SEED),
              "RandomForest(팀 CV 최적)": lambda: RandomForestRegressor(**rf, n_jobs=-1, random_state=SEED),
              "학습평균(기준선)": None}
    rows = []

    def add(name, split, y, p, ntr):
        rows.append(dict(모델=name, 검증방식=split, 학습행=ntr, 평가행=len(y), **reg_scores(y, p)))

    for name, mk in models.items():
        p = np.full(len(te), tr["score"].mean()) if mk is None else mk().fit(tr[X_COLS], tr["score"]).predict(te[X_COLS])
        add(name, "① 연도 분할(21~23→24~25)", te["score"], p, len(tr))
        if fast:
            continue
        for split_name, splitter, groups in [("② 무작위 KFold(5)", KFold(5, shuffle=True, random_state=SEED), None),
                                             ("③ 관광지 그룹 KFold(5)", GroupKFold(5), allrows["spot_id"])]:
            ys, ps = [], []
            for a, b in splitter.split(allrows, groups=groups):
                A, B = allrows.iloc[a], allrows.iloc[b]
                ps.append(np.full(len(B), A["score"].mean()) if mk is None else mk().fit(A[X_COLS], A["score"]).predict(B[X_COLS]))
                ys.append(B["score"].values)
            add(name, split_name, np.concatenate(ys), np.concatenate(ps), len(allrows))
    out = pd.DataFrame(rows).round(3)
    out["해석"] = out["검증방식"].map({
        "① 연도 분할(21~23→24~25)": "팀 최종평가와 같은 방식 (test 관광지는 모두 train 에도 있음)",
        "② 무작위 KFold(5)": "같은 관광지·연도가 섞여 낙관적 — 모델 선택 근거로 쓰지 않기",
        "③ 관광지 그룹 KFold(5)": "학습에 없던 관광지 성능 — 151곳 예측의 신뢰도에 가까움"})
    return out


def months_txt(ms):
    return ", ".join(f"{int(m)}월" for m in ms)


def build_monthly(d, ml, sheets):
    pr = d["predict"]
    old = sheets["월별_추천"][["spot_id", "월", "평년기온", "평년강수량", "제철점수"]]
    mon = pr[["spot_id", "spot", "region", "month"]].rename(columns={"month": "월"}).merge(old, on=["spot_id", "월"], how="left")
    mon["search_month_avg"] = pr["search_month_avg"].round(2).values
    mon["search_peak_month"] = pr["search_peak_month"].values
    mon["festival_in_month"] = pr["festival_in_month"].values
    mon["photo_share"] = pr["photo_share"].values
    mon["photo_data_sufficiency"] = mon["spot_id"].map(d["photo_suff"])
    main = ml["serve"][ml["serve_main"]]
    mon["예상붐빔점수"] = main["score"]                         # 대표 모델 (--serve)
    mon["인기달_확률"] = main["prob"]                           # label(70점↑) 분류 확률
    for k, v in ml["serve"].items():                            # 다른 세트 점수는 비교용으로
        if k != ml["serve_main"]:
            mon[f"{k}_score"] = v["score"]
    mon["한적한순위"] = mon.groupby("spot_id")["예상붐빔점수"].rank(method="first").astype(int)  # 1=가장 한적
    mon["ML_학습포함"] = mon["spot_id"].isin(ml["train_ids"]).astype(int)
    return mon


def build_spots(d, mon, sheets):
    sp = sheets["관광지"].copy()
    g = mon.sort_values(["spot_id", "예상붐빔점수"])
    quiet = g.groupby("spot_id")["월"].apply(lambda s: months_txt(s.iloc[:3]))
    busy = g.groupby("spot_id")["월"].apply(lambda s: months_txt(s.iloc[::-1][:3]))
    sp["한적한달_ML_원본"], sp["붐비는달_ML_원본"] = sp["한적한달_ML"], sp["붐비는달_ML"]
    sp["한적한달_ML"] = sp["spot_id"].map(quiet)
    sp["붐비는달_ML"] = sp["spot_id"].map(busy)
    sp["검색_최고달_원본"] = sp["검색_최고달"]
    sp = sp.drop(columns=["검색_최고달"]).merge(d["peak"], left_on="spot_id", right_index=True, how="left")
    sp = sp.merge(d["fac"], on="spot_id", how="left")
    sp["photo_data_sufficiency"] = sp["spot_id"].map(d["photo_suff"])
    sp["ML_점수설명"] = "관광지별 상대 방문수요 예측; 관광지 간 절대 혼잡도 비교 금지"
    return sp


# ============================================================================
# 3. RAG — 문서 준비 · 하이브리드 검색 · 재정렬
# ============================================================================
def build_rag_docs(sheets, spots, mon):
    rag = sheets["rag_문서"].copy()
    sp = spots.set_index("spot_id")
    rag = rag.merge(spots[["spot_id"] + list(FAC_EN.values()) +
                          ["indoor_known", "free_known", "parking_known", "pet_known", "wheelchair_known",
                           "stroller_known", "검색_최고달", "한적한달_ML", "붐비는달_ML", "lat", "lon", "향후30일_집중률",
                           "집중률_추정여부", "입장료", "photo_data_sufficiency"]], on="spot_id", how="left")
    # 테마 기반 검색 확장어 (워드 4장; 장소별 보장 아님)
    rag["검색_확장어"] = rag["테마"].fillna("").apply(
        lambda t: " ".join(THEMES[x.strip()][1] for x in t.split(",") if x.strip() in THEMES))

    def refresh(row):
        doc = re.sub(r"\n?\[검증된 구조화 메타데이터\].*$", "", str(row["document"]), flags=re.S)  # 재실행 시 중복 방지
        doc = re.sub(r"\n?방문 시기 참고\(ML.*$", "", doc, flags=re.S).rstrip()
        doc = re.sub(r"\n?검색 관심이 가장 높은 달:.*$", "", doc, flags=re.M).rstrip()
        meta =" / ".join(f"{k}: " + {1: "가능", 0: "불가능", -1: "정보 미확인"}[int(row[FAC_EN[k]])] for k in FAC_COLS)
        return (doc + "\n[검증된 구조화 메타데이터]\n" + meta +
                f"\n검색 관심이 가장 높은 달: {int(row['검색_최고달'])}월"
                f"\n방문 시기 참고(ML 예측, 실제 혼잡도 아님): 한적한 달 {row['한적한달_ML']} / 붐비는 달 {row['붐비는달_ML']}"
                f"\n검색 확장어(테마 기반 후보): {row['검색_확장어']}")
    rag["document"] = rag.apply(refresh, axis=1)
    return rag

def tokenize(text):
    """한국어 형태소기 없이: 공백 단어 + 2글자 n-gram (조사 붙은 단어도 매칭되도록)"""
    words = re.findall(r"[가-힣]+|[a-zA-Z]+|\d+", str(text).lower())
    toks = []
    for w in words:
        toks.append(w)
        if re.match(r"[가-힣]", w) and len(w) > 2:
            toks += [w[i:i + 2] for i in range(len(w) - 1)]
    return toks



# ============================================================================
# [5단계] RAG — 청크 색인 · 조건 필터 · 하이브리드 검색 · ML 결합 재정렬 · 근거 기반 답변
#   검색 흐름 (고도화 문서 3장):
#     질문 조건 추출 → 지역·테마 필수 필터 → 의미/키워드 검색(청크) → 후보 20개
#     → 월별 ML 점수 결합(정규화, 한적 선호는 방향 반전) → 관광지 단위 중복 제거·재정렬 → 근거 기반 답변
#   stage 0~4 는 60문항 단계별 비교용:
#     0 기존(의미검색 Top-5 청크) / 1 +조건 필터 / 2 +Hybrid / 3 +재정렬 / 4 +ML 연동(=서비스)
# ============================================================================
STAGES = {0: "0_기존(의미검색 Top-5청크)", 1: "1_+조건필터", 2: "2_+Hybrid", 3: "3_+재정렬", 4: "4_+ML연동(최종)"}
W = dict(text=0.55, theme=0.15, season=0.15, festival=0.25, rain_indoor=0.15, photo=0.10,     # 초기 실험값
         quiet_ml=0.35, quiet_cnctr=0.05, popular_ml=0.20, default_ml=0.05)                   # (60문항으로 조정)


def chunk_text(text, size=512, overlap=50):
    """문서를 size 글자 조각으로 (줄 단위로 끊고, 조각 사이 overlap 글자 겹침). size<=0 이면 문서 통째로"""
    text = str(text)
    if size <= 0 or len(text) <= size:
        return [text]
    out, cur = [], ""
    for line in text.split("\n"):
        while len(line) > size:                               # 아주 긴 줄(소개글)은 잘라서
            if cur:
                out.append(cur)
                cur = cur[-overlap:]
            take = size - len(cur)
            out.append(cur + line[:take])
            cur, line = (cur + line[:take])[-overlap:], line[take:]
        if len(cur) + len(line) + 1 > size and cur:
            out.append(cur)
            cur = cur[-overlap:]
        cur = (cur + "\n" + line) if cur else line
    if cur.strip():
        out.append(cur)
    return [c for c in out if c.strip()]


class BM25Sparse:
    """BM25 (희소 행렬로 계산 → 청크 1천여 개도 빠름). 토큰: 공백 단어 + 한글 2글자 n-gram"""

    def __init__(self, texts, k1=1.5, b=0.75):
        from sklearn.feature_extraction.text import CountVectorizer
        self.cv = CountVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None)
        X = self.cv.fit_transform(texts).tocsr().astype(float)
        n = X.shape[0]
        dl = np.asarray(X.sum(axis=1)).ravel()
        df = np.bincount(X.indices, minlength=X.shape[1])
        idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        rows = np.repeat(np.arange(n), np.diff(X.indptr))
        tf = X.data
        X.data = idf[X.indices] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl[rows] / dl.mean()))
        self.W = X.tocsc()
        self.vocab = self.cv.vocabulary_

    def scores(self, query):
        cnt = Counter(t for t in tokenize(query) if t in self.vocab)
        if not cnt:
            return np.zeros(self.W.shape[0])
        idx = [self.vocab[t] for t in cnt]
        return np.asarray(self.W[:, idx] @ np.array(list(cnt.values()), dtype=float)).ravel()


def _norm(a):
    a = np.asarray(a, dtype=float)
    return (a - a.min()) / (a.max() - a.min()) if a.max() > a.min() else np.zeros_like(a)


def body_of(doc):
    """근거 검사용 본문: '사진 특징'·'평년 날씨'·'검색 확장어' 줄 제외 (사진 5% 같은 숫자 언급이 근거로 잡히지 않게)"""
    return "\n".join(l for l in str(doc).split("\n")
                     if not re.match(r"(사진 특징|평년 날씨|검색 확장어|사진이 많이 찍힌 달)", l))


class TourRAG:
    def __init__(self, rag, mon, sheets, embed_fn=None, chunk=512, overlap=50):
        self.rag = rag.reset_index(drop=True)
        self.mon = mon.set_index(["spot_id", "월"])
        self.mon_rank = mon.set_index(["spot_id", "월"])["한적한순위"] if "한적한순위" in mon else None
        self.regions = sorted(self.rag["region"].dropna().unique(), key=len, reverse=True)
        self.sigungu = sorted({s for s in self.rag["시군구"].dropna().unique() if len(str(s)) >= 2}, key=len, reverse=True)
        self.fest = sheets.get("예정축제", pd.DataFrame())
        self.wx = sheets.get("날씨예보_일별", pd.DataFrame())
        self.today = SNAPSHOT_DAY
        self.chunk = chunk
        self.body = self.rag["document"].map(body_of)
        head = (self.rag["spot"] + " " + self.rag["region"] + " " + self.rag["시군구"].fillna("") + " " +
                self.rag["테마"].fillna("") + " " + self.rag["검색_확장어"].fillna(""))
        # 문서 단위 색인 (Hybrid 보조)
        doc_text = head + "\n" + self.rag["document"]
        self.bm25_doc = BM25Sparse(doc_text.tolist())
        # 청크 단위 색인 (FAISS 와 같은 단위). 청크마다 관광지 이름·지역을 앞에 붙임
        ch, owner = [], []
        for i, (h, d) in enumerate(zip(head, self.rag["document"])):
            for c in chunk_text(d, chunk, overlap):
                ch.append(f"{h}\n{c}")
                owner.append(i)
        self.chunks, self.owner = ch, np.array(owner)
        self.starts = np.r_[0, np.flatnonzero(np.diff(self.owner)) + 1]
        self.bm25_ch = BM25Sparse(ch)
        self.tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, sublinear_tf=True)
        self.mat_ch = self.tfidf.fit_transform(ch)
        self.embed_fn = embed_fn
        self.emb_ch = None
        if embed_fn is not None:
            log(f"      OpenAI 임베딩 생성 중 ({len(ch)}개 청크)...")
            self.emb_ch = np.vstack([embed_fn(ch[i:i + 100]) for i in range(0, len(ch), 100)])

    # ---------- 질문 해석 ----------
    def parse(self, q):
        q0 = q
        for pat, add in SYNONYMS:                                 # 동의어 → 표준어 덧붙임
            if re.search(pat, q):
                q = q + " " + add
        region = next((r for r in self.regions if r in q), None) or \
            next((v for k, v in REGION_ALIAS.items() if k in q), None)
        sigungu = next((s for s in self.sigungu if (s in q or (len(s) >= 3 and s[:-1] in q and s[:-1] not in self.regions))
                        and s not in self.regions), None)            # '제주' 는 제주도 전체(제주시 아님)
        months = [int(m) for m in re.findall(r"(\d{1,2})\s*월", q) if 1 <= int(m) <= 12]
        months += [m for s, ms in SEASON.items() if s in q for m in ms]
        this_week = bool(re.search(r"이번\s?주|주말|오늘|내일|이번\s?달|요즘|지금", q))
        quiet = bool(re.search(r"한적|조용|덜\s?붐비|사람\s?(이\s?)?적|여유|붐비지", q))
        if (this_week or quiet) and not months:                  # 월 언급 없이 '한적/이번 주' → 기준일의 달
            months = [self.today.month]
        themes = []
        for th, (_, words) in THEMES.items():
            if any(re.search(re.escape(w), q) for w in words.split() if len(w) >= 2) or \
               (th == "바다·해변" and re.search(r"바다", q)) or (th == "산·숲·계곡" and re.search(r"(^|\s)산(\s|에|으|$)", q)):
                themes.append(th)
        flags = [k for k, (_, pat) in FACILITY.items() if re.search(pat, q)]
        must = [w for w in MUST_WORDS if w in q0 or (w == "스키장" and "스키" in q0)]
        return dict(지역=region, 시군구=sigungu, 월=sorted(set(months)), 테마=themes, 조건=flags, 한적=quiet,
                    인기=bool(re.search(r"인기|핫플|유명|사람\s?많|활기", q)), 축제=bool(re.search(r"축제|행사", q)),
                    비=bool(re.search(r"비\s?(가|오|올|와)|우천|장마", q)), 사진=bool(re.search(r"사진|인생샷|포토|인스타", q)),
                    이번주=this_week, 필수단어=must, 범위밖=bool(re.search(OUT_OF_SCOPE, q0)), _q=q)

    # ---------- 점수 ----------
    def _per_spot_max(self, chunk_scores):
        return np.maximum.reduceat(chunk_scores, self.starts)

    def _dense_chunks(self, text):
        if self.emb_ch is not None:
            return self.emb_ch @ self.embed_fn([text])[0]
        return (self.mat_ch @ self.tfidf.transform([text]).T).toarray().ravel()

    def _core_query(self, q):
        core = q
        for _, pat in FACILITY.values():                         # 시설 조건어는 필터가 담당
            core = re.sub(pat, " ", core)
        core = re.sub(r"추천|해\s?줘|알려\s?줘|곳|관광지|여행지?|갈\s?만한|좋은|가고\s?싶어|가볼\s?만한|가볼", " ", core).strip()
        return core or q

    def _hybrid(self, text):
        s_ch = 0.5 * _norm(self.bm25_ch.scores(text)) + 0.5 * _norm(self._dense_chunks(text))
        return 0.7 * _norm(self._per_spot_max(s_ch)) + 0.3 * _norm(self.bm25_doc.scores(text))

    def text_scores(self, cond, stage):
        q = cond["_q"]
        if stage <= 1:                                          # 의미 검색만 (FAISS 대체: 문자 n-gram TF-IDF)
            return _norm(self._per_spot_max(self._dense_chunks(q)))
        core = self._core_query(q)
        s = self._hybrid(core)
        words = [w for w in re.findall(r"[가-힣A-Za-z]{2,}", core) if w not in self.regions]
        if words:                                               # 관광지 이름에 질문 단어 → 가점
            s = _norm(s + 0.3 * self.rag["spot"].apply(lambda n: any(w in n for w in words)).astype(float).values)
        if cond["테마"]:                                         # 테마 확장어는 보조(30%)
            s = 0.7 * s + 0.3 * self._hybrid(" ".join(THEMES[t][1] for t in cond["테마"]))
        return s

    def theme_ok(self, i, th):
        """테마 근거: 태그 또는 본문(사진·날씨 줄 제외)에 테마 단어"""
        return th in str(self.rag.at[i, "테마"]) or bool(re.search(THEME_EVIDENCE[th], self.body.iat[i]))

    def ml_score(self, sid, months):
        ms = months or range(1, 13)
        vals = [self.mon.at[(sid, m), "예상붐빔점수"] for m in ms if (sid, m) in self.mon.index]
        return float(np.mean(vals)) if vals else np.nan

    def season_match(self, row, months):
        if not months or not str(row["제철달"]).strip() or pd.isna(row["제철달"]):
            return 0.0
        ss = {int(x) for x in re.findall(r"(\d{1,2})월", str(row["제철달"]))}
        return len(ss & set(months)) / len(months)

    def festivals(self, sid, cond):
        if self.fest.empty:
            return []
        f = self.fest[self.fest.spot_id == sid]
        if cond["이번주"]:
            end = self.today + timedelta(days=7)
            f = f[(pd.to_datetime(f["시작일"]).dt.date <= end) & (pd.to_datetime(f["종료일"]).dt.date >= self.today)]
        elif cond["월"]:
            f = f[pd.to_datetime(f["시작일"]).dt.month.isin(cond["월"]) | pd.to_datetime(f["종료일"]).dt.month.isin(cond["월"])]
        return list(dict.fromkeys(f["축제명"].tolist()))

    def rain_prob(self, sid):
        if self.wx.empty:
            return None
        w = self.wx[self.wx.spot_id == sid]
        return float(w["강수확률"].max()) if len(w) and w["강수확률"].notna().any() else None

    # ---------- 검색 ----------
    def search(self, q, top_n=5, stage=4, pool=20):
        t0 = time.perf_counter()
        cond = self.parse(q)
        df = self.rag.copy()
        df["_i"] = np.arange(len(df))
        df["text_score"] = self.text_scores(cond, stage)
        notes, extra = [], dict(failed=False, alternatives=pd.DataFrame())

        def done(res):
            extra["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            return cond, res, notes, extra

        def fail(msg):
            notes.append(msg)
            extra["failed"] = True
            return done(pd.DataFrame())

        if stage == 0:                                          # 기존: 청크 Top-5 → 관광지 중복 제거
            cs = self._dense_chunks(cond["_q"])
            top = self.owner[np.argsort(-cs)[:5]]
            res = df.iloc[list(dict.fromkeys(top))].copy()
            for c in ["ML_예상붐빔점수", "제철일치", "테마일치", "관련축제", "최종점수", "추천이유"]:
                res[c] = np.nan if c not in ("관련축제", "추천이유") else [[] if c == "관련축제" else "" for _ in range(len(res))]
            res["최종점수"] = res["text_score"].round(4)
            return done(res.head(top_n))

        if stage >= 4 and cond["범위밖"]:
            return fail("국내 관광지 297곳만 다룹니다. 해외·범위 밖 지역은 추천할 수 없습니다.")
        # 1) 지역·시군구 필수 필터
        if cond["지역"]:
            df = df[df.region == cond["지역"]]
        if cond["시군구"]:
            sub = df[df["시군구"] == cond["시군구"]]
            df = sub if len(sub) else df
        # 2) 시설 조건: 명시적 Y(1)만, 없으면 완화 안내
        if cond["조건"]:
            strict = df[np.all([df[FAC_EN[c]] == 1 for c in cond["조건"]], axis=0)]
            if len(strict):
                df = strict
            else:
                notes.append(f"'{', '.join(cond['조건'])}' 조건을 모두 만족(Y)하는 곳이 없어 조건을 완화했습니다 (정보 미확인 포함).")
        # 3) 테마 필터: 태그 또는 본문 근거가 있는 곳 (1곳 이상이면 적용)
        themes = [t for t in cond["테마"] if not (cond["축제"] and t == "축제·야경")]   # 축제 질문은 '행사'로 판단
        if themes and len(df):
            mask = df["_i"].apply(lambda i: any(self.theme_ok(i, t) for t in themes))
            if mask.sum() >= 1:
                df = df[mask]
            else:
                notes.append(f"'{', '.join(cond['테마'])}' 근거가 있는 곳이 없어 테마 조건을 완화했습니다.")
        # 4) [최종] 꼭 있어야 하는 시설 단어 (스키장·해수욕장 ...)
        if stage >= 4 and cond["필수단어"] and len(df):
            has = df.apply(lambda r: any(w in r["spot"] or w in self.body.iat[r["_i"]] for w in cond["필수단어"]), axis=1)
            if not has.any():
                where = cond["시군구"] or cond["지역"] or "전체"
                return fail(f"[{where}] '{', '.join(cond['필수단어'])}' 정보가 있는 관광지를 찾지 못했습니다. 지역이나 조건을 바꿔 보세요.")
            df = df[has]
        if df.empty:
            return fail("조건에 맞는 관광지가 없습니다.")
        if stage <= 2:
            res = df.sort_values("text_score", ascending=False).head(top_n).copy()
            res["최종점수"] = res["text_score"].round(4)
            res["ML_예상붐빔점수"] = res["spot_id"].apply(lambda s: self.ml_score(s, cond["월"])).round(1)
            res["제철일치"] = res.apply(lambda r: self.season_match(r, cond["월"]), axis=1)
            res["테마일치"] = 0.0
            res["관련축제"] = [[] for _ in range(len(res))]
            res["추천이유"] = ""
            return done(res)

        # 5) 후보 pool 개 → 재정렬 (관광지 1곳 = 1행이라 중복 없음)
        if stage >= 4 and cond["축제"]:                          # 축제 질문: 기간 내 주변 축제가 있는 곳을 먼저 후보로
            hasf = df["spot_id"].apply(lambda s: bool(self.festivals(s, cond)))
            if hasf.any():
                df = df[hasf]
        df = df.sort_values("text_score", ascending=False).head(pool).copy()
        m = cond["월"]
        df["ML_예상붐빔점수"] = df["spot_id"].apply(lambda s: self.ml_score(s, m)).round(1)
        df["제철일치"] = df.apply(lambda r: self.season_match(r, m), axis=1)
        df["테마일치"] = df["_i"].apply(lambda i: sum(self.theme_ok(i, t) for t in cond["테마"]) / max(1, len(cond["테마"])))
        df["관련축제"] = df["spot_id"].apply(lambda s: self.festivals(s, cond))
        score = (W["text"] * _norm(df["text_score"]) + W["theme"] * df["테마일치"] + W["season"] * df["제철일치"])
        if cond["축제"]:
            score += W["festival"] * df["관련축제"].apply(lambda x: 1.0 if x else 0.0)
        if cond["비"]:
            score += W["rain_indoor"] * (df["is_indoor"] == 1)
        if cond["사진"]:
            score += W["photo"] * df["photo_data_sufficiency"].astype(str).str.contains("많음|중간").astype(float)
        if stage >= 4:                                          # ML: 후보 안에서 정규화 → 한적 선호면 방향 반전
            ml_n = pd.Series(_norm(df["ML_예상붐빔점수"].fillna(df["ML_예상붐빔점수"].mean()).fillna(50)), index=df.index)
            if cond["한적"]:
                cn = df["향후30일_집중률"].fillna(df["향후30일_집중률"].mean()).fillna(50)
                score += W["quiet_ml"] * (1 - ml_n) + W["quiet_cnctr"] * (1 - pd.Series(_norm(cn), index=df.index))
            elif cond["인기"]:
                score += W["popular_ml"] * ml_n
            else:
                score += W["default_ml"] * ml_n
        df["최종점수"] = score.round(4)
        df = df.sort_values("최종점수", ascending=False)
        if stage >= 4 and cond["축제"]:                          # 축제 질문: 근거(관련 축제) 있는 곳만
            withf = df[df["관련축제"].apply(bool)]
            if withf.empty:
                return fail("기간 안에 열리는 주변 축제 정보를 찾지 못했습니다 (예정축제 시트 기준).")
            df = withf
        res = df.head(top_n).copy()
        res["추천이유"] = res.apply(lambda r: self.reason(r, cond), axis=1)
        if stage >= 4:
            self._weather_alternatives(res, cond, notes, extra)
        return done(res)

    def _weather_alternatives(self, res, cond, notes, extra):
        """비 예보(강수확률 60%↑)인 야외 관광지가 있으면 같은 지역 실내 관광지를 대체 후보로"""
        if not (cond["비"] or cond["이번주"]) or self.wx.empty:
            return
        wet = [r["spot"] for _, r in res.iterrows() if r["is_indoor"] != 1 and (self.rain_prob(r["spot_id"]) or 0) >= 60]
        if not wet:
            return
        pool = self.rag[(self.rag["is_indoor"] == 1) & (~self.rag["spot_id"].isin(res["spot_id"]))]
        regs = set(res.loc[res["spot"].isin(wet), "region"])         # 비 예보 관광지와 같은 지역의 실내 관광지
        if pool.region.isin(regs).any():
            pool = pool[pool.region.isin(regs)]
        alt = pool.assign(s=self.text_scores(cond, 2)[pool.index]).sort_values("s", ascending=False).head(3)
        extra["alternatives"] = alt[["spot_id", "spot", "region"]]
        notes.append(f"비 예보(강수확률 60%↑): {', '.join(wet)} → 실내 대체 후보: {', '.join(alt['spot'])} "
                     f"(단기예보 {self.today:%m/%d} 수집 기준)")

    def evidence(self, r, cond):
        """추천 근거 (데이터에서 확인되는 것만)"""
        ev = []
        i = r["_i"]
        for t in cond["테마"]:
            if t in str(r["테마"]):
                ev.append(f"테마 태그 '{t}'")
            else:
                f = re.search(THEME_EVIDENCE[t], self.body.iat[i])
                if f:
                    s = self.body.iat[i]
                    ev.append(f"본문 '…{s[max(0, f.start() - 12):f.end() + 12].replace(chr(10), ' ')}…'")
        for w in cond["필수단어"]:
            if w in r["spot"] or w in self.body.iat[i]:
                ev.append(f"'{w}' 언급")
        return ev

    def reason(self, r, c):
        out = []
        if c["지역"] or c["시군구"]:
            out.append(f"{r['region']} {r['시군구'] or ''}".strip())
        ev = self.evidence(r, c)
        if ev:
            out.append("근거: " + "; ".join(ev[:2]))
        elif pd.notna(r["테마"]) and str(r["테마"]):
            out.append("테마: " + str(r["테마"]))
        if r["제철일치"] > 0:
            out.append(f"제철달 포함({r['제철달']})")
        for f in c["조건"]:
            out.append(f"{f}: " + {1: "가능", 0: "불가능", -1: "정보 미확인"}[int(r[FAC_EN[f]])])
        if pd.notna(r["ML_예상붐빔점수"]):
            label = f"{months_txt(c['월'])} " if c["월"] else "연평균 "
            out.append(f"{label}ML 예상붐빔 {r['ML_예상붐빔점수']:.0f}점(상대 예측)")
        if c["한적"] or not c["월"]:
            out.append(f"한적한 달(ML): {r['한적한달_ML']}")
        if c["월"] and len(c["월"]) == 1:
            mm = c["월"][0]
            if (r["spot_id"], mm) in self.mon.index and pd.notna(self.mon.at[(r["spot_id"], mm), "평년기온"]):
                out.append(f"{mm}월 평년 {self.mon.at[(r['spot_id'], mm), '평년기온']:.0f}℃(과거 평균, 예보 아님)")
        if r["관련축제"]:
            out.append("주변 축제: " + ", ".join(r["관련축제"][:2]))
        if c["비"] or c["이번주"]:
            rp = self.rain_prob(r["spot_id"])
            if rp is not None:
                out.append(f"단기예보 최대 강수확률 {rp:.0f}%")
        return " · ".join(out)

    def answer(self, q, top_n=5, llm=None):
        cond, res, notes, extra = self.search(q, top_n)
        show = {k: v for k, v in cond.items() if not k.startswith("_") and v not in (None, [], False)}
        lines = [f"질문: {q}", f"추출 조건: {', '.join(f'{k}={v}' for k, v in show.items()) or '없음'}"]
        lines += [f"※ {n}" for n in notes]
        if res.empty:
            lines.append("→ 추천 실패: 근거가 충분한 관광지를 찾지 못했습니다.")
            return "\n".join(lines), res
        if llm:
            ctx = "\n\n---\n\n".join(r["document"][:1800] + f"\nML 예상붐빔점수(상대 예측): {r['ML_예상붐빔점수']}"
                                     for _, r in res.iterrows())
            try:
                lines.append(llm(q, ctx))
                return "\n".join(lines), res
            except Exception as e:
                lines.append(f"(LLM 호출 실패 → 템플릿 답변으로 대체: {e})")
        for i, (_, r) in enumerate(res.iterrows(), 1):
            lines.append(f"{i}. {r['spot']} ({r['region']}) — {r['추천이유']}")
        if len(extra["alternatives"]):
            lines.append("   ☂ 실내 대체 후보: " + ", ".join(extra["alternatives"]["spot"]))
        lines.append("※ ML 점수는 상대 방문수요 예측이며 실제 혼잡도·만족도가 아닙니다. 평년 날씨는 과거 평균, 예보는 수집 시점 기준입니다.")
        return "\n".join(lines), res


def evaluate_rag(engine, queries):
    """워드 5장 예시 질문 → 상위 5곳 + 조건 충족률"""
    rows, evals = [], []
    for q in queries:
        cond, res, notes, extra = engine.search(q, 5)
        for rank, (_, r) in enumerate(res.iterrows(), 1):
            rows.append({"질문": q, "순위": rank, "spot_id": r["spot_id"], "spot": r["spot"], "region": r["region"],
                         "테마": r["테마"], "ML_예상붐빔점수": r["ML_예상붐빔점수"], "최종점수": r["최종점수"],
                         "추천이유": r["추천이유"]})
        reg_ok = (res["region"] == cond["지역"]).mean() if cond["지역"] and len(res) else np.nan
        fac_ok = np.mean([all(r[FAC_EN[c]] == 1 for c in cond["조건"]) for _, r in res.iterrows()]) \
            if cond["조건"] and len(res) else np.nan
        th_ok = np.mean([any(engine.theme_ok(r["_i"], t) for t in cond["테마"]) for _, r in res.iterrows()]) \
            if cond["테마"] and len(res) else np.nan
        evals.append({"질문": q, "추출_지역": cond["지역"] or cond["시군구"], "추출_월": months_txt(cond["월"]),
                      "추출_테마": ", ".join(cond["테마"]), "추출_시설조건": ", ".join(cond["조건"]),
                      "한적": cond["한적"], "축제": cond["축제"], "결과수": len(res), "추천실패": extra["failed"],
                      "지역_충족률": reg_ok, "시설Y_충족률": fac_ok, "테마_충족률": th_ok,
                      "실내대체": ", ".join(extra["alternatives"]["spot"]) if len(extra["alternatives"]) else "",
                      "응답ms": extra["ms"], "안내": " / ".join(notes)})
    return pd.DataFrame(rows), pd.DataFrame(evals)


# ============================================================================
# [5단계-평가] 검색 품질 60문항 (고도화 문서 3장)
#   지역 10 · 계절 10 · 테마 10 · 복합 15 · 동의어 10 · 실패 5  /  각 유형 3번째마다 '최종 평가용'(final)으로 분리
#   정답(관련 관광지)은 메타데이터 규칙으로 만든 자동 정답(silver label):
#     지역·시군구 일치, 테마(태그 또는 본문 근거), 시설 Y, 제철달(월), 한적(조건 만족 후보 중 그 달 ML 점수 하위 절반),
#     축제(기간 내 주변 축제), 필수 단어(이름·본문), 사진(사진 30장↑) 을 모두 만족하면 관련
#   지표: Precision@5, Recall@5, Hit Rate@5, 조건 충족률, 근거 충실도, 조건 추출 정확도, 실패 처리, 응답 시간
# ============================================================================
def Q(kind, q, **exp):
    return dict(유형=kind, 질문=q, **exp)


EVAL_60 = [
    # 지역 10
    Q("지역", "서울 가볼 만한 곳", 지역="서울"), Q("지역", "부산 여행지 추천", 지역="부산"),
    Q("지역", "제주도 관광지 알려줘", 지역="제주"), Q("지역", "강릉 갈만한 곳", 시군구="강릉시"),
    Q("지역", "경주 여행 코스", 시군구="경주시"), Q("지역", "전주 놀러 갈 곳", 시군구="전주시"),
    Q("지역", "인천 볼거리", 지역="인천"), Q("지역", "대구 명소 추천", 지역="대구"),
    Q("지역", "여수 관광지", 시군구="여수시"), Q("지역", "충북 가볼 곳", 지역="충북"),
    # 계절 10
    Q("계절", "4월에 가기 좋은 곳", 월=[4]), Q("계절", "10월 여행지 추천", 월=[10]),
    Q("계절", "여름 휴가지 추천", 월=[6, 7, 8]), Q("계절", "겨울에 가볼 만한 곳", 월=[1, 2, 12]),
    Q("계절", "가을 단풍 여행지", 월=[9, 10, 11], 테마=["단풍"]), Q("계절", "봄에 꽃 보러 갈 곳", 월=[3, 4, 5], 테마=["꽃구경"]),
    Q("계절", "7월에 시원하게 갈 곳", 월=[7]), Q("계절", "12월 겨울 여행", 월=[12], 테마=["겨울 여행"]),
    Q("계절", "5월 가족 나들이 장소", 월=[5]), Q("계절", "1월에 눈 구경 가고 싶어", 월=[1], 테마=["겨울 여행"]),
    # 테마 10
    Q("테마", "바다 보러 가고 싶어", 테마=["바다·해변"]), Q("테마", "역사 유적지 추천", 테마=["역사·문화"]),
    Q("테마", "등산하기 좋은 산", 테마=["산·숲·계곡"]), Q("테마", "야경 명소", 테마=["축제·야경"]),
    Q("테마", "전통시장 먹거리 여행", 테마=["체험·먹거리"]), Q("테마", "꽃구경 명소", 테마=["꽃구경"]),
    Q("테마", "단풍 명소 알려줘", 테마=["단풍"]), Q("테마", "겨울 여행지 추천", 테마=["겨울 여행"]),
    Q("테마", "박물관 가고 싶어", 테마=["역사·문화"], 필수단어=["박물관"]), Q("테마", "케이블카 타는 곳", 필수단어=["케이블카"]),
    # 복합 15
    Q("복합", "4월에 제주 바다 한적한 곳", 지역="제주", 월=[4], 테마=["바다·해변"], 한적=True),
    Q("복합", "10월에 경북에서 한적한 역사 여행지", 지역="경북", 월=[10], 테마=["역사·문화"], 한적=True),
    Q("복합", "서울 야경 명소 추천해줘", 지역="서울", 테마=["축제·야경"]),
    Q("복합", "부산 바다 주차 가능한 곳", 지역="부산", 테마=["바다·해변"], 조건=["주차가능"]),
    Q("복합", "강원도 겨울 눈꽃 여행", 지역="강원", 테마=["겨울 여행"]),
    Q("복합", "비 오는 날 서울 실내 관광지", 지역="서울", 조건=["실내"]),
    Q("복합", "아이와 함께하는 실내 여행", 조건=["실내", "유모차대여"]),
    Q("복합", "강아지와 제주 여행", 지역="제주", 조건=["반려동물가능"]),
    Q("복합", "부모님과 갈 만한 경기도 관광지", 지역="경기", 조건=["휠체어가능"]),
    Q("복합", "무료로 갈 수 있는 서울 역사 명소", 지역="서울", 테마=["역사·문화"], 조건=["무료"]),
    Q("복합", "가을에 전북 단풍 구경", 지역="전북", 월=[9, 10, 11], 테마=["단풍"]),
    Q("복합", "5월 경기 꽃구경 한적한 곳", 지역="경기", 월=[5], 테마=["꽃구경"], 한적=True),
    Q("복합", "이번 주 축제가 있는 곳", 축제=True),
    Q("복합", "8월 부산 해수욕장", 지역="부산", 월=[8], 필수단어=["해수욕장"]),
    Q("복합", "충남 체험 여행 주차 되는 곳", 지역="충남", 테마=["체험·먹거리"], 조건=["주차가능"]),
    # 동의어 10
    Q("동의어", "오션뷰 좋은 곳", 테마=["바다·해변"]), Q("동의어", "트레킹 코스 추천", 테마=["산·숲·계곡"]),
    Q("동의어", "댕댕이랑 갈 곳", 조건=["반려동물가능"]), Q("동의어", "인생샷 찍기 좋은 곳", 사진=True),
    Q("동의어", "할머니 모시고 갈 곳", 조건=["휠체어가능"]), Q("동의어", "공짜로 볼 수 있는 곳", 조건=["무료"]),
    Q("동의어", "고궁 나들이", 테마=["역사·문화"]), Q("동의어", "먹방 여행지", 테마=["체험·먹거리"]),
    Q("동의어", "숲멍 하기 좋은 곳", 테마=["산·숲·계곡"]), Q("동의어", "북적이지 않는 제주 여행지", 지역="제주", 한적=True),
    # 실패 5 (추천하지 않아야 정답)
    Q("실패", "도쿄 맛집 추천", 실패=True), Q("실패", "파리 에펠탑 근처 관광지", 실패=True),
    Q("실패", "서울 스키장 추천", 실패=True, 지역="서울", 필수단어=["스키장"]),
    Q("실패", "세종 해수욕장", 실패=True, 지역="세종", 필수단어=["해수욕장"]),
    Q("실패", "대구 서핑 하기 좋은 곳", 실패=True, 지역="대구", 필수단어=["서핑"]),
]
for _k, _g in pd.DataFrame(EVAL_60).groupby("유형").groups.items():
    for _n, _i in enumerate(_g, 1):
        EVAL_60[_i]["분리"] = "final" if _n % 3 == 0 else "dev"


def silver_relevant(engine, e):
    """질문 e 의 자동 정답(관련 관광지 spot_id 집합)"""
    if e.get("실패"):
        return set()
    rag = engine.rag
    ok = pd.Series(True, index=rag.index)
    if e.get("지역"):
        ok &= rag.region == e["지역"]
    if e.get("시군구"):
        ok &= rag["시군구"] == e["시군구"]
    for t in e.get("테마") or []:
        ok &= pd.Series([engine.theme_ok(i, t) for i in rag.index], index=rag.index)
    for c in e.get("조건") or []:
        ok &= rag[FAC_EN[c]] == 1
    months = e.get("월") or []
    if months:
        def m_ok(s):
            ss = {int(x) for x in re.findall(r"(\d{1,2})월", str(s))}
            return bool(ss & set(months)) if ss else bool(e.get("테마"))
        ok &= rag["제철달"].apply(m_ok) if not e.get("한적") else True
    if e.get("한적"):   # 다른 조건을 만족하는 곳 중에서 그 달 ML 예상붐빔점수가 중앙값 이하(덜 붐비는 절반)
        ms = months or [engine.today.month]
        ml = rag["spot_id"].apply(lambda s: engine.ml_score(s, ms))
        if ok.any():
            ok &= ml <= ml[ok].median()
    if e.get("축제"):
        cond = dict(이번주=True, 월=[])
        ok &= rag["spot_id"].apply(lambda s: bool(engine.festivals(s, cond)))
    for w in e.get("필수단어") or []:
        ok &= pd.Series([w in n or w in b for n, b in zip(rag["spot"], engine.body)], index=rag.index)
    if e.get("사진"):
        ok &= rag["photo_data_sufficiency"].astype(str).str.contains("많음")
    return set(rag.loc[ok, "spot_id"])


def _cond_met(engine, r, e):
    """결과 1곳이 질문의 구조화 조건(지역·시설Y·테마 근거)을 만족하는 비율"""
    checks = []
    if e.get("지역"):
        checks.append(r["region"] == e["지역"])
    if e.get("시군구"):
        checks.append(r["시군구"] == e["시군구"])
    for c in e.get("조건") or []:
        checks.append(r[FAC_EN[c]] == 1)
    for t in e.get("테마") or []:
        checks.append(engine.theme_ok(r["_i"], t))
    for w in e.get("필수단어") or []:
        checks.append(w in r["spot"] or w in engine.body.iat[r["_i"]])
    return np.mean(checks) if checks else np.nan


def _faithful(engine, r, e):
    """근거 충실도: 질문 조건마다 '문서 본문'에 인용할 근거 문장이 있는가 (메타데이터만이 아니라 글로 확인)"""
    doc, body = str(r["document"]), engine.body.iat[r["_i"]]
    checks = []
    if e.get("지역") or e.get("시군구"):
        checks.append((e.get("지역") or "") in doc.split("\n")[0] or str(e.get("시군구", "")) in doc)
    for t in e.get("테마") or []:
        checks.append(bool(re.search(THEME_EVIDENCE[t], body)) or f"테마 키워드:" in doc and t in doc)
    pat = {"실내": r"실내", "무료": r"무료", "주차가능": r"주차", "반려동물가능": r"반려동물 동반", "휠체어가능": r"휠체어",
           "유모차대여": r"유모차"}
    for c in e.get("조건") or []:
        checks.append(bool(re.search(pat[c], doc)))
    for w in e.get("필수단어") or []:
        checks.append(w in doc)
    if e.get("월"):
        checks.append(any(f"{m}월" in doc for m in e["월"]))
    return np.mean(checks) if checks else np.nan


def _parse_ok(cond, e):
    ok = []
    if e.get("실패") and not (e.get("지역") or e.get("필수단어")):
        return np.nan
    if e.get("지역"):
        ok.append(cond["지역"] == e["지역"])
    if e.get("시군구"):
        ok.append(cond["시군구"] == e["시군구"])
    if e.get("월"):
        ok.append(set(cond["월"]) == set(e["월"]))
    if e.get("테마"):
        ok.append(set(e["테마"]) <= set(cond["테마"]))
    if e.get("조건"):
        ok.append(set(e["조건"]) <= set(cond["조건"]))
    if e.get("한적"):
        ok.append(cond["한적"])
    if e.get("축제"):
        ok.append(cond["축제"])
    if e.get("필수단어"):
        ok.append(set(e["필수단어"]) <= set(cond["필수단어"]))
    return float(np.mean(ok)) if ok else np.nan


def eval_60(engine, stages=(0, 1, 2, 3, 4), K=5, tag=""):
    rows = []
    for e in EVAL_60:
        rel = silver_relevant(engine, e)
        for st in stages:
            cond, res, notes, extra = engine.search(e["질문"], K, stage=st)
            got = list(res["spot_id"]) if len(res) else []
            hits = len(set(got) & rel)
            row = dict(청크=tag, 단계=STAGES[st], 유형=e["유형"], 분리=e["분리"], 질문=e["질문"], 정답수=len(rel),
                       결과수=len(got), 적중=hits, 응답ms=extra["ms"],
                       상위결과=", ".join(res["spot"].head(K)) if len(res) else "(추천 실패)")
            if e.get("실패"):
                row.update(실패처리_정답=float(len(got) == 0))
            else:
                row.update({f"Precision@{K}": hits / K, f"Recall@{K}": hits / len(rel) if rel else np.nan,
                            f"Hit@{K}": float(hits > 0),
                            "조건충족률": np.nanmean([_cond_met(engine, r, e) for _, r in res.iterrows()]) if len(res) else 0.0,
                            "근거충실도": np.nanmean([_faithful(engine, r, e) for _, r in res.iterrows()]) if len(res) else 0.0})
            if st == 4:
                row["조건추출_정확도"] = _parse_ok(cond, e)
            rows.append(row)
    return pd.DataFrame(rows)


def summarize_eval(df, K=5):
    cols = [f"Precision@{K}", f"Recall@{K}", f"Hit@{K}", "조건충족률", "근거충실도", "실패처리_정답", "응답ms"]
    out = []
    for (tag, st), g in df.groupby(["청크", "단계"]):
        for part, gg in [("전체", g), ("dev", g[g["분리"] == "dev"]), ("final", g[g["분리"] == "final"])]:
            row = dict(청크=tag, 단계=st, 구분=part, 문항수=gg["질문"].nunique())
            for c in cols:
                if c in gg:
                    row[c] = round(gg[c].mean(), 3)
            if "조건추출_정확도" in gg and gg["조건추출_정확도"].notna().any():
                row["조건추출_정확도"] = round(gg["조건추출_정확도"].mean(), 3)
            out.append(row)
    return pd.DataFrame(out)


def eval_by_type(df, K=5):
    g = df[df["단계"] == STAGES[4]].groupby("유형")
    return g[[c for c in [f"Precision@{K}", f"Recall@{K}", f"Hit@{K}", "조건충족률", "근거충실도", "실패처리_정답",
                          "조건추출_정확도", "응답ms"] if c in df]].mean().round(3).reset_index()


# ============================================================================
# (선택) OpenAI — 답변 문장 생성 / 임베딩  (키는 .env 에만, GitHub 에 올리지 않기)
# ============================================================================
def load_env():
    for p in [HERE / ".env", HERE / "RAG" / ".env", HERE.parent / ".env"]:
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def make_llm(kind):
    """(선택) 검색 결과를 문장으로 답변. 기본은 사용 안 함(템플릿 답변)."""
    if kind != "openai":
        return None
    load_env()
    if not os.getenv("OPENAI_API_KEY"):
        log("      OPENAI_API_KEY 가 없어 LLM 없이 템플릿 답변을 씁니다.")
        return None
    from openai import OpenAI
    client, model = OpenAI(), os.getenv("OPENAI_MODEL", "gpt-6-luna")   # RAG/설정.py 와 같은 모델

    def call(q, ctx):
        prompt = ("당신은 국내 관광지 추천 도우미입니다. 아래 관광지 문서만 근거로 한국어로 답하세요.\n"
                  "- 문서에 없는 내용은 '정보 없음'이라고 하세요.\n"
                  "- 'ML 예상붐빔점수'는 상대적 예측값이고, '평년 날씨'는 과거 평균이며 예보가 아닙니다.\n"
                  "- 관광지 이름과 추천 이유(테마·시기·조건)를 함께 쓰세요.\n"
                  f"---------------------\n{ctx}\n---------------------\n질문: {q}\n답변: ")
        r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}])
        return r.choices[0].message.content
    return call


def make_embed(kind):
    """(선택) OpenAI 임베딩 함수 → 청크 의미 검색. 기본은 문자 n-gram TF-IDF (API 불필요)."""
    if kind != "openai":
        return None
    load_env()
    if not os.getenv("OPENAI_API_KEY"):
        log("      OPENAI_API_KEY 가 없어 임베딩 없이 TF-IDF 의미 검색으로 대체합니다.")
        return None
    from openai import OpenAI
    client = OpenAI()

    def fn(texts):
        r = client.embeddings.create(model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-large"),
                                     input=[t[:6000] for t in texts])
        v = np.array([e.embedding for e in r.data])
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    return fn
# ============================================================================
# 3-2. 워드 문서(칼럼 사전·키워드·설계·검증) → 엑셀 시트  (실제 데이터 통계 포함)
# ============================================================================
# 워드 2~4장 칼럼 사전: (구분, 칼럼, 뜻, 활용 검색어)
WORD_DICT = [
    ("식별·시기·사진", "spot_id", "관광지 ID", "PK, 데이터 조인"),
    ("식별·시기·사진", "spot", "관광지명", "장소 검색"),
    ("식별·시기·사진", "region", "지역", "서울, 제주, 부산 등"),
    ("식별·시기·사진", "year", "연도", "연도별 추세"),
    ("식별·시기·사진", "month", "월", "여행 시기"),
    ("식별·시기·사진", "m_sin", "월의 주기적 변환(sin)", "계절성, 순환 데이터"),
    ("식별·시기·사진", "m_cos", "월의 주기적 변환(cos)", "계절성, 순환 데이터"),
    ("식별·시기·사진", "lat", "위도", "지도, 거리"),
    ("식별·시기·사진", "lon", "경도", "지도, 거리"),
    ("식별·시기·사진", "photo_share", "해당 월 사진 비율", "사진 명소"),
    ("식별·시기·사진", "flower", "꽃 사진 비율", "꽃구경"),
    ("식별·시기·사진", "autumn", "단풍 사진 비율", "가을"),
    ("식별·시기·사진", "snow", "설경 사진 비율", "겨울"),
    ("식별·시기·사진", "beach", "바다 사진 비율", "해변"),
    ("식별·시기·사진", "n_photos", "사진 수", "이미지 데이터 규모"),
    ("식별·시기·사진", "text_month", "소개글 월 언급 여부", "추천 시기"),
    ("식별·시기·사진", "text_season", "소개글 계절 언급 여부", "추천 시기"),
    ("식별·시기·사진", "in_season", "해당 월 제철 세부 키워드 수", "제철 여행"),
] + [("테마(기존)", k, f"'{th}' 테마 0/1", th.replace("·", "·")) for th, (k, _) in THEMES.items()] + \
    [("테마(추가)", "theme_" + k[3:], f"'{th}' 테마 0/1 (추가 변수)", th) for th, (k, _) in THEMES.items()] + [
    ("기후·날씨", "temp", "월평균 기온(℃)", "평년 날씨, 야외 관광"),
    ("기후·날씨", "rain", "월 강수량(mm)", "평년 날씨, 야외 관광"),
    ("기후·날씨", "sun", "월 일조시간(시간)", "평년 날씨, 야외 관광"),
    ("기후·날씨", "snow_days", "월 적설일수", "설경"),
    ("기후·날씨", "temp_gap", "18℃와의 기온 차이 |temp-18|", "나들이 기온"),
    ("기후·날씨", "temp_trend", "기온 변화(다음 달 − 지난달)", "계절 변화"),
    ("기후·날씨", "temp_rel", "연평균 대비 기온", "계절 변화"),
    ("기후·날씨", "rain_per_day", "일평균 강수량", "야외 활동"),
    ("기후·날씨", "sun_per_day", "일평균 일조시간", "야외 활동"),
    ("기후·날씨", "hot_month", "월평균 25℃ 이상 여부", "더위, 피서"),
    ("기후·날씨", "cold_month", "월평균 0℃ 이하 여부", "겨울, 추위"),
    ("기후·날씨", "heavy_rain", "월 강수량 200mm 이상 여부", "장마, 실내관광"),
    ("편의시설·수요·분류", "is_indoor", "실내 여부", "우천"),
    ("편의시설·수요·분류", "is_free", "무료 여부", "저비용"),
    ("편의시설·수요·분류", "has_parking", "주차 여부", "차량"),
    ("편의시설·수요·분류", "pet_ok", "반려동물 동반 여부", "애견 동반"),
    ("편의시설·수요·분류", "wheelchair_ok", "휠체어 관련", "무장애"),
    ("편의시설·수요·분류", "stroller_ok", "유모차 대여 관련", "영유아"),
    ("편의시설·수요·분류", "near_parking", "주변 주차장 수", "편의시설"),
    ("편의시설·수요·분류", "near_toilet", "주변 화장실 수", "편의시설"),
    ("편의시설·수요·분류", "near_festival", "주변 축제 수", "지역 행사"),
    ("편의시설·수요·분류", "cnctr_30d", "30일 평균 집중률", "집중률"),
    ("편의시설·수요·분류", "cnctr_estimated", "집중률 추정 여부", "신뢰도"),
    ("편의시설·수요·분류", "search_month_avg", "월별 상대 검색 관심도", "트렌드"),
    ("편의시설·수요·분류", "search_peak_month", "최고 검색 관심 월 지표", "인기 시기"),
    ("편의시설·수요·분류", "festival_in_month", "해당 월 축제 지표", "축제"),
] + [("편의시설·수요·분류", f"cat_{c}", "관광지 유형 분류 변수", "원본 분류 코드표 대조 필요")
     for c in ["NA", "HS", "VE", "EX", "LS", "SH"]] + [
    ("종속변수", "visitors", "실제 월별 방문객 수", "정답 생성 및 통계 (입력 금지)"),
    ("종속변수", "score", "해당 연도 최대 방문객 월 대비 상대 점수(0~100)", "회귀 종속변수"),
    ("종속변수", "label", "score 70점 이상 1, 미만 0", "분류 종속변수"),
]


def _col_stats(col, frames):
    """칼럼이 있는 시트·결측·고유값·최소/평균/최대"""
    where = [n for n, f in frames.items() if col in f.columns]
    if not where:
        return dict(데이터_시트="(없음)")
    s = pd.concat([frames[n][col] for n in where if n in ("train", "test")] or [frames[where[0]][col]])
    num = pd.to_numeric(s, errors="coerce")
    st = dict(데이터_시트=", ".join(where), 행수=len(s), 결측=int(s.isna().sum()), 고유값=int(s.nunique()))
    if num.notna().mean() > 0.95:
        st.update(최소=round(num.min(), 4), 평균=round(num.mean(), 4), 최대=round(num.max(), 4))
        if set(num.dropna().unique()) <= {0, 1}:
            st["1의_비율"] = f"{num.mean():.1%}"
    else:
        st["예시"] = " / ".join(map(str, s.dropna().unique()[:3]))
    return st


def word_sheets(d, ml, rag, spots, mon, sheets, engine, rag_rows, out_sheets):
    frames = {"train": d["train"], "test": d["test"], "predict": d["predict"]}
    imp = ml["importance"].pivot_table(index="feature", columns="feature_set", values="importance")
    role = feature_manifest().set_index("column")["role"]
    sets_of = {c: ", ".join(k for k, v in FEATURE_SETS.items() if c in v) for c in set(sum(FEATURE_SETS.values(), []))}
    res = {}

    # 1장 데이터 개요
    roles = {"train": "2021~2023년 학습", "test": "2024~2025년 평가", "predict": "297개 × 12개월 예측",
             "rag_문서": "의미 검색 및 조건 필터", "월별_추천": "ML 점수 재정렬", "관광지": "상세정보 및 지도",
             "집중률_일별": "향후 30일 집중률", "날씨예보_일별": "5일 단기 예보", "예정축제": "주변 행사 안내",
             "지역방문자_월별": "2025년 지역별 관광 동향", "칸설명": "데이터 사전",
             "model_summary": "ML 성능 요약", "RAG_검색예시": "RAG 검색 결과"}
    res["W1_데이터개요"] = pd.DataFrame(
        [(n, len(out_sheets[n]), out_sheets[n].shape[1], r) for n, r in roles.items() if n in out_sheets],
        columns=["시트", "데이터 행", "칼럼", "역할"])

    # 2~4장 칼럼 사전 (+ 실제 통계, ML 사용 여부, 중요도)
    rows = []
    for grp, col, mean_, kw in WORD_DICT:
        r = dict(구분=grp, 칼럼=col, 뜻=mean_, 활용_검색어=kw, **_col_stats(col, frames))
        r["ML_역할"] = role.get(col, "")
        r["사용_세트"] = sets_of.get(col, "-")
        for fs in ["core", "profile_experimental", "full_61"]:
            if fs in imp.columns and col in imp.index and pd.notna(imp.loc[col, fs]):
                r[f"RF중요도_{fs}"] = round(imp.loc[col, fs], 4)
        rows.append(r)
    dic = pd.DataFrame(rows)
    res["W2-4_칼럼사전_전체"] = dic
    for grp, name in [("식별·시기·사진", "W2_식별시기사진"), ("기후·날씨", "W3_기후날씨"),
                      ("편의시설·수요·분류", "W3_편의시설수요분류"), ("종속변수", "W4_종속변수")]:
        res[name] = dic[dic["구분"] == grp].drop(columns="구분").dropna(axis=1, how="all")

    # 2장 테마 변수: 기존 vs 추가 비교 (일치율 + 성능)
    pr = d["predict"]
    th_rows = []
    for th, (k, words) in THEMES.items():
        t = "theme_" + k[3:]
        th_rows.append(dict(여행_목적=th, 기존_독립변수=k, 추가_독립변수=t,
                            기존_관광지수=int(pr.groupby("spot_id")[k].first().sum()),
                            추가_관광지수=int(pr.groupby("spot_id")[t].first().sum()),
                            일치율=f"{(pr[k] == pr[t]).mean():.1%}"))
    th_df = pd.DataFrame(th_rows)
    sm = ml["summary"]
    perf = sm[sm.feature_set.isin(["profile_experimental", "profile_theme"])][["feature_set", "model", "MAE", "R2", "F1", "group_R2"]]
    res["W2_테마변수비교"] = th_df
    res["W2_테마세트성능"] = perf.assign(설명=perf.feature_set.map(
        {"profile_experimental": "core+기후+kw_*", "profile_theme": "core+기후+theme_*"}))

    # 4장 종속변수 분포
    full = pd.concat([d["train"], d["test"]])
    res["W4_종속변수분포"] = pd.DataFrame([
        ("visitors", "실제 월별 방문객 수", int(full.visitors.min()), round(full.visitors.mean()), int(full.visitors.max()), "정답 생성 및 통계; 예측 입력 금지"),
        ("score", "연도 최대 방문객 월 대비 상대 점수", full.score.min(), round(full.score.mean(), 2), full.score.max(), "회귀 종속변수"),
        ("label", f"score {LABEL_CUT}점↑=1", 0, f"1 비율 {full.label.mean():.1%}", 1, "분류 종속변수"),
    ], columns=["칼럼", "의미", "최소", "평균", "최대", "사용법"])

    # 4장 테마별 검색 확장 키워드 (관광지 시트의 테마 집계)
    cnt = Counter(t.strip() for x in spots["테마"].dropna() for t in x.split(","))
    res["W4_테마검색키워드"] = pd.DataFrame(
        [(th, cnt.get(th, 0), k, "theme_" + k[3:], w.replace(" ", ", ")) for th, (k, w) in THEMES.items()],
        columns=["테마", "관광지 수", "기존 변수", "추가 변수", "추천 검색 키워드"]).sort_values("관광지 수", ascending=False)

    # 5장 RAG 칼럼 활용 / 자연어 검색 연결 / 서비스 필터
    res["W5_RAG칼럼활용"] = pd.DataFrame([
        ("spot_id", "관광지 식별 및 데이터 연동", rag.spot_id.nunique()),
        ("spot / region / 시군구", "이름 및 지역 필터", f"지역 {rag.region.nunique()}개, 시군구 {rag['시군구'].nunique()}개"),
        ("테마 / 제철달", "여행 목적과 시기 조건", f"제철달 있음 {rag['제철달'].notna().sum()}곳"),
        ("실내 / 무료 / 주차가능", "사용자 편의 조건", "1/0/-1 = 가능/불가/미확인"),
        ("반려동물가능 / 휠체어가능 / 유모차대여", "동반 여행 및 접근성 조건", "명시적 Y만 필터 보장"),
        ("검색_확장어", "테마 기반 BM25 확장 (장소별 보장 아님)", "워드 4장 키워드"),
        ("document", "임베딩, 의미 기반 검색, 설명 생성", f"평균 {rag.document.str.len().mean():.0f}자"),
    ], columns=["rag_문서 칼럼", "활용 방식", "현황"])
    link = {"4월에 꽃구경하기 좋은 곳": "kw_flower, in_season, month",
            "제주도에서 바다를 보고 싶어": "region, theme_sea, document",
            "비 오는 날 갈 만한 곳": "is_indoor, 강수확률, 비예보",
            "강아지와 함께 갈 곳": "반려동물가능, pet_ok",
            "사람이 적고 조용한 관광지": "예상붐빔점수, 한적한순위, 집중률",
            "부모님과 갈 만한 관광지": "휠체어가능, 주차가능, document",
            "돈이 적게 드는 여행": "무료, 입장료",
            "이번 주 축제가 있는 곳": "시작일, 종료일, 관광지와_거리km",
            "사진 찍기 좋은 관광지": "photo_share, n_photos, document",
            "아이와 함께하는 실내 여행": "실내, 유모차대여, document"}
    top3 = rag_rows.groupby("질문")["spot"].apply(lambda s: ", ".join(s.head(3)))
    res["W5_자연어검색연결"] = pd.DataFrame(
        [(q, c, top3.get(q, "")) for q, c in link.items()],
        columns=["자연어 검색 문장", "연결할 데이터", "실제 검색 결과 상위 3곳"])
    res["W5_서비스필터"] = pd.DataFrame([
        (1, "지역", "region / 시군구", "필수 필터"),
        (2, "여행 월", "월 / 제철달 / 예상붐빔점수", "N월·계절·이번 주 인식"),
        (3, "8개 여행 테마", "테마 / kw_* / theme_*", "테마 일치 3곳 이상일 때 필터"),
        (4, "실내·무료·주차·반려동물·휠체어·유모차", "is_* / *_ok (1/0/-1)", "명시적 Y만, 없으면 완화 안내"),
        (5, "한적함 또는 축제 선호", "예상붐빔점수·집중률 / 예정축제", "재정렬 가중치"),
        (6, "추천 결과", "최종점수 + 추천이유", "정보 미확인 시설은 '정보 미확인'으로 표시"),
    ], columns=["순서", "필터", "사용 칼럼", "처리 방식"])

    # 6장 관광지 칼럼 기능 / 추가 시트
    func = [("기본정보", "spot_id, spot, region, 시군구, content_id, 주소"), ("지도", "lat, lon"),
            ("이미지·소개", "대표사진, 소개"), ("테마 및 시기", "테마, 제철달, 입장객많은달, 사진많은달"),
            ("ML 및 관심도", "한적한달_ML, 붐비는달_ML, 검색_최고달"),
            ("이용 안내", "운영시간, 휴무일, 입장료, 주차, 문의처, 홈페이지"),
            ("검색 필터", "실내, 무료, 주차가능, 반려동물가능, 휠체어가능, 유모차대여"),
            ("접근성", "무장애_출입로, 무장애_화장실"), ("반려동물", "반려동물_동반, 반려동물_준비사항"),
            ("집중률 안내", "향후30일_집중률, 집중률_추정여부")]
    fr = []
    for f, cols in func:
        cs = [c.strip() for c in cols.split(",")]
        fill = [f"{c} {spots[c].notna().mean():.0%}" for c in cs if c in spots.columns]
        fr.append((f, cols, " / ".join(fill)))
    res["W6_관광지칼럼기능"] = pd.DataFrame(fr, columns=["기능", "칼럼", "채움률(값 있는 비율)"])
    extra = []
    for n, purpose, dcol in [("월별_추천", "월별 추천·재정렬", None), ("집중률_일별", "방문 수요 안내", "날짜"),
                             ("날씨예보_일별", "단기 날씨 기반 여행", "날짜"), ("예정축제", "축제 및 주변 행사", "시작일"),
                             ("지역방문자_월별", "지역 및 방문자 동향", "월")]:
        if n in out_sheets:
            df = out_sheets[n]
            rng = (f"{str(df[dcol].min())[:10]} ~ {str(df[dcol].max())[:10]}" if dcol and dcol in df else "1~12월")
            extra.append((n, ", ".join(map(str, df.columns)), purpose, len(df), rng))
    res["W6_추가시트칼럼"] = pd.DataFrame(extra, columns=["시트", "칼럼", "검색·분석 목적", "행수", "범위"])

    # 7장 진행 과정·기술 키워드 / 뉴스 확장
    best = ml["summary"].iloc[0]
    res["W7_진행과정기술"] = pd.DataFrame([
        ("1. 수집", "관광, 기상, 검색량, 방문객 데이터", "Open API, JSON, CSV, ETL", "2_코드/추가수집 (완료)"),
        ("2. 전처리", "결측치 처리, 특징 생성, 계절성 표현", "Pandas, Feature Engineering, One-Hot Encoding", "전처리_ML_RAG_한번에.py 0~3단계 (원본정리·v2·17·19 통합) + prepare()"),
        ("3. ML", "방문 수요 회귀·분류 및 검증", "Random Forest, HistGradientBoosting(XGBoost 대체), MAE, RMSE, R², F1-score",
         f"run_ml() + DT/RF 동일검증 재비교 · 최고 {best['feature_set']}/{best['model']} MAE {best['MAE']}"),
        ("4. RAG", "문서 임베딩 및 조건 검색", "NLP, Embedding, Vector Search, BM25, Metadata Filtering", "TourRAG: 청크 BM25+의미검색(TF-IDF 또는 OpenAI) · 60문항 단계별 평가"),
        ("5. 통합 추천", "사용자 목적·날씨·편의조건 반영", "Hybrid Search, Re-ranking, Content-based Recommendation", "TourRAG.search() 재정렬"),
        ("6. 서비스", "관광 정보 조회 및 웹 제공", "MariaDB, SQL, ERD, FastAPI, REST API, Elasticsearch", "예정"),
        ("7. 운영", "서버 배포, 정기 데이터 갱신", "AWS EC2, Docker, Nginx, 스케줄링, 모니터링", "예정"),
    ], columns=["단계", "실행 내용", "기술 키워드", "현재 구현"])
    res["W7_뉴스확장"] = pd.DataFrame([
        ("관광 수요 동향", "visitors, score, 지역방문자_월별", "관광객 증감, 지역 관광"),
        ("인기 및 집중", "search_month_avg, cnctr_30d", "검색 트렌드, 관광객 분산"),
        ("기후와 행사", "temp, rain, snow_days, 예정축제", "계절 관광, 지역 축제"),
        ("접근성과 외국인", "wheelchair_ok, stroller_ok, 외국인(c)", "관광 복지, 인바운드 관광"),
        ("(신규 설계)", "news_title, news_content, news_url, published_at, publisher, news_topic", "spot_id 로 연결 · 현재 기사 데이터 없음"),
    ], columns=["주제", "활용 데이터", "키워드"])

    # 8장 데이터 검증 (실제 값으로 재계산) / 프로젝트 소개
    fc = facility_check(spots).set_index("시설")
    est = (spots["집중률_추정여부"] == "추정").sum()
    tr_ids, te_ids = set(d["train"].spot_id), set(d["test"].spot_id)
    agree = [(pr[k] == pr["theme_" + k[3:]]).mean() for _, (k, _) in THEMES.items()]
    res["W8_데이터검증"] = pd.DataFrame([
        ("kw_*와 theme_* 일치율", f"{min(agree):.1%} ~ {max(agree):.1%}", "중복 변수를 줄이거나 검증 성능을 비교 → W2_테마세트성능"),
        ("반려동물 정보 없음", f"{fc.loc['반려동물가능', '미확인']}개", "동반 불가가 아닌 미확인으로 표시"),
        ("무료 / 주차 정보 없음", f"{fc.loc['무료', '미확인']}개 / {fc.loc['주차가능', '미확인']}개", "무료·유료·미확인 상태를 분리"),
        ("휠체어 / 유모차 정보 없음", f"{fc.loc['휠체어가능', '미확인']}개 / {fc.loc['유모차대여', '미확인']}개", "접근 불가로 단정하지 않음"),
        ("집중률 실측 / 추정", f"{len(spots) - est}개 / {est}개 ({est / len(spots):.1%} 추정)", "정의와 근거 확인 (집중률_일별 '근거' 칼럼)"),
        ("train 관광지 / test 관광지", f"{len(tr_ids)}개 / {len(te_ids)}개", f"test⊂train: {te_ids <= tr_ids}; 미포함 {pr.spot_id.nunique() - len(tr_ids | te_ids)}개 → 그룹 K-Fold 일반화 검증"),
        ("불완전 관광지-연도", f"{len(d['missing_years'])}건", "12개월 미만 연도는 기본 학습/평가 제외"),
        ("현시점 집중률 등 추가 변수", "full_61 세트", "미래 정보 누수 → 비교 실험만, 서비스 점수는 core"),
        ("score는 상대 방문 수요", "0~100", "실제 혼잡도, 여행 만족도와 구분"),
    ], columns=["확인된 사항", "실제 값", "권장 조치 / 반영"])
    res["W8_프로젝트소개"] = pd.DataFrame([
        ("국문 프로젝트명", "머신러닝 및 RAG 기반 사용자 맞춤형 관광지 추천 시스템"),
        ("영문 프로젝트명", "Machine Learning and RAG-Based Personalized Tourism Recommendation System"),
        ("소개", "전국 관광지의 방문객 통계, 계절적 특성, 기상정보, 관광 테마 및 편의시설 데이터를 활용하여 머신러닝으로 "
               "상대적 방문 수요를 예측하고, RAG 기반 자연어 검색을 통해 사용자의 여행 목적과 조건에 적합한 관광지를 추천하는 지능형 관광정보 서비스"),
        ("대표 키워드", "AI 관광지 추천, 머신러닝, RAG, 하이브리드 추천, 관광 빅데이터, 방문 수요 예측, 관광객 분산, 계절성 분석, "
                   "자연어 검색, 날씨 기반 추천, 무장애 관광, 관광 트렌드 분석, 데이터 자동 갱신"),
        ("역할 분담", "ML은 상대적 방문 수요 예측, RAG는 여행 목적·조건 검색, 최종 추천은 두 결과와 날씨·시설 조건을 통합"),
        ("규모", f"전국 {pr.region.nunique()}개 지역 관광지 {pr.spot_id.nunique()}개, 독립변수 후보 {len(X_COLS)}+{len(X_COLS_NEW)}={len(X_COLS) + len(X_COLS_NEW)}개, "
               f"학습·테스트 {len(full):,}건, 월별 예측 {len(pr):,}건"),
    ], columns=["항목", "내용"])
    return dict(sorted(res.items(), key=lambda kv: kv[0][1]))   # 워드 장 순서(W1→W8)로 정렬


# ============================================================================
# 4. 결과 엑셀 저장
# ============================================================================
def facility_check(spots):
    rows = []
    for ko, en in FAC_EN.items():
        v = spots[en]
        rows.append({"시설": ko, "가능": int((v == 1).sum()), "불가능": int((v == 0).sum()),
                     "미확인": int((v == -1).sum()), "정책": "-1=미확인, 0=N, 1=Y (미확인을 불가로 단정하지 않음)"})
    return pd.DataFrame(rows)


def validation_summary(d, ml, rag, rag_eval):
    tr, te = d["train"], d["test"]
    kw_th = [(k, t, (d["predict"][k] == d["predict"][t]).mean()) for k, t in zip(KW, THEME)]
    best = ml["summary"].iloc[0]
    rows = [
        ("원본 관광지", d["predict"].spot_id.nunique(), "삭제 없음"),
        ("학습 전체 행", len(tr), "2021~2023"),
        ("테스트 전체 행", len(te), "2024~2025"),
        ("기본 적격 학습", int(tr.complete_year.sum()), "12개월 완전 연도"),
        ("기본 적격 평가", int(te.complete_year.sum()), "12개월 완전 연도"),
        ("불완전 관광지-연도", len(d["missing_years"]), "방문객 추정하지 않고 기본 학습/평가 제외"),
        ("train 관광지 / test 관광지", f"{tr.spot_id.nunique()} / {te.spot_id.nunique()}",
         f"test⊂train: {set(te.spot_id) <= set(tr.spot_id)} → 관광지 그룹 K-Fold 로 일반화 검증"),
        ("학습 미포함 관광지", d["predict"].spot_id.nunique() - len(ml["train_ids"]), "예측값은 외삽, 해석 주의"),
        ("kw_* ↔ theme_* 일치율", f"{min(x[2] for x in kw_th):.1%} ~ {max(x[2] for x in kw_th):.1%}",
         "profile_theme 세트로 성능 비교"),
        ("예측 행", len(d["predict"]), "관광지 × 12개월"),
        ("검색 최고월 변경", int((d["predict"].search_peak_month != d["predict"].search_peak_month_original).sum()),
         "월평균 최대 기준 재계산(행 기준)"),
        ("시간분할 최고 성능", f"{best['feature_set']} / {best['model']}", f"MAE {best['MAE']}, R² {best['R2']}"),
        ("서비스 모델", f"{ml['serve_main']} / {ml['serve'][ml['serve_main']]['model']}", "예상붐빔점수에 쓰는 대표 모델 (--serve)"),
        ("RAG 문서", len(rag), "spot_id별 1개"),
        ("RAG 예시 질문", len(rag_eval), "워드 5장 예시 + 추가"),
        ("RAG 시설Y 평균 충족률", f"{rag_eval['시설Y_충족률'].mean():.0%}", "명시적 Y 조건만 보장"),
        ("원본 뉴스 문서", 0, "기사 미포함; 향후 news_* 칼럼으로 연동(워드 7장)"),
    ]
    return pd.DataFrame(rows, columns=["항목", "건수", "설명"])


def readme_sheet(ml, P, args, timing):
    s = ml["serve"][ml["serve_main"]]
    return pd.DataFrame([
        ("파일", f"전처리_ML_RAG_한번에.py 가 만든 결과 ({datetime.now():%Y-%m-%d %H:%M}). 직접 고치지 말고 코드를 다시 실행"),
        ("시작 단계", f"--from {args.from_} (raw=0단계부터 / base=1단계부터 / merge=2단계부터 / final=3단계부터)"),
        ("소요 시간", " · ".join(f"{k} {v:.0f}초" for k, v in timing.items())),
        ("실행 예", "python 2_코드\\전처리_ML_RAG_한번에.py  (--fast, --ask \"질문\", --ask-only, --interactive, --serve core)"),
        ("함께 저장", f"{P.data_xlsx.name}: 예전 최종_ML_RAG_데이터.xlsx 와 같은 시트 구성 → RAG/faiss_index.py, 머신러닝/공통.py 에서 읽기 가능"),
        ("train/test/predict", "기존 30칸(X_COLS) + 추가 31칸. observed_months·complete_year 추가"),
        ("model_summary / model_metrics", "세트×모델별 연도 분할 + 관광지 그룹 K-Fold. full_61 은 누수 위험 참고용"),
        ("ML_DT_RF_재비교", "의사결정나무·랜덤포레스트를 같은 검증 3가지(연도 분할·무작위 KFold·관광지 그룹 KFold)로 비교"),
        ("월별_추천", f"예상붐빔점수 = {ml['serve_main']} ({s['model']}, {s['rows']:,}행 재학습). 한적한순위 1 = 그 관광지에서 가장 한적한 달"),
        ("관광지 / rag_문서", "테마 = 태그 검수 반영. 시설 1/0/-1 = 가능/불가/미확인. 소개글 교체 반영"),
        ("소개글_교체 / 태그_검수 / 지역별_테마수", "트러블슈팅 15번 교체 내역, 태그 추가·제거 근거, 지역×테마 보완 전→후"),
        ("RAG_검색예시 / RAG_평가", "워드 5장 자연어 질문 → 상위 5곳, 조건 충족률, 실내 대체 후보, 응답 시간"),
        ("RAG_60문항_요약 / RAG_60문항_상세 / RAG_유형별", "기존→조건필터→Hybrid→재정렬→ML연동 단계별 P@5·R@5·Hit·조건충족·근거충실·응답시간"),
        ("RAG_청크비교", "청크 256 / 512(현재) / 1024 글자, 겹침 50 — Hybrid·최종 단계 비교"),
        ("60문항 정답", "메타데이터 규칙으로 만든 자동 정답(silver label). 발표 전 dev 일부를 사람이 검수 권장"),
        ("가중치", "W(텍스트 0.55·테마 0.15·제철 0.15·축제 0.25·한적 ML 0.35 …)는 초기 실험값 — RAG_60문항 결과로 조정"),
        ("score/label", "관광지-연도 내 상대 수요(0~100), 70점↑=1. 절대 혼잡도·만족도 아님"),
        ("날씨/집중률/축제", f"수집 시점 스냅샷({SNAPSHOT_DAY}); 시연 전 재수집 권장"),
    ], columns=["항목", "설명"])


# ============================================================================
# 저장 · 메인
# ============================================================================
DATA_META = ["spot_id", "spot", "region", "시군구", "테마", "제철달", "실내", "무료", "주차가능", "반려동물가능",
             "휠체어가능", "유모차대여"]


def data_sheets(sheets, spots, mon, rag):
    """예전 최종_ML_RAG_데이터.xlsx 와 같은 구성 (팀 코드 호환) + ML 월별 점수 반영"""
    sp = sheets["관광지"].copy()
    ml_cols = spots.set_index("spot_id")[["한적한달_ML", "붐비는달_ML"]]
    sp["한적한달_ML"] = sp["spot_id"].map(ml_cols["한적한달_ML"])
    sp["붐비는달_ML"] = sp["spot_id"].map(ml_cols["붐비는달_ML"])
    guide = pd.DataFrame({"안내": [
        "전처리_ML_RAG_한번에.py 가 만든 파일입니다 (예전 19_최종_전처리.py 결과와 같은 시트 구성). 직접 고치지 말고 코드를 다시 실행하세요.",
        "[머신러닝] train/test/predict — 기존 30칸(X_COLS) + 추가칸목록 31칸. 머신러닝/공통.py load_data()로 읽힘",
        "[RAG] rag_문서 — document 는 임베딩 본문(검증된 메타데이터·ML 방문 시기 포함), 나머지 칸은 필터용 / 월별_추천 — ML 점수 재정렬용",
        "Y/N 빈칸 = 정보 없음. 예상붐빔점수는 상대적 붐빔 예측(실제 혼잡도·만족도 아님). 집중률 추정여부 확인.",
        "테마는 태그 검수(사진·소개글·TourAPI 본문)를 반영했고, 다른 장소를 설명하던 소개글은 TourAPI 소개글로 바꿨습니다.",
    ]})
    out = {"읽어보기": guide, "train": sheets["train"], "test": sheets["test"], "predict": sheets["predict"],
           "rag_문서": rag[DATA_META + ["document"]],
           "월별_추천": mon[["spot_id", "spot", "region", "월", "평년기온", "평년강수량", "제철점수", "예상붐빔점수", "한적한순위"]],
           "관광지": sp}
    for k in ["집중률_일별", "날씨예보_일별", "예정축제", "지역방문자_월별", "칸설명", "추가칸목록"]:
        out[k] = sheets[k]
    return out


def build_engine_from_result(P, args):
    src = P.result_xlsx
    if not src.exists():
        raise FileNotFoundError(f"{src} 이 없습니다. 먼저 옵션 없이 한 번 실행하세요.")
    log(f"[검색 전용] {src}")
    sh = pd.read_excel(src, sheet_name=["rag_문서", "월별_추천", "날씨예보_일별", "예정축제"])
    return TourRAG(sh["rag_문서"], sh["월별_추천"], sh, make_embed(args.embed), chunk=args.chunk)


def run_pipeline(P, args):
    timing, t = {}, time.perf_counter()

    def lap(name):
        nonlocal t
        timing[name] = time.perf_counter() - t
        t = time.perf_counter()

    if args.from_ == "raw":
        stage0_raw(P)
        lap("0단계")
    swaps_all = pd.DataFrame()
    prev = None
    if args.from_ in ("raw", "base"):
        need = ["3_관광지_위치_관측소.csv", "2_월별_사진비율.csv", "4_평년_날씨.csv", "5_정답.csv", "10_관광지_소개글.csv"]
        miss = [n for n in need if not (P.res / n).exists()]
        if miss:
            log(f"\n[1단계] 정리된 CSV가 없어({', '.join(miss)}) 팀 공유본을 사용합니다: {P.prev_xlsx}")
            prev = pd.read_excel(P.prev_xlsx, sheet_name=None)
        else:
            override = None
            if args.intro_fix == "all":                      # 고친 소개글로 ML 특성까지 다시 계산
                intro, _ = read_intro(P)
                tour = tour_from_collected(P).set_index("spot_id")
                override = {}
                for r in intro.itertuples():
                    if r.spot_id in tour.index and str(r.method) != "직접 보완":
                        tt, to = str(tour.at[r.spot_id, "tour_title"]), str(tour.at[r.spot_id, "tour_overview"])
                        if len(to) >= 30 and only_letters(r.found_title) != only_letters(tt):
                            override[r.spot_id] = to
                swaps_all = pd.DataFrame([{"spot_id": k, "새_소개글(앞 80자)": v[:80], "ML특성_반영": "예"} for k, v in override.items()])
                log(f"      --intro-fix all: 소개글 {len(override)}곳을 TourAPI 소개글로 바꿔 ML 특성까지 다시 계산 (팀 결과와 달라짐)")
            prev = stage1_base(P, override)
            if args.save_steps:
                save_xlsx(P.prev_xlsx_out, prev)
        lap("1단계")
    if args.from_ in ("raw", "base", "merge"):
        if prev is None:
            log(f"\n[1단계 생략] {P.prev_xlsx}")
            prev = pd.read_excel(P.prev_xlsx, sheet_name=None)
        x = stage2_merge(P, prev)
        tour = x.pop("_tour")
        if args.save_steps:
            save_xlsx(P.merged_xlsx, x)
        lap("2단계")
    else:
        log(f"\n[1~2단계 생략] {P.merged_xlsx}")
        x = pd.read_excel(P.merged_xlsx, sheet_name=None)
        tour = tour_from_collected(P)
    sheets, extra = stage3_final(P, x, tour, intro_fix=args.intro_fix)
    if len(swaps_all):
        extra["소개글_교체"] = swaps_all
    lap("3단계")

    d = prepare(sheets)
    ml = run_ml(d, fast=args.fast, serve_main=args.serve)
    mon = build_monthly(d, ml, sheets)
    spots = build_spots(d, mon, sheets)
    lap("4단계 ML")

    log("\n[5단계] RAG 색인·검색·평가")
    rag = build_rag_docs(sheets, spots, mon)
    engine = TourRAG(rag, mon, sheets, make_embed(args.embed), chunk=args.chunk)
    log(f"      문서 {len(rag)}개 → 청크 {len(engine.chunks)}개 ({args.chunk}자/겹침 50) · "
        f"BM25 + {'OpenAI 임베딩' if engine.emb_ch is not None else 'TF-IDF 의미검색(FAISS 대체)'}")
    rag_rows, rag_eval = evaluate_rag(engine, EXAMPLE_QUERIES)
    for q in EXAMPLE_QUERIES[:4]:
        log(f"      · {q} → {', '.join(rag_rows[rag_rows['질문'] == q]['spot'].tolist()[:3]) or '(추천 실패)'}")
    ev = ev_sum = ev_type = chunk_cmp = None
    if not args.fast:
        log("      60문항 단계별 평가 (기존 → 조건필터 → Hybrid → 재정렬 → ML연동)")
        ev = eval_60(engine, tag=f"{args.chunk}")
        ev_sum, ev_type = summarize_eval(ev), eval_by_type(ev)
        for _, r in ev_sum[ev_sum["구분"] == "전체"].iterrows():
            log(f"        {r['단계']:24s} P@5 {r['Precision@5']:.3f}  R@5 {r['Recall@5']:.3f}  Hit {r['Hit@5']:.3f}  "
                f"조건 {r['조건충족률']:.3f}  근거 {r['근거충실도']:.3f}  실패처리 {r['실패처리_정답']:.2f}  {r['응답ms']:.0f}ms")
        log("      청크 크기 비교 (256 / 512 / 1024)")
        parts = [ev[ev["단계"].isin([STAGES[2], STAGES[4]])]]
        for size in [256, 1024]:
            if size != args.chunk:
                e2 = TourRAG(rag, mon, sheets, None, chunk=size)
                parts.append(eval_60(e2, stages=(2, 4), tag=f"{size}"))
        chunk_cmp = summarize_eval(pd.concat(parts))
        chunk_cmp = chunk_cmp[chunk_cmp["구분"] == "전체"].sort_values(["단계", "청크"])
    lap("5단계 RAG")

    # 결과 저장
    out = {"train": d["train"], "test": d["test"], "predict": d["predict"], "feature_manifest": feature_manifest(),
           "model_summary": ml["summary"], "model_metrics": ml["metrics"], "ML_DT_RF_재비교": ml["recompare"],
           "feature_importance": ml["importance"].sort_values(["feature_set", "importance"], ascending=[True, False]),
           "test_예측비교": ml["test_pred"], "월별_추천": mon, "관광지": spots, "rag_문서": rag,
           "RAG_검색예시": rag_rows, "RAG_평가": rag_eval}
    if ev is not None:
        out.update({"RAG_60문항_요약": ev_sum, "RAG_유형별": ev_type, "RAG_60문항_상세": ev, "RAG_청크비교": chunk_cmp,
                    "RAG_60문항_목록": pd.DataFrame(EVAL_60).astype(str).replace("nan", "")})
    out.update({"소개글_교체": extra["소개글_교체"], "태그_검수": extra["태그_검수"], "지역별_테마수": extra["지역별_테마수"]})
    for s in ["집중률_일별", "날씨예보_일별", "예정축제", "지역방문자_월별"]:
        out[s] = sheets[s]
    vs = validation_summary(d, ml, rag, rag_eval)
    vs = pd.concat([vs, pd.DataFrame([
        ("소개글 교체(트러블슈팅 15번)", len(extra["소개글_교체"]), f"--intro-fix {args.intro_fix}"),
        ("태그 추가/제거 관광지", len(extra["태그_검수"]), "태그_검수 시트에 근거"),
    ], columns=vs.columns)], ignore_index=True)
    out["검증요약"] = vs
    out["시설_검증"] = facility_check(spots)
    out["누락연도"] = d["missing_years"]
    out["칸설명"] = sheets["칸설명"]
    ws = word_sheets(d, ml, rag, spots, mon, sheets, engine, rag_rows, out)
    log("")
    save_xlsx(P.data_xlsx, data_sheets(sheets, spots, mon, rag))
    lap("저장")
    out = {"읽어보기": readme_sheet(ml, P, args, timing), **ws, **out}
    save_xlsx(P.result_xlsx, out, widths=True)
    b = ml["summary"].iloc[0]
    log(f"\n완료 ({sum(timing.values()):.0f}초). 연도분할 최고: {b['feature_set']} / {b['model']} MAE {b['MAE']} · "
        f"대표 점수: {ml['serve_main']} / {ml['serve'][ml['serve_main']]['model']}")
    return engine


def main():
    ap = argparse.ArgumentParser(description="전처리 + ML + RAG 관광지 추천 한 번에 실행")
    ap.add_argument("--team", type=Path, default=HERE.parent, help="team_project 폴더 (기본: 이 파일의 한 단계 위)")
    ap.add_argument("--from", dest="from_", choices=["raw", "base", "merge", "final"], default="base",
                    help="raw=0단계(원본 정리)부터 / base=1단계부터(기본) / merge=2단계부터 / final=3단계부터")
    ap.add_argument("--fast", action="store_true", help="교차검증·실험 세트·60문항 단계비교 생략")
    ap.add_argument("--save-steps", action="store_true", help="중간 결과(전처리_결과_한파일·최종_통합데이터)도 저장")
    ap.add_argument("--intro-fix", choices=["rag", "all", "none"], default="rag",
                    help="잘못된 소개글 교체: rag=RAG·화면만(기본) / all=ML 특성까지 / none=교체 안 함")
    ap.add_argument("--serve", choices=["x30_team", "core"], default="x30_team", help="예상붐빔점수에 쓸 대표 모델 세트")
    ap.add_argument("--chunk", type=int, default=512, help="RAG 청크 글자 수 (0=문서 통째로)")
    ap.add_argument("--overwrite", action="store_true", help="예전 이름(최종_ML_RAG_데이터.xlsx / 결과.xlsx)으로 저장")
    ap.add_argument("--ask", action="append", default=[], help="RAG 질문 (여러 번 사용 가능)")
    ap.add_argument("--ask-only", action="store_true", help="학습 없이 저장된 결과 엑셀로 검색만")
    ap.add_argument("--interactive", action="store_true", help="질문을 계속 입력")
    ap.add_argument("--top", type=int, default=5, help="추천 개수")
    ap.add_argument("--llm", choices=["none", "openai"], default="none", help="답변 문장 생성 LLM")
    ap.add_argument("--embed", choices=["none", "openai"], default="none", help="의미 검색 임베딩 (기본: TF-IDF)")
    args = ap.parse_args()

    P = Paths(args.team)
    if args.overwrite:
        P.use_standard_names()
    engine = build_engine_from_result(P, args) if args.ask_only else run_pipeline(P, args)

    llm = make_llm(args.llm)
    for q in args.ask:
        log("\n" + "=" * 70)
        log(engine.answer(q, args.top, llm)[0])
    if args.interactive:
        log("\n질문을 입력하세요 (빈 줄 = 종료)")
        while True:
            try:
                q = input("\n질문> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not q:
                break
            log(engine.answer(q, args.top, llm)[0])


if __name__ == "__main__":
    main()
