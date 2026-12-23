#pragma once

#include "SpaceBodyFeet.h"

// How somebody sits. There is one captured way to sit, and everybody had both knees 28 cm apart and both feet side by side to the centimetre,
// for good. People have one foot ahead and the other drawn back on its toes, or both out in front, the knees wider or closer, and every half
// minute or so they change it, one foot after the other. Only feet that stand on the ground: those on the ring of a stool stay on it. Never
// inward, where a table has its post. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FSeat
	{
	public:
		bool bFresh = true;
		double Own = 0.; // -1 to 1, somebody's own for good

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			if (bFresh || In.bDead || In.bOther || In.bAir || In.bOwnEyes || Dt <= 0. || Dt > .3) { const double Mine = Own; const unsigned Had = Times; *this = FSeat(); Own = Mine; Times = Had; bFresh = false; return; }
			const bool bSits = In.Seated > .97f && In.Armed < .5f && P.B[Of(Foot, 0)].T.Z < 13. && P.B[Of(Foot, 1)].T.Z < 13.;
			Since = bSits ? Since+Dt : 0.;
			if (!bSits)
			{
				// (Getting up they take the captured way again, soon but not at once.)
				const double Keep = std::exp(-Dt*5.); for (FOne& F : Foots) { F.At = F.At*Keep; F.Toe *= Keep; F.Heel *= Keep; F.Age = F.Long; } Open *= Keep; Next = -1.;
			}
			else
			{
				if (Next < 0.) { Next = .4+1.4*(.5+.5*Roll(1)); }
				const double Lap = std::max(In.OnBody[0], In.OnBody[1]);
				if ((Next -= Dt) <= 0.) { ++Times; Next = (30.+16.*Own)*(1.+.5*Roll(2)); Choose(1.-.55*Lap); }
				Open += (Rad*(5.+11.*Own)*(1.-.6*Lap)-Open)*(1.-std::exp(-Dt*1.2));
				for (FOne& F : Foots)
				{
					if (F.Age >= F.Long) { continue; }
					F.Age += Dt; const double T = FFeet::Ease5(F.Age/F.Long);
					F.At = Mix(F.From.At, F.To.At, T); F.Toe = Mix(F.From.Toe, F.To.Toe, T); F.Heel = Mix(F.From.Heel, F.To.Heel, T);
				}
			}
			for (int S = 0; S < 2; ++S)
			{
				const FOne& F = Foots[S]; const double Out = S ? -1. : 1.;
				if (F.At.Size() < .02 && std::abs(F.Toe) < .001 && F.Heel < .002 && Open < .001 && Open > -.001) { continue; }
				const FX Foot0 = P.B[Of(Foot, S)], Ball0 = P.B[Of(Ball, S)]; const FV Tip = Foot0.Local(Ball0.T);
				const double T = F.Age < F.Long ? std::clamp(F.Age/F.Long, 0., 1.) : 0., Arc = std::sin(3.14159265*T);
				// About the ball of the foot: that is what stays on the ground when the heel goes up.
				const FQ Round = FQ::Of({0., 0., Out*F.Toe}); const FV Across = Round.Turn(FV{1., 0., 0.});
				FX Goal; Goal.R = (FQ::Of(Across*-F.Heel)*Round*Foot0.R).Unit();
				Goal.T = Ball0.T+F.At+FV{0., 0., T > 0. ? .12*(F.To.At-F.From.At).Size()*Arc*Arc+.5*Arc : 0.}-Goal.R.Turn(Tip);
				FFeet::LayLeg(P, S, Goal);
				P.B[Of(Ball, S)].R = (Round*Ball0.R).Unit(); // (the toes flat)
				// The knee out or in, about the line from the hip to the ankle.
				const FV H = P.B[Of(Thigh, S)].T; const FQ Swing = FQ::Of((P.B[Of(Foot, S)].T-H).Unit()*(-Out*Open));
				for (int B : {Of(Thigh, S), Of(Calf, S)}) { P.B[B] = {(Swing*P.B[B].R).Unit(), H+Swing.Turn(P.B[B].T-H)}; }
			}
		}

	private:
		struct FWay { FV At; double Toe = 0., Heel = 0.; };
		struct FOne { FV At; double Toe = 0., Heel = 0., Age = 1., Long = 0.; FWay From, To; };
		FOne Foots[2];
		static constexpr double Rad = 1./57.29578;
		double Since = 0., Next = -1., Open = 0.; unsigned Times = 0;
		double Roll(unsigned Salt) const { unsigned H = (unsigned(std::int64_t((Own+2.)*1.e6))+Salt*7919u+Times*104729u)*2654435761u; H ^= H >> 13; H *= 3266489917u; return (H>>16)/32767.5-1.; }

		void Choose(double Much)
		{
			const double Kind = .5+.5*Roll(3); const int First = Roll(4) > 0. ? 1 : 0;
			for (int I = 0; I < 2; ++I)
			{
				const int S = I ? 1-First : First; FOne& F = Foots[S]; const double Out = S ? -1. : 1., A = .5+.5*Roll(5+I), B = .5+.5*Roll(7+I);
				double Ahead = 0., Heel = 0.;
				if (Kind < .4) { Ahead = I ? -5.-6.*A : 6.+9.*A; Heel = I ? Rad*(9.+14.*B) : 0.; }   // one ahead, the other drawn back on its toes
				else if (Kind < .65) { Ahead = 6.+8.*(.5+.5*Roll(9))+2.*Roll(5+I); }                  // both out in front
				else if (Kind < .85) { Ahead = -4.-4.*A; Heel = I ? Rad*(8.+10.*B) : 0.; }           // both drawn back
				else { Ahead = 3.*Roll(5+I); }
				F.From = {F.At, F.Toe, F.Heel}; F.To = {FV{Out*4.5*B, Ahead, 0.}*Much, Rad*(2.+10.*A), Heel*Much};
				// (The second one follows the first.)
				F.Long = .42+.02*(F.To.At-F.From.At).Size(); F.Age = I ? -(.25+.7*B) : 0.;
			}
		}
	};
}
