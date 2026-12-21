"""[1-5단계] 평가 질문 20개로 '기존 방식'과 '새 방식'을 비교

채점 기준 (평가질문.csv 의 정답_ 칸으로 채점. 질문에서 뽑은 조건이 아니라 사람이 적은 정답 사용)
  - 정답 관광지 = 정답_지역 + 정답_테마(보완 태그 기준) + 정답_필수조건(Y) 을 모두 만족하는 곳
  - Hit Rate@5  : 추천 5칸 중 정답 관광지가 하나라도 있으면 1, 없으면 0 → 평균
  - 조건 충족률@5: 추천 5칸 중 정답 관광지인 칸의 비율 → 평균
  - 중복률@5     : 추천 5칸 중 같은 관광지가 또 나온 칸의 비율 (기존 방식의 문제 확인용)

실행:  python 평가.py      → 결과/평가_비교.csv
"""
import pandas as pd
from 공통설정 import HERE, OUT_DIR
from 조건검색 import META, search_new, search_old, SEARCHER

QUESTIONS = pd.read_csv(HERE / "평가질문.csv", encoding="utf-8-sig", dtype=str).fillna("")


def answer_ids(row):
    """평가 질문 한 줄의 정답 관광지 spot_id 집합"""
    spots = META
    if row["정답_지역"]:
        spots = spots[spots["region"] == row["정답_지역"]]
    if row["정답_테마"]:
        spots = spots[spots["보완테마"].fillna("").str.contains(row["정답_테마"], regex=False)]
    for flag in [f for f in row["정답_필수조건"].split(";") if f]:
        spots = spots[spots[flag] == "Y"]
    return set(spots["spot_id"].astype(int))


def score_top5(top5_ids, answers):
    """추천 5칸(spot_id 리스트) 채점 → (hit, 충족률, 중복률)"""
    top5_ids = list(top5_ids)[:5]
    if not top5_ids:
        return 0, 0.0, 0.0
    hit = int(any(s in answers for s in top5_ids))
    ok = sum(s in answers for s in top5_ids) / len(top5_ids)
    dup = 1 - len(set(top5_ids)) / len(top5_ids)
    return hit, ok, dup


def evaluate(method_name, get_top5):
    """get_top5(질문) → spot_id 5개 리스트 를 받아서 20문항 채점표를 만듦"""
    rows = []
    for q in QUESTIONS.to_dict("records"):
        answers = answer_ids(q)
        hit, ok, dup = score_top5(get_top5(q["질문"]), answers)
        rows.append({"방식": method_name, "번호": q["번호"], "질문": q["질문"], "정답수": len(answers),
                     "Hit@5": hit, "조건충족률@5": round(ok, 2), "중복률@5": round(dup, 2)})
    return pd.DataFrame(rows)


def top5_old(question):
    return [c["spot_id"] for c in search_old(question, top_k=5)]


def top5_new(question):
    return [c["spot_id"] for c in search_new(question)["후보"][:5]]


if __name__ == "__main__":
    table = pd.concat([evaluate("기존(Top-5 청크)", top5_old), evaluate("새 방식(조건+Top-20+중복제거)", top5_new)])
    table.to_csv(OUT_DIR / "평가_비교.csv", index=False, encoding="utf-8-sig")

    print(f"검색기: {SEARCHER.name}  /  질문 {len(QUESTIONS)}개\n")
    summary = table.groupby("방식", sort=False)[["Hit@5", "조건충족률@5", "중복률@5"]].mean().round(3)
    print(summary.to_string())

    wide = table.pivot_table(index="번호", columns="방식", values="조건충족률@5", sort=False)
    print("\n질문별 조건충족률@5")
    print(wide.join(QUESTIONS.set_index("번호")["질문"]).to_string())
    print(f"\n저장: {OUT_DIR / '평가_비교.csv'}")
