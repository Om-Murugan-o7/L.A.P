"""Addressed window actions through Hyprland and the existing bubble owner."""
import re,time
import actions as a,catalog,extras,smart

def minimized(w):
    return w['workspace']['name']=='special:appbubble-'+w['address']

def handle(q,ask):
    if q in ('list minimized apps','minimized apps','list bubbles'):
        names=[w['class'] for w in a.query('clients') if minimized(w)]
        return 'Minimized: '+', '.join(names) if names else 'No minimized windows.'
    if q in ('restore all windows','minimize all windows','minimize other windows','minimize this window'):
        return None
    if q in ('restore all apps','restore everything'):return extras.handle('restore all windows')
    if q in ('minimize all apps','minimize everything'):return extras.handle('minimize all windows')
    match=re.fullmatch(r'(close|minimize|restore|hide)(?: (.+))?',q)
    if not match:return None
    op,name=match.groups()
    if op=='hide':op='minimize'
    name=(name or '').removeprefix('the ')
    if name in ('','app','window','this','it','this app','current app','this window','current window','last app','last window'):
        if op=='restore':
            windows=[w for w in a.query('clients') if minimized(w)]
            if len(windows)>1:
                extras.spawn([extras.BUBBLE,'--swipe-up'])
                return 'Choose a bubble or say restore and the app name.'
        else:
            w=a.query('activewindow')
            windows=[w] if w and w.get('workspace',{}).get('id',0)>0 else []
    else:
        parts=re.fullmatch(r'(.+?)(?: (?:in|on) workspace (.+))?',name)
        name=catalog.norm(parts[1].removesuffix(' app').removesuffix(' window'))
        if name not in a.APPS:return 'Say an installed app name or this window.'
        space=a.number(parts[2]) if parts[2] else None
        if space is not None and not 1<=space<=99:return 'Choose workspace 1 to 99.'
        if space and op=='restore':return 'Say restore and the app name. It returns to its original workspace.'
        ids=smart.window_classes(name)
        pool=[w for w in a.query('clients') if minimized(w)] if op=='restore' else extras.mapped()
        windows=[w for w in pool if catalog.norm(w.get('class','')) in ids and (not space or w['workspace']['id']==space)]
    if not windows:return 'No matching minimized window.' if op=='restore' else 'No matching open window.'
    if len(windows)>1:
        if op=='restore':
            extras.spawn([extras.BUBBLE,'--swipe-up'])
            return 'Several windows match. Choose the bubble you want.'
        return 'Several windows match. Focus one and say '+op+' this window.'
    w=windows[0]
    addr=w['address']
    if not re.fullmatch('0x[0-9a-fA-F]+',addr):return 'Window unavailable.'
    label=w.get('class') or 'window'
    if op=='close':
        if not any(all(v.get(k)==w.get(k) for k in ('address','pid','class','workspace')) for v in extras.mapped()):
            return 'Window changed. Close cancelled.'
        extras.dispatch('hl.dsp.window.close({window="address:'+addr+'"})')
        return 'Requested close for '+label+'.'
    if op=='minimize' and len(w.get('grouped',[]))>1:return 'Ungroup this window first.'
    extras.spawn([extras.BUBBLE,'--'+op+'-window',addr])
    for delay in (.12,.2,.35,.5):
        time.sleep(delay)
        current=next((v for v in a.query('clients') if v['address']==addr),None)
        if current and op=='minimize' and minimized(current):return 'Minimized '+label+'.'
        if current and op=='restore' and current.get('workspace',{}).get('id',0)>0:
            return f'Restored {label} to workspace {current["workspace"]["id"]}.'
    return 'Could not confirm the window change.'

def select_apps(space,counts):
    import json,subprocess
    try:
        result=subprocess.run(['/usr/bin/python',str(a.ROOT/'clear_list.py')],
            input=json.dumps([space,counts]),text=True,capture_output=True,timeout=65,check=True)
        if not result.stdout.strip():return set()
        data=json.loads(result.stdout)
        names=data.get('keep') if isinstance(data,dict) else None
        if isinstance(names,list) and all(isinstance(n,str) and n in counts for n in names):
            return set(counts).difference(names)
    except (OSError,ValueError,subprocess.SubprocessError):pass
    return None

def workspace_action(op,ask,guard,target=None):
    from collections import Counter
    initial=a.query('activeworkspace').get('id',0)
    space=target or initial
    if space<=0:return 'Choose a numbered workspace first.'
    def snapshot():
        return {w['address']:(w.get('pid'),w.get('class') or w.get('initialClass') or 'Unknown app')
                for w in a.query('clients') if w.get('mapped') and w['workspace'].get('id')==space}
    windows=snapshot()
    if not windows:return f'Workspace {space} is already empty.'
    if op=='minimize':
        if not guard():return 'Cancelled.'
        extras.spawn([extras.BUBBLE,'--minimize-workspace',str(space)])
        return f'Minimizing workspace {space} into bubbles.'
    counts=Counter(name for pid,name in windows.values())
    if not guard():return 'Cancelled.'
    selected=select_apps(space,counts)
    if selected is None:return 'Could not open app selector. No windows closed.'
    if not selected:return 'No windows closed.'
    if not guard() or a.query('activeworkspace').get('id')!=initial or snapshot()!=windows:
        return 'Workspace changed. No windows closed.'
    sent=0
    for addr,identity in windows.items():
        if identity[1] not in selected:continue
        if not guard() or a.query('activeworkspace').get('id')!=initial:break
        if not re.fullmatch('0x[0-9a-fA-F]+',addr) or snapshot().get(addr)!=identity:continue
        extras.dispatch('hl.dsp.window.close({window="address:'+addr+'"})')
        sent+=1
    return f'Sent {sent} close requests on workspace {space}. Check for save prompts.'
