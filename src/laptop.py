"""Local ThinkPad commands. Only fixed operations and validated values."""
import re
from pathlib import Path
import actions as a
HYDE=str(Path.home()/'.local/bin/hyde-shell')
MENUS={
    'clipboard history':['cliphist','-c'], 'color picker':None,
    'theme picker':['theme.select'], 'wallpaper picker':['wallpaper','-GS'],
    'animation picker':['animations','--select'], 'game launcher':['gamelauncher'],
    'web search menu':['rofi.websearch'], 'region screenshot':['screenshot','s'],
    'freeze and snip':['screenshot','sf'], 'screen screenshot':['screenshot','m'],
    'ocr selection':['screenshot','sc']}
RESIZE={'wider':(30,0),'narrower':(-30,0),'taller':(0,30),'shorter':(0,-30)}
SIZES={'full screen':2,'maximize window':1,'exit full screen':0}
INFO={'audio status','keyboard light status','uptime','laptop overview','current app',
      'workspace overview','memory available','display status','day and date','gesture help',
      'notification status','activity help','microphone status','charging status'}
LIGHT='tpacpi::kbd_backlight'
LEVELS={'off':0,'low':1,'high':2,'on':2}
ALIASES={
 'clipboard':'clipboard history','show clipboard':'clipboard history','open clipboard':'clipboard history',
 'pick a color':'color picker','colour picker':'color picker','pick colour':'color picker',
 'themes':'theme picker','change theme':'theme picker','choose theme':'theme picker',
 'wallpapers':'wallpaper picker','change wallpaper':'wallpaper picker','choose wallpaper':'wallpaper picker',
 'animations':'animation picker','choose animations':'animation picker',
 'screenshot':'region screenshot','take screenshot':'region screenshot','take a screenshot':'region screenshot',
 'screen shot':'region screenshot','snip':'region screenshot','snip screen':'region screenshot',
 'full screenshot':'screen screenshot','full screen screenshot':'screen screenshot',
 'copy text from screen':'ocr selection','scan text':'ocr selection',
 'fullscreen':'full screen','go full screen':'full screen','maximize':'maximize window','maximise':'maximize window',
 'maximize this window':'maximize window','exit fullscreen':'exit full screen','unmaximize':'exit full screen',
 'normal window':'exit full screen','pin this window':'pin window','unpin this window':'unpin window',
 'mic status':'microphone status','sound status':'audio status','check my mic':'microphone status',
 'check microphone':'microphone status','check audio':'audio status','keyboard light':'keyboard light status',
 'what is open everywhere':'workspace overview','all workspaces':'workspace overview','list all windows':'workspace overview',
 'what is running':'workspace overview','which app is active':'current app','active app':'current app',
 'which app am i using':'current app','what app am i using':'current app',
 'laptop report':'laptop overview','check my laptop':'laptop overview','laptop health':'laptop overview',
 'how long has my laptop been on':'uptime','free ram':'memory available','ram available':'memory available',
 'screen resolution':'display status','monitor status':'display status','screen status':'display status',
 'touchpad gestures':'gesture help','gestures':'gesture help','gesture list':'gesture help',
 'today':'day and date','date':'day and date','what day is it':'day and date','what is the date':'day and date',
 'is my laptop charging':'charging status','am i charging':'charging status','charging':'charging status',
 'do not disturb':'notifications off','quiet notifications':'notifications off','allow notifications':'notifications on',
 'what can i do':'activity help','laptop activities':'activity help',
 'turn the volume up':'raise volume','turn the volume down':'lower volume','louder':'raise volume',
 'quieter':'lower volume','brighter':'raise brightness','dimmer':'lower brightness',
 'how much battery is left':'battery','how much battery do i have':'battery','how much battery left':'battery',
 'battery remaining':'battery','how much storage is left':'disk space','how much ram is free':'memory available',
 'play next song':'next track','play previous song':'previous track','skip this song':'next track',
 'battery life':'battery advice','how hot is my laptop':'cpu temperature',
 'internet status':'network status','check wifi':'wifi status','connected bluetooth devices':'bluetooth status',
 'what is my volume':'current volume','what is my brightness':'current brightness',
 'what is my current workspace':'current workspace','where am i':'current workspace',
 'what apps are open':'list apps','what is open here':'apps on current workspace',
 'hide all':'minimize all windows','bring everything back':'restore all windows','restore everything':'restore all windows'}
REPORTS={k:k for k in INFO|{'system status','battery health','battery advice','current workspace',
    'current brightness','current volume','battery','disk space','power status','cpu usage','ram usage',
    'cpu temperature','gpu status','network status','wifi status','bluetooth status','time'}}
REPORTS.update({'workspace':'current workspace','battery level':'battery','battery percentage':'battery','battery status':'battery',
    'charge level':'battery','remaining battery':'battery','battery percent':'battery','volume':'current volume',
    'brightness':'current brightness','date':'day and date','day':'day and date','storage':'disk space',
    'temperature':'cpu temperature','screen brightness':'current brightness','laptop status':'system status',
    'volume level':'current volume','mic status':'microphone status','free memory':'memory available',
    'open apps':'list apps','open windows':'list windows','running apps':'list apps'})
def canonical(q):
    if q in ALIASES:return ALIASES[q]
    report=re.fullmatch(r"(?:tell me|show me|check|what is|what's|whats|give me|read out)(?: (?:my|the|your|this|laptop|laptop's|current))* (.+)",q)
    if report and report[1] in REPORTS:return REPORTS[report[1]]
    adjust=re.fullmatch(r'(?:turn|put) (up|down) (?:my |the )?(?:screen )?(brightness|volume|sound|light)(?: (?:by )?(.+))?',q)
    if adjust:
        q=adjust[2]+' '+adjust[1]+(' '+adjust[3] if adjust[3] else '')
    q=re.sub(r'^(increase|decrease|reduce|raise|lower) (?:my |the )?(?:screen )?(brightness|volume|sound|light)(?: by)?(?: (.+))?$',
             lambda m:('raise' if m[1] in ('raise','increase') else 'lower')+' '+('volume' if m[2] in ('sound','volume') else 'brightness')+(' by '+m[3] if m[3] else ''),q)
    m=re.fullmatch(r'(?:open|show|start) (?:the )?(.+)',q)
    if m and ALIASES.get(m[1],m[1]) in MENUS:return ALIASES.get(m[1],m[1])
    m=re.fullmatch(r'(?:turn |set )?(?:(on|off) )?(?:the )?keyboard (?:back ?light|light)(?: (?:to )?(on|off|high|low|status))?',q)
    if m and not (m[1] and m[2]):return 'keyboard light '+(m[1] or m[2] or 'status')
    m=re.fullmatch(r'(?:make )?(?:(?:this |the )?(?:window|app) )?(wider|narrower|taller|shorter)',q)
    if m:return 'window '+m[1]
    m=re.fullmatch(r'(?:turn |set )?(?:the )?(volume|brightness|sound|light) (up|down)(?: (?:by )?(.+))?',q)
    if m:return ('raise ' if m[2]=='up' else 'lower ')+('volume' if m[1] in ('volume','sound') else 'brightness')+(' by '+m[3] if m[3] else '')
    m=re.fullmatch(r'(?:set |make )?(?:the |my )?(?:screen )?(volume|brightness|sound|light)(?: level)? (?:to |at )?([a-z0-9 -]+)',q)
    if m and a.number(m[2].removesuffix(' percent').replace('-',' '))>=0:
        return ('volume' if m[1] in ('volume','sound') else 'brightness')+' '+m[2].replace('-',' ')
    return q

def app_label(name):
    import catalog
    if not name:return 'app'
    if name.startswith(('chrome-','brave-')):
        for row in catalog.rows():
            if row['id'].removesuffix('.desktop').casefold()==name.casefold():
                return row['name'].split(' - ')[0]
        return 'web app'
    return {'google-chrome':'Chrome','brave-browser':'Brave','kitty':'Terminal','code':'VS Code'}.get(name,name)

def handle(q):
    import extras
    if q in MENUS:
        cmd=MENUS[q]
        extras.spawn([HYDE,*cmd] if cmd else ['hyprpicker','-an'])
        return 'Opening '+q+'.'
    if q=='activity help':
        return 'Try laptop overview, audio status, keyboard light low, screenshot, clipboard history, workspace overview, or make this window wider.'
    if q=='gesture help':
        from gesture_help import SUMMARY
        return SUMMARY
    if q in ('audio status','microphone status'):
        def device(kind):
            name=a.run('pactl','get-default-'+kind)
            route='Bluetooth' if name.startswith('bluez') else 'built-in' if name.startswith('alsa_') and '.pci-' in name else 'system'
            level=a.run('wpctl','get-volume','@DEFAULT_AUDIO_'+kind.upper()+'@')
            return route+' '+('microphone' if kind=='source' else 'output')+', '+('muted' if 'MUTED' in level else f'{float(level.split()[1])*100:.0f} percent')
        return device('source')+('.' if q=='microphone status' else '. '+device('sink')+'.')
    if q=='notification status' or q in ('notifications off','notifications on'):
        if q!='notification status':a.run('dunstctl','set-paused','true' if q.endswith('off') else 'false')
        return 'Notifications are '+('paused.' if a.run('dunstctl','is-paused')=='true' else 'enabled.')
    if q=='keyboard light status' or q in {'keyboard light '+k for k in LEVELS}:
        level=q.split()[-1]
        if level in LEVELS:a.run('brightnessctl','-q','-d',LIGHT,'set',str(LEVELS[level]))
        return 'Keyboard light is '+{'0':'off','1':'low','2':'high'}.get(a.run('brightnessctl','-d',LIGHT,'get'),'unavailable')+'.'
    if q=='day and date':
        from datetime import datetime
        return datetime.now().strftime('%A, %-d %B %Y.')
    if q=='uptime':
        h,m=divmod(int(float(Path('/proc/uptime').read_text().split()[0]))//60,60)
        return f"Up for {h} hour{'s' if h!=1 else ''} and {m} minute{'s' if m!=1 else ''}."
    if q=='memory available':
        mem=dict(line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())
        return f"{int(mem['MemAvailable'].split()[0])/1048576:.1f} GiB of RAM available."
    if q in ('charging status','laptop overview','battery advice'):
        import smart
        if q=='charging status':
            pct,status,*_=smart.reading()
            return f'Battery {pct} percent, {status.lower()}.'
        if q=='battery advice':return smart.advice(smart.reading())
        import controls
        return controls.diagnostic()+' '+handle('uptime')
    if q=='display status':
        return ' '.join(f"{m['name']} is {m['width']} by {m['height']} at {round(m['refreshRate'])} hertz." for m in a.query('monitors')) or 'No active display.'
    if q=='workspace overview':
        from collections import defaultdict,Counter
        spaces=defaultdict(Counter)
        for w in extras.mapped():spaces[w['workspace']['id']][app_label(w.get('class'))]+=1
        return '. '.join(f"Workspace {i}, "+', '.join((str(n)+' ' if n>1 else '')+key for key,n in spaces[i].items()) for i in sorted(spaces)) or 'No open windows.'
    if q in SIZES or q in ('pin window','unpin window','current app') or q in {'window '+k for k in RESIZE}:
        win=a.query('activewindow')
        if not win.get('address'):return 'No focused window.'
        if q=='current app':return f"{app_label(win.get('class'))} on workspace {win['workspace']['name']}."
        if q in SIZES:
            n=SIZES[q]
            extras.dispatch('hl.dsp.window.fullscreen_state({internal=%d,client=%d})'%(n,n))
        elif q in ('pin window','unpin window'):
            if bool(win.get('pinned'))==(q=='pin window'):return 'Window already '+('pinned.' if win.get('pinned') else 'unpinned.')
            if q=='pin window' and not win.get('floating'):return 'Say toggle floating first, then pin window.'
            extras.dispatch('hl.dsp.window.pin()')
        else:
            x,y=RESIZE[q.split()[1]]
            extras.dispatch('hl.dsp.window.resize({x=%d,y=%d,relative=true})'%(x,y))
        return 'Requested '+q+'.'
