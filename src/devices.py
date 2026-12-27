"""Fixed local device commands. Session actions require a standalone request."""
import os,re,subprocess
import actions

def toggle(q):
    device=r'(?:(?:my|the) )?(wi ?fi|blue ?tooth|sound|audio|volume|speakers?)'
    m=re.fullmatch(r'(?:(?:turn|switch|put) )?'+device+r' (on|off)',q)
    if m:
        name,state=m.groups()
    else:
        m=re.fullmatch(r'((?:turn |switch |put )?(?:on|off)|enable|disable) '+device,q)
        if not m:return None
        name=m[2]
        state='on' if m[1].endswith('on') or m[1]=='enable' else 'off'
    name=name.replace(' ','')
    if name in ('wifi','bluetooth'):return name+' '+state
    return 'unmute' if state=='on' else 'mute'

RADIOS={name+' '+state for name in ('wifi','bluetooth') for state in ('on','off')}
def radio(q):
    name,state=q.split()
    if name=='wifi':
        actions.run('nmcli','radio','wifi',state)
        ok=actions.run('nmcli','radio','wifi')==('enabled' if state=='on' else 'disabled')
        label='Wi-Fi'
    else:
        actions.run('bluetoothctl','--timeout','3','power',state)
        status=actions.run('bluetoothctl','show')
        ok=any(
            line.strip()==('Powered: '+('yes' if state=='on' else 'no')) for line in status.splitlines())
        label='Bluetooth'
    return f'{label} is {state}.' if ok else f'Could not complete {q}.'

def confirmation_words(reply):
    return ' '.join((reply or '').lower().strip(' ,.!?').replace('shut down','shutdown').split())

def confirmed(reply,action):
    words=confirmation_words(reply).replace(',', ' ')
    words=' '.join(words.split())
    if words in {'yes','ok','okay','do it','confirm','confirm '+action,'yes please','yes do it'}:return True
    verbs={'shutdown':('power down','powerdown','power off','poweroff','shutdown'),'reboot':('reboot','restart')}.get(action,())
    return any(words in ('confirm '+verb,'yes '+verb,'yes '+verb+' my laptop','yes '+verb+' this laptop') for verb in verbs)

def session(q,ask,guard):
    m=re.fullmatch(r'(lock|shut ?down|power ?(?:off|down)|reboot|restart)(?: (?:(?:my|the|this) )?(?:screen|laptop|computer|system|pc|session))?(?: now)?',q)
    if not m:return None
    if not guard():return 'Cancelled.'
    lock=m[1]=='lock'
    if lock:
        sid=os.environ.get('XDG_SESSION_ID')
        if not sid:return 'Could not identify the session to lock.'
        cmd=('loginctl','lock-session',sid)
        action='lock'
    else:
        action='reboot' if m[1] in ('restart','reboot') else 'shutdown'
        verb='Reboot' if action=='reboot' else 'Power down'
        reply=ask(f'{verb} this laptop? Say yes or no.') if ask else None
        if not confirmed(reply,action):return 'Cancelled.'
        cmd=('systemctl','--no-block','reboot' if action=='reboot' else 'poweroff')
    if not guard():return 'Cancelled.'
    try:actions.run(*cmd)
    except (OSError,subprocess.SubprocessError):return f'Could not complete {action}.'
    return action.capitalize()+' requested.'
