# ============================================================================
#  공통.py  (쉬운 버전)
# ============================================================================
#  [이 파일은 지금 어떤 상태?]
#   - 팀원 모두가 같이 쓰는 "약속" 파일이에요. 모델 파일들이 전부 이걸 불러 써요.
#   - 하는 일은 딱 3가지예요.
#       ① load_data()     : 엑셀에서 train / test / predict 세 표 읽기
#       ② evaluate_reg()  : 회귀(점수 맞히기) 채점
#          evaluate_cls()  : 분류(추천 1 / 아님 0 맞히기) 채점
#       ③ save_result()   : 성적과 예측값을 '결과' 폴더에 CSV로 저장
#   - 원래 파일과 동작은 똑같고, 설명만 더 쉽게 바꿨어요.
#     (함수 이름·순서·저장 파일 이름은 그대로 → 다른 파일들이 그대로 돌아가요)
#   - [2026-12-17 수정] 최종_ML_RAG_결과.xlsx 기준으로 맞춤 (연습 파일은 고칠 필요 없음)
#       · 데이터 파일 → 3_결과/최종데이터/최종_ML_RAG_결과.xlsx
#       · 12개월이 다 있는 연도(complete_year=1)만 학습/시험에 사용
#       · X_COLS → 결과 파일의 profile_experimental 24칸 (core 4칸 + 평년 날씨 12칸 + 테마 8칸)
#       · 비교 기준 점수 → 결과 파일 model_summary 의 같은 세트 랜덤포레스트 성적
#
#  [먼저 알아둘 말]
#   - 표(DataFrame) : 엑셀 시트처럼 줄(행)과 칸(열)이 있는 데이터
#   - X (힌트)      : 모델이 보고 생각하는 재료  예) 기온, 비, 사진 비율
#   - y (정답)      : 모델이 맞혀야 하는 것      예) score(붐빔 점수), label(추천 여부)
#   - 함수(def)     : 코드 여러 줄을 묶어서 이름 붙인 것. 이름() 으로 불러서 씀
#   - return        : 함수가 일을 끝내고 돌려주는 값
# ============================================================================

from pathlib import Path          # 파일 경로(주소)를 다루는 도구
from datetime import datetime     # 지금 시각을 알려 주는 도구
import pandas as pd               # 표(엑셀 같은 데이터)를 다루는 도구

# 채점에 쓰는 계산기들 (sklearn 이 미리 만들어 둔 것)
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ── 파일 위치 ───────────────────────────────────────────────────────────────
HERE = Path(__file__).parent                                       # 이 파일이 있는 폴더
DATA_FILE = HERE.parent / "3_결과" / "최종데이터" / "최종_ML_RAG_결과.xlsx"   # 데이터 엑셀 위치 (ML_RAG_한번에.py 결과)
RESULT_DIR = HERE / "결과"                                         # 결과가 모일 폴더


# ── 힌트(X) ─────────────────────────────────────────────────────────────────
#  visitors, score 는 정답을 만든 재료라서 넣으면 '커닝'이 됨 → 절대 넣지 않기
#  결과 파일 feature_manifest 시트의 역할 구분을 따름
#   - X_COLS_CORE    : 서비스 기본 4칸 (달 + 위치)  → 월별_추천 '예상붐빔점수'를 만든 세트
#   - X_COLS         : 연습 기본 24칸 = core + 평년 날씨 + 테마(kw_*)  (profile_experimental)
#   - X_COLS_30      : 예전 30칸 (사진·소개글 칸은 수집 시점이 불명확해 결과 파일에선 비교용) → 비교 실험만
X_COLS_CORE = ["m_sin", "m_cos", "lat", "lon"]
X_COLS_30 = [
    # 달 (1월과 12월이 가깝다는 걸 알려 주려고 sin, cos 로 바꾼 값)
    "m_sin", "m_cos",
    # 사진에서 뽑은 정보
    "photo_share", "flower", "autumn", "snow", "beach",
    # 소개글 테마 키워드
    "kw_nature", "kw_culture", "kw_flower", "kw_winter",
    "kw_sea", "kw_activity", "kw_foliage", "kw_festival",
    # 소개글에 나온 달·계절, 제철인지
    "text_month", "text_season", "in_season",
    # 날씨
    "temp", "rain", "sun", "snow_days",
    "temp_gap", "temp_trend", "temp_rel", "rain_per_day", "sun_per_day",
    "hot_month", "cold_month", "heavy_rain",
]
X_COLS = X_COLS_CORE + [
    "temp", "rain", "sun", "snow_days", "temp_gap", "temp_trend", "temp_rel",
    "rain_per_day", "sun_per_day", "hot_month", "cold_month", "heavy_rain",
    "kw_nature", "kw_culture", "kw_flower", "kw_winter", "kw_sea", "kw_activity", "kw_foliage", "kw_festival",
]


# ============================================================================
# ① 데이터 읽기
# ============================================================================
def load_data():
    """엑셀에서 세 표를 읽어서 돌려줌.

    train   : 공부용 (2021~2023년, 정답 있음)
    test    : 시험용 (2024~2025년, 정답 있음)
    predict : 진짜로 점수 매길 표 (297곳 × 12달, 정답 없음)

    쓰는 법:  train, test, predict = load_data()
    """
    file = DATA_FILE
    if not file.exists():                         # 원래 자리에 없으면
        file = HERE / "최종_ML_RAG_결과.xlsx"     # 이 폴더에서 찾아보기

    train = pd.read_excel(file, sheet_name="train")
    test = pd.read_excel(file, sheet_name="test")
    predict = pd.read_excel(file, sheet_name="predict")

    # 12개월이 다 있는 연도만 사용 (빠진 달이 있으면 score 가 왜곡됨 → 결과 파일 '누락연도' 시트)
    if "complete_year" in train.columns:
        train = train[train["complete_year"] == 1].reset_index(drop=True)
        test = test[test["complete_year"] == 1].reset_index(drop=True)

    print("[공통] 학습", len(train), "줄 / 시험", len(test), "줄 / 예측표", len(predict), "줄")
    return train, test, predict


# ============================================================================
# ② 채점 — 분류 (추천 1 / 아님 0)
# ============================================================================
def evaluate_cls(y_true, y_pred, y_prob):
    """분류 모델 성적표를 만들어서 돌려줌.

    y_true : 진짜 정답 (0/1)        → test["label"]
    y_pred : 내 모델이 고른 답 (0/1) → model.predict(X_test)
    y_prob : 내 모델이 본 '1일 확률' → model.predict_proba(X_test)[:, 1]
    """
    scores = {}
    scores["정확도"] = round(accuracy_score(y_true, y_pred), 3)                    # 전체 중 맞힌 비율
    scores["정밀도"] = round(precision_score(y_true, y_pred, zero_division=0), 3)  # '추천'이라 한 것 중 진짜 추천 비율
    scores["재현율"] = round(recall_score(y_true, y_pred), 3)                      # 진짜 추천 중 찾아낸 비율
    scores["F1"] = round(f1_score(y_true, y_pred), 3)                              # 정밀도·재현율 균형 (클수록 좋음)
    scores["AUC"] = round(roc_auc_score(y_true, y_prob), 3)                        # 0.5=찍기, 1=완벽

    print("[공통] 분류 성적 → F1", scores["F1"], "/ AUC", scores["AUC"],
          "   (기준: F1 0.707 / AUC 0.868)")
    return scores


# ============================================================================
# ② 채점 — 회귀 (붐빔 점수 0~100)
# ============================================================================
def evaluate_reg(y_true, y_pred):
    """회귀 모델 성적표를 만들어서 돌려줌.

    y_true : 진짜 점수       → test["score"]
    y_pred : 내 모델의 점수  → model.predict(X_test)
    """
    scores = {}
    scores["MAE"] = round(mean_absolute_error(y_true, y_pred), 3)         # 평균 몇 점 틀렸나 (작을수록 좋음)
    scores["RMSE"] = round(mean_squared_error(y_true, y_pred) ** 0.5, 3)  # 크게 틀리면 벌점 더 (작을수록 좋음)
    scores["R2"] = round(r2_score(y_true, y_pred), 3)                     # 0=찍기 수준, 1=완벽

    # 덤: 70점 이상을 '추천'이라고 보면 F1 이 몇인지 (분류 모델과 비교하려고)
    true_yes = pd.Series(y_true).values >= 70     # 진짜 70점 이상? (True/False)
    pred_yes = pd.Series(y_pred).values >= 70     # 예측 70점 이상? (True/False)
    scores["F1(70점↑)"] = round(f1_score(true_yes, pred_yes), 3)

    print("[공통] 회귀 성적 → MAE", scores["MAE"], "점 / R²", scores["R2"],
          "   (기준: MAE 13.47 / R² 0.570)")
    return scores


# ============================================================================
# ③ 결과 저장
# ============================================================================
def save_result(name, model_name, task, scores, predict, values, memo=""):
    """성적 1줄과 297곳 × 12달 예측값을 '결과' 폴더에 CSV 두 개로 저장.

    name       : 내 이름                예) "홍길동"
    model_name : 모델 이름              예) "랜덤포레스트"
    task       : "분류" 또는 "회귀"
    scores     : evaluate_cls / evaluate_reg 가 돌려준 성적표
    predict    : load_data() 의 세 번째 표
    values     : predict 표에 대한 내 모델의 답
    memo       : 메모 (안 써도 됨)
    """
    RESULT_DIR.mkdir(exist_ok=True)                    # '결과' 폴더가 없으면 만들기
    tag = name + "_" + model_name + "_" + task         # 예) 홍길동_랜덤포레스트_회귀

    # (1) 성적 파일 : 결과/성적_<tag>.csv  (1줄짜리 표)
    row = {
        "시각": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "이름": name,
        "모델": model_name,
        "종류": task,
    }
    for key in scores:                                 # 성적을 하나씩 옮겨 담기
        row[key] = scores[key]
    row["메모"] = memo
    pd.DataFrame([row]).to_csv(RESULT_DIR / ("성적_" + tag + ".csv"),
                               index=False, encoding="utf-8-sig")

    # (2) 예측 파일 : 결과/예측_<tag>.csv
    if len(values) != len(predict):                    # 개수가 다르면 뭔가 잘못된 것
        print("[공통] 오류! 예측값 개수가 predict 표와 달라요. predict[X_COLS] 로 예측했는지 확인하세요.")
        return
    out = predict[["spot_id", "spot", "region", "month"]].copy()   # 어디·몇 월인지 4칸만 복사
    out["value"] = values                                           # 내 모델의 답 붙이기
    out["value"] = out["value"].round(4)
    out.to_csv(RESULT_DIR / ("예측_" + tag + ".csv"), index=False, encoding="utf-8-sig")

    print("[공통] 저장 완료 → 결과 폴더의 성적_" + tag + ".csv, 예측_" + tag + ".csv")
