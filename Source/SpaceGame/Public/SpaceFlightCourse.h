#pragma once

#include "SpacePilotFlight.h"

// A timed, closed local circuit. Positions are in the start gate's frame
// (+X ahead, +Y right, +Z sky), so world origin rebasing and axis orientation
// are handled entirely by the caller. All lengths in metres, times in seconds.
namespace spaceflight::course
{
	using planet::Vec3d;

	constexpr int Legs = 14;
	constexpr double MatchedCos = .954;

	struct Approach
	{
		double Seconds = -1.;   // time to the plane at present velocity
		double Radius = 1.e9;   // projected error / gate radius
		double RollRad = 0.;    // positive means right wing down
		bool Aligned = false;
		bool Aiming() const { return Seconds>=0. && Seconds<=2.25; }
		bool OnMark() const { return Aiming() && Radius<=.5 && Aligned; }
	};

	struct Gate
	{
		Vec3d CenterM;
		Vec3d Forward;
		Vec3d Right;
		Vec3d Up;
		double BankRad = 0.;
		double HalfWidthM = 0.;
		double HalfHeightM = 0.;
		double PaceSec = 0.;
		double VelocityMps = 0.;

		double Offset(const Vec3d& PointM) const;
		Approach Read(const Vec3d& PointM, const Vec3d& FlightVelocity, const Vec3d& WingRight, const Vec3d& Roof) const;
	};

	// Extents for guide strokes crossing the visor. Return the visible
	// portion as a pair of distances along the original segment (0..1).
	struct Visor
	{
		double Left,Top,Right,Bottom;
		bool Clip(double X1, double Y1, double X2, double Y2, double& From, double& To) const;
	};

	struct Aim
	{
		Vec3d PositionM;
		Vec3d VelocityMps;
	};

	struct Guide
	{
		Vec3d PositionM;
		double BankRad = 0.;
	};

	struct Track
	{
		bool Vacuum = false;
		double LengthM = 0.;
		Gate Rings[Legs+1];

		// Generate the horizontal route first. Sample the actual terrain on
		// each leg before fitting heights, turn angles and target splits.
		void Layout(bool InVacuum, bool Mirror);
		void ClearLeg(int Leg, double HighestGroundZ);
		void Build();
		Aim At(double TimeSec) const;
		Guide Sight(int Next, const Vec3d& PointM, double LeadM) const;
		double LimitMps() const { return Vacuum ? 255. : 160.; }
		double Time() const { return Rings[Legs].PaceSec; }
	};

	struct PacePilot
	{
		Vec3d PositionM;
		pilot::Motion Craft;
		pilot::Controls Stick;
		double TimeSec = 0.;

		void Launch(const Track& Course);
		void Step(const Track& Course, double Dt, const Vec3d& WindMps);
	};

	enum class Event : unsigned char { None, Started, Matched, Cleared, Missed, Finished };

	struct Lap
	{
		Vec3d LastM;
		PacePilot Rival;
		int Next = 0;
		int Matched = 0;
		int Misses = 0;
		double TimeSec = 0.;
		double LastGateSec = 0.;
		double SplitSec = 0.;
		double PenaltySec = 0.;
		double ElapsedSec = 0.;
		Event LastEvent = Event::None;
		Event Results[Legs] = {};
		bool Returning = false;

		bool Ready() const { return Next == 0; }
		bool Complete() const { return Next > Legs; }
		double Score() const { return TimeSec + PenaltySec; }
		int Medal() const;
		bool TimedOut(const Track& Course, const Vec3d& PointM) const;
		void Stage(const Track& Course, const Vec3d& PointM);
		Event Travel(const Track& Course, double Dt, const Vec3d& PointM, const Vec3d& Up, const Vec3d& WindMps);
	};
}
