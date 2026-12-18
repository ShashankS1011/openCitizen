#pragma once

#include "PlanetTypes.h"

#include <algorithm>

// Wyvern local metres. Build dimensions are authored in build_wyvern_landing.py.
// Each yoke uses one uniform scale. Only the seal deforms. Both knee links
// retain their length and all four corners of a shoe lie on one contact plane.
namespace spaceflight::leg
{
	using planet::Vec3d;
	constexpr double AnkleZ = .222;
	constexpr double TopPinZ = .797;
	constexpr double BasePinZ = .318;
	constexpr double PinX = .148;
	constexpr double Link = .353;
	constexpr double LowerSeal = .366;
	constexpr double UpperSeal = .680;
	constexpr double MinStroke = -.164;
	constexpr double MaxStroke = .216;
	constexpr double MaxSlope = .29;
	constexpr int Count = 3;
	constexpr Vec3d StationM[Count] = {{7.45,0.,-1.45}, {-2.20,-3.15,-1.45}, {-2.20,3.15,-1.45}};

	struct Surface
	{
		double HeightM = -100.; // local Z relative to the uncompressed foot
		double ForwardGrade = 0.;
		double RightGrade = 0.;
	};

	constexpr double Fade(const double Lo, const double Hi, const double Value)
	{
		const double T = std::clamp((Value-Lo)/(Hi-Lo),0.,1.);
		return T*T*(3.-2.*T);
	}

	struct Position
	{
		Vec3d OriginM;
		double Pitch = 0., Yaw = 0.;
		double Scale = 1.;
		double Stroke = 0.;
		double SealScale = 1.;
		Vec3d Normal{0.,0.,1.};
		Vec3d Top{PinX,0.,TopPinZ};
		Vec3d Base, Knee;
		double Residual = 0.;
		bool Loaded = false;
	};

	// Open first, then lower the leg. On the return stroke the foot has
	// disappeared behind the hull by the time the doors start closing.
	constexpr double Door(const double Gear) { return Fade(0.,.267,Gear); }

	inline Position Solve(const int Id, const double Gear, const bool Landed, const Surface& Floor)
	{
		Position P;
		P.OriginM = StationM[Id];
		const double Fold = 1.-Fade(.25,1.,Gear);
		if (Id==0)
		{
			P.Scale = .91;
			P.Pitch = planet::kPi*.5*Fold;
			P.Yaw = -planet::kPi*(71./180.)*Fold;
			// Retract around the high pivot, then slide the folded carriage
			// under the instrument well once the toe clears the sill.
			const double Forward = .453*Fold+.30*Fade(.14,.58,Fold)*(1.-Fade(.90,1.,Fold));
			P.OriginM.x += Forward-1.10*std::sin(P.Pitch);
			P.OriginM.z += .195*Fold+1.10*(1.-std::cos(P.Pitch));
		}
		else { P.OriginM.z += 1.15*Fold; }

		// Near touchdown the free piston hangs just below neutral. At contact
		// fit the measured height including any chassis movement already
		// caused by the common landing spring. Never apply that stroke twice.
		const double Reach = Fade(.85,1.,Gear);
		const double Near = Fade(-.47,Landed ? -.164 : -.03,Floor.HeightM)*Fade(.94,1.,Gear);
		const double Weight = Landed ? Near : Fade(-.042,.015,Floor.HeightM)*Near;
		const double Grade = std::hypot(Floor.ForwardGrade,Floor.RightGrade);
		const double Factor = Near * (Grade > MaxSlope ? MaxSlope / Grade : 1.);
		P.Normal = normalized(Vec3d(-Factor*Floor.ForwardGrade,-Factor*Floor.RightGrade,1.));
		const double Rise = AnkleZ*(1./P.Normal.z-1.);
		const double Fit = Floor.HeightM/P.Scale+Rise;
		const double Hang = -.031*Reach;
		// A loaded shoe may extend farther to stay on an uneven surface.
		// When flying out, release the ankle instead of reaching after it.
		const double Goal = Landed ? Fit : std::max(Hang, Fit);
		P.Stroke = std::clamp(Hang+Weight*(Goal-Hang),MinStroke,MaxStroke);
		P.Residual = (P.Stroke-Fit)*P.Scale;
		P.Loaded = Landed && Gear>.995 && std::abs(P.Residual)<.014;
		P.SealScale = 1.-P.Stroke/(UpperSeal-LowerSeal);
		P.Base = {PinX,0.,BasePinZ+P.Stroke};
		const double Half = (P.Top.z-P.Base.z)*.5;
		P.Knee = {PinX+std::sqrt(std::max(.0,Link*Link-Half*Half)),0.,P.Base.z+Half};
		return P;
	}

	// The visible toe is inset from the walk-up trigger furthest astern.
	constexpr Vec3d RampToeM{-11.1454,0.,-1.4341};
	constexpr double RampHingeX = -6.78, RampLipM = .016;
	inline double FitRamp(const Surface& Floor)
	{
		if (std::abs(Floor.HeightM) > .85) { return 0.; }
		// Rotating the ramp also moves its toe fore and aft. Include the
		// grade so the contact target follows that displacement on a slope.
		const double X = RampToeM.x-RampHingeX, Z = RampToeM.z;
		const double Grade = std::clamp(Floor.ForwardGrade,-.45,.45);
		const double Limit = 8.*planet::kPi/180.;
		double Angle = 0.;
		for (int I=0; I<3; ++I)
		{
			const double Ox = X*std::cos(Angle)-Z*std::sin(Angle);
			const double Oz = X*std::sin(Angle)+Z*std::cos(Angle);
			const double Error = Oz-Z-Grade*(Ox-X)-Floor.HeightM-RampLipM;
			Angle = std::clamp(Angle-Error/(Ox+Grade*Oz),-Limit,Limit);
		}
		return Angle;
	}
}
