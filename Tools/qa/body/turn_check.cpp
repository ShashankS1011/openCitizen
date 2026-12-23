// Turns of the body itself (its own yaw in the world): when do body, hips, head get half way round? Split by standing / setting off / walking, and own eyes.
#include "tape.h"
#include <map>
#include <vector>
#include <cmath>
#include <algorithm>
using namespace SpaceBody;
int main(int n,char**a){ struct G{std::vector<double> H,P;}; std::map<std::string,G> Out;
for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,std::vector<const FFrame*>> M; for(auto&R:T.Frames) M[R.Who].push_back(&R);
 for(auto&w:M){ auto&V=w.second; auto D=[](double x){while(x>180)x-=360;while(x<-180)x+=360;return x;};
  // (Up is wherever the planet has it: turns are taken about the body's own axis, one frame to the next.)
  std::vector<double> C(V.size(),0.); for(size_t k=1;k<V.size();++k){ auto&p=V[k-1]->In;auto&q=V[k]->In; FQ A{p.WorldTurn[0],p.WorldTurn[1],p.WorldTurn[2],p.WorldTurn[3]},E{q.WorldTurn[0],q.WorldTurn[1],q.WorldTurn[2],q.WorldTurn[3]}; FV d=(A.Inv()*E).Turn({1,0,0}); C[k]=C[k-1]+std::atan2(d.Y,d.X)*57.2958; }
  auto B=[&](size_t i){return C[i];};
  auto Y=[&](size_t i,int b){ FV d=(V[i]->After.B[b].R*V[0]->After.B[b].R.Inv()).Turn({0,1,0}); return C[i]-std::atan2(d.X,d.Y)*57.2958; };
  for(size_t i=20;i+45<V.size();){ if(V[i+45]->Frame-V[i-20]->Frame!=65||V[i]->In.bDead||V[i]->In.Seated>.1||V[i]->In.Cover>.1){++i;continue;}
   // start of a turn: still for the last half second, then on its way
   if(std::abs((B(i)-B(i-15)))<3&&std::abs((B(i+6)-B(i)))>3){ double tot=0; size_t e=i; for(size_t k=i;k<i+45;++k){ tot+=(B(k+1)-B(k)); e=k+1; if(k>i+8&&std::abs((B(k+1)-B(k)))<.15) break; }
     if(std::abs(tot)>30){ double sgn=tot>0?1:-1; auto H=[&](auto F){ double c=0; for(size_t k=i-10;k<i+44;++k){ c+=F(k+1)-F(k); if(c*sgn>.5*std::abs(tot)) return (double(k)-double(i))/30.; } return 9.; };
       double b=H(B),p=H([&](size_t k){return Y(k,Pelvis);}),h=H([&](size_t k){return Y(k,Head);}); double v0=V[i-3]->In.Speed,v1=V[e]->In.Speed; std::string c=std::string(v0<20&&v1<20?"standing":v0<20?"setting off":"walking")+(V[i]->In.bOwnEyes?" own eyes":"")+(std::abs(tot)>100?" (over 100)":"");
       if(b<5&&p<5&&h<5){Out[c].H.push_back(b-h);Out[c].P.push_back(b-p);} if(getenv("LIST")) printf("%d %u:%u turn %.0f body %.2f hips %.2f head %.2f v%.0f-%.0f %s\n",T.Stage,V[i]->Frame,w.first,tot,b,p,h,v0,v1,c.c_str()); }
     i=e+5; } else ++i; } } }
for(auto&[k,g]:Out){ std::sort(g.H.begin(),g.H.end()); std::sort(g.P.begin(),g.P.end()); printf("%-32s %3zu turns: head ahead of the body's own turn %+.2f s (quarter %+.2f, three quarters %+.2f), hips %+.2f\n",k.c_str(),g.H.size(),g.H[g.H.size()/2],g.H[g.H.size()/4],g.H[g.H.size()*3/4],g.P[g.P.size()/2]); } }
