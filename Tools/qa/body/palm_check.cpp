// Do hands stay on what they hold? Both PALMS (not wrists: a hand that turns with its forearm keeps its wrist) as the game would show them
// after the last solves: against each other where one thing is in both hands, and against where they were where a hand is bound to a place.
//   clang++ -std=c++20 -O2 -w -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/palm_check.cpp -o /tmp/palm && /tmp/palm <tapes>
#include "SpaceBodyShape.h"
#include "SpaceBodyHold.h"
#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"
#include "SpaceBodyRest.h"
#include "SpaceBodyLegs.h"
#include "tape.h"
#include <map>
#include <algorithm>
using namespace SpaceBody;
struct W{FFeet F;FRest R;FLegs L;FWeight G;FHold H;FKept K;FShape S;bool b=false;};
int main(int n,char**a){ for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<std::uint32_t,W> M; double Two=0,Bound=0; std::string wt,wb; for(auto&F:T.Frames){ auto&w=M[F.Who]; if(!w.b){w.b=true;w.S=ShapeOf(T.Words[F.Garment].c_str());} FPose P=F.Before; w.F.Solve(P,F.In); w.R.Own=((F.Who*2654435761u)>>16)/32767.5-1.; w.R.Solve(P,F.In); w.G.Solve(P,F.In); w.L.Solve(P,F.In); KeepHands(P,F.Before,F.In,w.K); w.H.Solve(P,w.S,F.In); const FV G{7.521,-2.529,0.}; auto L=[&](const FPose&Q){return Q.B[Of(Hand,1)].Local(Q.B[Of(Hand,0)].At(G));}; char s[200]; snprintf(s,200,"%u:%u %s",F.Frame,F.Who,T.Words[F.Label].substr(0,40).c_str()); if(F.In.Link>.98f){ double e=(L(P)-L(F.Before)).Size(); if(e>Two){Two=e;wt=s;} } for(int h=0;h<2;++h) if(F.In.Hold[h]>.995f){ double e=(P.B[Of(Hand,h)].At(G)-F.Before.B[Of(Hand,h)].At(G)).Size(); if(e>Bound){Bound=e;wb=s;} } } printf("%d one thing in both hands: palms part by %.3f cm at most (%s); bound palms move %.3f (%s)\n",T.Stage,Two,wt.c_str(),Bound,wb.c_str()); } }
