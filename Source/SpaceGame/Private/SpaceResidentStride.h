#pragma once

#include "SpaceGroundProfile.h"
#include <cstdint>

// Distance in mesh centimetres. A resident may be shorter than the
// performance driving the skeleton. A 109 cm step by a 0.94-scale
// walker covers 116 cm of the original motion.
namespace SpaceResidentStride
{
	bool Enabled();
	bool IndividualWalks();
	inline bool bStopsThrough = true; // (-PriorStopCut)

	// Two performances at different stride lengths. Choose a starting
	// foot and a part of the four-stride cycle from the resident's own
	// seed, including when a group appears together already walking.
	struct FWalk
	{
		double Phase=0., LevelAge=0., Blend=0.;
		bool Left=true, LongStep=false;
		int Kind=-1; // a manner of their own (SpaceWalks.h), instead of either
		int Own=-1;  // the one that is theirs: another may be on for a while (in a call)
		double HandsFree=9.; // seconds since their hands were last wanted for something

		static FWalk Choose(std::uint32_t Seed)
		{
			std::uint32_t Key=Seed*0x9e3779b9u;
			Key=(Key^(Key>>16))*0x85ebca6bu;
			FWalk Walk;
			Walk.Phase=(Key&65535u)/16384.;
			Walk.Left=(Key&0x80000000u)!=0;
			// The slowest residents use the shorter stride to keep the
			// cadence of a stroll. Vary the two quicker walking paces.
			Walk.LongStep=Seed%3u!=0 && !(Key&0x00800000u);
			Walk.LevelAge=1.;
			return Walk;
		}

		// Return to the calibrated grade takes as stairs come into view.
		// A short landing between flights does not change the gait twice.
		double Advance(double Dt,bool OnGrade)
		{
			if ((!LongStep && Kind<0) || !(Dt>0. && Dt<.24)) { Blend=0.; return 0.; }
			LevelAge=OnGrade ? 0. : std::min(1.,LevelAge+Dt);
			Blend=std::clamp(Blend+(LevelAge>.64 ? 4.8 : -4.8)*Dt,0.,1.);
			return SpacePlayerStride::Ease(0.,1.,Blend);
		}

		// Match both toes, wrists and hips of the launch to the alternate
		// cycle over its 34..86 cm transfer, before the free-running clock
		// takes over. Match in distance, not seconds of the two clips.
		static double LaunchBias(const SpacePlayerStride::FSample& Take,double Travel,double Weight,double Stride=185.25)
		{
			using ETake=SpacePlayerStride::ETake;
			if (Weight<=0. || Take.Elapsed>=.51 || (Take.Take!=ETake::WalkStartL && Take.Take!=ETake::WalkStartR))
			{
				return 0.;
			}
			const double Align=Take.Take==ETake::WalkStartL ? .079 : .089;
			return Weight*(Align+(Travel+3.)*(1./Stride-1./156.09));
		}
	};

	struct FMotion
	{
		SpacePlayerStride::FFrame Frame;
		double ForwardCm = 0., RightCm = 0.;
		double Blocked = 0.;
		double Decelerating = 0.;

		// A long release in the relaxed walk pulls the support foot back
		// for one frame. Guard that foot only while moving straight ahead.
		// Sidestepping, starting a turn and stopping need their own motion.
		bool WalkingForward() const
		{
			return Blocked==0. && Decelerating==0. && Frame.Speed>40. && Frame.Speed<=215.
				&& Frame.Travel>0. && Frame.Forward>.97 && std::abs(Frame.Yaw)<.035;
		}

		// The route can ask for a full step while a pedestrian is waiting
		// at a door, walking around a column or being held back by traffic.
		// Advance the gait by the displacement the capsule actually made.
		bool Advance(double Dt,double X,double Y,double Climb,double Yaw,
			double WishForward,double WishRight,bool SameSupport)
		{
			const double Travel = std::hypot(X,Y);
			const double Wish = std::hypot(WishForward,WishRight);
			const double Time = SameSupport ? SpaceGround::ContactTime(Dt,Travel,Wish,Climb,std::cos(Yaw)) : Dt;
			if (!(Time>1.e-4 && Time<.102 && std::abs(Yaw)<.70 && std::abs(Climb)<54.
				&& Travel<=std::min(940.*Dt+1.,1.32*Dt*Wish+8.) && SameSupport))
			{
				*this = {};
				ForwardCm = WishForward;
				RightCm = WishRight;
				Frame = {Dt,Dt*Wish,0.,Wish,Wish,Wish>1. ? WishForward/Wish : 1.,Wish>=20.};
				return false;
			}

			const double Speed = Travel/Dt;
			if (Speed<4. && Wish>27.) { Blocked += Dt; } else { Blocked=0.; }
			const bool Hold = Blocked>0. && Blocked<.057 && Frame.Speed>27.;
			if (Speed<94. && Frame.Speed>=79. && Frame.Speed-Speed>480.*Dt && !Hold)
			{
				Decelerating = .126;
			}
			// (A body runs out over a third of a second. Below half its pace it was taken for one that sets off again: every stop showed a first step for two frames.)
			else if (bStopsThrough && Decelerating>0. && Speed<Frame.Speed-40.*Dt) { Decelerating=std::max(Decelerating,.126); }
			if (Speed>Frame.Speed+28.*Dt || Speed<6.) { Decelerating=0.; }
			Decelerating=std::max(0.,Decelerating-Dt);
			if (!Hold)
			{
				// +Y is the mesh's front. +X points toward its left hand.
				ForwardCm = Speed<4. ? 0. : Y/Dt;
				RightCm = Speed<4. ? 0. : -X/Dt;
			}
			const double Pace = Hold ? Frame.Speed : Speed<4. ? 0. : Speed;
			Frame = {Time,Travel,Yaw,Pace,std::max(Pace,Wish),Pace>1. ? ForwardCm/Pace : 1.,
				Pace>=16. && Decelerating<=0.};
			return true;
		}
	};

	enum class ESupport { Sweep, Level, Profile };

	// A flat plaza needs far fewer probes than stairs. Only cache a
	// moving floor patch if five measurements agree that it is level.
	// Invalidate on turning, rising, motion out of the patch or a cut.
	struct FSurvey
	{
		ESupport Support = ESupport::Sweep;
		double Age = 0., Travel = 0., Rise = 0., Turn = 0.;
		double Landing=0.;

		bool OnLanding(const SpaceGround::FProfile& Terrain,double Dt,bool Continuous)
		{
			// The grade blend ends before the last loaded toe rolls off.
			// Let it finish on the measured flat floor. The ankle solver
			// releases each foot on lift and never acquires a new tread here.
			const auto& Floor=Terrain.Samples[SpaceGround::FProfile::Radius];
			if (Terrain.Stairs()) { Landing=1.1; }
			else if (!Continuous || !(Dt>0. && Dt<.24) || Terrain.Valid || !Floor.Hit
				|| !Floor.Flat() || std::abs(Floor.Z)>=1.) { Landing=0.; }
			else { Landing=std::max(0.,Landing-Dt); }
			return !Terrain.Valid && Landing>0.;
		}

		bool Probe(double Dt,double Distance,double Climb,double Yaw,bool Continuous)
		{
			Age+=Dt;
			Travel+=Distance;
			Rise+=std::abs(Climb);
			Turn+=std::abs(Yaw);
			if (Continuous && Age<.31 && Rise<.12 && Travel<.08 && Turn<.002) { return false; }
			if (Continuous && Support==ESupport::Level && Age<.16
				&& Travel<16. && Turn<.21 && Rise<.32) { return false; }
			Age=Travel=Rise=Turn=0.;
			return true;
		}
	};

	// The centre-line probe already measured the path at +/-52 cm.
	// Add two at ankle width and fit the cross slope separately. Height
	// and the neighbouring normals must agree. An edge, a grate, or a
	// missing sample falls back to the two independent sole sweeps.
	template<typename TSide>
	ESupport Fit(SpaceGround::FProfile& Terrain, TSide Sample)
	{
		using FProfile = SpaceGround::FProfile;
		using FPlane = SpaceGround::FPlane;
		// A pedestrian advances from tread centre to tread centre. Keep a
		// loaded boot on the same mark until toe-off, including on the last
		// landing. Initial footprints and leg-length limits do not change.
		Terrain.HoldLimit=25.;
		if (Terrain.Stairs()) { return ESupport::Profile; }
		Terrain.Valid=false;
		const FPlane C = Terrain.Samples[FProfile::Radius];
		const FPlane B = Terrain.Samples[FProfile::Radius-4], F = Terrain.Samples[FProfile::Radius+4];
		if (!C.Hit || !B.Hit || !F.Hit || Terrain.Count!=0 || std::abs(C.Z)>8.) { return ESupport::Sweep; }

		const auto FitAlong = [C](FPlane A,FPlane D,bool Across,double& Grade,double& Curvature)
		{
			if (!A.Hit || !D.Hit) { return false; }
			const auto Slope = [Across](FPlane P) { return Across ? P.XGrade : P.YGrade; };
			const double Scale = Across ? FProfile::SideReach : FProfile::ForwardReach;
			const double Left = (C.Z-A.Z)/Scale, Right = (D.Z-C.Z)/Scale;
			const double Error = Across ? .10 : .092;
			if (!(std::abs(Left-.5*(Slope(A)+Slope(C)))<Error
				&& std::abs(Right-.5*(Slope(C)+Slope(D)))<Error
				&& std::abs(Left-Right)<.38 && std::max(std::abs(Left),std::abs(Right))<.78)) { return false; }
			Grade=.5*(Left+Right);
			Curvature=.5*(Right-Left)/Scale;
			return true;
		};

		double Incline=0., Bank=0., BendY=0., BendX=0.;
		if (!FitAlong(B,F,false,Incline,BendY)) { return ESupport::Sweep; }
		const FPlane Right=Sample(-FProfile::SideReach), Left=Sample(FProfile::SideReach);
		if (!FitAlong(Right,Left,true,Bank,BendX)) { return ESupport::Sweep; }
		if (std::abs(C.Z)<.22 && std::max({std::abs(B.Z),std::abs(F.Z),std::abs(Left.Z),std::abs(Right.Z)})<.35
			&& C.Flat() && B.Flat() && F.Flat() && Left.Flat() && Right.Flat()) { return ESupport::Level; }
		Terrain.Samples[FProfile::Radius].XGrade = Bank;
		Terrain.Center=C.Z;
		Terrain.Grade=Incline;
		Terrain.BendX=BendX;
		Terrain.BendY=BendY;
		Terrain.Valid=true;
		return ESupport::Profile;
	}
}
