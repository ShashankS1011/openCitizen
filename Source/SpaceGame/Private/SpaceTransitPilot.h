#pragma once

#include "SpaceFlightModel.h"
#include "SpaceReturnDirector.h"

#include <algorithm>
#include <cmath>

// Automated acceptance flight around a spherical world. Consume only
// instruments visible to a pilot and return ordinary helm commands.
namespace spaceflight::transit
{
	struct Sample
	{
		Vec3d HereM, BerthM, BerthNose;
		Vec3d Nose, Right, Roof;
		Vec3d VelocityMps;
		double GapM = 0.;
		double LimitMps = 0.;
		double TopM = 30000.;

		Vec3d Local(const Vec3d& V) const { return {dot(Nose,V),dot(Right,V),dot(Roof,V)}; }
	};

	enum class Stage { Lift, Climb, Upper, Coast, Turn, Entry, Descent, Valley, Acquire, Hover };

	struct Flight
	{
		Stage Now = Stage::Lift;
		double Time = 0.;
		double Height = 0.;
		double Distance = 0.;
		double Pitch = 0.;
		double Bank = 0.;
		double HeadingError = 0.;
		double Path = 0.;
		double ReturnSlope = 0.;
		double Summit = 0.;
		double MaxDistance = 0.;
		double PeakSpeed = 0.;
		double ClimbMps = 0.;
		static constexpr double HoverM = 135.;
		bool MissedTurn = false;
		bool Late = false;
		bool Held = false;
		bool OnPath = false;
		double LowestPassM = 1.e20;
		Vec3d FlyPast;

		void Advance(Stage Next)
		{
			Now = Next;
			Time = 0.;
		}

		Controls Drive(double Dt, const Sample& S, const arrival::Reading* Cue = nullptr, bool TestMiss = false)
		{
			using planet::normalized;
			using planet::length;
			using planet::smoothstep;
			const Vec3d GravityUp=normalized(S.HereM);
			const Vec3d BerthUp=normalized(S.BerthM);
			const auto Level = [&](const Vec3d& P) { return P-GravityUp*dot(GravityUp,P); };
			const Vec3d NoseH=normalized(Level(S.Nose));
			const Vec3d RightH=cross(GravityUp,NoseH);
			const Vec3d HomeH=normalized(Level(BerthUp));
			const Vec3d Departure=normalized(Level(S.BerthNose));
			const Vec3d Direction=Now<Stage::Turn ? Departure : HomeH;
			const double Speed=length(S.VelocityMps);
			const double TargetHeight=S.TopM+7700.;
			Height=length(S.HereM)-length(S.BerthM);
			Distance=length(S.BerthM)*std::atan2(length(cross(BerthUp,GravityUp)),dot(BerthUp,GravityUp));
			Pitch=std::asin(std::clamp(dot(S.Nose,GravityUp),-1.,1.));
			Bank=std::atan2(-dot(GravityUp,S.Right),dot(GravityUp,S.Roof));
			HeadingError=std::atan2(dot(Direction,RightH),dot(Direction,NoseH));
			if (Cue && Now>=Stage::Turn) { HeadingError=Cue->HeadingRad; }
			if (Now==Stage::Turn && HeadingError< -2.43) { HeadingError+=2.*planet::kPi; }
			ClimbMps=dot(S.VelocityMps,GravityUp);
			Summit=std::max(Summit,Height);
			MaxDistance=std::max(MaxDistance,Distance);
			PeakSpeed=std::max(PeakSpeed,Speed);
			Time+=MotionSeconds(Dt);

			double RollGoal=0.;
			double PitchGoal=0.;
			double YawRate=std::clamp(HeadingError*1.7,-.72,.72);
			Controls C;
			switch (Now)
			{
			case Stage::Lift:
				C.Stick.z=1.;
				if (Height>143.) { Advance(Stage::Climb); }
				break;
			case Stage::Climb:
			case Stage::Upper:
				C.Stick={1.,0.,.21*(1.-smoothstep(180.,850.,Height))};
				PitchGoal=std::clamp((TargetHeight-Height)/std::max(3100.,Speed*2.76),-.17,.824);
				if (Now==Stage::Climb && Height>.43*S.TopM) { Advance(Stage::Upper); }
				if (Height>S.TopM+3100.) { Advance(Stage::Coast); }
				break;
			case Stage::Coast:
				C.Stick.x=.96;
				PitchGoal=std::clamp((TargetHeight-Height)/std::max(2300.,Speed*2.3),-.21,.43);
				if (Time>5.72 && Distance>62500.) { Advance(Stage::Turn); }
				break;
			case Stage::Turn:
				PitchGoal=std::clamp((TargetHeight-Height)/std::max(2100.,Speed*1.93),-.32,.44);
				RollGoal=.887*smoothstep(.04,.81,HeadingError);
				C.Stick.x=.528;
				YawRate=std::clamp(YawRate,-.554,.554);
				if (std::abs(HeadingError)<.042 && std::abs(Bank)<.15)
				{
					ReturnSlope=(Height-HoverM)/std::max(1000.,Distance);
					Advance(Stage::Entry);
				}
				break;
			case Stage::Entry:
			case Stage::Descent:
			case Stage::Valley:
			{
				if (Cue)
				{
					// Follow the recommended flight-path marker and speed. On
					// one run deliberately delay the final deceleration and
					// keep this heading past the berth until warned.
					OnPath |= Cue->OnGlide;
					if (TestMiss && Now==Stage::Valley && Cue->ArcM<570. && !Late && !MissedTurn)
					{
						Late = true;
						FlyPast = NoseH;
					}
					if (Cue->Mode==arrival::Advice::GoAround)
					{
						MissedTurn = true;
						Late = false;
					}
					if (Late || Cue->Mode==arrival::Advice::GoAround)
					{
						LowestPassM = std::min(LowestPassM,S.GapM);
					}
					Path = Cue->PathM;
					if (Late)
					{
						const auto Along = normalized(Level(FlyPast));
						YawRate = std::clamp(std::atan2(dot(Along,RightH),dot(Along,NoseH)),-.22,.22);
						PitchGoal = std::clamp((Cue->HoverM+46.-Cue->HeightM)/410.,-.387,.24);
						C.Stick.x = 1.;
					}
					else
					{
						PitchGoal = Cue->PitchRad;
						C.Stick.x = std::clamp(Cue->TargetMps/std::max(1.,S.LimitMps),0.,1.);
						RollGoal = std::clamp(HeadingError*1.43,-.42,.42);
						if (Cue->Mode==arrival::Advice::Climb) { C.Stick.z=.42; }
						if (Cue->Mode==arrival::Advice::Brake && !Cue->Near) { C.Brake=true; }
					}
					if (Now==Stage::Entry && Height<S.TopM-1200.) { Advance(Stage::Descent); }
					if (Now==Stage::Descent && Height<4200.) { Advance(Stage::Valley); }
					if (Cue->Near && (!TestMiss || MissedTurn) && Cue->Mode!=arrival::Advice::GoAround
						&& Cue->Mode!=arrival::Advice::Climb)
					{
						Advance(Stage::Acquire);
					}
					break;
				}
				Path=HoverM+ReturnSlope*Distance;
				const double Correction=std::clamp((Path-Height)/std::max(360.,Speed*2.),-.286,.363);
				PitchGoal=std::clamp(-std::atan(ReturnSlope)+Correction,-.854,.293);
				const double Course=std::hypot(Distance,Height-HoverM);
				const double Requested=std::clamp(Course*.214,24.,4910.);
				C.Stick.x=std::clamp(Requested/std::max(1.,S.LimitMps),.075,1.);
				RollGoal=std::clamp(HeadingError*1.43,-.42,.42);
				if (S.GapM<235. && ClimbMps< -17.)
				{
					PitchGoal=.07;
					C.Stick.z=.35;
				}
				if (Now==Stage::Entry && Height<S.TopM-1200.) { Advance(Stage::Descent); }
				if (Now==Stage::Descent && Height<4200.) { Advance(Stage::Valley); }
				if (Distance<378.) { Advance(Stage::Acquire); }
				break;
			}
			case Stage::Acquire:
			{
				if (Cue)
				{
					C.Stick = S.Local(Cue->WantedMps)*(1./std::max(1.,S.LimitMps));
					YawRate = 0.;
					if (Cue->RangeM<4.7 && Speed<6.)
					{
						Held = Cue->Mode==arrival::Advice::CallTower && Cue->Radio;
						Advance(Stage::Hover);
					}
					break;
				}
				const Vec3d Error=S.BerthM+BerthUp*HoverM-S.HereM;
				const double Range=length(Error);
				const Vec3d Wanted=Error*std::min(.377,87./std::max(1.,Range));
				C.Stick=S.Local(Wanted)*(1./std::max(1.,S.LimitMps));
				YawRate=0.;
				if (Range<5. && Speed<6.) { Advance(Stage::Hover); }
				break;
			}
			case Stage::Hover:
				C.Brake=true;
				YawRate=0.;
				break;
			}
			// Express a horizon-referenced turn as body pitch and yaw.
			// The pilot can bank throughout the turn with a free horizon.
			const Vec3d Rates=S.Local(GravityUp*YawRate+RightH*(2.41*(Pitch-PitchGoal)));
			C.Rates={Rates.x+2.31*(Bank-RollGoal),Rates.y,Rates.z};
			return C;
		}
	};
}
