"""[2-2 ~ 2-4단계] 검색 점수 + ML 붐빔 점수 결합 → 최종 추천

  ① 정규화: 두 점수를 모두 0~1로 맞춤
       검색점수 = (점수 - 후보 중 최저) / (최고 - 최저)      → 1이 가장 질문과 비슷
       붐빔점수 = ML 예측 붐빔점수 / 100                     → 1이 가장 붐빔
       (FAISS '거리'는 검색엔진.py에서 이미 '클수록 비슷'으로 뒤집어 둠)
  ② 결합:  최종점수 = (1 - w) × 검색점수 + w × (1 - 붐빔점수)  + 선호조건 보너스
       - '한적한 곳'을 원하면 w = w_한적 (평가 질문으로 고른 값)
       - 아니면             w = w_기본 (작게. 너무 붐비는 곳만 살짝 뒤로)
       - 월이 없으면 12달 평균 붐빔점수를 씀
  ③ 결과마다 근거 문장 + 12달 붐빔 예측값을 같이 돌려줌 (나중에 React 화면에서 그대로 사용)

실행:
  python 점수결합.py tune    → 한적 질문 10개로 w_한적을 고르고 결과/결합_가중치.json 저장
  python 점수결합.py         → 예시 질문 추천 결과 출력 + 결과/추천_예시.json 저장
"""
import json
import re
import sys
import pandas as pd
from 공통설정 import HERE, OUT_DIR, CROWD_FILE, WEIGHT_FILE, read_sheet
from 조건검색 import META, search_new
from 평가 import answer_ids
from 조건추출 import THEME_WORDS

W_DEFAULT = {"w_한적": 0.5, "w_기본": 0.1}   # tune 하기 전 기본값
PREFER_BONUS = 0.05                          # 선호조건(예: 아이 → 유모차대여) 하나 맞을 때마다 더하는 점수
# 근거 문장으로 쓰기엔 정보성인 줄 (위치·날씨·연락처·ML 안내 등)
SKIP_LINES = ("관광지:", "위치:", "평년 날씨", "주소:", "문의:", "홈페이지:", "방문 시기", "사진",
              "테마 키워드", "검색 관심", "주변 시설", "방문객이 많은 달")

# ── 월별 붐빔점수 표 읽기: {spot_id: [1월, 2월, ..., 12월]} ──
if CROWD_FILE.exists():                       # 모델_재비교.py 결과 (대표 모델 예측)
    _crowd = pd.read_csv(CROWD_FILE, encoding="utf-8-sig")
else:                                         # 없으면 팀 엑셀의 월별_추천 시트 사용
    _crowd = read_sheet("월별_추천").rename(columns={"예상붐빔점수": "붐빔점수"})
CROWD = {sid: g.sort_values("월")["붐빔점수"].round(1).tolist() for sid, g in _crowd.groupby("spot_id")}
META_BY_ID = META.set_index("spot_id")


def load_weights():
    if WEIGHT_FILE.exists():
        return json.loads(WEIGHT_FILE.read_text(encoding="utf-8"))
    return dict(W_DEFAULT)


def crowd_for(spot_id, months):
    """해당 월들의 평균 붐빔점수(0~100). 월이 없으면 12달 평균"""
    values = CROWD.get(spot_id)
    if not values:
        return None
    picked = [values[m - 1] for m in months] if months else values
    return sum(picked) / len(picked)


DOCS = dict(zip(read_sheet("rag_문서")["spot_id"], read_sheet("rag_문서")["document"]))   # spot_id → 문서 전체


def evidence_sentence(spot_id, question, themes):
    """관광지 문서에서 질문과 가장 잘 맞는 문장 하나를 근거로 고름

    점수 = 질문과 겹치는 2글자 조각 수 + (질문 테마 단어가 있으면 +3) + ('소개:' 줄이면 +1)
    """
    q_pairs = {question[i:i + 2] for i in range(len(question) - 1) if " " not in question[i:i + 2]}
    theme_pattern = "|".join(THEME_WORDS[t] for t in themes)
    best_line, best_hit = "", -1
    for line in str(DOCS.get(spot_id, "")).replace(". ", ".\n").split("\n"):
        line = line.strip()
        if len(line) < 15 or line.startswith(SKIP_LINES):             # 짧은 조각·정보성 줄은 건너뜀
            continue
        hit = sum(p in line for p in q_pairs)
        if theme_pattern and re.search(theme_pattern, line):
            hit += 3                                                    # '단풍' 같은 테마 단어가 있는 문장 우선
        if line.startswith("소개:"):
            hit += 1                                                    # 소개글 줄을 조금 더 우선
        if hit > best_hit:
            best_line, best_hit = line, hit
    return best_line[:200]


def recommend(question, top_n=5, weights=None):
    """질문 → 최종 추천 결과 (JSON으로 바로 바꿀 수 있는 dict)"""
    weights = weights or load_weights()
    found = search_new(question)
    cond, candidates = found["조건"], found["후보"]
    if not candidates:
        return {"질문": question, "조건": cond, "조건완화": found["조건완화"], "가중치w": None, "결과": []}

    # ① 검색점수 0~1 정규화 (후보 안에서 최고=1, 최저=0)
    raw = [c["score"] for c in candidates]
    low, high = min(raw), max(raw)
    w = weights["w_한적"] if cond["한적"] else weights["w_기본"]

    results = []
    for c in candidates:
        sid = c["spot_id"]
        row = META_BY_ID.loc[sid]
        search_score = (c["score"] - low) / (high - low) if high > low else 1.0
        crowd = crowd_for(sid, cond["월"])
        quiet_score = 1 - crowd / 100 if crowd is not None else 0.5     # 예측이 없으면 중간값
        bonus = PREFER_BONUS * sum(row[p] == "Y" for p in cond["선호조건"])

        # ② 결합
        final = (1 - w) * search_score + w * quiet_score + bonus

        results.append({
            "spot_id": int(sid), "관광지": row["spot"], "지역": row["region"], "시군구": row["시군구"],
            "테마": row["보완테마"], "최종점수": round(final, 3), "검색점수": round(search_score, 3),
            "붐빔점수": round(crowd, 1) if crowd is not None else None,
            "근거문장": evidence_sentence(sid, question, cond["테마"]),                # ③ 근거
            "월별붐빔예측": CROWD.get(sid, []),                                  # ③ 1~12월 값 (그래프용)
        })

    results.sort(key=lambda r: r["최종점수"], reverse=True)
    return {"질문": question, "조건": cond, "조건완화": found["조건완화"], "가중치w": w, "결과": results[:top_n]}


def tune():
    """한적 질문 10개로 w_한적을 0.0 ~ 1.0 중에서 고름

    점수 = (조건충족률 + 한적도 + 관련도) / 3   ← 세 가지를 똑같이 중요하게 봄
      조건충족률: 추천 5곳 중 정답 조건(지역·테마)을 만족하는 비율
      한적도    : 1 - (추천 5곳의 평균 붐빔점수 / 100)
      관련도    : 추천 5곳의 평균 검색점수 (질문과 얼마나 비슷한지)
    w를 키우면 한적도는 오르지만 관련도는 떨어져서, 중간 어딘가가 가장 좋아요.
    """
    questions = pd.read_csv(HERE / "한적_질문.csv", encoding="utf-8-sig", dtype=str).fillna("")
    rows = []
    for w in [i / 10 for i in range(11)]:
        oks, quiets, rels = [], [], []
        for q in questions.to_dict("records"):
            top = recommend(q["질문"], weights={"w_한적": w, "w_기본": w})["결과"]
            answers = answer_ids(q)
            oks.append(sum(r["spot_id"] in answers for r in top) / max(len(top), 1))
            quiets.append(sum(1 - (r["붐빔점수"] or 50) / 100 for r in top) / max(len(top), 1))
            rels.append(sum(r["검색점수"] for r in top) / max(len(top), 1))
        ok, quiet, rel = sum(oks) / len(oks), sum(quiets) / len(quiets), sum(rels) / len(rels)
        rows.append({"w_한적": w, "조건충족률": round(ok, 3), "한적도": round(quiet, 3),
                     "관련도": round(rel, 3), "종합": round((ok + quiet + rel) / 3, 3)})
    table = pd.DataFrame(rows)
    table.to_csv(OUT_DIR / "가중치_튜닝.csv", index=False, encoding="utf-8-sig")
    print(table.to_string(index=False))

    best_w = float(table.sort_values(["종합", "w_한적"], ascending=[False, True]).iloc[0]["w_한적"])
    weights = {"w_한적": best_w, "w_기본": W_DEFAULT["w_기본"]}
    WEIGHT_FILE.write_text(json.dumps(weights, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n고른 가중치: {weights}  → {WEIGHT_FILE}")


def show(question):
    r = recommend(question)
    print(f"\n질문: {question}")
    print(f"  조건: 지역={r['조건']['지역']} 월={r['조건']['월']} 테마={r['조건']['테마']} "
          f"한적={r['조건']['한적']} 완화={r['조건완화']} w={r['가중치w']}")
    for i, x in enumerate(r["결과"], 1):
        print(f"  {i}. {x['관광지']:10s} 최종 {x['최종점수']:.2f} = 검색 {x['검색점수']:.2f} / 붐빔 {x['붐빔점수']}")
        print(f"     근거: {x['근거문장'][:80]}")
    return r


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "tune":
        tune()
    else:
        examples = ["가을에 경북에서 단풍 보기 좋은 한적한 곳", "제주에서 10월에 한적한 곳 추천해줘",
                    "비 오는 날 서울에서 아이랑 갈 만한 곳"]
        out = [show(q) for q in examples]
        (OUT_DIR / "추천_예시.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str),
                                              encoding="utf-8")
        print(f"\n저장: {OUT_DIR / '추천_예시.json'}")
