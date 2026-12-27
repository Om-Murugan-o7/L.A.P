"""Route LAP capture and playback, leaving the desktop defaults alone."""
import json,os,re,subprocess
TAG='lap.voice.capture'
PLAYBACK='lap.voice.playback'
def choose(sources,output=False):
    choices=[]
    for s in sources:
        name=s.get('name','')
        port=s.get('active_port') or ''
        props=s.get('properties',{})
        if name.endswith('.monitor') or s.get('state')=='UNLINKED':continue
        if any(p['name']==port and p.get('availability')=='not available' for p in s.get('ports',[])):continue
        if output:
            if name.startswith('bluez_output.'):rank=0
            elif name.startswith('alsa_output.usb-') or props.get('device.bus')=='usb':rank=1
            elif name.startswith('alsa_output.') and 'hdmi' not in (name+port).lower():
                rank=1 if any(t in port for t in ('headphone','headset','lineout')) else 2
            else:continue
        elif name.startswith('bluez_input.'):rank=0
        elif name.startswith('alsa_input.usb-') or props.get('device.bus')=='usb':rank=1
        elif name.startswith('alsa_input.'):
            rank=1 if port and ('headset' in port or port=='analog-input-mic') else 2
        else:continue
        choices.append((rank,s.get('state')!='RUNNING',name,s))
    return min(choices,key=lambda v:v[:3])[3] if choices else None

def listing(kind):
    return json.loads(subprocess.check_output(['pactl','-f','json','list',kind],timeout=2,env=dict(os.environ,LC_ALL='C')))

def target():
    try:
        source=choose(listing('sources'))
        if source:return ['--target',source['name']]
    except (ValueError,OSError,subprocess.SubprocessError):pass
    return []

def playback():
    args=['-P','{ node.name = '+PLAYBACK+' }']
    try:
        sink=choose(listing('sinks'),output=True)
    except (ValueError,OSError,subprocess.SubprocessError):sink=None
    if not sink:return args,500
    lead=150
    if sink['name'].startswith('bluez_output.'):
        lead=120 if sink.get('state')=='RUNNING' else 900
    return args+['--target',sink['name']],lead

def route(output=False):
    kind,stream_kind,tag=('sink','sink-input',PLAYBACK) if output else ('source','source-output',TAG)
    device=choose(listing(kind+'s'),output)
    if not device:return
    for stream in listing(stream_kind+'s'):
        if stream['properties'].get('node.name')!=tag:continue
        if str(stream[kind])!=str(device['index']):
            subprocess.run(['pactl','move-'+stream_kind,str(stream['index']),device['name']],timeout=2,check=True)

def watch():
    from gi.repository import GLib
    pending=None
    changes=set()
    def apply():
        nonlocal pending
        pending=None
        while changes:
            try:route(changes.pop())
            except (ValueError,OSError,subprocess.SubprocessError):pass
        return False
    def schedule(*kinds):
        nonlocal pending
        changes.update(kinds)
        if pending is None:pending=GLib.timeout_add(350,apply)
    def subscribe():
        proc=subprocess.Popen(['pactl','subscribe'],stdout=subprocess.PIPE,env=dict(os.environ,LC_ALL='C'))
        def event(fd,condition):
            data=os.read(proc.stdout.fileno(),65536)
            if not data:
                proc.stdout.close()
                proc.poll()
                GLib.timeout_add_seconds(5,subscribe)
                return False
            if re.search(rb'on (?:card|server) #',data):schedule(False,True)
            if re.search(rb'on (?:source|source-output) #',data):schedule(False)
            if re.search(rb"'(?:new|remove)' on sink #",data):schedule(True)
            return True
        GLib.io_add_watch(proc.stdout.fileno(),GLib.PRIORITY_DEFAULT,GLib.IO_IN|GLib.IO_HUP,event)
        schedule(False,True)
        return False
    subscribe()
