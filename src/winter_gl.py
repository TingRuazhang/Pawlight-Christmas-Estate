"""Optical finishing pass for the 1080/60 negative. No motion interpolation:
the camera, keys, ribbons, paper and snow are sampled at the output rate.
The first pass extracts a soft highlight pyramid; a second block draws actual
light sources (small near/far flakes, haze, the train vent and fireworks).
Typesetting is done in a final pass so that letterforms stay perfectly sharp.
"""
from pathlib import Path
import math,struct,subprocess
from functools import lru_cache
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
import moderngl as gl
from winter_score import W,P,WEB,subs,length
from math import sin,cos,pi,exp,sqrt
VW,VH=1920,1080

def sat(x):return min(1,max(0,x))
def smooth(a,b,t):
    v=sat((t-a)/(b-a))
    return v*v*(3-2*v)

class Sparks:
    def __init__(self,cut):
        p=W/'fx';p.mkdir(exist_ok=True)
        path=p/(cut.kind+'_'+str(cut.n)+'.bin')
        js=P/'src/sky_stream.cjs'
        source=[WEB/'finale.js',js]
        if cut.kind=='herd':source.extend([WEB/'constellations.js',WEB/'starscore.js'])
        if not path.exists() or path.stat().st_mtime<max(f.stat().st_mtime for f in source):
            tmp=path.with_suffix('.next')
            subprocess.run(['node',js,cut.kind,str(cut.n),tmp],check=True)
            tmp.replace(path)
        self.unpack(path,cut.n)
    def unpack(self,path,nframes):
        self.data=np.memmap(path,dtype='uint8',mode='r')
        self.offset=[]
        ptr=0
        for i in range(nframes):
            n,night,t=struct.unpack_from('<Iff',self.data,ptr)
            self.offset.append((night,t,ptr+12,n*8))
            ptr+=12+n*32
        assert ptr==len(self.data)
    def frame(self,i):
        night,t,j,l=self.offset[i]
        return night,t,np.frombuffer(self.data,dtype=np.float32,count=l,offset=j).reshape(-1,8)

FULL_VERT="""#version 330
out vec2 uv;
void main(){
  vec2 p=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);
  gl_Position=vec4((p*2.-1.),0.,1.);uv=p;
}"""
PREFILTER="""#version 330
in vec2 uv;out vec4 outColor;
uniform sampler2D principal;
uniform sampler2D still;
uniform float night;
void main(){
  vec3 c=mix(texture(principal,uv).rgb,texture(still,uv).rgb,night);
  float q=dot(c,vec3(.252,.668,.08));
  outColor=vec4(c*smoothstep(.57,.98,q),1.);
}"""
FINISH="""#version 330
in vec2 uv;out vec4 outColor;
uniform sampler2D principal,still,flares;
uniform float night,exposure,glow,warm,falloff,shadow_lift,bear_fill_strength;
uniform vec2 bear_fill_center;
void main(){
  vec3 c=mix(texture(principal,uv).rgb,texture(still,uv).rgb,night);
  vec3 a=textureLod(flares,uv,1.2).rgb;
  vec3 b=textureLod(flares,uv,3.8).rgb;
  vec3 d=textureLod(flares,uv,5.5).rgb;
  vec3 halo=.38*a+.51*b+.36*d;
  float lum=dot(c,vec3(.253,.675,.072));
  vec3 dark=vec3(.94,1.01,1.048);
  vec3 high=vec3(1.015,1.0,.965)+warm*vec3(.011,.0,-.013);
  c*=mix(dark,high,smoothstep(.02,.65,lum));
  c=vec3(lum)+(c-vec3(lum))*1.033;
  c=(c-.345)*1.028+.345;
  c+=shadow_lift*(1.-smoothstep(.02,.38,lum))*vec3(1.0,.92,.78);
  float bear_fill=1.-smoothstep(70.,185.,distance(uv*vec2(1920.,1080.),bear_fill_center));
  c+=bear_fill_strength*bear_fill*vec3(1.0,.93,.80);
  c+=mix(vec3(.011,.017,.024),vec3(.006,.001,.004),warm)*(1.-smoothstep(.032,.38,lum));
  c+=glow*halo*vec3(1.,.823,.68)*(1.-c*.63);
  c+=.072*max(vec3(0.),c-a)*smoothstep(.11,.76,lum)*(1.-smoothstep(.55,1.,lum));
  vec2 q=(uv-.5)*vec2(1.05,1.);
  c*=exposure*(1.-falloff*smoothstep(.16,.535,dot(q,q)));
  c-=max(vec3(0.),c-.91)*.27;
  outColor=vec4(c,1.);
}"""
BEAD_VERT="""#version 330
in vec3 pos;
in vec3 color;
in vec2 kind;
out vec2 xy;
out vec3 light;
flat out float mode;
void main(){
  vec2 d=vec2((gl_VertexID&1)==0?-1.:1.,(gl_VertexID&2)==0?-1.:1.);
  vec2 pt=pos.xy+d*pos.z*.5*vec2(1.,kind.y);
  gl_Position=vec4(pt/vec2(960.,540.)-vec2(1.),0.,1.);
  xy=d;light=color;mode=kind.x;
}"""
BEAD_FRAG="""#version 330
in vec2 xy;
in vec3 light;
flat in float mode;
out vec4 outColor;
void main(){
 vec2 q=abs(xy);
 float r=dot(q,q);
 float f=mode<.5?exp(-6.3*r):.34*exp(-3.9*r)+.82*exp(-11.1*r);
 if(mode>1.5)f=exp(-81.*r)+.88*exp(-min(q.x,q.y)*27.)*exp(-1.6*r);
 if(mode>2.5)f=1.-smoothstep(.035,.87,r);
 if(mode>3.5)f=(.68+.21*smoothstep(.086,.575,r))*(1.-smoothstep(.494,1.,r));
 if(mode>4.5)f=exp(-3.4*r)*(.8+.133*sin(xy.x*12.+sin(xy.y*5.))+.065*sin(xy.y*19.7));
 outColor=vec4(light*f,1.);
}"""
LOWER="""#version 330
in vec2 uv;out vec4 outColor;
uniform sampler2D film,letter;
uniform float opacity,shade,ending;
uniform vec2 centre,dims;
void main(){
 vec3 c=texture(film,uv).rgb;
 float drop=smoothstep(.702,1.,uv.y);
 vec2 p=(uv*vec2(1920.,1080.)-centre)/dims+.5;
 c=mix(c,c*vec3(.352,.307,.33),drop*shade);
 if(opacity>0.){
   if(min(p.x,p.y)>=0. && max(p.x,p.y)<1.){
     vec4 ink=texture(letter,p);c=mix(c,ink.rgb,ink.a*opacity);
   }
 }
 outColor=vec4(c*ending,1.);
}"""
@lru_cache(maxsize=10)
def letterfont(style,size):
    fonts=Path('C:/Windows/Fonts')
    path=fonts/('STXINGKA.TTF' if style!='line' else 'NotoSerifSC-VF.ttf')
    f=ImageFont.truetype(str(path),size)
    if style=='line':
        f.set_variation_by_axes([575])
    return f
@lru_cache(maxsize=86)
def lettering(txt,style):
    # A printable line of type. No premultiplied edge around the light ink.
    ss=3
    # The original captions were difficult to read on phones. Increase the
    # raster size while keeping the same placement and visual treatment.
    pt={'line':45,'salute':59,'sign':54}[style]*ss
    kern={'line':3,'salute':4,'sign':3}[style]*ss
    face=letterfont(style,pt)
    widths=[face.getlength(ch) for ch in txt]
    total=sum(widths)+(len(txt)-1)*kern
    w=(int(total/ss)+270)//2*2
    im=Image.new('RGBA',(w*ss,142*ss))
    dd=ImageDraw.Draw(im);x=(w*ss-total)*.5
    def jewel(x0,sg):
        copper=(238,197,122,227)
        y=71*ss
        for k in range(10):
            dd.line((x0+sg*(20+k*5)*ss,y,x0+sg*(25+k*5)*ss,y),fill=(*copper[:3],int(200*(1-k/10))),width=ss)
        dd.polygon([(x0-5.3*ss,y),(x0,y-7*ss),(x0+5.3*ss,y),(x0,y+7*ss)],fill=copper)
        dd.ellipse((x0+sg*14*ss-2*ss,y-2*ss,x0+sg*14*ss+2*ss,y+2*ss),fill=copper)
    if style!='sign':
        jewel(x-29*ss,-1)
        jewel(x+total+29*ss,1)
    for i,(ch,advance) in enumerate(zip(txt,widths)):
        dd.text((x,68*ss),ch,font=face,anchor='lm',fill=(255,248,225,255) if style=='line' else (255,231,176,255),
                 stroke_width=1 if style=='line' else 0,stroke_fill=(245,223,187,255))
        x+=advance+kern
    a=im.getchannel('A')
    ink=Image.new('RGBA',im.size,(26,12,16,0))
    soft=a.filter(ImageFilter.GaussianBlur(radius=6.5*ss)).point(lambda v:min(236,round(v*3.1)))
    dark=a.filter(ImageFilter.GaussianBlur(radius=1.86*ss)).point(lambda v:min(245,round(v*1.76)))
    halo=Image.new('RGBA',im.size,(7,8,17,0));halo.putalpha(soft)
    shadow=Image.new('RGBA',im.size,(24,11,15,0));shadow.putalpha(dark)
    ink.alpha_composite(halo,(0,ss*2));ink.alpha_composite(shadow,(0,ss*2));ink.alpha_composite(im)
    return ink.resize((w,142),Image.Resampling.LANCZOS)
def tex(ctx,size,n=3,src=None):
    v=ctx.texture(size,n,data=src,alignment=1)
    v.repeat_x=v.repeat_y=False
    v.filter=(gl.LINEAR,gl.LINEAR)
    return v

class Laboratory:
    def __init__(self,clear,which):
        self.which=which;self.n=length(which);self.cues=subs(which)
        self.line_end=max(b for a,b,_,style,j in self.cues if style!='sign' and not (self.which=='full' and j==18))
        self.ctx=ctx=gl.create_standalone_context(require=330)
        print('Grading on',ctx.info['GL_RENDERER'],flush=True)
        self.program=[];self.plane=[]
        for src in [PREFILTER,FINISH,LOWER]:
            sh=ctx.program(vertex_shader=FULL_VERT,fragment_shader=src)
            self.program.append(sh);self.plane.append(ctx.vertex_array(sh,[]))
        self.negative=tex(ctx,(VW,VH));self.negative.swizzle='BGR1'
        self.clear=tex(ctx,(VW,VH),3,clear);self.clear.swizzle='BGR1'
        self.halo=tex(ctx,(VW//2,VH//2))
        self.mid=tex(ctx,(VW,VH));self.screen=tex(ctx,(VW,VH))
        self.cut=ctx.framebuffer([self.mid]);self.haze=ctx.framebuffer([self.halo])
        self.last=ctx.framebuffer([self.screen])
        self.pb=ctx.program(vertex_shader=BEAD_VERT,fragment_shader=BEAD_FRAG)
        self.buf=ctx.buffer(reserve=32768*32,dynamic=True)
        self.splats=ctx.vertex_array(self.pb,[(self.buf,'3f 3f 2f /i','pos','color','kind')])
        self.printed=None;self.paste=tex(ctx,(1,1),4,b'\0\0\0\0')
        for k in range(2):
            v=self.program[k];v['principal']=0;v['still']=1
        self.program[1]['flares']=2
        self.program[2]['film']=3;self.program[2]['letter']=4

    def frame(self,source,cut,i,frame,night,parts,energy=.32,caption=True):
        ctx=self.ctx;p0,p1,p2=self.program
        self.negative.write(source,alignment=1);self.negative.use(0);self.clear.use(1)
        self.haze.use();p0['night']=night
        self.plane[0].render(gl.TRIANGLES,vertices=3)
        self.halo.build_mipmaps(0,7);self.halo.use(2)
        self.cut.use();p1['night']=night
        warm=cut.name in {'sleepy','hush','home','album','opening','signed','cocoa','drops','biscuit','icing','windows','timetable','fable','ribbon','crown','lockets'} or cut.name.startswith('gift')
        paper=cut.name in ('signed','opening','album')
        if cut.name=='chimes':warm=True
        p1['warm']=float(warm)
        p1['glow']=(.032 if paper else .174 if warm else .224)+.018*energy
        p1['exposure']=1.022 if paper else 1.034 if warm else 1.053
        p1['shadow_lift']=.072 if cut.name in ('sleepy','gift1') else 0.0
        p1['bear_fill_center']=(620.0,280.0)
        p1['bear_fill_strength']=.055 if cut.name=='sleepy' else 0.0
        if cut.name in ('sleepy','gift1'):
            p1['exposure']=1.047
        if cut.name=='illumination' or cut.name.startswith('light_'):
            p1['glow']=.127+.012*energy
            p1['exposure']=1.014
        p1['falloff']=.12 if paper else .152
        self.plane[1].render(gl.TRIANGLES,vertices=3)
        ctx.enable(gl.BLEND);ctx.blend_func=gl.ONE,gl.ONE
        for data in parts:
            if len(data):
                self.buf.write(np.ascontiguousarray(data,dtype='f4'))
                self.splats.render(gl.TRIANGLE_STRIP,vertices=4,instances=len(data))
        ctx.disable(gl.BLEND)
        self.last.use();self.mid.use(3)
        opacity=0.;shade=0.;y=975.
        if caption:
            # Keep the grade continuous across adjacent subtitle cues.
            shade=(1.03 if paper else .872)*smooth(0,20,frame)*(1.-smooth(self.line_end-7,self.line_end+15,frame))
            if self.which=='midnight':
                shade*=1.-smooth(276,300,frame)+smooth(900,927,frame)
            for a,b,txt,style,_ in self.cues:
                if frame<a or frame>=b:continue
                ease=10 if style=='line' else 16
                opacity=smooth(a,a+ease,frame)*(1-smooth(b-ease,b,frame))
                if (txt,style)!=self.printed:
                    card=lettering(txt,style)
                    self.paste.release()
                    self.paste=tex(ctx,card.size,4,card.tobytes())
                    self.printed=(txt,style)
                y=313. if style=='sign' else 985 if cut.name=='album' else 972
                if cut.name=='orb' and style=='salute':
                    y=118.+151.*smooth(0,249,i)
                    shade=0.
                y+=3.5*(1-smooth(a,a+15,frame))
                break
        self.paste.use(4)
        p2['centre']=(960.,y);p2['dims']=self.paste.size
        p2['opacity']=opacity;p2['shade']=shade
        p2['ending']=1.-.219*smooth(self.n-54,self.n-1,frame)
        self.plane[2].render(gl.TRIANGLES,vertices=3)
        return self.last.read(components=3,alignment=1)

