#pragma once

#include "SpaceBodyFeet.h"

// A body has weight: where the ground goes up or down a step, the one who walks there does not. What carries a person jumps from the one
// height to the other in a frame or two; the hips take the time a knee takes for it, and the feet are where the ground is. A slope, a
// lift and a ship under way are no steps: they go at a pace that changes little from frame to frame. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FLevel
	{
	public:
		bool bFresh = true;
		double Off = 0.; // how much higher the hips are than the pose has them

		void Solve(FPose& P, const FInput& In)
		{
			const FX Body{FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}, {In.World[0], In.World[1], In.World[2]}};
			const double Dt = In.Dt;
			const FV Up = Body.R.Turn({0.,0.,1.}), Move = Body.T-Stood;
			const bool bOut = bFresh || Dt <= 0. || Dt > .1 || In.bDead || In.bOther || In.bAir || std::abs(Move.Across(Up).Size()/std::max(Dt, 1.e-3)-In.Speed) > 60.+.5*In.Speed;
			Stood = Body.T;
			if (bOut) { Off = Speed = Climb = 0.; bFresh = false; return; }
			const double Rise = Move.Dot(Up), Sudden = Rise-Climb*Dt;
			// (Further than any step is high: put somewhere else.)
			if (std::abs(Rise) > 45. || std::abs(Climb) > 220.) { Off = Speed = 0.; Climb = std::abs(Rise) > 45. ? 0. : Rise/Dt; return; }
			if (std::abs(Sudden) > Least*std::max(1., Dt*30.)) { Off = std::clamp(Off-Sudden, -Most, Most); }
			Climb += (Rise/Dt-Climb)*(1.-std::exp(-Dt*8.));
			const double E = std::exp(-Rate*Dt), C = Speed+Off*Rate;
			Off = (Off+C*Dt)*E; Speed = Off*-Rate+C*E;
			const double On = Off*(1.-Ease(In.Seated));
			if (std::abs(On) < .05) { return; }
			FX Goal[2]; double Lift = On;
			for (int S = 0; S < 2; ++S) { Goal[S] = P.B[Of(Foot, S)]; }
			if (On > 0.)
			{
				// Up to where the legs still reach: the foot that hangs lower may come short by a little.
				double Can[2];
				for (int S = 0; S < 2; ++S)
				{
					const FV Hip = P.B[Of(Thigh, S)].T, D = Goal[S].T-Hip;
					const double Long = .985*((P.B[Of(Calf, S)].T-Hip).Size()+(Goal[S].T-P.B[Of(Calf, S)].T).Size()), Flat = std::hypot(D.X, D.Y);
					Can[S] = std::max(0., std::sqrt(std::max(0., Long*Long-Flat*Flat))+D.Z);
				}
				Lift = std::min({On, std::max(Can[0], Can[1]), std::min(Can[0], Can[1])+Hangs});
			}
			for (FX& B : P.B) { B.T.Z += Lift; }
			for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Goal[S]); }
		}

		double Rate = 13., Least = 1.4, Most = 34., Hangs = 5.;

	private:
		FV Stood;
		double Speed = 0., Climb = 0.;
	};
}
