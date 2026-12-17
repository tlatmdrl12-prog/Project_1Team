# 신뢰 가능한 본인 모델만 로드. 학습하지 않고 예측하는 예제입니다.
from 공통 import *
folder = HERE / "정답용" / "결과"
path = folder / "모델_RF_core.joblib"
if not path.exists():
    raise FileNotFoundError("전체_실행.py 또는 정답용/10_변수세트_비교.py를 먼저 실행하세요.")
bundle = joblib.load(path)
_, _, predict = load_data()
cols = bundle["features"]
validate_features(cols, predict)
result = predict[ID_COLS].copy()
result["상대방문수요"] = bundle["model"].predict(predict[cols])
print(result.head(10).to_string(index=False))
result.to_csv(folder / "재사용_예측_core.csv", index=False, encoding="utf-8-sig")
