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
# ===== 실습 1: 직접 작성할 부분 =====
# 큰 힌트: 반복문 또는 리스트 내포로 모든 성적 CSV를 pd.read_csv
# 큰 힌트: pd.concat(..., ignore_index=True)로 행 결합
raise NotImplementedError("실습 1: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
# ===== 실습 2: 직접 작성할 부분 =====
# 큰 힌트: 종류가 회귀인 행 선택 후 MAE 오름차순
# 큰 힌트: 분류 행은 AUC 내림차순
# 큰 힌트: 두 표 각각 저장
raise NotImplementedError("실습 2: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
# ===== 실습 끝 =====
print(reg[["모델", "MAE", "R2"]].to_string(index=False))
if not cls.empty: print(cls[["모델", "F1", "AUC"]].to_string(index=False))
# 서비스용 모델은 시험 순위와 무관하게 사전에 지정된 core를 사용합니다.
path = RESULT / "예측_RF_core.csv"
if not path.exists():
    print("서비스용 예측을 만들려면 10번을 실행하세요.")
else:
    # ===== 실습 3: 직접 작성할 부분 =====
    # 큰 힌트: core 예측 CSV 읽기
    # 큰 힌트: 관광지별 한적한순위 1~3 필터
    # 큰 힌트: spot_id, 순위, month 순으로 정렬 후 CSV에 저장
    raise NotImplementedError("실습 3: 이 줄을 지우고 힌트에 맞는 코드를 작성하세요")
    # ===== 실습 끝 =====
    print("서비스용: 관광지 내부의 상대적 저수요 월. 관광지 사이 절대 혼잡 비교 금지.")
