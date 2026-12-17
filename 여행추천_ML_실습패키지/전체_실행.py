# 정답 코드 01~11번을 차례로 실행하고 실제 결과를 정답용/결과에 저장합니다.
from pathlib import Path
import subprocess
import sys
import os
root = Path(__file__).resolve().parent
env = os.environ.copy()
env.setdefault("OMP_NUM_THREADS", "2")
env.setdefault("OPENBLAS_NUM_THREADS", "2")
for file in sorted((root / "정답용").glob("[0-9][0-9]_*.py")):
    print("\n=== 실행:", file.name, "===", flush=True)
    subprocess.run([sys.executable, str(file)], check=True, env=env)
print("전체 실행 완료")
