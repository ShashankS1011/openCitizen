#pragma once

#include "SpaceFlightModel.h"

// Manual return guidance. The display and the acceptance pilot consume the
// same sample. This computer never writes to the ship's controls or velocity.
namespace spaceflight::arrival
{
	using planet::Vec3d;

	struct Sample
	{
		// All positions relative to the centre of the same body, in metres.
		// Axes, velocity and aim directions use the caller's right-handed frame.
		Vec3d HereM;
		Vec3d GroundM;
		Vec3d Nose;
		Vec3d Right;
		Vec3d Roof;
		Vec3d VelocityMps;
		double TopM = 0.;
		double SeaLevelDensity = 0.;
		double TerrainRadiusM = 0.;
		bool Port = false;
		bool WithinRadio = false;
		bool Occupied = false;
		bool Cleared = false;
		bool Cruise = false;
		bool TerrainAlert = false;

		Vec3d Local(const Vec3d& V) const;
		Vec3d World(const Vec3d& V) const;
	};

	struct Stop
	{
		Vec3d TravelM;
		double Seconds = 0.;
		double FallM = 0.;
		bool Valid = false;
	};

	enum class Advice
	{
		Off, Engines, LeaveCruise, Turn, Depart, Coast, Entry, Glide,
		Brake, Climb, GoAround, Settle, CallTower, Hold, Slot, Survey
	};

	struct Reading
	{
		Advice Mode = Advice::Off;
		Vec3d Aim;
		Vec3d ApproachM;       // local tangent offset to a hover over the goal
		Vec3d WantedMps;       // recommended motion when close enough to translate
		Vec3d BrakedAtM;       // offset from the ship should the pilot brake now
		double ArcM = 0.;      // distance along the destination's sphere
		double RangeM = 0.;    // distance to the hover point along a local glide
		double PitchRad = 0.;
		double HeadingRad = 0.;
		double HeightM = 0.;   // relative to the chosen surface, positive up
		double PathM = 0.;
		double HoverM = 0.;
		double ClimbMps = 0.;
		double ClosingMps = 0.;
		double TargetMps = 0.;
		double GroundSpeedMps = 0.;
		double StopM = 0.;
		double SecondsToBrake = 0.;
		bool CanStop = false;
		bool Radio = false;
		bool Near = false;
		bool Vertical = false;
		bool Port = false;
		bool Cleared = false;
		bool Occupied = false;
		bool OnGlide = false;
		bool Valid() const { return Mode != Advice::Off; }
	};

	// Hold the current airframe orientation and sample the actual flight
	// solver. No traces, global weather lookups or live state changes.
	Stop PredictStop(const Sample& S, const Environment& Current, const State& Pilot);

	struct Director
	{
		Reading Now;
		double Slope = 0.;
		double MissedForSec = 0.;
		double BrakeForSec = 0.;
		double ClimbForSec = 0.;
		double MinArcM = 1.e30;
		double LastHeadingRad = 0.;
		Vec3d Escape;
		bool HasGlide = false;
		bool GoingAround = false;
		bool Overhead = false;

		void Update(double Dt, const Sample& S, const Environment& Current, const State& Pilot);
	};
}
