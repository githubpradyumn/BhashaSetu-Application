"""Minimal synthetic REST diagnostic; never prints keys or request URLs containing keys."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import config
result={'model':config.GEMINI_MODEL, 'checked_utc':datetime.now(timezone.utc).isoformat(), 'has_text':False}
start=time.perf_counter()
try:
    response=requests.post('https://generativelanguage.googleapis.com/v1beta/models/'+config.GEMINI_MODEL+':generateContent',
        headers={'x-goog-api-key':config.GEMINI_API_KEY},
        json={'contents':[{'parts':[{'text':'Reply with exactly OK.'}]}],
              'generationConfig':{'maxOutputTokens':512,'temperature':0}},timeout=(10,30))
    result['http_status']=response.status_code
    try:
        body=response.json()
        result['provider_status']=body.get('error',{}).get('status')
        result['has_candidates']=bool(body.get('candidates'))
        result['has_text']=response.status_code == 200 and any(
            part.get('text','').strip() and not part.get('thought')
            for candidate in body.get('candidates',[])
            for part in candidate.get('content',{}).get('parts',[]))
        result['finish_reasons']=[candidate.get('finishReason') for candidate in body.get('candidates',[])]
    except ValueError: result['json_response']=False
except Exception as exc:
    result['error_type']=type(exc).__name__
result['seconds']=time.perf_counter()-start
out=Path(config.BASE_DIR)/'verification/provider_diagnostic.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
sys.exit(0 if result['has_text'] else 1)
