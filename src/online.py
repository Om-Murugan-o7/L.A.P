"""Optional cloud inference. No connection during wake detection or enrollment."""
import getpass,io,json,os,tempfile,time,wave
from pathlib import Path
ROOT=Path.home()/'.config/jarvis'
KEY=ROOT/'groq.key'
API='https://api.groq.com/openai/v1/'
ASR='whisper-large-v3-turbo'
CHAT='llama-3.3-70b-versatile'
CHOICES={'speech':(ASR,'whisper-large-v3'),
         'chat':('openai/gpt-oss-20b',CHAT,'llama-3.1-8b-instant','openai/gpt-oss-120b','qwen/qwen3-32b','qwen/qwen3.8-27b')}
retry_at={}

def models_file():
    return ROOT/'groq-models.json'

def save(path,text):
    with tempfile.NamedTemporaryFile(dir=ROOT,mode='w',delete=False) as tmp:tmp.write(text)
    os.replace(tmp.name,path)

def available(kind):
    try:return [m for m in json.loads(models_file().read_text())[kind] if m in CHOICES[kind]]
    except (OSError,ValueError,KeyError,TypeError):return list(CHOICES[kind])

def key():
    try:return KEY.read_text().strip()
    except OSError:return ''

def request(path,token,**kwargs):
    import requests
    with requests.Session() as client:
        client.trust_env=False
        r=client.request('POST' if kwargs else 'GET',API+path,
            headers={'Authorization':'Bearer '+token},allow_redirects=False,timeout=(3,9),**kwargs)
        r.raise_for_status()
        return r.json()

def setup(mode):
    if mode=='off':
        KEY.unlink(missing_ok=True)
        models_file().unlink(missing_ok=True)
        print('Local only. Saved API key removed.')
        return
    if mode=='status' and not key():
        print('Offline fallback active. Run lap --online setup to connect Groq.')
        return
    if mode=='setup':
        print('Groq receives command audio, including unverified follow-ups and general questions. Screen OCR and voiceprints stay local.')
        token=getpass.getpass('Groq API key (hidden): ').strip()
    else:token=key()
    if not token or not token.isascii() or any(c.isspace() for c in token):raise RuntimeError('Invalid key format.')
    try:
        ids={m['id'] for m in request('models',token)['data'] if m.get('active',True)}
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        status=getattr(getattr(exc,'response',None),'status_code',None)
        if status==401:raise RuntimeError('Groq rejected the key. Check your API key.') from None
        raise RuntimeError('Could not retrieve Groq models. Check your connection and permissions.') from None
    chosen={k:[m for m in options if m in ids] for k,options in CHOICES.items()}
    if not any(chosen.values()):
        raise RuntimeError('No compatible speech or chat models. Available IDs: '+(', '.join(sorted(ids)) or 'none'))
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    save(models_file(),json.dumps(chosen))
    if mode=='setup':save(KEY,token)
    print('Groq connected.')
    for kind,options in chosen.items():
        print(kind.capitalize()+': '+(options[0] if options else 'local fallback'))

def attempt(kind,fn):
    token=key()
    if not token or time.monotonic()<retry_at.get(kind,0):return None
    for model in available(kind):
        try:
            result=fn(token,model)
            if isinstance(result,str):return result.strip() or None
        except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
            if getattr(getattr(exc,'response',None),'status_code',None) in (403,404,429):continue
            break
    retry_at[kind]=time.monotonic()+30
    return None

def transcribe(audio):
    def send(token,model):
        buf=io.BytesIO()
        with wave.open(buf,'wb') as out:
            out.setparams((1,2,16000,0,'NONE','not compressed'))
            out.writeframes((audio.clip(-1,1)*32767).astype('<i2').tobytes())
        return request('audio/transcriptions',token,files={'file':('command.wav',buf.getvalue(),'audio/wav')},
            data={'model':model,'temperature':'0'})['text']
    return attempt('speech',send)

def answer(system,question):
    def send(token,model):
        payload={'model':model,'messages':[{'role':'system','content':system},{'role':'user','content':question}],
                 'temperature':.25,'max_completion_tokens':384}
        if model.startswith('openai/gpt-oss'):payload['reasoning_effort']='low'
        return request('chat/completions',token,json=payload)['choices'][0]['message']['content']
    return attempt('chat',send)
