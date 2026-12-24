"""GPU/llvmpipe scene rendering. Orthographic camera shared by mesh and leader lines."""
from functools import lru_cache
import math
from pathlib import Path
import subprocess
import sys
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .geometry import vec, camera_matrix, ease
from .shots import offsets
from .audio import ffmpeg

WEB = Path(__file__).resolve().parents[2]/"web"
LEFT, TOP, WIDTH, HEIGHT = 744, 107, 1112, 802
CX,CY = LEFT+WIDTH/2,TOP+HEIGHT/2
WHITE = "#f3f6ff"
MUTE = "#a3b8c9"
FOOTER = {"tr": "3D CANLANDIRMA     /     TEMSİLİ MODEL", "pl": "ANIMACJA 3D     /     MODEL POGLĄDOWY"}

VERTEX = """
#version 330
uniform mat3 camera;
uniform vec3 focus, shift;
uniform vec2 pixel;
uniform float angle;
in vec3 pos, norm, color, pivot;
in float metal, spin;
out vec3 N, rgb;
out float gloss;
void main(){
    float c=cos(angle*spin),s=sin(angle*spin);
    mat3 R=mat3(c,0.,-s,0.,1.,0.,s,0.,c);
    vec3 p=camera*(R*(pos-pivot)+pivot+shift-focus);
    N=camera*R*norm;
    rgb=color;
    gloss=metal;
    gl_Position=vec4(p.xy*pixel,-p.z*0.0001,1.);
}
"""
FRAGMENT = """
#version 330
in vec3 N, rgb;
in float gloss;
out vec4 outColor;
void main(){
    vec3 n=normalize(N);
    if(n.z<0.)n=-n;
    vec3 L=normalize(vec3(-.54,.72,.56));
    vec3 v=vec3(0.,0.,1.);
    vec3 r=reflect(-v,n);
    float diffuse=max(0.,dot(n,L));
    float spec=pow(max(0.,dot(n,normalize(L+v))),36.);
    float edge=pow(1.-n.z,3.);
    vec3 c=rgb*(.62+.49*diffuse+.10*n.y);
    c+=spec*(.17+.28*gloss)+edge*vec3(.11,.18,.19);
    c+=vec3(.08,.14,.18)*max(0.,dot(n,normalize(vec3(1.,.55,-.4))));
    c+=gloss*(.24*exp(-abs(r.x-.35)*9.)+.14*exp(-abs(r.y-.42)*7.)-.13);
    outColor=vec4(c,1.);
}
"""


def pose(shot,t):
    a,b = shot["camera"][0],shot["camera"][-1]
    yaw,elev,span,x,y,z = np.array(a)+(np.array(b)-a)*ease(t)
    return camera_matrix(yaw,elev),np.array([x,y,z]),HEIGHT/span,offsets(shot,t)


class Stage:
    def __init__(self,parts,scale):
        settings = {"backend":"egl"} if sys.platform=="linux" else {}
        self.ctx = c = gl.create_standalone_context(require=330,**settings)
        c.enable(gl.DEPTH_TEST)
        self.program = c.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
        self.meshes = {}
        for group in sorted({p.group for p in parts}):
            arrays = []
            for part in parts:
                if part.group!=group:
                    continue
                xyz = part.mesh
                n = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
                n /= np.maximum(1e-10,np.linalg.norm(n,axis=1)[:,None])
                color = np.array(list(bytes.fromhex(part.rgb[1:]))) / 255.
                flat = xyz.reshape(-1,3)
                constants = np.r_[color,part.pivot,part.metal,part.spin]
                arrays.append(np.column_stack([flat,n.repeat(3,axis=0),
                                               np.tile(constants,(len(flat),1))]))
            vbo = c.buffer(np.concatenate(arrays).astype("f4").tobytes())
            self.meshes[group] = c.vertex_array(self.program,[(vbo,"3f 3f 3f 3f 1f 1f",
                                                "pos","norm","color","pivot","metal","spin")])
        self.size = (round(WIDTH*scale),round(HEIGHT*scale))
        self.buffer = c.simple_framebuffer(self.size,components=4)
        self.target = c.simple_framebuffer(self.size,components=4,samples=4) if c.max_samples>=4 else self.buffer
        self.last = None

    def draw(self,shot,t,seconds):
        cam,focus,zoom,shifts = pose(shot,t)
        spin = shot.get("spin",0)*seconds*math.tau
        key = (shot["id"],spin,tuple(cam.flat),tuple(focus),zoom,tuple((k,tuple(v)) for k,v in shifts.items()))
        if key!=self.last:
            self.target.use()
            self.target.clear(0,0,0,0)
            p = self.program
            p["camera"].write(cam.T.astype("f4").tobytes())
            p["focus"].value = tuple(focus)
            p["angle"].value = spin
            p["pixel"].value = (zoom*2/WIDTH,zoom*2/HEIGHT)
            for group,mesh in self.meshes.items():
                if group in shot["show"]:
                    p["shift"].value = tuple(shifts.get(group,(0.,0.,0.)))
                    mesh.render(gl.TRIANGLES)
            if self.target!=self.buffer:
                self.ctx.copy_framebuffer(self.buffer,self.target)
            raw = self.buffer.read(components=4,alignment=1)
            self.image = Image.frombytes("RGBA",self.size,raw,"raw","RGBA",0,-1)
            self.last = key
        def screen(target,group):
            u,v,_ = cam @ (target+shifts.get(group,0)-focus)*zoom
            return CX+u,CY-v
        return self.image,screen


@lru_cache(maxsize=160)
def font(size,weight):
    f = ImageFont.truetype(str(WEB/"manrope.ttf"),size)
    f.set_variation_by_axes([weight])
    return f


class Design:
    def __init__(self,doc,parts,anchors):
        self.doc,self.anchors = doc,anchors
        opts = doc["render"]
        self.accent,self.warm = opts["accent"],opts["highlight"]
        self.s = opts["height"]/1080
        self.fps = opts["fps"]
        self.reveal = opts.get("reveal",.55)
        self.size = self.pt(1920,1080)
        self.stage = Stage(parts,self.s)
        w,h = self.size
        y,x = np.ogrid[0:1080:h*1j,0:1920:w*1j]
        glow = np.exp(-((x-1290)/538)**2-((y-477)/489)**2)
        base,light = (np.array(list(bytes.fromhex(c[1:]))) for c in opts.get("background",["#08111e","#1c333c"]))
        rgb = np.clip(base+glow[...,None]*light,0,255)
        self.bg = Image.fromarray(rgb.astype("uint8"))
        g = ImageDraw.Draw(self.bg,"RGBA")
        if opts.get("grid",True):
            for a in range(772,1856,48):
                g.line([self.pt(a,107),self.pt(a,909)],(171,219,243,12))
            for b in range(124,910,48):
                g.line([self.pt(744,b),self.pt(1856,b)],(171,219,243,12))
        for i in [0,1]:
            for j in [0,1]:
                a,b = LEFT+WIDTH*i,TOP+HEIGHT*j
                g.line([self.pt(a+24*(1-i*2),b),self.pt(a,b),self.pt(a,b+24*(1-j*2))],
                       "#527080",max(1,round(self.s*2)))
        g.line([self.pt(74,906),self.pt(695,906)],"#263c54")
        for k,r in enumerate([20,34,26]):
            g.rounded_rectangle([self.pt(78+k*13,57-r/2),self.pt(85+k*13,57+r/2)],3,self.accent)
        self.text(g,130,56,doc["brand"],30,WHITE,800)
        self.text(g,294,57,doc["series"]+"    /    "+doc["edition"],21,MUTE,700)
        self.text(g,1856,57,doc["subject"],22,WHITE,700,"rm")
        footer = opts.get("footer") or FOOTER.get(doc["audio"].get("language","tr"),FOOTER["tr"])
        self.text(g,78,867,footer,19,"#839eb3",700,limit=609)
        self.current = None

    def pt(self,x,y):
        return round(x*self.s),round(y*self.s)

    def text(self,g,x,y,msg,size,fill=WHITE,weight=650,anchor="lm",limit=None):
        msg = str(msg)
        sz = round(size*self.s)
        f = font(sz,weight)
        if limit and f.getlength(msg)>limit*self.s:
            sz = int(sz*limit*self.s/f.getlength(msg))
            if sz<16*self.s:
                raise ValueError(f"Metin çok uzun: {msg}")
            f = font(sz,weight)
        g.text(self.pt(x,y),msg,font=f,fill=fill,anchor=anchor)

    def layout(self,index,shot,caption,visible):
        base = self.bg.copy()
        g = ImageDraw.Draw(base)
        count = len(self.doc["shots"])
        self.text(g,78,170,f"{index+1:02d}    /    {shot['section']}",25,self.accent,800,limit=609)
        title = shot["title"].splitlines()
        for i,line in enumerate(title):
            self.text(g,74,275+i*93,line,81,WHITE,800,limit=626)
        y = 461 if len(title)>1 else 383
        for i,line in enumerate(shot["lines"]):
            if i>=visible:
                break
            color = self.accent if i==visible-1 else MUTE
            g.rounded_rectangle([self.pt(81,y-4),self.pt(100,y+4)],3,color)
            self.text(g,124,y,line,33,WHITE if i==visible-1 else "#ccdeeb",650,limit=565)
            y+=61
        if shot.get("note"):
            self.text(g,78,793,shot["note"],27,self.warm,750,limit=608)
        if shot.get("code"):
            for i,line in enumerate(shot["code"]):
                self.text(g,78,680+i*51,"›  "+line,30,self.accent,700,limit=609)
        if caption:
            self.text(g,960,988,caption,39,WHITE,650,"mm",1690)
        self.text(g,78,987,f"{index+1:02d}",23,self.accent,800)
        self.text(g,1856,987,f"{count:02d}",23,MUTE,800,"rm")
        g.rectangle([self.pt(0,1069),self.pt(1920,1080)],"#284355")
        return base

    def frame(self,index,frame):
        shot = self.doc["shots"][index]
        t,sec = frame/max(1,shot["frames"]-1),frame/self.fps
        caption = next((c["text"] for c in shot["cues"] if c["start"]<=sec<c["end"]),"")
        visible = len(shot["lines"]) if not self.reveal else min(len(shot["lines"]),1+int(sec/self.reveal))
        key = index,caption,visible
        if key!=self.current:
            self.layout_image = self.layout(index,shot,caption,visible)
            self.current = key
        img = self.layout_image.copy()
        model,screen = self.stage.draw(shot,t,sec)
        img.paste(model,self.pt(LEFT,TOP),model)
        g = ImageDraw.Draw(img)
        if "orientation" in shot:
            self.text(g,CX,151,shot["orientation"],25,WHITE,800,"mm")
            g.polygon([self.pt(CX,180),self.pt(CX-11,200),self.pt(CX+11,200)],self.accent)
        for label in shot.get("labels",[]):
            if t<label.get("after",.07):
                continue
            target = label["target"]
            group,xyz = self.anchors[target] if isinstance(target,str) else (label.get("group"),vec(target))
            x,y = screen(xyz,group)
            u,v = label["at"]
            color = self.warm if label.get("color")=="highlight" else self.accent
            if label.get("arrow"):
                sign = 1 if label["arrow"]=="cw" else -1
                angle = math.atan2(y-v,x-u)+sign*math.radians(108)
                radius = 138
                path = np.linspace(angle-sign*math.radians(216),angle,80)
                g.line([self.pt(x+radius*math.cos(a),y+radius*math.sin(a)) for a in path],
                       color,max(2,round(4*self.s)))
                def tip(r,a):
                    return self.pt(x+r*math.cos(a),y+r*math.sin(a))
                g.polygon([tip(radius,angle+sign*.12),tip(radius-10,angle-sign*.035),
                           tip(radius+10,angle-sign*.035)],color)
            width = max(124,font(round(26*self.s),800).getlength(label["text"])/self.s+40)
            start = u+math.copysign(width/2,x-u)
            g.line([self.pt(start,v),self.pt((start+x)/2,v),self.pt(x,y)],color,max(2,round(3*self.s)))
            g.ellipse([self.pt(x-8,y-8),self.pt(x+8,y+8)],color,"#0f2633",max(1,round(2*self.s)))
            g.rounded_rectangle([self.pt(u-width/2,v-25),self.pt(u+width/2,v+25)],round(10*self.s),color)
            self.text(g,u,v,label["text"],26,"#071522",800,"mm")
        g.rectangle([self.pt(0,1069),self.pt(1920*(shot["start"]+frame+1)/self.doc["frames"],1080)],self.accent)
        return img


def movie(design,out):
    opts = design.doc["render"]
    args = [ffmpeg(),"-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgb24",
            "-s","%dx%d"%design.size,"-r",str(design.fps),"-i","pipe:0","-i",str(out/"ses.m4a"),
            "-map","0:v","-map","1:a","-c:a","copy","-c:v","libx264","-pix_fmt","yuv420p",
            "-threads","2","-preset","veryfast","-crf","17","-movflags","+faststart",
            str(out/"bolum.mp4")]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        try:
            for index,shot in enumerate(design.doc["shots"]):
                print("Çiziliyor •",shot["id"],flush=True)
                for frame in range(shot["frames"]):
                    proc.stdin.write(design.frame(index,frame).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg dışa aktarımı başarısız")
