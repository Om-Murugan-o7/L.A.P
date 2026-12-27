"""Local commands only. Model replies and screen text never enter this dispatcher."""
import json,os,re,subprocess,shutil,time,catalog
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parent
DEFAULTS={'browser':['gtk-launch','google-chrome.desktop'],'chrome':['gtk-launch','google-chrome.desktop'],
      'firefox':['firefox'],'terminal':['kitty'],'files':['dolphin'],'file manager':['dolphin'],
      'code':['code'],'visual studio code':['code'],'telegram':['gtk-launch','org.telegram.desktop.desktop'],
      'libreoffice':['libreoffice'],'writer':['libreoffice','--writer']}
APPS={}
def refresh_apps():
    APPS.clear()
    APPS.update(catalog.launchers())
    APPS.update(DEFAULTS)
    aliases={'crunchyroll':'crunchyroll watch popular anime','crunchy roll':'crunchyroll watch popular anime',
        'heroic':'heroic games launcher','mpv':'mpv media player','photo viewer':'eye of gnome',
        'phone mirror':'scrcpy','screen mirror':'scrcpy','phone link':'kde connect',
        'network settings':'advanced network configuration','printer settings':'print settings',
        'archive manager':'ark','vm manager':'virtual machine manager','video player':'vlc media player',
        'android ide':'android studio','anti gravity':'antigravity','open web ui':'open webui',
        't launcher':'tlauncher','git hub desktop':'github desktop','drawing app':'krita',
        'presentation':'libreoffice impress','excel alternative':'libreoffice calc',
        'vs code':'code','v s code':'code','google chrome':'chrome','web browser':'chrome',
        'text editor':'kwrite','editor':'kate','whatsapp':'whatsapp web','whats app':'whatsapp web',
        'obs':'obs studio','o b s':'obs studio','vlc':'vlc media player','v l c':'vlc media player',
        'calculator':'qalculate','task manager':'mission center','system monitor':'mission center',
        'gimp':'gnu image manipulation program','image editor':'gnu image manipulation program',
        'bluetooth settings':'bluetooth manager','sound settings':'volume control',
        'spreadsheet':'libreoffice calc','calc':'libreoffice calc','slides':'libreoffice impress',
        'impress':'libreoffice impress','word processor':'writer','libre office':'libreoffice',
        'github':'github desktop','git hub':'github desktop','youtube music':'youtube music',
        'you tube':'youtube','screen recorder':'obs studio','notes':'obsidian','file explorer':'files',
        'local send':'localsend','display settings':'displays settings','virtual machines':'virtual machine manager'}
    if shutil.which('antigravity-ide'):APPS['antigravity']=['antigravity-ide']
    jar=Path.home()/'Downloads/TLauncher.jar'
    if jar.is_file() and shutil.which('java'):APPS['tlauncher']=['java','-jar',str(jar)]
    for alias,target in aliases.items():
        if target in APPS:APPS.setdefault(alias,APPS[target])
    global index_time
    index_time=catalog.INDEX.stat().st_mtime_ns
    return APPS
refresh_apps()

NUM=dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(),range(20)))
NUM.update(dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(),range(20,100,10))))
NUM['one hundred']=100
def number(text):
    text=text.strip()
    if re.fullmatch('[0-9]{1,3}',text):return int(text)
    if text in NUM:return NUM[text]
    a,_,b=text.partition(' ')
    if NUM.get(a,0)>=20 and 0<NUM.get(b,0)<10:return NUM[a]+NUM[b]
    return -1

def run(*args):
    return subprocess.check_output(args,text=True,timeout=5,stderr=subprocess.DEVNULL).strip()
def query(what):
    return json.loads(run('hyprctl','-j',what))
def workspace(n):
    if not 1<=n<=99:return 'Choose a workspace between 1 and 99.'
    if query('activeworkspace')['id']!=n:
        run('hyprctl','eval','hl.dispatch(hl.dsp.focus({workspace='+str(n)+'}))')
        for _ in range(10):
            if query('activeworkspace')['id']==n:break
            time.sleep(.05)
        else:return 'Workspace switch failed.'
    return None

def visible(space):
    return {w['address']:w for w in query('clients') if w.get('mapped') and not w.get('hidden')
            and w.get('workspace',{}).get('id')==space and w.get('address')}

def launch_window(name,command,space):
    import smart
    try:
        if space is None:space=query('activeworkspace')['id']
        before=visible(space)
        classes=smart.window_classes(name) | {catalog.norm(name)}
        proc=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,start_new_session=True)
        for delay in (.08,.15,.25,.4,.55,.7):
            time.sleep(delay)
            if proc.poll() not in (None,0):return 'Could not complete launch of '+name+'.'
            for address,w in visible(space).items():
                if address in before:continue
                if w.get('pid')==proc.pid or any(catalog.norm(w.get(k) or '') in classes for k in ('class','initialClass')):
                    return f'Opened {name} on workspace {space}.'
    except (OSError,ValueError,subprocess.SubprocessError,KeyError):
        return 'Could not complete launch of '+name+'.'
    return f'I could not verify a new {name} window on workspace {space}.'

def desktop(q):
    if q in ('current workspace','what workspace am i on','which workspace am i on'):
        return 'Current workspace is '+str(query('activeworkspace')['name'])+'.'
    if q in ('list workspaces','show workspaces'):
        ids=sorted(w['id'] for w in query('workspaces') if w.get('id',0)>0)
        return 'Workspaces: '+', '.join(map(str,ids))+'.'
    if q in ('list apps','list windows','what is open'):
        names=sorted({w['class'] for w in query('clients') if w.get('mapped') and w['workspace'].get('id',0)>0 and w.get('class')})
        return 'Open apps: '+', '.join(names[:10])+'.' if names else 'No visible applications.'
    m=re.fullmatch(r'(?:go to |switch to |switch )?workspace (.+)',q)
    if m:
        n=number(m[1])
        return workspace(n) or f'Workspace {n} is active.'
    m=re.fullmatch(r'(?:open|launch|start) (?:the )?(.+?)(?: (?:on|in) workspace (.+))?',q)
    if m:
        name=catalog.norm(m[1])
        if name not in APPS:return 'Unsupported app. Run lap --apps for the installed launchers.'
        if m[2]:
            if not 1<=number(m[2])<=99:return "Choose a workspace between 1 and 99."
            error=workspace(number(m[2]))
            if error:return error
        command=APPS[name]
        if m[2] and APPS[name]==DEFAULTS['chrome']:
            command=['google-chrome-stable','--new-window','chrome://newtab/']
        return launch_window(name,command,number(m[2]) if m[2] else None)

def handle(question):
    q=' '.join(question.lower().strip(' .?!').replace('work space','workspace').split())
    q=re.sub(r'^(?:hey |wake up )?lap[, ]+','',q).removeprefix('please ')
    import controls,extras,power10
    if not catalog.INDEX.exists() or catalog.INDEX.stat().st_mtime_ns!=index_time:refresh_apps()
    q=re.sub(r'^(?:can you |could you |would you )?(?:please |kindly )?', '',q).removesuffix(' please')
    q=q.replace('minimise','minimize').replace('scratch pad','scratchpad')
    q=re.sub(r'^(?:go to |switch to )?(?:the )?(next|previous|last|first|new) workspace$',r'\1 workspace',q)
    q=re.sub(r'^(?:create|open) (?:a )?new workspace$', 'new workspace',q)
    q=re.sub(r'^(?:open|go to|switch to) (?:the )?workspace (?!picker)(.+)$',r'workspace \1',q)
    q=re.sub(r'^(?:turn on|enable|start) (focus|night|movie|study) mode$',r'\1 mode',q)
    q=q.replace('wi fi status','wifi status')
    q=re.sub(r'(?<=\d)%',' percent',q)
    q=re.sub(r'^what(?: is|.s) (?:my |the )?(battery health|cpu usage|ram usage|gpu status|current volume|current brightness|cpu temperature)$',r'\1',q)
    q={'minimize everything':'minimize all windows','restore everything':'restore all windows',
       'minimize this app':'minimize this window','open launcher':'open app launcher',
       'app launcher':'open app launcher','control wheel':'open control wheel',
       'go to workspace':'open workspace picker','workspace picker':'open workspace picker',
       'turn up the volume':'raise volume','turn down the volume':'lower volume',
       'play music':'resume music','pause the music':'pause music','skip song':'next track',
       'previous song':'previous track','next song':'next track','show battery health':'battery health'}.get(q,q)
    import laptop
    try:
        return laptop.handle(q) or power10.handle(q) or extras.handle(q) or desktop(q) or controls.handle(q)
    except (OSError,subprocess.SubprocessError,RuntimeError):
        if q in ('pause music','resume music','next track','previous track','now playing'):
            return 'No available media player.'
        return 'Could not complete '+q+'.'
