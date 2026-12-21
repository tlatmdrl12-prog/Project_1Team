추천 고도화 (RAG 조건 검색 + ML 붐빔 점수 결합)
================================================

기존 2_코드/RAG 코드는 건드리지 않고, 이 폴더에 새 모듈로 만들었습니다.
데이터는 3_결과/최종데이터/최종_ML_RAG_데이터.xlsx 하나만 읽습니다. (.env / API 키 필요 없음)

[처음 한 번]
  python -m pip install pandas openpyxl scikit-learn

[실행 순서]  (이 폴더에서)
  1) python 태그보완.py        → 결과/관광지_메타_보완.csv   (테마 태그 보완, 경북 단풍 1곳 → 6곳)
  2) python 평가.py            → 결과/평가_비교.csv          (기존 Top-5 vs 새 방식, 질문 20개)
  3) python 모델_재비교.py      → 결과/모델_재비교.csv, 결과/월별_붐빔예측.csv  (약 1분)
  4) python 점수결합.py tune    → 결과/결합_가중치.json       (한적 질문 10개로 가중치 고르기)
  5) python 점수결합.py         → 결과/추천_예시.json         (최종 추천 예시)

  ※ 엑셀이 바뀌면 결과/캐시 폴더를 지우고 1)부터 다시 실행

[파일 설명]
  공통설정.py     경로, 엑셀 시트 읽기(처음 한 번 읽고 CSV 캐시)
  조건추출.py     질문 → 지역·시군구·월·테마·동행·필수조건·선호조건·한적  (사전 + 정규식)
  태그보완.py     원래 태그 + 본문 키워드 자동 보완 + 수동_태그보완.csv
  수동_태그보완.csv  사람이 확인해서 넣는 태그 ('팀 확인 필요' 표시된 줄은 꼭 확인)
  검색엔진.py     청크 검색기. 기본은 TF-IDF(무료·오프라인), SEARCHER=faiss 면 팀 FAISS 인덱스
  조건검색.py     조건 필터(pandas) → 남은 관광지 청크만 Top-20 검색 → 관광지별 중복 제거
  평가.py / 평가질문.csv   Hit Rate@5, 조건충족률@5, 중복률@5 비교
  모델_재비교.py   DT·RF 둘 다 '2023년 검증 → 2024~25 시험'으로 재비교, 대표 모델로 12달 예측
  점수결합.py / 한적_질문.csv   최종점수 = (1-w)×검색 + w×(1-붐빔) + 선호보너스, 근거문장·12달 예측 반환

[React/Flask에서 쓰기]
  from 점수결합 import recommend
  result = recommend("가을에 경북에서 단풍 보기 좋은 한적한 곳")   # dict → jsonify(result) 하면 끝
  result["결과"][0] = {"관광지", "지역", "테마", "최종점수", "검색점수", "붐빔점수", "근거문장", "월별붐빔예측"(12개), ...}

[팀 FAISS 인덱스로 평가하기]  (OpenAI API 비용 발생, 2_코드/RAG/storage 필요)
  PowerShell:  $env:SEARCHER="faiss"; python 평가.py; Remove-Item Env:SEARCHER
  ※ 이 PC에는 faiss·llama-index가 설치돼 있지 않아 FAISS 경로는 아직 실행 확인 전입니다.
