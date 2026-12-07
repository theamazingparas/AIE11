"""Stage 1: load, split, embed the corpus, and hand back a retriever.

YOUR CODE GOES HERE. `build_retriever` raises NotImplementedError.

You did all of this in the Session 4 notebook (`Agentic_RAG_From_Scratch.ipynb`,
Task 4). Two differences here:
  - `api.py` calls this exactly once, in the FastAPI lifespan, and holds the retriever for
    the life of the process — never once per request (Week 1's CLI re-embedded every run).
  - Qdrant is **on disk**, not `:memory:`. It memory-maps its files, so the collection
    survives restarts — you embed once, ever, and later boots load from disk for free.
"""

from pathlib import Path

from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document
from langchain_community.document_loaders import TextLoader
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from langchain_text_splitters import RecursiveCharacterTextSplitter
from .retriever import ScoredSearcher

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
QDRANT_PATH = Path(__file__).resolve().parent.parent / "qdrant_storage"  # on-disk, gitignored

# gpt-5.4-mini: newest-gen, strong tool-calling, fast + cheap for repeated runs.
# (gpt-5.6-luna/terra are reasoning-only and can't tool-call over chat completions.)
CHAT_MODEL = "gpt-5.4-mini"
EMBEDDING_MODEL = "text-embedding-3-small"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 200
COLLECTION_NAME = "wellness_knowledge_base"


def get_chunks(corpus_path: Path) -> list[Document]:
    loader = TextLoader(corpus_path)
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        # default separators try ["\n\n", "\n", " ", ""] in order
    )
    chunks = text_splitter.split_documents(documents)
    #Set chunk id for each
    for i,chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i

    return chunks

def get_vector_store(client: QdrantClient, collection_name: str, corpus_path: str) -> QdrantVectorStore:

    embedding_model = OpenAIEmbeddings(model=EMBEDDING_MODEL)

    if not client.collection_exists(collection_name):
        embedding_dim = len(embedding_model.embed_query("test"))
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=embedding_dim, distance=Distance.COSINE),
        )

    vector_store = QdrantVectorStore(
            client=client,
            collection_name=collection_name,
            embedding=embedding_model,
        )

    # Only embed when the collection is empty — otherwise reuse what's already on disk.
    if client.count(collection_name).count == 0:
        chunks = get_chunks(corpus_path)
        vector_store.add_documents(chunks)
        print(f"Embedded and stored {len(chunks)} chunks in '{collection_name}'")
    else:
        print(f"Loaded existing '{collection_name}' from disk — skipped re-embedding")

    return vector_store
    


def build_retriever(corpus_path: Path, k: int = 3, min_score: float = 0.0) -> ScoredSearcher:
    """Load the corpus, split it, embed it into Qdrant, and return a retriever.

    Args:
        corpus_path: the .txt file to index.
        k: how many chunks the retriever returns per query.

    Returns:
        A LangChain retriever (`vector_store.as_retriever(...)`) ready to `.invoke(query)`.

    The moves, all from Session 4 Task 4 (now on disk):
      1. `TextLoader(corpus_path).load()` -> Documents.
      2. `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)` -> chunks.
      3. `OpenAIEmbeddings(model=EMBEDDING_MODEL)`, and an on-disk client:
             client = QdrantClient(path=str(QDRANT_PATH))
         Create the collection only if it's missing (`client.collection_exists(name)`), build a
         `QdrantVectorStore`, and `.add_documents(chunks)` ONLY when the collection is empty
         (`client.count(name).count == 0`) — otherwise reuse what's already on disk.
      4. `vector_store.as_retriever(search_kwargs={"k": k})`.

    Two things persistence forces you to get right:
      - Idempotency: don't re-create or re-embed an index that already exists, or you pay to
        embed every boot (and `create_collection` throws on a collision). Guard both.
      - `chunk_id`: the chunk's position in the split list is the only id you have. Stamp it
        into metadata (`chunk.metadata["chunk_id"] = i`) BEFORE adding — it's what makes
        `Source.chunk_id` mean anything, and once on disk you can't add it retroactively.

    Note: on-disk Qdrant locks its folder to one client, so one server owns it at a time.
    Delete `qdrant_storage/` if you change the corpus, chunking, or embedding model.
    Hosted/shared instead? Run a Qdrant server and swap the client for
    `QdrantClient(url="http://localhost:6333")` — that's the multi-process production path.
    """

    # The on-disk client locks its folder to one handle — release a previous one on re-run.
    _prev_client = globals().get("qdrant_client")
    if _prev_client is not None:
        _prev_client.close()
    qdrant_client = QdrantClient(path=QDRANT_PATH)

    
    vector_store = get_vector_store(qdrant_client, COLLECTION_NAME, corpus_path)   

    return ScoredSearcher(vector_store=vector_store,k=k,min_score=min_score)
