#pragma once

#include "SpaceBodyHold.h"

// Somebody who lies or sits slumped on the ground: hit, thrown, or worse. Where their limbs come to rest is worked out as points that fall, and
// those know nothing of each other: a forearm lay through a thigh for as long as anybody looked. The arm is laid beside it, over it or on the
// ground instead, the nearest place that is free, and stays where it is. No engine types (Tests/Characters/Lies.cpp).
namespace SpaceBody
{
	class FLies
	{
	public:
		struct FArmLaid { TEase<FV> Wrist; TEase<double> Turn; FV To; double By = 0.; bool bAway = false; float Wait = 0.f, Look = 0.f; };
		FArmLaid Arm[2];
		bool bFresh = true;
		double Asks = 70.; // from how much on another place is looked for (-LieSooner: 15; at 70 an upper arm lay in the ribs for as long as anybody looked)
		double Down = 0.; // for how long they have been on their way down or there

		/** Up and Floor: the ground they lie on, seen from the body (a point is on it where Up.Dot(point) is Floor). */
		void Solve(FPose& P, const FShape& Shape, const FV& Up, double Floor, double Dt)
		{
			FAround Body(P, Shape), Core = Body;
			const FQ Trunk = P.B[Spine4].R;
			// (In the fall itself nobody sees where an arm goes through, but everybody would see it torn aside.)
			Down = bFresh ? 0. : Down+Dt;
			const double Rate = Mix(3., 10., Ease(.3, .9, Down));
			for (int S = 0; S < 2; ++S)
			{
				FArmLaid& A = Arm[S];
				const FV From = P.B[Of(Upper, S)].T, E0 = P.B[Of(Lower, S)].T, W0 = P.B[Of(Hand, S)].T;
				const double Lu = (E0-From).Size(), Lf = (W0-E0).Size(), Most = std::max((Lu+Lf)*.995, (W0-From).Size()), Least = std::min(std::abs(Lu-Lf)+7., (W0-From).Size());
				if (Lu < 5. || Lf < 5.) { continue; }
				// Core: the trunk and the head. Body: the legs.
				Body.Within((From+W0)*.5, Lu+30.); Core.N = 0;
				{ int N = 0; for (int I = 0; I < Body.N; ++I) { const int B = Body.Near[I]; (BoneOf(B) < SideL ? Core.Near[Core.N++] : Body.Near[N++]) = B; } Body.N = N; }
				const auto Place = [&](const FV& Off, double Turn, FV& E, FV& W)
				{
					const FV L = W0+Off-From; W = From+L.Unit()*std::clamp(L.Size(), Least, Most);
					const FV Dir = (W-From).Unit(); const double D = std::max((W-From).Size(), 1.), Along = std::clamp((Lu*Lu+D*D-Lf*Lf)/(2.*D), -Lu, Lu), R = std::sqrt(std::max(0., Lu*Lu-Along*Along));
					E = From+Dir*Along+FQ::Of(Dir*Turn).Turn((E0-From).Across(Dir).Unit(Up.Across(Dir).Unit({1., 0., 0.}))*R);
				};
				const auto In = [&](const FV& E, const FV& W)
				{
					double Sum = 0.;
					// (On the breast a sleeve may give a little. Through a leg it may not: that is what everybody sees.)
					const auto Ball = [&](const FV& At, double R)
					{
						const double D = std::max(0., Core.Depth(At, R)-1.2), L = Body.Depth(At, R), G = std::max(0., Floor+R-Up.Dot(At));
						Sum += D*std::min(D, 6.)+2.*L*std::min(L, 6.)+1.5*G*std::min(G, 6.);
					};
					for (int K = 2; K < Stations; ++K) { Ball(From+(E-From)*((K+.5)/Stations), Shape.Arm[S][0][K].R-1.6); }
					for (int K = 0; K < Stations; ++K) { Ball(E+(W-E)*((K+.5)/Stations), Shape.Arm[S][1][K].R-.8); }
					// (And the hand beyond it.)
					const FV Tip = P.B[Of(Middle1, S)].T-W0; Ball(W+Tip*.7, 3.2);
					return Sum;
				};
				// (Which way the elbow bends is a matter of the whole arm: laid to bend the other way, all of it has to roll over.)
				const FV A0 = (E0-From).Unit(), N0 = A0.Cross((W0-E0).Unit());
				const auto Rolled = [&](const FV& E, const FV& W)
				{
					const FV A1 = (E-From).Unit(), N1 = A1.Cross((W-E).Unit()), N = FQ::Between(A0, A1).Turn(N0).Across(A1).Unit(), M = N1.Across(A1).Unit();
					return std::atan2(A1.Dot(N.Cross(M)), N.Dot(M))*Ease(.04, .2, std::min(N0.Size(), N1.Size()));
				};
				// (A hand laid on the belly or the breast, on a wound: it may come up onto it, not off it.)
				const FV Palm = (P.B[Of(Middle1, S)].T-W0)*.7;
				const bool bOnThem = Core.Depth(W0+Palm, 6.) > 0.;
				FV E, W; A.Wait -= float(Dt); A.Look -= float(Dt);
				Place(Trunk.Turn(A.To), A.By, E, W);
				const double Now = In(E, W);
				if (A.bAway && A.Wait <= 0.f)
				{
					// (Where they lay is free by now: back to it.)
					FV E1, W1; Place({}, 0., E1, W1);
					if (In(E1, W1) < 8.) { A.To = {}; A.By = 0.; A.bAway = false; A.Wait = .3f; } else { A.Wait = .1f; }
				}
				if ((Now > Asks || (A.bAway && std::abs(Rolled(E, W)) > 1.7)) && (A.Look <= 0.f || bFresh))
				{
					// (Falling, all of it moves: looked at again ten times a second. At rest what was found holds.)
					double Best = 1.e9; const FV Had = Trunk.Turn(A.To); const double HadBy = A.By;
					const auto Try = [&](const FV& Off, double Turn)
					{
						FV Te, Tw; Place(Off, Turn, Te, Tw);
						double Cost = In(Te, Tw)+2.*Off.Size()+14.*std::abs(Turn)+(A.bAway ? .7 : .25)*(Off-Had).Size()+(A.bAway ? 14. : 2.)*std::abs(Turn-HadBy)+1.5*std::max(0., Up.Dot(Tw)-std::max(Up.Dot(W0), Floor+10.));
						if (bOnThem) { Cost += std::min(45., 5.*std::max(0., 11.-Core.Depth(Tw+Palm, 15.))); }
						if (Cost < Best) { Cost += 26.*std::max(0., std::abs(Rolled(Te, Tw))-1.4); }
						if (Cost < Best) { Best = Cost; A.To = Trunk.Inv().Turn(Off); A.By = Turn; }
					};
					for (int T = -6; T <= 6; ++T) { Try({}, T*.36); }
					for (double R : {4., 8., 13., 20., 28., 38.}) for (int X = -1; X <= 1; ++X) for (int Y = -1; Y <= 1; ++Y) for (int Z = -1; Z <= 1; ++Z)
					{
						if (X || Y || Z) { for (int T = -3; T <= 3; ++T) { Try(FV{double(X), double(Y), double(Z)}.Unit()*R, T*.5); } }
					}
					A.bAway = A.To.Size() > .5 || std::abs(A.By) > .05; A.Wait = .3f; A.Look = .1f;
				}
				if (Dt <= 0.) {} else if (Dt > .3) { A.Wrist = {A.To, {}}; A.Turn = {A.By, 0.}; } else { A.Wrist.Go(A.To, Rate, Dt); A.Turn.Go(A.By, Rate, Dt); }
				if (A.Wrist.At.Size() < .05 && std::abs(A.Turn.At) < .004) { continue; }
				Place(Trunk.Turn(A.Wrist.At), A.Turn.At, E, W);
				LayArm(P, S, E, W, (Part(FQ::Between(W0-E0, W-E), .8)*P.B[Of(Hand, S)].R).Unit());
			}
			bFresh = false;
		}
	};
}
