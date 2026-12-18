#include "SpaceLandingGuidance.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::landing
{
	using planet::clampd;
	using planet::length;
	using planet::lerpd;
	using planet::smoothstep;

	double Reading::OffsetM() const
	{
		return std::hypot(PositionM.x, PositionM.y);
	}

	double Reading::DriftMps() const
	{
		return std::hypot(VelocityMps.x, VelocityMps.y);
	}

	bool Reading::Fits() const
	{
		return (SpanM <= 0. || WidthM <= SpanM * 1.05) && (ClearM <= 0. || RoofM + 3. <= ClearM);
	}

	bool Reading::Aligned() const
	{
		return OffsetM() < 1.35 && std::abs(YawRad) < .075 && UpDot > .998;
	}

	bool Reading::Steady() const
	{
		return Aligned() && GearDown && DriftMps() < 1.15 && std::abs(VelocityMps.z) < 1.45;
	}

	Step Guide(const double Dt, const Reading& Pad, Route& Path)
	{
		Step Out;
		const Vec3d P = Pad.PositionM;
		const Vec3d V = Pad.VelocityMps;
		const double Offset = Pad.OffsetM();
		const double Power = clampd(Pad.Power, .25, 1.8);
		const double Limit = clampd(Pad.TopMps, 6., 255.);
		const double Accel = std::max(25. * Power, Limit * .49);
		const bool Roof = Pad.ClearM > 0. && Pad.ClearM < 45.;
		const double Hover = Pad.ClearM <= 0. ? 12. : clampd(Pad.ClearM - Pad.RoofM - 4., 1.75, 38.);

		if (Pad.OnGround && Pad.GearDown && std::abs(P.z) < .65 && Offset < 3.)
		{
			Out.Touchdown = true;
			return Out;
		}
		if (Path.Stage == Phase::Descend && (!Pad.GearDown || Offset > 3. || Pad.UpDot < .97))
		{
			Path.Stage = Phase::Align;
		}
		if (Path.Stage != Phase::Descend)
		{
			// Do not lift a ship which was already positioned for touchdown.
			const bool Ready = P.z < Hover + 1.6 && Pad.Steady();
			Path.Stage = Ready ? Phase::Descend : Offset > 29. || P.z > Hover + 31. ? Phase::Approach : Phase::Align;
		}

		const bool Descending = Path.Stage == Phase::Descend;
		const double Speed = length(V);
		const double PowerFactor = std::sqrt(Power);
		// Start turning onto the pad heading before reaching its perimeter,
		// with a continuous yaw demand for an approach from any direction.
		const double Angle = Offset > 1. ? std::atan2(-P.y, -P.x) : 0.;
		Out.YawRad = Angle * smoothstep(45., 205., Offset);
		const double BrakeMps = std::sqrt(17. * Offset) * PowerFactor;
		const double Horizontal = Descending ? std::min(Offset * 1.45, 3.)
			: std::min({Offset * .79, BrakeMps, Limit});
		const double Toward = -Horizontal / std::max(Offset, .0001);
		Vec3d Wish(P.x * Toward, P.y * Toward, 0.);

		if (Descending)
		{
			const double Gap = std::max(P.z, 0.);
			Wish.z = -std::min({.59 + .39 * Gap, std::sqrt(1. + 8.2 * Gap), 8.4, Limit});
		}
		else
		{
			// A station roof keeps the approach level inside the hangar.
			// Out in the open, stay above low structures until short final.
			const double Rise = Roof ? 0. : clampd((Offset - 32.) * .32, 0., 175.);
			const double Delta = Hover + Rise - P.z;
			const double MaxVertical = std::min(std::sqrt(18. * std::abs(Delta)) * PowerFactor, Limit);
			Wish.z = clampd(Delta * .83, -MaxVertical, MaxVertical);
			// Climb clear of the apron before translating across it.
			if (!Roof && P.z < 24.)
			{
				const double Free = lerpd(.18, 1., smoothstep(3., 24., P.z));
				Wish.x *= Free;
				Wish.y *= Free;
			}
			Wish = Wish * (Limit / std::max(length(Wish), Limit));
		}

		// If the hull is stopped by something solid, release control instead
		// of pressing it into the obstacle indefinitely. Waiting for the legs
		// at the alignment gate has no translation demand and is not a jam.
		const bool Blocked = Speed < .32 && length(Wish) > 1.1;
		Path.BlockedSec = Blocked ? Path.BlockedSec + Dt : 0.;
		Out.Obstructed = Path.BlockedSec > 4. || !Pad.Fits();
		const double Gain = Descending ? 4.1 : lerpd(2.8, 1.94, smoothstep(20., 300., length(P)));
		const Vec3d Delta = (Wish - V) * -std::expm1(-Gain * Dt);
		const double Budget = std::max(Accel * Dt, 1.e-7);
		const double Need = length(Delta);
		Out.VelocityMps = V + Delta * (Budget / std::max(Budget, Need));
		Out.Load = std::min(Need / Budget, 1.);
		return Out;
	}
}
