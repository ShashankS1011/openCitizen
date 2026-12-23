//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/spot_check.cpp -o spot && ./spot <tapes>
// People who walk on the spot: a speed is told, the body stays where it is. On tapes.
#include <cmath>
#include <map>
#include "tape.h"
using namespace SpaceBody;
struct W{FV p;unsigned f=0;double run=0,all=0,best=0;unsigned at=0;std::string l;double v=0;};
int main(int n,char**a){ double t=0,s=0; for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,W> M; for(auto&R:T.Frames){ auto&I=R.In; auto&w=M[R.Who]; FV p{I.World[0],I.World[1],I.World[2]}; if(w.f&&R.Frame-w.f<9&&I.Speed>40&&!I.bOther&&!I.bDead){ t+=I.Dt; double m=(p-w.p).Size(); if(m<.25*I.Speed*I.Dt){ w.run+=I.Dt; w.all+=I.Dt; s+=I.Dt; if(w.run>w.best){w.best=w.run;w.at=R.Frame;w.l=T.Words[R.Label];w.v=I.Speed;} } else w.run=0; } else w.run=0; w.p=p;w.f=R.Frame; } for(auto&w:M) if(w.second.all>.3) printf("%d %u walks on the spot %.1f s in all, longest %.1f to frame %u, told %.0f cm/s: %s\n",T.Stage,w.first,w.second.all,w.second.best,w.second.at,w.second.v,w.second.l.substr(0,60).c_str()); } printf("on the spot %.1f of %.0f s of moving\n",s,t); }
