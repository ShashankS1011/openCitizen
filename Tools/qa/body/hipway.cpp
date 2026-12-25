// hipway tapes: per walking loop, way of going against the chest's facing, and hips' turn (both + = to their right), by 15 degrees of way
#include "tape.h"
#include <vector>
#include <algorithm>
using namespace SpaceBody;
int main(int n,char**a){std::map<std::string,std::map<int,std::vector<double>>>M;for(int i=1;i<n;++i){FTape T;if(!T.Read(a[i]))continue;std::map<unsigned,const FFrame*>L;for(auto&R:T.Frames){auto*&l=L[R.Who];if(l&&R.Frame==l->Frame+1&&!R.In.bDead&&!R.In.bOther&&R.In.Speed>50&&R.In.Armed<.1&&R.In.Dt<.1){FQ B{R.In.WorldTurn[0],R.In.WorldTurn[1],R.In.WorldTurn[2],R.In.WorldTurn[3]};FV d=FV{R.In.World[0]-l->In.World[0],R.In.World[1]-l->In.World[1],R.In.World[2]-l->In.World[2]};d=B.Inv().Turn(d);if(d.Size()>.6*R.In.Speed*R.In.Dt){double way=atan2(d.X*-1,d.Y)*57.3;FV h=R.After.B[Of(Thigh,0)].T-R.After.B[Of(Thigh,1)].T;double hy=atan2(h.Y,h.X)*57.3;auto s=T.Words[R.Label];auto p=s.find("MH_");std::string c=p==std::string::npos?"-":s.substr(p,s.find('|',p)-p);if(c.find("Loop")!=std::string::npos)M[c][(int)floor(way/30+.5)*30].push_back(hy);}}l=&R;}}
for(auto&[c,m]:M){printf("%s\n",c.c_str());for(auto&[w,v]:m)if(v.size()>8){std::sort(v.begin(),v.end());printf("   way %+4d: hips %+5.0f (%+.0f..%+.0f) n%zu\n",w,v[v.size()/2],v[v.size()/10],v[v.size()*9/10],v.size());}}}
