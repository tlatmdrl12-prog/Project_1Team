"""실행: python 01_collect_concentration.py --help

관광지 집중률(향후 30일 상대 예측값) 수집.
먼저 data/input/concentration_codes.csv에 공식 코드표의 areaCd/signguCd를 입력해야 합니다.
매칭 실패 관광지 목록은 00_prepare.py가 data/output/mapping_review_required.csv로 따로 만듭니다.
"""
from collector import main

if __name__ == "__main__":
    raise SystemExit(main("concentration"))
