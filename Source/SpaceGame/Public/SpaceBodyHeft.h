#pragma once

#include "SpaceBodyEase.h"
#include "SpaceBodyRest.h"

/**
 * What a tool box or a bag in the hand does to a body. They were carried as if they were empty: shoulders level, back straight, the elbow
 * bent. A load draws its shoulder down and the arm out to its length, the trunk goes over to the other side against it, and it comes
 * a little after the body at each step. It is on springs, so it is taken up and let go of and not switched. (Crates and all that is
 * fetched and carried have their own: SpaceCarry.h.) No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	/** Kilograms of what hangs from one hand; items as in SpaceDaily::EItem. */
	constexpr double HeftOf(int Item) { return Item == 17 ? 7. : Item == 18 ? 4.5 : 0.; }

	struct FHeft
	{
		bool bFresh = true;

		void Solve(FPose& P, const FInput& In)
		{
			const bool bNone = In.bDead || In.bOther || In.bAir || In.bOwnEyes || In.Armed > .5f;
			const double High = P.B[Spine5].T.Z+In.World[2];
			// (Carried before them in both hands it is in both, and nobody leans.)
			const double Both = std::max(double(In.Link), 1.-Ease(20., 36., (P.B[Of(Hand, 0)].T-P.B[Of(Hand, 1)].T).Size()));
			double Has[2];
			for (int S = 0; S < 2; ++S)
			{
				// (Not on the arm yet, or no longer, while it stands somewhere: then the hand is not under the shoulder.)
				const double Kg = Mix(HeftOf(In.Item[S]), .5*(HeftOf(In.Item[0])+HeftOf(In.Item[1])), HeftOf(In.Item[1-S]) > 0. && HeftOf(In.Item[S]) > 0. ? 0. : Both);
				Has[S] = bNone ? 0. : Kg*Ease(30., 44., P.B[Of(Upper, S)].T.Z-P.B[Of(Hand, S)].T.Z)*(1.-std::min(1., double(In.Seated)+In.Kneel));
			}
			if (bFresh || In.Dt <= 0.f || In.Dt > .3f || std::abs(High-Chest.At.Z) > 30.)
			{
				bFresh = false; Chest = {{0., 0., High}, {}};
				for (int S = 0; S < 2; ++S) { Load[S] = {{Has[S], 0., 0.}, {}}; }
			}
			Chest.Go({0., 0., High}, 3.4, .5, In.Dt);
			for (int S = 0; S < 2; ++S) { Load[S].Go({Has[S], 0., 0.}, 1.5, .55, In.Dt); }
			const double L = std::max(0., Load[0].At.X), R = std::max(0., Load[1].At.X);
			if (L+R < .02) { return; }

			const FPose Raw = P;
			const FV Tall = (Raw.B[Neck1].T-Raw.B[Spine2].T).Unit(), Left = (Raw.B[Of(Upper, 0)].T-Raw.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
			constexpr double D = 1./57.29578;
			const double Over = std::clamp(R-L, -9., 9.)*.36*D; // to the left
			// The small of the back goes over, the chest comes back above it: tilted like a board, the shoulder with the load on it came up instead of down.
			static const double Share[4] = {.75, .65, .10, -.90}; constexpr double Chests = .60;
			for (int I = 0; I < 4; ++I) { TurnFrom(P, Spine1+I, FQ::Of(Front*(Over*Share[I]))); }
			TurnFrom(P, Neck1, FQ::Of(Front*(Over*-.25))); TurnFrom(P, Head, FQ::Of(Front*(Over*-.30))); // (the eyes stay level, nearly)
			const double Late = std::clamp(High-Chest.At.Z, -1.4, 1.4); // the body has gone up and the load not yet: it hangs lower
			for (int S = 0; S < 2; ++S)
			{
				const double Out = S ? -1. : 1., Mine = S ? R : L, Other = S ? L : R, On = std::min(1., Mine/4.);
				const double Down = (Mine*1.25-Other*.22)*D+On*Late*.055;
				TurnFrom(P, Of(Collar, S), FQ::Of(Front*(Out*Down)));
				// Arms hang straight down whatever the trunk does; the empty one a little off, for balance.
				TurnFrom(P, Of(Upper, S), FQ::Of(Front*(-Over*Chests-Out*Down-Out*std::max(0., Other-Mine)*.55*D)));
				const FX& H = Raw.B[Of(Hand, S)];
				if (Mine > .02)
				{
					const FV A = P.B[Of(Upper, S)].T; const FV B = P.B[Of(Hand, S)].T;
					const double Whole = (Raw.B[Of(Lower, S)].T-Raw.B[Of(Upper, S)].T).Size()+(H.T-Raw.B[Of(Lower, S)].T).Size(), Flat = std::hypot(B.X-A.X, B.Y-A.Y), Reach = .985*Whole;
					const double Longer = Reach > Flat ? std::clamp(std::sqrt(Reach*Reach-Flat*Flat)-(A.Z-B.Z), 0., 7.) : 0.;
					ReachTo(P, S, {H.R, B-FV{0., 0., Longer*.8*std::min(1., Mine/6.)*(1.-Both)}});
					continue;
				}
				// A hand that is somewhere for a reason stays there (as in SpaceBodyBearing.h).
				const double Face = 1.-Ease(14., 34., (H.T-Raw.B[Head].T).Size()), Body = In.OnBody[S], Keeps = std::max({Face, Body, double(In.Hold[S])});
				if (Keeps > .01)
				{
					const FV Trunk = P.B[Spine4].At(Raw.B[Spine4].Local(H.T))-H.T;
					ReachTo(P, S, {H.R, Mix(P.B[Of(Hand, S)].T, H.T+Mix(Trunk*(Body*Ease(Raw.B[Pelvis].T.Z+8., Raw.B[Spine4].T.Z, H.T.Z)), P.B[Head].T-Raw.B[Head].T, Face), Keeps)});
				}
			}
		}

	private:
		FSway Load[2], Chest;
	};
}
