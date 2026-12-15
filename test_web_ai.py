import unittest
from types import SimpleNamespace as N
from web_ai import safe_public, should_reply, parse_route, Limits, citation_messages
class WebTests(unittest.TestCase):
    def test_privacy(self):
        self.assertFalse(safe_public('mật khẩu: abc'))
        self.assertFalse(safe_public('lương của nhân viên là bao nhiêu?'))
        self.assertFalse(safe_public('email foo@example.com'))
        self.assertTrue(safe_public('Giá vàng hôm nay bao nhiêu?'))
    def test_modes(self):
        self.assertTrue(should_reply('smart','Giá vàng bao nhiêu'))
        self.assertFalse(should_reply('smart','Chào mọi người'))
        self.assertTrue(should_reply('mention','Chào',True))
        self.assertFalse(should_reply('mention','Ai vậy?'))
        self.assertTrue(should_reply('all','Chào'))
    def test_route(self):
        self.assertEqual(parse_route('{"route":"web","query":"giá vàng hôm nay"}'),'giá vàng hôm nay')
        self.assertIsNone(parse_route('{"route":"web","query":"mật khẩu: abc"}'))
        self.assertIsNone(parse_route('{"route":"local","query":"hi"}'))
        self.assertIsNone(parse_route('bad json'))
    def test_limits(self):
        t=[0]; l=Limits(lambda:t[0]); keys=[('a',2),('all',3)]
        self.assertTrue(l.allow(keys)); self.assertTrue(l.allow(keys)); self.assertFalse(l.allow(keys)); t[0]=61; self.assertTrue(l.allow(keys))
    def test_citation(self):
        a=N(type='url_citation',url='https://example.com/?a=1&b=2',title='A & B',end_index=5)
        c=N(type='output_text',text='A < B, text',annotations=[a]); r=N(output=[N(type='message',content=[c])])
        out=citation_messages(r,5)
        self.assertIn('&lt;',out[0]); self.assertIn('<a href="https://example.com/?a=1&amp;b=2">[1]</a>',out[0]); self.assertIn('A &amp; B',out[-1])
        c.annotations=[]; self.assertEqual(citation_messages(r),[])
    def test_invalid_url(self):
        a=N(type='url_citation',url='javascript:alert(1)',title='bad',end_index=3)
        self.assertEqual(citation_messages(N(output=[N(type='message',content=[N(type='output_text',text='abc',annotations=[a])])])),[])
if __name__=='__main__': unittest.main()
