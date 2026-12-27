#!/usr/bin/python
"""LAP recovery controls, independent of the voice service."""
import subprocess
from pathlib import Path
COMMANDS=[
 ('Restart L.A.P','systemctl --user restart jarvis-wake.service'),
 ('Check service status','systemctl --user status jarvis-wake.service --no-pager'),
 ('Show recent errors and events','journalctl --user -u jarvis-wake.service -b -n 30 --no-pager')]
def copy_command(command):
    subprocess.run(['wl-copy','--',command],check=True,timeout=3)
def style(Gtk,widget,colors):
    accent,bg,fg,hi=('#%02x%02x%02x'%tuple(round(255*v) for v in color[:3]) for color in colors)
    provider=Gtk.CssProvider()
    provider.load_from_data(f"""
    window {{background-color:{bg};}}
    label {{color:{fg};}}
    label.heading {{font-size:19px;font-weight:bold;color:{hi};}}
    label.hint {{color:{accent};font-size:12px;}}
    entry {{background:{bg};color:{fg};border:1px solid alpha({accent},.35);font:13px monospace;padding:5px;}}
    button {{background:{bg};box-shadow:none;border-radius:9px;border:1px solid alpha({accent},.75);padding:5px 12px;min-height:16px;}}
    button label {{color:{hi};font-size:12px;font-weight:bold;}}
    button:hover {{background:mix({bg},{accent},.25);}}
    """.encode())
    def apply(w):
        w.get_style_context().add_provider(provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+10)
        if isinstance(w,Gtk.Container):
            for child in w.get_children():apply(child)
    apply(widget)
def install(Gtk,Layer,GLib,stats):
    import os
    win=Gtk.Window()
    win.set_accept_focus(False)
    win.set_focus_on_map(False)
    Layer.init_for_window(win)
    Layer.set_namespace(win,'lap-recovery')
    Layer.set_layer(win,Layer.Layer.BOTTOM)
    Layer.set_keyboard_mode(win,Layer.KeyboardMode.NONE)
    Layer.set_exclusive_zone(win,-1)
    Layer.set_anchor(win,Layer.Edge.BOTTOM,True)
    Layer.set_margin(win,Layer.Edge.BOTTOM,21)
    Layer.set_anchor(win,Layer.Edge.RIGHT,True)
    Layer.set_margin(win,Layer.Edge.RIGHT,350)
    button=Gtk.Button(label='L.A.P Recovery')
    win.add(button)
    button.connect('clicked',lambda *_:GLib.spawn_async([str(Path(__file__).resolve())]))
    style(Gtk,win,stats.colors)
    win.show_all()
    return win
def main():
    import gi,runpy
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,Gdk
    lib=runpy.run_path(str(Path.home()/'.local/bin/hypr-bubble'))
    a,_,b,f,h,_=lib['theme_palette']()
    win=Gtk.Window(title='L.A.P Recovery')
    win.set_resizable(False)
    win.set_border_width(22)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    win.add(box)
    def label(text,css=None):
        widget=Gtk.Label(label=text,xalign=0)
        if css:widget.get_style_context().add_class(css)
        box.pack_start(widget,False,False,0)
        return widget
    label('L.A.P Recovery','heading')
    label('Copy a command, paste it into your terminal, then press Enter.','hint')
    def copy(button,cmd):
        try:copy_command(cmd)
        except (OSError,subprocess.SubprocessError):
            hint.set_text('Select the command and press Ctrl+C to copy.')
        else:hint.set_text('Copied. Paste into your terminal with Ctrl+Shift+V.')
    for title,command in COMMANDS:
        label(title)
        row=Gtk.Box(spacing=10)
        entry=Gtk.Entry(text=command,editable=False,width_chars=57)
        row.pack_start(entry,True,True,0)
        button=Gtk.Button(label='Copy')
        button.connect('clicked',copy,command)
        row.pack_start(button,False,False,0)
        box.pack_start(row,False,False,0)
    hint=label('Restarting keeps your click-to-start preference.','hint')
    style(Gtk,win,(a,b,f,h))
    win.connect('destroy',Gtk.main_quit)
    win.connect('key-press-event',lambda w,e:w.destroy() if e.keyval==Gdk.KEY_Escape else False)
    win.show_all()
    Gtk.main()
if __name__=='__main__':main()
