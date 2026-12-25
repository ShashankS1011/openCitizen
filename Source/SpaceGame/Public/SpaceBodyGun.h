#pragma once

#include "SpaceBodyRest.h"

// Their own weapon through their own eyes. Everything behind it may come over from one motion into the next like anybody's body, but where the weapon
// is pointed is the player's: as far as it is raised, both hands are where the aim put them in this very frame, and only elbows, shoulders and
// back are still on their way. Lowered, it is carried along with the arms. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	struct FOwnGun
	{
		bool bRaises = false; double Was = 0.; // (on its way up)
		double Short = 0., Lent = 0.; // cm the hand is off after all; how much of the back had to come along for it (for the tests)

		/** P: as joined and held; Raw: as the aim left it. */
		void Solve(FPose& P, const FPose& Raw, const FInput& In)
		{
			Short = Lent = 0.;
			if (In.Aim > Was+1.e-4) { bRaises = true; } else if (In.Aim < Was-1.e-4 || In.Aim < 1.e-3) { bRaises = false; }
			Was = In.Aim;
			// (Raised, the hands are there from the first frame: by shares, the barrel came round a frame or two late. Lowered, they are let go of bit by bit.)
			const double Up = bRaises ? 1. : std::clamp(double(In.Aim)/.85, 0., 1.);
			if (!In.bOwnEyes || In.Armed < .5f || In.bDead || In.bOther || Up < .001) { return; }
			const int R = Of(Hand, 1), L = Of(Hand, 0);
			const FQ Is1 = P.B[R].R; const FX Goal = {FQ::Of((Raw.B[R].R*Is1.Inv()).Unit().Vec()*Up)*Is1, Mix(P.B[R].T, Raw.B[R].T, Up)};
			// (The other hand by the weapon, wherever it is just then: at the fore-end, or at the pouch.)
			const double With = Up*std::max(std::min(1., 2.5*In.Link), In.Reload >= 0.f ? 1. : double(In.Hold[0]));
			const FX Other = Goal*Raw.B[R].To(Raw.B[L]);
			// An arm that is too short from where the shoulder still is has it brought over, by as little of the new back as will do.
			const FPose Behind = P;
			// (Nor does it fold up altogether, where a shoulder has not got out of the way yet.)
			double Near[2]; for (int S = 0; S < 2; ++S) { Near[S] = std::min(12., (Raw.B[Of(Hand, S)].T-Raw.B[Of(Upper, S)].T).Size()*.98); }
			const auto Over = [&](const FPose& Of1)
			{
				double Most = 0.;
				for (int S = 0; S < 2; ++S)
				{
					const FV J = Of1.B[Of(Upper, S)].T; const double Arm = ((Raw.B[Of(Lower, S)].T-Raw.B[Of(Upper, S)].T).Size()+(Raw.B[Of(Hand, S)].T-Raw.B[Of(Lower, S)].T).Size())*.9985;
					const double Away = ((S ? Goal.T : Other.T)-J).Size(), Far = std::max(Away-Arm, Near[S]-Away);
					Most = std::max(Most, S ? Far : With > .9 ? Far : 0.);
				}
				return Most;
			};
			// (First of the back and the collarbones; past one, of the hips and the legs as well: with all of it they stand as the aim has them, and it reaches.)
			const auto Lend = [&](double Much)
			{
				const double Part = std::min(1., Much), Rest = std::max(0., Much-1.);
				FPose Q = Behind;
				Q.B[Pelvis] = {(FQ::Of((Raw.B[Pelvis].R*Behind.B[Pelvis].R.Inv()).Unit().Vec()*Rest)*Behind.B[Pelvis].R).Unit(), Mix(Behind.B[Pelvis].T, Raw.B[Pelvis].T, Rest)};
				for (int I = 1; I < Count; ++I)
				{
					FX Own = Behind.B[Above(I)].To(Behind.B[I]);
					const int B = I >= SideL ? (I-SideL)%PerSide : 0;
					const double Of1 = I <= Spine5 || (I >= SideL && B == Collar) ? Part : I < SideL || B >= Thigh ? Rest : 0.;
					if (Of1 > 0.)
					{
						const FX New = Raw.B[Above(I)].To(Raw.B[I]);
						Own.R = (FQ::Of((New.R*Own.R.Inv()).Unit().Vec()*Of1)*Own.R).Unit();
					}
					Q.B[I] = Q.B[Above(I)]*Own;
				}
				return Q;
			};
			if (Over(P) > .02)
			{
				double Low = 0., High = 1.;
				if (Over(Lend(1.)) > .02) { Low = 1.; High = 2.; }
				for (int I = 0; I < 8; ++I) { const double Mid = .5*(Low+High); (Over(Lend(Mid)) > .02 ? Low : High) = Mid; }
				P = Lend(High); Lent = High;
			}
			ReachTo(P, 1, Goal);
			if (With > .001) { const FX Is = P.B[L]; ReachTo(P, 0, {FQ::Of((Other.R*Is.R.Inv()).Unit().Vec()*With)*Is.R, Mix(Is.T, Other.T, With)}); }
			Short = (P.B[R].T-Goal.T).Size();
		}
	};
}
