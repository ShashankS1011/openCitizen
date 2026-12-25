#include "tape.h"
#include "solve.h"
#include <map>
#include <cstdio>
#include <cmath>
// clang++ -std=c++20 -O2 -w -ISource/SpaceGame/Public -ISource/SpaceGame/Private -ITools/qa/body Tools/qa/body/turned.cpp -o /tmp/turned; SOLVE=1 [TAKEFEET=1] [LIST=1] /tmp/turned <tape>..
// every captured turn on the spot, until .7 s after it: how often feet are lifted against how often the performer lifted them, how far the hips sink below both legs, how far feet slide while down
struct FW{std::string C;unsigned F0=0,Fr=0;double Left=0;bool On=false;int L[2]={},LB[2]={};bool Up[2]={},UpB[2]={};double Sink=0,SinkB=0,Low=0,Slide=0,Far=0;FV W[2];bool h=false;double T=0;std::string Name;};
static double Short(const FPose&P){double m=1e9;for(int S=0;S<2;++S){FV p=P.B[Of(Thigh,S)].T,c=P.B[Of(Calf,S)].T,q=P.B[Of(Foot,S)].T;m=std::min(m,(p-c).Size()+(c-q).Size()-(p-q).Size());}return m;}
int main(int n,char**a){int N=0;double L=0,LB=0,SK=0,SB=0,LW=0,SL=0,FR=0,TT=0;bool v=getenv("LIST");for(int t=1;t<n;++t){FTape T;T.Read(a[t]);Resolve(T);std::map<unsigned,FW>M;
auto End=[&](unsigned who,FW&w){if(w.On&&w.T>.5){++N;L+=w.L[0]+w.L[1];LB+=w.LB[0]+w.LB[1];SK+=w.Sink;SB+=w.SinkB;LW+=w.Low;SL+=w.Slide;FR+=w.Far;TT+=w.T;if(v)printf("%u f%u %s: lifts %d (performer %d), sinks %.1f (%.1f), %.2f s on two bent knees, slides %.0f, foot %.0f off\n",who,w.F0,w.Name.c_str(),w.L[0]+w.L[1],w.LB[0]+w.LB[1],w.Sink,w.SinkB,w.Low,w.Slide,w.Far);}w=FW{};};
for(auto&F:T.Frames){auto&w=M[F.Who];const std::string&Lb=T.Words[F.Label];size_t c=Lb.find('|',Lb.find('|')+1)+1;std::string C=Lb.substr(c,Lb.find('|',c)-c);if(w.On&&F.Frame>w.Fr+3)End(F.Who,w);bool turn=C.find("Stand_Turn")!=std::string::npos;if(turn&&!w.On){w=FW{};w.On=true;w.F0=F.Frame;w.Name=C;}w.Fr=F.Frame;if(!w.On)continue;if(turn){w.Left=.7;}else w.Left-=F.In.Dt;if(w.Left<=0||F.In.Speed>40){End(F.Who,w);continue;}
double Dt=F.In.Dt;w.T+=Dt;double s=Short(F.After),b=Short(F.Before);w.Sink=std::max(w.Sink,s);w.SinkB=std::max(w.SinkB,b);if(s>2.5)w.Low+=Dt;FQ Q{F.In.WorldTurn[0],F.In.WorldTurn[1],F.In.WorldTurn[2],F.In.WorldTurn[3]};FV O{F.In.World[0],F.In.World[1],F.In.World[2]};
for(int S=0;S<2;++S){FV p=F.After.B[Of(Foot,S)].T,q=F.Before.B[Of(Foot,S)].T;auto Cnt=[](bool&Up,double z,int&k){if(!Up&&z>11.8){Up=true;++k;}else if(Up&&z<10.4)Up=false;};Cnt(w.Up[S],p.Z,w.L[S]);Cnt(w.UpB[S],q.Z,w.LB[S]);w.Far=std::max(w.Far,std::hypot(p.X-q.X,p.Y-q.Y));FV x=O+Q.Turn(F.After.B[Of(Ball,S)].T);if(w.h&&!w.Up[S]&&p.Z<10.8)w.Slide+=std::hypot(x.X-w.W[S].X,std::hypot(x.Y-w.W[S].Y,x.Z-w.W[S].Z));w.W[S]=x;}w.h=true;}
for(auto&m:M)End(m.first,m.second);}
printf("%d turns: lifts %.1f each (performer %.1f), hips sink %.1f cm (%.1f), %.2f s on two bent knees, slides %.0f cm, a foot is up to %.0f cm from the performer's, %.1f s each\n",N,L/N,LB/N,SK/N,SB/N,LW/N,SL/N,FR/N,TT/N);}
