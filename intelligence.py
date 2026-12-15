"""V3 state, cost accounting and model selection; no network access here."""
import re, time, math
from datetime import datetime
from core import TZ, normalize
from web_ai import SECRET

RATES={'gpt-6-luna':(.1,.5),'gpt-6.1-terra':(1,5),'gpt-6.2-sol':(2,10),'gpt-6.3-astra':(8,40),'gpt-4.1-mini':(.4,1.6),'gpt-5.4-mini':(.75,4.5)}
DEFAULT_OWNER='gpt-6.2-sol'
DEFAULT_STAFF='gpt-6.2-sol'
ROUTER='gpt-6-luna'
DEEP='gpt-6.3-astra'

def period():
    now=datetime.now(TZ)
    return now.strftime('%Y-%m-%d'),now.strftime('%Y-%m')

def can_remember(s):
    return bool(s and not SECRET.search(s))

def select_model(q, owner, owner_model=DEFAULT_OWNER, staff_model=DEFAULT_STAFF, deep=False, attachment=False):
    if owner and deep: return DEEP
    if not attachment and re.fullmatch(r'(?:xin chao|chao|hello|hi|cam on|thanks|ok|okay|alo)(?: (?:em|anh|ban|azai))?',normalize(q)):
        return ROUTER
    return owner_model if owner else staff_model

def cost(model, inp, out, calls=0):
    i,o=RATES[model]
    return (inp*i+out*o)/1_000_000+calls*.01

def usage_cost(model,result):
    u=getattr(result,'usage',None)
    if u is None or getattr(u,'input_tokens',None) is None or getattr(u,'output_tokens',None) is None: return None
    calls=sum(getattr(x,'type',None)=='web_search_call' for x in (getattr(result,'output',[]) or []))
    return cost(model,u.input_tokens,u.output_tokens,calls)

class State:
    def __init__(self,db):
        self.db=db; self.c=db.c
        self.c.executescript('''
        CREATE TABLE IF NOT EXISTS v3_turns(id INTEGER PRIMARY KEY, chat INTEGER, thread INTEGER, uid INTEGER, q TEXT, a TEXT, created INTEGER);
        CREATE INDEX IF NOT EXISTS v3_turn_scope ON v3_turns(chat,thread,uid,id);
        CREATE TABLE IF NOT EXISTS v3_usage(id INTEGER PRIMARY KEY, day TEXT, month TEXT, uid INTEGER, model TEXT, usd REAL, pending INTEGER DEFAULT 1);
        CREATE INDEX IF NOT EXISTS v3_usage_month ON v3_usage(month,day,uid);
        CREATE TABLE IF NOT EXISTS v3_tasks(id INTEGER PRIMARY KEY, chat INTEGER, target TEXT, uid INTEGER, body TEXT, done INTEGER DEFAULT 0, created INTEGER);
        ''')
    def add_turn(self,chat,thread,uid,q,a):
        if not can_remember(q) or not can_remember(a): return
        with self.c:
            self.c.execute('INSERT INTO v3_turns(chat,thread,uid,q,a,created) VALUES(?,?,?,?,?,?)',(chat,thread or 0,uid,q[:3000],a[:6000],int(time.time())))
            self.c.execute('DELETE FROM v3_turns WHERE chat=? AND thread=? AND uid=? AND id NOT IN (SELECT id FROM v3_turns WHERE chat=? AND thread=? AND uid=? ORDER BY id DESC LIMIT 100)',(chat,thread or 0,uid,chat,thread or 0,uid))
    def history(self,chat,thread,uid):
        rows=self.c.execute('SELECT q,a FROM v3_turns WHERE chat=? AND thread=? AND uid=? ORDER BY id DESC LIMIT 12',(chat,thread or 0,uid)).fetchall()
        return [dict(r) for r in reversed(rows)]
    def clear(self,chat,uid):
        with self.c: return self.c.execute('DELETE FROM v3_turns WHERE chat=? AND uid=?',(chat,uid)).rowcount
    def amount(self,day=None,uid=None):
        _,month=period(); sql='SELECT COALESCE(SUM(usd),0) FROM v3_usage WHERE month=?'; args=[month]
        if day: sql+=' AND day=?'; args.append(day)
        if uid is not None: sql+=' AND uid=?'; args.append(uid)
        return float(self.c.execute(sql,args).fetchone()[0])
    def limits(self):
        return tuple(float(self.db.get(0,k,d)) for k,d in [('v3_month','60'),('v3_day','4'),('v3_staff_day','0.8')])
    def reserve(self,uid,is_owner,model,estimate):
        day,month=period(); m,d,s=self.limits()
        with self.c:
            # One process, synchronous SQLite writes; include pending calls in totals.
            if self.amount()+estimate>m or self.amount(day)+estimate>d or (not is_owner and self.amount(day,uid)+estimate>s): return None
            return self.c.execute('INSERT INTO v3_usage(day,month,uid,model,usd) VALUES(?,?,?,?,?)',(day,month,uid,model,estimate)).lastrowid
    def settle(self,ident,actual):
        if actual is None or not math.isfinite(actual) or actual<0: return
        with self.c: self.c.execute('UPDATE v3_usage SET usd=?,pending=0 WHERE id=?',(actual,ident))
    def add_task(self,chat,target,uid,body):
        with self.c: return self.c.execute('INSERT INTO v3_tasks(chat,target,uid,body,created) VALUES(?,?,?,?,?)',(chat,target,uid,body,int(time.time()))).lastrowid
    def tasks(self,chat):
        return self.c.execute('SELECT * FROM v3_tasks WHERE chat=? ORDER BY id DESC LIMIT 50',(chat,)).fetchall()
    def done(self,chat,ident,uid,username,is_owner):
        r=self.c.execute('SELECT * FROM v3_tasks WHERE chat=? AND id=? AND done=0',(chat,ident)).fetchone()
        if not r or not (is_owner or r['uid']==uid or (r['uid'] is None and username and r['target'].lower()=='@'+username.lower())): return False
        with self.c: self.c.execute('UPDATE v3_tasks SET done=1 WHERE chat=? AND id=?',(chat,ident))
        return True
