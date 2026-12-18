#include "SpaceTerrainAwareness.h"

#include <chrono>
#include <cstdio>
#include <cstdlib>

using namespace spaceflight;
using namespace spaceflight::profile;

namespace
{
	int Count = 0;
	void Require(bool Good, const char* Note)
	{
		++Count;
		if (!Good) { std::fprintf(stderr,"forecast: %s\n",Note); std::abort(); }
	}
	bool Close(double A, double B) { return std::abs(A-B)<1.e-7; }

	void LowLevelRecovery(double Dt, double Density, double Gust)
	{
		// Red warning on the Valehaven pass. The nose had already
		// rotated up while inertia still carried the ship downwards.
		Environment Env;
		Env.Gravity=9.81;
		Env.Density=Density;
		Env.Agility=1.05;
		Env.RateLimit.y=1.;
		State Pilot;
		Pilot.HoldMps=110.;
		Vec3d Velocity{72.67,0.,0.},Rate,Up{std::sin(-.596),0.,std::cos(.596)};
		double Height=86., Low=86.;
		for (double Time=0.; Time<2.93; Time+=Dt)
		{
			Controls C;
			C.Rates.y=(std::asin(Up.x)-.38)*2.47;
			C.Stick={.63,0.,Time<1.37 ? .77 : .14};
			Env.GroundGapM=Height;
			Env.LimitMps=.8*(25.+.35*Height);
			const int Steps=static_cast<int>(std::ceil(120.*Dt));
			const double H=Dt/Steps;
			for (int I=0; I<Steps; ++I)
			{
				Env.WindMps=Up*Gust;
				const auto Imp=Step(H,Env,C,Pilot,Velocity,Up,Rate);
				Height+=H*dot(Velocity,Up);
				Low=std::min(Low,Height);
				Rate=Imp.Rate;
				Velocity=Rotate(Velocity,-Imp.RotationRad)+Imp.DeltaMps;
				Up=Rotate(Up,-Imp.RotationRad);
			}
		}
		Require(Low>54. && dot(Velocity,Up)>5., "manual up-thrust arrested an assisted dive");
	}

	void DiveAndRecover(double Dt, double Density)
	{
		constexpr double Initial=557.;
		double Height=Initial;
		double Low=Height;
		State Pilot;
		Pilot.HoldMps=111.;
		Environment Env;
		Env.Density=Density;
		Env.Gravity=9.81;
		Env.Agility=1.05;
		Vec3d Velocity{111.,0.,0.},Rate,Up{0.,0.,1.};
		double CheckAt=0., Start=-1.;
		bool Amber=false, Clear=false;
		for (double Time=0.; Time<40.; Time+=Dt)
		{
			Env.GroundGapM=Height;
			Env.LimitMps=(25.+Height*.35)*1.05;
			Pilot.SetSpeed(0,false,Velocity.x,Env.LimitMps);
			Controls C;
			const double Pitch=std::asin(Up.x);
			const double Goal=Start<0. ? -.596 : .38;
			C.Rates.y=(Pitch-Goal)*2.47;
			if (Start>=0.) { C.Stick={.63,0.,Time-Start<1.37 ? .77 : .14}; }
			if (Time>=CheckAt)
			{
				const auto Path=Forecast(Env,C,Pilot,Velocity,Up,Rate,[&](const Vec3d& P) {return dot(P,Up)+Height;},1.05);
				CheckAt=Time+.15;
				if (Path.Warning==Alert::Terrain) { Amber=true; }
				if (Path.Warning==Alert::PullUp && Start<0.) { Start=Time; }
				if (Start>0. && Time>Start+2.6 && Path.Warning==Alert::Clear) { Clear=true; break; }
			}
			const int Steps=static_cast<int>(std::ceil(120.*Dt));
			const double H=Dt/Steps;
			for (int J=0; J<Steps; ++J)
			{
				const auto Imp=Step(H,Env,C,Pilot,Velocity,Up,Rate);
				Height+=.5*H*dot(Velocity,Up);
				Up=Rotate(Up,-Imp.RotationRad);
				Velocity=Rotate(Velocity,-Imp.RotationRad)+Imp.DeltaMps;
				Rate=Imp.Rate;
				Height+=.5*H*dot(Velocity,Up);
				Low=std::min(Height,Low);
			}
		}
		std::printf("%.1f Hz  air %.2f  red %.2f s  recovered at %.1f m\n",1./Dt,Density,Start,Low);
		Require(Amber && Start>0. && Clear && Low>6., "dive warning and timely recovery");
	}
}

int main()
{
	for (double Dt : {1./20.,1./34.,1./75.})
	{
		for (double Density : {.0,.67,.94,1.16})
		{
			DiveAndRecover(Dt,Density);
			for (double Gust : {-6.,0.,6.}) { LowLevelRecovery(Dt,Density,Gust); }
		}
	}
	Require(!Needed(14.,1.,40.,false,false,1.e9),"taxi quiet");
	Require(!Needed(46.,5.,64.,true,false,1.e9),"approach quiet");
	Require(!Needed(123.,36.,97.,false,true,1.e9),"berth quiet");
	Require(!Needed(240.,31.,127.,false,false,23.),"hangar quiet");
	Require(Needed(133.,11.,470.,false,false,1.e9),"low pass");
	Require(Needed(24.,22.,230.,true,false,1.e9),"fast vertical descent");
	Require(!Needed(220.,13.,11943.,false,false,1.e9),"orbit quiet");

	Environment Env;
	Env.LimitMps = 520.;
	Controls Keys;
	Keys.Decoupled = true;
	State Flight;
	Flight.Reserve = .48;
	const Vec3d Up{0.,0.,1.};
	const Vec3d Speed{105.,0.,-30.};
	for (const double Sec : {.16,.49,1.5,2.41,2.94,3.87,4.7,7.,9.4})
	{
		const double Height = Sec*30.+5.5+.024*planet::length(Speed);
		int Samples=0;
		auto Ground = [&](const Vec3d& P) { ++Samples; return P.z+Height; };
		const Trace Result = Forecast(Env,Keys,Flight,Speed,Up,{},Ground);
		Require(Samples==Intervals+1 && Result.Live,"bounded queries");
		for (int I=0; I<=Intervals; ++I)
		{
			Require(Close(Result.Values[I].ShipM, -I*Interval*30.),"free drift height");
			Require(Close(Result.Values[I].SurfaceM, -Height),"datum");
		}
		if (Sec<Seconds)
		{
			Require(Close(Result.UntilSec,Sec),"crossing between samples");
			Require(Close(Result.CrossingM.x,105.*Sec),"crossing range");
			Require(Close(Result.CrossingM.z,-Height),"ground contact location");
			Require(Result.Warning==(Sec<2.65 ? Alert::PullUp : Alert::Terrain),"correct warning");
		}
		else { Require(Result.Warning==Alert::Clear,"clear horizon"); }
	}
	const Vec3d Axis{.11,.73,-1.97};
	const Vec3d OtherUp=Rotate(Up,Axis);
	const auto Rotated=Forecast(Env,Keys,Flight,Rotate(Speed,Axis), OtherUp, {},
		[&](const Vec3d& P) { return dot(OtherUp,P)+74.; });
	Require(Close(Rotated.MinimumM,-76.),"no global up");
	const auto Ridge=[](const Vec3d& P) { return P.z+154.-170.*std::exp(-std::pow((P.x-334.)/49.,2.)); };
	Require(Forecast(Env,Keys,Flight,{140.,0.,0.},Up,{},Ridge).Warning==Alert::PullUp,"rising ridge");
	Require(Forecast(Env,Keys,Flight,{140.,0.,25.},Up,{},Ridge).Warning==Alert::Clear,"clear ridge");
	Require(Forecast(Env,Keys,Flight,{140.,0.,0.},Up,{},[](const Vec3d& P){ return P.z+4.; }).Warning==Alert::Clear,
		"steady low flight");
	Env.Gravity=9.81;
	Env.Density=.94;
	Env.WindMps={1.,2.,3.};
	Keys.Decoupled=false;
	Keys.Stick={.44,.0,.0};
	Keys.Rates={.01,-.22,.115};
	Keys.Boost=true;
	const auto Now=std::chrono::steady_clock::now();
	double Total=0.;
	for (int I=0; I<2000; ++I)
	{
		const double Angle=I*.032;
		const Vec3d Normal{0.,std::sin(Angle),std::cos(Angle)};
		const auto Ground = [&](const Vec3d& P){ return dot(P,Normal)+.33*I; };
		const auto Path=Forecast(Env,Keys,Flight,{150.,6.,-12.},Normal,{0.,.08,.07},Ground);
		Require(Path.Live && std::isfinite(Path.MinimumM),"banked trace");
		Total+=Path.MinimumM;
		for (const auto& P : Path.Values)
		{
			Require(Close(P.SurfaceM,-.33*I),"inclined basis, constant floor");
		}
	}
	const double Elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-Now).count();
	Require(Close(Flight.Reserve,.48) && Flight.Boost==0. && Env.WindMps.x==1. && Keys.Rates.y==-.22,
		"instrument never changes pilot state");
	Latch Warning;
	Require(Warning.Read(Alert::PullUp,.01)==Alert::PullUp,"instant red");
	Require(Warning.Read(Alert::Clear,.14)==Alert::PullUp,"ignore single clear");
	Require(Warning.Read(Alert::Clear,.12)==Alert::Clear,"recovery clears red");
	std::printf("Ground profile %d checks   %.1f us/scan without terrain queries   checksum %.1f\n",
		Count, Elapsed*500., Total);
}
