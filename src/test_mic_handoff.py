from test_lap import synth,m
from unittest.mock import patch
from contextlib import contextmanager
import numpy as np,subprocess,wake
@contextmanager
def pipe(*a,**kw):
    proc=subprocess.Popen(['cat'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    import threading
    def feed():
        try:
            proc.stdin.write(pcm)
        except BrokenPipeError:pass
        finally:proc.stdin.close()
    t=threading.Thread(target=feed,daemon=True);t.start()
    try:yield proc
    finally:proc.terminate();proc.wait();t.join(1)
for name in ['Hey Lap','Wake up Lap','Lap']:
    data=np.concatenate([np.zeros(5000),synth(name+'.'),np.zeros(9500),synth('Please tell me the current battery level.'),np.zeros(22000)])
    pcm=(data*32767).astype('<i2').tobytes()
    with patch.object(wake.app,'stream',side_effect=pipe) as stream,patch.object(wake,'unlocked',return_value=True),patch.object(wake,'cue'),patch.object(wake.app,'hud'),patch.object(wake,'stage'),patch.object(wake,'diagnostic'):
        audio=wake.wait([],m,True)
        assert len(audio)>16000 and stream.call_count==1
        print(name,len(audio)/16000)
