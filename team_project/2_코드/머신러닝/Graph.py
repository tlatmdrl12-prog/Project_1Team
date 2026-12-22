import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ==========================================
# 1. 엑셀 파일 경로 설정
# ==========================================

file_path = Path(
    r"C:\Project_1Team\team_project\3_결과\최종데이터\최종_ML_RAG_결과_v3.xlsx"
)

# 파일 존재 여부 확인
if not file_path.is_file():
    raise FileNotFoundError(
        f"엑셀 파일을 찾을 수 없습니다: {file_path}"
    )

# ==========================================
# 2. 엑셀 데이터 불러오기
# ==========================================

df = pd.read_excel(
    file_path,
    sheet_name="ML_DT_RF_재비교"
)

print(df.head())
print(df.columns.tolist())

# ==========================================
# 3. 그래프 스타일 설정
# ==========================================

sns.set_theme(style="whitegrid")

# 한글 깨짐 방지
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# ==========================================
# 4. 모델명 및 검증 방식 간소화
# ==========================================

df["모델"] = df["모델"].replace({
    "DecisionTree(팀 CV 최적)": "Decision Tree",
    "RandomForest(팀 CV 최적)": "Random Forest"
})

df["검증방식"] = df["검증방식"].replace({
    "① 연도 분할(21~23→24~25)": "연도 분할",
    "② 무작위 KFold(5)": "무작위 KFold",
    "③ 관광지 그룹 KFold(5)": "관광지 그룹 KFold"
})

# 모델 출력 순서
model_order = [
    "Decision Tree",
    "Random Forest"
]

# 검증 방식 출력 순서
validation_order = [
    "연도 분할",
    "무작위 KFold",
    "관광지 그룹 KFold"
]

# 모델별 색상 설정
colors = {
    "Decision Tree": "#4E79A7",
    "Random Forest": "#59A14F"
}

# ==========================================
# 5. 평가 지표 설정
# ==========================================

metrics = [
    ("MAE", "MAE - 평균 절대 오차", "낮을수록 우수"),
    ("RMSE", "RMSE - 평균 제곱근 오차", "낮을수록 우수"),
    ("R2", "R² - 결정계수", "높을수록 우수"),
    ("F1_70점", "F1-score - 70점 기준", "높을수록 우수")
]

# ==========================================
# 6. 2 × 2 그래프 생성
# ==========================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(18, 12)
)

for ax, (metric, title, direction) in zip(
    axes.flatten(), metrics
):

    sns.barplot(
        data=df,
        x="검증방식",
        y=metric,
        hue="모델",
        order=validation_order,
        hue_order=model_order,
        palette=colors,
        errorbar=None,
        ax=ax
    )

    # 막대 위에 실제 수치 표시
    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.3f",
            padding=4,
            fontsize=10
        )

    # 그래프 제목
    ax.set_title(
        f"{title}\n({direction})",
        fontsize=16,
        fontweight="bold",
        pad=15
    )

    ax.set_xlabel("")
    ax.set_ylabel(metric, fontsize=12)

    # Y축 범위 설정
    if metric == "R2":
        ax.set_ylim(
            min(-0.08, df[metric].min() - 0.05),
            0.8
        )

    elif metric == "F1_70점":
        ax.set_ylim(0, 1.0)

    else:
        ax.set_ylim(
            0,
            df[metric].max() * 1.2
        )

    # 0 기준선
    ax.axhline(
        0,
        color="black",
        linewidth=0.8
    )

    ax.tick_params(axis="x", labelsize=11)
    ax.grid(axis="x", visible=False)

    # 개별 범례 제거
    if ax.get_legend() is not None:
        ax.get_legend().remove()

# ==========================================
# 7. 전체 제목 및 공통 범례
# ==========================================

fig.suptitle(
    "검증 방식에 따른 머신러닝 모델 성능 비교",
    fontsize=24,
    fontweight="bold"
)

handles, labels = axes[0, 0].get_legend_handles_labels()

fig.legend(
    handles,
    labels,
    loc="lower center",
    ncol=2,
    fontsize=13,
    frameon=False
)

plt.tight_layout(
    rect=[0, 0.06, 1, 0.93]
)

# ==========================================
# 8. 이미지 저장 및 출력
# ==========================================

save_path = file_path.parent / "ML_DT_RF_성능비교.png"

plt.savefig(
    save_path,
    dpi=300,
    bbox_inches="tight"
)

print(f"그래프 저장 완료: {save_path}")

plt.show()