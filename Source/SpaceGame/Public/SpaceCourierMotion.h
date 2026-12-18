#pragma once

#include <algorithm>
#include <cmath>

// The prop is carried by hand. The six storage cases on the wall are a
// separate representation of the player's bulk freight. Lengths in cm.
namespace wyvern::courier
{
	constexpr double Width = 57.4;
	constexpr double Depth = 42.4;
	constexpr double Height = 38.4;
	constexpr double RailY = 26.;
	constexpr double RailZ = 8.;
	constexpr double RackX = -317.8;
	constexpr double BaseY = -88.2;
	constexpr double BaseZ = 125.8;
	constexpr double DrawerY = -79.3;
	constexpr double DrawerZ = BaseZ + 2.3;
	// 12.1 cm of the extended carriage stays on the fixed rollers.
	// This brings the heavy case to a 50 cm reach before the lift.
	constexpr double DrawerStroke = 24.5;
	constexpr double CaseZ = DrawerZ + 2.4 + Height*.5;
	constexpr double DeckStandY = 19.6;
	constexpr double ReachStandY = -4.8;
	constexpr double HoldingZ = 109.;
	constexpr double HoldingX = 43.;
	constexpr double BendStandX = 59.;

	enum class Task { Approach, Lift, Holding, Lower, Take, Secure };
	inline bool IsRack(Task What) { return What==Task::Take || What==Task::Secure; }
	inline double Seconds(Task What)
	{
		switch (What)
		{
		case Task::Lift: return 1.22;
		case Task::Lower: return .94;
		case Task::Take: return 1.91;
		case Task::Secure: return 1.96;
		default: return 0.;
		}
	}

	// Preserve the grasp and release beats through a long render frame,
	// without slowing ordinary 15 Hz or faster gameplay.
	inline double Advance(double Dt) { return std::clamp(Dt,0.,.072); }

	// Single progress curve for both directions. This keeps contact with
	// the moving tray and places the feet back in exactly the same sockets.
	inline double Ease(double A,double B,double T)
	{
		const double X=std::clamp((T-A)/(B-A),0.,1.);
		return X*X*(3.-2.*X);
	}

	// The wrist rises past the shoulder on the high shelf. The back
	// inclines first and the clavicles then rotate the last few cm
	// toward each rail. Preserve a little elbow flexion at full reach.
	inline double HingeRad(double ExtensionCm)
	{
		return std::clamp((ExtensionCm+.8)*.019,.0,.236);
	}
	inline double ShoulderRad(double ExtensionCm)
	{
		return std::clamp((ExtensionCm+2.8)*.073,.0,.50);
	}

	struct Motion
	{
		double Reach = 0.;    // Arms following the grip targets
		double Grip = 0.;     // Fingers closing around the rails
		double Bend = 0.;     // Leg flexion and hip hinge
		double FromRest = 0.; // Lateral travel from the support to the torso
		double HeightMix = 0.;
		double LiftCm = 0.;   // Clearance over the stops
		double Slide = 0.;
		double StandY = DeckStandY;
	};

	inline Motion Sample(Task What,double SecondsIn)
	{
		if (What==Task::Approach) { return {}; }
		if (What==Task::Holding) { return {1.,1.,0.,1.,1.}; }
		const bool Out = What==Task::Take || What==Task::Lift;
		const double Time=std::clamp(SecondsIn/Seconds(What),0.,1.);
		const double U=Out ? Time : 1.-Time;
		Motion P;
		if (IsRack(What))
		{
			P.Slide = Ease(.0,.235,U)-Ease(.608,.793,U);
			P.StandY = DeckStandY+(ReachStandY-DeckStandY)*(1.-Ease(.507,.796,U));
			P.Reach = Ease(.082,.31,U);
			P.Grip = Ease(.264,.334,U);
			P.FromRest = Ease(.397,.668,U);
			P.HeightMix = Ease(.801,.999,U);
			P.LiftCm = 6.9*(Ease(.335,.448,U)-Ease(.718,.974,U));
		}
		else
		{
			P.Bend = Ease(.0,.358,U)-Ease(.438,.981,U);
			P.Reach = Ease(.087,.362,U);
			P.Grip = Ease(.323,.408,U);
			P.FromRest = Ease(.455,.911,U);
			P.HeightMix = Ease(.412,.968,U);
			P.LiftCm = 3.2*(Ease(.41,.574,U)-Ease(.75,.917,U));
		}
		return P;
	}

	// Intersect the front plate and, if present, the visible face above
	// it. Ignore the six pull-out storage cases and their separate latches.
	inline bool Aimed(double X,double Y,double Z,double Dx,double Dy,double Dz,bool Occupied)
	{
		if (Dy>=-.18 || Y<DrawerY || std::abs(X-RackX)>94.) { return false; }
		const auto Hits = [&](double AtY,double HalfWidth,double Bottom,double Top)
		{
			const double T=(AtY-Y)/Dy;
			const double Where=Z+T*Dz;
			return T>=0. && T<164. && std::abs(X+T*Dx-RackX)<=HalfWidth && Where>=Bottom && Where<=Top;
		};
		if (Hits(DrawerY+28.,30.,DrawerZ-4.,DrawerZ+6.)) { return true; }
		if (Occupied) { return Hits(DrawerY+Depth*.5,28.,CaseZ-Height*.5,CaseZ+Height*.5); }
		// The empty bed can be addressed from above at any point on it.
		if (Dz>=-.06) { return false; }
		const double T=(DrawerZ+3.-Z)/Dz;
		return T>=0. && T<164. && std::abs(X+T*Dx-RackX)<31. && std::abs(Y+T*Dy-DrawerY)<23.;
	}
}
