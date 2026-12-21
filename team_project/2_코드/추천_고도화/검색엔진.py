"""문서 조각(청크)을 '질문과 얼마나 비슷한지' 순서로 찾아 주는 검색기

두 가지 방법을 준비했어요. 사용하는 쪽 코드는 똑같아요.
  ① TfidfSearcher : 글자 조각이 얼마나 겹치는지로 비교 (인터넷·API 키 필요 없음, 무료)
  ② FaissSearcher : 팀이 만든 FAISS 인덱스(OpenAI 임베딩) 사용 (2_코드/RAG/storage 가 있어야 함)

    searcher = make_searcher()            # 쓸 수 있는 것을 자동으로 고름
    searcher.search("경북 단풍", allowed_ids={104, 239}, top_k=20)
    → [{"spot_id": 239, "text": "...", "score": 0.83}, ...]   # score는 클수록 비슷함
"""
import os
from 공통설정 import read_sheet, TEAM

CHUNK_SIZE = 500      # 청크 하나의 글자 수 (팀 RAG의 512 토큰 설정과 비슷한 느낌)
CHUNK_OVERLAP = 50    # 앞 청크와 겹치는 글자 수 (문장이 잘려도 앞뒤가 이어지게)


def make_chunks():
    """rag_문서 시트의 문서 297개를 500글자씩 잘라 청크 목록을 만듦"""
    rag = read_sheet("rag_문서")
    chunks = []
    for r in rag.itertuples(index=False):
        text = str(r.document)
        title = f"{r.spot} ({r.region})\n"           # 청크마다 첫 줄에 관광지 이름을 붙여 둠 (잘린 청크도 어느 곳인지 알 수 있게)
        start = 0
        while start < len(text):
            piece = text[start:start + CHUNK_SIZE]
            chunks.append({"spot_id": int(r.spot_id), "text": title + piece})
            start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


class TfidfSearcher:
    """TF-IDF: 질문과 청크에 같은 글자 조각(2~4글자)이 많이 겹칠수록 높은 점수"""
    name = "TF-IDF"

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.chunks = make_chunks()
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])

    def search(self, question, allowed_ids=None, top_k=20):
        q_vec = self.vectorizer.transform([question])
        scores = (self.matrix @ q_vec.T).toarray().ravel()     # 코사인 유사도 (0~1, 클수록 비슷)
        results = []
        for i in scores.argsort()[::-1]:                       # 점수 높은 순서로
            c = self.chunks[i]
            if allowed_ids is not None and c["spot_id"] not in allowed_ids:
                continue                                       # 조건에 안 맞는 관광지의 청크는 건너뜀
            results.append({**c, "score": float(scores[i])})
            if len(results) >= top_k:
                break
        return results


class FaissSearcher:
    """팀 FAISS 인덱스 사용. FAISS 점수는 '거리'(작을수록 비슷)라서 1/(1+거리)로 바꿔 '클수록 비슷'하게 맞춤"""
    name = "FAISS"

    def __init__(self):
        import sys
        sys.path.insert(0, str(TEAM / "2_코드" / "RAG"))
        from 설정 import STORAGE, setup_models                 # 팀 RAG 설정(.env의 키를 거기서 읽음)
        from llama_index.core import StorageContext, load_index_from_storage
        from llama_index.vector_stores.faiss import FaissVectorStore
        setup_models()
        store = FaissVectorStore.from_persist_dir(str(STORAGE))
        ctx = StorageContext.from_defaults(vector_store=store, persist_dir=str(STORAGE))
        self.total = store._faiss_index.ntotal                  # 전체 청크 수 (약 729개)
        self.retriever = load_index_from_storage(ctx).as_retriever(similarity_top_k=self.total)

    def search(self, question, allowed_ids=None, top_k=20):
        results = []
        for n in self.retriever.retrieve(question):            # 전체 청크를 비슷한 순서로 받음
            sid = int(n.metadata.get("spot_id"))
            if allowed_ids is not None and sid not in allowed_ids:
                continue
            results.append({"spot_id": sid, "text": n.node.get_content(), "score": 1 / (1 + float(n.score))})
            if len(results) >= top_k:
                break
        return results


def make_searcher():
    """환경변수 SEARCHER=faiss 이면 FAISS, 아니면 TF-IDF 사용"""
    if os.getenv("SEARCHER", "").lower() == "faiss":
        return FaissSearcher()
    return TfidfSearcher()
