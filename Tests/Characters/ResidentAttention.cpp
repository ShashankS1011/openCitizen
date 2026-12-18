#include "SpaceAttention.h"
#include "SpaceGait.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

namespace
{
	constexpr double Radian=3.141592653589793/180.;
	double PeakLeg=0., PeakYaw=0., PeakSide=0.;
	int Steps=0;

	void Address(double Hz,double Target,bool Arriving,bool Hitch,std::uint32_t Seed)
	{
		SpaceAttention::FAddress Response;
		SpaceGait::FTurn Foot;
		double Delta=0., Body=0., Time=0.;
		double First=-1.;
		bool Stepped=false;
		assert(!Response.Advance(.025,0.,Arriving ? 124. : 0.,false,Seed,Delta));
		while (Time<4.)
		{
			const double Dt=Hitch && Time>=.62 && Time<.62+1./Hz ? .153 : 1./Hz;
			const bool Active=Response.Advance(Dt,Target-Body,0.,true,Seed,Delta);
			assert(Active && std::abs(Delta)<=Dt*2.34);
			if (First<0. && std::abs(Delta)>.0001) { First=Time; }
			assert(Target*Delta>=-1.e-6);
			Body+=Delta;
			const double L=Foot.Yaw[0], R=Foot.Yaw[1];
			Foot.Advance(Dt,Delta);
			if (Foot.Swing>=0)
			{
				const int Pin=1-Foot.Swing;
				const double Residual=Foot.Yaw[Pin]+Delta-(Pin==0 ? L : R);
				assert(std::abs(Residual)<1.e-6);
				Stepped=true;
			}
			PeakLeg=std::max({PeakLeg,std::abs(Foot.Yaw[0]),std::abs(Foot.Yaw[1])});
			PeakYaw=std::max(PeakYaw,std::abs(Delta)/Dt);
			Time+=Dt;
		}
		if (std::abs(Target)>.49)
		{
			assert(First>= (Arriving ? .145 : .064) && First<.36);
			assert(std::abs(Body-Target)<.18);
			assert(Stepped);
		}
		else { assert(First<0. && std::abs(Body)<1.e-7); }
		for (int I=0; I<4.*Hz; ++I)
		{
			if (!Response.Advance(1./Hz,-Body,0.,false,Seed,Delta)) { break; }
			assert(std::abs(Delta)<=2.34/Hz);
			Body+=Delta;
		}
		assert(std::abs(Body)<.014);
		assert(!Response.Advance(.025,.4,38.,true,Seed,Delta) && Response.Rate==0.);
		++Steps;
	}

	void Reverse(double Hz)
	{
		SpaceAttention::FAddress Actor;
		double Phi=0., Delta=0.;
		for (int I=0; I<5.*Hz; ++I)
		{
			const double Target=I<.48*Hz ? 2.44 : -1.26;
			assert(Actor.Advance(1./Hz,Target-Phi,0.,true,711,Delta));
			Phi+=Delta;
			assert(std::abs(Delta)<2.34/Hz);
		}
		assert(std::abs(Phi+1.26)<.175);
		Actor={};
		Phi=0.;
		for (int I=0; I<4.*Hz; ++I)
		{
			const double Target=I<.2*Hz ? 178.*Radian : -178.*Radian;
			const double Error=std::remainder(Target-Phi,360.*Radian);
			Actor.Advance(1./Hz,Error,0.,true,307,Delta);
			assert(Delta>=-1.e-6);
			Phi+=Delta;
		}
		assert(std::abs(Phi-182.*Radian)<.175);
	}

	void Stance(double Hz,std::uint32_t Seed)
	{
		SpaceAttention::FStance Person;
		const double Dt=1./Hz;
		double Left=0., Right=0.;
		for (int I=0; I<21.*Hz; ++I)
		{
			const bool Arrived=I>=2.*Hz;
			const bool Speaking=I>=3.*Hz && I<8.*Hz;
			const bool Free=I<20.*Hz;
			const double Old=Person.Pose.Side;
			Person.Advance(Dt,Seed,Free,Arrived,Speaking,true,true,.64,0.,Speaking ? .021 : -.047);
			const auto& P=Person.Pose;
			Left=std::max(Left,P.Side);
			Right=std::min(Right,P.Side);
			assert(std::abs(P.Side)<2.5 && P.Forward>=0. && P.Forward<1.63);
			assert(P.Down>=0. && P.Down<1.45 && std::abs(P.Turn)<.126 && std::abs(P.Counter)<.022);
			if (I<.1*Hz) { assert(!P.Loaded()); }
			if (Free) { PeakSide=std::max(PeakSide,std::abs(P.Side-Old)/Dt); }
			if (I>4.5*Hz && I<5.9*Hz) { assert(P.Forward>.65 && P.Side>1.15 && P.Counter<0.); }
		}
		assert(Left>1.2 && Right<-1.2 && !Person.Pose.Loaded());
		Person.Advance(Dt,Seed,true,true,true,true,true,1.2,2.3,-.02);
		assert(!Person.Pose.Loaded());
	}

	void Attention(double Hz,std::uint32_t Seed)
	{
		SpaceAttention::FFixation Eyes;
		const double Dt=1./Hz;
		bool Left=false, Right=false, Mouth=false;
		for (int I=0; I<12.*Hz; ++I)
		{
			const bool Companion=I>=2.*Hz && I<5.*Hz;
			const bool Talking=I>=5.*Hz && I<10.*Hz;
			Eyes.Advance(Dt,Seed,true,Talking,Companion);
			assert(std::abs(Eyes.Lateral)<=2.57 && Eyes.Height> -6.);
			if (I>5.*Hz && I<10.*Hz) { assert(Eyes.Height>-.4); }
			Left|=Eyes.Lateral< -1.2;
			Right|=Eyes.Lateral>1.2;
			Mouth|=Eyes.Height< -5.;
		}
		assert(Left && Right && Mouth && Eyes.Count>5 && Eyes.Count<30);
		Eyes.Advance(Dt,Seed,false,false,false);
		assert(Eyes.Count==0 && Eyes.Height==0. && Eyes.Lateral==0.);
	}
}

int main()
{
	for (double Hz : {15.,20.,24.,30.,40.,60.,90.,144.})
	{
		for (auto Seed : {1u,42u,518u,632u,0u,0xffffffffu})
		{
			for (double Angle : {-179.99,-145.,-90.,-36.,-8.,.01,12.,29.,62.,135.,179.99})
			for (bool Moving : {true,false})
			for (bool Hitch : {true,false})
			{
				Address(Hz,Angle*Radian,Moving,Hitch,Seed);
			}
			Stance(Hz,Seed);
			Attention(Hz,Seed);
		}
		Reverse(Hz);
	}
	std::printf("%d greeting angles. Max planted leg %.1f degrees, spin %.1f degrees/s, transfer %.2f cm/s\n",
		Steps,PeakLeg/Radian,PeakYaw/Radian,PeakSide);
	assert(PeakLeg<1.45 && PeakYaw<2.34 && PeakSide<11.);
}
