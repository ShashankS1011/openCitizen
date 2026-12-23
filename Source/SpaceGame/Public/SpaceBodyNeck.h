#pragma once

#include "SpaceBodyRig.h"

/**
 * A head turns to the shoulder and no further. Several things may want it turned at once (whom they talk to, who goes by, what they aim
 * at), and together they had people look over their own back for half a minute. Up to 50 degrees from the chest nothing changes; from there it
 * comes ever more slowly to 74, which is as far as a neck goes in comfort. The eyes do the rest. No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FNeck
	{
		static constexpr double Free = 50./57.29578, Most = 74./57.29578, Bent = 48./57.29578;
		bool bFresh = true;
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
			FV Tall; double Is = TurnOf(P, Tall);
			if (!bFresh && std::abs(Is) > 2.3 && Is*Side < 0.) { Is += Is < 0. ? 6.28319 : -6.28319; }
			Side = Is; bFresh = false;
			const auto Give = [](double Over, double Room) { return Over <= 0. ? 0. : Over-Room*(1.-std::exp(-Over/Room)); };
			const double Back = Give(std::abs(Is)-Free, Most-Free)*(Is > 0. ? 1. : -1.); // (about +Tall is to their right)
			if (Back != 0.) { Turn(P, Tall*-Back); }
			// Bowed, thrown back or laid on the shoulder: the less the further it is turned as well.
			const FV Crown = P.B[Head].R.Turn({1., 0., 0.}), Axis = Crown.Cross(Tall); const double Leans = std::atan2(Axis.Size(), Crown.Dot(Tall)), Less = 1.-.3*std::min(1., std::abs(Is)/Most);
			if (const double Up = Give(Leans-Bent*Less, 16./57.29578); Up > 0. && Axis.Size() > 1.e-4) { Turn(P, Axis.Unit()*Up); }
		}

	private:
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
