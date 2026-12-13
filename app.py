"""Nail Salon Management System: Python standard library + SQLite."""
import argparse, json, sqlite3, os, re
from datetime import date, datetime, timedelta
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('SALON_DB', ROOT / 'data' / 'salon.db'))
STATUSES = ('予約済', '施術中', '完了', 'キャンセル')

def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init(seed=True):
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS staff(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, customer TEXT NOT NULL, staff_id INTEGER NOT NULL REFERENCES staff(id), day TEXT NOT NULL, start TEXT NOT NULL, duration INTEGER NOT NULL CHECK(duration BETWEEN 15 AND 240), service TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>=0), status TEXT NOT NULL CHECK(status IN ('予約済','施術中','完了','キャンセル')));
        CREATE INDEX IF NOT EXISTS idx_bookings ON bookings(day, staff_id, start);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);''')
        c.executemany('INSERT OR IGNORE INTO staff VALUES (?,?)', [(1,'スタッフ A'),(2,'スタッフ B'),(3,'スタッフ C')])
        if seed and not c.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone():
            today = date.today()
            sample = []
            for i in range(1, min(today.day, 12)):
                day = today.replace(day=i).isoformat()
                sample += [(f'サンプル客{i:02d}',1,day,'10:00',60,'ワンカラー',4480,'完了'),(f'サンプル客{i+20:02d}',2,day,'13:00',90,'デザイン',6980,'完了')]
            sample += [('サンプル客 A',1,today.isoformat(),'10:00',60,'ワンカラー',4480,'完了'),('サンプル客 B',2,today.isoformat(),'13:00',90,'マグネット',5980,'施術中'),('サンプル客 C',3,today.isoformat(),'15:00',120,'持ち込みデザイン',8980,'予約済')]
            c.executemany('INSERT INTO bookings(customer,staff_id,day,start,duration,service,price,status) VALUES (?,?,?,?,?,?,?,?)', sample)
            c.execute("INSERT INTO meta VALUES ('seeded')")

def minutes(t):
    h,m=map(int,t.split(':')); return h*60+m

def validate(data):
    try:
        customer=str(data['customer']).strip(); staff=int(data['staff_id']); day=str(data['day']); start=str(data['start']); duration=int(data['duration']); service=str(data['service']).strip(); price=int(data['price']); status=data['status']
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day): raise ValueError()
        date.fromisoformat(day)
        if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',start): raise ValueError()
        if not (1<=len(customer)<=80 and 1<=len(service)<=80 and 15<=duration<=240 and duration%15==0 and 0<=price<=1000000 and status in STATUSES): raise ValueError()
        if minutes(start)<600 or minutes(start)+duration>1380: raise ValueError()
    except (ValueError, KeyError, TypeError, OverflowError):
        raise ValueError('入力内容を確認してください（営業時間10:00〜23:00、15分単位の施術時間）。')
    return customer,staff,day,start,duration,service,price,status

def save(data, booking_id=None):
    values=validate(data); _,staff,day,start,duration,_,_,status=values
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        if not c.execute('SELECT 1 FROM staff WHERE id=?',(staff,)).fetchone(): raise ValueError('スタッフが存在しません。')
        if booking_id is not None and not c.execute('SELECT 1 FROM bookings WHERE id=?',(booking_id,)).fetchone(): raise LookupError('予約が見つかりません。')
        if status!='キャンセル':
            for b in c.execute("SELECT id,start,duration FROM bookings WHERE staff_id=? AND day=? AND status!='キャンセル'",(staff,day)):
                if b['id']!=booking_id and minutes(start)<minutes(b['start'])+b['duration'] and minutes(b['start'])<minutes(start)+duration:
                    raise ValueError('同じスタッフの予約時間が重複しています。')
        if booking_id is None:
            return c.execute('INSERT INTO bookings(customer,staff_id,day,start,duration,service,price,status) VALUES (?,?,?,?,?,?,?,?)',values).lastrowid
        c.execute('UPDATE bookings SET customer=?,staff_id=?,day=?,start=?,duration=?,service=?,price=?,status=? WHERE id=?', (*values,booking_id)); return booking_id

def list_bookings(month, staff=None, status=None, day=None):
    if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',month): raise ValueError('対象月が正しくありません。')
    q='SELECT b.*, s.name AS staff_name FROM bookings b JOIN staff s ON b.staff_id=s.id WHERE substr(b.day,1,7)=?'; p=[month]
    for field,val in [('staff_id',staff),('status',status),('day',day)]:
        if val: q+=f' AND b.{field}=?'; p.append(val)
    with connect() as c: return [dict(r) for r in c.execute(q+' ORDER BY b.day,b.start,b.id',p)]

def metrics(month):
    rows=list_bookings(month); completed=[b for b in rows if b['status']=='完了']; revenue=sum(b['price'] for b in completed)
    active=[b for b in rows if b['status']!='キャンセル']; by_staff={}
    for b in completed: by_staff[b['staff_name']]=by_staff.get(b['staff_name'],0)+b['price']
    today=date.today().isoformat()
    return {'revenue':revenue,'completed':len(completed),'bookings':len(active),'average':round(revenue/len(completed)) if completed else 0,'today':sum(b['day']==today for b in active),'staff_sales':by_staff}

class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, status=200):
        body=json.dumps(obj, ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def file(self, path, content_type):
        body=path.read_bytes(); self.send_response(200); self.send_header('Content-Type',content_type); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}; month=q.get('month',date.today().strftime('%Y-%m'))
        try:
            if u.path=='/': return self.file(ROOT/'templates'/'index.html','text/html; charset=utf-8')
            if u.path=='/style.css': return self.file(ROOT/'static'/'style.css','text/css; charset=utf-8')
            if u.path=='/app.js': return self.file(ROOT/'static'/'app.js','text/javascript; charset=utf-8')
            if u.path=='/api/bookings': return self.reply(list_bookings(month,q.get('staff'),q.get('status'),q.get('day')))
            if u.path=='/api/metrics': return self.reply(metrics(month))
            if u.path=='/api/staff':
                with connect() as c: return self.reply([dict(r) for r in c.execute('SELECT * FROM staff ORDER BY id')])
            self.reply({'error':'Not found'},404)
        except ValueError as e: self.reply({'error':str(e)},400)
    def write_booking(self, booking_id=None):
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384: raise ValueError('リクエストが正しくありません。')
            data=json.loads(self.rfile.read(length)); self.reply({'id':save(data,booking_id)},201 if booking_id is None else 200)
        except LookupError as e: self.reply({'error':str(e)},404)
        except (ValueError,TypeError) as e: self.reply({'error':str(e)},400)
    def do_POST(self):
        if self.path=='/api/bookings': return self.write_booking()
        self.reply({'error':'Not found'},404)
    def do_PUT(self):
        m=re.fullmatch(r'/api/bookings/(\d+)',self.path)
        if m: return self.write_booking(int(m.group(1)))
        self.reply({'error':'Not found'},404)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000); p.add_argument('--empty',action='store_true'); args=p.parse_args(); init(not args.empty)
    print(f'Open http://127.0.0.1:{args.port}  (Ctrl+C to stop)',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
