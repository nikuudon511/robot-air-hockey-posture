from sweep import *
import json
def calc(mm):
 q=solve(mm)
 mj.mj_jacBody(m,d,J[:3],J[3:],h)
 A=J[:5,:9]
 G=A.T@np.linalg.solve(A@A.T+I,np.eye(5))
 return dict(A=A.tolist(),G=G[:,:2].tolist(),q=q.tolist(),L=L.tolist(),anchors=d.xanchor[[1,3,5,7]].tolist())
if __name__=='__main__':
 data={mm:calc(mm) for mm in list(range(0,381,20))+[390,396]}
 with open('data/coefficients.json','w') as f:json.dump(data,f)
 for mm,row in data.items():
    G=np.array(row['G'])
    print(mm,round(G[1,0],4),round(G[0,1],4),round(1.72*G[0,1],4),np.argmax(abs(G[:,1])/L)+1)
 print('lateral 1.72 threshold',brentq(lambda mm:calc(mm)['G'][0][1]*1.72-.97*L[0],320,360))
