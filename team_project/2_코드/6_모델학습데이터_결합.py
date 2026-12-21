# ============================================================================
#  STEP 6. 정답 + 힌트(사진·날씨·달)를 한 표로 합치기 → 머신러닝에 바로 넣을 표
# ============================================================================
#  만드는 파일:
#     3_결과/6_학습데이터.csv : 정답이 있는 줄 (학습·시험용)
#     3_결과/6_예측용_표.csv  : 297곳 × 12달 (학습 뒤 점수를 매길 표, 정답 없음)
#
#  주의(커닝 금지): 방문객 수(visitors)와 점수(score)는 정답을 만든 재료라서
#                  힌트 칸(X)에 넣으면 안 돼요. 확인용으로만 남겨 둡니다.
#
#  [실행] 2_코드 폴더에서:  python 6_모델학습데이터_결합.py
# ============================================================================

from pathlib import Path
import numpy as np
import pandas as pd

AFTER = Path(__file__).parent.parent / "3_결과"

labels = pd.read_csv(AFTER / "5_정답.csv")
spots = pd.read_csv(AFTER / "3_관광지_위치_관측소.csv")
photo_month = pd.read_csv(AFTER / "2_월별_사진비율.csv")
normal = pd.read_csv(AFTER / "4_평년_날씨.csv")

# 머신러닝에 넣을 힌트(X) 11칸
HINTS = ["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach",
         "temp", "rain", "sun", "snow_days"]


def add_hints(table):
    """spot_id 와 month 칸이 있는 표에 힌트 칸들을 붙여서 돌려줌"""
    # 관광지 정보 붙이기 (지역, 관측소, 목적별 사진 비율)
    t = table.merge(spots[["spot_id", "region", "station_id",
                           "flower", "autumn", "snow", "beach"]], on="spot_id")
    # 그 달 사진 비율 붙이기
    t = t.merge(photo_month[["spot_id", "month", "photo_share"]], on=["spot_id", "month"])
    # 그 달 평년 날씨 붙이기 (how="left" : 날씨가 없어도 줄을 지우지 않기)
    t = t.merge(normal, on=["station_id", "month"], how="left")
    # 달을 원 위의 점(sin, cos)으로 바꾸기
    #   그냥 1~12 숫자면 12월과 1월이 멀어 보이지만, 원 위에서는 바로 옆이에요
    t["m_sin"] = np.sin(2 * np.pi * t["month"] / 12).round(4)
    t["m_cos"] = np.cos(2 * np.pi * t["month"] / 12).round(4)
    return t


# ============================================================================
# ① 학습용 표 (정답 있음)
# ============================================================================
ml = add_hints(labels)
ml = ml[["spot_id", "spot", "region", "year", "month"] + HINTS + ["visitors", "score", "label"]]
ml.to_csv(AFTER / "6_학습데이터.csv", index=False, encoding="utf-8-sig")


# ============================================================================
# ② 점수 매길 표 (모든 관광지 × 12달, 정답 없음)
# ============================================================================
grid_rows = []
for spot_id in spots["spot_id"]:            # 관광지 한 곳씩
    for month in range(1, 13):              # 1월 ~ 12월
        grid_rows.append([spot_id, month])
grid = pd.DataFrame(grid_rows, columns=["spot_id", "month"])

grid = add_hints(grid)
grid = grid.merge(spots[["spot_id", "spot"]], on="spot_id")       # 관광지 이름 붙이기
grid = grid[["spot_id", "spot", "region", "month"] + HINTS]
grid.to_csv(AFTER / "6_예측용_표.csv", index=False, encoding="utf-8-sig")


# ============================================================================
# 확인
# ============================================================================
train_rows = ml[(ml["year"] >= 2021) & (ml["year"] <= 2023)]
test_rows = ml[(ml["year"] >= 2024) & (ml["year"] <= 2025)]
print("학습표:", ml.shape, "/ 힌트 빈칸:", ml[HINTS].isna().sum().sum())
print("학습(2021~23):", len(train_rows), "줄 / 시험(2024~25):", len(test_rows), "줄")
print("예측표:", grid.shape, "/ 힌트 빈칸:", grid[HINTS].isna().sum().sum())
print(ml.head(3))
