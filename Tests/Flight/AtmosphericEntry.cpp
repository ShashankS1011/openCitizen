#include "SpaceAtmosphericEntry.h"

#include <cstdio>
#include <cstdlib>

using namespace spaceflight;
using namespace spaceflight::entry;

namespace
{
	int Checks = 0;
	void Require(bool Good, const char* Message)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"entry: %s\n",Message); std::abort(); }
	}

	void Geometry()
	{
		Thermal Heat;
		for (int Revision=0; Revision<3; ++Revision)
		for (const double Intensity : {.0,.5,1.})
		for (const double Drift : {-.32,.0,.32})
		{
			const bool Swept=Revision>=1, WithIntakes=Revision>=2;
			Heat.Sheath=Intensity;
			Heat.Slip=Drift;
			Heat.Incidence=-Drift;
			for (int I=-HalfSpan; I<=HalfSpan; ++I)
			for (int J=0; J<Chords; ++J)
			{
				const auto P=Point(Heat,I,Stream[J],Swept,WithIntakes);
				const auto& Station = Profile(std::abs(I),Swept,WithIntakes);
				Require(Station.Beam==Edge[std::abs(I)].Beam,"span stations match");
				if (WithIntakes && Station.Beam>=2.76 && Station.Beam<=4.85 && Stream[J]==0.)
				{
					Require(P.x>Point(Heat,I,0.,true).x+1.2,"pressure lip extends beyond former inlet");
				}
				if (Swept && Station.Beam>=5.13 && Station.Beam<=10.34 && Stream[J]==0.)
				{
					Require(P.x>Point(Heat,I,0.).x+.08,"heat covers new wing edge");
				}
				Require(std::abs(P.x)<15. && std::abs(P.y)<14. && std::abs(P.z)<6.,"bounds");
				if (std::abs(P.y)<1.28) { Require(P.x>8.7,"sheet outside cockpit"); }
				if (std::abs(P.y)<1.) { Require(P.z<.98,"clear view across nose"); }
				if (I<HalfSpan && J<Chords-1)
				{
					const auto Right=Point(Heat,I+1,Stream[J],Swept,WithIntakes);
					const auto Next=Point(Heat,I,Stream[J+1],Swept,WithIntakes);
					Require(planet::length(planet::cross(Right-P,Next-P))>.00001,"triangle area");
				}
				if (J==0 || J==Chords-1)
				{
					const auto Fore=Point(Heat,I,0.,Swept,WithIntakes);
					Require(P.x+3.<Fore.x,"trails aft");
				}
			}
		}
		Require((Sections-1)*(Chords-1)*2<=3200,"draw budget");
	}

	void Dynamics(double Dt)
	{
		Thermal Heat;
		Heat.Step(Dt,0.,{9000.,0.,0.});
		Require(!Heat.Visible() && Heat.PressureKPa==0. && Heat.Buffet==0.,"vacuum");
		for (int I=0; I<150; ++I)
		{
			Heat.Step(Dt,1.,{300.,0.,0.});
			Heat.Step(Dt,.14,{-4800.,0.,0.});
			Heat.Step(Dt,.14,{0.,4800.,0.});
			Require(!Heat.Visible() && Heat.Buffet==0.,"station, reverse, lateral");
		}
		for (int I=0; I<static_cast<int>(std::round(.5/Dt)); ++I) { Heat.Step(Dt,.12,{4050.,320.,-490.}); }
		Require(Heat.Sheath>.94 && Heat.Skin>.16 && Heat.Skin<.28,"gas before hot metal");
		Require(Heat.Buffet>.55 && Heat.Incidence>0. && Heat.Slip<0.,"crossflow");
		for (int I=0; I<static_cast<int>(std::round(3./Dt)); ++I) { Heat.Step(Dt,.12,{4000.,0.,0.}); }
		Require(std::abs(Heat.PressureKPa-1176.)<.001 && Heat.Skin>.75,"dynamic pressure and heat soak");
		Heat.Step(Dt,0.,{4000.,0.,0.});
		Require(Heat.Sheath==0. && Heat.Buffet==0. && Heat.Visible(),"passive glow in vacuum");
		for (double T=0.; T<25.; T+=Dt) { Heat.Step(Dt,0.,{4000.,0.,0.}); }
		Require(!Heat.Visible(),"cooled edge");
	}

	// Fly through an Arden-like atmosphere using the production ship
	// solver, ordinary pilot inputs and the live height-dependent governor.
	void Descent(double Dt, double Ratio)
	{
		Thermal Heat;
		Environment Env;
		Env.Gravity=9.81;
		Env.Agility=1.05;
		State Pilot;
		Vec3d V,Rate,Up{0.,0.,1.};
		double Height=36200., First=0., Peak=0., Soak=0., Close=-1.;
		for (double T=0.; T<51.; T+=Dt)
		{
			Env.Density=RelativeDensity(1.,Height,30000.);
			Env.GroundGapM=Height;
			Env.LimitMps=Ratio*std::min(4000.,25.+Height*.35);
			Controls Key;
			const double Aim=std::clamp((13250.-Height)*.000072,-.357,.09);
			Key.Rates.y=(std::asin(Up.x)-Aim)*2.47;
			Key.Stick.x=1.;
			if (Height<15000. && Close<0.) { Close=T; }
			if (Close>=0.)
			{
				Key.Stick.x=0.;
				Key.Brake=true;
			}
			const int Steps=static_cast<int>(std::ceil(120.*Dt));
			const double H=Dt/Steps;
			for (int I=0; I<Steps; ++I)
			{
				const auto Result=Step(H,Env,Key,Pilot,V,Up,Rate);
				Height+=dot(V,Up)*H;
				Rate=Result.Rate;
				V=Rotate(V,-Result.RotationRad)+Result.DeltaMps;
				Up=Rotate(Up,-Result.RotationRad);
			}
			Heat.Step(Dt,Env.Density,V);
			if (Heat.Visible() && First==0.) { First=Height; }
			Peak=std::max(Peak,Heat.Sheath);
			Soak=std::max(Soak,Heat.Skin);
			Require(Heat.Sheath>=0. && Heat.Sheath<=1. && Heat.Buffet>=0. && Heat.Buffet<=1.,"bounded response");
		}
		std::printf("entry %.1f Hz power %.2f visible %.1f km peak %.3f soak %.3f main cut %.1f s cool %.3f\n",
			1./Dt,Ratio,First*.001,Peak,Soak,Close,Heat.Skin);
		Require(First<30000. && First>20000. && Peak>.58 && Soak>.27,"hot approach");
		Require(Close>8. && Close<36. && Height>13000. && !Heat.Visible(),"cold hover after throttle cut");
	}
}

int main()
{
	Geometry();
	for (const double Dt : {1./20.,1./32.,1./60.,1./120.})
	{
		Dynamics(Dt);
		for (const double Engine : {.84,1.05,1.28}) { Descent(Dt,Engine); }
	}
	std::printf("Atmospheric entry %d checks passed\n",Checks);
}
