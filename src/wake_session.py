"""Watch the graphical login and enrollment without opening the mic when locked."""
import os,signal,subprocess
from pathlib import Path
from gi.repository import Gio,GLib
# Restart under systemd's refreshed environment if login is still exporting it.
display=os.environ.get('WAYLAND_DISPLAY')
if not display or not (Path(os.environ['XDG_RUNTIME_DIR'])/display).is_socket():
    raise SystemExit('Waiting for the Wayland session environment')
root=Path(__file__).resolve().parent
profile=Path.home()/'.local/state/jarvis/owner.npy'
profile.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
bus=Gio.bus_get_sync(Gio.BusType.SYSTEM)
service='org.freedesktop.login1'
path=bus.call_sync(service,'/org/freedesktop/login1',service+'.Manager','GetUser',
                   GLib.Variant('(u)',(os.getuid(),)),None,0,3000).unpack()[0]
def proxy(path,kind):
    return Gio.DBusProxy.new_sync(bus,0,None,service,path,service+'.'+kind,None)
user=proxy(path,'User')
sid,session_path=user.get_cached_property('Display').unpack()
if not sid or session_path=='/':raise SystemExit('Waiting for a graphical login')
session=proxy(session_path,'Session')
def prop(name):
    value=session.get_cached_property(name)
    return value.unpack() if value is not None else None
loop=GLib.MainLoop()
child=None
identity=None
def stop():
    global child
    if child:
        if child.poll() is None:
            child.terminate()
            try:child.wait(2)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        child=None
def update(*_):
    global child,identity
    try:inode=profile.stat().st_ino
    except FileNotFoundError:inode=None
    if not inode or prop('Active') is not True or prop('LockedHint') is not False:
        stop()
    elif child is None or child.poll() is not None or inode!=identity:
        stop()
        # The user service may start before Hyprland exports its instance.
        hypr=Path(os.environ['XDG_RUNTIME_DIR'])/'hypr'
        signature=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE','')
        if not signature or not (hypr/signature/'.socket.sock').is_socket():
            instances=[p.name for p in hypr.glob('*') if (p/'.socket.sock').is_socket()]
            if len(instances)!=1:return True
            os.environ['HYPRLAND_INSTANCE_SIGNATURE']=instances[0]
        identity=inode
        child=subprocess.Popen([root/'env/bin/python',root/'wake.py'],
              env=dict(os.environ,XDG_SESSION_ID=sid),stdout=subprocess.DEVNULL)
    return True
def quit_loop():
    loop.quit()
    return False
monitor=Gio.File.new_for_path(str(profile.parent)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
monitor.connect('changed',update)
def display_changed(*_):
    if user.get_cached_property('Display').unpack()[0]!=sid:
        loop.quit()
user.connect('g-properties-changed',display_changed)
session.connect('g-properties-changed',update)
session.connect('g-signal',lambda _,sender,name,args:stop() if name=='Lock' else update())
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,quit_loop)
GLib.timeout_add_seconds(15,update)
def reminders():
    import smart
    if prop('Active') is True and prop('LockedHint') is False and child and child.poll() is None:
        try:smart.tick()
        except (OSError,subprocess.SubprocessError,smart.sqlite3.Error):pass
    return True
GLib.timeout_add_seconds(15,reminders)
import mic_route
mic_route.watch()
try:
    update()
    loop.run()
finally:stop()
