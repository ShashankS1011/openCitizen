// Does a boot leave the floor in one go? On tapes: how much of its speed the swinging foot loses again just after toe-off.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/toe_check.cpp -o toe && ./toe <tapes>
#include <array>
#include "tape.h"
#include <cmath>
#include <map>
using namespace SpaceBody;
// the swinging foot of walkers: how much its forward speed breaks in within the first .2 s after the ball leaves the floor
struct L{double y=0,v=0,since=1,peak=0,z=0;bool down=true;double least=1e9,first=0;}; struct W{L l[2];unsigned f=0;bool h=false;};
int main(int n,char**a){ std::map<int,std::array<double,5>> S; for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,W> M; for(auto&R:T.Frames){ auto&I=R.In; auto&w=M[R.Who]; if(I.Speed<60||I.bDead||I.bOther||I.bAir||I.Dt>.05){w.h=false;continue;} FX B{FQ{I.WorldTurn[0],I.WorldTurn[1],I.WorldTurn[2],I.WorldTurn[3]},{I.World[0],I.World[1],I.World[2]}}; FV d=B.R.Turn({0,1,0}); bool c=w.h&&R.Frame==w.f+1; for(int s=0;s<2;++s){ auto&l=w.l[s]; FV A=B.At(R.Before.B[Of(Foot,s)].T); double z=R.Before.B[Of(Ball,s)].T.Z; double y=A.Dot(d); double v=c?(y-l.y)/I.Dt:0; if(z<2.8){l.down=true;l.since=0;l.peak=0;l.least=1e9;} else { l.since+=I.Dt; if(c&&l.since<.2){ l.peak=std::max(l.peak,v); if(l.peak>0) l.least=std::min(l.least,v-l.peak); } if(l.down&&l.since>=.2&&c){ l.down=false; auto&x=S[int(I.Speed/60)*60]; x[0]++; x[1]+=-std::min(0.,l.least); x[2]=std::max(x[2],-l.least); if(-l.least>60)x[3]++; } } l.y=y; } w.f=R.Frame;w.h=true; } } for(auto&s:S) printf("%d cm/s: %.0f steps; the foot loses %.0f cm/s on the average just after toe-off, %.0f at most; more than 60 in %.0f%%\n",s.first,s.second[0],s.second[1]/s.second[0],s.second[2],100*s.second[3]/s.second[0]); }
