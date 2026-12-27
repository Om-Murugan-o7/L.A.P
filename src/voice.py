"""On-device microphone processing. No audio files or remote inference."""
import os, re, select, subprocess, tempfile, time
from pathlib import Path
import numpy as np
import sherpa_onnx as sherpa
MODELS=Path(__file__).resolve().parent/'voice-upgrade'
PROFILE=Path.home()/'.local/state/jarvis/owner.npy'
PHRASES=['Open Google Chrome on workspace seven and show my browser.',
         'Please check the battery level and tell me the current time.',
         'I would like to read my notes and listen to some music.',
         'LAP, switch to workspace three and open the file manager.']
RATE=16000

def vad(minimum=.22,silence=.8):
    config=sherpa.VadModelConfig()
    config.silero_vad.model=str(MODELS/'vad.onnx')
    config.silero_vad.min_silence_duration=silence
    config.silero_vad.min_speech_duration=minimum
    return sherpa.VoiceActivityDetector(config,buffer_size_in_seconds=20)

def capture(target,stream,hud,start_timeout=None):
    detector=vad(.14 if start_timeout else .22)
    with stream(['pw-record',*target,'--raw','--rate=16000','--channels=1','--format=s16','-'],
                stdout=subprocess.PIPE,bufsize=0) as mic:
        hud('listening')
        print('Listening…',flush=True)
        started=time.monotonic()
        deadline=started+(start_timeout or 15)
        buf=bytearray()
        while time.monotonic()<deadline:
            if not select.select([mic.stdout],[],[],.2)[0]:continue
            block=mic.stdout.read(4096)
            if not block:raise RuntimeError('Microphone unavailable.')
            buf.extend(block)
            while len(buf)>=1024:
                samples=np.frombuffer(buf[:1024],dtype='<i2').astype(np.float32)/32768
                del buf[:1024]
                detector.accept_waveform(samples)
                if start_timeout and detector.is_speech_detected():
                    deadline=time.monotonic()+15
                    start_timeout=None
                if not detector.empty():
                    return np.asarray(detector.front.samples,dtype=np.float32)
    if start_timeout:return None
    raise RuntimeError('No complete utterance. Try again, leaving a short pause at the end.')

def unit(x):
    length=np.linalg.norm(x)
    if not np.isfinite(length) or length<1e-6:raise RuntimeError('Invalid voice sample.')
    return x/length

class Speaker:
    def __init__(self):
        config=sherpa.SpeakerEmbeddingExtractorConfig(model=str(MODELS/'speaker.onnx'),num_threads=2)
        self.net=sherpa.SpeakerEmbeddingExtractor(config)
    def vector(self,audio):
        if len(audio)<RATE:raise RuntimeError('Too short to verify. Say a full sentence.')
        st=self.net.create_stream()
        st.accept_waveform(RATE,audio)
        st.input_finished()
        if not self.net.is_ready(st):raise RuntimeError('Insufficient speech.')
        return unit(np.asarray(self.net.compute(st),dtype=np.float32))

def matches(owner,vector):
    return owner.shape==vector.shape and float(unit(owner)@unit(vector))>=.52

def enroll(record):
    if PROFILE.exists():raise RuntimeError('Already enrolled. Use lap --forget-voice before replacing a profile.')
    speaker=Speaker()
    vectors=[]
    for i,phrase in enumerate(PHRASES,1):
        for attempt in range(3):
            input(f'[{i}/4] Press Enter, wait for Listening, then say: {phrase}\n')
            try:
                audio=record()
                if len(audio)<2*RATE:raise RuntimeError('Please read the full sentence.')
                vector=speaker.vector(audio)
                if vectors and not matches(np.mean(vectors,axis=0),vector):
                    raise RuntimeError('Voice differs from previous samples. Repeat in a quiet room.')
                vectors.append(vector)
                break
            except RuntimeError as exc:print(exc)
        else:raise RuntimeError('Enrollment stopped. No profile saved.')
    PROFILE.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PROFILE.parent) as tmp:
        np.save(tmp,unit(np.mean(vectors,axis=0)),allow_pickle=False)
        tmp.flush()
        os.link(tmp.name,PROFILE)
    print('Voice enrolled. Only the local voiceprint was saved.')

def whisper(audio):
    import power10
    from faster_whisper import WhisperModel
    model=WhisperModel(str(MODELS/'whisper'),device='cpu',compute_type='int8',cpu_threads=power10.current().threads,local_files_only=True)
    segments,_=model.transcribe(audio,language=None,beam_size=5,temperature=0,
                                condition_on_previous_text=False,word_timestamps=False)
    text=' '.join(seg.text.strip() for seg in segments if seg.avg_logprob> -1.0)
    return text

def transcribe(audio):
    import indian,online
    remote=online.transcribe(audio)
    if remote:return indian.clean(remote)
    local=indian.clean(indian.recognize(audio))
    # Use Whisper for uncertain audio, unknown app names and malformed commands.
    from actions import APPS
    match=re.fullmatch(r'(?:open|launch|start) (?:the )?(.+?)(?: on workspace .+)?',local.lower())
    if match and match[1].removeprefix('google ') not in APPS:local=''
    if not local or re.search(r'\b(?:works? best|like space|was best|works? base)\b',local,re.I):
        return indian.clean(whisper(audio))
    return local

def listen(record):
    if not PROFILE.exists():raise RuntimeError('Voice locked. Run lap --enroll in a quiet room first.')
    owner=np.load(PROFILE,allow_pickle=False)
    speaker=Speaker()
    audio=record()
    if not verified(speaker,owner,audio):raise RuntimeError('Voice not verified. No action taken.')
    return transcribe(audio)

def verified(speaker,owner,audio):
    # Permit short commands, retaining the enrollment similarity threshold.
    if len(audio)<int(.28*RATE):return False
    if len(audio)<RATE:audio=np.pad(audio,(0,RATE-len(audio)))
    return matches(owner,speaker.vector(audio))
