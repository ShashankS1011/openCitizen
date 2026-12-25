#pragma once

#include "SpaceBodyFeet.h"

// Where the feet stand. There is one idle, and everybody stood on its two footprints, a good foot's length apart, the toes alike. People who come
// to rest take their weight on one leg and set the other foot down again where it suits them: a little ahead or behind, closer, the toes out.
// So does this, once each time a foot has come free of the weight (SpaceBodyRest.h), and not every time. A foot that carries never moves; when
// they walk off or turn, each foot takes up the captured way again as it is lifted. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FFootprints
	{
	public:
		bool bFresh = true;
		double Own = 0.;    // -1 to 1, somebody's own for good
		double Load = 0.;   // -1 all their weight on the right foot, 1 on the left; as of the frame before
		bool bHeld = false; // a captured fidget has the feet: no new step
		bool bAtEase = false; // whoever waits sets the free foot further off: ahead, sometimes back, the toes out

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			const FQ Faces{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]};
			if (bFresh || In.bDead || In.bOther || In.bAir || In.bOwnEyes || Dt <= 0. || Dt > .3)
			{
				const unsigned Had = Times; const bool bEase = bAtEase; *this = FFootprints{Own, Load, Had}; bAtEase = bEase; Was = Faces; bFresh = false; return;
			}
			// What stands stays in its place on the ground while the body turns over it.
			const double Yaw = (Was.Inv()*Faces).Unit().Vec().Z; Was = Faces;
			const FQ Round = FQ::Of({0., 0., -Yaw});
			const FX Given[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			const bool bStands = In.Speed < 6.f && !In.bWalking && In.Seated < .02f && In.Kneel < .02f && In.Cover < .05f && In.Aim < .05f && In.Reload < 0.f && std::abs(Yaw) < .3*Dt;
			Still = bStands ? Still+Dt : 0.; Gone = bStands ? 0. : Gone+Dt;
			for (int S = 0; S < 2; ++S)
			{
				FOne& F = Foots[S]; const double Out = S ? -1. : 1.;
				if (std::abs(Yaw) > 1.e-5) { F.At = Round.Turn(F.At); F.From = Round.Turn(F.From); F.To = Round.Turn(F.To); }
				if (F.Age < F.Long)
				{
					// (On its way it goes on, whatever comes: half a step is worse.)
					F.Age += Dt; const double T = FFeet::Ease5(F.Age/F.Long);
					F.At = Mix(F.From, F.To, T); F.Toe = Mix(F.ToeFrom, F.ToeTo, T);
				}
				else if (!bStands && (F.At.Size() > .01 || std::abs(F.Toe) > .001))
				{
					const bool bUp = Given[S].T.Z > F.Low+2.;
					const double Rate = In.Seated > .02f || In.Kneel > .02f || In.Cover > .05f ? 8. : bUp || Gone > 1.1 ? 15. : .4;
					const double Keep = std::exp(-Rate*Dt); F.At = F.At*Keep; F.Toe *= Keep;
				}
				if (!bStands) { F.bMay = true; continue; }
				F.Low = Still > .25 ? Mix(F.Low, Given[S].T.Z, 1.-std::exp(-6.*Dt)) : std::min(F.Low, Given[S].T.Z);
				// (Weight on it: the next time it comes free it may go again.)
				const double Has = .5+.5*Load*Out;
				if (Has > .62) { F.bMay = true; F.Wait = .25+1.1*(.5+.5*Roll(S+3)); }
				if (Has > .3 || !F.bMay || bHeld || Still < .7 || F.Age < F.Long || Foots[1-S].Age < Foots[1-S].Long) { continue; }
				if ((F.Wait -= Dt) > 0.) { continue; }
				F.bMay = false; ++Times;
				if (Roll(11) > (bAtEase ? .8 : .45) || std::abs(Given[0].T.Z-Given[1].T.Z) > 2.5) { continue; }
				// From the footprint of the idle, and clear of the other foot.
				FV To{Out*(-3.8+4.6*Roll(12)), 8.*Roll(13), 0.};
				if (bAtEase) { const double Way = Roll(13); To = {Out*(1.+4.5*Roll(12)), Way > -.45 ? 9.+7.*Way : -5.+4.*(Way+1.), 0.}; }
				const FV Other = Given[1-S].T+Foots[1-S].At; const double Apart = Out*(Given[S].T.X+To.X-Other.X);
				if (Apart < 14.) { To.X += Out*(14.-Apart); }
				if ((To-F.At).Size() < 3.) { continue; }
				F.From = F.At; F.To = To.Capped(bAtEase ? 17. : 11.); F.ToeFrom = F.Toe; F.ToeTo = Out*(bAtEase ? .24+.18*Roll(14) : .09+.13*Roll(14)); F.Age = 0.; F.Long = .36+.022*(F.To-F.From).Size();
			}
			for (int S = 0; S < 2; ++S)
			{
				const FOne& F = Foots[S]; const bool bGoes = F.Age < F.Long;
				if (F.At.Size() < .01 && std::abs(F.Toe) < .001 && !bGoes) { continue; }
				FX Goal = P.B[Of(Foot, S)]; Goal.T += F.At;
				FQ Turn = FQ::Of({0., 0., F.Toe});
				if (bGoes)
				{
					// The heel first, a few centimetres off the ground, down again flat.
					const double T = F.Age/F.Long, Far = (F.To-F.From).Size(), Arc = std::sin(3.14159265*T);
					Goal.T.Z += (.9+.24*Far)*Arc*Arc; Turn = Turn*FQ::Of({-.016*Far*std::sin(3.14159265*std::min(1., 1.5*T)), 0., 0.});
				}
				Goal.R = (Turn*Goal.R).Unit();
				FFeet::LayLeg(P, S, Goal);
			}
		}

		FFootprints() = default;

	private:
		FFootprints(double InOwn, double InLoad, unsigned Had) : Own(InOwn), Load(InLoad), Times(Had) {}
		struct FOne { FV At, From, To; double Toe = 0., ToeFrom = 0., ToeTo = 0., Age = 1., Long = 0., Low = 20., Wait = .5; bool bMay = true; };
		FOne Foots[2];
		FQ Was;
		double Still = 0., Gone = 0.; unsigned Times = 0;
		double Roll(unsigned Salt) const { unsigned H = (unsigned(std::int64_t((Own+2.)*1.e6))+Salt*7919u+Times*104729u)*2654435761u; H ^= H >> 13; H *= 3266489917u; return (H>>16)/32767.5-1.; }
	};
}
