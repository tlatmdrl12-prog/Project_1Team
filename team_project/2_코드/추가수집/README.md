# 관광지 추천 시스템 — 추가 데이터 수집 코드팩

기존 프로젝트의 관광지 297곳을 대상으로 만든 독립 실행형 코드입니다.
원본 팀 파일과 기존 FAISS 인덱스는 수정하지 않습니다. 기존에 보유한 관광지·관광공사 API 원본에서 매칭용 최소 컬럼, RAG 문서만 복사하여 포함했습니다. API 키는 포함하지 않았습니다.

## 0. Windows PowerShell 실행 준비
ZIP 압축을 풀고 travel_additional_collect 폴더 안에서 실행:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env   # 이미 .env가 있으면 STANDARD_API_KEY 줄만 추가
notepad .env
```
Python 3.11 이상 권장. 공공데이터포털에서 각 서비스 활용 신청 후 일반 인증키(Decoding)를 입력합니다. KTO 계열은 공통 키를 사용하더라도 각각 서비스 승인 필요. 기상청 키도 별도 승인 필요. 환경변수가 이미 있으면 .env보다 우선합니다. .env를 GitHub에 공유하지 마세요.

## 1. 먼저 관광지 매핑 (키 필요 없음)
```powershell
python 00_prepare.py
```
기존 관광지명 또는 검토된 found_title과 정확히 일치하는 이름 + 2km 이내 좌표 + 단일 contentid인 경우에만 후보 자동 연결. 첨부 자료로 211곳 연결 후보, 86곳 미매칭입니다. 후보는 실제 정답이라고 보장하지 않습니다. 매핑 파일 data/output/00_spot_mapping.csv를 검수하세요.
미매칭 이름을 API로 보충하려면:
```powershell
python 00_prepare.py --online --budget 100
```
이 명령은 매핑 파일을 다시 만들므로 수동 수정 전 실행하세요. 수동으로 확정한 행은 content_id, content_type_id, matched_title, address, match_status=matched를 입력합니다. 원본과 동일한 이름이더라도 위치/본체 여부 확인 권장.

## 데이터 연결 기준 (팀 개발 계획 문서 기준)
| 데이터 | 연결 키 | 파일 |
|---|---|---|
| 관광지 기본·상세·무장애·반려동물 | spot_id (1:1) | tour_details_merged.csv |
| 기상예보 | spot_id + 날짜 | 04_weather_daily.csv (원본: 04_weather_forecast.csv) |
| 집중률 | spot_id + 날짜 (검수 후 확정) | 01_tour_concentration.csv |
| 지역 방문자 | 지역코드 + 날짜 | 10_regional_visitors.csv |
| 축제·주차장·화장실·주변 장소 | spot_id (1:N, 주변일 뿐 관광지 시설 아님) | 05/08/09/12_*.csv |

우선순위: 필수 1~3(상세정보 02, 집중률 01, 기상예보 04) → 권장(03 시설, 05 축제, 06 무장애) → 선택(07~12).

## 2. API별 소량 실행
```powershell
python 02_collect_detail.py --limit 3
python 04_collect_weather.py --limit 3
python 06_collect_accessibility.py --limit 3
python 07_collect_pet.py --limit 3
python 11_collect_trend.py --limit 3 --start 2021-01-01 --end 2025-12-31
```
결과와 logs 확인 후 --limit을 빼고 --budget을 승인된 일일 호출 한도 이하로 지정합니다. detail은 관광지 한 곳당 최대 3종 호출 + 페이지. 기본 실제 HTTP 호출 상한 100회. 응답은 data/raw에 키 없이 캐시하여 같은 요청을 재사용. --refresh는 캐시를 무시합니다. 소량 실행 결과는 각 CSV를 덮어쓰므로 전체 실행 전 이전 결과 백업 권장. 오류·호출 예산 중단 중에도 일부 결과가 저장될 수 있으니 data/output/errors_*.csv와 validation.csv 확인. 실패한 API는 원본 요청 URL이나 인증키를 출력하지 않습니다.
```powershell
python 02_collect_detail.py --budget 900
python 04_collect_weather.py --budget 300
python 06_collect_accessibility.py --budget 300
python 07_collect_pet.py --budget 300
python 11_collect_trend.py --budget 300
```
일일 쿼터는 서비스별로 다를 수 있으므로 예시 예산 그대로 적용하기 전 공공데이터포털에서 확인하세요.

## 3. 집중률 및 지역 방문자
집중률 API의 지역코드는 공식 예시(areaCd=51, signguCd=51130, 간현관광지·원주시)대로 법정동 시도 2자리 + 시군구 5자리이며, TourAPI의 lDongRegnCd + lDongSignguCd와 같은 체계입니다. 아래 명령으로 297곳의 코드를 자동으로 채웁니다(키 불필요).
```powershell
python 00_fill_concentration_codes.py
```
- 매칭된 211곳은 매칭된 TourAPI 항목의 코드, 미매칭 86곳은 좌표로 가장 가까운 TourAPI 장소(3km 이내)의 코드를 씁니다. 근거는 code_source·code_note 열에 남습니다.
- 집중률 조회는 시군구 단위로 한 번만 호출하고, 응답 관광지명을 우리 관광지명·alt_names(다른 이름)와 비교해 연결합니다. 이름이 정확히 하나로 일치하면 name_exact, 부분 일치·여러 개면 review_required입니다. 연결 안 된 관광지는 errors 로그에 남고, 시군구 전체 응답은 01_concentration_region_all.csv에서 직접 찾아볼 수 있습니다.
- 주의: 전남·광주 통합(전남광주통합특별시, 코드 12)이나 구가 있는 시(예: 창원시 마산합포구)는 집중률 API가 다른 코드를 쓸 수 있습니다. 해당 지역만 응답이 비면 공식 코드표로 그 행만 고치세요.
```powershell
python 01_collect_concentration.py --limit 3
python 10_collect_regional.py --start 2025-01-01 --end 2025-01-31
```
집중률 원본 응답은 조회한 이름과 별도로 보존하고 review_required 상태로 저장합니다. 응답 관광지명을 확인한 후 spot_id를 확정하세요. 집중률은 향후 30일 상대 예측값(실제 방문객 정답 아님). 지역 방문자 통계는 광역 단위 일별 데이터 원문이며 관광지별 방문객 수가 아님. 과거 데이터 제공 범위 확인 후 기간 확대. 네이버 트렌드는 관광지별 개별 요청에서 정규화된 상대 지수로 관광지 간 직접 비교 불가.

## 4. 전국 표준데이터 API 수집
CSV를 직접 내려받지 않고 공공데이터포털 표준데이터 Open API(`https://api.data.go.kr/openapi/...`)로 전체 데이터를 받아옵니다. 각 데이터 페이지에서 **활용신청** 후 `.env`의 `STANDARD_API_KEY`(비우면 `TOUR_API_KEY`)를 사용합니다.
| 데이터 | API | 실행 |
|---|---|---|
| [전국관광지](https://www.data.go.kr/data/15021141/standard.do) | tn_pubr_public_trrsrt_api | python 03_import_facility.py |
| [전국문화축제](https://www.data.go.kr/data/15013104/standard.do) | tn_pubr_public_cltur_fstvl_api | python 05_import_festival.py |
| [전국주차장](https://www.data.go.kr/data/15012896/standard.do) | tn_pubr_prkplce_info_api | python 08_import_parking.py |
| [전국공중화장실](https://www.data.go.kr/data/15012892/standard.do) | tn_pubr_public_toilet_api | python 09_import_toilet.py |

- 한 번에 1,000행씩 페이지를 돌며 전체를 받습니다. 주차장·화장실은 건수가 많아 수십 번 호출되므로 `--budget 100` 이상을 권장합니다. 응답은 data/raw에 30일 캐시되어 다시 실행해도 호출하지 않습니다(`--refresh`로 새로 받기).
- 받은 원본은 `data/input/*_raw.csv`로 저장되어 확인할 수 있습니다. API가 실패하면 이전에 받아 둔 이 파일로 계속 진행하고 errors 로그에 남깁니다.
- API 주소·응답 필드명은 실제 키로 아직 검증하지 않았습니다. 0건이거나 "컬럼 없음" 오류가 나면 각 데이터 페이지의 Open API 명세와 collector.py의 `STANDARD_API`·`STANDARD_RENAME`을 비교해 수정하세요.
- 공중화장실 데이터는 2025년부터 지자체 원본에서 좌표가 빠지는 중이라 좌표 없는 행이 많을 수 있습니다(`toilet_missing_coordinates.csv`).

좌표 누락 행은 *_missing_coordinates.csv에서 확인. 시설 표준데이터는 이름+좌표 일치 후보, 축제/주차장/화장실은 주변 장소일 뿐 관광지 자체 편의시설로 단정하지 않습니다. 축제는 날짜 기준으로 별도 필터링하세요. 축제는 TourAPI로도 받을 수 있습니다: python 05_collect_festival_api.py --start 2026-12-16 --end 2026-12-30

## 5. 카카오 주변시설 (선택)
개발자 문서: https://developers.kakao.com/docs/ko/local/dev-guide
카카오 API 이용정책상 저장이 허용되는지 확인 후에만:
```powershell
python 12_collect_nearby.py --limit 3 --radius 1000 --allow-nearby-save
```
각 카테고리 상위 15개 조회로 전체 시설 목록이 아닙니다. 응답 원본 캐시를 남기지 않습니다. 저장이 허용되지 않으면 이 기능 대신 서비스 요청 시 즉시 조회하도록 구현하세요.

## 6. 통합 및 확인
```powershell
python 13_merge.py
python 14_validate.py
python -m unittest discover -s tests -v
```
- tour_details_merged.csv: 297곳 마스터 + 정적 공공정보. 1:1 병합. 상세정보 응답에서 뽑은 핵심 항목 `운영시간·휴무일·입장료·주차·체험` 컬럼 포함(정보 없으면 빈칸=NULL, 관광지 유형마다 필드명이 달라 후보 필드를 순서대로 확인).
- 04_weather_daily.csv: 시간별 단기예보(04_weather_forecast.csv)를 spot_id + 날짜 한 행으로 요약(최저·최고기온, 최대 강수확률, rain_expected Y/N, 하늘상태). 비 예보 시 실내 관광지 대체 추천에 사용. 예보값이며 평년 날씨가 아닙니다.
- RAG_문서_v2.xlsx: 기존 RAG 로더가 읽던 rag_문서 시트 4컬럼 형태. 확인된 상세/무장애/반려동물 응답의 원문 JSON과 출처·수집일 추가. 정제 및 중요 컬럼 선별 후 실제 인덱싱 권장.
- weather, concentration, regional, trend, nearby 등 1:N 데이터는 별도 테이블로 조회해야 하며 이 RAG 문서에는 자동 삽입하지 않습니다.
- validation.csv: 행 수, 등장 관광지 수, 등록되지 않은 ID 수, 상태 집계. 등장 비율이 수집 성공률은 아닙니다.
- 기존 RAG API 키 및 인덱스는 현재 패키지에 포함하지 않음. RAG 문서를 교체 후 기존 faiss_index.py로 새로운 저장 폴더에 인덱싱하세요.
- 기존 ML 30개 특징 모델의 입력 컬럼에 즉시 추가하지 마세요. 연도별 특징 생성 및 재학습/검증이 필요합니다.

## 7. 코드 및 출처
| 파일/기능 | 공식 서비스 |
|---|---|
| detail / festival_api | https://www.data.go.kr/data/15101578/openapi.do |
| concentration | https://www.data.go.kr/data/15128555/openapi.do |
| weather (단기예보) | https://www.data.go.kr/data/15084084/openapi.do |
| accessibility | https://www.data.go.kr/data/15101897/openapi.do |
| pet | https://www.data.go.kr/data/15135102/openapi.do |
| regional | https://www.data.go.kr/data/15101972/openapi.do |
| trend | https://developers.naver.com/docs/serviceapi/datalab/search/search.md |
| nearby | https://developers.kakao.com/docs/ko/local/dev-guide |

공식 설명 페이지 및 공개 API 카탈로그에서 기본 주소/기능명을 확인했습니다. API 상세기능명은 서비스 변경 시 매뉴얼에 맞춰 collector.py의 operation 값을 수정하세요. 아직 사용자 인증키로 실제 호출을 검증하지 않았습니다. API별 제공 범위, 권한, 응답 필드 차이 및 최신 코드표에 따라 추가 조정이 필요할 수 있습니다. 기상 중기예보는 별도의 지역 예보 코드와 작업이 필요해 이번 코드는 단기예보만 포함합니다. 사진·공공데이터 재사용 시 제공처의 이용조건과 출처표시를 준수하세요.

## 8. 첨부 자료로 실행해 본 오프라인 결과
- 297개 관광지 ID 보존 및 중복 없음
- 이름+거리 조건 일치 후보 211곳, 미매칭 86곳 (mapping_review_required.csv)
- 추가 API 데이터 없이 병합하므로 초기 RAG 문서는 원본 그대로
- 단위 테스트 10개 통과(날씨 일별 요약·상세 핵심항목·표준데이터 API 테스트 추가). API 키 없이 실제 외부 API는 호출하지 않음.
