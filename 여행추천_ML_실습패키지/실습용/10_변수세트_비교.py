# 서비스용 core 4개 및 실험용 모델 비교
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, cross_val_score

train, test, predict = load_data()
# full_61은 최신 수집 정보가 과거 데이터에 결합되어 있을 수 있어 참고 실험만 합니다.
manifest = pd.read_excel(DATA_FILE, sheet_name="feature_manifest")
full_cols = manifest.loc[manifest["role"].isin(["core", "profile_experimental", "profile_theme", "full_61_only"]), "column"].tolist()
sets = {"core": X_COLS_CORE, "profile_experimental": X_COLS, "profile_theme": X_COLS_THEME,
        "legacy_30": X_COLS_30, "full_61": full_cols}
# 시험 성적에 따라 서비스용 모델을 고르지 않습니다. core를 기본으로 고정합니다.
RESULT.mkdir(exist_ok=True)
summary = []
for set_name, cols in sets.items():
    validate_features(cols, train, test, predict)
    # ===== 실습 1: 직접 작성할 부분 =====
    # 큰 힌트: 각 변수세트 cols로 train/test/predict에서 X 추출
    # 큰 힌트: y_train, y_test는 score로 지정
    raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
    # ===== 실습 끝 =====
    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=3, random_state=42, n_jobs=2)
    # ===== 실습 2: 직접 작성할 부분 =====
    # 큰 힌트: 모델 fit
    # 큰 힌트: 시험과 예측표에 predict 실행
    # 큰 힌트: evaluate_reg로 시험 성적 계산
    raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
    # ===== 실습 끝 =====
    memo = "서비스 기본" if set_name == "core" else ("누수 위험 참고만" if set_name in ("legacy_30", "full_61") else "평년 기후/테마 수집 시점 미검증 실험")
    save_result(RESULT, "RF_" + set_name, "회귀", cols, model, test, predict, scores, test_value, future_value, memo=memo)
    summary.append({"세트": set_name, "n_features": len(cols), **scores, "판정": memo})
# 새 관광지에 대한 일반화 검증: 3개 그룹으로 나눠 관광지 번호가 겹치지 않도록 함
# ===== 실습 3: 직접 작성할 부분 =====
# 큰 힌트: GroupKFold(n_splits=3) 생성
# 큰 힌트: cross_val_score에 core RF, train[X_COLS_CORE], train[score], groups=train[spot_id], cv, scoring="neg_mean_absolute_error" 전달
# 큰 힌트: 음수를 다시 양수로 바꾸기
raise NotImplementedError("실습 3: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print("core 관광지 그룹 검증 MAE:", group_mae, "평균:", group_mae.mean())
pd.DataFrame(summary).to_csv(RESULT / "변수세트_비교.csv", index=False, encoding="utf-8-sig")
pd.DataFrame({"fold": [1, 2, 3], "MAE": group_mae}).to_csv(RESULT / "core_관광지그룹검증.csv", index=False, encoding="utf-8-sig")
# 추가 비교: 엑셀의 다른 모델 HistGradientBoosting을 실험용 24개로 실행
hist = HistGradientBoostingRegressor(max_iter=100, random_state=42)
hist.fit(train[X_COLS], train["score"])
p = hist.predict(test[X_COLS]); v = hist.predict(predict[X_COLS])
save_result(RESULT, "HistGradientBoosting", "회귀", X_COLS, hist, test, predict, evaluate_reg(test["score"], p), p, v, memo="profile_experimental; 실험")
