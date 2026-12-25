"""totape.py clips.pkl out.bin [bodies,...]: the clips on several people, as a tape body_check reads"""
import sys;MINE=sys.argv[1:];sys.argv=['x']
from film import *
def write(R,out,bodies,skip=1):
    b=open('bodyclips.bin','rb').read(1<<16);n,ins=struct.unpack_from('<II',b,4);o=bytearray(struct.pack('<IIII',0x50544231,55,ins,1));W_={}
    def word(t):
        if t not in W_:W_[t]=len(W_);e=t.encode();o.extend(b'W'+struct.pack('<HB',W_[t],len(e))+e)
        return W_[t]
    who=fr=0;dt=1/30
    for bn in bodies:
        for name,c in R.items():
            who+=1;T,W=onto(bn,c);q=np.clip(m2q(W),-1,1);q=np.where(q[...,3:]<0,-q,q);lab=word(f'{name}|0|{name}|None|None|');gar=word('SKM_Orbital_'+bn);go=c['dist']/c['sec'] if c.get('dist') else 0.
            I=bytearray(140);struct.pack_into('<2f',I,0,dt,go);struct.pack_into('<f',I,40,-1.);I[60]=1;struct.pack_into('<2f',I,72,1.,1.);struct.pack_into('<f',I,96,1.);struct.pack_into('<4f',I,124,0,0,0,1.);I[71]=0
            for t in range(len(T)):
                fr+=1;P=b''.join(struct.pack('<3f4h',*T[t,i],*(q[t,i]*32767).astype(int)) for i in range(55));struct.pack_into('<f',I,116,fr*dt*go);o.extend(b'P'+struct.pack('<IfIHH',fr,fr*dt,who,gar,lab)+bytes(I[:ins])+P+P)
            fr+=30
    open(out,'wb').write(o)
if __name__=='__main__':
    pk,out,*b=MINE;write(pickle.load(open(pk,'rb')),out,b[0].split(',') if b else ['drifter_averagemale','rigger_tallfemale','hand_shortmale','broker_shortfemale'])
