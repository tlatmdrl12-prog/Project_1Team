from pathlib import Path
from elasticsearch import Elasticsearch
from openpyxl import load_workbook

# 1. AI 설정 (변경: Gemini/OpenAI 선택은 ai_config.py 에서)
from ai_config import client, EMBED_MODEL, INDEX_NAME
import time

# 2. Elasticsearch 연결
es = Elasticsearch("http://localhost:9200")

index_name = INDEX_NAME

# 3. Elasticsearch 인덱스 생성
# 새 엑셀에 추가된 컬럼은 기존 인덱스에도 반영
new_fields = {
    "시군구": {"type": "keyword"},
    "제철달": {"type": "keyword"},
    "실내": {"type": "keyword"},
    "무료": {"type": "keyword"},
    "주차가능": {"type": "keyword"},
    "반려동물가능": {"type": "keyword"},
    "휠체어가능": {"type": "keyword"},
    "유모차대여": {"type": "keyword"}
}

if es.indices.exists(index=index_name):
    es.indices.put_mapping(index=index_name, properties=new_fields)
else:

    es.indices.create(
        index=index_name,
        mappings={
            "properties": {
                "filename": {"type": "keyword"},
                "spot": {"type": "keyword"},
                "region": {"type": "keyword"},
                "theme_keywords": {"type": "text"},
                **new_fields,
                "content": {"type": "text"},
                "embedding": {
                    "type": "dense_vector",
                    "dims": 3072,
                    "index": True,
                    "similarity": "cosine"
                }
            }
        }
    )

# 4. data 폴더의 엑셀 파일 읽기
file = Path(__file__).parent / "data" / "RAG 문서.xlsx"
workbook = load_workbook(file, read_only=True, data_only=True)

try:
    sheet = workbook["rag_문서"]

    # 첫 번째 행은 컬럼명이므로 두 번째 행부터 읽기
    rows = sheet.iter_rows(values_only=True)
    headers = next(rows)
    for row in rows:
        data = dict(zip(headers, row))
        spot = data["spot"]
        region = data["region"]
        theme_keywords = data["테마"]
        content = data["document"]

        # 빈 문서 제외
        if not content or not str(content).strip():
            continue

        # 5. 문서 임베딩
        for attempt in range(6):   # (추가) 무료 등급 속도 제한(429)에 걸리면 20초 쉬고 다시 시도
            try:
                embedding = client.embeddings.create(
                    model=EMBED_MODEL,
                    input=content
                ).data[0].embedding
                break
            except Exception as e:
                if "429" not in str(e) or attempt == 5:
                    raise
                time.sleep(20)

        # 6. Elasticsearch 저장
        document = {
            "filename": file.name,
            "spot": spot,
            "region": region,
            "theme_keywords": theme_keywords or "",
            "content": content,
            "embedding": embedding
        }

        # 빈 셀은 미확인(None)으로 유지하고, 제철달은 월별 검색이 가능하도록 분리
        for field in new_fields:
            document[field] = data[field]
        if data["제철달"]:
            document["제철달"] = [month.strip() for month in data["제철달"].split(",")]

        es.index(
            index=index_name,
            id=f"{region}_{spot}",
            document=document
        )

        print(spot, "저장 완료")

    es.indices.refresh(index=index_name)

    print("전체 문서 저장 완료")

finally:
    # 7. 연결 종료
    workbook.close()
    es.close()
    client.close()