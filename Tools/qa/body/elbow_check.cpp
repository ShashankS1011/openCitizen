// Elbows that a solve has lifted to the height of the shoulder where the pose had them hanging. LIST=1 names the longest.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/elbow_check.cpp -o elbow && ./elbow <tapes>
#include "SpaceBodyFeet.h"
#include "SpaceBodyRest.h"
#include "SpaceBodyEase.h"
#include "SpaceBodyLegs.h"
#include "SpaceBodyHold.h"
#include "tape.h"
#include <map>
using namespace SpaceBody;
struct W{FFeet F;FRest R;FWeight G;FLegs L;FHold H;FKept K;FShape S;bool s=false;double run=0;};
int main(int n,char**a){ double t=0,w0=0,both=0; std::vector<std::pair<double,std::string>> O; for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,W> M; for(auto&R:T.Frames){ auto&I=R.In; auto&w=M[R.Who]; if(!w.s){w.s=true;w.S=ShapeOf(T.Words[R.Garment].c_str());} FPose P=R.Before; w.F.Solve(P,I);w.R.Own=((R.Who*2654435761u)>>16)/32767.5-1.;w.R.Solve(P,I);w.G.Solve(P,I);w.L.Solve(P,I);KeepHands(P,R.Before,I,w.K);w.H.Solve(P,w.S,I); if(I.bDead||I.bOther) continue; t+=I.Dt; bool on=false; for(int s=0;s<2;++s){ auto H=[&](const FPose&Q){ FV u=(Q.B[Neck1].T-Q.B[Spine2].T).Unit(); return (Q.B[Of(Lower,s)].T-Q.B[Of(Upper,s)].T).Dot(u);}; double r=H(R.Before),o=H(P); if(o>-4&&r<-10) on=true; if(o>-4&&r>=-10) both+=I.Dt; } if(on){w0+=I.Dt;w.run+=I.Dt;} else { if(w.run>.7){char q[300];snprintf(q,300,"%d %u:%u %.1f s cover %.0f aim %.1f %s",T.Stage,R.Frame-int(w.run*15),R.Who,w.run,I.Cover,I.Aim,T.Words[R.Label].substr(0,60).c_str());O.push_back({w.run,q});} w.run=0; } } } std::sort(O.rbegin(),O.rend()); printf("elbows lifted to the shoulder by the solves %.1f s of %.0f (as high in the pose itself %.0f s), %d times for long\n",w0,t,both,(int)O.size()); if(getenv("LIST")) for(int i=0;i<(int)O.size()&&i<8;++i) puts(O[i].second.c_str()); }
