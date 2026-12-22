# 8_react — 여유트립 AI 화면 (React)

Flask 서버(`5_RAG\App.py`)는 그대로 두고, **화면만 React 로 만든 버전**입니다.

```
[브라우저 :5173]  React 화면 (8_react)
      │  /api/search  (검색 + AI 답변 + 실시간 정보)
      ▼
[Flask :5000]     5_RAG\App.py → Elasticsearch + AI
```

## 1. 실행 (터미널 2개)

처음 한 번만: Node.js(LTS) 설치 후 `cd 8_react` → `npm install`

| 터미널 | 명령 |
|---|---|
| 1. Flask | `cd 5_RAG` → `..\.venv\Scripts\python.exe App.py` (Elasticsearch 먼저 켜기) |
| 2. React | `cd 8_react` → `npm run dev` → 브라우저 **http://localhost:5173** |

## 2. 화면 구성

- **처음**: 큰 검색창 + 예시 질문
- **검색 후** (3단)
  - 위: 검색창 · 정렬(전체 / 한적한 곳 우선 / 축제 우선 / 실내 우선) · 지도 탐색 ↔ 매트릭스 비교
  - 왼쪽: AI 핵심 브리핑(앞 두 줄, '전체 보기'로 펼침) + 관광지 카드
  - 가운데: 지도(핀 색 = 여유/보통/붐빔, 아래 스위치로 붐빔 히트존·축제 반경 10km) 또는 매트릭스(여유도 × 적합도, 크기 = 뉴스 기사 수) + 비교 표
  - 오른쪽: 사진 + 탭 5개 (핵심 요약 / 실시간·날씨 / 붐빔 예측 / 뉴스·이슈 / 점수 근거) + 좌표 복사 버튼. 이용 안내는 핵심 요약 안에서 펼침
  - 어디서 관광지를 눌러도 세 칸이 함께 바뀜

## 3. 점수 뜻 (src/helpers.js)

| 이름 | 계산 |
|---|---|
| 여유도 | 100 − 집중률 평균 (높을수록 한적) |
| 적합도 | 검색 + 실시간 보정 점수, 1위 = 100 |
| 뉴스 화제성 | 2020~2025 빅카인즈 기사 수 (결과 중 최다 = 100) |

## 4. 파일 (src 폴더)

| 파일 | 하는 일 |
|---|---|
| `main.jsx` | 시작점 |
| `App.jsx` | 전체 화면 배치, 검색, 선택 관리 |
| `helpers.js` | 여유도·적합도·화제성 계산, 정렬, 브리핑 |
| `api.js` | Flask 에 요청 / JSON 파일 읽기 |
| `SpotList.jsx` | 왼쪽 관광지 카드 |
| `MapView.jsx` | 지도 (Leaflet, index.html 에서 불러옴. 키·설치 필요 없음) |
| `MatrixView.jsx` | 매트릭스 비교 그림 (SVG) |
| `ScoreTable.jsx` | 한눈에 비교 표 |
| `SpotDetail.jsx` | 오른쪽 상세 + 탭 |
| `PhotoGallery.jsx` | 사진 넘겨 보기 |
| `MonthChart.jsx` | 월별 붐빔 예측 막대 |
| `YearChart.jsx` | 연도별 기사 수 꺾은선 |
| `Icon.jsx` | 작은 아이콘 모음 |
| `Answer.jsx` | AI 답변 전체 보기 (굵게·목록) |
| `App.css` | 디자인. 맨 위 `:root` 색만 바꾸면 전체 색이 바뀜 |

## 5. 데이터 파일 (public 폴더) — 없으면 그 부분만 안 보임

| 파일 | 만드는 스크립트 (8_react 에서 `..\.venv\Scripts\python.exe 이름.py`) | 원천 |
|---|---|---|
| `spots.json` 사진·좌표·이용정보 | `make_spots_json.py` (사진 여러 장: `--photos`, 없이 돌리면 받아 둔 사진 유지) | `3_결과\최종데이터\최종_ML_RAG_데이터.xlsx` '관광지' (테마는 `5_RAG\data\RAG 문서.xlsx`) |
| `monthly.json` 월별 붐빔 예측 | `make_monthly_json.py` | `3_결과\최종데이터\최종_ML_RAG_데이터.xlsx` '월별_추천' |
| `news.json` 연도별 기사 수 | `make_news_json.py` | `6_news\news_features.csv` |

(2026-12-19) 예전에는 루트의 `최종_ML_RAG_*_v3.xlsx`(12/17)를 읽었는데, 머신러닝을 다시 돌린 최신 파일 하나로 통일했습니다.

## 6. 자주 나는 문제

- **서버 오류 (500)** → Flask 터미널에 `429` 가 보이면 Gemini 무료 사용량(하루 약 10검색) 초과. 시간이 지나면 다시 됨
- **아무 반응 없음** → Flask(App.py)가 켜져 있는지 확인
- **답변이 1분쯤 걸림** → 정상
- **네이버 최근 뉴스가 '꺼짐'** → `5_RAG\.env` 에 `NEWS_REALTIME=on` (원본대비_변경.txt 10번)

예전 화면 코드는 `_백업` 폴더에 있습니다.

(2026-12-22) 시안 'AI v3' 디자인을 다시 맞췄습니다. 되돌리려면 `_백업\v4디자인전_20261222\src` 를 `src` 에 덮어쓰면 됩니다.
시안의 시간대별 집중률·감성 분석·키워드는 실제 데이터가 없어서 넣지 않았습니다.
