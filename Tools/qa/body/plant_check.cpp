// How far the ball of a standing foot slides while people move, by pace and stance, on tapes. (The ankle has to travel as a foot rolls: do not measure that.)
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/plant_check.cpp -o plant && ./plant <before|after> <tapes>
#include "tape.h"
#include <cmath>
#include <map>
#include <algorithm>
using namespace SpaceBody;
struct W{FV b[2];double z[2];unsigned f=0;bool h=false;};
struct G{std::vector<double> v;double t=0,none=0;std::string w;double worst=0;};
int main(int n,char**a){ bool after=std::string(a[1])=="after"; std::map<std::string,G> A; for(int f=2;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,W> M; for(auto&R:T.Frames){ auto&I=R.In; auto&w=M[R.Who]; if(I.bDead||I.bOther||I.bAir||I.Seated>.02||I.Kneel>.02||I.Dt<=0||I.Dt>.05||I.Speed<40){w.h=false;continue;} const FPose&P=after?R.After:R.Before; FX B{FQ{I.WorldTurn[0],I.WorldTurn[1],I.WorldTurn[2],I.WorldTurn[3]},{I.World[0],I.World[1],I.World[2]}}; FV b[2];double z[2]; for(int s=0;s<2;++s){ b[s]=B.At(P.B[Of(Ball,s)].T); z[s]=P.B[Of(Ball,s)].T.Z; }
 if(w.h&&R.Frame==w.f+1){ std::string l=T.Words[R.Label]; size_t p=l.find('|',l.find('|')+1),q=l.find('|',p+1); char k[90]; snprintf(k,90,"%-32s %3d",(I.Cover>.5?"cover ":"")+0,0); std::string key=(I.Armed>.5?(I.Aim>.5?std::string("aiming, "):std::string("armed, ")):std::string("unarmed, "))+(I.Speed<100?"slow":I.Speed<180?"walk":I.Speed<300?"brisk":"run")+(I.Cover>.5?" in cover":""); auto&g=A[key]; g.t+=I.Dt; double m=1e9; for(int s=0;s<2;++s) if(z[s]<3.2&&w.z[s]<3.2){ FV d=b[s]-w.b[s]; d.Z=0; m=std::min(m,d.Size()/I.Dt);} if(m<1e8){ g.v.push_back(m/I.Speed); if(m>g.worst){g.worst=m;char q2[60];snprintf(q2,60,"%d %u:%u",T.Stage,R.Frame,R.Who);g.w=q2;} } else g.none+=I.Dt; }
 for(int s=0;s<2;++s){w.b[s]=b[s];w.z[s]=z[s];} w.f=R.Frame;w.h=true; } }
 for(auto&x:A){ auto&v=x.second.v; if(v.size()<20) continue; std::sort(v.begin(),v.end()); double m=0;int bad=0;for(double q:v){m+=q;bad+=q>.4;} printf("%-28s %5.0f s: a ball is down %3.0f%% of the time; it slides %3.0f%% of the pace (median %2.0f%%), more than 40%% in %2.0f%% of frames; fastest %.0f cm/s %s\n",x.first.c_str(),x.second.t,100*(1-x.second.none/x.second.t),100*m/v.size(),100*v[v.size()/2],100.*bad/v.size(),x.second.worst,x.second.w.c_str()); } }
