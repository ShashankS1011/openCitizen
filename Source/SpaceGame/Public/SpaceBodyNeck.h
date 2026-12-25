#pragma once

#include "SpaceBodyRig.h"

/**
 * A head turns to the shoulder and no further. Several things may want it turned at once (whom they talk to, who goes by, what they aim
 * at), and together they had people look over their own back for half a minute. Up to 50 degrees from the chest nothing changes; from there it
 * comes ever more slowly to 74, which is as far as a neck goes in comfort. The eyes do the rest. No engine types: see SpaceBodyRig.h.
 * And one man who was recorded waiting rolled his head on his shoulders and looked at the ceiling, twice a minute; a square full of people who all
 * had that from him looked unwell. Of what lies aside or back in a captured stand only the beginning is left (Calms).
 */
namespace SpaceBody
{
	struct FNeck
	{
		static constexpr double Free = 50./57.29578, Most = 74./57.29578, Bent = 48./57.29578;
		bool bFresh = true;
		bool bClears = true; // (-PriorHeadClear)
		bool bStoops = true; // (-PriorStoopHead)
		float Calms = 0.f; // how much of what is shown is a captured stand (-PriorCalmHead)
		double Side = 0.; // (which way round they went, for a look straight behind them)

		/** How far the face is turned from the chest, about the length of the back: to their left is less than nothing. */
		static double TurnOf(const FPose& P, FV& Tall)
		{
			Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit();
			const FV Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
			// (By face and ear together: a head bowed over a book has its face to the floor, and by that alone it would be turned any way at all.)
			const FV Face = P.B[Head].R.Turn({0., 1., 0.}), Ear = P.B[Head].R.Turn({0., 0., -1.}); // (the left one; the bone runs along its X)
			return std::atan2(Ear.Dot(Front)-Face.Dot(Left), Face.Dot(Front)+Ear.Dot(Left));
		}

		void Solve(FPose& P, const FInput& In)
		{
			if (In.bDead) { bFresh = true; return; }
			const bool bFirst = bFresh;
			if (bFresh) { Aside = {}; }
			FV Tall; double Is = TurnOf(P, Tall);
			if (!bFresh && std::abs(Is) > 2.3 && Is*Side < 0.) { Is += Is < 0. ? 6.28319 : -6.28319; }
			Side = Is; bFresh = false;
			const auto Give = [](double Over, double Room) { return Over <= 0. ? 0. : Over-Room*(1.-std::exp(-Over/Room)); };
			const double Back = Give(std::abs(Is)-Free, Most-Free)*(Is > 0. ? 1. : -1.); // (about +Tall is to their right)
			if (Back != 0.) { Turn(P, Tall*-Back); }
			if (Calms > .001f)
			{
				const FV Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left), Up = P.B[Head].R.Turn({1., 0., 0.});
				const double To = std::clamp(Is, -Most, Most); const FV Ahead = Front*std::cos(To)-Left*std::sin(To), Ear = Tall.Cross(Ahead);
				const double Down = std::atan2(Up.Dot(Ahead), Up.Dot(Tall)), By = std::atan2(Up.Dot(Ear), Up.Dot(Tall));
				const auto Less = [&](double A, double Free1, double Most1) { return Give(std::abs(A)-Free1/57.29578, (Most1-Free1)/57.29578)*(A > 0. ? 1. : -1.)*Calms; };
				const FV Back1 = Tall.Cross(Ahead)*-(Down > 0. ? Less(Down, 22., 32.) : Less(Down, 8., 15.))-Tall.Cross(Ear)*Less(By, 6., 13.);
				if (Back1.Size() > .001) { Turn(P, Back1); }
			}
			// Whoever stoops looks at what they stoop for. The back went down by forty degrees with a bag and the face stayed level: a neck folded back by thirty.
			// The further the back is down, the less the head is held up against it. (Not behind a sight.)
			if (bFirst) { Stoops = 0.; }
			if (bStoops)
			{
				const FV Tall1 = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall1).Unit({1., 0., 0.}), Front = Tall1.Cross(Left), Up = P.B[Head].R.Turn({1., 0., 0.});
				const double Lean = std::atan2(-Front.Z, Tall1.Z)*57.29578, Low = std::clamp((Lean-10.)/26., 0., 1.), Most1 = 42.-30.*Low*Low*(3.-2.*Low), To = std::clamp(Is, -Most, Most);
				const FV Ahead = Front*std::cos(To)-Left*std::sin(To); const double Down = std::atan2(Up.Dot(Ahead), Up.Dot(Tall1))*57.29578;
				const bool bStands = In.Armed < .1f && In.Aim < .1f && In.Speed < 90.f && Lean > 10. && Lean < 110. && Down < 0.; // (nor on the run, where they look ahead)
				Stoops += ((bStands ? Give(-Down-.6*Most1, .4*Most1) : 0.)-Stoops)*(bFirst ? 1. : 1.-std::exp(-11.*std::clamp(double(In.Dt), 0., .1)));
				if (Stoops > .1) { Turn(P, Tall1.Cross(Ahead)*(Stoops/57.29578)); }
			}
			// Bowed, thrown back or laid on the shoulder: the less the further it is turned as well.
			const FV Crown = P.B[Head].R.Turn({1., 0., 0.}), Axis = Crown.Cross(Tall); const double Leans = std::atan2(Axis.Size(), Crown.Dot(Tall)), Less = 1.-.3*std::min(1., std::abs(Is)/Most);
			if (const double Up = Give(Leans-Bent*Less, 16./57.29578); Up > 0. && Axis.Size() > 1.e-4) { Turn(P, Axis.Unit()*Up); }
			// Firing over a block with both arms up, the upper arm goes past the ear and went through the face: the head gives way to it.
			FV Goal;
			if (bClears)
			{
				const FV At = P.B[Head].At({9., 1.5, 0.}), Base = P.B[Neck1].T;
				for (int S = 0; S < 2; ++S)
				{
					const FV A = P.B[Of(Upper, S)].T, Along = P.B[Of(Lower, S)].T-A, From = At-(A+Along*std::clamp((At-A).Dot(Along)/std::max(1., Along.Dot(Along)), 0., 1.));
					const FV About = (At-Base).Cross(From);
					if (const double In1 = Room-From.Size(); In1 > 0. && About.Size() > 1.) { Goal += About.Unit()*(In1/std::max(10., (At-Base).Size())); }
				}
				Goal = Goal.Capped(30./57.29578);
			}
			Aside += (Goal-Aside)*(1.-std::exp(-14.*std::clamp(double(In.Dt), 0., .1)));
			if (Aside.Size() > .002) { Turn(P, Aside); }
		}

	private:
		static constexpr double Room = 16.; // (half a head and half a sleeve)
		FV Aside;
		double Stoops = 0.; // degrees

		/** The whole of a turn at the head, in shares from the lowest joint up. */
		static void Turn(FPose& P, const FV& By)
		{
			static const double Share[3] = {.36, .68, 1.}; static const int Bones[3] = {Neck1, Neck2, Head};
			FX Own[3]; for (int I = 0; I < 3; ++I) { Own[I] = P.B[Bones[I]-1].To(P.B[Bones[I]]); }
			const FQ Was[3] = {P.B[Neck1].R, P.B[Neck2].R, P.B[Head].R};
			for (int I = 0; I < 3; ++I) { FX& B = P.B[Bones[I]]; B.T = P.B[Bones[I]-1].At(Own[I].T); B.R = (FQ::Of(By*Share[I])*Was[I]).Unit(); }
		}
	};
}
