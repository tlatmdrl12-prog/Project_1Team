# ============================================================================
#  STEP 2. 사진 목록 → 관광지 표 + 달별 사진 비율
# ============================================================================
#  읽는 파일 : 1_원본/관광공사_관광사진목록.csv  (사진 1장 = 1줄)
#  만드는 파일:
#     3_결과/2_관광지_사진비율.csv : 관광지 297곳, 꽃·단풍·설경·바다 사진 비율
#     3_결과/2_월별_사진비율.csv   : 관광지 × 12달, 그 달에 찍힌 사진 비율
#
#  [실행] 2_코드 폴더에서:  python 2_사진_정리.py
# ============================================================================

from pathlib import Path
import pandas as pd

DATA = Path(__file__).parent.parent / "1_원본"
AFTER = Path(__file__).parent.parent / "3_결과"

photos = pd.read_csv(DATA / "관광공사_관광사진목록.csv", dtype={"galPhotographyMonth": str})

# 촬영월 '200704' 의 4~5번째 글자 '04' → 숫자 4
photos["month"] = photos["galPhotographyMonth"].str[4:6].astype(int)

# 사진 제목 + 검색어를 한 문장으로 붙이기 (빈칸은 "" 로 바꿔서)
text = photos["galTitle"].fillna("") + " " + photos["galSearchKeyword"].fillna("")

# 낱말이 들어 있으면 True, 없으면 False   ( | 는 '또는' 이라는 뜻 )
photos["flower"] = text.str.contains("벚꽃|유채|철쭉|진달래|코스모스|매화|꽃밭|꽃길|튤립|수국")
photos["autumn"] = text.str.contains("단풍")
photos["snow"] = text.str.contains("설경|눈꽃|상고대|설산")
photos["beach"] = text.str.contains("해수욕|해변|바다|물놀이")


# ============================================================================
# ① 관광지 표: 사진 수, 목적별 사진 비율(0~1)
# ============================================================================
group = photos.groupby(["tourist_spot", "region"])      # 관광지(이름+지역)별로 묶기

# True/False 의 평균 = True 의 비율.  예) [True, False, False, True] 평균 → 0.5
spots = group[["flower", "autumn", "snow", "beach"]].mean().round(3).reset_index()
spots["n_photos"] = group["galContentId"].count().values       # 관광지별 사진 수
spots["photo_url"] = group["galWebImageUrl"].first().values    # 관광지별 첫 사진 주소
spots = spots.rename(columns={"tourist_spot": "spot"})         # 칸 이름 바꾸기
spots["spot_id"] = range(1, len(spots) + 1)                    # 관광지 번호 1, 2, 3, ...
spots = spots[["spot_id", "spot", "region", "n_photos",
               "flower", "autumn", "snow", "beach", "photo_url"]]   # 칸 순서 정리


# ============================================================================
# ② 달별 사진 비율: 이 관광지 사진 중 몇 %가 그 달에 찍혔나
# ============================================================================
# 공모전 사진은 '찍은 달'이 아니라 '접수한 달'일 수 있어서 뺌  ( ~ 는 '아닌 것' )
is_contest = photos["galSearchKeyword"].fillna("").str.contains("공모전")
p = photos[~is_contest]

# (관광지, 달) 마다 사진 수 세기 → 딕셔너리로.  예) {("남산", 4): 3, ...}
count = p.groupby(["tourist_spot", "month"]).size().to_dict()

rows = []       # 결과 줄들을 모을 리스트
for i in spots.index:                        # 관광지 한 곳씩
    spot_id = spots.loc[i, "spot_id"]
    spot = spots.loc[i, "spot"]

    # 이 관광지의 1~12월 사진 수 (사진이 없는 달은 0)
    month_counts = []
    for month in range(1, 13):
        n = count.get((spot, month), 0)      # 딕셔너리에 없으면 0
        month_counts.append(n + 0.5)         # +0.5 : 사진 없는 달도 비율이 0이 되지 않게
    total = sum(month_counts)

    # 그 달 비율 = 그 달 사진 수 ÷ 전체   (공모전 사진뿐인 곳은 12달 모두 1/12)
    for month in range(1, 13):
        share = month_counts[month - 1] / total
        rows.append([spot_id, spot, month, round(share, 4)])

photo_month = pd.DataFrame(rows, columns=["spot_id", "spot", "month", "photo_share"])   # 리스트 → 표


# ============================================================================
# 저장 + 확인
# ============================================================================
spots.to_csv(AFTER / "2_관광지_사진비율.csv", index=False, encoding="utf-8-sig")
photo_month.to_csv(AFTER / "2_월별_사진비율.csv", index=False, encoding="utf-8-sig")

print("사진:", len(photos), "장 → 관광지:", len(spots), "곳")
print("목적 사진이 10% 넘는 관광지 수:")
for col in ["flower", "autumn", "snow", "beach"]:
    print("  ", col, (spots[col] >= 0.1).sum(), "곳")
print(photo_month.head(12))
