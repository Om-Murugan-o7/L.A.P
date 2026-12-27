"""Transient, input-transparent LAP conversation layer."""
import time,os,subprocess
from pathlib import Path
from math import sin,cos,tau,pi
from gi.repository import Pango,PangoCairo,Gdk

def create(Gtk,Layer,GLib,cairo,stats):
    w=Gtk.Window()
    w.set_app_paintable(True)
    w.set_accept_focus(False)
    w.set_visual(w.get_screen().get_rgba_visual())
    Layer.init_for_window(w)
    Layer.set_namespace(w,'lap-conversation')
    Layer.set_layer(w,Layer.Layer.OVERLAY)
    Layer.set_keyboard_mode(w,Layer.KeyboardMode.NONE)
    Layer.set_exclusive_zone(w,0)
    for edge in (Layer.Edge.LEFT,Layer.Edge.BOTTOM):
        Layer.set_anchor(w,edge,True)
        Layer.set_margin(w,edge,12)
    w.connect('realize',lambda win:win.get_window().input_shape_combine_region(cairo.Region(),0,0))
    w.set_default_size(406,312)
    timer=None
    question=message=''
    started=until=0
    def paint_orb(c,t,energy):
        accent,bg,fg,hi=stats.colors
        glow=cairo.RadialGradient(0,0,0,0,0,42)
        for pos,color,a in [(0,bg,.96),(.48,bg,.9),(.69,accent,.65),(1,accent,0)]:
            glow.add_color_stop_rgba(pos,*color,a)
        c.set_source(glow);c.arc(0,0,42,0,tau);c.fill()
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_operator(cairo.OPERATOR_ADD)
        for j,color in enumerate((accent,hi,accent,fg)):
            for k in range(81):
                a=tau*k/80
                r=26+energy*4+4*sin(3*a+t+j*1.7)+2*cos(2*a-1.3*t+j)
                c.line_to(r*cos(a),r*sin(a)*(.87+.1*sin(t+j)))
            c.close_path()
            for width,opacity in [(11,.055),(5,.13),(1.5,.48)]:
                c.set_line_width(width);c.set_source_rgba(*color,opacity);c.stroke_preserve()
            c.new_path()
        for j in range(9):
            c.arc(15*cos(t*.6+j*2.4),12*sin(t+j*2.4),.85,0,tau)
            c.set_source_rgba(*hi,.5+.4*sin(t+j));c.fill()
        c.set_operator(cairo.OPERATOR_OVER)
        c.select_font_face('DejaVu Sans',0,1)
        c.set_font_size(10)
        x,y,width,height,_,_=c.text_extents('L.A.P')
        c.move_to(-x-width/2,-y-height/2)
        c.text_path('L.A.P')
        c.set_line_width(2.5);c.set_source_rgb(*bg);c.stroke_preserve()
        c.set_source_rgb(*fg);c.fill()

    def draw(win,c):
        now=time.monotonic()
        age=now-started
        accent,bg,fg,hi=stats.colors
        c.set_operator(cairo.OPERATOR_CLEAR)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        alpha=max(0,min(1,age/.18,(until-now)/.32))
        c.translate(0,14*(1-alpha)**2)
        c.push_group()
        def bubble(text,y,user):
            layout=PangoCairo.create_layout(c)
            layout.set_font_description(Pango.FontDescription('Noto Sans Tamil 10.5' if any('஀'<=ch<='௿' for ch in text) else 'Sans 10.5'))
            layout.set_width(264*Pango.SCALE)
            layout.set_wrap(Pango.WrapMode.WORD_CHAR)
            layout.set_ellipsize(Pango.EllipsizeMode.END)
            layout.set_height(-3 if user else -7)
            layout.set_text(text,-1)
            width,h=layout.get_pixel_size()
            width=max(width,50)+30
            h+=38 if user else 26
            x=397-width if user else 86
            y-=h
            tint=accent if user else hi
            c.new_path()
            for i,(xx,yy,r) in enumerate([(x+width-16,y+16,16),(x+width-16,y+h-16,16),(x+16,y+h-16,16),(x+16,y+16,16)]):
                c.arc(xx,yy,r,(i-1)*pi/2,i*pi/2)
            c.close_path()
            c.set_source_rgba(*bg,.97);c.fill_preserve()
            c.set_source_rgba(*tint,.19 if user else .075);c.fill_preserve()
            c.set_source_rgba(*tint,.55 if user else .35);c.set_line_width(1);c.stroke()
            if user:
                c.set_source_rgb(*tint)
                c.select_font_face('Sans',0,1);c.set_font_size(10)
                c.move_to(x+15,y+18);c.show_text('YOU')
            c.set_source_rgb(*fg);c.move_to(x+15,y+(25 if user else 13))
            PangoCairo.show_layout(c,layout)
            return y-8
        y=bubble(message,296,False)
        if question:bubble(question,y,True)
        c.translate(43,260)
        energy=(stats.level or 0) if stats.state=='speaking' else 0
        t=age*(2.9 if stats.state=='thinking' else 1.8)
        paint_orb(c,t,energy)
        c.pop_group_to_source();c.paint_with_alpha(alpha)
        return True
    def tick():
        nonlocal timer,question,message
        if time.monotonic()>=until:
            w.hide();timer=None;question=message=''
            return False
        w.queue_draw()
        return True
    dock=Gtk.Window()
    dock.set_app_paintable(True)
    dock.set_accept_focus(False)
    dock.set_focus_on_map(False)
    dock.set_visual(dock.get_screen().get_rgba_visual())
    Layer.init_for_window(dock)
    Layer.set_namespace(dock,'lap-launcher')
    Layer.set_layer(dock,Layer.Layer.OVERLAY)
    Layer.set_keyboard_mode(dock,Layer.KeyboardMode.NONE)
    Layer.set_exclusive_zone(dock,-1)
    for edge,margin in ((Layer.Edge.LEFT,12),(Layer.Edge.BOTTOM,6)):
        Layer.set_anchor(dock,edge,True)
        Layer.set_margin(dock,edge,margin)
    dock.set_default_size(86,101)
    dock.set_size_request(86,101)
    dock.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.ENTER_NOTIFY_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
    state='READY'
    hover=False
    def dock_draw(win,c):
        c.set_operator(cairo.OPERATOR_CLEAR);c.paint();c.set_operator(cairo.OPERATOR_OVER)
        accent,bg,fg,hi=stats.colors
        c.save();c.translate(43,40 if hover else 43)
        if hover:c.scale(1.06,1.06)
        paint_orb(c,5.2,0)
        c.restore()
        c.arc(70,90,9,-pi/2,pi/2);c.arc(16,90,9,pi/2,3*pi/2);c.close_path()
        c.set_source_rgba(*bg,.97);c.fill_preserve()
        c.set_source_rgba(*(hi if hover else accent),.85);c.set_line_width(1);c.stroke()
        c.select_font_face('Inter',0,1);c.set_font_size(10)
        label='START' if hover and state=='READY' else state
        a,b,tw,th,_,_=c.text_extents(label)
        c.move_to(43-a-tw/2,90-b-th/2);c.set_source_rgb(*fg);c.show_text(label)
        return True
    def highlight(win,event):
        nonlocal hover
        hover=event.type==Gdk.EventType.ENTER_NOTIFY
        win.queue_draw()
    status=Path(os.environ['XDG_RUNTIME_DIR'])/'hypr'/os.environ['HYPRLAND_INSTANCE_SIGNATURE']/'lap-wake-status'
    def click(win,event):
        nonlocal state
        if event.button!=1 or state=='STARTING':return False
        state='STARTING';dock.queue_draw()
        try:
            status.unlink(missing_ok=True)
            proc=subprocess.Popen(['systemctl','--user','restart','jarvis-wake.service'])
        except OSError:
            state='RETRY';dock.queue_draw();return True
        deadline=time.monotonic()+18
        def check():
            nonlocal state
            result=proc.poll()
            try:mode=status.read_text().strip()
            except OSError:mode=''
            if result==0 and mode in ('ready','listening','follow-up listening'):
                dock.hide()
                if mode=='ready' and timer is None:
                    show('reset','ONLINE',1200)
                return False
            if result not in (0,None) or time.monotonic()>deadline:
                state='RETRY';dock.queue_draw()
                return False
            return True
        GLib.timeout_add(150,check)
        return True
    dock.connect('draw',dock_draw)
    dock.connect('button-press-event',click)
    dock.connect('enter-notify-event',highlight)
    dock.connect('leave-notify-event',highlight)
    splash=None
    def ready_intro():
        nonlocal splash
        if splash is not None or timer is not None:return
        panel=splash=Gtk.Window()
        panel.set_app_paintable(True)
        panel.set_accept_focus(False)
        panel.set_focus_on_map(False)
        panel.set_visual(panel.get_screen().get_rgba_visual())
        Layer.init_for_window(panel)
        Layer.set_namespace(panel,'lap-ready-intro')
        Layer.set_layer(panel,Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(panel,Layer.KeyboardMode.NONE)
        Layer.set_exclusive_zone(panel,-1)
        for edge in (Layer.Edge.TOP,Layer.Edge.BOTTOM,Layer.Edge.LEFT,Layer.Edge.RIGHT):
            Layer.set_anchor(panel,edge,True)
        def passthrough(win,*args):
            if win.get_window():
                win.get_window().set_pass_through(True)
                win.get_window().input_shape_combine_region(cairo.Region(),0,0)
        panel.input_shape_combine_region(cairo.Region())
        for event in ('realize','map','size-allocate'):
            panel.connect_after(event,passthrough)
        start=time.monotonic()
        def smooth(x):
            u=max(0,min(1,x))
            return u*u*(3-2*u)
        def render(win,c):
            t=time.monotonic()-start
            width,height=win.get_allocated_width(),win.get_allocated_height()
            enter=smooth(t/.27)
            move=smooth((t-1.03)/.82)
            x=width/2+(55-width/2)*move
            y=height/2+(height-64-height/2)*move**1.55
            scale=(2.45+.07*sin(t*5))*(1-move)+move
            scale*=(.72+.28*enter)
            c.set_operator(cairo.OPERATOR_CLEAR);c.paint()
            c.set_operator(cairo.OPERATOR_OVER)
            c.translate(x,y)
            c.rectangle(-130,-135,260,290);c.clip()
            c.push_group()
            c.save();c.scale(scale,scale)
            paint_orb(c,t*2.8,.3*(1-move))
            c.restore()
            accent,bg,fg,hi=stats.colors
            label=1-smooth((t-.87)/.24)
            if label>0:
                c.translate(0,115+8*(1-enter))
                c.new_sub_path();c.arc(49,0,16,-pi/2,pi/2)
                c.arc(-49,0,16,pi/2,3*pi/2);c.close_path()
                c.set_source_rgba(*bg,.96*label);c.fill_preserve()
                c.set_line_width(1);c.set_source_rgba(*accent,.65*label);c.stroke()
                c.arc(-45,0,3,0,tau);c.set_source_rgba(*hi,label);c.fill()
                c.select_font_face('Inter',0,1);c.set_font_size(13)
                text='R E A D Y'
                a,b,tw,th,_,_=c.text_extents(text)
                c.move_to(7-a-tw/2,-b-th/2);c.set_source_rgba(*fg,label);c.show_text(text)
            c.pop_group_to_source();c.paint_with_alpha(enter)
            return True
        def advance():
            nonlocal splash
            if splash is not panel:return False
            if time.monotonic()-start>=1.86:
                splash=None;panel.hide();dock.show_all();dock.queue_draw();panel.destroy();return False
            panel.queue_draw()
            return True
        panel.connect('draw',render)
        panel.show_all()
        GLib.timeout_add(42 if stats.power is not None and stats.power<40 else 33,advance)

    def show(kind,text,ms):
        nonlocal timer,started,until,question,message,splash
        if kind=='ready':return ready_intro()
        if splash is not None:
            dock.show_all()
            splash.destroy()
            splash=None
        if kind=='reset':question=''
        if kind=='you':question,message=text,'Thinking…'
        else:message=text
        started=time.monotonic()
        until=started+ms/1000
        if timer is None:
            w.show_all()
            timer=GLib.timeout_add(65 if stats.power is not None and stats.power<40 else 42,tick)
        w.queue_draw()
    w.connect('draw',draw)
    return show
