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
    # 정답 1: 각 변수세트 cols로 train/test/predict에서 X 추출 / y_train, y_test는 score로 지정
    X_train, y_train = train[cols], train["score"]
    X_test, y_test = test[cols], test["score"]
    X_predict = predict[cols]
    # 정답 끝
    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=3, random_state=42, n_jobs=2)
    # 정답 2: 모델 fit / 시험과 예측표에 predict 실행 / evaluate_reg로 시험 성적 계산
    model.fit(X_train, y_train)
    test_value = model.predict(X_test)
    future_value = model.predict(X_predict)
    scores = evaluate_reg(y_test, test_value)
    # 정답 끝
    memo = "서비스 기본" if set_name == "core" else ("누수 위험 참고만" if set_name in ("legacy_30", "full_61") else "평년 기후/테마 수집 시점 미검증 실험")
    save_result(RESULT, "RF_" + set_name, "회귀", cols, model, test, predict, scores, test_value, future_value, memo=memo)
    summary.append({"세트": set_name, "n_features": len(cols), **scores, "판정": memo})
# 새 관광지에 대한 일반화 검증: 3개 그룹으로 나눠 관광지 번호가 겹치지 않도록 함
# 정답 3: GroupKFold(n_splits=3) 생성 / cross_val_score에 core RF, train[X_COLS_CORE], train[score], groups=train[spot_id], cv, scoring="neg_mean_absolute_error" 전달 / 음수를 다시 양수로 바꾸기
group_cv = GroupKFold(n_splits=3)
group_mae = -cross_val_score(RandomForestRegressor(n_estimators=60, min_samples_leaf=3, random_state=42, n_jobs=2),
    train[X_COLS_CORE], train["score"], groups=train["spot_id"], cv=group_cv, scoring="neg_mean_absolute_error")
# 정답 끝
print("core 관광지 그룹 검증 MAE:", group_mae, "평균:", group_mae.mean())
pd.DataFrame(summary).to_csv(RESULT / "변수세트_비교.csv", index=False, encoding="utf-8-sig")
pd.DataFrame({"fold": [1, 2, 3], "MAE": group_mae}).to_csv(RESULT / "core_관광지그룹검증.csv", index=False, encoding="utf-8-sig")
# 추가 비교: 엑셀의 다른 모델 HistGradientBoosting을 실험용 24개로 실행
hist = HistGradientBoostingRegressor(max_iter=100, random_state=42)
hist.fit(train[X_COLS], train["score"])
p = hist.predict(test[X_COLS]); v = hist.predict(predict[X_COLS])
save_result(RESULT, "HistGradientBoosting", "회귀", X_COLS, hist, test, predict, evaluate_reg(test["score"], p), p, v, memo="profile_experimental; 실험")
