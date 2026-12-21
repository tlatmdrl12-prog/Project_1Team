"""[1-2, 1-3단계] 조건 검색

  질문 → 조건 추출 → (pandas) 조건에 맞는 관광지만 남기기
       → 남은 관광지의 청크만 검색해서 Top-20 청크 → 관광지별로 가장 좋은 청크 1개만 남기기

비교용으로 '기존 방식'(조건 없이 Top-5 청크)도 같이 들어 있어요.

혼자 실행해 보기:  python 조건검색.py
"""
import pandas as pd
from 공통설정 import META_FILE
from 조건추출 import extract_conditions
from 검색엔진 import make_searcher

TOP_CHUNKS = 20      # 청크를 몇 개까지 찾을지 (예전 5 → 20)
MIN_SPOTS = 3        # 테마로 걸렀을 때 이보다 적게 남으면 테마 조건을 풀어 줌

if not META_FILE.exists():
    raise FileNotFoundError("먼저 python 태그보완.py 를 실행하세요.")
META = pd.read_csv(META_FILE, encoding="utf-8-sig")
SEARCHER = make_searcher()


def filter_spots(cond):
    """조건으로 관광지 표를 거름. (남은 관광지 표, 풀어 준 조건 목록)을 돌려줌"""
    spots = META
    relaxed = []                                   # 맞는 곳이 없어서 포기한 조건 (화면에 안내용)

    # ① 지역 (맞는 곳이 있을 때만 적용)
    if cond["지역"]:
        spots = spots[spots["region"] == cond["지역"]]
    if cond["시군구"] and (spots["시군구"] == cond["시군구"]).any():
        spots = spots[spots["시군구"] == cond["시군구"]]

    # ② 필수 편의 조건 (Y/N 칸이 Y인 곳만). 하나도 없으면 그 조건만 풀어 줌
    for flag in cond["필수조건"]:
        kept = spots[spots[flag] == "Y"]
        if len(kept) > 0:
            spots = kept
        else:
            relaxed.append(flag)

    # ③ 테마 (보완된 태그에 테마가 하나라도 있으면 통과). 너무 적게 남으면 풀어 줌
    if cond["테마"]:
        has_theme = spots["보완테마"].fillna("").apply(lambda t: any(th in t for th in cond["테마"]))
        if has_theme.sum() >= MIN_SPOTS:
            spots = spots[has_theme]
        else:
            relaxed.append("테마(" + ", ".join(cond["테마"]) + ")")
    return spots, relaxed


def search_new(question, top_chunks=TOP_CHUNKS):
    """새 방식: 조건 필터 → Top-20 청크 → 관광지별 중복 제거. 관광지 후보 목록(dict 리스트)을 돌려줌"""
    cond = extract_conditions(question)
    spots, relaxed = filter_spots(cond)
    allowed = set(spots["spot_id"].astype(int))

    found = SEARCHER.search(question, allowed_ids=allowed, top_k=top_chunks)

    best = {}                                       # spot_id → 그 관광지의 가장 좋은 청크
    for chunk in found:                             # found는 이미 점수 높은 순서
        if chunk["spot_id"] not in best:
            best[chunk["spot_id"]] = chunk
    candidates = list(best.values())
    return {"조건": cond, "조건완화": relaxed, "후보": candidates}


def search_old(question, top_k=5):
    """기존 방식: 조건 없이 Top-5 청크. 같은 관광지가 여러 번 나올 수 있음"""
    return SEARCHER.search(question, allowed_ids=None, top_k=top_k)


if __name__ == "__main__":
    name_of = dict(zip(META["spot_id"], META["spot"]))
    for q in ["가을에 경북에서 단풍 보기 좋은 곳", "강아지랑 갈 수 있는 부산 바다"]:
        print(f"\n질문: {q}   (검색기: {SEARCHER.name})")
        print("  기존:", [name_of[c["spot_id"]] for c in search_old(q)])
        r = search_new(q)
        print("  조건:", r["조건"], "| 완화:", r["조건완화"])
        print("  새로:", [f"{name_of[c['spot_id']]}({c['score']:.2f})" for c in r["후보"][:10]])
