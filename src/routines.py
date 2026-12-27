"""Named routines contain validated local commands, never executable code."""
import json,re,os,tempfile
from pathlib import Path
PATH=Path.home()/'.config/jarvis/routines.json'
DEFAULT={'morning':['time','system status'],
         'coding':['focus mode','terminal 2','code 2'],
         'study':['study mode','notes 3'],
         'entertainment':['spotify 4'],
         'evening':['night mode','battery','time'],
         'finish':['normal mode','automatic power']}
def save(data):
    PATH.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=PATH.parent,delete=False) as f:
        json.dump(data,f,indent=2)
        f.write('\n')
    os.replace(f.name,PATH)
def load():
    if not PATH.exists():save(DEFAULT)
    data=json.loads(PATH.read_text())
    if not isinstance(data,dict):raise ValueError('Check routines.json')
    return data
def format_list():
    return '\n'.join(k+' routine  →  '+'  +  '.join(v) for k,v in load().items())
def handle(q,answer,ask,guard):
    import sequence
    if q in ('routines','list routines','my routines'):return 'Routines: '+', '.join(load())+'.'
    m=re.fullmatch(r'save routine ([a-z ]{1,26}) as (.+)',q)
    if m:
        data=load()
        name=m[1].strip()
        if name in data:return 'That routine already exists. Choose a different name.'
        parts=sequence.split(m[2])
        if not 1<=len(parts)<=4 or not sequence.plan(parts):return 'Use one to four supported local commands.'
        data[name]=parts
        save(data)
        return 'Saved '+name+' routine.'
    q={'good morning':'morning routine','good evening':'evening routine','good night':'evening routine',
       'start coding':'coding routine','start studying':'study routine','finish work':'finish routine'}.get(q,q)
    match=re.fullmatch(r'(?:(?:run|start|my) )?(.+) routine',q)
    if not match:return None
    parts=load().get(match[1])
    if not isinstance(parts,list) or not 1<=len(parts)<=4 or not all(isinstance(item,str) for item in parts):
        return 'Unknown or invalid routine. Say list routines.'
    plan=sequence.plan(parts)
    if not plan:return 'Unsupported step. No routine actions started.'
    return sequence.execute(plan,answer,ask,guard)
