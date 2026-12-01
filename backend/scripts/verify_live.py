"""Explicit live smoke probe. Uses synthetic text only; saves no keys or raw exceptions."""
import json
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import config as cfg
from retrieve import _load_embedding_model, _load_reranker_model
from llm import generate_text

def main():
    out = Path(cfg.BASE_DIR) / 'verification'; out.mkdir(exist_ok=True)
    result = {}
    probes = {
        'embeddings': lambda: _load_embedding_model().encode(['The library opens at nine.', 'पुस्तकालय सुबह नौ बजे खुलता है.'], normalize_embeddings=True).shape,
        'reranking': lambda: _load_reranker_model().predict([['When does the library open?', 'पुस्तकालय सुबह नौ बजे खुलता है.']]).tolist(),
        'gemini': lambda: generate_text('Reply with exactly: BhashaSetu connection successful', max_output_tokens=64),
    }
    for name, probe in probes.items():
        started = time.perf_counter()
        print(f'Checking {name}...', flush=True)
        try:
            value = probe()
            result[name] = {'status':'passed', 'result':value, 'seconds':time.perf_counter()-started}
        except Exception as exc:
            result[name] = {'status':'failed', 'error_type':type(exc).__name__, 'seconds':time.perf_counter()-started}
        (out/'live_probe.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(name, result[name]['status'], flush=True)
if __name__ == '__main__': main()
