# ============================================================================
#  공통.py — 팀원 모두가 같이 쓰는 약속 (이 파일은 고치지 않기!)
# ============================================================================
#
#  모델 코드는 각자 마음대로 짜되, 아래 3가지만 이 파일의 함수로 하면
#  나중에 '결과_합치기.py' 로 모두의 결과를 한 번에 비교하고 합칠 수 있어요.
#
#     ① 데이터 읽기 : load_data()
#     ② 채점        : evaluate_cls() (분류)  /  evaluate_reg() (회귀)
#     ③ 결과 저장   : save_result()
#
#  [내 코드에서 쓰는 법] 내 파일을 이 파일과 같은 폴더(2_코드\머신러닝)에 두고, 맨 위에
#     from 공통 import load_data, evaluate_cls, evaluate_reg, save_result, X_COLS
#
#  [처음 보는 말]
#     함수(def)  : 여러 줄의 코드를 묶어서 이름을 붙인 것. 이름() 으로 불러서 씀
#     return     : 함수가 일을 마치고 돌려주는 값
#     표         : 엑셀 시트처럼 줄과 칸이 있는 데이터 (pandas 의 DataFrame)
# ============================================================================

from pathlib import Path
from datetime import datetime
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

HERE = Path(__file__).parent                                      # 이 파일이 있는 폴더 (2_코드/머신러닝)
# 머신러닝·RAG 공통 최종 파일 (19_최종_전처리.py 결과). 없으면 예전 전처리 파일을 찾음
TEAM = HERE.resolve().parents[1]                                  # D:\team_project
DATA_FILE = TEAM / "3_결과" / "최종데이터" / "최종_ML_RAG_데이터.xlsx"
if not DATA_FILE.exists():
    DATA_FILE = TEAM / "3_결과" / "전처리_결과_한파일.xlsx"
RESULT_DIR = HERE / "결과"                                        # 모두의 결과가 모이는 폴더

# 힌트(X) 30칸 — 모두 똑같이 씀 (엑셀 '칸설명' 시트에서 '힌트 X' 인 칸)
# (visitors, score 는 정답을 만든 재료라서 넣으면 '커닝'이 됨 → 넣지 않기)
X_COLS = ["m_sin", "m_cos",                                          # 달
          "photo_share", "flower", "autumn", "snow", "beach",        # 사진
          "kw_nature", "kw_culture", "kw_flower", "kw_winter",       # 테마 키워드
          "kw_sea", "kw_activity", "kw_foliage", "kw_festival",
          "text_month", "text_season", "in_season",                  # 소개글·제철
          "temp", "rain", "sun", "snow_days",                        # 날씨
          "temp_gap", "temp_trend", "temp_rel", "rain_per_day", "sun_per_day",
          "hot_month", "cold_month", "heavy_rain"]

# 추가 힌트 31칸 (최종 파일에만 있음). 써 보려면 X_COLS + X_COLS_NEW 로 학습
# 검색 관심도는 학습 기간(2021~2023) 평균만 써서 미래 정보가 섞이지 않음
X_COLS_NEW = ["lat", "lon", "n_photos", "is_indoor", "is_free", "has_parking", "pet_ok", "wheelchair_ok", "stroller_ok",
              "near_parking", "near_toilet", "near_festival", "cnctr_30d", "cnctr_estimated",
              "cat_NA", "cat_HS", "cat_VE", "cat_EX", "cat_LS", "cat_SH",
              "theme_nature", "theme_culture", "theme_flower", "theme_winter", "theme_sea", "theme_activity",
              "theme_foliage", "theme_festival", "search_month_avg", "search_peak_month", "festival_in_month"]


# ============================================================================
# ① 데이터 읽기
# ============================================================================
def load_data():
    """엑셀에서 train, test, predict 세 표를 읽어서 돌려줌

    train   : 학습용 (2021~2023년, 정답 있음)
    test    : 시험용 (2024~2025년, 정답 있음)
    predict : 점수 매길 표 (297곳 × 12달, 정답 없음)

    [쓰는 법]
        train, test, predict = load_data()
    """
    file = DATA_FILE
    if not file.exists():                            # 엑셀을 이 폴더에 복사해 둔 경우
        file = HERE / "최종_ML_RAG_데이터.xlsx"
    print("[공통] 데이터 파일:", file)

    train = pd.read_excel(file, sheet_name="train")
    test = pd.read_excel(file, sheet_name="test")
    predict = pd.read_excel(file, sheet_name="predict")

    print("[공통] 학습", len(train), "줄 / 시험", len(test), "줄 / 예측표", len(predict), "줄")
    return train, test, predict


# ============================================================================
# ② 채점 — 분류
# ============================================================================
def evaluate_cls(y_true, y_pred, y_prob):
    """분류 모델(추천 1 / 아님 0) 성적을 계산해서 딕셔너리로 돌려줌

    y_true : 진짜 정답         → test["label"]
    y_pred : 내 모델의 답(0/1) → model.predict(test[X_COLS])
    y_prob : 1일 확률(0~1)     → model.predict_proba(test[X_COLS])[:, 1]

    [쓰는 법]
        scores = evaluate_cls(test["label"], 내_예측, 내_확률)
    """
    scores = {}
    scores["정확도"] = round(accuracy_score(y_true, y_pred), 3)                     # 전체 중 맞힌 비율
    scores["정밀도"] = round(precision_score(y_true, y_pred, zero_division=0), 3)   # '추천'이라 한 것 중 진짜 추천
    scores["재현율"] = round(recall_score(y_true, y_pred), 3)                       # 진짜 추천 중 찾아낸 비율
    scores["F1"] = round(f1_score(y_true, y_pred), 3)                               # 정밀도·재현율의 균형 (클수록 좋음)
    scores["AUC"] = round(roc_auc_score(y_true, y_prob), 3)                         # 0.5=찍기, 1=완벽

    print("[공통] 분류 성적 → F1", scores["F1"], "/ AUC", scores["AUC"],
          "   (기준: F1 0.670 / AUC 0.848)")
    return scores


# ============================================================================
# ② 채점 — 회귀
# ============================================================================
def evaluate_reg(y_true, y_pred):
    """회귀 모델(붐빔 점수 0~100) 성적을 계산해서 딕셔너리로 돌려줌

    y_true : 진짜 점수         → test["score"]
    y_pred : 내 모델의 점수    → model.predict(test[X_COLS])

    [쓰는 법]
        scores = evaluate_reg(test["score"], 내_예측)
    """
    scores = {}
    scores["MAE"] = round(mean_absolute_error(y_true, y_pred), 3)          # 평균 몇 점 틀렸나 (작을수록 좋음)
    scores["RMSE"] = round(mean_squared_error(y_true, y_pred) ** 0.5, 3)   # 크게 틀린 것에 벌점 더 (작을수록 좋음)
    scores["R2"] = round(r2_score(y_true, y_pred), 3)                      # 0=찍기 수준, 1=완벽

    # 예상 점수 70점 이상을 '추천'으로 보면 F1 이 얼마인지 (분류와 비교용)
    true_yes = pd.Series(y_true).values >= 70
    pred_yes = pd.Series(y_pred).values >= 70
    scores["F1(70점↑)"] = round(f1_score(true_yes, pred_yes), 3)

    print("[공통] 회귀 성적 → MAE", scores["MAE"], "점 / R²", scores["R2"],
          "   (기준: MAE 15.8 / R² 0.467)")
    return scores


# ============================================================================
# ③ 결과 저장
# ============================================================================
def save_result(name, model_name, task, scores, predict, values, memo=""):
    """성적 1줄과 297곳 × 12달 예측값을 '결과' 폴더에 파일로 저장

    name       : 내 이름                 예) "홍길동"
    model_name : 모델 이름               예) "랜덤포레스트"
    task       : "분류" 또는 "회귀"
    scores     : evaluate_cls() 나 evaluate_reg() 가 돌려준 것
    predict    : load_data() 의 세 번째 표
    values     : predict 표에 대한 내 모델의 값
                   분류 → 추천 확률   model.predict_proba(predict[X_COLS])[:, 1]
                   회귀 → 예상 점수   model.predict(predict[X_COLS])
    memo       : 설정이나 메모 (안 적어도 됨)   예) "나무 500개, 깊이 8"
    """
    RESULT_DIR.mkdir(exist_ok=True)                        # '결과' 폴더가 없으면 만들기
    tag = name + "_" + model_name + "_" + task             # 예) 홍길동_랜덤포레스트_분류

    # (1) 성적 파일: 결과/성적_홍길동_랜덤포레스트_분류.csv
    row = {}
    row["시각"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    row["이름"] = name
    row["모델"] = model_name
    row["종류"] = task
    for key in scores:                                     # 성적들을 하나씩 옮겨 담기
        row[key] = scores[key]
    row["메모"] = memo
    score_table = pd.DataFrame([row])                      # 딕셔너리 1개 → 1줄짜리 표
    score_table.to_csv(RESULT_DIR / ("성적_" + tag + ".csv"), index=False, encoding="utf-8-sig")

    # (2) 예측 파일: 결과/예측_홍길동_랜덤포레스트_분류.csv
    if len(values) != len(predict):                        # 개수가 다르면 잘못 예측한 것
        print("[공통] 오류! 예측값 개수가 predict 표와 달라요. predict[X_COLS] 로 예측했는지 확인하세요.")
        return
    out = predict[["spot_id", "spot", "region", "month"]].copy()
    out["value"] = values
    out["value"] = out["value"].round(4)
    out.to_csv(RESULT_DIR / ("예측_" + tag + ".csv"), index=False, encoding="utf-8-sig")

    print("[공통] 저장 완료 → 결과 폴더의 성적_" + tag + ".csv, 예측_" + tag + ".csv")
