// The change from the simple body to the full one (SpaceBodyBlend.h, Takes), tried hundreds of times on a tape, with the old pose from so many frames earlier:
// change_check 16 1 bodytape_806.bin ... ; 16 is half a step. The most a joint turns in one of the next twelve frames, against the same person left alone. Over 37 degrees is a leap: none.
#include "tape.h"
#include "SpaceBodyBlend.h"
#include <cmath>
#include <map>
using namespace SpaceBody;
int main(int n,char**a){ int far=atoi(a[1]); bool stands=atoi(a[2]); int bad[4]={},all=0; double sum=0,first=0,worst=0,base=0; std::map<int,int> H; int J[12]={}; double slip=0; int slips=0;
 for(int f=3;f<n;++f){ FTape T; if(!T.Read(a[f])) continue; std::map<unsigned,std::vector<const FFrame*>> W; for(auto&F:T.Frames) W[F.Who].push_back(&F);
  for(auto&[w,v]:W) for(size_t i=60;i+14<v.size();i+=37){ if(v[i+12]->Frame-v[i-far]->Frame!=unsigned(12+far)||v[i]->In.bOther||v[i]->In.Seated>.02f) continue;
   FQ R[Count];bool Has[Count];for(int k=0;k<Count;++k){R[k]=v[i-far]->After.B[k].R;Has[k]=true;} FCarryOn C; if(getenv("NOPLANT")) C.bPlants=false; if(getenv("NOHIPS")) PinJoin=0; static std::map<int,int> Who; FPose L=FCarryOn::As(v[i]->Before,R,Has,stands), B0=v[i-1]->After; double m=0,m0=0,b=0; int top=0;
   for(int j=0;j<12;++j){ FPose P=v[i+j]->Before; FInput In=v[i+j]->In; C.bTold=j&&j<3; if(!j) C.Takes(L,In); C.Solve(P,In);
    for(int k=1;k<Count;++k){ int q=k<SideL?0:(k-SideL)%PerSide; if((q>Hand&&q<Thigh)||q==Ball) continue; auto D=[&](const FPose&A,const FPose&E){ return 57.3*((A.B[Above(k)].R.Inv()*A.B[k].R).Unit().Inv()*(E.B[Above(k)].R.Inv()*E.B[k].R).Unit()).Unit().Vec().Size(); }; double d=D(L,P); if(d>30) ++J[j]; m=std::max(m,d); if(!j&&d>m0){m0=d;top=k;} b=std::max(b,D(B0,v[i+j]->After)); }
    for(int S=0;S<2;++S){ const FFrame&X=*v[i+j]; auto W0=[&](const FPose&A,const FInput&I){ FX B{FQ{I.WorldTurn[0],I.WorldTurn[1],I.WorldTurn[2],I.WorldTurn[3]}.Unit(),{I.World[0],I.World[1],I.World[2]}}; return B.At(A.B[Of(Ball,S)].T); }; if(j&&P.B[Of(Ball,S)].T.Z<4.&&L.B[Of(Ball,S)].T.Z<4.){ FV D=W0(P,In)-W0(L,v[i+j-1]->In); D.Z=0; slip+=D.Size(); ++slips; } (void)X; } L=P; B0=v[i+j]->After; }
   ++all; ++H[top<SideL?100+top:(top-SideL)%PerSide]; sum+=m; first+=m0; base+=b; worst=std::max(worst,m); bad[0]+=m>30; bad[1]+=m>37; bad[2]+=m0>30; bad[3]+=b>30; } }
 printf("far %2d stands %d: %d changes; most in a frame %.1f on average (undisturbed %.1f), in the first %.1f; worst %.0f; over 30 deg %d (undisturbed %d), over 37 %d, in the first over 30 %d\n",far,int(stands),all,sum/all,base/all,first/all,worst,bad[0],bad[3],bad[1],bad[2]);  printf("   by frame:"); for(int c:J) printf(" %d",c); printf("; a foot on the floor slides %.2f cm a frame\n",slip/std::max(1,slips)); }
