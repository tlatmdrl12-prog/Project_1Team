"""AI 설정 — .env 의 AI_PROVIDER 로 Gemini(기본) / OpenAI 중 하나를 고름

elasticsearch_insert.py(문서 넣기)와 elasticsearch_load.py(검색·답변)가
여기서 만든 client, 모델 이름, 인덱스 이름을 가져다 씁니다.

Gemini 는 'OpenAI 호환 주소'를 주기 때문에 OpenAI 라이브러리를 그대로 쓰고
주소(base_url)와 키만 바꾸면 됩니다. (https://ai.google.dev/gemini-api/docs/openai)
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).with_name(".env"), override=True)
PROVIDER = os.getenv("AI_PROVIDER", "gemini").strip().lower()

if PROVIDER == "openai":
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError(".env 파일에 OPENAI_API_KEY를 입력하세요.")
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    CHAT_MODEL = os.getenv("CHAT_MODEL") or "gpt-6-luna"
    EMBED_MODEL = os.getenv("EMBED_MODEL") or "text-embedding-3-large"
    INDEX_NAME = "rag_tour_3072"
else:
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError(".env 파일에 GEMINI_API_KEY를 입력하세요. (OpenAI 를 쓰려면 AI_PROVIDER=openai)")
    client = OpenAI(api_key=os.environ["GEMINI_API_KEY"],
                    base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
    CHAT_MODEL = os.getenv("CHAT_MODEL") or "gemini-3-flash-preview"
    EMBED_MODEL = os.getenv("EMBED_MODEL") or "gemini-embedding-2-preview"   # 3072차원
    # OpenAI 임베딩과 섞이면 검색이 엉망이 되므로 인덱스를 따로 씀
    INDEX_NAME = "rag_tour_gemini_3072"

print(f"AI: {PROVIDER} / 답변 모델: {CHAT_MODEL} / 임베딩 모델: {EMBED_MODEL} / 인덱스: {INDEX_NAME}")
