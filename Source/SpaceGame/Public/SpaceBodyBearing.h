#pragma once

#include "SpaceBodyRest.h"

/**
 * How somebody carries themselves. One clip has everybody stand and walk alike to the degree; people are known from afar by the round or
 * the straight back, how the head sits on it, shoulders drawn up or let hang and one lower than the other, toes out or straight ahead.
 * A few degrees each, somebody's own for good, on top of whatever they do. No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FBearing
	{
		bool bFresh = true, bRoom = true; // bRoom: a clip that leans already is not bent further forward
		// Radians. Stoop: forward, over the upper back. Chin: down. Roll: shoulders forward. Drop: shoulders down. Lopsided: the left one lower than the right. Toes: out, left and right.
		double Stoop = 0., Chin = 0., Roll = 0., Drop = 0., Lopsided = 0., Toes[2] = {0., 0.};

		void For(const std::uint32_t Who)
		{
			if (Is == Who && Is) { return; }
			Is = Who;
			const auto Lot = [Who](std::uint32_t K) { std::uint32_t H = Who*2654435761u+K*0x9e3779b9u; H ^= H>>15; H *= 0x85ebca6bu; H ^= H>>13; H *= 0xc2b2ae35u; H ^= H>>16; return H/2147483647.5-1.; }; // -1 to 1
			// (Two throws for one trait: most people are near the middle.)
			const auto Usual = [&](std::uint32_t K) { return .5*(Lot(K)+Lot(K+50)); };
			constexpr double D = 1./57.29578;
			Stoop = (1.6+7.5*Usual(1))*D; Chin = (4.5*Usual(2)-.25*Stoop/D)*D;
			Roll = (1.+.5*Stoop/D+7.*Usual(3))*D; Drop = 6.*Usual(4)*D; Lopsided = 3.6*Usual(5)*D;
			const double Out = 2.+8.*Usual(6), Odd = 3.*Usual(7); Toes[0] = (Out+Odd)*D; Toes[1] = (Out-Odd)*D;
		}

		void Solve(FPose& P, const FInput& In)
		{
			const bool bNone = In.bDead || In.bOther || In.bAir || In.bOwnEyes;
			// (A soldier with a weapon up stands as the weapon wants it.)
			const double Work = std::max({double(In.Aim), double(In.Cover), In.Reload >= 0.f ? 1. : 0., .5*In.Armed}), Wants = bNone ? 0. : 1.-Work, OnFeet = Wants*(1.-std::min(1., double(In.Seated)+In.Kneel));
			if (bFresh) { Back = Wants; Legs = OnFeet; bFresh = false; }
			const double Step = 1.6*std::max(0.f, In.Dt); Back += std::clamp(Wants-Back, -Step, Step); Legs += std::clamp(OnFeet-Legs, -Step, Step);
			if (Back < .002 && Legs < .002) { return; }
			const FPose Raw = P;
			if (Back >= .002)
			{
				const FV Tall = (Raw.B[Neck1].T-Raw.B[Spine2].T).Unit(), Left = (Raw.B[Of(Upper, 0)].T-Raw.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
				// (Setting off round a corner the captured body dips and leans thirteen degrees; a round back on top of that crept along like somebody hiding.)
				const FV Up = Raw.B[Neck1].T-Raw.B[Pelvis].T; const double Leans = std::atan2(Up.Y, std::max(1., Up.Z))*57.29578, Stoop = this->Stoop > 0. && bRoom ? this->Stoop*(1.-Ease(5., 14., Leans)) : this->Stoop;
				static const double Share[9] = {0., 0., .12, .38, .7, 1., .62, .3, 0.}; // (the neck takes it back again: people look ahead of them whatever their back is like)
				const auto Bend = [&](double A) { return FQ::Of(Left*-A); };
				for (int I = Spine1; I <= Head; ++I)
				{
					P.B[I].T = P.B[I-1].At(Raw.B[I-1].Local(Raw.B[I].T));
					P.B[I].R = (Bend(Back*(Stoop*Share[I]+Chin*(I == Neck1 ? .35 : I == Neck2 ? .7 : I == Head ? 1. : 0.)))*Raw.B[I].R).Unit();
				}
				const FV HeadWent = P.B[Head].T-Raw.B[Head].T;
				for (int S = 0; S < 2; ++S)
				{
					const double Out = S ? -1. : 1.;
					const FX& C0 = Raw.B[Of(Collar, S)]; FX& C = P.B[Of(Collar, S)];
					// (Forward: the left one goes round to the right, about the length of the back. Down: about the front.)
					const FQ Set = (FQ::Of(Tall*(Out*Back*Roll))*FQ::Of(Front*(Out*Back*(Drop+Out*Lopsided))))*Bend(Back*Stoop);
					C.T = P.B[Spine5].At(Raw.B[Spine5].Local(C0.T)); C.R = (Set*C0.R).Unit();
					const FV Went = C.At(C0.Local(Raw.B[Of(Upper, S)].T))-Raw.B[Of(Upper, S)].T;
					for (int I = Of(Upper, S); I < Of(Thigh, S); ++I) { P.B[I].T = Raw.B[I].T+Went; } // (arms hang as they hung)
					// A hand that is somewhere for a reason stays there: at a table, in a pocket. One at the face goes with the face, one on the chest with the chest.
					const FX& H = Raw.B[Of(Hand, S)];
					const double Face = 1.-Ease(14., 34., (H.T-Raw.B[Head].T).Size()), On = std::max(double(In.OnBody[S]), double(In.Seated)*(1.-In.Hold[S])*.999);
					const FV Chest = P.B[Spine4].At(Raw.B[Spine4].Local(H.T))-H.T;
					const double High = Ease(Raw.B[Pelvis].T.Z+8., Raw.B[Spine4].T.Z, H.T.Z), Keeps = std::max({Face, On, double(In.Hold[S]), std::min(1., 2.5*In.Link)*std::max(In.Hold[0], In.Hold[1])});
					if (Keeps > .01) { ReachTo(P, S, {H.R, Mix(P.B[Of(Hand, S)].T, H.T+Mix(Chest*(High*On), HeadWent, Face), Keeps)}); }
				}
			}
			if (Legs >= .002)
			{
				for (int S = 0; S < 2; ++S)
				{
					const FX& A = Raw.B[Of(Thigh, S)]; const FQ Q = FQ::Of((A.T-Raw.B[Of(Foot, S)].T).Unit()*((S ? 1. : -1.)*Legs*Toes[S]));
					for (int I = Of(Thigh, S); I <= Of(Ball, S); ++I) { P.B[I] = {(Q*Raw.B[I].R).Unit(), A.T+Q.Turn(Raw.B[I].T-A.T)}; }
				}
			}
		}

	private:
		std::uint32_t Is = 0; double Back = 0., Legs = 0.;
	};
}
