"""Plan view of the first rescued serve by ID. Every time sample comes from MuJoCo."""
import os,sys,subprocess
import numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
df=pd.read_csv('data/contacts.csv',float_precision='round_trip')
idx=pd.read_csv('results/gained_contacts.csv').serve.min()
frames=[]
for mm in [0,40]:
    b=df[(df.serve==idx)&(df.offset_mm==mm)].iloc[0].to_dict()
    name='video/serve%d_%d.csv'%(idx,mm)
    if '--simulate' in sys.argv:
        import replay
        trace=[]
        replay.run((b,1.5),trace)
        pd.DataFrame(trace,columns='ms mallet_x mallet_y puck_x puck_y s'.split()).to_csv(name,index=False)
    t=pd.read_csv(name).values
    assert np.allclose(t[int(b['contact_ms']),1:5],[b[k] for k in ['mx','my','px','py']])
    frames.append((b,t))
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-s','1280x720','-pix_fmt','rgb24','-r','30','-i','-','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart','video/Matched_Serve_34.mp4'],stdin=subprocess.PIPE)
ink='#142335';accent='#ab491d';blue='#204974';grey='#637384'
def font(size,b=False):return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',size)
H=font(29,True);T=font(23,True);L=font(20);S=font(17);M=font(18,True)
def make(k):
    im=Image.new('RGB',(1280,720),'white');c=ImageDraw.Draw(im)
    def label(x,y,t,f=L,col=ink,a='la'):c.text((x,y),t,font=f,fill=col,anchor=a)
    label(38,18,'One incoming puck, two ready postures',H)
    label(1240,22,'Set A   /   Serve %d   /   %04d ms'%(idx,k),T,ink,'ra')
    c.line((38,69,1242,69),'#a2b1c2',2)
    for i,(b,trace) in enumerate(frames):
        ox=38+i*626
        end=len(trace);j=min(k,end-1);row=trace[j];th=int(b['contact_ms'])
        label(ox,83,['Baseline','Elbow +40 mm'][i],T,blue)
        label(ox+576,85,'Target   y = %.0f mm'%(b['target']*1000),S,grey,'ra')
        def xy(x,y):return (ox+10+(x+1)*470,140+(.52-y)*470)
        def pair(x,y):return xy(x,y)
        c.rectangle([xy(-.974,.519),xy(.18,-.519)],fill='#f2f5f8',outline=grey,width=2)
        c.line([xy(0,.519),xy(0,-.519)],fill=ink,width=2)
        label(xy(0,0)[0],114,'Centre line',S,ink,'ma')
        for s in np.arange(-.50,.50,.032):c.line([xy(-.94,s),xy(-.94,s+.018)],grey,1)
        for t in np.arange(-.93,-.42,.031):c.line([xy(t,b['target']),xy(t+.018,b['target'])],blue,1)
        for ix,col,r in [(1,blue,.04815),(3,accent,.03165)]:
            if j:c.line([xy(x,y) for x,y in trace[:j+1,ix:ix+2]],col,width=2)
            X,Y=xy(*row[ix:ix+2]);R=470*r
            c.ellipse((X-R,Y-R,X+R,Y+R),fill=col,outline='white',width=2)
            c.ellipse((X-2,Y-2,X+2,Y+2),fill='white')
        if k>=th:
            label(ox+45,168,'First contact   %d ms'%th,M)
            label(ox+45,197,'Lateral gap   %.2f mm'%b['gap_y_mm'],L)
            label(ox+45,225,'Normal angle   %.2f°'%b['abs_n_deg'],L)
        if k>=end:label(ox+45,276,['Hit, no return','Returned across centre'][i],T,ink)
        label(ox,644,'Mallet',M,blue);label(ox+100,644,'Puck',M,accent)
        label(ox+555,644,('Trial ended' if k>=end else 'Command scale   %.3f'%row[-1]),S,ink,'ra')
    label(38,685,'MuJoCo   /   Top view   /   Time slows near first contact. The two trials share the same clock.',S,grey)
    return im
for k in [0]*24+list(range(0,240,4))+list(range(240,370))+list(range(370,1000,5))+[1000]*64:
    ff.stdin.write(make(k).tobytes())
ff.stdin.close()
assert ff.wait()==0
