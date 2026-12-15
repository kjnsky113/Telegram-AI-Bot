import unittest, tempfile, io
from pathlib import Path
from types import SimpleNamespace as N
from core import DB
from intelligence import State, select_model, cost, usage_cost, period
from attachments import extract,image_content,MAX_FILE
class V3Tests(unittest.TestCase):
    def setUp(self): self.db=DB(':memory:'); self.s=State(self.db)
    def tearDown(self): self.db.c.close()
    def test_migration(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bot.sqlite3'; old=DB(p); old.learn(1,'example','q','a'); i=old.add_reminder(1,None,'@tester',None,'body',1,None); old.c.close()
            db=DB(p); state=State(db); self.assertEqual(db.retrieve(1,'q')[1][0]['a'],'a'); self.assertEqual(db.reminders(1)[0]['id'],i)
            state.add_turn(1,None,2,'hi','hello'); db.c.close()
            db=DB(p); self.assertEqual(State(db).history(1,None,2)[0]['a'],'hello'); db.c.close()
    def test_history_scope(self):
        self.s.add_turn(1,7,2,'q','a'); self.assertEqual(self.s.history(1,7,2),[{'q':'q','a':'a'}]); self.assertFalse(self.s.history(1,7,3)); self.assertFalse(self.s.history(2,7,2)); self.assertFalse(self.s.history(1,8,2)); self.s.clear(1,2); self.assertFalse(self.s.history(1,7,2))
    def test_history_secret(self):
        self.s.add_turn(1,None,1,'password: abc','a'); self.assertEqual(self.s.history(1,None,1),[])
    def test_budget(self):
        self.db.set(0,'v3_staff_day','0.2'); i=self.s.reserve(2,False,'gpt-6.2-sol',.15); self.assertIsNotNone(i); self.assertIsNone(self.s.reserve(2,False,'gpt-6.2-sol',.1)); self.s.settle(i,.02); self.assertAlmostEqual(self.s.amount(),.02); self.assertIsNotNone(self.s.reserve(2,False,'gpt-6.2-sol',.1)); self.assertIsNotNone(self.s.reserve(1,True,'gpt-6.2-sol',.4))
    def test_usage(self):
        res=N(usage=N(input_tokens=1000,output_tokens=100),output=[N(type='web_search_call')]); self.assertAlmostEqual(usage_cost('gpt-6.2-sol',res),.013); self.assertIsNone(usage_cost('gpt-6.2-sol',N()))
    def test_models(self):
        self.assertEqual(select_model('xin chào',True),'gpt-6-luna'); self.assertEqual(select_model('phân tích',True),'gpt-6.2-sol'); self.assertEqual(select_model('phân tích',True,deep=True),'gpt-6.3-astra'); self.assertEqual(select_model('phân tích',False,deep=True),'gpt-6.2-sol')
    def test_task(self):
        i=self.s.add_task(1,'@alice',None,'work'); self.assertFalse(self.s.done(2,i,2,'alice',False)); self.assertFalse(self.s.done(1,i,3,'bob',False)); self.assertTrue(self.s.done(1,i,2,'Alice',False)); self.assertEqual(self.s.tasks(1)[0]['done'],1)
    def test_extract(self):
        self.assertEqual(extract('a.txt','Xin chào'.encode()),'Xin chào'); self.assertRaises(ValueError,extract,'a.exe',b'abc'); self.assertRaises(ValueError,extract,'a.txt',b'x'*(MAX_FILE+1))
    def test_docx_xlsx(self):
        from docx import Document
        from openpyxl import Workbook
        f=io.BytesIO(); d=Document(); d.add_paragraph('Xin chào'); d.save(f); self.assertIn('Xin chào',extract('a.docx',f.getvalue()))
        f=io.BytesIO(); w=Workbook(); w.active.append(['Số tiền',100]); w.save(f); self.assertIn('Số tiền | 100',extract('a.xlsx',f.getvalue()))
    def test_image(self):
        from PIL import Image
        f=io.BytesIO(); Image.new('RGB',(20,20)).save(f,format='PNG'); self.assertTrue(image_content(f.getvalue())['image_url'].startswith('data:image/jpeg;base64,'))
if __name__=='__main__': unittest.main()
