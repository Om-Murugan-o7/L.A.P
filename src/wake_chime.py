"""Short, nonblocking listening and standby cues. No persistent audio client."""
from pathlib import Path
import subprocess,threading
SOUND=Path(__file__).with_name('listening.wav')

STANDBY=SOUND.with_name('standby.wav')

def render(ending=False):
    import math,wave,struct
    rate=48000
    data=bytearray()
    phase=0
    for i in range(int(rate*.19)):
        t=i/rate
        hz=1040-470*(1-math.exp(-t/.054)) if ending else 640+455*(1-math.exp(-t/.042))
        phase+=math.tau*hz/rate
        env=(1-math.exp(-t/.007))*math.exp(-t/.071)*min(1,(.19-t)/.045)
        data.extend(struct.pack('<h',round((6400 if ending else 7600)*env*(math.sin(phase)+.11*math.sin(2*phase)))))
    with wave.open(str(STANDBY if ending else SOUND),'wb') as out:
        out.setparams((1,2,rate,0,'NONE',''))
        out.writeframes(data)

def play(sound=SOUND):
    try:
        import mic_route
        output,_=mic_route.playback()
        subprocess.run(['pw-play',*output,str(sound)],timeout=2,stderr=subprocess.DEVNULL)
    except (OSError,subprocess.SubprocessError):
        pass

def start(sound=SOUND):
    threading.Thread(target=play,args=(sound,),daemon=True).start()

def finish():
    start(STANDBY)

if __name__=='__main__':
    render()
    render(True)

MISMATCH=SOUND.with_name('mismatch.wav')
TIMEOUT=SOUND.with_name('timeout.wav')

def render_alerts():
    import math,wave,struct
    rate=48000
    for path,duration in ((MISMATCH,.29),(TIMEOUT,.36)):
        data=bytearray()
        for i in range(round(rate*duration)):
            t=i/rate
            if path==MISMATCH:
                u=t%0.155
                env=max(0,min(u/.009,1,(.115-u)/.045))
                phase=math.tau*((520 if t<.155 else 390)*u-240*u*u)
                sample=env*(math.sin(phase)+.13*math.sin(2*phase))
            else:
                env=(1-math.exp(-t/.013))*math.exp(-t/.11)*min(1,(duration-t)/.06)
                sample=env*(math.sin(math.tau*680*t)+.3*math.sin(math.tau*685*t))
            data.extend(struct.pack('<h',round(4900*sample)))
        with wave.open(str(path),'wb') as out:
            out.setparams((1,2,rate,0,'NONE',''))
            out.writeframes(data)

if __name__=='__main__':render_alerts()
