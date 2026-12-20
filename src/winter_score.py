"""Frame-accurate edit decisions and the original letter, sourced only once.
All shot ranges are inclusive-start, exclusive-end, at the negative's 60 Hz.
Each short cut is anchored to the end of the supplied 44.1 kHz recording."""
from pathlib import Path
import math, json, sys, re
from dataclasses import dataclass
from itertools import accumulate
P=Path(__file__).resolve().parents[1]
W=P/'render/winter';WEB=P/'web/winter'
D=P/'dist';FPS=60
FULL=10964
def beat(n):return max(0,round((n*60/132-.022)*60))
def voice():
    return [s.strip('*') for s in (P/'assets/wishes.md').read_text(encoding='utf-8-sig').strip().split('\n\n')]
TEXT=voice()
assert len(TEXT)==19 and sum(map(len,TEXT))==629
# Original commas / pauses after which the line is replaced on screen.
BREAKS=[
    [1], [1,2,3,4], [],
    [2,3,4,5,6], [],
    [1,2,3,4,5,6], [2],
    [1,2,3,4], [1,2,3],
    [2,3,4], [2], [1], [], [2], [2], [3], [], [], []
]
def lines(j):
    text=TEXT[j-1]
    phrases=[s for s in re.split('(?<=[，。！？])',text) if s]
    cuts=[0]+BREAKS[j-1]+[len(phrases)]
    a=[''.join(phrases[k:l]) for k,l in zip(cuts,cuts[1:]) if l>k]
    assert ''.join(a)==text,(j,a)
    return a
@dataclass(frozen=True)
class Cut:
    name:str
    n:int
    source:int=0
    kind:str=''
    maxlen:int=0
    def frame(self,local):
        idx=local+self.source
        return idx%self.maxlen if self.maxlen else idx

def full():
    film=[Cut('flight',352),Cut('bridge',224,63),Cut('mail',109,11),Cut('engine',219,4),
      Cut('arrival',210,0,'arrival'),Cut('arrival',100,210,'porch'),
      Cut('arrival',140,310,'chime'),Cut('arrival',390,450,'enter')]
    assert sum(k.n for k in film)==beat(64)
    film.extend([Cut('crown',144),Cut('lockets',180),Cut('fable',233),Cut('ribbon',205),Cut('timetable',165),
      Cut('gift0',210),Cut('sleepy',224),Cut('gift1',210)])
    # Match the white marshmallow to snow. Hold the last bell note long
    # enough to see the swing, then cut from the toy to the real carousel.
    film.extend([Cut('roll0',90),Cut('roll1',84)])
    assert sum(k.n for k in film)==beat(128)-1
    film.extend([Cut('cap',166),Cut('robin',134),Cut('bells',211),Cut('gift2',210),Cut('skate',214),
      Cut('wheel',160),Cut('gift3',270),Cut('pavilion',185),Cut('icing',196)])
    assert sum(k.n for k in film)==beat(192)
    # Arrive at the lit bakery on ‘随意走进的一家小店’. Save the steaming
    # cocoa close-up until the house behind the cup is actually complete.
    film.extend([Cut('drops',143),Cut('windows',169),Cut('biscuit',144),Cut('cocoa',159,12),Cut('illumination',258)])
    assert sum(k.n for k in film)==beat(224)
    film.extend([Cut('album',1091),Cut('hush',185),Cut('gift4',270),Cut('opening',199)])
    assert sum(k.n for k in film)==beat(288)
    # Finish the drawing of the star before moving through the same view
    # toward the warm windows on the line "有人可念，有家可归". Lake frame 479
    # precedes travelling frame 0, preserving both the phase and the lens.
    film.extend([Cut('lake',558,402,'constellation',480),Cut('aurora',315,0,'depart')])
    assert sum(k.n for k in film)==beat(320)
    film.extend([Cut('fireworks',1091,0,'finale',240)])
    assert sum(k.n for k in film)==beat(360)
    film.extend([Cut('home',230),Cut('signed',230),Cut('orb',687)])
    assert sum(k.n for k in film)==FULL
    return film
def short():
    # A separate edit: loop the flight from the first beat into the moving train.
    film=[Cut('flight',145,168),Cut('engine',109,48),Cut('mail',70,12),Cut('arrival',108,100,'arrival'),
      Cut('arrival',89,346,'chime'),Cut('arrival',211,607,'enter'),
      Cut('crown',86,18),Cut('fable',92,65),Cut('gift0',121,84),Cut('sleepy',95,72),
      Cut('gift1',84,118),Cut('drops',87,30),Cut('windows',89,33),Cut('roll1',84),Cut('cap',82,70),
      Cut('robin',80,47),Cut('gift2',83,122),Cut('wheel',75,61),Cut('gift3',91,157),Cut('pavilion',83,52),
      Cut('illumination',85,154),Cut('gift4',132,135),Cut('opening',86,1),Cut('aurora',109,74)]
    n=FULL-beat(288)-sum(k.n for k in film)
    film.extend([Cut('fireworks',n-210,0,'mini',240),Cut('orb',210,477)])
    return film
def parcel():
    # A complete five-present film, with each unwrapping played end to end.
    film=[Cut('arrival',109,0,'arrival'),Cut('arrival',86,349,'chime'),Cut('arrival',335,505,'enter')]
    film.extend([Cut('gift'+str(i),210 if i<3 else 270) for i in range(5)])
    film.append(Cut('fireworks',FULL-beat(316)-sum(k.n for k in film),0,'gifts',240))
    return film
def lights():
    # 328th beat through the last note. The two concert views have their
    # own programme. Directly rendered by winter_concert.py.
    frames=[]
    prev=beat(328)
    for stop,name,offset in [
        (4,'arrival',335),(12,'court',0),(16,'arrival',100),(20,'colonnade',0),
        (28,'choir',0),(32,'crown',0),(36,'avenue',0),(44,'choir',0),
        (48,'colonnade',0),(58,'court',0),(0,'choir',0)]:
        end=beat(328+stop) if stop else FULL
        key='arrival' if name=='arrival' else 'light_'+name
        frames.append(Cut(key,end-prev,offset,'festival' if not stop else 'concert'))
        prev=end
    return frames
def midnight():
    # 23:59:45 on the first frame. The first bloom falls exactly at frame
    # 900, on the downbeat in the supplied music. No playback-rate changes.
    film=[Cut('bridge',136,140),Cut('aurora',164,83),Cut('chimes',600),
          Cut('light_choir',600),Cut('light_court',190),Cut('light_choir',FULL-beat(360)-790)]
    assert sum(c.n for c in film)==FULL-beat(360)+900
    return film
TITLES={'full':'圣诞庄园_星夜典藏版','short':'圣诞庄园_星夜精剪','parcel':'圣诞庄园_五份礼物','lights':'圣诞庄园_为你亮灯','midnight':'圣诞庄园_零点见'}
def timeline(which):
    return {'full':full,'short':short,'parcel':parcel,'lights':lights,'midnight':midnight}[which]()
def length(which):return sum(c.n for c in timeline(which))
def movie_time(frame):
    ms=round(frame*1000/FPS);s,ms=divmod(ms,1000);m,s=divmod(s,60);h,m=divmod(m,60)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
def subs(which):
    n=length(which);out=[]
    def group(begin,end,parts,style='line'):
        tokens=[(j,line) for j in parts for line in lines(j)]
        weights=[max(7.5,len(line)-.7*line.count('，')+(2 if line.endswith('。') else .8))**.878 for j,line in tokens]
        bounds=[begin]+[round(begin+(end-begin)*w/sum(weights)) for w in accumulate(weights)]
        for idx,(j,line) in enumerate(tokens):
            a,b=bounds[idx:idx+2]
            out.append((a,b,line,style,j))
    if which=='full':
        for s,e,parts in [
           (32,beat(54),[1,2,3]),(beat(54),beat(155),[4,5,6]),
           (beat(155),beat(208),[7,8]),(beat(208),beat(269),[9,10]),
           (beat(269),beat(308),[11,12,13]),(beat(308),beat(332),[14,15]),
           (beat(332),beat(360),[16]),(beat(360),10108,[17]),
           (10277,10551,[18]),(10565,n-20,[19])
        ]:group(s,e,parts,'sign' if 19 in parts else 'salute' if 16 in parts or 18 in parts else 'line')
        assert ''.join(k[2] for k in out)==''.join(TEXT)
    elif which=='midnight':
        out.extend([(0,136,'这一年，你辛苦了。','salute',0),
                    (136,300,'最后十秒，为自己许个愿吧。','salute',0)])
        group(902,1070,[18],'salute')
        group(1078,1401,[14]);group(1409,1705,[15])
        group(1730,n-22,[19],'salute')
    elif which=='parcel':
        group(20,501,[1,3]);group(531,1237,[14,15])
        group(1240,1772,[16]);group(1782,2000,[17])
        group(2002,2170,[18],'salute');group(2178,n-16,[19],'salute')
    elif which=='lights':
        group(12,327,[1]);group(338,705,[11])
        group(718,987,[14]);group(987,1288,[15])
        group(1296,1612,[17]);group(1620,1770,[18],'salute')
        group(1776,n-13,[19],'salute')
    else:
        group(14,439,[1,3]);group(447,1040,[5,7])
        group(1053,1363,[11]);group(1370,2002,[14,15])
        group(2012,2576,[16]);group(2591,2748,[17]);group(2754,2900,[18],'salute');group(2908,n-15,[19],'sign')
    return out
def write(which):
    (D/'字幕').mkdir(exist_ok=True,parents=True)
    subtitle='\n'.join(f'{i+1}\n{movie_time(a)} --> {movie_time(b)}\n{txt}\n' for i,(a,b,txt,_,_) in enumerate(subs(which)))
    (D/'字幕'/(TITLES[which]+'.srt')).write_text(subtitle,encoding='utf-8-sig')
if __name__=='__main__':
    for w in ['full','short','parcel']:
        graph=timeline(w)
        print(w,len(graph),length(w),length(w)/60,[(k.name,k.n) for k in graph[-3:]])
        for a,b,txt,style,j in subs(w):
            if w=='full':print(f'{j:02} {a/60:5.1f} {round((b-a)/60,1)} {len(txt)} {txt}')
        if 'save' in sys.argv:write(w)
