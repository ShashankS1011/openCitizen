#pragma once

#include "SpaceBodyFeet.h"

// One leg does not go through the other. In a low stance, or when somebody turns over feet that still stand, the thighs and shins of a
// clip and a solve on top of it end up in each other. The knees open first; where that is not enough a foot gives way, the freer one
// more. Nothing happens to legs that only touch. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FLegs
	{
	public:
		bool bFresh = true;
		double Wide = 8.;    // (what it costs to turn a knee far out: more than legs that touch)
		double Quick = 42.;  // (how fast legs that are deep in each other part; -PriorLegPace: like any others)
		double Most = 0.; // (for the log: cm in each other before this)

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			if (bFresh || In.bDead || In.bOther || In.bAir || In.Seated > .02f || Dt <= 0. || Dt > .3) { *this = {}; bFresh = false; return; }
			// What it would take, from the pose alone.
			double Open[2] = {}; FV Aside[2];
			const FV Hips = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T, Left = FV{Hips.X, Hips.Y, 0.}.Unit({1.,0.,0.});
			const FX Foot0[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			const double Up = Foot0[0].T.Z-Foot0[1].T.Z;
			const double Gives[2] = {.5+.38*std::clamp(Up/9., -1., 1.), .5-.38*std::clamp(Up/9., -1., 1.)}; // (the one off the ground gives way)
			constexpr double Lets = 1.8; // (in a stride too: allowed 3 cm more there, shins went through each other in every other sidestep)
			FPose Q = P;
			const double Before = Most = InEachOther(P, Left, Lets);
			if (Before > 0.)
			{
				// Both knees about their own line from hip to ankle: a knee that got past the other leg may have to come back over the top, which no
				// small push would find. The least turning that parts them, near where they are now.
				double Best = 1.e9;
				const auto Try = [&](double A, double B)
				{
					const double To[2] = {A, B}; Lay(Q, P, Foot0, To, Aside);
					double Cost = InEachOther(Q, Left, Lets);
					for (int L = 0; L < 2; ++L) { Cost += 1.6*std::abs(To[L])+(Quick > 13. ? Wide*To[L]*To[L] : 0.)+1.2*std::abs(To[L]-Turned[L].At)+std::max(0., Floor-Q.B[Of(Calf, L)].T.Z); }
					if (Cost < Best) { Best = Cost; Open[0] = A; Open[1] = B; }
				};
				for (int A = -5; A <= 5; ++A) { for (int B = -5; B <= 5; ++B) { Try(A*.3, B*.3); } }
				for (double Step : {.15, .075, .0375})
				{
					const double A = Open[0], B = Open[1];
					for (int I = 0; I < 9; ++I) { if (I != 4) { Try(A+(I%3-1)*Step, B+(I/3-1)*Step); } }
				}
				// What is left, by the feet.
				for (int Pass = 0; Pass < 6; ++Pass)
				{
					Lay(Q, P, Foot0, Open, Aside);
					FV Way; const double Still = InEachOther(Q, Left, Lets, &Way);
					if (Still <= .2) { break; }
					for (int L = 0; L < 2; ++L) { Aside[L] = (Aside[L]+FV{Way.X, Way.Y, 0.}*((L == 0 ? 1. : -1.)*Still*Gives[L])).Capped(17.); }
				}
			}
			for (int L = 0; L < 2; ++L)
			{
				const bool bMore = std::abs(Open[L]) > std::abs(Turned[L].At) || Aside[L].Size() > Moved[L].Size();
				const double W = bMore ? Mix(13., std::max(13., Quick), Ease(3., 12., Before)) : 6.; // (quick to give way, slow to come back)
				Turned[L].To(Open[L], W, Dt);
				const double E = std::exp(-W*Dt); const FV D = Moved[L]-Aside[L], C = Going[L]+D*W;
				Moved[L] = Aside[L]+(D+C*Dt)*E; Going[L] = (Going[L]-C*(W*Dt))*E;
			}
			if (std::abs(Turned[0].At)+std::abs(Turned[1].At) < .002 && Moved[0].Size()+Moved[1].Size() < .05) { return; }
			const double Now[2] = {Turned[0].At, Turned[1].At};
			Q = P; Lay(Q, P, Foot0, Now, Moved); P = Q;
		}

	private:
		struct FEase
		{
			double At = 0., Speed = 0.;
			void To(double Goal, double W, double Dt) { const double E = std::exp(-W*Dt), D = At-Goal, C = Speed+W*D; At = Goal+(D+C*Dt)*E; Speed = (Speed-W*C*Dt)*E; }
		};
		FEase Turned[2];
		FV Moved[2], Going[2];

		static void Lay(FPose& Q, const FPose& P, const FX (&Feet)[2], const double (&Open)[2], const FV (&Aside)[2])
		{
			for (int L = 0; L < 2; ++L)
			{
				for (int J : {Thigh, Calf, Foot, Ball}) { Q.B[Of(J, L)] = P.B[Of(J, L)]; }
				FFeet::LayLeg(Q, L, {Feet[L].R, Feet[L].T+Aside[L]});
				const FV H = Q.B[Of(Thigh, L)].T; const FQ Turn = FQ::Of((Q.B[Of(Foot, L)].T-H).Unit()*Open[L]);
				Q.B[Of(Thigh, L)].R = (Turn*Q.B[Of(Thigh, L)].R).Unit();
				Q.B[Of(Calf, L)] = {(Turn*Q.B[Of(Calf, L)].R).Unit(), H+Turn.Turn(Q.B[Of(Calf, L)].T-H)};
			}
		}

		static constexpr double Floor = 6.5;

		/** How far the legs are in each other, cm: thighs, shins, and each thigh with the other shin. (Way: where the left one would go.) */
		static double InEachOther(const FPose& Q, const FV& Left, double Lets, FV* Way = nullptr)
		{
			double Sum = 0., Most = 0.;
			for (int Pair = 0; Pair < 4; ++Pair)
			{
				const bool bShin[2] = {Pair == 1 || Pair == 2, Pair == 1 || Pair == 3};
				FV A[2], B[2]; double R = -Lets;
				for (int L = 0; L < 2; ++L)
				{
					const FV H = Q.B[Of(Thigh, L)].T, K = Q.B[Of(Calf, L)].T;
					A[L] = bShin[L] ? K : H+(K-H)*.35; B[L] = bShin[L] ? Q.B[Of(Foot, L)].T : K; R += bShin[L] ? 6.4 : 7.6;
				}
				double T[2]; const FV Off = Near(A[0], B[0], A[1], B[1], T);
				double In_ = R-Off.Size(); FV To = Off.Unit(Left);
				if (Pair == 0)
				{
					// Thighs have only one right side: past the other one is worse than in it.
					const double Side = Off.Dot(Left), Over = Off.Across(Left).Size(), K = (B[0]-B[1]).Dot(Left);
					In_ = std::max(Over < R ? std::sqrt(R*R-Over*Over)-Side : 0., Near(A[0], B[0], A[1], B[1], T).Size() < 1.5*R ? std::min(8., -.5*K) : 0.); To = Left;
				}
				if (In_ > 0.) { Sum += In_; if (In_ > Most) { Most = In_; if (Way) { *Way = To; } } }
			}
			return Sum;
		}

		/** From the nearest place on the second line to the nearest on the first. */
		static FV Near(const FV& A0, const FV& B0, const FV& A1, const FV& B1, double (&T)[2])
		{
			const FV D0 = B0-A0, D1 = B1-A1, R = A0-A1;
			const double A = D0.Dot(D0), E = D1.Dot(D1), F = D1.Dot(R), C = D0.Dot(R), B = D0.Dot(D1), Den = A*E-B*B;
			T[0] = Den > 1.e-6 ? std::clamp((B*F-C*E)/Den, 0., 1.) : .5;
			T[1] = std::clamp((B*T[0]+F)/std::max(E, 1.e-6), 0., 1.);
			T[0] = std::clamp((B*T[1]-C)/std::max(A, 1.e-6), 0., 1.);
			return A0+D0*T[0]-A1-D1*T[1];
		}
	};
}
