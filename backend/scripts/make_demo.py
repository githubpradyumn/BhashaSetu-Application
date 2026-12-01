"""Generate clearly synthetic, bilingual library documents and equivalent query groups."""
import argparse
import json
import sys
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from ingest import extract_pages, file_hash, normalize_text

FACTS = [
 ('Students may borrow three books for fourteen days.', 'विद्यार्थी चौदह दिनों के लिए तीन पुस्तकें ले सकते हैं.',
  'How many books may students borrow?', 'विद्यार्थी कितनी पुस्तकें ले सकते हैं?', 'Students kitni books le sakte hain?', 'Three books.', 'तीन पुस्तकें.'),
 ('The library opens at nine in the morning and closes at five in the evening.', 'पुस्तकालय सुबह नौ बजे खुलता है और शाम पाँच बजे बंद होता है.',
  'When does the library open?', 'पुस्तकालय कितने बजे खुलता है?', 'Library subah kitne baje khulti hai?', 'Nine in the morning.', 'सुबह नौ बजे.'),
 ('A valid student identity card is required to borrow books.', 'पुस्तकें लेने के लिए वैध विद्यार्थी पहचान पत्र आवश्यक है.',
  'What document is required to borrow books?', 'पुस्तकें लेने के लिए कौन सा दस्तावेज़ आवश्यक है?', 'Books lene ke liye kaunsa document chahiye?', 'A valid student identity card.', 'वैध विद्यार्थी पहचान पत्र.'),
 ('The reading room has forty seats.', 'अध्ययन कक्ष में चालीस सीटें हैं.',
  'How many seats does the reading room have?', 'अध्ययन कक्ष में कितनी सीटें हैं?', 'Reading room mein kitni seats hain?', 'Forty seats.', 'चालीस सीटें.'),
 ('Reference books must remain inside the library.', 'संदर्भ पुस्तकें पुस्तकालय के अंदर ही रखनी होंगी.',
  'Where must reference books remain?', 'संदर्भ पुस्तकें कहाँ रखनी होंगी?', 'Reference books kahan rakhni hongi?', 'Inside the library.', 'पुस्तकालय के अंदर.'),
 ('Lost books must be reported to the librarian within two days.', 'खोई हुई पुस्तकों की सूचना दो दिनों के भीतर पुस्तकालयाध्यक्ष को देनी होगी.',
  'Within how many days must lost books be reported?', 'खोई हुई पुस्तकों की सूचना कितने दिनों में देनी होगी?', 'Lost books ki report kitne din mein karni hai?', 'Within two days.', 'दो दिनों के भीतर.'),
]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--font', default='C:/Windows/Fonts/Nirmala.ttc')
    p.add_argument('--out', default=str(Path(__file__).resolve().parents[1] / 'samples'))
    args = p.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    pdfmetrics.registerFont(TTFont('Indic', args.font, subfontIndex=0))
    items, manifest = [], []
    for lang, col in [('English',0), ('Hindi',1)]:
        name = f'Synthetic_Library_{lang}.pdf'
        canvas = Canvas(str(out / name))
        canvas.setTitle(f'SYNTHETIC BhashaSetu library example ({lang})')
        for index, fact in enumerate(FACTS, 1):
            canvas.setFont('Helvetica', 12)
            canvas.drawString(50, 790, 'SYNTHETIC DEMO - not an authentic government document')
            canvas.drawString(50, 765, f'Library handbook | page {index}')
            canvas.setFont('Indic', 15)
            for line_no, line in enumerate(simpleSplit(fact[col], 'Indic', 15, 490)):
                canvas.drawString(50, 710-line_no*26, line)
            canvas.showPage()
        canvas.save()
        pages = dict(extract_pages(out / name))
        for i, fact in enumerate(FACTS,1):
            assert normalize_text(fact[col]) in pages[i], f'Extraction mismatch {name} p{i}'
            for code, q in zip(['English','Hindi','Hinglish'], fact[2:5]):
                items.append({'question_id':f'LIB{i:03}_{lang}_{code}', 'question_group_id':f'LIB{i:03}',
                    'document_group_id':'synthetic-library', 'question':q, 'query_language':code,
                    'document_language':lang, 'document_id':f'SYN_LIB_{lang}', 'document_name':name,
                    'relevant_pages':[i], 'relevant_passages':[fact[col]], 'ground_truth_answer':fact[5 if col==0 else 6],
                    'answerable':True, 'source_url':'', 'annotation_status':'synthetic, extraction checked; not human reviewed',
                    'split':'development'})
        manifest.append({'document_id':f'SYN_LIB_{lang}', 'document_name':name, 'language':lang,
                         'synthetic':True, 'source_url':'', 'sha256':file_hash(out/name), 'license':'Project-created demonstration text'})
    # Equivalent bilingual source pages are both relevant in the combined corpus.
    for item in items:
        item['relevant_evidence'] = [{'document':m['document_name'], 'page':item['relevant_pages'][0]} for m in manifest]
        item['document_language'] = 'mixed (English and Hindi relevant)'
    # Remove repeated information needs across target documents; preserve both relevant pages.
    items = items[:18]
    items.append({'question_id':'UNANSWERABLE_001','question_group_id':'UNANSWERABLE_001',
                  'document_group_id':'synthetic-library','question':'What is the library director\'s salary?',
                  'query_language':'English','document_language':'mixed','document_name':'',
                  'relevant_pages':[], 'relevant_evidence':[], 'relevant_passages':[], 'ground_truth_answer':'Not stated.',
                  'answerable':False,'source_url':'','annotation_status':'synthetic, not human reviewed','split':'development'})
    (out/'demo_test_set.json').write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    (out/'source_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Created {len(manifest)} synthetic PDFs; {len(items)} query variants. Extraction checked.')
if __name__ == '__main__': main()
