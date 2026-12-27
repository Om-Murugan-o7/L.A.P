"""Read-only shortcut questions, resolved against live compositor descriptions."""
import re,subprocess
import catalog

KEY=r'(?:(?:keyboard )?(?:short ?cut(?: key)?|key ?bind(?:ing)?|hot ?key|key))s?'
BARE={'shortcut','shortcuts','keybind','keybinds','keybindings','shortcut help','shortcut menu','open shortcut menu','show shortcuts','open shortcuts','keyboard shortcuts','key bindings','keys'}
def question(q):
    if q in BARE:return
    t=re.sub(r"^(?:what is|what s|what are|which is|what|which|tell me|show|give me) (?:the |my )?",'',catalog.norm(q))
    m=re.fullmatch(KEY+r' (?:do i (?:press|use) )?(?:(?:for|to|of) )?(.+)',t)
    if not m:m=re.fullmatch(r'(.+?) '+KEY,t)
    if not m:m=re.fullmatch(r'how (?:do i|can i|to) (.+)',t)
    reverse=re.fullmatch(r'(?:does )?((?:win|windows|super|ctrl|control|alt|shift) .+?)(?: do)?',t)
    if reverse and not (t.startswith('does ') or re.fullmatch(r'(?:win|windows|super|ctrl|control|alt|shift) (?:plus )?[a-z0-9]',t)):reverse=None
    if not m and not reverse:return
    try:
        if reverse:
            def chord(s):
                return sorted({'super':'win','windows':'win','control':'ctrl'}.get(w,w) for w in catalog.norm(s).split() if w!='plus')
            keys=chord(reverse[1])
            hits=[k+' for '+label(d) for k,d in catalog.binds() if chord(k)==keys]
            return '. '.join(hits) or 'No matching active Hyprland shortcut.'
        result=lookup(m[1])
        if t.startswith('how ') and result.startswith('No matching'):return
        return result
    except (OSError,subprocess.SubprocessError,ValueError):
        return 'I could not read the active shortcuts.'

ALIASES={
 'screen shot':'screenshot','snip':'screenshot','screen capture':'screenshot','capture screen':'screenshot',
 'partial screenshot':'screenshot','region screenshot':'screenshot','full screenshot':'print monitor',
 'full screen screenshot':'print monitor','screenshot full screen':'print monitor','all screens':'print all monitors',
 'freeze':'freeze and snip screen','scan text':'ocr scanner','colour picker':'color picker',
 'lock screen':'lock session','lock':'lock session','close':'close window','close app':'close window',
 'minimise':'minimize','minimize window':'minimize','minimize app':'minimize','minimize':'minimize to floating icon',
 'scratch pad':'toggle scratchpad','scratchpad':'toggle scratchpad','floating':'toggle floating',
 'full screen':'cycle fullscreen','maximize':'cycle fullscreen','launcher':'application launcher',
 'browser':'chrome','google chrome':'chrome','files':'file explorer','file manager':'file explorer',
 'task manager':'system monitor','editor':'text editor','clipboard history':'clipboard manager',
 'mute':'mute output','mute mic':'mute microphone','mic mute':'mute microphone',
 'volume up':'increase volume','volume down':'decrease volume','brightness up':'increase brightness',
 'brightness down':'decrease brightness','theme':'select a theme','wallpaper':'select a global wallpaper',
 'animations':'select animations','next workspace':'change active workspace forwards',
 'previous workspace':'change active workspace backwards','new workspace':'nearest empty workspace',
 'switch windows':'window switcher','shortcuts':'keybindings hint','emoji':'emoji picker'}
def label(d):
    return d.split(']')[-1].strip()+(' without following' if "Don't follow" in d else '')
def lookup(topic):
    import actions
    t=re.sub(r'^(?:(?:open|launch|take|taking|a|the|my|this|change|choose|go to|switch to) +)+','',catalog.norm(topic))
    t=t.replace('screen shot','screenshot').replace('sound ','volume ').replace('minimise','minimize')
    t=ALIASES.get(t,t)
    ws=re.fullmatch(r'(move (?:window )?to )?workspace (?:number )?(.+)',t)
    if ws and actions.number(ws[2])>0:
        t=('move focused window to ' if ws[1] else 'navigate to ')+'workspace '+str(actions.number(ws[2]))
    if not t:return 'No matching active Hyprland shortcut.'
    hits=[]
    for k,d in catalog.binds():
        name=catalog.norm(label(d))
        if not set(t.split())<=set(catalog.norm(d).split()):continue
        hits.append((0 if name==t else 1 if set(t.split())<=set(name.split()) else 2,k,label(d)))
    if not hits:return 'No matching active Hyprland shortcut.'
    best=min(h[0] for h in hits)
    replies=dict.fromkeys(k+' for '+name for rank,k,name in hits if rank==best)
    return '. '.join(list(replies)[:3])
