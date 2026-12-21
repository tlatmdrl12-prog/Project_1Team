# 결과_합치기.py — 팀원 모두의 결과(결과 폴더의 성적_*.csv, 예측_*.csv)를 한 엑셀 파일로 모으기
# 실행: 2_코드\머신러닝 폴더에서  python 결과_합치기.py
# 저장: 3_결과\팀_모델_비교.xlsx   (예전 4_팀공유\결과_합치기.py 를 이 폴더로 옮긴 것)

from pathlib import Path
import pandas as pd

결과폴더 = Path(__file__).resolve().parent / "결과"
저장파일 = Path(__file__).resolve().parents[2] / "3_결과" / "팀_모델_비교.xlsx"

if not list(결과폴더.glob("성적_*.csv")):
    raise SystemExit("결과 폴더에 성적 파일이 없습니다. 먼저 RandomForest_CV.py 같은 모델 파일을 실행하세요.")

# 1. 성적 파일 모두 읽기 → 한 표로 합치기
성적들 = []
for 파일 in 결과폴더.glob("성적_*.csv"):
    표 = pd.read_csv(파일)
    표["파일이름"] = 파일.stem.replace("성적_", "")   # 예) 1팀_KNN_회귀
    성적들.append(표)
성적 = pd.concat(성적들)

회귀 = 성적[성적["종류"] == "회귀"].sort_values("MAE")   # MAE 작을수록 좋음
print("[회귀 순위]")
print(회귀[["이름", "모델", "MAE", "R2"]])

# 2. 예측 파일 모두 읽기 → 297곳 × 12달 표에 모델마다 한 칸씩 붙이기
예측 = None
for 파일 in 결과폴더.glob("예측_*.csv"):
    표 = pd.read_csv(파일)
    표 = 표.rename(columns={"value": 파일.stem.replace("예측_", "")})
    if 예측 is None:
        예측 = 표
    else:
        예측 = 예측.merge(표, on=["spot_id", "spot", "region", "month"])

# 3. 회귀 1등 모델로 최종 예측표 만들기
최종 = 예측[["spot_id", "spot", "region", "month"]].copy()
회귀1등 = 회귀["파일이름"].iloc[0]
최종["예상점수"] = 예측[회귀1등].round(1)
최종["추천"] = (최종["예상점수"] >= 60).astype(int)     # 60점 이상이면 추천
print("회귀 1등:", 회귀1등)

# 4. 달마다 상위 5곳 뽑기 (RAG 에 넘길 후보)
TOP5 = 최종.sort_values(["month", "예상점수"], ascending=[True, False]).groupby("month").head(5)

# 5. 엑셀 한 파일로 저장
with pd.ExcelWriter(저장파일) as 엑셀:
    회귀.to_excel(엑셀, sheet_name="회귀_순위", index=False)
    예측.to_excel(엑셀, sheet_name="모든_예측", index=False)
    최종.to_excel(엑셀, sheet_name="최종_예측표", index=False)
    TOP5.to_excel(엑셀, sheet_name="달별_TOP5", index=False)

print("저장 완료 →", 저장파일)
