#include "SpaceReturnDirector.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

using namespace spaceflight;
using namespace spaceflight::arrival;
using planet::length;
using planet::normalized;
using planet::dot;
using planet::cross;

namespace
{
	int Checks = 0;
	double WorstRelative = 0.;
	void Need(bool Good,const char* Text)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"return director: %s\n",Text); std::abort(); }
	}

	constexpr double Radius = 640000.;
	Sample Leg(double Arc,double Height,double Heading = 0.)
	{
		Sample S;
		S.TerrainRadiusM = Radius;
		S.TopM = 30000.;
		S.SeaLevelDensity = 1.;
		S.Port = true;
		S.WithinRadio = std::hypot(Arc,Height)<4000.;
		S.HereM = {0.,0.,Radius+Height};
		S.GroundM = {Radius*std::sin(Arc/Radius),0.,Radius*std::cos(Arc/Radius)};
		S.Nose = {std::cos(Heading),std::sin(Heading),0.};
		S.Roof = {0.,0.,1.};
		S.Right = cross(S.Roof,S.Nose);
		return S;
	}

	Environment Conditions(const Sample& S)
	{
		Environment E;
		const double R = length(S.HereM);
		E.Gravity = 9.81*std::pow(Radius/R,2.);
		E.GroundGapM = R-Radius;
		E.LimitMps = std::clamp(25.+E.GroundGapM*.35,25.,4000.);
		E.Density = RelativeDensity(S.SeaLevelDensity,E.GroundGapM,S.TopM);
		return E;
	}

	constexpr double Dt = 1./60.;
	void Geometry()
	{
		for (const double Angle : {.01,.61,1.92,2.67,planet::kPi})
		for (const double Turn : {-2.7,-1.1,0.,1.8})
		{
			auto S = Leg(Radius*Angle,9950.,Turn);
			Director D;
			D.Update(Dt,S,Conditions(S),{});
			Need(std::abs(D.Now.ArcM-Radius*Angle)<.0001,"surface range along great circle");
			Need(std::abs(length(D.Now.Aim)-1.)<1.e-6,"normalized flight path");
			Need(Angle<.15 || D.Now.PitchRad>-.1,"no direct path through a planet");
			if (Angle<3.) { Need(std::abs(D.Now.HeadingRad+Turn)<.000001,"heading at pole"); }
			const auto Spin = Vec3d(.48,2.8,-.31);
			const Vec3d Ahead = D.Now.Aim;
			S.Nose=Rotate(S.Nose,Spin);
			S.Right=Rotate(S.Right,Spin);
			S.Roof=Rotate(S.Roof,Spin);
			S.HereM=Rotate(S.HereM,Spin);
			S.GroundM=Rotate(S.GroundM,Spin);
			Director R;
			R.Update(Dt,S,Conditions(S),{});
			Need(length(R.Now.Aim-Rotate(Ahead,Spin))<.0001,"route invariant under system rotation");
			const auto V = Vec3d(103.,4.,-19.);
			Need(length(S.Local(S.World(V))-V)<1.e-8,"axes reversible");
		}

		Director Turn;
		auto S = Leg(3200.,2500.,-3.10);
		Turn.Update(Dt,S,Conditions(S),{});
		S = Leg(3200.,2500.,3.13);
		Turn.Update(Dt,S,Conditions(S),{});
		Need(Turn.Now.Mode==Advice::Turn && Turn.Now.HeadingRad>0.,"steady turn at reciprocal heading");
		S = Leg(3200.,2500.,2.8);
		Turn.Update(Dt,S,Conditions(S),{});
		Need(Turn.Now.HeadingRad<0.,"release turn hysteresis");
	}

	Vec3d Brake120(Sample S, State Pilot, double Engine)
	{
		Vec3d Travel;
		const double Limit=Conditions(S).LimitMps;
		Controls Input;
		Input.Brake=true;
		for (int I=0; I<768 && length(S.VelocityMps)>.7; ++I)
		{
			Environment E = Conditions(S);
			E.LimitMps=Engine*std::min(E.LimitMps,Limit);
			E.EnginePower=Engine;
			E.WindMps=Pilot.WindMps;
			const Vec3d Local=S.Local(S.VelocityMps);
			const auto Imp = Step(1./120.,E,Input,Pilot,Local,S.Local(normalized(S.HereM)),{});
			const auto Delta = S.World(Imp.DeltaMps);
			const auto Move=(S.VelocityMps+Delta*.5)*(1./120.);
			Travel=Travel+Move;
			S.HereM=S.HereM+Move;
			S.VelocityMps=S.VelocityMps+Delta;
		}
		return Travel;
	}

	void Braking()
	{
		for (double H : {50.,135.,265.,640.,1150.,4500.,21000.,44000.})
		for (double Governor : {.39,1.})
		for (double Engine : {.62,1.})
		for (double Bank : {-.93,0.,.63})
		for (double Throttle : {.23,.76,1.02,1.63})
		{
			auto S = Leg(4500.,H,.141);
			const Vec3d Rotation = S.Nose*Bank;
			S.Right = Rotate(S.Right,Rotation);
			S.Roof = Rotate(S.Roof,Rotation);
			auto E = Conditions(S);
			E.EnginePower = Engine;
			E.LimitMps *= Engine;
			S.VelocityMps = Vec3d(.956,.23,-.21)*(E.LimitMps*Throttle);
			State Pilot;
			Pilot.WindMps = S.Local(Vec3d(-4.,14.,0.))*std::clamp(E.Density*15.,0.,1.);
			Pilot.Governor = Governor;
			Pilot.HoldMps = 570.;
			Pilot.Reserve = .43;
			const auto Prediction = PredictStop(S,E,Pilot);
			const auto Actual = Brake120(S,Pilot,Engine);
			const auto Error = length(Prediction.TravelM-Actual)/std::max(10.,length(Actual));
			WorstRelative=std::max(WorstRelative,Error);
			if (Error>.043)
			{
				std::fprintf(stderr,"stop prediction %.4f err, h%.0f power%.2f bank%.2f speed%.0f governor%.2f %.2f vs %.2f\n",
					Error,H,Engine,Bank,length(S.VelocityMps),Governor,length(Prediction.TravelM),length(Actual));
			}
			Need(Error<.043,"brake travel close to a 120 Hz stick-neutral stop");
			Need(Pilot.HoldMps==570. && Pilot.Reserve==.43 && !Pilot.Braking,"non-mutating prediction");
		}
	}

	void Terminal()
	{
		auto S=Leg(0.,135.);
		Director D;
		auto Read=[&](){ D.Update(Dt,S,Conditions(S),{}); return D.Now.Mode; };
		Need(Read()==Advice::CallTower && D.Now.Radio,"reserve manually while standing off");
		S.Occupied=true;
		Need(Read()==Advice::Hold,"unavailable pad");
		S.Occupied=false;
		S.Cleared=true;
		Need(Read()==Advice::Slot && D.Now.Cleared,"held pad");
		S=Leg(0.,72.);
		S.Port=false;
		Need(Read()==Advice::Survey && !D.Now.Radio,"wild landing surveyed");
		S=Leg(1.,125.);
		S.VelocityMps={65.,0.,-4.};
		Need(Read()!=Advice::CallTower,"no premature handoff");
		S=Leg(900.,132.);
		S.VelocityMps={110.,0.,-48.};
		Need(Read()==Advice::Climb,"recover low descent");
		S.VelocityMps={60.,0.,-3.};
		for (int I=0;I<23;++I) { Need(Read()==Advice::Climb,"alert hold"); }
		for (int I=0;I<18;++I) { Read(); }
		Need(Read()!=Advice::Climb,"alert release");
		S.Cruise=true;
		Need(Read()==Advice::LeaveCruise && !D.Now.CanStop,"cruise disables prediction");
		S.Cruise=false;
		auto E=Conditions(S);
		E.EnginePower=0.;
		D.Update(Dt,S,E,{});
		Need(D.Now.Mode==Advice::Engines,"engines offline");
		E.Landed=true;
		D.Update(Dt,S,E,{});
		Need(!D.Now.Valid() && !D.HasGlide,"landed release");
	}

	void Overhead()
	{
		for (double Air : {0.,.58,1.,1.2})
		for (bool Port : {false,true})
		{
			auto S=Leg(0.,42100.);
			S.SeaLevelDensity=Air;
			S.Port=Port;
			Director D;
			State Pilot;
			bool Ready=false;
			int Pulls=0;
			for (int I=0;I<7000;++I)
			{
				Environment E=Conditions(S);
				S.WithinRadio=E.GroundGapM<4000.;
				D.Update(Dt,S,E,Pilot);
				if (I==0) { Need(D.Now.Vertical,"directly overhead uses the vertical jets"); }
				Need(std::abs(D.Now.HeadingRad)<.001,"no heading singularity");
				if (D.Now.Mode==(Port ? Advice::CallTower : Advice::Survey)) { Ready=true; break; }
				Controls In;
				In.Brake=D.Now.Mode==Advice::Brake;
				if (D.Now.Mode==Advice::Climb) { In.Stick.z=1.; ++Pulls; }
				else { In.Stick=S.Local(D.Now.WantedMps)*(1./E.LimitMps); }
				const auto Imp=Step(Dt,E,In,Pilot,S.Local(S.VelocityMps),S.Local(normalized(S.HereM)),{});
				const auto Delta=S.World(Imp.DeltaMps);
				S.HereM=S.HereM+(S.VelocityMps+Delta*.5)*Dt;
				S.VelocityMps=S.VelocityMps+Delta;
				Need(E.GroundGapM>45.,"vertical return clears terrain");
			}
			if (!Ready || Pulls>0) { std::fprintf(stderr,"vertical h=%.1f alerts %d\n",D.Now.HeightM,Pulls); }
			Need(Ready && Pulls==0,"braked descent without emergency climb");
		}
	}
}

int main()
{
	Geometry();
	Braking();
	Terminal();
	Overhead();
	std::printf("Return director %d checks, worst braking error %.2f%%\n",Checks,WorstRelative*100.);
}
