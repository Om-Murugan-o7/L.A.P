"""Explicit desktop actions. No speech-to-shell or simulated keystrokes."""
import os,re,shutil,subprocess
from pathlib import Path
from urllib.parse import quote_plus
import catalog
import actions as a
BIN=Path.home()/'.local/bin'
BUBBLE=str(BIN/'hypr-bubble')
TOOLS={
 'open window switcher':[str(BIN/'hyde-shell'),'rofilaunch','w'],
 'open file finder':[str(BIN/'hyde-shell'),'rofilaunch','f'],
 'open emoji picker':[str(BIN/'hyde-shell'),'emoji-picker'],
 'open glyph picker':[str(BIN/'hyde-shell'),'glyph-picker'],
 'open shortcut menu':[str(BIN/'hyde-shell'),'keybinds_hint'],
 'show desktop':[BUBBLE,'--minimize-all'],
 'minimize this window':[BUBBLE],
 'minimize other windows':[BUBBLE,'--minimize-others'],
 'minimize all windows':[BUBBLE,'--minimize-everywhere'],
 'restore all windows':[BUBBLE,'--restore-originals'],
 'open workspace picker':[str(BIN/'workspace-picker')],
 'open control wheel':[str(BIN/'desktop-wheel')],
 'open app launcher':[str(BIN/'hyde-shell'),'rofilaunch','d'],
}
FOLDERS=('downloads','documents','pictures','music','videos','desktop','home')
def dispatch(expr):
    result=a.run('hyprctl','eval','hl.dispatch('+expr+')')
    if result!='ok':raise RuntimeError('Hyprland could not complete the action.')
def spawn(cmd):
    subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def mapped():
    return [w for w in a.query('clients') if w.get('mapped') and not w.get('hidden') and w['workspace'].get('id',0)>0]
GROUPS={
 'coding':'code, android studio, antigravity, github desktop, insomnia, terminal',
 'design':'blender, gimp, inkscape, krita, obs studio',
 'study':'notes, writer, slides, spreadsheet, calculator',
 'media':'spotify, vlc, mpv, crunchyroll, video downloader',
 'gaming':'steam, heroic, tlauncher, sober',
 'chat':'whatsapp, telegram, discord, ferdium',
 'phone':'phone mirror, phone link, local send',
 'system':'system monitor, bluetooth settings, sound settings, display settings, network settings'}
def handle(q):
    if q in ('free space','storage','storage space','disk space','how much space is left'):
        disk=shutil.disk_usage(Path.home())
        return f'Home drive has {disk.free/2**30:.1f} GiB free out of {disk.total/2**30:.1f} GiB.'
    if q in ('app categories','app help','installed apps','what apps can you open'):
        return 'Ask for '+', '.join(GROUPS)+' apps. Say an app name and I will ask which workspace.'
    if q in ('workspace help','window help'):
        return 'Try Chrome seven, where is Chrome, send this window to workspace two, hide others, or restore all.'
    if q in ('shortcut help','keyboard shortcuts','keybindings'):
        return 'Say shortcut for Chrome, shortcut for scratchpad, or open shortcut menu.'
    if q in ('laptop help','system help'):
        return 'Try battery health, disk space, CPU usage, RAM usage, heat, Wi-Fi, or power status.'
    for group,names in GROUPS.items():
        if q in (group+' apps','list '+group+' apps','what '+group+' apps do i have'):
            return group.capitalize()+' apps: '+', '.join(n for n in names.split(', ') if n in a.APPS)+'.'

    if q in ('cpu usage','what is using my cpu','top cpu apps','what is using cpu'):return usage('cpu')
    if q in ('memory usage','ram usage','what is using my ram','top memory apps','what is using memory'):return usage('ram')
    if q in ('temperature','laptop temperature','cpu temperature'):
        import controls
        return controls.diagnostic().split('. ')[0]+'.'
    if q in ('what can you do' ,'voice commands','help'):
        return f'I know {len(a.APPS)} app names. Say app help, workspace help, shortcut help, or laptop help. Try Chrome two then Spotify four.'
    if q in ('list installed apps','what apps are installed'):
        return f'{len(catalog.rows())} desktop launchers. Run lap --apps for the full list.'
    if q in ('refresh apps','refresh app list'):
        catalog.refresh()
        a.refresh_apps()
        return f'Indexed {len(catalog.rows())} desktop launchers.'
    m=re.fullmatch(r"(?:(?:what is|what's|show|tell me) (?:the )?)?(?:keyboard )?(?:shortcut|keybind|key binding)s? (?:for|to) (?:open )?(.+)",q)
    if m:return catalog.lookup(m[1])
    if q in TOOLS:
        spawn(TOOLS[q])
        return 'Requested '+q+'.'
    if q in ('toggle scratchpad','open scratchpad','show scratchpad','hide scratchpad'):
        visible=any(m['specialWorkspace']['name']=='special' for m in a.query('monitors') if m['focused'])
        if q=='toggle scratchpad' or visible==(q=='hide scratchpad'):dispatch('hl.dsp.workspace.toggle_special()')
        return 'Scratchpad requested.'
    if q in ('toggle floating','toggle floating window'):
        dispatch('hl.dsp.window.float({action="toggle"})')
        return 'Toggled floating.'
    m=re.fullmatch('focus (left|right|up|down)',q)
    if m:
        dispatch('hl.dsp.focus({direction="'+m[1]+'"})')
        return 'Focus '+m[1]+'.'
    m=re.fullmatch(r'(?:move|send) (?:this |the |current |focused )?(?:window|app) to (?:workspace (.+)|(?:the )?(scratchpad))( silently)?',q)
    if m:
        dest='"special"' if m[2] else str(a.number(m[1]))
        if not m[2] and not 1<=int(dest)<=99:return 'Choose workspace 1 to 99.'
        if not a.query('activewindow').get('address'):return 'No focused window.'
        dispatch('hl.dsp.window.move({workspace='+dest+(',follow=false' if m[3] or q.startswith('send ') else '')+'})')
        return 'Window move requested.'
    if q in ('next workspace','previous workspace','last workspace','new workspace','first workspace'):
        current=a.query('activeworkspace')['id']
        last=max([1]+[w['id'] for w in a.query('workspaces') if w.get('id',0)>0])
        n={'next':current+1,'previous':current-1 if current>1 else last,'last':last,'new':last+1,'first':1}[q.split()[0]]
        return a.workspace(n) or f'Workspace {n} is active.'
    m=re.fullmatch(
        r"(?:(?:what is|what's|what do i have|what have i got)|"
        r"(?:(?:what|which|list|show)(?: all)?(?: the)? )?(?:apps|applications|windows)(?: are)?) "
        r"(?:currently )?(?:(?:open|running|visible) )?(?:on|in) "
        r"(?:(?:my|the) )?(?:(?:current|this) )?workspace(?: *(?:number |#)?(.+))?",q)
    if m:
        n=a.number(m[1]) if m[1] else a.query('activeworkspace')['id']
        if not 1<=n<=99:return 'Choose workspace 1 to 99.'
        from collections import Counter
        labels={'google-chrome':'Google Chrome','brave-browser':'Brave','kitty':'Kitty'}
        counts=Counter(labels.get(w.get('class'),w.get('class') or 'Unknown app')
                       for w in a.query('clients') if w.get('mapped') and w['workspace'].get('id')==n)
        apps=[name if count==1 else f'{name} ({count} windows)' for name,count in sorted(counts.items())]
        return f'Workspace {n}: '+(', '.join(apps) or 'no open windows')
    m=re.fullmatch(r'(?:where is|find|switch to|focus) (.+)',q)
    if m and m[1] in a.APPS:
        name=m[1]
        key={'chrome':'google chrome','browser':'google chrome','google chrome':'google chrome','vs code':'code','terminal':'kitty','files':'dolphin','visual studio code':'code','whatsapp':'whatsapp web'}.get(name,name)
        cmd=a.APPS[name]
        ids={catalog.norm(x.removesuffix('.desktop')) for x in cmd if x.endswith('.desktop')}
        if key=='google chrome':ids.add('google chrome stable')
        if key=='code':ids.add('code oss')
        windows=[w for w in mapped() if any(catalog.norm(v) in ids or key in catalog.norm(v).split() or key==catalog.norm(v) for v in (w.get('class',''),w.get('initialClass','')))]
        if not windows:return 'No matching visible window for '+name+'.'
        spaces=sorted({w['workspace']['id'] for w in windows})
        if q.startswith(('focus ','switch to ')):
            window=min(windows,key=lambda w:w.get('focusHistoryID',999) if w.get('focusHistoryID',-1)>=0 else 999)
            addr=window['address']
            if not re.fullmatch(r'0x[0-9a-fA-F]+',addr):return 'Window unavailable.'
            dispatch('hl.dsp.focus({window="address:'+addr+'"})')
            return f"Switching to {name} on workspace {window['workspace']['id']}."
        return name+' is on workspace '+', '.join(map(str,spaces))+'.'
    m=re.fullmatch('open (?:my |the )?('+'|'.join(FOLDERS)+')(?: folder)?',q)
    if m:
        folder=Path.home() if m[1]=='home' else Path(a.run('xdg-user-dir',m[1].upper()))
        if not folder.is_dir():return 'Folder unavailable.'
        spawn(['dolphin',str(folder)])
        return 'Opening '+m[1]+'.'
    m=re.fullmatch(r'search (google|youtube|github) for (.{1,250})',q)
    if m:
        base={'google':'https://www.google.com/search?q=','youtube':'https://www.youtube.com/results?search_query=','github':'https://github.com/search?q='}[m[1]]
        spawn(['xdg-open',base+quote_plus(m[2])])
        return 'Searching '+m[1]+'.'
    if q in ('battery health','battery report'):
        b=Path('/sys/class/power_supply/BAT0')
        def val(k):return int((b/k).read_text())
        return f"Battery at {val('capacity')} percent. Full capacity is {100*val('energy_full')/val('energy_full_design'):.0f} percent of design, after {val('cycle_count')} cycles."
    if q in ('gpu status','graphics status'):
        gpu=next(Path('/sys/class/drm').glob('card*/device/gpu_busy_percent'),None)
        return 'Radeon Vega usage is '+gpu.read_text().strip()+' percent.' if gpu else 'GPU reading unavailable.'
    if q in ('network status','wi-fi status','wifi status'):
        return 'Network '+a.run('nmcli','-t','-f','STATE','general')+'. Wi-Fi '+a.run('nmcli','radio','wifi')+'.'
    if q in ('bluetooth status','connected devices'):
        devices=a.run('bluetoothctl','devices','Connected').splitlines()
        return 'Bluetooth: '+(', '.join(x.split(' ',2)[-1] for x in devices) or 'no devices connected')
    if q in ("what's playing","what is playing","now playing"):
        return a.run('playerctl','metadata','--format','{{artist}} {{title}}')[:160] or 'No track details.'
    if q in ('current volume','current brightness','volume level','brightness level'):
        import controls
        name='brightness' if 'brightness' in q else 'volume'
        pct=controls.get(name)*100/(int(a.run('brightnessctl','max')) if name=='brightness' else 1)
        return f'{name.capitalize()} is {pct:.0f} percent.'
    m=re.fullmatch(r'(increase|raise|decrease|lower) (?:the )?(volume|brightness)(?: by (.+?)(?: percent)?)?',q)
    if m:
        import controls
        amount=a.number(m[3]) if m[3] else 5
        if not 1<=amount<=100:return 'Use an adjustment from 1 to 100 percent.'
        name=m[2]
        old=round(controls.get(name)*100/(int(a.run('brightnessctl','max')) if name=='brightness' else 1))
        pct=min(100,max(int(name=='brightness'),old+(amount if m[1] in ('raise','increase') else -amount)))
        return controls.handle(f'{name} {pct}')

def usage(kind):
    """Aggregate process names only. Never read command lines or browser titles."""
    import time
    from collections import Counter
    def snapshot():
        result={}
        for stat in Path('/proc').glob('[0-9]*/stat'):
            try:
                head,fields=stat.read_text(errors='replace').rsplit(')',1)
                v=fields.split()
                name=re.sub('[^A-Za-z0-9 ._+-]','',head.split('(',1)[1]) or 'other'
                result[(stat.parent.name,v[19])]=(name,int(v[11])+int(v[12]),int(v[21]))
            except (OSError,ValueError,IndexError):continue
        return result
    totals=Counter()
    before=snapshot()
    if kind=='cpu':
        start=time.monotonic()
        time.sleep(.65)
        after=snapshot()
        scale=100/((time.monotonic()-start)*os.sysconf('SC_CLK_TCK'))
        for k,(name,cpu,_) in after.items():
            if k in before:totals[name]+=max(0,cpu-before[k][1])*scale
        return 'CPU, percent of one core: '+', '.join(f'{n} {v:.0f} percent' for n,v in totals.most_common(3))
    for name,_,pages in before.values():totals[name]+=pages*os.sysconf('SC_PAGE_SIZE')/1048576
    return 'Approximate resident memory: '+', '.join(f'{n} {v:.0f} MiB' for n,v in totals.most_common(3))
