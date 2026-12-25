// told pace against the real one, by how many frames lie between two looks
#include "tape.h"
#include "SpaceBodyHold.h"
#include <map>
using namespace SpaceBody;
int main(int n,char**a){ std::map<int,std::array<double,4>> A; std::map<int,std::map<std::string,int>> Bad; for(int k=1;k<n;++k){ FTape T; if(!T.Read(a[k])) continue; std::map<unsigned,const FFrame*> L; for(auto&F:T.Frames){ auto&P=L[F.Who]; if(P){ int g=F.Frame-P->Frame; if(g>=1&&g<=8&&F.In.Speed>60&&P->In.Speed>60&&std::abs(F.In.Speed-P->In.Speed)<6){ FV d{F.In.World[0]-P->In.World[0],F.In.World[1]-P->In.World[1],F.In.World[2]-P->In.World[2]}; double real=d.Size()/(g/30.); double r=F.In.Speed/std::max(real,1.); auto&x=A[g]; x[0]+=1; x[1]+=std::abs(F.In.Speed-real); if(std::abs(r-1)>.1){ x[2]+=1; std::string s=std::to_string(T.Stage)+" "+std::to_string(F.Who); Bad[g][s]++; } x[3]+=F.In.Dt; } } P=&F; } }
 for(auto&[g,x]:A){ printf("every %d frames: %.0f looks, dt %.3f, off by %.1f cm/s, more than 10%% off in %.1f%%:",g,x[0],x[3]/x[0],x[1]/x[0],100*x[2]/x[0]); std::vector<std::pair<int,std::string>> v; for(auto&[s,c]:Bad[g]) v.push_back({c,s}); std::sort(v.rbegin(),v.rend()); for(size_t i=0;i<v.size()&&i<6;++i) printf("  %s x%d",v[i].second.c_str(),v[i].first); puts(""); } }
