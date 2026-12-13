"""Orthographic joint projections and ideal circular-contact construction."""
from style import plt,primary,secondary,ink,save
from matplotlib.patches import Circle,Arc
import json,numpy as np
from pathlib import Path
C=json.load(open('data/coefficients.json'))
camera=np.array([.12,-4,.32])
camera=camera/np.linalg.norm(camera)
right=np.cross([0,0,1],camera); right/=np.linalg.norm(right)
up=np.cross(camera,right)
def xy(coord):
    t=np.array(coord)-[-1.205,0,.354]
    return np.array([t@right,t@up])
fig,ax=plt.subplots(figsize=(6.55,2.1))
ax.axis('off');ax.set_aspect('equal')
for i,mm in enumerate([0,40,200,360]):
    x=i*1.065
    a=plt.imread('report/fig/arm%d.png'%mm)
    hy=.504*740/760
    ax.imshow(a,extent=[x-.504,x+.504,-hy,hy],interpolation='none',origin='upper')
    anchors=C[str(mm)]['anchors']
    s,e,w,_=[xy(k)+[x,0] for k in anchors]
    mallet=xy([-.86,0,.014])+[x,0]
    for point,mark,col,size in [(s,'s',primary,23),(w,'^',primary,31),(e,'o',secondary,37)]:
        ax.scatter(*point,marker=mark,s=size,c=col,linewidth=.8,edgecolor='white',zorder=6)
    ref=xy(C['0']['anchors'][1])[0]+x
    ax.plot([ref,ref],[.20,.50],ls=':',lw=.8,color='.26')
    ax.plot([e[0],e[0]],[e[1]+.03,.50],lw=.65,color=secondary)
    if mm:
        for xx in (ref,e[0]):ax.plot([xx,xx],[.47,.53],lw=.8,c=ink)
        ax.plot([ref,e[0]],[.50,.50],lw=.7,c=ink)
    ax.text(x,.555,'Baseline' if not mm else '$+%d$ mm'%mm,ha='center',fontsize=10)
    ax.plot([mallet[0],mallet[0]],[-.48,.06],lw=.7,ls='--',c=primary)
    ax.plot(*mallet,'+',ms=6,mew=.85,color='white',zorder=7)
    if i==0:
        ax.annotate('',(x+.15,.00),(x-.09,.00),arrowprops=dict(arrowstyle='->',color=ink,lw=.9))
        ax.text(x+.03,.045,'$+x$',ha='center',fontsize=9)
ax.plot([-.47,x+.48],[mallet[1],mallet[1]],zorder=1,lw=.7,ls=(0,(4,4)),color='.32')
ax.set(xlim=(-.515,3.713),ylim=(-.487,.66))
save(fig,'postures')
# The length of the normal impulse is fixed for illustration.
f,ax=plt.subplots(figsize=(3.45,1.36))
ax.set_aspect('equal'); ax.axis('off')
R=48.15;r=31.65
for i,theta in enumerate([0,32]):
    x=224*i
    n=np.array([np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))])
    c=np.array([x,0]);p=c+(R+r)*n
    for pt,rad,fc in [(c,R,'#e5eaf0'),(p,r,'#f5e5d9')]:
        ax.add_patch(Circle(pt,rad,facecolor=fc,edgecolor=ink,lw=.9))
        ax.plot(*pt,'o',ms=2.4,color=ink)
    end=p+80*n
    ax.plot([x,end[0]+5],[0,0],c='.38',ls=':',lw=.7)
    ax.plot(*np.array([c,p]).T,color='.22',ls='--',lw=.8)
    ax.annotate('',end,p,arrowprops=dict(arrowstyle='->',color=primary,lw=1.6,shrinkA=0,shrinkB=0))
    if i:
        ax.plot([end[0],end[0]],[p[1],end[1]],ls=':',c=ink,lw=.8)
        ax.annotate('',(end[0],p[1]),p,arrowprops=dict(arrowstyle='->',color=secondary,lw=1.2,shrinkA=0,shrinkB=0))
        ax.text(p[0]+49,p[1]-25,'$I_x$',ha='center',fontsize=11,color=secondary)
        ax.add_patch(Arc(c,57,57,theta1=0,theta2=theta,lw=.8))
        ax.text(x+29,3,r'$\theta$',fontsize=10)
    ax.text(p[0]+(13 if i else 44),p[1]+(29 if i else 9),'$I_n$',fontsize=11,color=primary)
    ax.text(x+54,-73,['Centred','Off-centre'][i],fontsize=11,ha='center')
ax.set(xlim=(-52,395),ylim=(-84,106))
save(f,'contact')
