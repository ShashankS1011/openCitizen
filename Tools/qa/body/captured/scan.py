import struct,sys,collections
def rows(path):
    b=open(path,'rb').read();n,ins=struct.unpack_from('<II',b,4);row=16+ins+2*n*20;p=16;words={}
    while p<len(b)-3:
        if b[p]==87:
            i,=struct.unpack_from('<H',b,p+1);l=b[p+3];words[i]=b[p+4:p+4+l].decode();p+=4+l
        elif b[p]==80:
            f,tm,who,g,lab=struct.unpack_from('<IfIHH',b,p+1);yield f,tm,who,words[g],words[lab],b,p+17,ins;p+=1+row
        else:raise SystemExit(f'odd byte at {p}')
if __name__=='__main__':
    for path in sys.argv[1:]:
        S=collections.defaultdict(lambda:[None,None,0,0]);best=collections.defaultdict(list);last={}
        for f,tm,who,g,lab,b,p,ins in rows(path):
            q=last.get(who)
            if q and q[0]==lab and tm-q[2]<.6:q[2]=tm;q[4]=f
            else:
                if q:best[q[0]].append((round(q[2]-q[1],1),who,q[5],round(q[1],1),q[3],q[4]))
                last[who]=[lab,tm,tm,f,f,g]
        for q,w in ((v,k) for k,v in last.items()):best[q[0]].append((round(q[2]-q[1],1),w,q[5],round(q[1],1),q[3],q[4]))
        print(path)
        for lab,v in sorted(best.items(),key=lambda x:-max(x[1])[0]):
            v.sort(reverse=True)
            if v[0][0]>4:print('  ',lab,len(v),v[:2])
