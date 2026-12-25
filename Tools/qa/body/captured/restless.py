import sys,json;pass
from join import *
g=ClipRig()
def full(c):
    n=len(c['pelvis']);return q2m(np.stack([np.repeat(np.array(c['turns'][b]),n,0) if len(c['turns'][b])==1 else np.array(c['turns'][b]) for b in BONES],1)),np.array(c['pelvis'],float)
def act(L,p):
    T,W=g.pose(L,p);n=len(T);P=lambda b:T[:,IX[b]]
    v=lambda x:np.r_[0,np.linalg.norm(np.diff(gf(x,2,axis=0),axis=0),axis=1)*30]
    foot=np.maximum(v(P('ball_l')),v(P('ball_r')));hand=np.maximum(v(P('hand_l')-P('spine_05')),v(P('hand_r')-P('spine_05')));hip=v(P('pelvis'));high=np.maximum(P('hand_l')[:,2],P('hand_r')[:,2])-P('spine_05')[:,2]
    f=W[:,0]@g.k.bind[0][:3,:3].T@np.array([0,1.,0]);yaw=np.degrees(np.unwrap(np.arctan2(-f[:,0],f[:,1])));lean=np.degrees(np.arccos(np.clip(((P('neck_01')-P('pelvis'))/np.linalg.norm(P('neck_01')-P('pelvis'),axis=1)[:,None])[:,2],-1,1)))
    return dict(foot=foot,hand=hand,hip=hip,high=high,yaw=yaw,lean=lean)
if __name__=="__main__":
    D=json.load(open(sys.argv[1]))
    print('clip            s  steps/min  foot moving%  hand>25cm/s%  still%  longest still s  yaw range  lean max  hand high%')
    for k,c in D.items():
        if not(k.startswith('MH_Wait') and int(k[-2:])<9 or 'Own' in k or k.startswith('MH_Talk')):continue
        a=act(*full(c));up=a['foot']>14;st=~(up|(a['hand']>25)|(a['hip']>14));e=np.flatnonzero(np.diff(np.r_[0,st.astype(int),0]));lg=max((z-y for y,z in zip(e[::2],e[1::2])),default=0);n=len(up)
        print(f"{k:14s}{n/30:5.1f} {np.sum(np.diff(up.astype(int))==1)*1800/n:8.1f} {100*up.mean():10.0f} {100*(a['hand']>25).mean():12.0f} {100*st.mean():9.0f} {lg/30:10.1f} {np.ptp(a['yaw']):14.0f} {a['lean'].max():9.0f} {100*(a['high']>-5).mean():9.0f}")
