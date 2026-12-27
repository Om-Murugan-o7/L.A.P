import wake,voice,indian,numpy as np,subprocess
from piper_tts import PiperVoice
v=PiperVoice.load(voice.MODELS.parent/'en_US-lessac-medium.onnx')
m=indian.model()
def synth(t):
 pcm=b''.join(c.audio_int16_bytes for c in v.synthesize(t))
 return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','22050','-ac','1','-i','pipe:0','-ar','16000','-f','f32le','pipe:1'],input=pcm),dtype=np.float32)
def sample(t):
 p=np.pad(synth(t),(4096,20000))
 d=voice.vad()
 for i in range(0,len(p)-512,512):d.accept_waveform(p[i:i+512])
 return np.asarray(d.front.samples,dtype=np.float32) if not d.empty() else np.zeros(0,dtype=np.float32)
if __name__=='__main__':
 for t in ['Wake up Lap I need your help','Hey Lap','Wake up Lap','Lap','Jarvis','Wake up Jarvis','Lab','Map','App','Hello']:
  clip=sample(t+'.')
  print(t,len(clip)/16000,wake.phrase(m,clip))
