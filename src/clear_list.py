"""Transient workspace keep list. No window management in this process."""
import json,sys,runpy,os,ctypes,signal
from pathlib import Path
lib=runpy.run_path(str(Path.home()/'.local/bin/hypr-bubble'))
Gtk,Gdk,GLib,Layer=[lib[k] for k in ('Gtk','Gdk','GLib','Layer')]
def rgb(v):return '#%02x%02x%02x'%tuple(round(x*255) for x in v)

class Picker:
    def __init__(self,space,counts):
        self.rows={}
        self.counts=counts
        accent,ink,bg,fg,hi,_=map(rgb,lib['theme_palette']())
        css=Gtk.CssProvider()
        css.load_from_data(f"""
        window {{background:transparent;}}
        #panel {{background:{bg};color:{fg};border:1px solid {accent};border-radius:20px;padding:20px;}}
        label {{color:{fg};}}
        #heading {{font-size:20px;font-weight:bold;}}
        #tag,#dot {{color:{hi};font-weight:bold;}}
        #dot {{font-size:20px;}}
        button {{background:alpha({accent},0.08);border:1px solid transparent;border-radius:10px;padding:7px 12px;box-shadow:none;}}
        button:hover {{border-color:{hi};}}
        button:checked {{background:alpha({accent},0.21);border-color:{accent};}}
        #review {{background:{accent};}}
        #review label {{color:{ink};font-weight:bold;}}
        #review:disabled {{opacity:0.45;}}
        """.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,800)
        w=self.win=Gtk.Window()
        w.set_visual(w.get_screen().get_rgba_visual())
        Layer.init_for_window(w)
        Layer.set_namespace(w,'lap-keep-list')
        Layer.set_layer(w,Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(w,Layer.KeyboardMode.EXCLUSIVE)
        w.connect('key-press-event',lambda _,e:self.cancel() if e.keyval==Gdk.KEY_Escape else False)
        w.connect('delete-event',self.cancel)
        panel=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
        panel.set_name('panel')
        w.add(panel)
        def label(value,name=''):
            l=Gtk.Label(label=value,xalign=0)
            if name:l.set_name(name)
            return l
        panel.add(label(f'L.A.P    /    WORKSPACE {space}','tag'))
        panel.add(label('Which apps should close?','heading'))
        panel.add(label('Deselect apps to keep them open.'))
        scroll=Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(400,min(330,len(counts)*56))
        panel.add(scroll)
        rows=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
        scroll.add(rows)
        for name in sorted(counts,key=str.casefold):
            button=Gtk.ToggleButton()
            button.set_active(True)
            row=Gtk.Box(spacing=12)
            button.add(row)
            dot=label('○','dot')
            row.add(dot)
            icon=lib['icon_for']({'class':name})
            if icon:row.add(Gtk.Image.new_from_pixbuf(icon.scale_simple(26,26,2)))
            title=label(name)
            title.set_ellipsize(3)
            title.set_max_width_chars(26)
            title.set_tooltip_text(name)
            row.pack_start(title,True,True,0)
            n=counts[name]
            row.add(label(f'{n} window'+('s' if n!=1 else '')))
            self.rows[name]=(button,dot)
            button.connect('toggled',self.update)
            rows.add(button)
        footer=Gtk.Box(spacing=10)
        panel.add(footer)
        cancel=Gtk.Button(label='Dismiss')
        cancel.connect('clicked',self.cancel)
        footer.add(cancel)
        self.review=Gtk.Button()
        self.review.set_name('review')
        self.review.connect('clicked',self.submit)
        footer.pack_end(self.review,True,True,0)
        self.update()
    def update(self,*_):
        self.keep=[]
        for name,(button,dot) in self.rows.items():
            dot.set_text('●' if button.get_active() else '○')
            if not button.get_active():self.keep.append(name)
        n=sum(v for k,v in self.counts.items() if k not in self.keep)
        self.review.set_sensitive(n>0)
        self.review.set_label(f'Close selected · {n} window'+('s' if n!=1 else '') if n else 'Keeping all apps')
    def submit(self,*_):
        print(json.dumps({'keep':self.keep}),flush=True)
        self.cancel()
    def cancel(self,*_):
        Gtk.main_quit()
        return True

if __name__=='__main__':
    ctypes.CDLL(None).prctl(1,signal.SIGTERM,0,0,0)
    if os.getppid()==1:sys.exit()
    picker=Picker(*json.load(sys.stdin))
    picker.win.show_all()
    GLib.timeout_add_seconds(60,lambda:picker.cancel() and False)
    Gtk.main()
