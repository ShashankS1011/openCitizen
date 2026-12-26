// played in.bin out.raw: the tape through all our solves (SOLVE=1); every pose as floats, and what the feet do
#include "tape.h"
#include "solve.h"
#include <cmath>
int main(int n,char**a){ FTape T; if(!T.Read(a[1])) return 1; Resolve(T); FILE*O=n>2?fopen(a[2],"wb"):0; std::map<unsigned,const FFrame*> L; struct A{double slid=0,fast=0,hipmax=0,knee=0,jump=0;int n=0,steps=0;bool up[2]={};double hipz0=0;}; std::map<unsigned,A> M; std::map<unsigned,std::string> N;
 for(auto&F:T.Frames){ N[F.Who]=T.Words[F.Label].substr(0,T.Words[F.Label].find('|')); if(O){ unsigned w=F.Who; fwrite(&w,4,1,O); for(auto&B:F.After.B){ float v[7]={float(B.T.X),float(B.T.Y),float(B.T.Z),float(B.R.X),float(B.R.Y),float(B.R.Z),float(B.R.W)}; fwrite(v,4,7,O);} }
  auto&P=L[F.Who]; auto&m=M[F.Who]; if(P){ const double dt=F.Time-P->Time; ++m.n; for(int S=0;S<2;++S){ const FV b=F.After.B[Of(Ball,S)].T,c=P->After.B[Of(Ball,S)].T; double v=std::hypot(b.X-c.X,b.Y-c.Y); bool up=b.Z>4.; if(!up) m.slid+=v; if(up&&!m.up[S]) ++m.steps; m.up[S]=up; m.fast=std::max(m.fast,v/dt); }
    const FV h=F.After.B[Pelvis].T,g=P->After.B[Pelvis].T; m.hipmax=std::max(m.hipmax,(h-g).Size()/dt); for(int k=1;k<Count;++k){ int q=k<SideL?0:(k-SideL)%PerSide; if((q>Hand&&q<Thigh)||q==Ball) continue; double d=57.3*2*std::acos(std::min(1.,std::abs(((F.After.B[Above(k)].R.Inv()*F.After.B[k].R).Unit().Inv()*(P->After.B[Above(k)].R.Inv()*P->After.B[k].R).Unit()).Unit().W)))/dt; m.jump=std::max(m.jump,d);} } P=&F; }
 for(auto&[w,m]:M) printf("%-10s %5.1f s  low feet slid %5.1f cm  steps %2d  foot fastest %4.0f cm/s  hips fastest %3.0f cm/s  joint fastest %4.0f\n",N[w].c_str(),m.n/30.,m.slid,m.steps,m.fast,m.hipmax,m.jump); if(O) fclose(O); }
