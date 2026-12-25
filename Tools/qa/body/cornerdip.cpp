#include "tape.h"
#include "SpaceBodyHold.h"
#include <map>
using namespace SpaceBody;
// every slowing in mid-walk: from >85 below 70% and back above 85% within 1.4 s; how far the way turned meanwhile, and what was played
int main(int n,char**a){ int total=0,turn[4]={}; double walk=0; for(int k=1;k<n;++k){ FTape T; if(!T.Read(a[k])) continue; std::map<unsigned,std::vector<const FFrame*>> M; for(auto&F:T.Frames) if(!F.In.bOwnEyes&&!F.In.bDead&&!F.In.bOther&&F.In.Armed<.5&&F.In.Cover<.05) M[F.Who].push_back(&F);
 for(auto&[w,V]:M){ size_t i=0; for(auto*f:V) if(f->In.Speed>40) walk+=f->In.Dt; while(i+2<V.size()){ double top=V[i]->In.Speed; if(top<85||top>200||V[i+1]->In.Speed>=top-2||V[i+1]->Frame-V[i]->Frame>4){ ++i; continue; } size_t j=i+1,lo=j; double tt=0; bool back=false; for(;j<V.size()&&tt<1.4;++j){ if(V[j]->Frame-V[j-1]->Frame>4) break; tt+=V[j]->In.Dt; if(V[j]->In.Speed<V[lo]->In.Speed) lo=j; if(lo<j&&V[lo]->In.Speed<.7*top&&V[j]->In.Speed>.85*top){ back=true; break; } }
 if(!back){ ++i; continue; } auto way=[&](size_t p,size_t q){ return FV{V[q]->In.World[0]-V[p]->In.World[0],V[q]->In.World[1]-V[p]->In.World[1],V[q]->In.World[2]-V[p]->In.World[2]}.Unit(); }; size_t p0=i>6?i-6:0,p1=std::min(V.size()-1,j+6); double d=std::acos(std::clamp(way(j,p1).Dot(way(p0,i)),-1.,1.))*57.3; ++total; ++turn[d<25?0:d<60?1:d<130?2:3];
 if(getenv("LIST")) printf("%d %u f%u %.0f -> %.0f -> %.0f in %.2f s, way turned %.0f  %s\n",T.Stage,w,V[i]->Frame,top,V[lo]->In.Speed,V[j]->In.Speed,tt,d,T.Words[V[lo]->Label].c_str()); i=j; } } }
 printf("%d slowings in %.0f s of walking (%.2f a minute): straight on %d, slight %d, corner %d, back %d\n",total,walk,60*total/std::max(walk,1.),turn[0],turn[1],turn[2],turn[3]); }
