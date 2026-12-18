#include "SpaceLiftWake.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace spaceflight::lift;

namespace
{
	int Tests = 0;
	void Check(bool Good)
	{
		assert(Good);
		++Tests;
	}
	Flight Launch()
	{
		Flight In;
		In.Height = 1.52;
		In.Centre = Vec3d{4.e7,-3.e7,7.e7};
		In.Gear = In.Density = In.Spool = 1.;
		In.Humidity = .65;
		In.Surface = Medium::Silt;
		In.Particles = true;
		In.Landed = true;
		return In;
	}
	void CheckFrame(const Motion& Drive)
	{
		Check(Drive.Aperture >= 0. && Drive.Aperture <= 1.);
		for (const auto& Jet : Drive.Jets)
		{
			Check(std::abs(Jet.Pitch) <= .366 && std::abs(Jet.Roll) <= .209);
			Check(Jet.Thrust >= 0. && Jet.Thrust <= 1.);
			Check(std::abs(length(Jet.DrawDirection())-1.) < 1.e-6);
			if (Drive.Aperture < .43)
			{
				Check(Jet.Thrust < .015);
				Check(std::abs(Jet.Pitch)+std::abs(Jet.Roll) < .004);
			}
		}
		Check(Drive.Count >= 0 && Drive.Count <= Motion::MaxMist);
		for (int I=0; I<Drive.Count; ++I)
		{
			const auto& Card = Drive.Mist[I].Shape;
			Check(Card.Age >= 0. && Card.Age <= 1.);
			Check(Card.Alpha >= 0. && Card.Alpha <= 1.);
			Check(Card.Width > 0. && Card.Width < 9.);
			Check(length(Card.Span) < 100.);
		}
	}
	void GroundResponse(int Hz)
	{
		Motion Drive;
		auto In=Launch();
		In.Landed=false;
		In.Particles=false;
		In.Height=6.;
		In.Wind={-4.,2.,.0};
		for (int I=0; I<Hz*2; ++I) { Drive.Step(1./Hz,In); }
		auto Field=Drive.Footprint(In);
		Check(Field.Active() && Drive.Count==0);
		Check(length(Field.Wind-In.Wind)<.0001);
		Check(Field.RadiusM>7. && Field.RadiusM<11.);
		for (int I=0; I<Wells; ++I)
		{
			const Vec3d Expected={Pivot[I].x,Pivot[I].y,-In.Height};
			Check(length(Field.Jets[I]-In.Centre-Expected)<1.e-6);
			Check(Field.Strength[I]>.76 && Field.Strength[I]<=1.);
		}
		for (auto Floor : {Medium::None,Medium::Spray,Medium::Pad,Medium::Vapour})
		{
			In.Surface=Floor;
			Check(!Drive.Footprint(In).Active());
		}
		In.Surface=Medium::Silt;
		In.Landed=true;
		Check(!Drive.Footprint(In).Active());
		In.Landed=false;
		In.Density=.0;
		Check(!Drive.Footprint(In).Active());
		In.Density=1.;
		In.Spool=.0;
		Check(!Drive.Footprint(In).Active());
		In.Spool=1.;
		double Last=1.;
		for (int I=0; I<51; ++I)
		{
			In.Height=I*.5;
			Field=Drive.Footprint(In);
			Check(Field.Strength[0]<=Last);
			Last=Field.Strength[0];
		}
		Check(!Field.Active() && Last==0.);
		In.Height=8.;
		for (int I=0; I<Hz; ++I)
		{
			In.Velocity=In.Velocity+Vec3d(6.,4.,0.)*(1./Hz);
			In.Centre=In.Centre+In.Velocity*(1./Hz);
			Drive.Step(1./Hz,In);
		}
		Field=Drive.Footprint(In);
		Check(Field.Active() && Field.Strength[3]>Field.Strength[0]);
		for (int I=0; I<Wells; ++I)
		{
			const Vec3d Offset=Field.Jets[I]-In.Point(Pivot[I]);
			Check(length(cross(normalized(Offset),Drive.Jets[I].DrawDirection()))<1.e-6);
			Check(std::abs(dot(Field.Jets[I]-In.Centre,In.Vertical)+In.Height)<1.e-6);
		}
		In.Right={0.,0.,1.}; In.Up={0.,-1.,0.};
		Check(!Drive.Footprint(In).Active());
	}
	void Exercise(int Hz,bool Wingtips)
	{
		const double Dt = 1./Hz;
		Motion Drive;
		Flight In = Launch();
		In.Wingtips = Wingtips;
		auto Run = [&](int Frames)
		{
			for (int I=0; I<Frames; ++I)
			{
				In.Centre = In.Centre + In.Velocity*Dt;
				Drive.Step(Dt, In);
				CheckFrame(Drive);
			}
		};
		Run(Hz);
		Check(Drive.Count==0 && Drive.Aperture==0.);
		In.Ready = true;
		Run(Hz);
		Check(Drive.Count==0 && Drive.Aperture==1.);
		In.Landed = false;
		Run(Hz);
		Check(Drive.Wash>.37 && Drive.Count>11);
		const int OverSilt = Drive.Count;
		const double Silt = Drive.Wash;
		In.Surface=Medium::Spray;
		Run(Hz);
		Check(Drive.Wash > 1.35*Silt && Drive.Count>11);
		In.Surface=Medium::Pad;
		Run(Hz*2);
		Check(Drive.Wash < .31*Silt);
		In.Velocity={39.,6.,0.};
		Run(Hz/10+1);
		Check(Drive.Jets[0].DrawDirection().x < -.08 && Drive.Jets[0].DrawDirection().y < 0.);
		In.Height=450.;
		In.Gear=0.;
		In.Velocity={141.,0.,0.};
		In.Surface=Medium::None;
		Run(Hz*4);
		Check(Drive.Count==0 && Drive.Aperture==0. && Drive.Wash<.002);
		In.Right={0.,.6,-.8};
		In.Up={0.,.8,.6};
		Run(Hz*2);
		const int InTurn=Drive.Count;
		Check(Drive.Count>15 && Drive.Condensation>.39);
		for (int I=0; I<Drive.Count; ++I)
		{
			const auto& M = Drive.Mist[I].Shape;
			const Vec3d FromWing = M.At-In.Centre;
			Check(M.Kind==Medium::Vapour && FromWing.x < -7. && FromWing.x > -90.);
			Check(std::abs(dot(FromWing,In.Right))>9.);
		}
		In.Centre={};
		Run(1);
		Check(Drive.Count==0);
		In.Density=0.;
		In.Ready = false;
		Run(Hz*2);
		Check(Drive.Count==0 && Drive.Aperture==0.);
		In.Braking=true;
		Run(Hz);
		Check(Drive.Aperture==1. && Drive.Count==0 && Drive.Jets[0].Pitch<-.2);
		In.Spool=0.;
		Run(Hz*2);
		Check(Drive.Aperture==0.);
		std::printf("Lift at %d Hz, %s, %d downwash particles, %d wing eddies\n",
			Hz,Wingtips ? "swept" : "original",OverSilt,InTurn);
	}
}
int main()
{
	for (const int Hz : {10,24,60,144}) { GroundResponse(Hz); Exercise(Hz,false); Exercise(Hz,true); }
	// Tangent-space invariance, including a 90-degree change of world up.
	Motion A,B;
	auto East=Launch();
	East.Landed=false;
	East.Velocity={6.,0.,0.};
	East.Wind={-2.,1.,0.};
	auto Swap=[](const Vec3d& V) { return Vec3d{V.z,V.x,V.y}; };
	for (int J=0; J<200; ++J)
	{
		East.Centre=East.Centre+East.Velocity*.025;
		Flight North=East;
		North.Centre=Swap(East.Centre);
		North.Velocity=Swap(East.Velocity);
		North.Wind=Swap(East.Wind);
		North.Right=Swap(East.Right);
		North.Forward=Swap(East.Forward);
		North.Vertical=North.Up=Swap(East.Up);
		A.Step(.025,East);
		B.Step(.025,North);
		Check(A.Count==B.Count && A.Wash==B.Wash);
		const auto Left=A.Footprint(East), Right=B.Footprint(North);
		Check(Left.Active()==Right.Active());
		for (int I=0; I<Wells; ++I)
		{
			Check(length(Swap(Left.Jets[I])-Right.Jets[I])<1.e-6);
			Check(Left.Strength[I]==Right.Strength[I]);
		}
		for (int I=0; I<A.Count; ++I)
		{
			Check(length(Swap(A.Mist[I].Shape.At)-B.Mist[I].Shape.At)<1.e-6);
		}
	}
	East.Particles=false;
	A.Step(.01,East);
	Check(A.Count==0 && A.Aperture>.99);
	std::printf("PASS  %d lift drive checks\n",Tests);
}

