#pragma once

#include "SpaceBodyRig.h"

// How long a step is at their pace. A walk is captured at one pace, and played for a slower one it kept its long steps and only took more time over them:
// at 80 cm/s people went 64 steps a minute with their feet 80 cm apart and the knees bent under them, where anybody takes 88 of 57 cm.
// The feet come nearer to under the hips, the clock runs on faster by as much, and the hips ride as high as the legs that carry them allow.
namespace SpaceBody
{
	/** cm, for legs as long as those of the clips (84.7 cm hip to ankle): a stride grows with the root of the pace, or a little less. */
	inline double StepFor(double Pace, double Legs = 1.) { return 64.*std::pow(std::max(Pace, 20.)*.01, .42)*std::pow(Legs, .6); }

	/** An arm that swings free swings less with a shorter step: by how much to turn it, about the axis to their left. (3 degrees behind the shoulder is the middle of a swing. An arm held anywhere else is left alone.) */
	inline double ArmFor(const FV& Upper, double Size)
	{
		const double Off = std::atan2(Upper.Y, -Upper.Z)+.052;
		return -.75*(1.-Size)*Off*(1.-Ease(.38, .60, std::abs(Off)));
	}

	/** How much of the clip's step they take at this pace, and how far a walk is what the legs do. The clock and the feet go by the same number, or the feet would slide. */
	struct FStepPace
	{
		double Size = 1., Walks = 0.;

		/** Clip: a step of the walk as it is played, cm. Move: how much of it is mixed over standing still. bLevel: no stairs, no steep slope. bLoop: the walk itself, no start, turn or stop. */
		void Advance(double Pace, double Clip, double Legs, double Move, double Upright, bool bLevel, bool bLoop, bool bAnew, double Dt)
		{
			const bool bFits = bLevel && bLoop && Clip > 20.;
			const double Goal = bFits ? Mix(1., std::clamp(StepFor(Pace, Legs)/Clip, .6, 1.), Ease(.35, .7, Move)*Upright) : 1.;
			const double On = bLevel ? Ease(.05, .5, Move)*Upright : 0.;
			if (bAnew) { Size = Goal; Walks = On; return; }
			if (!(Dt > 0.)) { return; }
			Size += (Goal-Size)*(1.-std::exp(-Dt/.5)); Walks += (On-Walks)*(1.-std::exp(-Dt/.12));
		}
	};

	struct FStep
	{
		double Low = 0.; // how much lower than a person walks they were carried by the clip, cm: found while one leg is under them, and held from step to step

		struct FLeg { FV Hip, Knee, Foot, Ball; };

		/** Size: of the clip's step. Way: which way they go, level. Tells where the ankles go and how much the hips rise. */
		double Fit(const FLeg (&Leg)[2], double Size, const FV& Way, double Walks, double Dt, FV (&Foot)[2])
		{
			double Raise = 0., Share = 0., Room = 9.;
			for (int S = 0; S < 2; ++S)
			{
				const FLeg& L = Leg[S];
				const double Long = (L.Knee-L.Hip).Size()+(L.Foot-L.Knee).Size(), Was = (L.Foot-L.Hip).Size();
				const double Ahead = L.Foot.Dot(Way)+3.; // (the middle of a step lies a little behind the hips)
				Foot[S] = L.Foot+Way*(Ahead*(Size-1.));
				const FV Off = (Foot[S]-L.Hip).Across({0.,0.,1.});
				const double Span = Off.Dot(Off), Over = L.Hip.Z-Foot[S].Z;
				const double Bears = 1.-Ease(1.5, 4.5, std::min(L.Ball.Z-2.4, L.Foot.Z-9.4)), W = Bears+.02;
				Raise += W*(std::sqrt(std::max(Was*Was-Span, 1.))-Over); Share += W;
				if (Bears > .05) { Room = std::min(Room, std::sqrt(std::max(.991*.991*Long*Long-Span, 1.))-Over+6.*(1.-Bears)); }
				if (Bears > .8 && std::abs(Ahead-3.) < 9. && Dt > 0.) { Low += (std::clamp(.983*Long-Was, 0., 6.)-Low)*(1.-std::exp(-Dt/.18)); }
			}
			Low *= Walks > .5 ? 1. : std::exp(-std::max(Dt, 0.)/.2);
			return Walks*std::clamp(Raise/Share+Low, 0., std::max(Room, 0.));
		}
	};
}
