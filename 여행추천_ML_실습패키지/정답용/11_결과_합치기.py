# 모델 결과 취합 + 상대수요 점수 서비스 연결
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from 공통 import *

RESULT = Path(__file__).resolve().parent / "결과"

# 각 모델의 성적 파일을 모두 모으기. 정답용/실습용 결과는 서로 섞이지 않습니다.
paths = sorted(RESULT.glob("성적_*.csv"))
if not paths:
    raise FileNotFoundError("먼저 02~10의 코드를 실행하세요.")
# 정답 1: 반복문 또는 리스트 내포로 모든 성적 CSV를 pd.read_csv / pd.concat(..., ignore_index=True)로 행 결합
tables = [pd.read_csv(path) for path in paths]
scores = pd.concat(tables, ignore_index=True)
# 정답 끝
# 정답 2: 종류가 회귀인 행 선택 후 MAE 오름차순 / 분류 행은 AUC 내림차순 / 두 표 각각 저장
reg = scores.loc[scores["종류"] == "회귀"].sort_values("MAE")
cls = scores.loc[scores["종류"] == "분류"].sort_values("AUC", ascending=False) if "AUC" in scores else pd.DataFrame()
reg.to_csv(RESULT / "회귀_비교.csv", index=False, encoding="utf-8-sig")
cls.to_csv(RESULT / "분류_비교.csv", index=False, encoding="utf-8-sig")
# 정답 끝
print(reg[["모델", "MAE", "R2"]].to_string(index=False))
if not cls.empty: print(cls[["모델", "F1", "AUC"]].to_string(index=False))
# 서비스용 모델은 시험 순위와 무관하게 사전에 지정된 core를 사용합니다.
path = RESULT / "예측_RF_core.csv"
if not path.exists():
    print("서비스용 예측을 만들려면 10번을 실행하세요.")
else:
    # 정답 3: core 예측 CSV 읽기 / 관광지별 한적한순위 1~3 필터 / spot_id, 순위, month 순으로 정렬 후 CSV에 저장
    core = pd.read_csv(path)
    quiet = core.loc[core["관광지내_한적한순위"] <= 3].sort_values(["spot_id", "관광지내_한적한순위", "month"])
    quiet.to_csv(RESULT / "서비스용_관광지별_저수요월.csv", index=False, encoding="utf-8-sig")
    # 정답 끝
    print("서비스용: 관광지 내부의 상대적 저수요 월. 관광지 사이 절대 혼잡 비교 금지.")
