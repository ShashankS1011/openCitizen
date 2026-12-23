#pragma once

#include "SpacePilotFlight.h"

// What a pilot does with someone on their tail, or coming at them. Every one of them used to throw the same
// corkscrew whatever the other was doing. These are chosen from where the shooter is, how fast they are coming
// and how much sky there is underneath. World axes, metres, seconds. Nothing here knows about the engine.
namespace spaceflight::pilot
{
	enum class EMove { None, Break, Barrel, SplitS, Climb, Scissors, Flip, Extend, Count };

	const char* MoveName(EMove Move);

	/** The fight as one pilot sees it at this moment. */
	struct Scene
	{
		Motion Own;
		Sky Air;
		Vec3d ThreatM;      // from here to the shooter
		Vec3d ThreatMps;    // the shooter's own velocity
		Vec3d ThreatNose{1., 0., 0.};
		double Skill = 1.;
		double TopMps = 460.;

		double Range() const;
		/** 1 with the shooter dead astern, -1 dead ahead. */
		double Astern() const;
		/** Metres a second they are gaining. */
		double Closing() const;
	};

	/** What the manoeuvre wants of the ship now. */
	struct Ask
	{
		Vec3d Direction{1., 0., 0.};
		double SpeedMps = 300.;
		double RollRadSec = 0.;
		double Drift = 0.;     // 1: the ship goes on as it was going and only the nose comes round (no air, no wings)
		Vec3d DriftMps;
		bool Guns = false;     // the nose is on the shooter: they may fire
	};

	struct Manoeuvre
	{
		EMove Move = EMove::None, Last = EMove::None;
		double Time = 0., Duration = 0.;
		double Turn = 1.;
		Vec3d Nose0{1., 0., 0.}, Up0{0., 0., 1.}, Side{0., 1., 0.}, Velocity0;

		/** Height a dive through half a loop takes, with room to spare. */
		static double DiveRoomM(double SpeedMps);
		/** The move that suits. U and V are the pilot's own dice, 0 to 1. Never the same twice together. */
		static EMove Choose(const Scene& Now, EMove Last, double U, double V);

		void Begin(EMove Which, const Scene& Now, double U);
		bool Active() const { return Move != EMove::None && Time < Duration; }
		/** Moves the clock on and says how to fly. A dive that runs short of sky turns into a climb. */
		Ask Step(double Dt, const Scene& Now);
	};

	/** How many of a wing press one ship together. The rest keep height and wait for an opening. */
	int Pressing(int Wing, double Skill);

	/** Where one that waits holds itself: abeam and above, out of the way of the quarry's nose. */
	Vec3d Perch(const Vec3d& QuarryForward, const Vec3d& Vertical, int Lane, double SkyM);
}
