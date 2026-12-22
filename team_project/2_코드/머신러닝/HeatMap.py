import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


file_path = Path(
    r"C:\Project_1Team\team_project\3_결과\팀_모델_비교.xlsx"
)

# 2. 엑셀 데이터 불러오기
df = pd.read_excel(file_path, sheet_name="회귀_순위")

sns.set_theme(style="white")
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# 비교할 평가 지표
metrics = ["MAE", "RMSE", "R2", "F1(70점↑)"]

scores = df.set_index("모델")[metrics]

# 0~1 사이로 정규화
denom = scores.max() - scores.min()
normalized = (scores - scores.min()) / denom.replace(0, 1)

# 오차 지표는 낮을수록 좋은 방향으로 변경
normalized["MAE"] = 1 - normalized["MAE"]
normalized["RMSE"] = 1 - normalized["RMSE"]

# 모든 모델의 값이 같은 지표는 중간 색상
normalized.loc[:, denom == 0] = 0.5

plt.figure(figsize=(11, 6))

sns.heatmap(
    normalized,
    annot=scores,
    fmt=".3f",
    cmap="Greens",
    linewidths=1,
    vmin=0,
    vmax=1,
    annot_kws={"size": 13},
    cbar_kws={"label": "상대적 모델 성능"}
)

plt.title(
    "머신러닝 모델 성능 비교 히트맵",
    fontsize=18,
    fontweight="bold"
)

plt.xlabel("평가 지표")
plt.ylabel("머신러닝 모델")
plt.yticks(rotation=0)
plt.tight_layout()

plt.savefig("모델_히트맵.png", dpi=300)
plt.show()