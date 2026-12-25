#include "tape.h"
#include <cstdio>
using namespace SpaceBody;
static FX WorldOf(const FInput& In){return {FQ{In.WorldTurn[0],In.WorldTurn[1],In.WorldTurn[2],In.WorldTurn[3]}.Unit(),{In.World[0],In.World[1],In.World[2]}};}
static double Turned(const FQ&A,const FQ&B){FV x=A.Turn({1,0,0}),y=A.Turn({0,1,0}),b=B.Turn({1,0,0});return 57.2958*atan2(b.Dot(y),b.Dot(x));}
int main(int c,char**v){for(int f=1;f<c;++f){FTape T;if(!T.Read(v[f]))continue;std::map<unsigned,std::vector<const FFrame*>>W;std::map<unsigned,std::vector<const FFrame*>>At;for(auto&F:T.Frames)if(!F.In.bDead){W[F.Who].push_back(&F);At[F.Frame].push_back(&F);}
std::map<std::string,int>Sum;double secs=0;
for(auto&[who,V]:W){double run=0,last=0,tl=-9,t0=0;size_t from=0,lfrom=0;for(size_t i=1;i<V.size();++i){auto&A=*V[i-1];auto&R=*V[i];if(R.Time-A.Time>.16||R.In.bOther||R.In.Speed<=40||R.In.Armed>.1){run=last=0;continue;}secs+=R.Time-A.Time;double d=Turned(WorldOf(A.In).R,WorldOf(R.In).R);
if(d*run>=0||fabs(d)<.15){if(run==0)from=i;run+=d;continue;}
if(fabs(run)>12){if(last*run<0&&V[i-1]->Time-tl<1.2){size_t a=lfrom,b=i-1;double slow=999;for(size_t k=a>15?a-15:0;k<std::min(V.size(),b+15);++k)if(fabs(V[k]->Time-V[a]->Time)<2.)slow=std::min<double>(slow,V[k]->In.Speed);
double near=999,ang=0;unsigned nw=0;for(size_t k=a>20?a-20:0;k<=b;++k){FX G=WorldOf(V[k]->In);for(auto*O:At[V[k]->Frame])if(O!=V[k]){FV q=WorldOf(O->In).T-G.T;if(q.Size()<near){near=q.Size();FV l=G.R.Inv().Turn(q);ang=57.3*atan2(-l.X,l.Y);nw=O->Who;}}}
FV w0=WorldOf(V[a]->In).T,w1=WorldOf(V[b]->In).T;
std::string why=slow<15?"stops or starts":near<130?"round somebody":near<190?"somebody near":"nobody near";++Sum[why];
printf("%5u %5u..%u t%.1f swing %4.0f then %4.0f in %.1fs speed %3.0f (least %3.0f) nearest %3.0fcm@%4.0f %u | %s | %.60s\n",who,V[a]->Frame,V[b]->Frame,V[a]->Time,last,run,V[b]->Time-V[a]->Time,R.In.Speed,slow,near,ang,nw,why.c_str(),T.Words[R.Label].c_str());}
last=run;tl=V[i-1]->Time;lfrom=from;}run=d;from=i;}}
printf("== %.0f s walked;",secs);for(auto&[k,n]:Sum)printf(" %s %d;",k.c_str(),n);puts("");}}
