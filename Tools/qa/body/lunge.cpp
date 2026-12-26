// per leg length: how far the feet are apart and how low the hips go, on the walking loops and in the captured takes
#include <algorithm>
#include "tape.h"
#include <map>
#include <cmath>
using namespace SpaceBody;
int main(int n,char**a){ struct S{double hip=0;std::vector<double> A;}; std::map<int,S> M[2]; for(int k=1;k<n;++k){ FTape T; if(!T.Read(a[k])) continue; for(auto&F:T.Frames){ auto&I=F.In; if(I.bDead||I.bOther||I.bOwnEyes||I.Speed<90||I.Speed>150) continue; const auto&w=T.Words[F.Label]; int take=w.find("Start")!=std::string::npos||w.find("Turn")!=std::string::npos||w.find("Stop")!=std::string::npos; if(!take&&w.find("Walk_")==std::string::npos) continue; auto&P=F.Before; double L=(P.B[Of(Thigh,0)].T-P.B[Of(Calf,0)].T).Size()+(P.B[Of(Calf,0)].T-P.B[Of(Foot,0)].T).Size(); auto&s=M[take][L<77?75:L<82?80:L<86?84:L<90?88:92]; s.A.push_back(std::abs(P.B[Of(Foot,0)].T.Y-P.B[Of(Foot,1)].T.Y)); s.hip+=P.B[Of(Thigh,0)].T.Z/L; } } for(int t=0;t<2;++t){ puts(t?"captured starts, turns, stops":"walking loops"); for(auto&[l,s]:M[t]){ std::sort(s.A.begin(),s.A.end()); double p=s.A[size_t(s.A.size()*.95)]; printf("  leg %d: feet apart %.0f cm = %.2f of the leg, hip joint at %.3f of it (%zu frames)\n",l,p,p/l,s.hip/s.A.size(),s.A.size()); } } }
