"""Index launchers with system Gio, without loading GTK into the voice listener."""
import json,re,subprocess,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
INDEX=ROOT/'launchers.json'
def norm(s):return ' '.join(re.findall('[a-z0-9]+',s.casefold()))
def discover():
    from gi.repository import Gio
    rows=[]
    for app in Gio.AppInfo.get_all():
        if not app.should_show() or not app.get_id():continue
        rows.append(dict(name=app.get_name(),id=app.get_id(),ready=bool(shutil.which(app.get_executable()))))
    return sorted(rows,key=lambda a:(a['name'].casefold(),a['id']))
def refresh():
    data=subprocess.check_output(['/usr/bin/python',str(Path(__file__).resolve())],timeout=10)
    rows=json.loads(data)
    if not rows:raise RuntimeError('No desktop applications found.')
    import tempfile,os
    with tempfile.NamedTemporaryFile(dir=ROOT,delete=False) as f:
        f.write(data)
    os.replace(f.name,INDEX)
def rows():
    if not INDEX.exists():refresh()
    return json.loads(INDEX.read_text())
def launchers():
    result={}
    for app in rows():
        if app['ready']:
            name=norm(app['name'])
            if app['id']=='org.gimp.GIMP.desktop':name='gimp flatpak'
            result[name]=['gtk-launch',app['id']]
    return result
def shortcut(b):
    mods=[title for mask,title in [(64,'Win'),(4,'Ctrl'),(8,'Alt'),(1,'Shift'),(128,'Mod5'),(32,'Mod3'),(16,'NumLock'),(2,'CapsLock')] if b['modmask']&mask]
    key=b['key'] or 'code '+str(b['keycode'])
    return '+'.join(mods+[key])+(' (release)' if b['release'] else '')
def binds():
    return [(shortcut(b),b['description'] or b['dispatcher']) for b in json.loads(subprocess.check_output(['hyprctl','-j','binds'],timeout=3))]
def lookup(topic):
    from keyhelp import lookup as find_keys
    return find_keys(topic)
if __name__=='__main__':print(json.dumps(discover()))
