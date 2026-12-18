#include "SpaceAttention.h"
#include "SpacePavement.h"
#include "SpaceResidentStride.h"

#include <cassert>
#include <cstdio>

namespace
{
	using namespace SpacePavement;
	using namespace SpaceAttention;

	struct FWalker
	{
		FWalker(FPair Start,FPair Finish) : Origin(Start), Goal(Finish) {}
		FPair Origin, Goal;
		FPair At=Origin, Velocity, Facing=(FPair{}-Origin).Unit();
		FGait Walk;
		FRounding Bend;
		FPassing Pass;
		SpaceResidentStride::FMotion Motion;
		int Node=0;
		double Watched=0., Peak=0., Ahead=0., Twist=0.;
	};

	double MinBank=3., MaxBank=0., MinPreview=3., Closest=1.e4, MaxGlance=0.;
	int Checks=0;
	double MinPair=4., MinTwist=4.;
	constexpr double Rad=3.141592653589793/180.;

	void Cross(int Hz,std::uint32_t Seed,int Direction,int Count)
	{
		FWalker People[2]={{{-460.,0.},{0.,460.*Direction}},{{0.,460.*Direction},{-460.,0.}}};
		std::uint32_t Random=Seed;
		double Clock=0.;
		for (int Frame=0; Clock<15.; ++Frame)
		{
			Random=1664525u*Random+1013904223u;
			double Dt=(.85+.30*(Random>>16)/65535.)/Hz;
			if ((Seed&1u) && Frame%41==19) { Dt=.129+.054*(Random&255u)/255.; }
			bool Active=false;
			for (int I=0; I<Count; ++I)
			{
				auto& P=People[I];
				auto& B=P.Bend;
				FPair X,Y;
				FLeg Leg{};
				const auto World=[&](FPair V){ return X*V.X+Y*V.Y; };
				const auto Local=[&](FPair V){ return FPair{X.Dot(V),Y.Dot(V)}; };
				const std::uint32_t Person=Seed+711u*I;
				while (P.Node<2)
				{
					X=P.Node ? P.Goal.Unit() : (FPair{}-P.Origin).Unit();
					Y=X.Right();
					const FPair Station=P.Node ? P.Goal : FPair{};
					Leg={Local(Station-P.At),P.Node ? FPair{} : Local(P.Goal),P.Node==1,34.+(Person%9u)};
					if (!Leg.Passed()) { break; }
					++P.Node;
				}
				if (P.Node==2) { P.Velocity={}; continue; }
				Active=true;
				FCrossing Nearby;
				bool Witness=false;
				if (Count==2)
				{
					auto& Other=People[1-I];
					const FPair Gap=Other.At-P.At;
					Nearby.Notice({Local(Gap),Local(Other.Velocity),60.,I==1});
					const double Closing=Gap.Dot(P.Velocity-Other.Velocity)/Gap.Size();
					Witness=P.Pass.Score(42u,Gap.Size(),Gap.Dot(P.Facing),Closing,Person)>0.;
					Closest=std::min(Closest,Gap.Size());
					assert(Gap.Size()>=55.999);
				}
				const FPair Step=World(P.Walk.Step(Dt,138.+9.*I,Leg,Local(P.Velocity),Nearby,
					[](FPair,double,FPair&,double&){ return true; }));
				P.At=P.At+Step;
				P.Velocity=Step*(1./Dt);
				const double Speed=P.Velocity.Size();
				if (P.Pass.Advance(Dt,Person,Witness && Speed>18.,42u,[]{ return true; }))
				{
					assert(Witness && P.Pass.Subject==42u);
					P.Watched+=Dt;
				}
				B.Preview=Leg.CanRound() ? FRounding::Ahead(Leg.Goal.Size(),std::atan2(Leg.Next.Y,Leg.Next.X),Speed) : 0.;
				const FPair Aim=(World(Leg.Aim())+P.Velocity.Unit()*std::min(1.,Speed/80.)*.68).Unit();
				const double Yaw=std::atan2(Aim.Dot(P.Facing.Right()),Aim.Dot(P.Facing))*std::min(1.,4.5*Dt);
				P.Facing=P.Facing*std::cos(Yaw)+P.Facing.Right()*std::sin(Yaw);
				const double Forward=Step.Dot(P.Facing), Side=Step.Dot(P.Facing.Right());
				if (P.Motion.Advance(Dt,-Side,Forward,0.,Yaw,Forward/Dt,Side/Dt,Frame>0))
				{
					const double Old=B.Bank, Twist=B.Shoulders;
					B.Advance(Dt,Yaw,P.Motion.ForwardCm,P.Motion.RightCm);
					assert(std::abs(B.Bank-Old)<=.5101*Dt && std::abs(B.Shoulders-Twist)<=.6401*Dt);
				}
				else { B={}; }
				assert(std::abs(B.Bank)<=.086 && std::abs(B.Shoulders)<=.098);
				assert(std::abs(B.Preview)<.34);
				const double Turn=I ? -Direction : Direction;
				P.Peak=std::max(P.Peak,-Turn*B.Bank);
				P.Ahead=std::max(P.Ahead,Turn*B.Preview);
				P.Twist=std::max(P.Twist,Turn*B.Shoulders);
			}
			if (!Active) { break; }
			Clock+=Dt;
		}
		for (int I=0; I<Count; ++I)
		{
			auto& P=People[I];
			assert(P.Node==2 && (P.At-P.Goal).Size()<=1.001);
			MinBank=std::min(MinBank,P.Peak);
			MaxBank=std::max(MaxBank,P.Peak);
			MinTwist=std::min(MinTwist,P.Twist);
			MinPreview=std::min(MinPreview,P.Ahead);
			if (Count==2)
			{
				MaxGlance=std::max(MaxGlance,P.Watched);
			}
			for (int K=0; K<Hz; ++K) { P.Bend.Preview=0.; P.Bend.Advance(1./Hz,0.,0.,0.); }
			assert(!P.Bend.Active());
			++Checks;
		}
		// Either person may notice the other first. Do not require a
		// symmetrical glance as they yield and pass.
		if (Count==2) { MinPair=std::min(MinPair,std::max(People[0].Watched,People[1].Watched)); }
	}

	void Controls()
	{
		FRounding B;
		B.Advance(.03,0.,141.,0.);
		for (int I=1; I<=40; ++I)
		{
			B.Advance(.03,.025,141.*std::cos(I*.025),-141.*std::sin(I*.025));
			assert(std::abs(B.Bank)<1.e-7);
		}
		B.Advance(.28,0.,140.,0.);
		assert(!B.Active() && !B.Measured);
		assert(FRounding::Ahead(75.,3.14,135.)==0. && FRounding::Ahead(65.,1.21,0.)==0.);
		FPassing Eyes;
		int Traces=0;
		const auto Wall=[&](){ ++Traces; return false; };
		const auto Clear=[&](){ ++Traces; return true; };
		assert(!Eyes.Advance(.04,11,true,21,Wall));
		for (int I=0; I<9; ++I) { assert(!Eyes.Advance(.04,11,true,21,Clear)); }
		assert(Traces==1);
		assert(Eyes.Advance(.07,11,true,21,Clear));
		assert(Eyes.Score(31,125.,110.,125.,11)==0.);
		assert(Eyes.Score(21,125.,110.,125.,11)>0.);
		assert(Eyes.Score(21,125.,-15.,125.,11)==0.);
		assert(!Eyes.Advance(.02,11,true,31,Clear));
		assert(Traces==2);
		assert(!Eyes.Advance(.41,11,true,21,Clear));
		assert(Eyes.Remaining==0.);
	}
}

int main()
{
	Controls();
	for (int Hz : {20,24,30,40,55,80,144})
	for (std::uint32_t Seed=0; Seed<36; ++Seed)
	for (int Turn : {-1,1})
	for (int Count : {1,2}) { Cross(Hz,Seed,Turn,Count); }
	assert(MinPair>.16 && MaxGlance<.75);
	assert(MinBank>2.4*Rad && MaxBank<5.*Rad && MinPreview>6.*Rad && MinTwist>2.*Rad);
	std::printf("%d pedestrians, inside lean %.2f..%.2f deg, preview %.2f deg, spacing %.2f cm, pair glance %.3f..%.3f s\n",
		Checks,MinBank/Rad,MaxBank/Rad,MinPreview/Rad,Closest,MinPair,MaxGlance);
}
