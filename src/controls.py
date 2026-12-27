"""Allowlisted controls. Restore only values still owned by an active mode."""
import json,os,re,time,shutil
from pathlib import Path
from actions import run,number
runtime=Path(os.environ['XDG_RUNTIME_DIR'])/'hypr'/os.environ['HYPRLAND_INSTANCE_SIGNATURE']
store=runtime/'jarvis-mode.json'
sink='@DEFAULT_AUDIO_SINK@'
def get(key):
    if key=='brightness':return int(run('brightnessctl','get'))
    if key=='volume':return float(run('wpctl','get-volume',sink).split()[1])
    return run('dunstctl','is-paused')=='true'

def set_value(key,value):
    if key=='brightness':run('brightnessctl','-q','set',str(value))
    elif key=='volume':run('wpctl','set-volume',sink,str(value))
    else:run('dunstctl','set-paused',str(value).lower())

def save(state):
    tmp=store.with_suffix('.tmp')
    tmp.write_text(json.dumps(state))
    tmp.replace(store)

def undo():
    if not store.exists():return 'No active mode.'
    state=json.loads(store.read_text())
    for key,(old,new) in list(state['values'].items()):
        if get(key)==new:set_value(key,old)
        del state['values'][key]
        save(state)
    store.unlink()
    return 'Normal mode. Manual changes were preserved.'

def mode(name):
    if store.exists():
        return 'A mode is already active. Say normal mode before changing modes.'
    state={'name':name,'values':{}}
    targets={'focus':{'quiet':True},'night':{'brightness':25,'volume':.18},
             'movie':{'brightness':40,'quiet':True},'study':{'quiet':True,'volume':.25}}[name]
    try:
        for key,value in targets.items():
            old=get(key)
            if key=='brightness':value=max(1,round(int(run('brightnessctl','max'))*value/100))
            if key!='quiet':value=min(value,old)
            if value==old:continue
            state['values'][key]=[old,value]
            save(state)
            set_value(key,value)
            state['values'][key][1]=get(key)
        save(state)
    except Exception:
        if store.exists():undo()
        raise
    return name.capitalize()+' mode enabled. Say normal mode to restore.'

def diagnostic():
    mem={l.split(':')[0]:int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines()}
    cpu=next((int((p.parent/'temp1_input').read_text())/1000 for p in Path('/sys/class/hwmon').glob('*/name') if p.read_text().strip()=='k10temp'),None)
    message=f"CPU temperature {cpu:.0f} degrees Celsius. " if cpu is not None else ''
    return message+f"{mem['MemAvailable']/1048576:.1f} GiB of memory available. {shutil.disk_usage(Path.home()).free/2**30:.0f} GiB disk space free. Battery {Path('/sys/class/power_supply/BAT0/capacity').read_text().strip()} percent."

def handle(q):
    import devices
    if q in devices.RADIOS:return devices.radio(q)
    if q in ('system status','system diagnostic','system diagnostics','system health'):return diagnostic()
    if q in ('normal mode','restore settings','exit mode'):return undo()
    m=re.fullmatch(r'(?:enable |start |turn on )?(focus|movie|night|study) mode',q)
    if m:return mode(m[1])
    m=re.fullmatch(r'(?:set )?(?:the )?(volume|brightness)(?: to)? (.+)',q)
    if m:
        key=m[1]
        n=number(m[2].removesuffix(' percent').removesuffix('%'))
        minimum=1 if key=='brightness' else 0
        if not minimum<=n<=100:return f'Choose {key} between {minimum} and 100 percent.'
        set_value(key,max(1,round(int(run('brightnessctl','max'))*n/100)) if key=='brightness' else n/100)
        return f'{key.capitalize()} set to {n} percent.'
    if q in ('mute','unmute'):
        run('wpctl','set-mute',sink,'1' if q=='mute' else '0')
        return 'Muted.' if q=='mute' else 'Unmuted.'
    if q in ('pause music','resume music','next track','previous track'):
        run('playerctl',{'pause music':'pause','resume music':'play','next track':'next','previous track':'previous'}[q])
        return 'Playback updated.'
