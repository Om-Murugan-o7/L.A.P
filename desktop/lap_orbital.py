"""Orbital HUD. Coordinates are logical pixels at the T495's native resolution."""
import cairo,random,math,datetime,time
from math import pi,tau,cos,sin
from pathlib import Path

def warnings(s):
    return (s.power is not None and s.power<25,
            s.loads[0] is not None and s.loads[0]>80)

def sky(path):
    rnd=random.Random(495)
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,1366,768)
    c=cairo.Context(surface)
    c.set_source_rgb(.006,.013,.028);c.paint()
    for x,y,r in [(668,383,550),(360,110,255),(947,635,240)]:
        g=cairo.RadialGradient(x,y,0,x,y,r)
        g.add_color_stop_rgba(0,.036,.132,.3,.45)
        g.add_color_stop_rgba(1,0,.02,.06,0)
        c.set_source(g);c.paint()
    for i in range(7800):
        if i<5000:
            x=rnd.gauss(0,95);y=rnd.gauss(0,18)
            X,Y=((379+x,113+.33*x+y) if i%2 else (916+x,654-.39*x+y))
        else:X,Y=rnd.uniform(0,1366),rnd.uniform(0,768)
        r=rnd.random()**6
        c.set_source_rgba(.31,.61,1,.04+r*(.24 if i<5000 else .6))
        c.rectangle(X,Y,.55+.9*r,.55+.9*r);c.fill()
    surface.write_to_png(str(path))

# Simplified coastlines in longitude / latitude. Routes are decorative.
land=[
[-168,67,-157,71,-137,70,-123,73,-111,68,-95,74,-78,71,-85,59,-95,58,-83,51,-76,62,-60,54,-54,47,-66,45,-75,39,-81,30,-81,24,-87,30,-97,27,-96,19,-88,20,-85,13,-78,9,-80,6,-92,14,-105,20,-117,31,-125,44,-131,55,-142,60,-160,55,-151,63,-166,61],
[-73,78,-53,83,-22,82,-18,75,-32,68,-45,59,-58,65],
[-80,9,-73,12,-60,9,-50,1,-35,-6,-42,-22,-54,-33,-65,-48,-64,-55,-74,-52,-75,-26,-81,-6],
[-17,16,-12,28,0,36,12,37,24,31,33,31,43,12,51,10,44,-1,39,-8,40,-17,30,-33,18,-35,12,-21,8,-3,10,4,-5,5,-16,10],
[-10,36,-9,43,0,45,-5,48,8,55,20,55,7,61,16,69,30,71,40,64,60,69,80,73,102,77,120,72,140,72,161,68,178,66,170,58,159,62,161,53,156,50,155,60,138,56,142,48,132,42,126,35,122,40,120,25,109,20,106,10,100,17,104,3,99,7,95,18,88,23,78,7,69,22,58,25,57,20,44,12,35,31,26,37,21,40,16,38,11,44,4,43,0,37],
[113,-22,121,-18,129,-14,136,-12,141,-17,145,-10,154,-27,150,-37,142,-39,133,-31,115,-35],
[47,-13,50,-18,46,-26,43,-23],[96,5,106,-6,117,-9,106,-9],[109,1,118,7,119,-3,111,-5],[131,-2,143,-4,151,-10,137,-8],[139,35,145,45,141,34,131,31],[-8,58,-4,59,1,51,-6,50],[166,-46,178,-37,175,-44],[-24,66,-15,65,-19,63]]
nodes=[(59,353),(92,340),(126,410),(169,323),(198,366),(237,360),(284,337),(293,421)]
links=[(0,3),(1,2),(2,4),(3,5),(5,6),(5,7),(4,5)]
def route(i,t):
    a,b=links[i];x,y=nodes[a];X,Y=nodes[b]
    return x+(X-x)*t,y+(Y-y)*t-4*t*(1-t)*(14+abs(x-X)*.24)
def xy(r,a):return 683+r*cos(a),389+r*sin(a)
def render(c,w,h,s,t,mode='base'):
    k=min(w/1366,h/768)
    c.save();c.translate((w-1366*k)/2,(h-768*k)/2);c.scale(k,k)
    a,bg,fg,hi=s.colors
    def color(col,alpha):c.set_source_rgba(*col,alpha)
    def line(points,col=a,alpha=.55,width=1):
        c.new_path()
        for x,y in points:c.line_to(x,y)
        color(col,alpha);c.set_line_width(width);c.stroke()
    def ring(x,y,r,col=a,alpha=1,width=1,start=0,end=tau):
        c.new_path();c.arc(x,y,r,start,end);color(col,alpha);c.set_line_width(width);c.stroke()
    def dot(x,y,r=1,col=hi,alpha=1):
        c.new_path();c.arc(x,y,r,0,tau);color(col,alpha);c.fill()
    def halo(x,y,r,col=a,alpha=.5):
        g=cairo.RadialGradient(x,y,0,x,y,r)
        g.add_color_stop_rgba(0,*col,alpha);g.add_color_stop_rgba(1,*col,0)
        c.set_source(g);c.rectangle(x-r,y-r,2*r,2*r);c.fill()
    def label(string,x,y,size=11,col=fg,align=0,font='Inter',weight=1,alpha=1):
        c.select_font_face(font,0,weight);c.set_font_size(size)
        e=c.text_extents(string);c.move_to(x-e.x_bearing-e.width*align,y-e.y_bearing-e.height/2)
        color(col,alpha);c.show_text(string);c.new_path()
    def box(x,y,W,H,title=''):
        p=[(x,y+14),(x+14,y),(x+W*.54,y),(x+W*.54+12,y+9),(x+W-14,y+9),(x+W,y+23),(x+W,y+H-14),(x+W-14,y+H),(x+12,y+H),(x,y+H-12),(x,y+14)]
        line(p,a,.42,.9)
        line(p[:3],hi,.94,1.15)
        for j in range(4):
            X=x+W-27-j*9
            line([(X,y+3),(X+4,y-2)],a,.88-j*.15,3)
        if title:label(title,x+20,y+22,10.5)
    def grid(x,y,W,H):
        for j in range(11):line([(x+j*W/10,y),(x+j*W/10,y+H)],a,.13,.7)
        for j in range(6):line([(x,y+j*H/5),(x+W,y+j*H/5)],a,.16,.8)
    low,busy=warnings(s)
    red=(1,.19,.24)
    if mode=='alerts':
        pulse=.5-.5*cos(tau*t/2)
        intensity=.42+.56*pulse
        def beacon(x,y):
            halo(x,y,14,red,.28+.54*pulse)
            dot(x,y,3.4,red,intensity)
            ring(x,y,5+2*pulse,red,.65*intensity,1)
        if low:
            ring(1099,612,62,red,.14*intensity,7,2.32,7.1)
            ring(1099,612,62,red,intensity,2,2.32,7.1)
            beacon(1067,665)
            label('LOW',1100,665,11,red,.5)
        if busy:
            beacon(1161,116)
            label('HIGH LOAD',1175,116,10,red)
            line([(1101,154),(1268,154)],red,intensity,1.6)
            y=452-.8*118
            x=1316
            c.set_dash([4,5]);line([(1087,y),(x,y)],red,.65*intensity);c.set_dash([])
            halo(x,451-min(100,s.loads[0])*1.16,12,red,intensity)
        c.restore();return
    if mode=='art':
        for flip in (False,True):
            c.save()
            if flip:c.translate(1366,0);c.scale(-1,1)
            line([(12,646),(12,79),(29,62),(113,62),(135,82),(325,82),(345,102),(390,102),(453,165)],a,.54)
            line([(12,678),(12,725),(35,748),(252,748),(277,724),(485,724),(492,731),(538,731)],hi,.67)
            for x,y in [(34,92),(34,725)]:
                line([(x-4,y),(x+4,y)],hi,.94);line([(x,y-4),(x,y+4)],hi,.94)
            for i in range(8):
                x=166+8*i;line([(x,739),(x+5,732)],a,.25+.08*i,3)
            c.restore()
        box(29,105,316,132);box(29,264,304,200);box(29,495,344,199,'N E T W O R K    /    I O')
        box(1021,94,315,160,'S Y S T E M');box(1042,287,294,192,'C P U    /    A C T I V I T Y');box(1014,509,322,181,'P O W E R    /    T H E R M A L')
        grid(52,540,298,102);grid(1087,334,229,118)
        for j in range(5):label(str(100-25*j),1078,334+29.5*j,9,hi,1)
        for j in range(3):
            for i in range(20):
                color(a,.18);c.rectangle(1101+8.45*i,139+39*j,6.5,10);c.fill()
        for i,name in enumerate(('CPU','RAM','GPU')):label(name,1044,144+39*i,12)
        for i in range(2):
            x=1099+151*i
            for j in range(40):ring(x,612,52,a,.22,8,2.34+j*.119,2.34+j*.119+.094)
            ring(x,612,62,a,.4,.8,2.32,7.1)
        grid(44,287,274,153)
        c.new_path()
        for poly in land:
            for x,y in zip(poly[::2],poly[1::2]):c.line_to(181+x*.805,367-y*1.03)
            c.close_path()
        c.save();c.clip()
        for y in range(281,432,3):
            for x in range(38,324,3):c.rectangle(x,y,1.65,1.65)
        color(a,.75);c.fill();c.restore()
        for j in range(len(links)):line([route(j,i/40) for i in range(41)],hi,.71,1)
        for x,y in nodes:ring(x,y,4,hi,.95);dot(x,y,1.8,fg)
        for r in [127,161,195,224,246]:
            for width,opacity in [(16,.018),(8,.04),(3,.12),(.9,.78)]:ring(683,389,r,a,opacity,width)
        for r in [130,151,168,182,188,205,219,233,260,286]:ring(683,389,r,hi,.32,.7)
        for i in range(360):
            u=tau*i/360
            if i%30:line([xy(235,u),xy(239+4*(i%5==0),u)],hi,.8 if i%5==0 else .5,.84)
            else:
                x,y=xy(262,u)
                if i%180:label('%03d°'%((i+90)%360),x,y,10,fg,.5)
            line([xy(140,u),xy(144+3*(i%5==0),u)],a,.55,1)
        for i in range(60):
            u=tau*i/60
            ring(683,389,210,a,.15,12,u+.004,u+.098)
            if i%5==0:line([xy(188,u),xy(220,u)],hi,.52)
        for i in range(4):
            u=i*pi/2
            line([xy(127,u),xy(246,u)],hi,.65)
            dot(*xy(224,u),2,fg)
        for i,u in enumerate([0,.82,pi-.82,pi,pi+.82,-.82]):
            x,y=xy(301,u)
            line([xy(165,u),xy(270,u)],hi,.87,1.3)
            for r in (165,224,246):dot(*xy(r,u),2,fg)
            dot(x,y,34,bg);halo(x,y,34,a,.23)
            for r,opacity in [(34,.48),(30,.95),(27,.48)]:ring(x,y,r,hi,opacity,1.1)
            c.save();c.translate(x,y)
            if i==0:
                ring(0,0,11,hi);c.rotate(-.5);c.scale(1,.28);ring(0,0,17,fg,.9,2)
            elif i==1:
                line([(-11,-6),(0,-12),(11,-6),(11,6),(0,12),(-11,6),(-11,-6),(0,0),(11,-6)],hi,1,1.5);line([(0,0),(0,12)],hi,1,1.5)
            elif i==2:
                pts=[(0,-11),(11,7),(-11,7)]
                line(pts+pts[:1],hi,1,1.6)
                for X,Y in pts:dot(X,Y,4,bg);ring(X,Y,3.5,hi,1,1.5)
            elif i==3:
                for r in [5,10,15]:ring(0,6,r,hi,1,1.6,pi*1.24,pi*1.76)
                dot(0,6,2)
            elif i==4:
                for r in (6,10):line([(-r,-r),(r,-r),(r,r),(-r,r),(-r,-r)],hi,1,1.4)
                for _ in range(4):
                    c.rotate(pi/2)
                    for j in (-5,0,5):line([(j,10),(j,14)],hi,1,1.5)
            else:
                for y0 in (-6,0,6):line([(-12,y0),(0,y0+6),(12,y0),(0,y0-6),(-12,y0)],hi,1,1.3)
            c.restore()
        for y in [109,669]:line([(672,y),(694,y)],a,.5)
        c.restore();return
    if mode=='base':
        key=(w,h,s.colors)
        if getattr(s,'art_key',None)!=key:
            s.art=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
            render(cairo.Context(s.art),w,h,s,0,'art')
            s.art_key=key
        c.save();c.identity_matrix();c.set_operator(cairo.OPERATOR_SOURCE);c.set_source_surface(s.art);c.paint();c.restore()
        now=datetime.datetime.now()
        label(now.strftime('%H:%M'),186,163,52,fg,.5,'Orbitron')
        label('  '.join(now.strftime('%a %d %b').upper()),186,209,12,hi,.5)
        for i,name in enumerate(['BATTERY','CPU TEMP']):
            x=1099+151*i
            value=(s.power if i==0 else s.heat/1000 if s.heat is not None else None)
            label(name,x,598,9,red if low and i==0 else hi,.5)
            label('—' if value is None else str(round(value))+['%','°C'][i],x,620,18,red if low and i==0 else fg,.5,'Orbitron')
            for j in range(round((value or 0)*.4)):
                ring(x,612,52,red if low and i==0 else hi if j>31 else a,.92,8,2.34+j*.119,2.34+j*.119+.094)
        for j,val in enumerate([s.loads[0],s.loads[2],s.loads[1]]):
            label('—' if val is None else f'{val:.0f}%',1316,144+39*j,13,red if busy and j==0 else fg,1)
            for i in range(round((val or 0)/5)):
                color(red if busy and j==0 else hi if i>10 else a,1);c.rectangle(1101+8.45*i,139+39*j,6.5,10);c.fill()
        def graph(values,x,y,W,H,scale,col):
            pts=[(x+W*i/(len(values)-1),y+H-1-min(1,max(0,v/scale))*(H-2)) for i,v in enumerate(values)]
            c.new_path();c.move_to(*pts[0])
            for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
                mid=(x1+x2)/2
                c.curve_to(mid,y1,mid,y2,x2,y2)
            color(col,.95);c.set_line_width(1.6);c.stroke_preserve()
            c.line_to(x+W,y+H);c.line_to(x,y+H);c.close_path()
            g=cairo.LinearGradient(0,y,0,y+H)
            g.add_color_stop_rgba(0,*col,.46);g.add_color_stop_rgba(1,*col,.02)
            c.set_source(g);c.fill()
            dot(*pts[-1],2.5,fg)
        graph(list(s.traces[0]),1087,334,229,118,100,red if busy else hi)
        peak=max(10,max(s.rx),max(s.tx))*1.08
        for j,values in enumerate([s.tx,s.rx]):
            graph(list(values),52,540,298,102,peak,[a,hi][j])
            speed=values[-1]
            val=f'{speed/1024:.1f} MB/s' if speed>=1024 else f'{speed:.1f} KB/s'
            label(['▲  UP','▼  DOWN'][j],52+j*142,668,10,hi)
            label(val,105+j*156,668,12)
        c.restore();return
    # Dynamic layer. The globe is a rotating triangular mesh projected onto a sphere.
    t=t*.93
    for j,(r,N,step,span,width) in enumerate([(154,5,.10,.80,4),(176,7,-.08,.68,2),(200,4,.055,.64,2),(211,6,-.043,.36,8),(228,3,.033,1.32,1)]):
        for i in range(N):
            u=i*tau/N+step*t+j*1.81
            for wid,alpha in [(width+6,.12),(width,.9)]:
                ring(683,389,r,a,alpha,wid,u,u+span)
            ring(683,389,r,hi,.98,width,u,u+.048)
            if j in (0,3):dot(*xy(r,u),1.9,fg)
    for j in range(8):
        u=j*tau/8+t*(.05 if j%2 else -.07)
        dot(*xy(286 if j%2 else 260,u),2.45,hi)
    for j in range(len(links)):
        p=(t*.17+j*.36)%1
        x,y=route(j,p)
        halo(x,y,8,hi,.6);dot(x,y,1.7,fg)
    for j,(x,y) in enumerate(nodes):ring(x,y,5+(1+sin(t*2+j))*2,hi,.42)
    for j in range(32):
        x=389+(87*j)%587+3*sin(t*.2+j)
        y=95+(173*j)%583+3*cos(t*.2+j)
        dot(x,y,1.1,hi,.42+.36*sin(1.5*t+j))
    for j,u in enumerate([0,.82,pi-.82,pi,pi+.82,-.82]):
        r=165+105*((t*.32+j*.17)%1)
        x,y=xy(r,u);halo(x,y,7,hi,.7);dot(x,y,1.8,fg)
    c.save();c.translate(683,389)
    # One sector repeats every 1/22 rotation. Cache just that sector.
    if getattr(s,'mesh_palette',None)!=s.colors:
        s.mesh_palette=s.colors
        s.mesh={}
    pos=t*10
    phase=int(pos)%24
    blend=pos-int(pos)
    pair=(phase,(phase+1)%24)
    for phase in pair:
        if phase not in s.mesh:
            parent=c
            frame=cairo.ImageSurface(cairo.FORMAT_ARGB32,306,306)
            c=cairo.Context(frame);c.translate(153,153)
            halo(0,0,150,a,.18)
            for r,opacity in [(121,.15),(124,.38),(125,.96)]:ring(0,0,r,hi,opacity,1.4)
            rows=[]
            for j in range(13):
                phi=pi*j/12
                row=[]
                for i in range(22):
                    u=phase*tau/(22*24)+tau*(i+.5*(j%2))/22
                    x=sin(phi)*cos(u);z=sin(phi)*sin(u);y=cos(phi)
                    y,z=y*.954-z*.3,z*.954+y*.3
                    row.append(((x*.96-y*.28)*124,(y*.96+x*.28)*124,z))
                rows.append(row)
            for front in [False,True]:
                c.new_path()
                for j,row in enumerate(rows):
                    for i,(x,y,z) in enumerate(row):
                        if (z>0)!=front:continue
                        for X,Y,Z in ([row[i-1]] if 0<j<12 else [])+([rows[j-1][i],rows[j-1][(i+(1 if j%2 else -1))%22]] if j else []):
                            c.move_to(x,y);c.line_to(X,Y)
                color(a,.48 if front else .12);c.set_line_width(.8);c.stroke()
            for j,row in enumerate(rows[1:-1]):
                for i,(x,y,z) in enumerate(row):
                    if z>0:
                        if .35<z<.7:halo(x,y,9,a,.76*max(0,1-abs(z-.525)/.175))
                        dot(x,y,1.15,fg,.70)
            g=cairo.RadialGradient(0,0,0,0,0,119)
            g.add_color_stop_rgba(.46,*bg,.99);g.add_color_stop_rgba(1,*bg,0)
            c.set_source(g);c.rectangle(-121,-121,242,242);c.fill()
            s.mesh[phase]=frame
            c=parent
    # Interpolate only the small globe surface. Never allocate a full-frame blend.
    if not hasattr(s,'mix'):s.mix=cairo.ImageSurface(cairo.FORMAT_ARGB32,306,306)
    mix=cairo.Context(s.mix)
    mix.set_operator(cairo.OPERATOR_CLEAR);mix.paint()
    mix.set_operator(cairo.OPERATOR_ADD)
    for index,weight in zip(pair,(1-blend,blend)):
        mix.set_source_surface(s.mesh[index],0,0);mix.paint_with_alpha(weight)
    c.set_source_surface(s.mix,-153,-153);c.rectangle(-153,-153,306,306);c.fill()
    pulse=.5+.5*sin(t*1.22)
    halo(0,0,104,a,.05+.09*pulse)
    label('L.A.P',0,-16,49,fg,.5,'Orbitron',1,.90+.10*pulse)
    label('Learning Adaptive Personality',0,19,11,fg,.5)
    label('S Y S T E M   O N L I N E',0,42,9,hi,.5)
    c.restore()
    active=getattr(s,'workspace',1)
    progress=min(1,max(0,(time.monotonic()-getattr(s,'transition',0))/.32))
    start=max(1,active-2)
    for i in range(5):
        n=i+start;x=683+(i-2)*58
        if n==active:
            x+=(max(-1,min(1,getattr(s,'previous',active)-active)))*58*(1-progress)**3
            halo(x,730,32,a,.29)
            c.new_path()
            for j,(X,Y) in enumerate([(x+15,724),(x+15,736),(x-15,736),(x-15,724)]):c.arc(X,Y,7,(j-1)*pi/2,j*pi/2)
            c.close_path();color(hi,.96);c.set_line_width(1.3);c.stroke()
        label(f'{n:02}',683+(i-2)*58,730,12,fg if n==active else hi,.5,'Orbitron')
    c.restore()
