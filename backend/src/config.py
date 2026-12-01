"""Environment configuration; independent of the shell working directory."""
import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = str(Path(__file__).resolve().parents[1])
load_dotenv(Path(BASE_DIR) / '.env', override=False)
def integer(name, default, minimum=1):
    value = int(os.getenv(name, default))
    if value < minimum:
        raise ValueError(f'{name} must be >= {minimum}')
    return value
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.1-flash-lite')
GEMINI_TRANSPORT = os.getenv('GEMINI_TRANSPORT', 'rest')
if GEMINI_TRANSPORT not in ('rest', 'sdk'):
    raise ValueError('GEMINI_TRANSPORT must be rest or sdk')
EMBEDDING_MODEL_NAME = os.getenv('EMBEDDING_MODEL', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
RERANKER_MODEL_NAME = os.getenv('RERANKER_MODEL', 'cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')
EMBEDDING_REVISION = os.getenv('EMBEDDING_REVISION') or None
RERANKER_REVISION = os.getenv('RERANKER_REVISION') or None
DATA_DIR = Path(os.getenv('BHASHASETU_DATA_DIR', str(Path(BASE_DIR) / 'data'))).resolve()
PDF_DIR = DATA_DIR / 'pdfs'
CHROMA_DB_DIR = str(DATA_DIR / 'chroma_db')
BM25_INDEX_PATH = str(DATA_DIR / 'index.json')
MODE = os.getenv('BHASHASETU_MODE', 'offline')
if MODE not in ('offline', 'full'):
    raise ValueError('BHASHASETU_MODE must be offline or full')
CHUNK_SIZE = integer('CHUNK_SIZE', 800)
CHUNK_OVERLAP = integer('CHUNK_OVERLAP', 150, 0)
if CHUNK_OVERLAP >= CHUNK_SIZE:
    raise ValueError('CHUNK_OVERLAP must be smaller than CHUNK_SIZE')
EMBEDDING_BATCH_SIZE = integer('EMBEDDING_BATCH_SIZE', 64)
TOP_K_DENSE = integer('TOP_K_DENSE', 20)
TOP_K_BM25 = integer('TOP_K_BM25', 20)
TOP_K_FUSED = integer('TOP_K_FUSED', 15)
MAX_RERANK_CANDIDATES = integer('MAX_RERANK_CANDIDATES', 20)
TOP_K_RERANKED = integer('TOP_K_RERANKED', 5)
RRF_K = integer('RRF_K', 60)
NUM_QUERY_VARIANTS = integer('NUM_QUERY_VARIANTS', 3, 0)
MAX_OUTPUT_TOKENS = integer('MAX_OUTPUT_TOKENS', 2048)
GEMINI_RETRIES = integer('GEMINI_RETRIES', 3)
MAX_UPLOAD_BYTES = integer('MAX_UPLOAD_MB', 20) * 1024 * 1024
MAX_PDF_PAGES = integer('MAX_PDF_PAGES', 500)
def public_config():
    return {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (str, int, type(None)))
            and k not in {'GEMINI_API_KEY'}}

PDF_EXTRACTION_MODE = os.getenv(
    "PDF_EXTRACTION_MODE", "hybrid"
)

if PDF_EXTRACTION_MODE not in ("native", "hybrid"):
    raise ValueError(
        "PDF_EXTRACTION_MODE must be native or hybrid"
    )

OCR_DPI = integer("OCR_DPI", 400)

OCR_PSM = integer("OCR_PSM", 3, 0)

OCR_MIN_CHARACTERS = integer(
    "OCR_MIN_CHARACTERS", 50
)

OCR_MIN_CONFIDENCE = integer(
    "OCR_MIN_CONFIDENCE", 80, 0
)

OCR_TIMEOUT = integer("OCR_TIMEOUT", 120)

TESSERACT_PATH = os.getenv(
    "TESSERACT_PATH",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
GEMINI_CONNECT_TIMEOUT = integer("GEMINI_CONNECT_TIMEOUT", 10)

GEMINI_READ_TIMEOUT = integer("GEMINI_READ_TIMEOUT", 90)

GEMINI_RETRY_BASE_DELAY = integer("GEMINI_RETRY_BASE_DELAY", 2)

GEMINI_RETRY_MAX_DELAY = integer("GEMINI_RETRY_MAX_DELAY", 30)

QUERY_EXPANSION_CACHE_DIR = Path(
    os.getenv(
        "QUERY_EXPANSION_CACHE_DIR",
        str(Path(BASE_DIR).parent / "evaluation" / "cache" / "query_expansion")
    )
).resolve()

QUERY_EXPANSION_CACHE_ONLY = (
    os.getenv("QUERY_EXPANSION_CACHE_ONLY", "false").lower() == "true"
)
QUERY_EXPANSION_ATTEMPTS = integer(
    "QUERY_EXPANSION_ATTEMPTS", 3
)