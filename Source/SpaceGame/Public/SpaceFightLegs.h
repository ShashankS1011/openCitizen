#pragma once

#include "SpaceBodyFeet.h"

// Somebody who goes down over the hip comes to lie on their side with one leg on the other, and the shins lay through each other for as long as anybody
// looked. SpaceBodyLies.h lays the arms of those on the ground beside what is in their way; this does the same for the legs, as little as will do.
// No engine types (Tests/Characters/FightLegs.cpp).
namespace SpaceBody
{
	class FLegsOff
	{
	public:
		FV Off[2], Side; // how far each foot is moved, and from which side of the left shin the right one comes
		bool bFresh = true;

		/** Up and Floor: the ground they lie on, seen from the body (a point is on it where Up.Dot(point) is Floor). True if it moved anything. */
		bool Solve(FPose& P, const FV& Up, double Floor, double Dt)
		{
			const FV Apart = (P.B[Of(Thigh, 1)].T-P.B[Of(Thigh, 0)].T).Unit({-1., 0., 0.});
			if (bFresh) { Off[0] = Off[1] = {}; Side = Apart; }
			const FX Is[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			FV To[2]; FPose Q = P;
			for (int Pass = 0; Pass < 7; ++Pass)
			{
				const FMeet M = Nearest(Q);
				// (Nearly through one another there is no telling which way is out: the way they were apart until now.)
				FV Way = M.Between.Unit(Side);
				if (Pass == 0) { if (M.Far < 6. && Way.Dot(Side) < .3) { Way = Side; } else { Side = (Side*.6+Way*.4).Unit(Way); } }
				else if (Way.Dot(Side) < 0.) { Way = Side; }
				const double Lack = M.Near-(Way.Dot(M.Between) < 0. ? -M.Far : M.Far);
				if (Lack < .15) { break; }
				// (Whoever lies on one leg lifts the other off it: into the ground goes neither.)
				double Share[2] = {.5, .5};
				for (int S = 0; S < 2; ++S)
				{
					const double Sinks = -(Way*(S ? 1. : -1.)).Dot(Up)*Lack*.5, Room = std::min(Q.B[Of(Foot, S)].T.Dot(Up)-6., Q.B[Of(Ball, S)].T.Dot(Up)-3.)-Floor;
					if (Sinks > std::max(Room, 0.)) { Share[S] = .5*std::max(Room, 0.)/Sinks; Share[1-S] = 1.-Share[S]; }
				}
				// (Moved at the foot, the shin moves by less the nearer to the knee they touch.)
				for (int S = 0; S < 2; ++S) { To[S] += Way*((S ? 1. : -1.)*Lack*Share[S]/std::max(M.At[S], .35)); To[S] = To[S].Unit()*std::min(To[S].Size(), 26.); }
				Q = P; for (int S = 0; S < 2; ++S) { FFeet::LayLeg(Q, S, {Is[S].R, Is[S].T+To[S]}); }
			}
			const double Goes = bFresh || Dt > .3 ? 1. : 1.-std::exp(-9.*std::max(Dt, 0.));
			bFresh = false;
			for (int S = 0; S < 2; ++S) { Off[S] += (To[S]-Off[S])*Goes; }
			if (Off[0].Size()+Off[1].Size() < .1) { return false; }
			for (int S = 0; S < 2; ++S) { if (Off[S].Size() > .05) { FFeet::LayLeg(P, S, {Is[S].R, Is[S].T+Off[S]}); } }
			return true;
		}

		struct FMeet { double Far = 1.e9, Near = 0.; FV Between; double At[2] = {1., 1.}; };
		/** Where shin and foot of the one come nearest to those of the other, how near they are there and how near they may be. */
		static FMeet Nearest(const FPose& P)
		{
			FMeet Out; double Most = -1.e9;
			for (int A = 0; A < 2; ++A) for (int B = 0; B < 2; ++B)
			{
				const FV A0 = P.B[Of(A ? Foot : Calf, 0)].T, A1 = P.B[Of(A ? Ball : Foot, 0)].T, B0 = P.B[Of(B ? Foot : Calf, 1)].T, B1 = P.B[Of(B ? Ball : Foot, 1)].T;
				double S = 0., T = 0.; Closest(A0, A1-A0, B0, B1-B0, S, T);
				const FV Gap = B0+(B1-B0)*T-A0-(A1-A0)*S;
				const auto Thick = [](int Part, double Along) { return Part ? 4.2 : 6.4-1.6*Along; };
				const double Near = Thick(A, S)+Thick(B, T), Lack = Near-Gap.Size();
				if (Lack > Most) { Most = Lack; Out = {Gap.Size(), Near, Gap, {A ? 1. : S, B ? 1. : T}}; }
			}
			return Out;
		}

	private:
		static void Closest(const FV& P, const FV& U, const FV& Q, const FV& V, double& S, double& T)
		{
			const FV W = P-Q; const double A = U.Dot(U), B = U.Dot(V), C = V.Dot(V), D = U.Dot(W), E = V.Dot(W), Det = A*C-B*B;
			S = Det > 1.e-6 ? std::clamp((B*E-C*D)/Det, 0., 1.) : .5;
			T = C > 1.e-6 ? std::clamp((B*S+E)/C, 0., 1.) : 0.;
			S = A > 1.e-6 ? std::clamp((B*T-D)/A, 0., 1.) : 0.;
		}
	};
}
