"""Run via stdin in the isolated T5 Streamlit container."""

from pathlib import Path
from unittest.mock import patch
from fpdf import FPDF
from streamlit.testing.v1 import AppTest
import json
import requests

app=AppTest.from_file('/app/app.py').run()
calls=[]
receipt=[]
actual_post=requests.post
actual_pdf=FPDF.output
def observed_post(url, **kwargs):
    if url.endswith('/jaleco-radicar'):
        calls.append(kwargs['json'].copy())
        result=actual_post(url,**kwargs)
        if len(calls)==1:
            assert result.status_code==201, result.text
            result.close()
            raise requests.Timeout()
        assert result.status_code==200, result.text
        return result
    return actual_post(url,**kwargs)
def capture_pdf(pdf,*args,**kwargs):
    data=actual_pdf(pdf,*args,**kwargs)
    receipt.append(bytes(data))
    return data
def submit():
    next(b for b in app.button if b.label=='Radicar caso').click().run(timeout=90)
with patch('requests.post', side_effect=observed_post), patch.object(FPDF,'output',capture_pdf):
    app.chat_input[0].set_value('Quiero devolver el pedido JS-101 porque cambié de opinión').run(timeout=85)
    assert not app.exception and not app.error, [e.value for e in app.error]
    assert any('2026-11-16' in e.value for e in app.text)
    draft=app.session_state.draft.copy()
    submit()
    assert not calls and any('casilla' in w.value for w in app.warning)
    app.checkbox[0].check()
    submit()
    assert len(calls)==1 and app.session_state.draft==draft
    app.checkbox[0].check()
    submit()
    assert len(calls)==2 and calls[0]==calls[1]
    assert set(calls[0])=={'sessionId','draftId','confirmed'}
    assert app.session_state.draft is None
    assert any(e.label=='Descargar constancia' for e in app.get('download_button'))
    result=app.session_state.case
    assert str(result['caseId']) in app.success[0].value
assert receipt and receipt[-1].startswith(b'%PDF-')
Path('/tmp/t5-constancia.pdf').write_bytes(receipt[-1])
print(json.dumps({'draftId':draft['draftId'],'case':result},ensure_ascii=False))
