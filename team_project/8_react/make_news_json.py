# 빅카인즈 뉴스 집계(6_news) → React 화면용 public/news.json 만들기
#
# 실행 (8_react 폴더에서):  ..\.venv\Scripts\python.exe make_news_json.py
#
# 읽는 곳: ..\6_news\news_features.csv (관광지 × 월별 기사 수, 6_news\01_뉴스_집계.py 가 만듦)
# 만드는 것: public/news.json → { "관광지명": { "total": 전체 기사 수, "years": { "2020": 수, ... } }, ... }
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CSV = HERE.parent / "6_news" / "news_features.csv"
OUT = HERE / "public" / "news.json"

df = pd.read_csv(CSV, usecols=["spot", "year", "news_cnt"])

news = {}
for spot, group in df.groupby("spot"):
    by_year = group.groupby("year")["news_cnt"].sum()          # 연도별 기사 수 합계
    news[spot] = {
        "total": int(by_year.sum()),
        "years": {str(int(y)): int(n) for y, n in by_year.items()},
    }

OUT.write_text(json.dumps(news, ensure_ascii=False), encoding="utf-8")
print(f"완료: 관광지 {len(news)}곳 → {OUT}")
