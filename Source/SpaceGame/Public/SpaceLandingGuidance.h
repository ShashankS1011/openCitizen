#pragma once

#include "PlanetTypes.h"

#include <cstdint>

// A pad is its own reference frame, including in orbit. +X follows the
// painted nose arrow, +Y is to its right, +Z is through the open sky.
// The origin is the centre of the ship when standing on extended legs.
namespace spaceflight::landing
{
	using planet::Vec3d;

	struct Reading
	{
		Vec3d PositionM;
		Vec3d VelocityMps;
		double YawRad = 0.;
		double UpDot = 1.;
		double TopMps = 120.;
		double Power = 1.;
		double ClearM = 200.;
		double SpanM = 36.;
		double RoofM = 6.1;
		double WidthM = 25.45;
		bool GearDown = false;
		bool OnGround = false;

		double OffsetM() const;
		double DriftMps() const;
		bool Fits() const;
		bool Aligned() const;
		bool Steady() const;
	};

	enum class Phase : std::uint8_t { Approach, Align, Descend };

	struct Route
	{
		Phase Stage = Phase::Approach;
		double BlockedSec = 0.;
	};

	struct Step
	{
		Vec3d VelocityMps;
		double YawRad = 0.;
		double Load = 0.;
		bool Touchdown = false;
		bool Obstructed = false;
	};

	// Compute the velocity at the end of this flight tick. Unreal performs
	// the normal hull sweep, ground contact and suspension response.
	Step Guide(double Dt, const Reading& Pad, Route& Path);
}
