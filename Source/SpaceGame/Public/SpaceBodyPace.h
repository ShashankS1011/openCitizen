#pragma once

#include "SpaceBodyJoints.h"

/**
 * No joint turns faster than people's do. Where two things want the same arm by turns, an aim comes from behind, or a stance is swapped for
 * another, a pose leaps a quarter turn from one frame to the next; then the joint takes the few frames it needs and is there. A hand is off
 * its grip or a foot off its mark for as long, which nobody sees next to a limb that flickers.
 */
namespace SpaceBody
{
	struct FPace
	{
		bool bFresh = true, bArmsOnly = false;
		FQ Was[Count];
		int Held = 0; // (frames in which something was held back: for the tests)

		/** Degrees a second; nothing for what is left alone (fingers, toes). */
		static double Most(int I)
		{
			static const double Trunk[SideL] = {0., 240., 240., 240., 240., 240., 280., 280., 290.}; // (and see Together)
			if (I < SideL) { return Trunk[I]; }
			switch ((I-SideL)%PerSide)
			{
			case Collar: return 330.; case Upper: return 760.; case Lower: return 940.; case Hand: return 860.;
			case Thigh: return 740.; case Calf: return 960.; case Foot: return 860.;
			default: return 0.;
			}
		}

		void Solve(FPose& P, const FInput& In)
		{
			const bool bNew = bFresh || In.Dt <= 0.f || In.Dt > .3f || In.bDead; bFresh = false;
			const double Runs = 1.+.45*Ease(250., 400., In.Speed); // (the heel of a run strikes faster than any foot of somebody who walks)
			const FPose Raw = P; bool bAny = false, bOn[Count] = {};
			// The five joints of a back, and the two of a neck, share what they can do: in a run one of them alone turns fast, and the next one back.
			static constexpr double Together[2] = {375., 300.}, Shoulder = 840.; double Arm[2] = {1., 1.}; double Share[2] = {1., 1.};
			if (!bNew && !bArmsOnly)
			{
				FV Sum[2];
				for (int I = 1; I <= Neck2; ++I) { FV& All = Sum[I >= Neck1]; All = All+(Was[I].Inv()*Raw.B[I-1].To(Raw.B[I]).R).Unit().Vec(); }
				for (int K = 0; K < 2; ++K) { if (const double A = Sum[K].Size(), Can = Together[K]*In.Dt/57.29578; A > Can) { Share[K] = Can/A; } }
			}
			// So do collarbone and upper arm: each at its fastest, a sleeve went by in two frames.
			for (int S = 0; S < 2 && !bNew; ++S)
			{
				const int U = Of(Upper, S), C = Of(Collar, S);
				const FQ Then = (Was[C]*Was[U]).Unit(), Here = Raw.B[Above(C)].To(Raw.B[U]).R;
				if (const double A = (Then.Inv()*Here).Unit().Vec().Size(), Can = Shoulder*In.Dt/57.29578; A > Can) { Arm[S] = Can/A; }
			}
			for (int I = 1; I < Count; ++I)
			{
				FX Own = Raw.B[Above(I)].To(Raw.B[I]);
				// (Kept also when no time went by, as in the first look at anybody: or the next one begins with every bone at nought.)
				if (const double Fast = Most(I)*(I >= SideL && (I-SideL)%PerSide >= Thigh ? Runs : 1.); Fast > 0.)
				{
					const double Can = Fast*In.Dt/57.29578;
					if (!bNew && !(bArmsOnly && (I < SideL || (I-SideL)%PerSide >= Thigh)))
					{
						const FV By = (Was[I].Inv()*Own.R).Unit().Vec(); const double A = By.Size(), Part = std::min(I <= Neck2 ? Share[I >= Neck1] : (I-SideL)%PerSide <= Upper ? Arm[(I-SideL)/PerSide] : 1., A > Can ? Can/A : 1.);
						if (Part < 1.) { Own.R = (Was[I]*FQ::Of(By*Part)).Unit(); bOn[I] = bAny = true; }
					}
					Was[I] = Own.R;
				}
				// (Parents first; what hangs from nothing that was held stays as it is, to the bit.)
				if (bOn[I] |= bOn[Above(I)]; bOn[I]) { P.B[I] = P.B[Above(I)]*Own; }
			}
			Held += bAny;
		}
	};
}
