"""Offline Indian English recognition shared by the wake and command paths."""
import json,re
from functools import lru_cache
from pathlib import Path
import numpy as np

@lru_cache(maxsize=1)
def model():
    import vosk
    vosk.SetLogLevel(-1)
    return vosk.Model(str(Path(__file__).resolve().parent/'voice-upgrade/vosk-model-small-en-in-0.4'))

def recognize(audio):
    from vosk import KaldiRecognizer
    rec=KaldiRecognizer(model(),16000)
    rec.SetWords(True)
    rec.AcceptWaveform((np.clip(audio,-1,1)*32767).astype('<i2').tobytes())
    result=json.loads(rec.FinalResult())
    words=result.get('result',[])
    if not words or min(w['conf'] for w in words)<.84:return ''
    text=result['text']
    if '[unk]' in text:return ''
    return text

def clean(text):
    text=re.sub(r'^(?:please|kindly)[, ]+','',text.strip(' .?!'),flags=re.I)
    text=re.sub(r'\bwork[ -]?space\b','workspace',text,flags=re.I)
    text=re.sub(r'\bper cent\b','percent',text,flags=re.I)
    text=re.sub(r'(?<=\d)%',' percent',text)
    text=re.sub(r'\bworkspace (?:number |#)\s*','workspace ',text,flags=re.I)
    text=re.sub(r'^(?:hey |wake up )?lap[, ]+','',text,flags=re.I)
    text=re.sub(r'^(open|launch|start) (.+?),? (?:in|on) (?:the )?workspace ',r'\1 \2 on workspace ',text,flags=re.I)
    return text.strip(' .?!')
