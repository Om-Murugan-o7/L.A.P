"""Short, deterministic English phrases. Never turn model replies into commands."""
import re
import actions,catalog,context8
WORDS={'sound':'volume','audio':'volume','light':'brightness','bright':'brightness','screen light':'brightness'}
SHORT={
 'keys':'open shortcut menu','keybind':'open shortcut menu','shortcut':'open shortcut menu','key bindings':'open shortcut menu','snipping':'region screenshot','theme':'theme picker','wallpaper':'wallpaper picker',

 'window switcher':'open window switcher','switch windows':'open window switcher',
 'file finder':'open file finder','find files':'open file finder','search files':'open file finder',
 'emoji':'open emoji picker','emoji picker':'open emoji picker','open emoji':'open emoji picker',
 'glyph picker':'open glyph picker','symbols':'open glyph picker','shortcut menu':'open shortcut menu',
 'show shortcuts':'open shortcut menu','shortcuts':'open shortcut menu','shortcut help':'shortcut help',
 'keybinds':'open shortcut menu','open shortcuts':'open shortcut menu','free storage':'disk space',
 'what can i say':'help','list commands':'help','what are your commands':'help',
 'time now':'time','charge':'battery','battery level':'battery','battery percentage':'battery','how much charge':'battery',
 'health':'battery health','temperature':'cpu temperature','heat':'cpu temperature','cpu':'cpu usage','gpu':'gpu status',
 'ram':'ram usage','memory':'ram usage','system':'system status','status':'system status','laptop status':'system status',
 'wifi':'wifi status','wi fi':'wifi status','wi-fi':'wifi status','internet':'network status','bluetooth':'bluetooth status',
 'read':'read my screen','screen read':'read my screen','read this':'read my screen','summary':'summarize my screen',
 'summarise':'summarize my screen','screen summary':'summarize my screen','summarize this':'summarize my screen',
 'apps':'list apps','windows':'list windows','workspaces':'list workspaces','desktops':'list workspaces',
 'workspace':'current workspace','which workspace':'current workspace','next desktop':'next workspace','back desktop':'previous workspace',
 'workspace back':'previous workspace','new desktop':'new workspace','scratchpad':'toggle scratchpad','float':'toggle floating',
 'minimize':'minimize this window','hide this':'minimize this window','hide others':'minimize other windows',
 'minimize all':'minimize all windows','restore':'restore all windows','restore all':'restore all windows',
 'desktop':'show desktop','wheel':'open control wheel','launcher':'open app launcher','picker':'open workspace picker',
 'pause':'pause music','play':'resume music','resume':'resume music','music pause':'pause music','music play':'resume music',
 'next song':'next track','previous song':'previous track','song name':'now playing','silence':'mute','sound off':'mute',
 'sound on':'unmute','un mute':'unmute','focus':'focus mode','study':'study mode','night':'night mode','movie':'movie mode',
 'normal':'normal mode','mode off':'normal mode','cancel mode':'normal mode','commands':'help',
 'downloads':'open downloads','pictures':'open pictures','documents':'open documents','videos':'open videos'}
CANCEL={'cancel','never mind','nevermind','stop','no','leave it','nothing','skip'}
def clean(text):
    q=' '.join(text.lower().strip(' ,.!?').replace('’',"'").split())
    q=re.sub(r'^(?:(?:hey |wake up )?lap|can you|could you|would you|please|kindly|i want to|i want|give me|show me)[, ]+','',q)
    q=re.sub(r'^(?:please|kindly) ','',q).removesuffix(' please')
    q=re.sub(r'\bwork[ -]?space\b','workspace',q).replace('scratch pad','scratchpad').replace('minimise','minimize')
    q=re.sub(r'(?<=\d)%',' percent',q)
    return re.sub(r'(?<=[a-z])-(?=[a-z])',' ',q).replace(', ',' ')
def number(s):
    s=clean(s)
    s=re.sub(r'^(?:(?:on|in|to|the|workspace|desktop|number|no) +)+','',s).strip('# ')
    s={'one st':'one','first':'one','second':'two','third':'three','fourth':'four','fifth':'five','sixth':'six','seventh':'seven','eighth':'eight','ninth':'nine','tenth':'ten'}.get(s,s)
    return actions.number(s)
def destination(s):
    q=clean(s)
    if q in CANCEL:return 'cancel'
    if q in ('here','same','current','this one','this','this workspace','current workspace','same workspace','open here'):return 'here'
    if q in ('new','new workspace','next','next workspace','last','previous','previous workspace'):
        return q.split()[0]
    n=number(q)
    return str(n) if 1<=n<=99 else None
def simplify(text):
    q=clean(text)
    q=re.sub(r'^work[ -]?spaces?\s*[:#-]?\s*(?=\d+\Z)','workspace ',q)
    import devices
    toggle=devices.toggle(q)
    if toggle:return toggle
    if q in actions.APPS:return q
    import laptop
    q=laptop.canonical(q)
    if q in SHORT:return SHORT[q]
    if q in laptop.INFO or q in laptop.MENUS:return q
    if q in ('next','back','previous','new'):return ('previous' if q=='back' else q)+' workspace'
    if q in ('left','right','up','down'):return 'focus '+q
    if q in ('save power','battery saving','low power'):return 'battery saver'
    if q in ('auto power','power auto'):return 'automatic power'
    if q.startswith('youtube ' ) and q!='youtube music' and not destination(q[8:]):return 'search youtube for '+q[8:].removeprefix('search ').removeprefix('for ')
    if q.startswith('github search '):return 'search github for '+q[14:]
    if q in ('music','music on'):return 'resume music'
    if q in ('music off','stop music'):return 'pause music'
    if q in CANCEL:return 'cancel'
    m=re.fullmatch(r'(?:set |make )?(volume|sound|audio|brightness|bright|screen light|light)(?: (.*))?',q)
    if m:
        kind=WORDS.get(m[1],m[1]); value=m[2] or ''
        if not value:return 'current '+kind
        change=re.fullmatch('(up|down|more|less|increase|decrease|reduce)(?: (.+))?',value)
        if change:
            return ('raise ' if change[1] in ('up','more','increase') else 'lower ')+kind+(' by '+change[2] if change[2] else '')
        return kind+' '+value.removeprefix('to ')
    m=re.fullmatch(r'(?:go|switch|desktop|workspace|go to|move to) (.+)',q)
    if m and 1<=number(m[1])<=99:return 'workspace '+str(number(m[1]))
    m=re.fullmatch(r'(?:shortcut|key|keys|keybind) (?:for )?(.+)',q)
    if m:return 'shortcut for '+m[1]
    m=re.fullmatch(r'(?:where|find) (?:is )?(.+)',q)
    if m:return 'where is '+m[1]
    m=re.fullmatch(r'(?:move|send) (?:it |this )?(?:to )?(.+)',q)
    if m and 1<=number(m[1])<=99:return q.split()[0]+' window to workspace '+str(number(m[1]))
    m=re.fullmatch(r'(?:search|google) (.+)',q)
    if m and not q.startswith('search google for ') and not q.startswith('search youtube for ') and not q.startswith('search github for ') and q!='google chrome':
        return 'search google for '+m[1].removeprefix('for ')
    return q
def app_request(q):
    if q in actions.APPS:return q,None
    raw=re.sub(r'^(?:open|start|launch|run) (?:the )?','',q).removesuffix(' open')
    if not re.fullmatch(r"[a-z0-9 +!\-]+",raw):return None
    def match(s):
        name=catalog.norm(s)
        return name if name in actions.APPS else None
    if name:=match(raw):return name,None
    parts=raw.split()
    for i in range(len(parts)-1,0,-1):
        name=match(' '.join(parts[:i]))
        if not name:continue
        dest=destination(' '.join(parts[i:]))
        if dest:return name,dest
    return None

WORKSPACE_PROMPTS=('Which workspace?', 'Say a number, here, or cancel.')
def ask_workspace(ask):
    if ask is None:return None
    for prompt in WORKSPACE_PROMPTS:
        reply=ask(prompt)
        if not reply:return 'cancel'
        dest=destination(reply)
        if dest:return dest
    return 'cancel'
def resolve(dest):
    if dest in ('new','last','previous','next'):
        if dest in ('next','previous'):
            n=actions.query('activeworkspace')['id']+(1 if dest=='next' else -1)
            if n>0:return str(n)
        return str(max([1]+[w['id'] for w in actions.query('workspaces')])+int(dest=='new'))
    return dest
def run(text,answer,ask=None):
    q=context8.follow(simplify(text))
    if q=='missing app context':return 'Which app? Say its name.'
    if q in ('forget','forget that','forget conversation','clear memory'):
        import screen
        screen.forget()
        context8.clear()
        return 'Conversation cleared.'
    if q=='cancel':return 'Cancelled.'
    import window_control
    result=window_control.handle(q,ask)
    if result is not None:return result
    force=q.startswith(('new window for ','open another '))
    if force:q=q.removeprefix('new window for ').removeprefix('open another ')
    request=app_request(q)
    if request:
        app,dest=request
        if dest is None:dest=ask_workspace(ask)
        if dest is None:return 'Which workspace?'
        if dest=='cancel':return 'Cancelled.'
        dest=resolve(dest)
        if not force:
            import smart
            focused=smart.reuse(app,dest)
            if focused:
                if focused.startswith('Focused '):context8.opened(app)
                return focused
        response=actions.desktop('open '+app+(' on workspace '+dest if dest!='here' else ''))
        if response and response.startswith('Opened '):context8.opened(app)
        return response
    return answer(q)
