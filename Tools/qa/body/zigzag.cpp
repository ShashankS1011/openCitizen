// zigzag tapes: walkers whose body swings one way and back again (each over 12 degrees, within a second)
#include "tape.h"
using namespace SpaceBody;
int main(int n,char**a){for(int i=1;i<n;++i){FTape T;if(!T.Read(a[i]))continue;struct S{const FFrame*l=0;double run=0,last=0,t=0,tl=-9;int c=0;unsigned f=0;double top=0;};std::map<unsigned,S>M;double secs=0;int tot=0;
for(auto&R:T.Frames){auto&s=M[R.Who];if(s.l&&R.Time-s.l->Time<.16&&!R.In.bDead&&!R.In.bOther&&R.In.Speed>40&&R.In.Armed<.1){FQ A{s.l->In.WorldTurn[0],s.l->In.WorldTurn[1],s.l->In.WorldTurn[2],s.l->In.WorldTurn[3]},B{R.In.WorldTurn[0],R.In.WorldTurn[1],R.In.WorldTurn[2],R.In.WorldTurn[3]};FV x=A.Turn({1,0,0}),y=A.Turn({0,1,0}),b=B.Turn({1,0,0});double t=atan2(b.Dot(y),b.Dot(x))*57.3;s.t+=R.Time-s.l->Time;secs+=R.Time-s.l->Time;
if(t*s.run>=0||fabs(t)<.15)s.run+=t;else{ if(fabs(s.run)>12){ if(s.last*s.run<0&&s.t-s.tl<1.2){++s.c;if(!s.f)s.f=R.Frame;s.top=std::max(s.top,fabs(s.run));++tot;} s.last=s.run;s.tl=s.t;} s.run=t;}}s.l=&R;}
printf("== %s: %d swings back in %.0f s walked\n",a[i],tot,secs);for(auto&[w,s]:M)if(s.c)printf("  %u from f%u: %d, up to %.0f deg\n",w,s.f,s.c,s.top);}}
