"""Validate the entire local command list before starting any step."""
import re,time,subprocess
import simple,actions,context8,devices
KNOWN=set(simple.SHORT.values())|{
    'open downloads','open documents','open pictures','open videos','open home','open music','open desktop',
    'previous workspace','new workspace','last workspace','first workspace','next workspace','battery health','battery',
    'time','current workspace','list apps','list workspaces','system status','screen summary','power status',
    'battery saver','balanced mode','automatic power','performance mode','current volume','current brightness',
    'show desktop','restore all windows','minimize other windows','minimize all windows','minimize this window',
    'open workspace picker','open control wheel','open app launcher','toggle floating','toggle scratchpad',
    'focus mode','movie mode','study mode','night mode','normal mode','now playing','next track','previous track'}
KNOWN-= {'read my screen','summarize my screen','screen summary'}
import laptop
KNOWN.update(laptop.INFO | {'disk space','cpu usage','ram usage','gpu status','cpu temperature',
    'wifi status','network status','bluetooth status','battery advice','list windows','list minimized apps',
    'notifications on','notifications off','keyboard light low','keyboard light high','keyboard light off',
    'keyboard light on','apps on current workspace'})
def allowed(q):
    if q in KNOWN or q in devices.RADIOS:return True
    if re.fullmatch('focus (left|right|up|down)',q):return True
    if q.startswith('workspace '):return 1<=simple.number(q)<=99
    m=re.fullmatch(r'(?:set )?(brightness|volume) (?:to )?(.+?)(?: percent)?',q)
    if m:return int(m[1]=='brightness')<=actions.number(m[2])<=100
    m=re.fullmatch(r'(?:increase|raise|decrease|lower) (?:the )?(volume|brightness)(?: by (.+?)(?: percent)?)?',q)
    if m:return not m[2] or 1<=actions.number(m[2])<=100
    return False

def split(text):
    if simple.clean(text) in laptop.INFO or simple.clean(text) in laptop.MENUS:return [text]
    if re.match(r'^(search|google) ',text,re.I) or simple.app_request(simple.clean(text)):return [text]
    return re.split(r'\s+(?:and then|and|then|followed by)\s+|\s*;\s*',text,flags=re.I)
def plan(parts):
    result=[]
    for part in parts:
        q=context8.follow(simple.simplify(part))
        req=simple.app_request(q)
        if not req and not allowed(q):return None
        result.append((q,req))
    return result
def execute(steps,answer,ask,guard):
    resolved=[]
    for q,req in steps:
        if req:
            name,dest=req
            if dest is None:
                if not guard():return 'Cancelled.'
                dest=simple.ask_workspace(ask)
            if not dest or dest=='cancel':return 'Cancelled.'
            q=name+' '+dest
        resolved.append(q)
    replies=[]
    for i,q in enumerate(resolved):
        if not guard():return 'Stopped.'
        try:result=simple.run(q,answer,ask)
        except (OSError,subprocess.SubprocessError,RuntimeError):
            replies.append('Stopped at '+q+'.')
            break
        replies.append(result)
        if result.startswith(('I could not verify','Could not complete','No available media player','Cancelled','Choose ','Workspace switch failed','Unsupported','A mode is already')):break
        if i+1<len(resolved) and result.startswith('Opening '):time.sleep(.65)
    return ' '.join(replies)
def run(text,answer,ask=None,guard=lambda:True):
    import routines,smart
    q=simple.clean(text)
    import gesture_help
    guide=gesture_help.answer(q)
    if guide:return guide
    import keyhelp
    keys=keyhelp.question(q)
    if keys is not None:return keys
    session=devices.session(q,ask,guard)
    if session is not None:return session
    workspace_action=re.fullmatch(r'(clear|minimize) (?:(?:the |my )?(?:current |this )?)workspace(?:[ :#]*(?:number )?([a-z0-9 ]+))?',q)
    if workspace_action:
        import window_control
        target=None
        if workspace_action[2]:
            target=simple.number(workspace_action[2])
            if not 1<=target<=99:return 'Choose workspace 1 to 99.'
            if workspace_action[1]!='clear':return 'Minimize workspace works on the current workspace only.'
        return window_control.workspace_action(workspace_action[1],ask,guard,target)
    result=smart.local(q)
    if result is not None:return result
    corrected=smart.correction(q)
    if corrected:return simple.run(corrected,answer,ask)
    routine=routines.handle(simple.clean(text),answer,ask,guard)
    if routine is not None:return routine
    parts=split(text)
    if len(parts)==1:return simple.run(text,answer,ask)
    if len(parts)>4:return 'Please give up to four commands at once.'
    steps=plan(parts)
    if steps:return execute(steps,answer,ask,guard)
    if any(plan([p]) for p in parts):return 'I missed a step. Nothing changed. Try one command at a time.'
    return answer(text)
