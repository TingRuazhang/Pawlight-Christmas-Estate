"""Trace foreground pine vertices onto the image and frame planes in Blender.
Run in Blender with -- fable 1920 21 cpu check 1. Last argument = frame step.
No rendering and no dependency on the video encoding or on 2-D masks.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from winter_closeups import *
import winter_closeups as rig

def verts(o):
    data=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',data)
    return data.reshape(-1,3)
def xyz(mat,points):
    m=np.asarray(mat,dtype=np.float32)
    return np.einsum('ij,sj->si',m[:3,:3],points)+m[:3,3]
def fixed():
    # Static pine on the tree near the frames, e.g. tips from the central leader.
    out=[]
    # Mountain firs live in off-scene instance collections. Their contents
    # are in prototype coordinates, far away on the other side of the glass.
    for o in C.scene.objects:
        if o.type!='MESH' or not o.data.name.startswith('Balsam sprig') or o.parent is not None:continue
        p=o.location
        if p.y>3 or p.y<-.32 or abs(p.x)>2.17 or p.z>4.4 or p.z<.31:continue
        a=xyz(o.matrix_basis,verts(o))
        if a[:,1].min()<1.64 and a[:,2].max()>1.13:
            out.append(a[(a[:,1]<1.64)&(a[:,2]>1.13)])
    return np.concatenate(out)
def geometry():
    groups=[]
    for pivot,*_ in T.frames:
        group=[xyz(o.matrix_basis,verts(o)) for o in pivot.children if 'hanger_sprig' in o]
        assert len(group)==3
        bow,=[o for o in pivot.children if o.name.startswith('Bow')]
        pieces=[xyz(bow.matrix_basis@o.matrix_basis,verts(o)) for o in bow.children if o.type=='MESH']
        assert len(pieces)>=5
        group.extend(pieces)
        groups.append(np.concatenate(group))
    return groups
def probe(cut,step):
    g=geometry();n=390 if cut=='entry' else shots[cut];result={}
    for frame in sorted(set(list(range(0,n,step))+[n-1])):
        t=frame/(n-1)
        if cut=='entry':
            from entry import origin,K,insidecamera
            u=(450+frame)*.4
            T.arriving_photos(u)
            p,a,lens,*_=insidecamera(u)
            camera((V(p)-origin)/K,(V(a)-origin)/K,lens)
        else:
            T.setphotos([1]*8,12.4+t*n/60)
            aim_lens(cut,t*.58+.42*sm(t))
        eye=C.cam.location.copy()
        view=C.cam.matrix_basis.inverted()
        focal=C.cam.data.lens*1920/36
        world=[xyz(f[0].matrix_basis,p) for f,p in zip(T.frames,g)]+[static]
        all_verts=np.concatenate(world)
        labels=np.repeat(np.arange(len(world)),[len(q) for q in world])
        v=xyz(view,all_verts)
        screen=(np.abs(v[:,0])*focal < -v[:,2]*960)&(np.abs(v[:,1])*focal < -v[:,2]*540)
        all_verts=all_verts[screen];labels=labels[screen]
        for j,(pivot,swivel,_,_,pic) in enumerate(T.frames):
            plane=(pivot.matrix_basis@swivel.matrix_basis).inverted()
            origin=np.asarray(plane@eye)
            if origin[1]>=-.08:continue
            local=xyz(plane,all_verts)
            front=(local[:,1]<-.069)&(local[:,1]>origin[1])
            if not np.any(front):continue
            a=local[front]
            depth=(-.072-origin[1])/(a[:,1]-origin[1])
            x=origin[0]+(a[:,0]-origin[0])*depth
            z=origin[2]+(a[:,2]-origin[2])*depth
            box=(np.abs(x)<pic['fw']*.5+.007)&(np.abs(z)<pic['fh']*.5+.007)
            if not np.any(box):continue
            ids=labels[front]
            for i in np.unique(ids[box]):
                hit=box&(ids==i)
                inside=hit&(np.abs(x)<pic['pw']*.5)&(np.abs(z-.002)<pic['ph']*.5)
                key=f'hanger {i} on {j}'
                record=result.setdefault(key,{'count':0,'first':frame,'last':frame,'pic':0,'border':0,'intrusion':0,'zmin':9,'zmax':-9})
                record['count']+=1
                record['last']=frame
                record['pic']=max(record['pic'],int(inside.sum()))
                record['border']=max(record['border'],int(hit.sum()))
                record['intrusion']=max(record['intrusion'],round(float(z[hit].max()+pic['fh']*.5),5))
                record['zmin']=min(record['zmin'],round(float(z[hit].min()),5))
                record['zmax']=max(record['zmax'],round(float(z[hit].max()),5))
    print(cut,result,flush=True)
    return result
reset()
static=fixed()
print('fixed fir vertices',len(static),'moving',sum(len(q) for q in geometry()),flush=True)
checks={q:probe(q,int(args()[5])) for q in shot.split(',')}
dst=P/'tests'/'winter'/f'{rig.dir}.json'
dst.write_text(json.dumps(checks,indent=2),encoding='utf-8')
if len(args())>6 and args()[6]=='check':assert not any(checks.values()),checks

