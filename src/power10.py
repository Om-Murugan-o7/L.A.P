"""T495 app-level workload policy. No privileged changes or extra daemon."""
import os
from pathlib import Path
from typing import NamedTuple
state=Path(os.environ['XDG_RUNTIME_DIR'])/'jarvis-power'
class Budget(NamedTuple):
    label:str
    ms:int
    sample:int
    threads:int
    keep:str

def policy(ac,capacity,heat,mode):
    if heat is not None and heat>=85000:return Budget('cooling',0,5,2,'0s')
    if not ac and capacity is not None and capacity<=25:return Budget('low battery',0,5,2,'0s')
    if mode=='saver':return Budget('saver',200,4,2,'0s')
    if heat is not None and heat>=78000:return Budget('warm',167,3,2,'15s')
    if mode=='performance' and ac:return Budget('performance',67,1,4,'2m')
    if ac:return Budget('balanced',83,1,3,'1m')
    return Budget('battery',125,2,2,'15s')

def read(path):
    try:return path.read_text().strip()
    except OSError:return ''
def current():
    def num(path):
        s=read(path)
        return int(s) if s.isdigit() else None
    root=Path('/sys/class')
    heat=next((num(d/'temp1_input') for d in (root/'hwmon').glob('hwmon*') if read(d/'name')=='k10temp'),None)
    return policy(num(root/'power_supply/AC/online')==1,num(root/'power_supply/BAT0/capacity'),heat,read(state))
def handle(q):
    modes={'battery saver':'saver','save battery':'saver','power saver':'saver','performance mode':'performance',
           'automatic power':'auto','balanced mode':'auto','saver off':'auto'}
    if q in modes:state.write_text(modes[q])
    elif q not in ('power status','power mode','power'):return None
    b=current()
    return f'LAP power setting {read(state) or "auto"}. Currently {b.label}, using up to {b.threads} local AI threads.'
