"""[1-4단계] 관광지 테마 태그 보완 → 결과/관광지_메타_보완.csv

문제: '테마' 칸이 비어 있거나 빠진 곳이 있어요. (예: 경북에 '단풍' 태그가 주왕산 1곳뿐)
방법:
  ① 원래 태그는 그대로 둠
  ② 소개글(본문)에 테마 단어가 충분히 나오면 태그를 더함  → '자동' 보완
  ③ 사람이 확인한 보완은 수동_태그보완.csv 에 적어 두면 더함 → '수동' 보완
     (엑셀 원본은 고치지 않아요. 원본은 19_최종_전처리.py 가 다시 만들기 때문)

실행:  python 태그보완.py
"""
import re
import pandas as pd
from 공통설정 import read_sheet, META_FILE, HERE

# 소개글에서 찾을 단어와 '최소 몇 번 나와야 하는지'
# 단풍처럼 드문 테마는 1번만 나와도 인정, 흔한 테마는 2번 이상
BODY_WORDS = {
    "단풍":       (r"단풍|오색|은행나무|붉게 물|가을빛|만추", 1),
    "꽃구경":     (r"벚꽃|매화|유채|진달래|철쭉|수국|튤립|코스모스|핑크뮬리|해바라기|동백|꽃길|꽃밭", 2),
    "바다·해변":  (r"바다|해변|해수욕|해안|갯벌|백사장|파도", 2),
    "산·숲·계곡": (r"숲|계곡|폭포|등산|봉우리|능선|휴양림|산림|산책로", 2),
    "역사·문화":  (r"역사|유적|문화재|사적|왕릉|사찰|서원|한옥|국보|보물", 2),
    "체험·먹거리": (r"체험|먹거리|맛집|시장|특산|음식", 2),
    "축제·야경":  (r"축제|야경|조명|불빛|야간", 2),
    "겨울 여행":  (r"눈꽃|설경|스키|썰매|얼음", 1),
}

MANUAL_FILE = HERE / "수동_태그보완.csv"


def intro_text(document):
    """문서에서 '소개:' 줄과 '체험:' 줄만 꺼냄 (위치·날씨·주변시설 줄은 테마와 상관없어서 뺌)"""
    lines = str(document).split("\n")
    return " ".join(l for l in lines if l.startswith("소개:") or l.startswith("체험:"))


def split_tags(text):
    """'산·숲·계곡, 단풍' → ['산·숲·계곡', '단풍']"""
    if pd.isna(text) or not str(text).strip():
        return []
    return [t.strip() for t in str(text).split(",") if t.strip()]


def main():
    rag = read_sheet("rag_문서")
    manual = pd.read_csv(MANUAL_FILE, encoding="utf-8-sig") if MANUAL_FILE.exists() else pd.DataFrame(columns=["spot", "추가테마", "근거"])

    rows = []
    for r in rag.itertuples(index=False):
        tags = split_tags(r.테마)
        added = []                                   # 무엇을 왜 더했는지 기록 (발표 때 설명용)
        body = intro_text(r.document)

        # ② 자동 보완: 본문에 단어가 기준 횟수 이상 나오면
        for theme, (pattern, need) in BODY_WORDS.items():
            if theme in tags:
                continue
            hits = re.findall(pattern, body)
            if len(hits) >= need:
                tags.append(theme)
                added.append(f"{theme}(자동: {', '.join(sorted(set(hits)))})")

        # ③ 수동 보완
        for m in manual[manual["spot"] == r.spot].itertuples(index=False):
            if m.추가테마 not in tags:
                tags.append(m.추가테마)
                added.append(f"{m.추가테마}(수동: {m.근거})")

        rows.append({
            "spot_id": r.spot_id, "spot": r.spot, "region": r.region, "시군구": r.시군구,
            "원래테마": r.테마, "보완테마": ", ".join(tags), "보완내역": " / ".join(added),
            "제철달": r.제철달, "실내": r.실내, "무료": r.무료, "주차가능": r.주차가능,
            "반려동물가능": r.반려동물가능, "휠체어가능": r.휠체어가능, "유모차대여": r.유모차대여,
        })

    meta = pd.DataFrame(rows)
    meta.to_csv(META_FILE, index=False, encoding="utf-8-sig")

    # ── 결과 요약 출력 ──
    before = rag["테마"].apply(split_tags).explode().value_counts()
    after = meta["보완테마"].apply(split_tags).explode().value_counts()
    print("테마별 관광지 수 (보완 전 → 후)")
    for t in after.index:
        print(f"  {t:8s} {before.get(t, 0):4d} → {after[t]:4d}")
    print(f"\n태그가 하나라도 추가된 관광지: {(meta['보완내역'] != '').sum()}곳")
    gb = meta[(meta["region"] == "경북") & meta["보완테마"].str.contains("단풍")]
    print(f"\n경북 '단풍' 관광지: {len(gb)}곳")
    for r in gb.itertuples():
        print(f"  - {r.spot}: {r.보완내역 or '원래 태그'}")
    print(f"\n저장: {META_FILE}")


if __name__ == "__main__":
    main()
