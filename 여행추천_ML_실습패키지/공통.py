# 공통 도구: 변경하지 않아도 모든 실습을 실행할 수 있습니다.
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score,
                             accuracy_score, precision_score, recall_score, f1_score, roc_auc_score)
from sklearn.model_selection import PredefinedSplit

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "데이터" / "최종_ML_RAG_결과(1).xlsx"
X_COLS_CORE = ["m_sin", "m_cos", "lat", "lon"]
WEATHER = ["temp", "rain", "sun", "snow_days", "temp_gap", "temp_trend", "temp_rel",
           "rain_per_day", "sun_per_day", "hot_month", "cold_month", "heavy_rain"]
THEME = ["kw_nature", "kw_culture", "kw_flower", "kw_winter", "kw_sea", "kw_activity",
         "kw_foliage", "kw_festival"]
X_COLS = X_COLS_CORE + WEATHER + THEME  # 기본 실습 24개
X_COLS_THEME = X_COLS_CORE + WEATHER + [c.replace("kw_", "theme_") for c in THEME]
X_COLS_30 = ["m_sin", "m_cos", "photo_share", "flower", "autumn", "snow", "beach"] + THEME + ["text_month", "text_season", "in_season"] + WEATHER
Y_REG = "score"  # 상대 방문수요 점수 (0~100)
Y_CLS = "label"  # score >= 70이면 1
ID_COLS = ["spot_id", "spot", "region", "month"]
FORBIDDEN = {"spot_id", "spot", "region", "year", "month", "visitors", "score", "label", "observed_months", "complete_year"}

def load_data():
    # 파일은 스크립트가 위치한 폴더 기준으로 찾아갑니다.
    with pd.ExcelFile(DATA_FILE) as excel:
        train = pd.read_excel(excel, sheet_name="train")
        test = pd.read_excel(excel, sheet_name="test")
        predict = pd.read_excel(excel, sheet_name="predict")
    # 연간 최고 방문객 수 대비 점수이므로 12개월을 모두 관측한 연도만 이용합니다.
    train = train.loc[train["complete_year"] == 1].reset_index(drop=True)
    test = test.loc[test["complete_year"] == 1].reset_index(drop=True)
    if train.empty or test.empty or predict.empty:
        raise ValueError("학습/시험/예측 데이터가 비어 있습니다.")
    if train.year.max() >= test.year.min():
        raise ValueError("학습 기간과 시험 기간이 겹칩니다.")
    for df in (train, test):
        if not df[Y_REG].between(0, 100).all():
            raise ValueError("score는 0~100이어야 합니다.")
        if not (df[Y_CLS] == (df[Y_REG] >= 70).astype(int)).all():
            raise ValueError("score와 label의 70점 기준이 일치하지 않습니다.")
    print(f"학습 {len(train):,} / 시험 {len(test):,} / 예측 {len(predict):,}행")
    return train, test, predict

def validate_features(cols, *frames):
    if FORBIDDEN.intersection(cols):
        raise ValueError(f"입력 금지 컬럼: {FORBIDDEN.intersection(cols)}")
    if len(cols) != len(set(cols)):
        raise ValueError("중복 독립변수가 있습니다.")
    for df in frames:
        if set(cols) - set(df.columns):
            raise ValueError(f"없는 컬럼: {set(cols) - set(df.columns)}")
        if not np.isfinite(df[cols].to_numpy(dtype=float)).all():
            raise ValueError("독립변수에 결측 또는 무한값이 있습니다.")

def time_cv(train):
    # 학습 2021~2022 / 검증 2023. 시험 2024~2025는 설정 선택에 사용하지 않습니다.
    fold = np.where(train["year"] == train["year"].max(), 0, -1)
    return PredefinedSplit(fold)

def evaluate_reg(y_true, y_pred):
    return {"MAE": mean_absolute_error(y_true, y_pred),
            "RMSE": mean_squared_error(y_true, y_pred) ** 0.5,
            "R2": r2_score(y_true, y_pred),
            "F1_70점": f1_score(np.asarray(y_true) >= 70, np.asarray(y_pred) >= 70, zero_division=0)}

def evaluate_cls(y_true, y_pred, y_prob):
    return {"accuracy": accuracy_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, zero_division=0),
            "recall": recall_score(y_true, y_pred, zero_division=0),
            "F1": f1_score(y_true, y_pred, zero_division=0),
            "AUC": roc_auc_score(y_true, y_prob)}

def save_result(folder, name, task, cols, model, test, predict, scores, test_values, future_values,
                test_prob=None, future_prob=None, memo=""):
    # 성적, 시험 비교, 서비스용 예측, 재사용 모델을 각각 저장합니다.
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    expected = (len(test), len(predict))
    if (len(test_values), len(future_values)) != expected:
        raise ValueError("예측 행 수가 맞지 않습니다.")
    row = {"모델": name, "종류": task, "독립변수수": len(cols), "변수": "|".join(cols),
           "시험행수": len(test), "예측행수": len(predict), **scores, "메모": memo}
    pd.DataFrame([row]).to_csv(folder / f"성적_{name}.csv", index=False, encoding="utf-8-sig")
    out = test[ID_COLS + ["year", "score", "label"]].copy()
    out["예측값"] = test_values
    if test_prob is not None: out["고수요확률"] = test_prob
    if task == "회귀": out["절대오차"] = abs(out["score"] - out["예측값"])
    out.to_csv(folder / f"시험_{name}.csv", index=False, encoding="utf-8-sig")
    out = predict[ID_COLS].copy()
    out["예측값"] = future_values
    if future_prob is not None: out["고수요확률"] = future_prob
    if task == "회귀":
        out["관광지내_한적한순위"] = out.groupby("spot_id")["예측값"].rank(method="min").astype(int)
    out.to_csv(folder / f"예측_{name}.csv", index=False, encoding="utf-8-sig")
    # 신뢰할 수 있는 본인 모델 파일만 joblib.load 하세요.
    bundle = {"model": model, "features": list(cols), "task": task, "target": Y_REG if task == "회귀" else Y_CLS,
              "training_years": [2021, 2022, 2023], "threshold": 70, "memo": memo}
    joblib.dump(bundle, folder / f"모델_{name}.joblib", compress=3)
    if hasattr(model, "feature_importances_"):
        imp = pd.DataFrame({"독립변수": cols, "중요도": model.feature_importances_}).sort_values("중요도", ascending=False)
        imp.to_csv(folder / f"중요도_{name}.csv", index=False, encoding="utf-8-sig")
    print(name, {k: round(v, 4) for k, v in scores.items()})
    print("저장 완료:", folder)
