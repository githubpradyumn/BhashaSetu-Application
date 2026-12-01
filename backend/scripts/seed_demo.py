"""Seed only absent synthetic sample PDFs; keep user documents untouched."""
import shutil
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import config
from ingest import ingest_pdfs
config.PDF_DIR.mkdir(parents=True,exist_ok=True)
for source in (Path(config.BASE_DIR)/'samples').glob('*.pdf'):
    target = config.PDF_DIR/source.name
    if not target.exists(): shutil.copy2(source,target)
print('Indexed chunks:',ingest_pdfs(config.PDF_DIR,mode='offline'))
