// turns that shrink by exactly the uneased share, frame by frame, outside captured takes
#include "tape.h"
#include "SpaceBodyHold.h"
#include <map>
using namespace SpaceBody;
int main(int n,char**a){ int tot=0; double secs=0; for(int k=1;k<n;++k){ FTape T; if(!T.Read(a[k])) continue; std::map<unsigned,std::vector<const FFrame*>> M; for(auto&F:T.Frames){ M[F.Who].push_back(&F); secs+=F.In.Dt; } for(auto&[w,V]:M){ std::vector<double> R(V.size(),0.); for(size_t i=1;i<V.size();++i) if(V[i]->Frame==V[i-1]->Frame+1){ auto Q=[](const FFrame*f){return FQ{f->In.WorldTurn[0],f->In.WorldTurn[1],f->In.WorldTurn[2],f->In.WorldTurn[3]}.Unit();}; FV f=Q(V[i-1]).Inv().Turn(Q(V[i]).Turn(FV{0,1,0})); R[i]=std::atan2(f.X,f.Y)*57.3; } for(size_t i=2;i+4<V.size();++i){ double q=1-4.5*V[i]->In.Dt; if(std::abs(R[i])>6&&std::abs(R[i-1])<.35*std::abs(R[i])){ bool ok=true; for(int j=1;j<4;++j) if(std::abs(R[i+j]/R[i+j-1]-q)>.03) ok=false; if(ok){ ++tot; printf("%d %u f%d %.0f deg/s, %s\n",T.Stage,w,V[i]->Frame,std::abs(R[i])/V[i]->In.Dt,T.Words[V[i]->Label].c_str()); i+=4; } } } } } printf("%d in %.0f s of people\n",tot,secs); }
