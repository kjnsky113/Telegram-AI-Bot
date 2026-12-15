import unittest
from datetime import datetime
from core import DB, TZ, parse_schedule, normalize
class CoreTests(unittest.TestCase):
    def setUp(self): self.db=DB(':memory:')
    def tearDown(self): self.db.c.close()
    def test_memory_isolation(self):
        self.db.learn(1,'example','Giá bao nhiêu','60%')
        self.db.learn(2,'example','Giá bao nhiêu','50%')
        self.db.learn(0,'rule','No secrets','No secrets')
        rules,examples=self.db.retrieve(1,'gia bao nhieu')
        self.assertEqual(examples[0]['a'],'60%'); self.assertEqual(len(examples),1)
        self.assertEqual(rules,['No secrets']); self.assertEqual(self.db.forget(2,examples[0]['id']),0)
    def test_schedule(self):
        now=datetime(2026,12,16,10,0,tzinfo=TZ)
        due,repeat=parse_schedule('daily 09:00',now)
        self.assertEqual(datetime.fromtimestamp(due,TZ).day,17); self.assertEqual(repeat,'09:00')
        with self.assertRaises(ValueError): parse_schedule('2026-12-16 09:00',now)
    def test_reminder(self):
        i=self.db.add_reminder(1,None,'@tester',None,'test',10,None)
        self.assertEqual(len(self.db.due(10)),1); self.assertEqual(self.db.cancel(2,i),0)
        self.db.sent(self.db.due(10)[0]); self.assertEqual(self.db.due(20),[])
    def test_settings(self):
        self.db.set(1,'enabled','on'); self.assertEqual(self.db.get(2,'enabled'),'off'); self.assertEqual(self.db.get(1,'enabled'),'on')
    def test_normalize(self): self.assertEqual(normalize('Đổi giá!'),'doi gia')
if __name__=='__main__': unittest.main()
