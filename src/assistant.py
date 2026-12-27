"""One local voice turn. On-demand English assistant. Optional local wake phrase. No transcript files."""
import actions,screen,online,simple,sequence
import argparse, datetime, fcntl, json, os, re, signal, socket, subprocess, sys, time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from urllib.request import Request, urlopen
from array import array
from math import sqrt

def rms(pcm):
    samples=array("h",pcm)
    return sqrt(sum(v*v for v in samples)/max(1,len(samples)))

ROOT=Path(__file__).resolve().parent
runtime=Path(os.environ['XDG_RUNTIME_DIR'])/'hypr'/os.environ['HYPRLAND_INSTANCE_SIGNATURE']
model='qwen2.5:0.5b'

def bubble(kind,text,ms=12000):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as c:
            c.setblocking(False)
            c.sendto(json.dumps(['conversation',[kind,text[:1000],ms]],ensure_ascii=False).encode(),str(runtime/'core.sock'))
        return True
    except OSError:return False

def hud(state,level=None):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as c:
            c.setblocking(False)
            c.sendto(json.dumps([state,level]).encode(),str(runtime/'core.sock'))
    except OSError:pass

@contextmanager
def stream(command,**opts):
    proc=subprocess.Popen(command,**opts)
    try:yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=1)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

def voice_model():
    from indian import model
    return model()

def recognizer():
    from vosk import KaldiRecognizer
    return KaldiRecognizer(voice_model(),16000)

def mic_args(choice):
    if choice=='auto':
        import mic_route
        return mic_route.target()
    if choice=='default':return []
    nodes=json.loads(subprocess.check_output(['pw-dump'],timeout=4))
    for node in nodes:
        props=(node.get('info') or {}).get('props') or {}
        name=props.get('node.name','')
        if props.get('media.class')=='Audio/Source' and name.startswith('alsa_input.pci-'):
            return ['--target',name]
    raise RuntimeError('Built-in microphone unavailable. Try --mic default.')

def voice_input(args):
    import voice
    if args.forget_voice:
        if input('Type DELETE to remove the voiceprint and lock voice input: ')=='DELETE':
            voice.PROFILE.unlink(missing_ok=True)
            print('Voice locked.')
        return
    def record():
        try:return voice.capture(mic_args(args.mic),stream,hud)
        finally:hud('idle' if args.enroll else 'thinking')
    if args.enroll:
        voice.enroll(record)
        return
    return voice.listen(record)

def answer(question):
    local=actions.handle(question)
    if local is not None:return local
    q=question.lower().strip(' .?!')
    if re.fullmatch(r"(?:lap )?(?:what(?: is|'s) (?:my |the )?)?battery(?: level| percentage| status)?",q):
        bat=Path('/sys/class/power_supply/BAT0')
        return f"Battery is at {(bat/'capacity').read_text().strip()} percent, {(bat/'status').read_text().strip().lower()}."
    if q in ('time','what time is it','what is the time'):
        return datetime.datetime.now().strftime("It's %-I:%M %p.")
    if q in screen.TRIGGERS:
        if bubble('reset','Select text…',150):time.sleep(.25)
        return screen.select(q,chat)
    if q in ('forget selection','clear selection','end selection'):
        screen.forget()
        return 'Selection cleared.'
    summary=screen.read(q,chat)
    if summary is not None:return summary
    selected=screen.follow(q,chat)
    if selected is not None:return selected
    import context8
    return context8.converse(question,online.answer,chat)

def chat(system,question):
    import power10
    budget=power10.current()
    data={'model':model,'stream':False,'keep_alive':budget.keep,'options':{'num_thread':budget.threads,'num_ctx':1024,'num_predict':72,'temperature':.25},
          'messages':[{'role':'system','content':system},{'role':'user','content':question}]}
    req=Request('http://127.0.0.1:11434/api/chat',json.dumps(data).encode(),{'Content-Type':'application/json'})
    with urlopen(req,timeout=60) as r:
        return json.load(r)['message']['content'].strip()

@lru_cache(maxsize=1)
def speech_model(tamil=False):
    from piper_tts import PiperVoice
    return PiperVoice.load(ROOT/('tamil/rasa.onnx' if tamil else 'en_US-lessac-medium.onnx'))

def synthesize(text):
    import tamil_lap
    voice=speech_model(tamil_lap.has(text))
    pcm=b''.join(chunk.audio_int16_bytes for chunk in voice.synthesize(text))
    if not pcm:raise RuntimeError('Empty speech response.')
    return voice.config.sample_rate,pcm

def speak(text):
    spoken=re.sub(r'\b(?:Win|Alt|Ctrl|Shift)\+[A-Za-z0-9_+:]+',lambda m:m[0].replace('+',' plus ').replace('Win ','Windows ').replace('Ctrl ','Control '),text)
    rate,pcm=synthesize(spoken)
    size=2*(rate//12)
    import mic_route
    output,lead_ms=mic_route.playback()
    lead=rate*lead_ms//1000
    bubble("reply",text,min(60000,5500+500*len(pcm)//rate))
    with stream(['pw-play',*output,'--raw',f'--rate={rate}','--channels=1','--format=s16','-'],stdin=subprocess.PIPE) as out:
        out.stdin.write(bytes(2*lead))
        out.stdin.flush()
        start=time.monotonic()+lead/rate
        for i in range(0,len(pcm),size):
            chunk=pcm[i:i+size]
            time.sleep(max(0,start+i/(2*rate)-time.monotonic()))
            hud('speaking',min(1,rms(chunk)/3800))
            out.stdin.write(chunk)
            out.stdin.flush()
        out.stdin.close()
        if out.wait(timeout=5):raise RuntimeError('Audio playback failed.')

def main():
    parser=argparse.ArgumentParser(description=__doc__,epilog="Try lap --commands, lap --apps or lap --keys.")
    group=parser.add_mutually_exclusive_group()
    for opt,description in [('routines','Show personal routines'),('apps','List installed apps and voice aliases'),('keys','List live Hyprland shortcuts'),('commands','Show voice commands'),('refresh-apps','Scan installed desktop apps')]:
        group.add_argument('--'+opt,action='store_true',help=description)
    group.add_argument('--online',choices=('setup','status','off'),help='Configure optional Groq inference')
    group.add_argument('--wake',choices=('on','off','status'),help='Control local Wake up LAP detection')
    group.add_argument('--enroll',action='store_true',help='Enroll four spoken samples locally')
    group.add_argument('--forget-voice',action='store_true',help='Remove the local profile and lock voice input')
    group.add_argument('--text',help='Use a typed question instead of recording')
    parser.add_argument('--silent',action='store_true',help='Print the reply without playing audio')
    parser.add_argument('--mic',choices=('auto','builtin','default'),default='auto',help='Prefer Bluetooth, then external microphones, then laptop. Use --mic default for system input.')
    parser.add_argument('--transcribe',action='store_true',help='Print recognized words without running actions or speaking')
    args=parser.parse_args()
    if args.routines:
        import routines
        return print(routines.format_list())
    if args.commands:return print((ROOT/'commands.txt').read_text())
    if args.keys:
        for key,description in actions.catalog.binds():print(f'{key:29} {description}')
        return
    if args.refresh_apps:actions.catalog.refresh();actions.refresh_apps()
    if args.apps or args.refresh_apps:
        for name in sorted(actions.APPS):print(name)
        return
    if args.online:return online.setup(args.online)
    if args.wake:
        service='jarvis-wake.service'
        if args.wake!='status':
            subprocess.run(['systemctl','--user','enable' if args.wake=='on' else 'disable','--now',service],check=True)
        active=subprocess.run(['systemctl','--user','is-active','--quiet',service]).returncode==0
        enrolled=(Path.home()/'.local/state/jarvis/owner.npy').is_file()
        print('Wake service off' if not active else 'Wake service enabled' if enrolled else 'Waiting for lap --enroll. Microphone off.')
        return
    with open(runtime/'jarvis.lock','a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:sys.exit('LAP is already active.')
        signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
        try:
            question=args.text if args.text is not None else voice_input(args)
            if question is None:return
            if not question.strip():sys.exit('No speech detected.')
            hud('thinking')
            print('You:',question,flush=True)
            if args.transcribe:return
            if not args.silent:bubble("you",question)
            import tamil_lap as ta
            tamil=ta.has(question)
            def ask(prompt):
                if tamil:prompt=ta.response(prompt)
                print('LAP:',prompt,flush=True)
                if args.text is not None:
                    return ta.reply(input('Reply: ')) if sys.stdin.isatty() else None
                if not args.silent:speak(prompt)
                return ta.reply(voice_input(args))
            response=sequence.run(ta.command(question),answer,ask)
            if tamil:response=ta.response(response)
            print('LAP:',response,flush=True)
            if not args.silent:speak(response)
        finally:hud('idle')

if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:sys.exit(130)
    except (EOFError,OSError,RuntimeError,subprocess.SubprocessError,ValueError) as e:sys.exit(f'LAP: {e}')
