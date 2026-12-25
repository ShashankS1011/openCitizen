#pragma once

#include "SpaceBodyHold.h"

// Whoever was brought down by their own weight is laid still as soon as the trunk is, and an arm that was on its way at that moment stood up from the
// elbow for as long as they lay there, rifle and all. Here the arm goes on falling: from the shoulder and from the elbow, as fast as weight takes it,
// until it lies on the ground or on the body itself. SpaceBodyLies.h then lays it beside whatever it must not lie in. No engine types.
namespace SpaceBody
{
	class FArmsDown
	{
	public:
		FQ Turn[2][2];                  // [side][upper, lower]: how far each has gone on from where it was laid
		double Rate[2][2] = {};         // and how fast it goes, rad/s

		void Drop() { for (int S = 0; S < 2; ++S) for (int J = 0; J < 2; ++J) { Turn[S][J] = {}; Rate[S][J] = 0.; } }

		/** bLies: lying still. Up and Floor: the ground, seen from the body (a point is on it where Up.Dot(point) is Floor). True if it moved anything. */
		bool Solve(FPose& P, const FShape& Shape, const FV& Up, double Floor, bool bLies, double Dt)
		{
			bool bAny = false;
			const FV Across = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Unit({1., 0., 0.});
			for (int S = 0; S < 2; ++S)
			{
				const FV From = P.B[Of(Upper, S)].T, U0 = P.B[Of(Lower, S)].T-From, F0 = P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T, H0 = (P.B[Of(Middle1, S)].T-P.B[Of(Hand, S)].T)*.8;
				if (U0.Size() < 5. || F0.Size() < 5.) { continue; }
				// (On their feet again: what is left of it goes with the movement.)
				if (!bLies) { const double Left = std::exp(-14.*std::max(Dt, 0.)); for (int J = 0; J < 2; ++J) { Turn[S][J] = Part(Turn[S][J], Left); Rate[S][J] = 0.; } }
				else
				{
					FAround Body(P, Shape); Body.Within(From, U0.Size()+F0.Size()+30.);
					const auto In = [&](const FQ& A, const FQ& B)
					{
						const FV E = From+A.Turn(U0), W = E+B.Turn(F0), H = B.Turn(H0); double Sum = 0.;
						const auto Ball = [&](const FV& At, double R) { Sum += std::max(0., Body.Depth(At, R)-.8)+2.*std::max(0., Floor+R-Up.Dot(At)); };
						for (int K = 2; K < Stations; ++K) { Ball(From+(E-From)*((K+.5)/Stations), Shape.Arm[S][0][K].R-1.4); }
						for (int K = 0; K < Stations; ++K) { Ball(E+(W-E)*((K+.5)/Stations), Shape.Arm[S][1][K].R-.6); }
						Ball(W+H, 3.4);
						return Sum;
					};
					const FV Flat = Across*(S ? -1. : 1.), Out = (Flat-Up*Flat.Dot(Up)).Unit(Flat);
					for (double Left = std::min(std::max(Dt, 0.), .3); Left > 1.e-6; Left -= 1./120.)
					{
						const double T = std::min(Left, 1./120.);
						for (int J = 0; J < 2; ++J)
						{
							const FV Is = Turn[S][J].Turn(J ? F0 : U0).Unit();
							// (Balanced straight up it falls outward, away from the body.)
							const FV Way = (Up*-1.+Out*(.9*Ease(.2, .95, Is.Dot(Up)))).Unit(), Axis = Is.Cross(Way);
							const double Lever = Axis.Size();
							if (Lever < .03) { Rate[S][J] = 0.; continue; }
							Rate[S][J] = std::min(Rate[S][J]+24.*std::max(Lever, .35)*T, 6.5);
							const auto Try = [&](const FV& About, double By)
							{
								const FQ Step = FQ::Of(About*By), New = (Step*Turn[S][J]).Unit();
								// (The shoulder carries the forearm along as it hangs, not turned with it: that has its own weight.)
								const double Was = In(Turn[S][0], Turn[S][1]), Is1 = J ? In(Turn[S][0], New) : In(New, Turn[S][1]);
								if (Is1 > .05 && Is1 > Was-1.e-4) { return false; }
								Turn[S][J] = New; return true;
							};
							const FV Unit = Axis.Unit();
							if (Try(Unit, std::min(Rate[S][J]*T, std::asin(std::min(1., Lever))))) { continue; }
							// (Something is under it. Off to the side of that, as long as it still goes down; otherwise it lies where it is.)
							if (Is.Dot(Up) > .25 && Try(Is.Cross(Out).Unit(), Rate[S][J]*T*.7)) { continue; }
							Rate[S][J] = 0.;
						}
					}
				}
				if (Turn[S][0].Vec().Size()+Turn[S][1].Vec().Size() < .01) { continue; }
				const FV E = From+Turn[S][0].Turn(U0), W = E+Turn[S][1].Turn(F0);
				LayArm(P, S, E, W, (Turn[S][1]*P.B[Of(Hand, S)].R).Unit());
				bAny = true;
			}
			return bAny;
		}
	};
}
