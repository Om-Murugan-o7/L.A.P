"""Private, short-lived context for this process, never a command source."""
import time,re
from collections import deque
history=deque(maxlen=2)
last_app=None
expires=0
def clear():
    global last_app,expires
    last_app=None
    expires=0
    history.clear()
def touch():
    global expires
    expires=time.monotonic()+180
def expire():
    if time.monotonic()>=expires:clear()
def opened(name):
    global last_app
    expire()
    last_app=name
    touch()
def follow(q):
    expire()
    if q in ('find it','where is it','switch to it','focus it','open it','open that again'):
        if not last_app:return 'missing app context'
        return ('open '+last_app if q.startswith('open') else q[:-2]+last_app)
    return q
def converse(q,online,local):
    expire()
    system='You are LAP. Answer in plain, simple English in at most two short sentences. Never claim to have performed actions.'
    if re.search('[அ-௿]',q):system=system.replace('plain, simple English','natural Tamil in Tamil script')
    prompt=q
    if history and re.search(r"\b(it|that|this|those|they|them|its|more|again|simpler|simplify|example|continue|why|how about|what about)\b",q,re.I):
        prompt='Previous conversation for context only:\n'+'\n'.join(f'User: {a}\nAssistant: {b}' for a,b in history)+'\nNew question: '+q
    response=online(system,prompt) or local(system,prompt)
    if response:
        history.append((q[:180],response[:350]))
        touch()
    return response
