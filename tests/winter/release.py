"""Verify the ZIP, unpack into a fresh path, and retest that exact file: page.
Each verification logs independently. All must pass for release.
python -u tests/winter/release.py --media --browser
"""
import subprocess as sp,json,sys,zipfile,hashlib,time,os
from pathlib import Path
P=Path(__file__).resolve().parents[2];QA=P/'tests/winter';D=P/'dist'
sys.path.insert(0,str(P/'src'))
from web_media import SHOTS,check
from scan_web_clips import scan,issues
from package_estate import sha,listed,NAME,ENTRY
def unpack():
    archive=D/(NAME+'.zip')
    stamp=sha(archive)
    root=QA/'release'/stamp[:15]
    root.mkdir(exist_ok=True,parents=True)
    leaves=json.loads((QA/'portable_manifest.json').read_text(encoding='utf8'))
    with zipfile.ZipFile(archive)as zf:
        paths=zf.namelist()
        assert len(paths)==len(leaves) and set(paths)=={NAME+'/'+k for k in leaves}
        assert all((root/f).resolve().is_relative_to((root/NAME).resolve()) for f in paths)
        assert zf.testzip() is None
        zf.extractall(root)
    folder=root/NAME;entry=folder/ENTRY
    assert {f.relative_to(folder).as_posix() for f in folder.rglob('*') if f.is_file()}==set(leaves)
    for k,item in leaves.items():
        dest=(folder/k).resolve()
        assert dest.is_file() and dest.stat().st_size==item['size'] and sha(dest)==item['sha256'],k
        assert item['sha256']==sha(D/NAME/k),k
    assert sha(folder/'audio/star.m4a')==sha(P/'audio/star.m4a')
    for i in range(8):
        name='user_%02d.png'%(i+1)
        assert sha(folder/'pictures'/name)==sha(P/'assets/user'/name),name
    data=dict(zip=archive.name,sha256=stamp,bytes=archive.stat().st_size,files=len(leaves),entry=entry.as_uri())
    assert len(listed(folder/'winter/rail.js'))==720
    assert set(SHOTS)==set(listed(folder/'winter/media.js'))==set(listed(folder/'winter/compat.js'))
    print('Verified extraction',data,flush=True)
    (QA/'release/latest.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    return data,root
def media(root):
    folder=root/NAME/'winter';r={};pixels={};problems={}
    for name in SHOTS:
        print('Checking both streams',name,SHOTS[name],flush=True)
        for ext,codec in [('mp4','h264'),('webm','vp9')]:
            path=folder/(name+'.'+ext)
            check(path,name,codec)
            pixels[path.name]=sample=scan(path,name)
            if issues(sample):problems[path.name]=issues(sample)
        (root/'web_pixels.json').write_text(json.dumps(pixels,indent=2),encoding='utf8')
        r[name]=SHOTS[name]
    (root/'web_movies.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    assert not problems,problems
    return dict(count=len(r),frames_per_format=sum(r.values()),decoded_tracks=len(pixels),
                reference_frames_per_track=5,comparison='Five frames against original render, all frames decoded')
def browsers(root,link,short=False):
    suites=[
        ('full',P/'tests/verify_web_full.py'),('arrival',QA/'arrival.py'),
        ('compatibility',QA/'compatibility.py','native','vp9','still','blocked'),
        ('edge',QA/'compatibility.py','edge','native'),
        ('night',QA/'night_walk.py'),('fair',QA/'fair.py'),
        ('palace',QA/'palace.py','complete'),('memories',QA/'memories.py'),
        ('hangers',QA/'hangers.py'),('album',QA/'album_offline.py'),
        ('book',QA/'bound.py','personal'),
        ('post',QA/'post_offline.py'),('fireworks',QA/'fireworks_offline.py'),
        ('quiet',QA/'fireworks_offline.py','software'),
        ('globe',QA/'keepsake_offline.py'),('gift',QA/'music_card.py'),
        ('tree',QA/'holiday_print.py'),('clock',QA/'carillon.py'),('window',QA/'window_offline.py'),
        ('playback',QA/'playback.py','full')
    ]
    if short:suites=[s for s in suites if s[0] in ('full','compatibility','night','fair','album','globe','playback')]
    report={};out=root/'browser';out.mkdir(exist_ok=True)
    for name,script,*args in suites:
        start=time.monotonic();log=out/(name+'.log')
        cmd=[sys.executable,'-u',str(script),link,*args]
        with log.open('wb') as stream:
            try:rc=sp.run(cmd,stdout=stream,stderr=sp.STDOUT,cwd=P,timeout=275,env={**os.environ,'PYTHONUTF8':'1'}).returncode
            except sp.TimeoutExpired:rc=-10
        elapsed=round(time.monotonic()-start,2)
        report[name]=dict(exit_code=rc,elapsed=elapsed)
        (out/'results.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        print('PASS' if not rc else 'FAIL',name,elapsed,flush=True)
        if rc:print(log.read_text(encoding='utf8',errors='replace')[-740:],flush=True)
    return report
if __name__=='__main__':
    data,root=unpack()
    if '--media' in sys.argv:data['media']=media(root)
    if '--browser' in sys.argv:data['browser']=browsers(root,data['entry'],'--short' in sys.argv)
    (root/'check.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(root,flush=True)
    assert all(not x['exit_code'] for x in data.get('browser',{}).values()),data.get('browser',{})
