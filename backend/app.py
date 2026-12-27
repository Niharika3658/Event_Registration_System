import os, sqlite3, re
from pathlib import Path
from flask import Flask, request, jsonify, session, send_from_directory, redirect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
load_dotenv()
root=Path(__file__).resolve().parent.parent
app=Flask(__name__,static_folder=None)
app.secret_key=os.getenv('SECRET_KEY','local-development-key')
DB=root/'database'/'events.db'
def db():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
 (root/'database').mkdir(exist_ok=True)
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL,date TEXT NOT NULL,time TEXT NOT NULL,venue TEXT NOT NULL,seat_limit INTEGER NOT NULL CHECK(seat_limit>0)); CREATE TABLE IF NOT EXISTS registrations(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id INTEGER NOT NULL REFERENCES events(id),name TEXT NOT NULL,email TEXT NOT NULL,phone TEXT NOT NULL,college TEXT,ticket_type TEXT,registered_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(event_id,email)); CREATE TABLE IF NOT EXISTS organizers(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,password TEXT NOT NULL);''')
  if not c.execute('SELECT 1 FROM events').fetchone():
   import json
   for e in json.loads((root/'data'/'sample_events.json').read_text()): c.execute('INSERT INTO events(title,description,date,time,venue,seat_limit) VALUES(?,?,?,?,?,?)',tuple(e.values()))
  if not c.execute('SELECT 1 FROM organizers WHERE username=?',('admin',)).fetchone(): c.execute('INSERT INTO organizers(username,password) VALUES(?,?)',('admin',generate_password_hash(os.getenv('ORGANIZER_PASSWORD','EventAdmin123!'))))
def events(id=None):
 with db() as c:
  q='SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) registered, e.seat_limit-(SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) available FROM events e'
  return [dict(x) for x in c.execute(q+(' WHERE e.id=?' if id else ' ORDER BY e.date'),(id,) if id else ())]
@app.get('/')
def home(): return redirect('/index.html')
@app.get('/<path:file>')
def frontend(file): return send_from_directory(root/'frontend',file)
@app.get('/events')
def list_events(): return jsonify(events())
@app.get('/events/<int:id>')
def event(id):
 e=events(id); return (jsonify(e[0]),200) if e else (jsonify(error='Event not found'),404)
@app.post('/register')
def register():
 d=request.get_json(silent=True) or {}; name=str(d.get('name','')).strip(); email=str(d.get('email','')).strip().lower(); phone=str(d.get('phone','')).strip()
 if not re.fullmatch(r"[A-Za-z ]{2,60}",name) or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or not re.fullmatch(r'\d{10}',phone): return jsonify(error='Enter a valid name, email and 10-digit phone.'),400
 try: eid=int(d.get('event_id')); assert eid>0
 except (TypeError,ValueError,AssertionError): return jsonify(error='Invalid event ID'),400
 c=db()
 try:
  c.execute('BEGIN IMMEDIATE'); e=c.execute('SELECT seat_limit FROM events WHERE id=?',(eid,)).fetchone()
  if not e: return jsonify(error='Event not found'),404
  if c.execute('SELECT 1 FROM registrations WHERE event_id=? AND email=?',(eid,email)).fetchone(): return jsonify(error='Already registered for this event'),409
  if c.execute('SELECT COUNT(*) FROM registrations WHERE event_id=?',(eid,)).fetchone()[0]>=e['seat_limit']: return jsonify(error='Event Full'),409
  cur=c.execute('INSERT INTO registrations(event_id,name,email,phone,college,ticket_type) VALUES(?,?,?,?,?,?)',(eid,name,email,phone,str(d.get('college','')).strip()[:100],str(d.get('ticket_type','General'))[:30])); c.commit(); return jsonify(registration_id=cur.lastrowid),201
 finally: c.close()
@app.post('/organizer/login')
def login():
 d=request.get_json(silent=True) or {}
 with db() as c: o=c.execute('SELECT * FROM organizers WHERE username=?',(d.get('username',''),)).fetchone()
 if not o or not check_password_hash(o['password'],str(d.get('password',''))): return jsonify(error='Invalid login'),401
 session.clear(); session['organizer']=o['id']; return jsonify(message='Logged in')
@app.get('/organizer/registrations')
def registrations():
 if not session.get('organizer'): return jsonify(error='Login required'),401
 eid=request.args.get('event_id',type=int)
 if not eid: return jsonify(error='Select an event'),400
 with db() as c: rows=[dict(r) for r in c.execute('SELECT id,name,email,phone,college,ticket_type,registered_at FROM registrations WHERE event_id=?',(eid,))]
 return jsonify(rows)
@app.post('/organizer/logout')
def logout(): session.clear(); return jsonify(message='Logged out')
init()
if __name__=='__main__': app.run(debug=True)
