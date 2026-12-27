"""On-device, two-turn wake phrase. No ambient audio or transcripts written."""
from contextlib import nullcontext
from conversation_mic import connected
import select,sys,os,fcntl,json,signal,time,subprocess
import numpy as np
from vosk import KaldiRecognizer
import assistant as app
import voice,simple,context8,sequence
import wake_chime

PHRASES=('hey lap','wake up lap','lap','wake up lap i need your help')
def phrase(model,audio):
    if not .22<=len(audio)/voice.RATE<=3.4:return False
    pcm=(audio*32767).astype('<i2').tobytes()
    grammar=[*PHRASES,'lab','map','app','jarvis','[unk]']
    rec=KaldiRecognizer(model,voice.RATE,json.dumps(grammar))
    rec.SetWords(True)
    # Supply onset context when VAD trims a short call tightly.
    rec.AcceptWaveform(bytes(1600)+pcm+bytes(6400))
    result=json.loads(rec.FinalResult())
    words=result.get('result',[])
    if words and words[0]['word']=='[unk]' and words[0]['end']<=.15:
        words=words[1:]
    if len(words)>1 and words[-1]['word']=='[unk]' and words[-1]['end']-words[-1]['start']<=.09:
        words.pop()
    target=' '.join(w['word'] for w in words)
    if target not in PHRASES or len(words)!=len(target.split()):return False
    if target=='lap' and len(audio)>voice.RATE:return False
    return min(w['conf'] for w in words)>=(.85 if target=='lap' else .75)

def diagnostic(status):
    # Keep only the most recent result in the private session directory.
    try:
        (app.runtime/'lap-wake-status').write_text(status+'\n')
    except OSError:
        pass

def stage(label):
    # Fixed diagnostic labels only, never samples or command text.
    try:
        (app.runtime/'lap-last-turn').write_text(label+'\n')
    except OSError:pass

notice_id=0
def notice(message,ms=4000,kind="reset"):
    global notice_id
    if not unlocked():return False
    if app.bubble(kind,message,ms):return True
    try:
        result=subprocess.run(['notify-send','-p','-r',str(notice_id),'-t',str(ms),'LAP',message],
                              capture_output=True,text=True,timeout=1,check=True)
        notice_id=int(result.stdout.strip())
        return True
    except (OSError,ValueError,subprocess.SubprocessError):return False

def wait(target,model,capture_command=False,stream=None,monitor_mic=False):
    detector=voice.vad(.14,silence=.38)
    with (stream or app.stream)(['pw-record',*target,'--raw','--rate=16000','--channels=1','--format=s16','-'],
                    stdout=subprocess.PIPE) as mic:
        ready=False
        last_miss=0
        while True:
            if context8.expires:context8.expire()
            if monitor_mic and not select.select([mic.stdout],[],[],5)[0]:
                raise RuntimeError('Microphone stream stalled.')
            data=mic.stdout.read(4096)
            while len(data)<4096:
                if monitor_mic and not select.select([mic.stdout],[],[],5)[0]:
                    raise RuntimeError('Microphone stream stalled.')
                more=mic.stdout.read(4096-len(data))
                if not more:raise RuntimeError('Microphone stream stopped.')
                data+=more
            if monitor_mic:
                if not ready:
                    diagnostic('ready')
                    ready=True
            block=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
            for i in range(0,len(block),512):
                detector.accept_waveform(block[i:i+512])
                if detector.empty():continue
                audio=np.asarray(detector.front.samples,dtype=np.float32)
                detector.pop()
                if not phrase(model,audio):
                    if monitor_mic and time.monotonic()-last_miss>4:
                        last_miss=time.monotonic()
                        stage('speech detected, wake phrase not matched')
                    continue
                diagnostic('listening')
                if not capture_command:return
                stage('wake detected')
                if not unlocked():return
                # Keep the same mic open across wake and command, including
                # speech buffered while the wake recognizer was running.
                try:
                    return voice.capture(target,lambda *a,**kw:nullcontext(mic),
                                         lambda state:cue(state,"reset"))
                except RuntimeError as exc:
                    if 'No complete utterance' not in str(exc):raise
                    stage('command timeout')
                    alert(wake_chime.TIMEOUT)
                    notice('No command heard. Say “Hey Lap” to start again.')
                    return
                finally:
                    app.hud('idle')

def unlocked():
    try:
        props=app.actions.run('loginctl','show-session',os.environ['XDG_SESSION_ID'],'-p','Active','-p','LockedHint').splitlines()
        return ('Active=yes' in props and 'LockedHint=no' in props and voice.PROFILE.exists()
                and subprocess.run(['pgrep','-u',str(os.getuid()),'-x','hyprlock'],stdout=subprocess.DEVNULL).returncode==1)
    except (OSError,subprocess.SubprocessError,KeyError):return False

def cue(state,kind="reply"):
    app.hud(state)
    if state=='listening':
        if kind=='reset':
            wake_chime.start()
        notice('Listening…',15000,kind)

CLOSURES={
    'thanks','thank you','thanks a lot','thank you so much','thanks so much',
    'sorry','okay','ok','okay thanks','ok thanks','okay thank you','ok thank you',
    'stop','stop listening','go to sleep','that is all',"that's all",'thats all',
    'cancel','never mind','nevermind','no more','all done','done','bye','goodbye',
    'bye bye','end conversation','that will be all','nothing else','go to standby',
}
def closing(text):
    q=simple.clean(text).rstrip(' .!?,').removesuffix(' lap').strip(' ,')
    return q in CLOSURES

def local_close(audio):
    # Standby only. Never send a rejected clip to the command transcriber.
    if not isinstance(audio,np.ndarray) or not .15<=len(audio)/voice.RATE<=3.2:
        return False
    grammar=sorted(CLOSURES-{'thats all','ok','ok thanks','ok thank you'})+['battery','volume','brightness','time','chrome','workspace','music','open','next','back','lap','stop music','okay open chrome','play','start','time','seven','two','one','[unk]']
    rec=KaldiRecognizer(app.voice_model(),voice.RATE,json.dumps(grammar))
    rec.SetWords(True)
    rec.AcceptWaveform((np.clip(audio,-1,1)*32767).astype('<i2').tobytes()+bytes(9600))
    words=json.loads(rec.FinalResult()).get('result',[])
    if words and words[0]['word']=='[unk]' and words[0]['end']<=.12:
        words=words[1:]
    if not words or min(w['conf'] for w in words)<.70:return False
    return closing(' '.join(w['word'] for w in words))

def alert(sound):
    # Finish before the microphone resumes for a retry.
    if unlocked():wake_chime.play(sound)

def checked(speaker,owner,audio):
    stage('checking speaker')
    if voice.verified(speaker,owner,audio):
        stage('speaker accepted')
        return True
    stage('speaker mismatch')
    if local_close(audio):raise EndConversation
    alert(wake_chime.MISMATCH)
    return False

class ConfirmationFailed(Exception):pass

class EndConversation(Exception):
    pass

def turn(target,speaker,owner,previous=None,first_audio=None,stream=None):
    stream=stream or app.stream
    with open(app.runtime/'jarvis.lock','a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            notice('Another L.A.P request is already active.')
            return
        try:
            if first_audio is not None:
                audio=first_audio
            elif previous is None:
                audio=voice.capture(target,stream,lambda state:cue(state,"reset"))
            else:
                def follow(state):
                    app.hud(state)
                    diagnostic('follow-up listening')
                    notice('Listening…  '+previous,7000,'reply')
                audio=voice.capture(target,stream,follow,start_timeout=60)
                if audio is None:raise EndConversation('timeout')
            app.hud('thinking')
            if previous is None and not checked(speaker,owner,audio):
                if not unlocked():return
                def retry(state):
                    app.hud(state)
                    if state=='listening':
                        notice('Listening again… Please repeat your command as a full sentence.',15000)
                try:
                    audio=voice.capture(target,stream,retry)
                except RuntimeError as exc:
                    if 'No complete utterance' not in str(exc):raise
                    alert(wake_chime.TIMEOUT)
                    notice('No complete command heard. Say Hey LAP to start again.')
                    return
                app.hud('thinking')
                if not unlocked():return
                if not checked(speaker,owner,audio):
                    notice('Voice still did not match. No command was run.')
                    return
            if not unlocked():return
            stage('transcribing')
            text=voice.transcribe(audio)
            if not unlocked():return
            if not text:
                stage('no transcript')
                raise EndConversation('timeout')
            import tamil_lap as ta
            original=text
            tamil=ta.has(text)
            text=ta.command(text)
            if closing(text):raise EndConversation
            import re
            text=re.sub(r'^(?:ok|okay)[, ]+', '',text,flags=re.I)
            critical=re.match(r'^(?:shut ?down|power ?(?:off|down)|reboot|restart|close|clear(?= (?:the |my )?(?:current |this )?workspace))\b',simple.clean(text))
            if previous is not None and critical and not checked(speaker,owner,audio):
                notice('Voice not verified. No action taken. Say Hey Lap to start again.')
                app.screen.forget()
                return None
            app.bubble("you",original)
            def ask(prompt):
                if not unlocked():return None
                from devices import confirmation_words,confirmed
                workspace=prompt in simple.WORKSPACE_PROMPTS
                action={'Reboot':'reboot','Power':'shutdown'}.get(prompt.split()[0])
                example={'reboot':'Yes, reboot my laptop','shutdown':'Yes, power down my laptop'}.get(action)
                for attempt in range(2):
                    if not unlocked():return None
                    app.speak(ta.response(prompt) if tamil else prompt)
                    if not unlocked():return None
                    reply=voice.capture(target,stream,cue,start_timeout=15)
                    app.hud('thinking')
                    if not unlocked():return None
                    if reply is None:
                        alert(wake_chime.TIMEOUT)
                        return None
                    if not workspace and not voice.verified(speaker,owner,reply):
                        stage('confirmation speaker mismatch')
                        alert(wake_chime.MISMATCH)
                        if attempt or not example:
                            raise ConfirmationFailed
                        prompt=f'Voice not verified. Say {example}, or cancel.'
                        continue
                    words=voice.transcribe(reply)
                    if not unlocked():return None
                    if words:app.bubble("you",words)
                    else:alert(wake_chime.TIMEOUT)
                    words=ta.reply(words)
                    if not workspace:
                        answer=confirmation_words(words)
                        if confirmed(words,action) or answer in {'no','cancel','cancle'}:return words
                        if not attempt and example and not answer:
                            prompt=f'I missed that. Say {example}, or cancel.'
                            continue
                    if words and closing(words):raise EndConversation
                    return words
            response=sequence.run(text,app.answer,ask,unlocked)
            if not response:raise EndConversation("timeout")
            if unlocked():
                stage("playing reply")
                if tamil:response=ta.response(response)
                app.speak(response)
                stage("reply played")
                return response or previous
        except ConfirmationFailed:
            app.screen.forget()
            if unlocked():app.speak('Voice not verified. No action taken.')
            return None
        except EndConversation as end:
            app.screen.forget()
            stage('conversation closed')
            if end.args:alert(wake_chime.TIMEOUT)
            elif unlocked():wake_chime.finish()
            notice('Standing by.',1400)
            diagnostic('ready')
            return None
        finally:app.hud('idle')

def main():
    signal.signal(signal.SIGTERM,lambda *_:exit(0))
    owner=np.load(voice.PROFILE,allow_pickle=False)
    speaker=voice.Speaker()
    model=app.voice_model()
    import mic_route
    target=['-P','{ node.name = '+mic_route.TAG+' }']
    while unlocked():
        app.speech_model.cache_clear()
        diagnostic('connecting microphone')
        try:
            with connected(target,app.stream) as mic:
                first=wait(target,model,capture_command=True,stream=mic.capture,monitor_mic=True)
                if first is None:continue
                if not unlocked():return
                previous=turn(target,speaker,owner,first_audio=first,stream=mic.capture)
                del first
                while previous and unlocked():
                    previous=turn(target,speaker,owner,previous,stream=mic.capture)
        except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
            if unlocked():
                if 'Microphone' in str(exc):
                    diagnostic('microphone unavailable')
                    notice('Microphone unavailable. Reconnecting…')
                    time.sleep(2)
                elif 'No complete utterance' in str(exc):
                    stage('command timeout')
                    alert(wake_chime.TIMEOUT)
                    notice('No command heard. Say “Hey Lap”, wait for Listening, then speak.')
                else:
                    frame=exc.__traceback__
                    while frame.tb_next:frame=frame.tb_next
                    location=frame.tb_frame.f_code.co_name+' line '+str(frame.tb_lineno)
                    stage('turn error: '+type(exc).__name__+' in '+location)
                    alert(wake_chime.TIMEOUT)
                    notice('I couldn’t finish that request. Say “Hey Lap” to try again.')
                    print('LAP turn failed:',type(exc).__name__,location,file=sys.stderr)
        time.sleep(.35)

if __name__=='__main__':main()
