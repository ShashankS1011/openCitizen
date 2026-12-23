// People who move on legs that do not. On tapes: how long both legs keep one pose (seen from the hips) while somebody goes faster than 60 cm/s.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/still_legs.cpp -o still && ./still <tapes>
#include <array>
#include "tape.h"
#include <cmath>
#include <map>
using namespace SpaceBody;
// moving people whose legs do not: every joint of both legs within .15 cm of where it was, seen from the hips
struct W{FV p[6];unsigned f=0;bool h=false;double run=0;};
int main(int n,char**a){ std::map<std::string,std::array<double,4>> A; for(int f=1;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,W> M; double worst=0; std::string ww; for(auto&R:T.Frames){ auto&I=R.In; auto&w=M[R.Who]; if(I.bDead||I.bOther||I.bAir||I.Seated>.02||I.Speed<60){w.h=false;w.run=0;continue;} FV p[6]; int k=0; for(int s=0;s<2;++s)for(int b:{Calf,Foot,Ball}) p[k++]=R.Before.B[Pelvis].Local(R.Before.B[Of(b,s)].T); 
 if(w.h&&R.Frame-w.f<9){ double m=0; for(int i=0;i<6;++i) m=std::max(m,(p[i]-w.p[i]).Size()); std::string key=std::string(I.Armed>.5?"armed ":"unarmed ")+(I.Speed<180?"walk":I.Speed<300?"brisk":"run")+(R.Frame-w.f==1?", every frame":", every few"); auto&x=A[key]; x[0]+=I.Dt; if(m<.15+.01*0){ x[1]+=I.Dt; w.run+=I.Dt; if(w.run>x[2]){x[2]=w.run;} if(w.run>worst){worst=w.run;char q[60];snprintf(q,60,"%u:%u v%.0f",R.Frame,R.Who,I.Speed);ww=q;} } else w.run=0; }
 for(int i=0;i<6;++i)w.p[i]=p[i]; w.f=R.Frame;w.h=true; } printf("%d longest %.2f s %s\n",T.Stage,worst,ww.c_str()); } for(auto&x:A) printf("%-26s %5.1f s, legs still in %2.0f%%, longest %.2f s\n",x.first.c_str(),x.second[0],100*x.second[1]/x.second[0],x.second[2]); }
