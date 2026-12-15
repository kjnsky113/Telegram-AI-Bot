import sqlite3, re, unicodedata, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

TZ = ZoneInfo('Asia/Ho_Chi_Minh')

def normalize(s):
    s = unicodedata.normalize('NFD', s.casefold()).replace('đ','d')
    return ' '.join(re.findall(r'\w+', ''.join(c for c in s if not unicodedata.combining(c))))

def parse_schedule(raw, now=None):
    now = now or datetime.now(TZ)
    if raw.lower().startswith('daily '):
        clock = datetime.strptime(raw[6:].strip(), '%H:%M').time()
        due = datetime.combine(now.date(), clock, TZ)
        if due <= now: due += timedelta(days=1)
        return int(due.timestamp()), clock.strftime('%H:%M')
    due = datetime.strptime(raw.strip(), '%Y-%m-%d %H:%M').replace(tzinfo=TZ)
    if due <= now: raise ValueError('Thời gian phải ở tương lai.')
    return int(due.timestamp()), None

def next_daily(clock, now=None):
    return parse_schedule('daily '+clock, now)[0]

class DB:
    def __init__(self, path):
        self.c = sqlite3.connect(path)
        self.c.row_factory = sqlite3.Row
        self.c.executescript('''
        CREATE TABLE IF NOT EXISTS settings(chat INTEGER, key TEXT, val TEXT, PRIMARY KEY(chat,key));
        CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, chat INTEGER, kind TEXT, q TEXT, a TEXT, UNIQUE(chat,kind,q));
        CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, chat INTEGER, thread INTEGER, target TEXT, uid INTEGER, body TEXT, due INTEGER, daily TEXT, active INTEGER DEFAULT 1, tries INTEGER DEFAULT 0);
        ''')
    def set(self, chat, key, val):
        with self.c: self.c.execute('INSERT INTO settings VALUES(?,?,?) ON CONFLICT(chat,key) DO UPDATE SET val=excluded.val',(chat,key,val))
    def get(self, chat, key, default='off'):
        row=self.c.execute('SELECT val FROM settings WHERE chat=? AND key=?',(chat,key)).fetchone()
        return row['val'] if row else default
    def learn(self, chat, kind, q, a):
        with self.c: self.c.execute('INSERT INTO memory(chat,kind,q,a) VALUES(?,?,?,?) ON CONFLICT(chat,kind,q) DO UPDATE SET a=excluded.a',(chat,kind,q,a))
    def memories(self, chat):
        return self.c.execute('SELECT * FROM memory WHERE chat=? ORDER BY id DESC',(chat,)).fetchall()
    def forget(self, chat, ident):
        with self.c: return self.c.execute('DELETE FROM memory WHERE chat=? AND id=?',(chat,ident)).rowcount
    def retrieve(self, chat, question):
        rows=self.c.execute('SELECT * FROM memory WHERE chat IN (?,0) ORDER BY id DESC',(chat,)).fetchall()
        tokens=set(normalize(question).split())
        examples=[]; rules=[]
        for r in rows:
            if r['kind']=='rule':
                rules.append(r['a']); continue
            qt=set(normalize(r['q']).split())
            score=len(tokens & qt)/max(1,len(tokens | qt))
            examples.append((score, int(r['chat']==chat),r['id'],r))
        examples.sort(key=lambda x:x[:3],reverse=True)
        return rules[:30], [dict(x[3]) for x in examples[:8]]
    def add_reminder(self, chat, thread, target, uid, body, due, daily):
        with self.c: return self.c.execute('INSERT INTO reminders(chat,thread,target,uid,body,due,daily) VALUES(?,?,?,?,?,?,?)',(chat,thread,target,uid,body,due,daily)).lastrowid
    def reminders(self, chat):
        return self.c.execute('SELECT * FROM reminders WHERE chat=? AND active=1 ORDER BY due',(chat,)).fetchall()
    def due(self, now=None):
        return self.c.execute('SELECT * FROM reminders WHERE active=1 AND due<=? ORDER BY due LIMIT 30',(int(time.time()) if now is None else now,)).fetchall()
    def cancel(self, chat, ident):
        with self.c: return self.c.execute('UPDATE reminders SET active=0 WHERE chat=? AND id=? AND active=1',(chat,ident)).rowcount
    def sent(self,r):
        with self.c:
            if r['daily']: self.c.execute('UPDATE reminders SET due=?,tries=0 WHERE id=?',(next_daily(r['daily']),r['id']))
            else: self.c.execute('UPDATE reminders SET active=0 WHERE id=?',(r['id'],))
    def retry(self,r, delay=60):
        with self.c: self.c.execute('UPDATE reminders SET due=?,tries=tries+1,active=? WHERE id=?',(int(time.time())+delay,int(r['tries']<9),r['id']))
