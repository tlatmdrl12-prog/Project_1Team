# ============================================================================
#  01_뉴스_집계.py — 빅카인즈 엑셀 → 관광지 × 연월 뉴스 피처
#  실행: python 01_뉴스_집계.py
#        (테스트용) python 01_뉴스_집계.py --raw 다른폴더 --out 다른폴더
#
#  만드는 파일
#    news_matched.csv.gz     기사 1건 × 관광지 1곳 (압축) (spot_id, date, press, title, url) — 본문은 저장하지 않음
#    news_features.csv       관광지 × 연월 : news_cnt, festival_cnt, crowd_cnt, neg_cnt,
#                            festival_ratio, crowd_ratio, neg_ratio, news_log, *_lag1, *_lag12
#    news_features_month.csv 관광지 × 월(1~12) 평균 (predict 표처럼 연도가 없는 곳에 붙일 때)
# ============================================================================
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from news_common import HERE, RAW_DIR, load_spots, match_spots, read_bigkinds, \
    FESTIVAL_WORDS, CROWD_WORDS, NEG_WORDS

START, END = "2020-01", "2025-12"


def arg(name, default):
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    raw, out_dir = arg("--raw", RAW_DIR), arg("--out", HERE)
    news = read_bigkinds(raw)
    print(f"기사 {len(news)}건 읽음 ({raw})")
    if news.empty:
        print("raw 폴더에 빅카인즈 엑셀(.xlsx)이 없습니다. 검색어_목록.txt 를 보고 내려받아 넣어 주세요.")
        return
    spots = load_spots()
    names = {s["spot_id"]: (s["spot"], s["region"]) for s in spots}

    # ① 기사마다 어떤 관광지가 나오는지 찾기 (제목 + 본문 앞부분)
    # [12/19] 이름 찾기는 제목+본문에서만 (키워드 칸은 기사 전체에서 뽑은 단어 50개라 잡음이 많음)
    news["text"] = news["title"] + " " + news["body"]
    news["spot_ids"] = [match_spots(t, spots, title) for t, title in zip(news["text"], news["title"])]
    news["text"] = news["text"] + " " + news["keywords"]           # 기사 유형(축제·혼잡·부정) 표시는 키워드까지 봄
    m = news.explode("spot_ids").dropna(subset=["spot_ids"]).rename(columns={"spot_ids": "spot_id"})
    m["spot_id"] = m["spot_id"].astype(int)
    print(f"관광지와 연결된 기사: {m.index.nunique()}건 / 연결 {len(m)}개 / 관광지 {m.spot_id.nunique()}곳")

    # ② 기사 유형 표시
    has = lambda words: m["text"].str.contains("|".join(words), regex=True)
    m["is_festival"], m["is_crowd"], m["is_neg"] = has(FESTIVAL_WORDS), has(CROWD_WORDS), has(NEG_WORDS)
    m["ym"] = m["date"].dt.to_period("M")

    keep = m[["spot_id", "date", "press", "title", "url", "is_festival", "is_crowd", "is_neg"]].copy()
    keep.insert(1, "spot", keep.spot_id.map(lambda i: names[i][0]))
    keep.insert(2, "region", keep.spot_id.map(lambda i: names[i][1]))
    # [12/19] 압축(.gz)해서 저장: 70MB → 15MB. pandas 는 pd.read_csv("news_matched.csv.gz") 로 바로 읽음
    keep.sort_values(["spot_id", "date"]).to_csv(out_dir / "news_matched.csv.gz", index=False, encoding="utf-8-sig",
                                                 compression="gzip")

    # ③ 관광지 × 연월 집계 (기사가 없는 달은 0으로 채움)
    g = m.groupby(["spot_id", "ym"]).agg(news_cnt=("title", "size"), festival_cnt=("is_festival", "sum"),
                                         crowd_cnt=("is_crowd", "sum"), neg_cnt=("is_neg", "sum"))
    months = pd.period_range(START, END, freq="M")
    full = pd.MultiIndex.from_product([sorted(names), months], names=["spot_id", "ym"])
    f = g.reindex(full, fill_value=0).reset_index()
    for c in ["festival", "crowd", "neg"]:
        f[f"{c}_ratio"] = np.where(f.news_cnt > 0, f[f"{c}_cnt"] / f.news_cnt.where(f.news_cnt > 0, 1), 0.0).round(4)
    f["news_log"] = np.log1p(f.news_cnt).round(4)

    # ④ 미래 정보를 쓰지 않도록 '지난달(lag1)'과 '작년 같은 달(lag12)' 값을 만듦
    f = f.sort_values(["spot_id", "ym"])
    base_cols = ["news_cnt", "news_log", "festival_cnt", "crowd_cnt", "neg_cnt", "festival_ratio", "crowd_ratio"]
    for lag in (1, 12):
        lagged = f.groupby("spot_id")[base_cols].shift(lag)
        for c in base_cols:
            f[f"{c}_lag{lag}"] = lagged[c]
    f["year"], f["month"] = f.ym.dt.year, f.ym.dt.month
    f["ym"] = f.ym.astype(str)
    f.insert(1, "spot", f.spot_id.map(lambda i: names[i][0]))
    f.to_csv(out_dir / "news_features.csv", index=False, encoding="utf-8-sig")

    # ⑤ 관광지 × 월 평균 (연도 무관) — 예측표(297곳 × 12달)에 붙이는 용도
    mm = f.groupby(["spot_id", "spot", "month"])[base_cols].mean().round(4).reset_index()
    mm.columns = ["spot_id", "spot", "month"] + [f"{c}_month_avg" for c in base_cols]
    mm.to_csv(out_dir / "news_features_month.csv", index=False, encoding="utf-8-sig")

    top = f.groupby("spot")["news_cnt"].sum().sort_values(ascending=False).head(10)
    print("기사 많은 관광지 TOP10:", ", ".join(f"{k}({v})" for k, v in top.items()))
    print(f"저장 → {out_dir}\\news_features.csv ({len(f)}행), news_features_month.csv ({len(mm)}행), news_matched.csv.gz")


if __name__ == "__main__":
    main()
