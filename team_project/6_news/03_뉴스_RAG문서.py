# ============================================================================
#  03_뉴스_RAG문서.py — 관광지별 최근 기사 제목 → news_docs.csv + Elasticsearch 'tour_news' 인덱스
#  실행: python 03_뉴스_RAG문서.py            (기본: --dry-run, CSV 만 만들고 ES 는 건드리지 않음)
#        python 03_뉴스_RAG문서.py --index    (ES 에 'tour_news' 인덱스를 만들고 적재)
#
#  · 저작권 때문에 언론사·날짜·제목·URL 만 저장 (본문 저장하지 않음)
#  · 'tour_news' 인덱스만 다룸. 다른 인덱스(rag_tour_* 등)는 절대 건드리지 않음
#  · 이미 'tour_news' 가 있으면 지우지 않고 같은 기사 id 로 덮어씀(중복 없음)
# ============================================================================
import sys
import hashlib
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
INDEX = "tour_news"
PER_SPOT = 20                                    # 관광지마다 최근 기사 몇 건까지
MATCHED = Path(sys.argv[sys.argv.index("--matched") + 1]) if "--matched" in sys.argv else HERE / "news_matched.csv.gz"
if not MATCHED.exists():                         # [12/19] 01 이 이제 압축 파일(.gz)을 만듦. 예전 파일 이름도 읽을 수 있게
    MATCHED = HERE / "news_matched.csv"
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else HERE / "news_docs.csv"

MAPPING = {"mappings": {"properties": {
    "spot_id": {"type": "integer"}, "spot": {"type": "keyword"}, "region": {"type": "keyword"},
    "ym": {"type": "keyword"}, "date": {"type": "date"}, "press": {"type": "keyword"},
    "title": {"type": "text"}, "url": {"type": "keyword", "index": False},
    "is_festival": {"type": "boolean"}, "is_crowd": {"type": "boolean"}, "is_neg": {"type": "boolean"},
}}}


def build_docs():
    m = pd.read_csv(MATCHED, parse_dates=["date"])
    m = m.sort_values(["spot_id", "date"], ascending=[True, False])
    docs = m.groupby("spot_id").head(PER_SPOT).copy()
    docs["ym"] = docs["date"].dt.strftime("%Y-%m")
    docs["date"] = docs["date"].dt.strftime("%Y-%m-%d")
    docs["doc_id"] = [hashlib.md5(f"{a}|{b}|{c}".encode()).hexdigest()
                      for a, b, c in zip(docs.spot_id, docs.date, docs.title)]
    cols = ["doc_id", "spot_id", "spot", "region", "ym", "date", "press", "title", "url",
            "is_festival", "is_crowd", "is_neg"]
    docs = docs[cols]
    docs.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"news_docs.csv 저장: {len(docs)}건 / 관광지 {docs.spot_id.nunique()}곳 → {OUT}")
    return docs


def index_docs(docs):
    from elasticsearch import Elasticsearch, helpers
    es = Elasticsearch("http://localhost:9200")
    if not es.indices.exists(index=INDEX):
        es.indices.create(index=INDEX, **MAPPING)
        print(f"인덱스 '{INDEX}' 새로 만듦")
    else:
        print(f"인덱스 '{INDEX}' 가 이미 있어 그대로 두고 추가/덮어쓰기만 함")
    actions = ({"_index": INDEX, "_id": r.pop("doc_id"), "_source": r}
               for r in docs.fillna("").to_dict("records"))
    ok, _ = helpers.bulk(es, actions, raise_on_error=False)
    es.indices.refresh(index=INDEX)
    print(f"적재 {ok}건 완료 (현재 문서 수: {es.count(index=INDEX)['count']})")


def main():
    if not MATCHED.exists():
        print("news_matched.csv 가 없습니다. 먼저 python 01_뉴스_집계.py 를 실행하세요.")
        return
    docs = build_docs()
    if "--index" in sys.argv:
        index_docs(docs)
    else:
        print("(dry-run) Elasticsearch 에는 넣지 않았습니다. 넣으려면 --index 를 붙여 실행하세요.")


if __name__ == "__main__":
    main()
