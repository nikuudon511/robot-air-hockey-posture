"""One real replay. No interpolation of states. 12 ms/frame, 30 fps output."""
import os
os.environ.setdefault('MUJOCO_GL','egl')
import forward_play as run
from PIL import Image,ImageDraw,ImageFont
import numpy as np,subprocess,sys
run.init()
l=run.l
row,frames,events,_=l.play((490000,'S1040','S0'),True)
print(row[:10],events,flush=True)
assert row[6]==5 and len(frames)==501
np.savetxt("video/replay.csv",np.array(frames),delimiter=',',header='ms,'+','.join(['q%d'%i for i in range(1,22)]+['puck_vx','puck_vy']))
m,d=l.m,l.d
cam=l.mj.MjvCamera()
cam.distance=2.21
cam.elevation=-38
cam.azimuth=90
cam.lookat[:]=[0,0,.24]
m.vis.global_.offwidth=1900
m.vis.global_.offheight=860
def get(t,renderer):
    fr=frames[t//12]
    assert fr[0]==t
    d.qpos[:]=fr[1:-2]
    l.mj.mj_forward(m,d)
    renderer.update_scene(d,camera=cam)
    renderer.scene.flags[l.mj.mjtRndFlag.mjRND_REFLECTION]=0
    return Image.fromarray(renderer.render())
with l.mj.Renderer(m,860,1900) as renderer:
    for t in (0,1200,1680):
        name='match.png' if t==1680 else f'match{t}.png'
        get(t,renderer).save('report/fig/'+name)
if '--stills' in sys.argv:sys.exit()
W,H=1280,720
ff=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1280x720','-pix_fmt','rgb24','-r','30','-i','-','-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','video/SpaceR_Forward_40mm.mp4'],stdin=subprocess.PIPE)
ft=lambda s: ImageFont.truetype('DejaVuSans.ttf',s)
F,S=ft(26),ft(21)
with l.mj.Renderer(m,576,1280) as renderer:
    for fr in frames[:-1]:
        t=fr[0]
        a=Image.new("RGB",(W,H),'#111b29')
        a.paste(get(t,renderer),(0,72))
        c=ImageDraw.Draw(a)
        c.text((32,20),'SpaceR    /    Elbow +40 mm',font=F,fill='white')
        c.text((1248,20),'Baseline    /    SpaceR',font=F,fill='white',anchor='ra')
        c.text((640,19),'%.3f s'%(t/1000),font=F,anchor='ma',fill='white')
        c.text((32,672),'MuJoCo    /    Balanced self-play    /    Seed 490000',font=S,fill='white')
        c.text((1248,672),'0.36x speed    /    6 s episode',font=S,fill='white',anchor='ra')
        c.rectangle((0,648,W*t/6000,650),fill='white')
        ff.stdin.write(a.tobytes())
ff.stdin.close()
assert ff.wait()==0
