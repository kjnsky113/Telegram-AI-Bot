"""Bounded local text extraction. Never executes macros/formulas or fetches links."""
import io, zipfile, base64
from pathlib import Path
MAX_FILE=8*1024*1024
MAX_TEXT=30000

def extract(name,data):
    if len(data)>MAX_FILE: raise ValueError('File tối đa 8 MB.')
    ext=Path(name).suffix.lower()
    if ext in ('.docx','.xlsx'):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist())>40*1024*1024 or len(z.infolist())>3000: raise ValueError('File nén quá lớn.')
    if ext=='.pdf':
        from pypdf import PdfReader
        r=PdfReader(io.BytesIO(data)); out=[]; size=0
        if r.is_encrypted: raise ValueError('PDF có mật khẩu.')
        for i,p in enumerate(r.pages[:40]):
            t=(p.extract_text() or '')[:MAX_TEXT]; out.append(f'Trang {i+1}:\n{t}'); size+=len(t)
            if size>=MAX_TEXT: break
        text='\n'.join(out)
        if not any(len(x.split(':\n',1)[-1].strip())>0 for x in out): raise ValueError('PDF scan chưa có văn bản. Hãy gửi ảnh trang cần đọc.')
    elif ext=='.docx':
        from docx import Document
        d=Document(io.BytesIO(data)); out=[p.text for p in d.paragraphs]
        for table in d.tables:
            for row in table.rows: out.append(' | '.join(c.text for c in row.cells))
        text='\n'.join(out)
    elif ext=='.xlsx':
        from openpyxl import load_workbook
        w=load_workbook(io.BytesIO(data),read_only=True,data_only=True,keep_links=False); out=[]
        try:
            for s in w.worksheets[:10]:
                out.append('Sheet: '+s.title)
                for row in s.iter_rows(max_row=min(s.max_row or 200,200),max_col=min(s.max_column or 30,30),values_only=True):
                    out.append(' | '.join('' if x is None else str(x)[:300] for x in row))
                    if sum(map(len,out))>MAX_TEXT: break
                if sum(map(len,out))>MAX_TEXT: break
        finally: w.close()
        text='\n'.join(out)
    elif ext in ('.txt','.csv','.md','.json'):
        text=data.decode('utf-8-sig',errors='replace')
    else: raise ValueError('Hỗ trợ PDF có chữ, DOCX, XLSX, TXT, CSV, MD, JSON.')
    if not text.strip(): raise ValueError('Không tìm thấy văn bản.')
    return text[:MAX_TEXT]

def image_content(data):
    if len(data)>MAX_FILE: raise ValueError('Ảnh tối đa 8 MB.')
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>25_000_000: raise ValueError('Ảnh quá lớn.')
        im.thumbnail((1600,1600)); output=io.BytesIO(); im.convert('RGB').save(output,format='JPEG',quality=85)
    return {'type':'input_image','image_url':'data:image/jpeg;base64,'+base64.b64encode(output.getvalue()).decode(),'detail':'auto'}
