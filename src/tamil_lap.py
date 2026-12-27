"""Small explicit Tamil command vocabulary. Never execute a translated model response."""
import re,unicodedata
def has(text):
    return bool(re.search('[\u0b80-\u0bff]',text or ''))
def clean(text):
    return ' '.join(unicodedata.normalize('NFC',text).casefold().strip(' .!?,').replace(',',' ').split())
NUM=dict(zip('பூஜ்ஜியம் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது பத்து'.split(),map(str,range(11))))
NUM.update({'ஒன்னு':'1','ரெண்டு':'2','மூணு':'3','நாலு':'4','அஞ்சு':'5','இருபது':'20','முப்பது':'30','நாற்பது':'40','ஐம்பது':'50','அறுபது':'60','எழுபது':'70','எண்பது':'80','தொண்ணூறு':'90','நூறு':'100'})
APPS={'குரோம்':'chrome','க்ரோம்':'chrome','கூகுள் குரோம்':'chrome','கூகுள் க்ரோம்':'chrome','டெர்மினல்':'terminal','கோப்புகள்':'files','பைல்ஸ்':'files','டெலிகிராம்':'telegram','ஸ்பாட்டிஃபை':'spotify','பயர்பாக்ஸ்':'firefox'}
DIRECT={'பேட்டரி':'battery','பேட்டரி எவ்வளவு':'battery','பேட்டரி எவ்வளவு இருக்கு':'battery','பேட்டரி நிலை':'battery',
'மணி என்ன':'time','நேரம் என்ன':'time','என்ன நேரம்':'time','இப்ப மணி என்ன':'time','நேரம்':'time',
'அடுத்த பணியிடம்':'next workspace','முந்தைய பணியிடம்':'previous workspace','திரையை பூட்டு':'lock','திரையைப் பூட்டு':'lock',
'சத்தத்தை குறை':'lower volume','சத்தம் குறை':'lower volume','சத்தம் கூட்டு':'raise volume','சத்தம் அதிகரி':'raise volume',
'சத்தத்தை நிறுத்து':'mute','பிரகாசம் கூட்டு':'raise brightness','பிரகாசம் குறை':'lower brightness',
'நன்றி':'thanks','மிக்க நன்றி':'thanks','போதும்':'stop','நிறுத்து':'stop','சரி':'okay',
'கணினியை அணை':'power off','பவர் ஆஃப்':'power off','கணினியை மீண்டும் தொடங்கு':'reboot','ரீபூட்':'reboot'}
def reply(s):
    if not has(s):return s
    t=clean(s)
    return {'ஆம்':'yes','ஆமாம்':'yes','சரி':'okay','செய்':'do it','உறுதி செய்':'confirm','இல்லை':'no','வேண்டாம்':'no','ரத்து செய்':'cancel','இங்கே':'here','இங்கு':'here','புதியது':'new'}.get(t,NUM.get(t,s))
def command(s):
    if not has(s):return s
    t=clean(s).removeprefix('தயவுசெய்து ')
    if t in DIRECT:return DIRECT[t]
    t=t.replace('வர்க் ஸ்பேஸ்','workspace').replace('வொர்க்ஸ்பேஸ்','workspace').replace('வொர்க் ஸ்பேஸ்','workspace').replace('பணியிடம்','workspace')
    t=' '.join(NUM.get(w,w) for w in t.split())
    m=re.fullmatch(r'workspace (\d{1,2})(?:க்கு| க்கு)?(?: போ| செல்| மாறு)?',t)
    if m:return 'workspace '+m[1]
    m=re.fullmatch(r'(சத்தம்|ஒலி|வால்யூம்|volume|brightness|பிரகாசம்|வெளிச்சம்|பிரைட்னஸ்) (\d{1,3})(?:%| சதவீதம்)?(?: வை| வைக்கவும்)?',t)
    if m:return ('volume ' if m[1] in ('சத்தம்','ஒலி','வால்யூம்','volume') else 'brightness ')+m[2]
    m=re.fullmatch(r'(.+?)(?: திற| திறக்கவும்| ஓபன் பண்ணு| ஓபன் செய்| open பண்ணு)?',t)
    name=m[1]
    if name in APPS or name in APPS.values():return APPS.get(name,name)
    return s
RESP={'Which workspace?':'எந்தப் பணியிடம்?','Say a number, here, or cancel.':'எண்ணைச் சொல்லுங்கள். அல்லது இங்கே என்று சொல்லுங்கள்.',
'Cancelled.':'ரத்து செய்யப்பட்டது.','Muted.':'ஒலி அணைக்கப்பட்டது.','Unmuted.':'ஒலி இயக்கப்பட்டது.',
'Reboot this laptop? Say yes or no.':'கணினியை மீண்டும் தொடங்கவா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.',
'Power down this laptop? Say yes or no.':'கணினியை அணைக்கவா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.'}
def response(s):
    if not s or has(s):return s
    if s in RESP:return RESP[s]
    m=re.fullmatch(r'Battery (?:is at )?(\d+) percent.*',s)
    if m:return f'பேட்டரி {m[1]} சதவீதம் உள்ளது.'
    m=re.fullmatch(r'(Volume|Brightness) (?:set to|is) (\d+) percent\.',s)
    if m:return ('ஒலி' if m[1]=='Volume' else 'பிரகாசம்')+f' {m[2]} சதவீதம்.'
    m=re.fullmatch(r'Workspace (\d+) is active\.',s)
    if m:return f'இப்போது பணியிடம் {m[1]}.'
    if s.startswith("It's "):return 'இப்போது மணி '+s[5:].replace(' AM','').replace(' PM','')
    if s.startswith('Opened '):return 'செயலியைத் திறந்துவிட்டேன்.'
    if s.startswith('Opening '):return 'செயலியைத் திறக்கிறேன்.'
    return s
