#include "SpaceReturnDirector.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::arrival
{
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::normalized;
	using planet::smoothstep;

	namespace
	{
		Vec3d Flat(const Vec3d& V, const Vec3d& Up)
		{
			return V - Up * dot(V,Up);
		}

		Vec3d UnitOr(const Vec3d& V, const Vec3d& Fallback)
		{
			return dot(V,V) > 1.e-14 ? normalized(V) : Fallback;
		}

		double ClearanceLimit(const double GapM)
		{
			return std::clamp(25.+.35*GapM,25.,4000.);
		}
	}

	Vec3d Sample::Local(const Vec3d& V) const
	{
		return {dot(Nose,V),dot(Right,V),dot(Roof,V)};
	}

	Vec3d Sample::World(const Vec3d& V) const
	{
		return Nose*V.x + Right*V.y + Roof*V.z;
	}

	Stop PredictStop(const Sample& S, const Environment& Current, const State& Pilot)
	{
		Stop Result;
		if (Current.Landed || Current.EnginePower<=.0 || S.Cruise) { return Result; }
		const double Radius = length(S.HereM);
		Vec3d V = S.Local(S.VelocityMps);
		Vec3d Travel;
		const Vec3d Radial = S.Local(S.HereM);
		State Trial = Pilot;
		Environment E = Current;
		E.WindMps = Pilot.WindMps;
		E.Turbulence = Pilot.Turbulence;
		Controls In;
		In.Brake = true;
		In.GearLocked = Current.Gear;
		// Maintain non-altitude caps, including damaged drives and gear.
		// The ceiling falls further on the way down. Ignore new terrain
		// beyond the measured patch, which the separate forward scan tests.
		const double Ratio = Current.LimitMps/ClearanceLimit(Current.GroundGapM);
		constexpr double StepSec = 1./40.;
		for (int i=0; i<256 && dot(V,V)>.49; ++i)
		{
			const Vec3d P = Radial + Travel;
			const double R = length(P);
			const double Rise = R - Radius;
			const Vec3d Vertical = normalized(P);
			E.Gravity = Current.Gravity*Radius*Radius/std::max(1.,R*R);
			E.GroundGapM = std::max(0.,Current.GroundGapM+Rise);
			E.LimitMps = std::min(Current.LimitMps,Ratio*ClearanceLimit(E.GroundGapM));
			if (S.TopM>0. && S.TerrainRadiusM>0.)
			{
				E.Density = RelativeDensity(S.SeaLevelDensity,R-S.TerrainRadiusM,S.TopM);
			}
			const auto Applied = Step(StepSec,E,In,Trial,V,Vertical,{});
			Travel = Travel + (V+Applied.DeltaMps*.5)*StepSec;
			V = V+Applied.DeltaMps;
			Result.FallM = std::max(Result.FallM,Radius-length(Radial+Travel));
			Result.Seconds += StepSec;
		}
		Result.TravelM = S.World(Travel);
		Result.Valid = dot(V,V)<1.;
		return Result;
	}

	void Director::Update(const double Dt, const Sample& S, const Environment& Current, const State& Pilot)
	{
		const double Radius = length(S.HereM);
		const double GoalRadius = length(S.GroundM);
		const double Speed = length(S.VelocityMps);
		if (Current.Landed || !(Radius>1.) || !(GoalRadius>1.) || !std::isfinite(Speed))
		{
			*this = {};
			return;
		}

		// The shortest path follows the local tangent to a great circle.
		// Pointing through the planet would be hazardous beyond the horizon.
		const Vec3d Up = normalized(S.HereM);
		const Vec3d Dest = normalized(S.GroundM);
		const Vec3d Forward = UnitOr(Flat(S.Nose,Up),normalized(cross(S.Right,Up)));
		const Vec3d Right = cross(Up,Forward);
		const Vec3d Tangent = Flat(Dest,Up);
		const Vec3d Home = length(Tangent)*GoalRadius>.36 ? normalized(Tangent) : Forward;
		const Vec3d Horizontal = Flat(S.VelocityMps,Up);
		Now = {};
		Now.Port = S.Port;
		Now.Radio = S.Port && S.WithinRadio;
		Now.Cleared = S.Cleared;
		Now.Occupied = S.Occupied;
		Now.HoverM = S.Port ? 135. : 72.;
		Now.HeightM = Radius-GoalRadius;
		const double HeightError = Now.HeightM-Now.HoverM;
		Now.ArcM = GoalRadius*std::atan2(length(Tangent),dot(Up,Dest));
		Now.RangeM = std::hypot(Now.ArcM,HeightError);
		Now.ApproachM = Home*Now.ArcM - Up*HeightError;
		Now.ClimbMps = dot(S.VelocityMps,Up);
		Now.GroundSpeedMps = length(Horizontal);
		Now.ClosingMps = dot(S.VelocityMps,UnitOr(Now.ApproachM,{}));
		Now.Near = Now.RangeM<456.;
		const double Turn = std::atan2(dot(Home,Right),dot(Home,Forward));
		// Preserve the pilot's chosen turn direction near the antipode.
		const double SignedTurn = std::abs(Turn)>3.04 && std::abs(LastHeadingRad)>2.87
			? std::copysign(std::abs(Turn),LastHeadingRad) : Turn;
		LastHeadingRad = SignedTurn;
		Now.HeadingRad = SignedTurn;
		Now.Aim = Home;

		if (S.Cruise || Current.EnginePower<=.0)
		{
			Now.Mode = S.Cruise ? Advice::LeaveCruise : Advice::Engines;
			return;
		}

		// Capture the glide on rollout. The pilot can take time turning
		// without accidentally capturing a shallow leg while flying away.
		const double Arc = Now.ArcM;
		const double Gap = Current.GroundGapM;
		const double Range = Now.RangeM;
		const double MaxSpeed = std::max(.001,Current.LimitMps*Pilot.Governor);
		const double Derivative = std::clamp(HeightError/std::max(1.,Arc),0.,1.07);
		if (!HasGlide && Arc>350. && std::abs(Turn)<.124 && Now.ClosingMps>=-.1 && !GoingAround)
		{
			Slope = Derivative;
			HasGlide = true;
		}
		Now.OnGlide = HasGlide;
		const double Glide = HasGlide ? Slope : Derivative;
		const double CrossCountry = std::clamp((Arc-4100.)*.074,0.,8200.);
		const double ReserveM = std::max(Glide*Arc,CrossCountry);
		const double Gradient = ReserveM<=Glide*Arc ? Glide : CrossCountry<8200. ? .074 : 0.;
		Now.PathM = Now.HoverM+ReserveM;
		const double Correct = std::clamp((Now.PathM-Now.HeightM)/std::max(360.,Speed*2.),-.29,.37);
		const double Rollout = 1.-smoothstep(.31,1.18,std::abs(SignedTurn));
		Now.PitchRad = std::clamp(-std::atan(Gradient)+Correct,-.84,.37)*Rollout;
		Now.TargetMps = std::min(MaxSpeed,std::clamp(Range*.214,24.,4910.))*(.52+.48*Rollout);

		const auto Braking = PredictStop(S,Current,Pilot);
		Now.CanStop = Braking.Valid;
		Now.BrakedAtM = Braking.TravelM;
		Now.StopM = length(Braking.TravelM);
		const double TowardsM = std::max(0.,dot(Braking.TravelM,UnitOr(Now.ApproachM,{})));
		Now.SecondsToBrake = Now.ClosingMps>1. ? (Range-TowardsM)/Now.ClosingMps : -1.;
		if (!GoingAround && Now.ClosingMps>26. && Range<1100.) { MinArcM = std::min(MinArcM,Arc); }
		// If still moving quickly across the mark, keep the pilot flying
		// out into clear air before asking for a 180-degree return.
		const bool Miss = MinArcM<162. && Arc>MinArcM+12. && Now.GroundSpeedMps>37. && Now.ClosingMps< -11.;
		const bool Late = Range<820. && Now.ClosingMps>36. && TowardsM>Range+std::max(19.,Speed*.13);
		if (!GoingAround && (Miss || Late) && Gap<570. && Range<1050.)
		{
			GoingAround = true;
			MissedForSec = 0.;
			Escape = UnitOr(Horizontal,Forward);
		}
		if (GoingAround)
		{
			MissedForSec += MotionSeconds(Dt);
			if (MissedForSec>2.35 && Gap>95. && (Speed<35. || Arc>530. || MissedForSec>5.35))
			{
				GoingAround = false;
				MinArcM = 1.e30;
				HasGlide = false;
				BrakeForSec = 0.;
			}
		}
		const bool InDanger = (S.TerrainAlert && Speed>28.)
			|| (Now.ClimbMps< -14. && Gap<235. && Gap<36.-1.8*Now.ClimbMps+1.2*Braking.FallM)
			|| (Now.ClimbMps< -6. && Braking.FallM+22.>Gap);
		ClimbForSec = InDanger ? .61 : std::max(.0,ClimbForSec-MotionSeconds(Dt));
		const bool NeedBrake = Now.ClosingMps>8. && Now.SecondsToBrake<1.24;
		BrakeForSec = NeedBrake ? .68 : std::max(.0,BrakeForSec-MotionSeconds(Dt));
		// A reversal directly above the pad has no meaningful heading.
		// Fly that leg level on the vertical jets until the hover capture.
		Overhead = !GoingAround && HeightError>350. && Arc<HeightError*(Overhead ? .39 : .24);
		Vec3d Course = Home;
		if (GoingAround)
		{
			Now.Mode = Advice::GoAround;
			Course = UnitOr(Flat(Escape,Up),Forward);
			Now.HeadingRad = std::atan2(dot(Course,Right),dot(Course,Forward));
			Now.PitchRad = Gap<230. ? .278 : .071;
			Now.TargetMps = std::min(MaxSpeed,MissedForSec<2.65 ? 90. : 21.);
		}
		else if (ClimbForSec>0.)
		{
			Now.Mode = Advice::Climb;
			Course = Forward;
			Now.HeadingRad = 0.;
			Now.PitchRad = .25;
			Now.TargetMps = std::min(MaxSpeed,93.);
		}
		else if (Now.Near)
		{
			const Vec3d Error = S.GroundM + Dest*Now.HoverM-S.HereM;
			const double Offset = length(Error);
			Now.WantedMps = Error * std::min(.377,std::min(MaxSpeed,87.)/std::max(1.,Offset));
			Now.Aim = UnitOr(Error,Forward);
			Now.TargetMps = length(Now.WantedMps);
			Now.PitchRad = 0.;
			Now.HeadingRad = 0.;
			const bool Ready = (Offset<24. || (Arc<22. && Now.HeightM<Now.HoverM)) && Speed<12.;
			Now.Mode = !Ready ? (BrakeForSec>0. ? Advice::Brake : Advice::Settle)
				: !S.Port ? Advice::Survey : S.Cleared ? Advice::Slot : S.Occupied ? Advice::Hold : Advice::CallTower;
			return;
		}
		else if (BrakeForSec>0.)
		{
			Now.Mode = Advice::Brake;
		}
		else if (Overhead)
		{
			Now.Mode = Current.Density<.35 ? Advice::Entry : Advice::Glide;
			Now.Vertical = true;
			Now.TargetMps = std::min(MaxSpeed,Range*.17);
			Now.Aim = UnitOr(Now.ApproachM,Up*(-1.));
			Now.WantedMps = Now.Aim*Now.TargetMps;
			Now.HeadingRad = 0.;
			Now.PitchRad = 0.;
			return;
		}
		else if (std::abs(SignedTurn)>.33)
		{
			Now.Mode = Advice::Turn;
		}
		else if (Now.PitchRad>.055)
		{
			Now.Mode = Advice::Depart;
		}
		else
		{
			Now.Mode = Current.Density<=.001 ? Advice::Coast
				: Current.Density<.35 && Now.ClimbMps< -70. ? Advice::Entry : Advice::Glide;
		}
		Now.Aim = Course*std::cos(Now.PitchRad)+Up*std::sin(Now.PitchRad);
		Now.WantedMps = Now.Aim*Now.TargetMps;
	}
}
