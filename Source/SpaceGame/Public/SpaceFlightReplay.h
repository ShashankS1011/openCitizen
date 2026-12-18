#pragma once

#include "SpaceFlightCourse.h"
#include <vector>

// A course recording stays in start-gate coordinates throughout its life.
// Sector changes and floating-origin shifts never enter the samples.
namespace spaceflight::course
{
	enum class Trace : unsigned char { Pace, Personal, Off };
	enum class Guidance : unsigned char { Coach, Line, Gates };

	struct Pose
	{
		Vec3d PositionM;
		Vec3d Forward{1.,0.,0.};
		Vec3d Up{0.,0.,1.};

		Pose Between(const Pose& Next, double Fraction) const;
	};

	struct Tape
	{
		// Two full recordings use at most 290 KiB. A normal lap records at
		// 20 Hz. Decimate on long detours while retaining the start, the
		// exact finish and every timing split.
		static constexpr int Capacity = 2049;
		double Duration = 0.;
		double Score = 0.;
		double Split[Legs+1]{};

		bool Complete() const { return Score>0.; }
		int Frames() const { return static_cast<int>(Samples.size()); }
		double Interval() const { return StepSec; }
		void Clear();
		void Begin(const Pose& Start);
		void Append(const Pose& End, double AtSec);
		Pose Read(double TimeSec) const;
	private:
		std::vector<Pose> Samples;
		Pose Tail;
		double StepSec = .05;
	};

	struct Replay
	{
		Tape Current;
		Tape Best;
		Trace Source = Trace::Pace;
		Guidance Aid = Guidance::Coach;

		void Stage(const Pose& Here);
		void Tick(double Dt, const Lap& Clock, Event Passed, const Pose& Here);
		void NextTrace();
		void NextAid();
		bool Pilot(const Lap& Clock, const Track& Route, Pose& Out) const;
		double Behind(const Lap& Clock) const;

	private:
		Pose Before;
	};

	enum class Advice : unsigned char { Continue, Ease, Brake, Rejoin };
	struct Corner
	{
		double TargetMps = 0.;
		double ClosingMps = 0.;
		double BrakeM = 0.;
		double RemainingM = 0.;
		Advice Call = Advice::Continue;
	};

	Corner ApproachCorner(const Track& Route, const Lap& Clock, const Vec3d& VelocityMps, double GovernedMps,
		double EnginePips = 2., double EnginePower = 1.);
}

