"""Local test: one simulated recorder, no live voice profile or network."""
from test_lap import synth,m
from conversation_mic import connected
from pathlib import Path
from unittest.mock import patch
import numpy as np,threading,tempfile,wake,voice,subprocess,time
from contextlib import contextmanager
def pcm(text):
    return (np.clip(synth(text),-1,1)*32767).astype('<i2').tobytes()
question=pcm('Please tell me the current battery level.')
follow=pcm('Please tell me the current time.')
first=bytes(10000)+pcm('Hey Lap.')+bytes(19000)+question+bytes(40000)
speaker=voice.Speaker()
owner=speaker.vector(np.frombuffer(question,dtype='<i2').astype(np.float32)/32768)
with tempfile.TemporaryDirectory() as d,patch.object(wake.app,'runtime',Path(d)),patch.object(wake,'unlocked',return_value=True),patch.object(wake.app,'hud'),patch.object(wake.app,'bubble'),patch.object(wake,'cue'),patch.object(wake,'notice') as notice,patch.object(voice,'transcribe',side_effect=['battery','time']) as stt,patch.object(wake.sequence,'run',return_value='reply') as action:
    with connected([],lambda *a,**kw:wake.app.stream(['cat'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)) as mic:
        def send(data):
            threading.Thread(target=mic.proc.stdin.write,args=(data,),daemon=True).start()
        send(first)
        audio=wake.wait([],m,True,mic.capture)
        def playback(*_):
            mic.proc.stdin.write(bytes(12000)+question+bytes(35000))
            time.sleep(.12)
        with patch.object(wake.app,'speak',side_effect=playback):
            previous=wake.turn([],speaker,owner,first_audio=audio,stream=mic.capture)
            assert previous and action.call_count==1
            notice.side_effect=lambda *a,**kw:send(bytes(2000)+follow+bytes(44000))
            assert wake.turn([],speaker,owner,previous,stream=mic.capture)=='reply'
            assert action.call_count==2 and stt.call_count==2
            second=stt.call_args.args[0]
            # Compare only voiced samples, allowing VAD to trim silence.
            def score(raw):

                x=np.frombuffer(raw,dtype='<i2').astype(np.float32)/32768
                return np.fft.irfft(np.fft.rfft(second,131072)*np.fft.rfft(x[::-1],131072)).max()/(np.linalg.norm(x)*np.linalg.norm(second))
            assert score(follow)>.85 and score(question)<.6
            print('Wake, first command, playback discard and trusted follow-up passed.')
