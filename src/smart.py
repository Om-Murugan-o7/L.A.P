"""Local, explicitly taught phrases, battery advice and reminders."""
import re,sqlite3,time,subprocess
from contextlib import contextmanager
from pathlib import Path
DB=Path.home()/'.local/state/jarvis/lap.sqlite'
@contextmanager
def store():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not DB.exists():DB.touch(mode=0o600,exist_ok=True)
    db=sqlite3.connect(DB,timeout=1)
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS phrases (heard TEXT PRIMARY KEY, command TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY, due INTEGER, message TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value INTEGER)')
            yield db
    finally:db.close()

def reading():
    root=Path('/sys/class')
    b=root/'power_supply/BAT0'
    def read(p):
        try:return p.read_text().strip()
        except OSError:return ''
    def num(p):
        s=read(p)
        return int(s) if s.isdigit() else None
    temp=next((num(d/'temp1_input') for d in (root/'hwmon').glob('hwmon*') if read(d/'name')=='k10temp'),None)
    return num(b/'capacity'),read(b/'status'),num(b/'power_now'),num(b/'energy_now'),temp

def advice(values):
    pct,status,power,energy,temp=values
    report=[f'Battery {pct} percent, {status.lower()}.' if pct is not None else 'Battery unavailable.']
    if temp is not None:report.append(f'CPU {temp/1000:.0f} degrees Celsius.')
    if status=='Discharging' and power:
        report.append(f'Draw {power/1e6:.1f} watts.')
        if energy:report.append(f'About {round(60*energy/power)} minutes at this rate.')
    if temp and temp>=78000:report.append('Check top CPU apps and pause heavy tasks.')
    elif status=='Discharging':
        if pct is not None and pct<=25:report.append('Plug in soon or say battery saver.')
        elif power and power>=12000000:report.append('Lower brightness and close unused browser tabs.')
        else:report.append('Automatic power is suitable.')
    return ' '.join(report)

def local(q):
    import actions,simple,sequence
    if q in ('battery advice','power advice','battery estimate','how long will my battery last'):return advice(reading())
    if q.startswith('teach '):
        heard,sep,dest=q[6:].partition(' means ')
        heard=heard.strip(' ,')
        cmd=simple.simplify(dest)
        if not sep or not 1<=len(heard)<=100 or not (simple.app_request(cmd) or sequence.allowed(cmd)):
            return 'Try teach work best seven means workspace seven. Use one supported command.'
        with store() as db:db.execute('REPLACE INTO phrases VALUES (?,?)',(heard,cmd))
        return f'Learned {heard} means {cmd}.'
    if q.startswith('forget phrase '):
        with store() as db:n=db.execute('DELETE FROM phrases WHERE heard=?',(q[14:],)).rowcount
        return 'Phrase removed.' if n else 'Unknown phrase.'
    if q in ('list corrections','learned phrases'):
        with store() as db:return '; '.join(f'{a} means {b}' for a,b in db.execute('SELECT * FROM phrases')) or 'No learned phrases.'
    if q.startswith('remind me'):
        m=re.fullmatch(r'remind me in (.+?) (minutes?|hours?) to (.{1,180})',q)
        if not m:return 'Try remind me in ten minutes to stretch.'
        n=1 if m[1] in ('a','an') else actions.number(m[1])
        duration=30 if m[1]=='half an' and m[2]=='hour' else n*(60 if m[2].startswith('hour') else 1)
        if not 1<=duration<=10080:return 'Choose one minute to seven days.'
        with store() as db:
            db.execute('INSERT INTO reminders(due,message) VALUES (?,?)',(int(time.time())+duration*60,m[3]))
        return f'Reminder set for {duration} minutes.'
    if q in ('list reminders','my reminders','reminders'):
        with store() as db:return '; '.join(f'{i}. {msg} at '+time.strftime('%a %H:%M',time.localtime(d)) for i,d,msg in db.execute('SELECT * FROM reminders ORDER BY due')) or 'No reminders.'
    if q.startswith('cancel reminder '):
        with store() as db:n=db.execute('DELETE FROM reminders WHERE id=?',(actions.number(q[16:]),)).rowcount
        return 'Reminder cancelled.' if n else 'Reminder not found.'
    m=re.fullmatch(r'(?:system |battery )?alerts (on|off)',q)
    if m:
        with store() as db:db.execute('REPLACE INTO settings VALUES ("alerts",?)',(int(m[1]=='on'),))
        return 'Battery and temperature alerts '+m[1]+'.'
    m=re.fullmatch(r'(battery|temperature) alert (?:at )?(.+?)(?: percent| degrees)?',q)
    if m:
        n=actions.number(m[2])
        lo,hi=(10,50) if m[1]=='battery' else (65,95)
        if not lo<=n<=hi:return f'Choose {lo} to {hi}.'
        with store() as db:
            db.executemany('REPLACE INTO settings VALUES (?,?)',[(m[1],n),('alerts',1)])
        return f'{m[1]} alert set to {n}.'

def correction(q):
    if not DB.exists():return None
    with store() as db:
        row=db.execute('SELECT command FROM phrases WHERE heard=?',(q,)).fetchone()
        return row[0] if row else None

def notify(msg):
    import html
    subprocess.run(['notify-send','-t','10000','--','LAP',html.escape(msg)],timeout=2,check=True)

last_check=0
active=set()
def tick():
    global last_check
    if not DB.exists():return
    now=time.time()
    with store() as db:
        for i,msg in db.execute('SELECT id,message FROM reminders WHERE due<=? ORDER BY due LIMIT 3',(now,)).fetchall():
            notify('Reminder · '+msg)
            db.execute('DELETE FROM reminders WHERE id=?',(i,))
        cfg=dict(db.execute('SELECT * FROM settings'))
    if not cfg.get('alerts'):
        active.clear()
        return
    if now-last_check<60:return
    last_check=now
    values=reading()
    pct,status,power,energy,temp=values
    flags={'battery':status=='Discharging' and pct is not None and pct<=cfg.get('battery',25),
           'heat':temp is not None and temp>=1000*cfg.get('temperature',85)}
    current={k for k,v in flags.items() if v}
    if current-active:notify(advice(values))
    active.intersection_update(current)
    active.update(current)

def window_classes(app):
    import actions as a,catalog,extras
    cmd=a.APPS[app]
    ids={catalog.norm(x.removesuffix('.desktop')) for x in cmd if x.endswith('.desktop')}
    for name in ('chrome','brave','firefox','kitty','terminal','files','code','spotify','telegram','obsidian','discord','vlc','kate','antigravity','writer','calc','impress'):
        if cmd==a.APPS.get(name):
            ids.update({'chrome':['google chrome','google chrome stable'],'brave':['brave browser'],'terminal':['kitty'],'files':['dolphin'],'code':['code oss','code'],'writer':['libreoffice writer'],'calc':['libreoffice calc'],'impress':['libreoffice impress']}.get(name,[name]))
    return ids

def reuse(app,dest):
    import actions as a,catalog,extras
    ids=window_classes(app)
    if not ids:return
    try:
        space=a.query('activeworkspace')['id'] if dest=='here' else int(dest)
        if not 1<=space<=99:return
        candidates=[w for w in extras.mapped() if w['workspace']['id']==space and catalog.norm(w.get('class','')) in ids and re.fullmatch('0x[0-9a-fA-F]+',w.get('address',''))]
    except (OSError,ValueError,subprocess.SubprocessError):return
    if candidates:
        w=min(candidates,key=lambda w:w.get('focusHistoryID',999))
        extras.dispatch('hl.dsp.focus({window="address:'+w['address']+'"})')
        for delay in (0,.08,.2):
            if delay:time.sleep(delay)
            if a.query('activewindow').get('address')==w['address']:
                return f'Focused {app} on workspace {space}.'
        return f'I could not verify focus for {app} on workspace {space}.'
