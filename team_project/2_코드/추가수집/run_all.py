"""전체 수집을 순서대로 한 번에 실행합니다.

사용법 (travel_additional_collect 폴더 또는 상위 폴더 어디서든):
    python run_all.py              # 전체 수집 (관광지 297곳 모두)
    python run_all.py --test       # 소량 테스트 (관광지 3곳)

한 단계가 실패해도 다음 단계로 넘어가고, 마지막에 단계별 결과를 요약합니다.
자세한 오류는 3_결과/추가수집_결과/오류로그/errors_*.csv 에 남습니다.

하루 호출 한도에 걸려 일부만 받아졌으면 다음 날 같은 명령을 다시 실행하세요.
이미 받은 응답은 1_원본/API_캐시에서 꺼내 쓰므로 호출이 남은 곳만 새로 받습니다.
"""
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TEST = "--test" in sys.argv

# (스크립트, 소량 테스트 옵션, 전체 수집 옵션) — 문서의 우선순위 순서: 필수 → 권장 → 선택
NO_LIMIT = ["--budget", "100000"]
STEPS = [
    # 전체 수집은 스크립트별 --budget을 두지 않고(NO_LIMIT) collector.py의 '서비스별 하루 한도'로 멈춘다.
    # --online: 기준표로 못 찾은 관광지를 TourAPI 검색으로 한 번 더 찾음(결과 30일 캐시 → 다음 실행부터 호출 0회)
    ("00_prepare.py",              ["--online", "--budget", "200"],      ["--online", *NO_LIMIT]),
    ("00_fill_concentration_codes.py", [],                               []),
    ("02_collect_detail.py",       ["--limit", "3"],                     NO_LIMIT),
    ("01_collect_concentration.py",["--limit", "3"],                     NO_LIMIT),
    ("04_collect_weather.py",      ["--limit", "3"],                     NO_LIMIT),
    ("03_import_facility.py",      ["--budget", "100"],                  NO_LIMIT),
    ("05_import_festival.py",      ["--budget", "100"],                  NO_LIMIT),
    ("06_collect_accessibility.py",["--limit", "3"],                     NO_LIMIT),
    ("07_collect_pet.py",          ["--limit", "3"],                     NO_LIMIT),
    ("08_import_parking.py",       ["--budget", "100"],                  NO_LIMIT),
    ("09_import_toilet.py",        ["--budget", "100"],                  NO_LIMIT),
    ("10_collect_regional.py",     ["--start", "2025-01-01", "--end", "2025-01-31"], ["--start", "2025-01-01", "--end", "2025-12-31", *NO_LIMIT]),
    ("11_collect_trend.py",        ["--limit", "3", "--start", "2021-01-01", "--end", "2025-12-31"], ["--start", "2021-01-01", "--end", "2025-12-31", *NO_LIMIT]),
    ("13_merge.py",                [],                                   []),
    ("14_validate.py",             [],                                   []),
]
# 12_collect_nearby.py(카카오)는 이용정책 확인이 필요해 자동 실행에서 뺐습니다.

print("모드:", "소량 테스트(3곳)" if TEST else "전체 수집(297곳)", flush=True)
results = []
for script, test_args, full_args in STEPS:
    args = test_args if TEST else full_args
    print(f"\n===== {script} {' '.join(args)} =====", flush=True)
    # 윈도우 콘솔(cp949)에서 특수문자 출력 때문에 멈추지 않도록 UTF-8로 실행
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run([sys.executable, str(BASE_DIR / script), *args], cwd=BASE_DIR, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(proc.stdout, end="")
    if proc.stderr:
        print(proc.stderr, end="")
    out = proc.stdout + proc.stderr
    if "Traceback" in out:
        status = "실패"
    elif "하루 한도" in out:
        status = "한도→내일"   # 오늘 받을 수 있는 만큼 받음. 내일 다시 실행하면 이어서 받음
    elif proc.returncode != 0:
        status = "오류 있음"   # 일부 관광지 실패 포함. errors_*.csv 확인
    else:
        status = "성공"
    results.append((script, status))

print("\n===== 요약 =====")
for script, status in results:
    print(f"{status:6}  {script}")
print("\n오류 내용: 3_결과/추가수집_결과/오류로그/errors_*.csv / 수집 현황: 3_결과/추가수집_결과/validation.csv")

# 오늘 서비스별로 얼마나 썼는지
sys.path.insert(0, str(BASE_DIR))
try:
    import collector
    collector.print_usage()
except Exception:
    pass
if any(st == "한도→내일" for _, st in results):
    print("\n'한도→내일' 단계는 내일 같은 명령(python run_all.py)을 다시 실행하면 남은 것만 이어서 받습니다.")
