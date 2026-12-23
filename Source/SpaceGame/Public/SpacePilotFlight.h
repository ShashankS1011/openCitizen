#pragma once

#include "PlanetTypes.h"

// Low-level steering for non-player pilots. Unlike the player's stick, a
// navigation order is expressed in world axes. Distances are metres, angles
// radians, and neither the planet centre nor its pole is assumed to be zero.
namespace spaceflight::pilot
{
	using planet::Vec3d;

	struct Sky
	{
		Vec3d Vertical{0., 0., 1.};
		Vec3d WindMps; // same world-space, altitude-attenuated sample as the player's
		double Density = 0.;
		double GroundM = 1.e9;
		double AheadM = 1.e9; // clearance if the pilot maintains altitude
	};

	struct Order
	{
		Vec3d Direction{1., 0., 0.};
		double SpeedMps = 120.;
		double Skill = 1.;
		Vec3d Separation;
		bool Hauling = false;
		bool Evasive = false;
		bool Joining = false;
		Vec3d MatchMps;
		Vec3d SharedDeltaMps; // leader's change in velocity over this frame
		double RollRadSec = 0.;  // a roll flown on purpose, on top of the bank a turn takes
		double Drift = 0.;       // 1: hold DriftMps whatever the nose does
		Vec3d DriftMps;
	};

	struct WingTarget
	{
		Vec3d VelocityMps;
		Vec3d SharedDeltaMps;
		Vec3d ErrorM;
	};

	// Leader samples are taken *after* its frame of motion. Resolve the
	// intercept from the pilot's current frame and follow a rolling station.
	struct Wing
	{
		double LastTime = -1.;
		Vec3d LastVelocityMps;
		Vec3d LastSlotM;
		Vec3d SlotDriftMps;

		WingTarget Follow(double Time, double Dt, double Density, const Vec3d& LeaderMps,
			const Vec3d& ToLeaderM, const Vec3d& SlotM);
	};

	struct Motion
	{
		Vec3d Forward{1., 0., 0.};
		Vec3d Up{0., 0., 1.};
		Vec3d VelocityMps;
	};

	struct Controls
	{
		Vec3d TurnRadSec;
		double BankRad = 0.;
		double Climb = 0.;
		double RollRadSec = 0.;
	};

	// Integrate heading, bank and slip in substeps. Return displacement.
	Vec3d Fly(double Dt, const Sky& Air, const Order& Goal, Controls& Stick, Motion& Craft);

	// Smooth course offset for closing traffic. Already diverging ships have
	// no influence unless an actual overlap is yet to resolve.
	Vec3d MakeRoom(const Vec3d& Forward, const Vec3d& Up, const Vec3d& OtherM, const Vec3d& RelativeMps, double RadiusM);

	// Position relative to the landing pose. A single clock drives the
	// approach, gear, compression, unloading ramp and departure.
	struct VtolPose
	{
		Vec3d PositionM;
		Vec3d Forward;
		Vec3d Up;
		double Gear = 0.;
		double Ramp = 0.;
		double StrokeM = 0.;
		double OnGroundSec = -1.;
	};

	struct Approach
	{
		Vec3d StartM;
		Vec3d Up;
		Vec3d Heading;
		double Duration = 0.;

		void Begin(const Vec3d& OffsetM, const Vec3d& Vertical, const Vec3d& Fallback);
		VtolPose At(double TimeSec) const;
	};
}

