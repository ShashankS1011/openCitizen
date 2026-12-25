#pragma once

#include "SpaceBodyRest.h"

// Their own body through their own eyes. The view hangs on what carries them and not on the head, so that it does not sway with every step. But a runner
// leans, and looking down one saw into an empty collar 20 cm ahead of the eyes. The back is straightened here until the neck is behind the eyes again;
// hips and legs stay as they are, and so does a hand that is at something. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	struct FOwnNeck
	{
		FKept Kept; double On = 0.;
		static constexpr double Gap = 8.5, Soft = 3., Most = 42./57.29578;

		/** Eyes: how far ahead of the middle of the body they are, cm. Look: where they look, as far as it goes over the ground: turned aside, the neck has to be behind them that way. */
		void Solve(FPose& P, const FInput& In, double Eyes, FV Look = {0., 1., 0.})
		{
			// (Over a moment, when the view goes in or comes out.)
			On = In.bDead || In.bOther ? 0. : On+std::clamp((In.bOwnEyes ? 1. : 0.)-On, -6.*In.Dt, 6.*In.Dt);
			if (On < .001) { return; }
			const FPose Was = P; Straighten(P, Eyes, Look, Ease(On)*Share(In));
			KeepHands(P, Was, In, Kept);
		}

	private:
		/** (At the sight the aim has the body.) */
		static double Share(const FInput& In) { return (1.-Ease(In.Seated))*(1.-Ease(In.Cover))*(1.-Ease(In.Aim)); }

		static void Straighten(FPose& P, double Eyes, FV Look, double Much)
		{
			if (Much < .001) { return; }
			Look = FV{Look.X, Look.Y, 0.}.Unit({0., 1., 0.}); const FV Side{Look.Y, -Look.X, 0.};
			const FV Was = P.B[Neck1].T, Off{Was.X, Was.Y-Eyes, 0.}; const double Ahead = Off.Dot(Look)+Gap, Aside = Off.Dot(Side), Too = std::max(0., std::abs(Aside)-4.);
			const FV Move = Side*((Aside > 0. ? -Too : Too)*Much)-Look*(Soft*std::log1p(std::exp(std::min(Ahead, 60.)/Soft))*Much);
			if (Move.Size() < .02) { return; }
			// (Low in the back and high in it, each half of the way, and once more for what the arc left over.)
			double Left = Most;
			for (int Pass = 0; Pass < 4; ++Pass)
			{
				const int Bone = Pass & 1 ? Spine3 : Spine1; const FV At = P.B[Bone].T, Is = P.B[Neck1].T-At;
				const FV Lacks = Was+Move-P.B[Neck1].T; const double Part = Pass & 1 ? 1. : .6, Long = Is.Size();
				FV To = {Is.X+Lacks.X*Part, Is.Y+Lacks.Y*Part, 0.}; const double Flat = std::hypot(To.X, To.Y);
				if (Long < 1. || Flat > .95*Long) { return; }
				To.Z = std::sqrt(Long*Long-Flat*Flat);
				const FV About = Is.Cross(To); const double Angle = std::min(Left, std::atan2(About.Size(), Is.Dot(To)));
				if (Angle < 1.e-5 || About.Size() < 1.e-6) { continue; }
				TurnFrom(P, Bone, FQ::Of(About.Unit()*Angle)); Left -= Angle;
			}
		}
	};
}
