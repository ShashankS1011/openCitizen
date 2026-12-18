#include "SpaceTransitPilot.h"
#include "SpaceAtmosphericEntry.h"

#include <cstdio>
#include <cstdlib>

using namespace spaceflight;
using namespace spaceflight::transit;

namespace
{
	int Checks = 0;
	int Flights = 0;
	void Require(bool Good, const char* Message)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"transit: %s\n",Message); std::abort(); }
	}

	void Exercise(double Frame,double Ratio,double Sea,double Wind,double Radius,bool Log, bool Delayed = false,
		bool WithGuidance = false, bool Miss = false)
	{
		++Flights;
		const Vec3d N=planet::normalized(Vec3d(.21,.42,.947));
		const Vec3d Right=planet::normalized(planet::cross(N,Vec3d(1.,0.,0.)));
		const Vec3d Forward=planet::cross(Right,N);
		Flight Pilot;
		arrival::Director Guide;
		arrival::Advice PreviousAdvice = arrival::Advice::Off;
		State State;
		Sample S;
		S.BerthM=N*Radius;
		S.BerthNose=Forward;
		S.HereM=S.BerthM;
		S.Nose=Forward;
		S.Right=Right;
		S.Roof=N;
		double HeatPeak=0.;
		double PeakBank=0.;
		Controls Last;
		int Number=0;
		double LastFrame=Frame;
		double StopTurning=0.;
		entry::Thermal Thermal;
		Vec3d Rate;
		double Gear=1.;
		double Time=0.;
		double OutSec=0.;
		double Next=0.;
		while (Time<185. && Pilot.Now!=Stage::Hover)
		{
			// A delayed input just before a dropped frame is the
			// worst case when game mode ticks after the hull.
			++Number;
			const double FrameTime = Delayed && (Number%139==7 || Number%147==18) ? .22 : Frame;
			const double Dt=MotionSeconds(FrameTime);
			const double Height=planet::length(S.HereM)-Radius;
			const double Gap=Height;
			if (Height>113.) { Gear=std::max(0.,Gear-Dt/3.38); }
			const double Limit=Ratio*std::min(4000.,25.+Gap*.35);
			const auto Previous=Pilot.Now;
			S.LimitMps=Gear>.001 ? std::min(250.,Limit) : Limit;
			S.GapM=Gap;
			Environment Env;
			Env.Density=RelativeDensity(Sea,Height,S.TopM);
			Env.Gravity=9.81*std::pow(Radius/(Radius+Height),2.);
			Env.Agility=1.05;
			Env.EnginePower=Ratio/1.05;
			Env.LimitMps=S.LimitMps;
			Env.GroundGapM=Gap;
			Env.Gear=Gear>.001;
			Env.Turbulence=.3;
			const bool Directed = WithGuidance && Pilot.Now>=Stage::Coast;
			if (Directed)
			{
				arrival::Sample Data;
				Data.HereM=S.HereM;
				Data.GroundM=S.BerthM;
				Data.Nose=S.Nose;
				Data.Right=S.Right;
				Data.Roof=S.Roof;
				Data.VelocityMps=S.VelocityMps;
				Data.TopM=S.TopM;
				Data.TerrainRadiusM=Radius;
				Data.SeaLevelDensity=Sea;
				Data.Port=true;
				Data.WithinRadio=planet::length(S.HereM-S.BerthM)<4000.;
				Guide.Update(Dt,Data,Env,State);
			}
			auto Command=Pilot.Drive(Dt,S,Directed ? &Guide.Now : nullptr,Miss);
			if (Delayed)
			{
				std::swap(Last,Command);
				Command.Rates=Command.Rates*(LastFrame/FrameTime);
				LastFrame=FrameTime;
			}
			PeakBank=std::max(PeakBank,std::abs(Pilot.Bank));
			if (Pilot.Now==Stage::Turn) { StopTurning=Time; }
			Require(Gap>=0.,"remained above terrain");
			const auto Up=planet::normalized(S.HereM);
			if (Env.Density==0.) { OutSec+=Dt; }
			const Vec3d Air=Right*(Wind*std::clamp(Env.Density*15.,0.,1.));
			const int Steps=static_cast<int>(std::ceil(120.*Dt));
			const double H=Dt/Steps;
			for (int I=0; I<Steps; ++I)
			{
				Env.WindMps=S.Local(Air);
				const auto Result=Step(H,Env,Command,State,S.Local(S.VelocityMps),S.Local(Up),Rate);
				const auto Rotation=S.Nose*Result.RotationRad.x+S.Right*Result.RotationRad.y+S.Roof*Result.RotationRad.z;
				S.Right=Rotate(S.Right,Rotation);
				S.Roof=Rotate(S.Roof,Rotation);
				S.Nose=Rotate(S.Nose,Rotation);
				Rate=Result.Rate;
				const Vec3d DV=S.Nose*Result.DeltaMps.x+S.Right*Result.DeltaMps.y+S.Roof*Result.DeltaMps.z;
				S.HereM=S.HereM+(S.VelocityMps+DV*.5)*H;
				S.VelocityMps=S.VelocityMps+DV;
			}
			Thermal.Step(Dt,Env.Density,S.Local(S.VelocityMps-Air));
			if (Pilot.Now==Stage::Descent) { HeatPeak=std::max(HeatPeak,Thermal.Sheath); }
			Time+=Dt;
			if (Log && (Pilot.Now!=Previous || Time>=Next || Guide.Now.Mode!=PreviousAdvice))
			{
				if (Directed) { std::printf("advice %2d  d%5.0f  target %5.0f m/s  ",int(Guide.Now.Mode),Guide.Now.RangeM,Guide.Now.TargetMps); }
				PreviousAdvice=Guide.Now.Mode;
				std::printf("t=%5.1f phase=%d H=%6.0f G=%6.0f V=%5.0f vz=%6.1f P=%3.0f B=%3.0f Y=%4.0f E=%.2f\n",Time,int(Pilot.Now),
					Height,Pilot.Distance,planet::length(S.VelocityMps),Pilot.ClimbMps,57.3*Pilot.Pitch,57.3*Pilot.Bank,57.3*Pilot.HeadingError,Thermal.Sheath);
				Next=Time+3.;
			}
		}
		if (Log) { std::printf("transit %.0f Hz  P%.2f  air %.2f  wind%+.0f  radius %.0f  out %.1fs  max h %.1fkm  reach %.1fkm  E %.2f  turn %.0fs  finish %.1fs  xyz %.2f %.2f\n",
			1./Frame,Ratio,Sea,Wind,Radius*.001,OutSec,Pilot.Summit*.001,Pilot.MaxDistance*.001,HeatPeak,StopTurning,Time,Pilot.Distance,Pilot.Height); }
		Require(PeakBank>.645 && PeakBank<1.28,"meaningful bank without rollover");
		Require(HeatPeak>.11,"compression during descent");
		Require(Pilot.Now==Stage::Hover,"came home");
		Require(OutSec>7. && Pilot.Summit>33300.,"left the atmosphere");
		Require(Pilot.Distance<5. && std::abs(Pilot.Height-Flight::HoverM)<5.,"home pad");
		if (WithGuidance)
		{
			Require(Pilot.OnPath && Pilot.Held,"captured return glide and tower handoff");
			Require(Pilot.MissedTurn==Miss,"go-around only on intentional overrun");
			if (Miss) { Require(Pilot.LowestPassM>82.,"positive clearance on go-around"); }
		}
	}
}

int main(int Argc, char**)
{
	if (Argc==1)
	{
		for(double Dt : {1./20.,1./32.,1./60.,1./120.})
		for(double Ratio : {.83,1.05,1.25})
		for(double Wind : {-17.,0.,17.})
		for(double Air : {.58,1.,1.32}) { Exercise(Dt,Ratio,Air,Wind,640000.,false); }
		for(double Dt : {1./20.,1./37.,1./60.})
		for(double Wind : {-14.,14.}) { Exercise(Dt,1.05,1.,Wind,640000.,false,true); }
		for (double Dt : {1./20.,1./33.,1./60.})
		for (bool Miss : {false,true})
		for (bool Delay : {false,true})
		{
			Exercise(Dt,.83,.58,-17.,470000.,false,Delay,true,Miss);
			Exercise(Dt,1.05,1.,5.,640000.,false,Delay,true,Miss);
			Exercise(Dt,1.25,1.32,17.,1350000.,false,Delay,true,Miss);
		}
	}
	else { Exercise(1./32.,1.05,1.,5.,640000.,true,false,true,Argc>2); }
	std::printf("Transit %d flights %d checks\n",Flights,Checks);
}
