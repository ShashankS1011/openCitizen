#pragma once

#include "SpaceBodyFeet.h"

// A foot on the ground stays where it is while one motion becomes another (foot locking, as in "Dead Blending" and the foot sliding
// cleanup of Kovar, Gleicher and Schreiner 2002). The new motion has its feet elsewhere. What differs is kept as it is for as long as
// a foot bears weight and comes in while it swings; somebody who has come to rest takes a small step instead. By the ball of the
// foot, so the heel may rise over it. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FPlant
	{
	public:
		bool bFresh = true;
		int Steps = 0;
		bool bSetsOff = true;        // (-PriorSetOff)

		/** Is: the pose as it is shown before this; Raw: what comes in, whose feet say when they are down. bJoin: another motion since this frame. */
		void Solve(FPose& P, const FPose& Raw, const FInput& In, bool bJoin)
		{
			const double Dt = In.Dt;
			const FX Body{FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}, {In.World[0], In.World[1], In.World[2]}};
			const FV Went = (Body.T-Stood.T)*(1./std::max(Dt, 1.e-3)), Up = Body.R.Turn({0.,0.,1.});
			const bool bCarried = std::abs(Went.Across(Up).Size()-In.Speed) > 60.+.5*In.Speed;
			Stood = Body;
			if (bFresh || bCarried || In.bDead || In.bOther || In.bAir || In.Speed > 330.f || Dt <= 0. || Dt > .1)
			{
				for (int S = 0; S < 2; ++S) { FFoot& F = Foot[S]; F = {}; F.Raw = F.At = Body.At(Raw.B[Of(Ball, S)].T); F.Turned = F.RawTurn = Body.R*Raw.B[Of(SpaceBody::Foot, S)].R; Goal[S] = Raw.B[Of(SpaceBody::Foot, S)]; }
				bFresh = bBusy = false; return; // (with goals of its own: the feet of the last time, or of nobody, were used for a frame)
			}
			// Setting off, the stand is mixed with a walk that is somewhere else in its stride, and both feet slid there over the floor. For the first
			// strides a foot that only slides stays where it is, and takes a step of its own once the walk has left it behind.
			if (In.Speed < 8.f) { Waited += Dt; Goes = 0.; } else { if (Waited < .4 && Goes <= 0.) { Goes = 9.; } Waited = 0.; Goes += Dt; }
			if (In.Speed > 40.f) { Walked = 0.; } else { Walked += Dt; }
			const bool bStops = bSetsOff && In.Speed < 25.f && Walked < 1.; // (and the same when they come to a stand)
			const bool bOff = bStops || (bSetsOff && Goes > 0. && Goes < 1.);
			Rested = In.Speed < 25.f ? Rested+Dt : 0.;
			bool bAny = false;
			const bool bLow = In.Seated > .02f || In.Kneel > .02f; // (sitting or kneeling down: the feet go along, softly)
			const double Least = std::min({3., Raw.B[Of(Ball, 0)].T.Z, Raw.B[Of(Ball, 1)].T.Z});
			for (int S = 0; S < 2; ++S)
			{
				FFoot& F = Foot[S];
				const FV Due = Body.At(Raw.B[Of(Ball, S)].T); const FQ DueTurn = (Body.R*Raw.B[Of(SpaceBody::Foot, S)].R).Unit();
				const double Pace = (Due-F.Raw).Size()/Dt;
				const bool bLeaps = bJoin || Pace > 480.+3.2*In.Speed || (DueTurn*F.RawTurn.Inv()).Unit().Vec().Size() > Whirl*Dt; // (nor does a foot swing like that)
				const double Tall = (Due-Body.T).Dot(Up);
				if (Goes <= 0.) { F.Floor = Tall; } else { F.Floor = std::min(F.Floor, Tall); }
				// (A foot that has come down as they stop stays there, whatever speed the walk still had for it.)
				if (bStops && !bLow && !F.bDown && Tall < F.Floor+Clears && (F.At-Body.T).Dot(Up) < F.Floor+Clears+.4) { F.bDown = true; }
				const bool bSlides = bOff && !bLow && F.bDown && !bLeaps && F.Age >= Long && Pace > Slides && Tall < F.Floor+Clears;
				F.RawTurn = DueTurn;
				if (bLeaps)
				{
					// (Where it is, or where its swing was taking it.)
					const FV Now = F.At+(F.bDown ? FV{} : F.Speed.Capped(500.)*Dt);
					F.Off = Now-Due; F.Turn = (F.Turned*DueTurn.Inv()).Unit().Vec(); F.Drift = F.Spin = {};
					if (F.Off.Size() > Far) { F.Off = F.Off.Capped(Far); }
					F.Age = 9.;
				}
				else if (!bSlides) { F.bDown = !bLow && (F.bDown ? Pace < Lifts : Pace < Lands); }
				if (bSlides)
				{
					const FV Slid = (Due-F.Raw).Across(Up);
					F.Off = F.Off-Slid; F.Drift = Up*F.Drift.Dot(Up);
				}
				F.Raw = Due;
				if (F.Age < Long)
				{
					F.Age += Dt; const double T = std::clamp(F.Age/Long, 0., 1.);
					F.Off = F.From*(1.-FFeet::Ease5(T)); F.Turn = F.FromTurn*(1.-FFeet::Ease5(T)); F.High = 16.*T*T*(1.-T)*(1.-T)*std::min(5., 1.2+.22*F.From.Size());
				}
				else
				{
					F.High = 0.;
					if (!bLeaps)
					{
						// (On a spring, from rest: what comes in at once would be a jump of its own.)
						const double E = std::exp(-Rate*Dt);
						const FV A = F.Drift+F.Off*Rate, B = F.Spin+F.Turn*Rate;
						F.Turn = (F.Turn+B*Dt)*E; F.Spin = F.Turn*-Rate+B*E;
						// (Of a foot that stands only its height comes in: the floor is where it is.)
						const FV Was = F.Off;
						F.Off = (F.Off+A*Dt)*E; F.Drift = F.Off*-Rate+A*E;
						if (F.bDown) { F.Off = Was+Up*(F.Off-Was).Dot(Up); F.Drift = Up*F.Drift.Dot(Up); }
					}
					if (F.bDown && (Rested > .12 ? F.Off.Size() > 4. : bOff && F.Off.Across(Up).Size() > Behind) && Foot[1-S].Age >= Long*.8 && !bLeaps) { F.From = F.Off; F.FromTurn = F.Turn; F.Age = 0.; ++Steps; }
				}
				// (A body that turns on takes a planted foot along, on its ball, once the hip has nothing left to give.)
				if (const double Yaw = F.Turn.Dot(Up), Over = std::abs(Yaw)-Pivot; Over > 0.)
				{
					const double Less = std::min(Over*(1.-std::exp(-20.*Dt)), 15.7*Dt)*(Yaw > 0. ? 1. : -1.);
					F.Turn = F.Turn-Up*Less; if (F.Age < Long) { F.FromTurn = F.FromTurn-Up*Less; }
				}
				if (F.Off.Size() < .15 && F.Turn.Size() < .01) { F.Off = F.Turn = {}; }
				// (Never lower than the new motion has the lower of its feet: that is the floor.)
				if (const double Under = Least-(Due+F.Off-Body.T).Dot(Up); Under > 0. && F.Off.Dot(Up) < 0.) { F.Off += Up*std::min(Under, -F.Off.Dot(Up)); }
				const FV At = Due+F.Off+Up*F.High;
				F.Speed = (At-F.At)*(1./Dt); F.At = At; F.Turned = (FQ::Of(F.Turn)*DueTurn).Unit();
				bAny |= F.Off.Size() > 0. || F.Turn.Size() > 0. || F.High > 0.;
			}
			bBusy = bAny;
			for (int S = 0; S < 2; ++S)
			{
				const FQ R = (Body.R.Inv()*Foot[S].Turned).Unit();
				const FV Reach = Raw.B[Of(SpaceBody::Foot, S)].Local(Raw.B[Of(Ball, S)].T);
				Goal[S] = {R, Body.Local(Foot[S].At)-R.Turn(Reach)};
			}
		}

		FX Goal[2];
		bool bBusy = false;
		double Far = 34., Lands = 45., Lifts = 85., Rate = 16., Whirl = 17., Long = .3, Pivot = .8;
		double Slides = 20., Clears = 1.4, Behind = 7.;

	private:
		struct FFoot { FV Raw, At, Off, Turn, Speed, Drift, Spin, From, FromTurn; FQ Turned, RawTurn; double Age = 9., High = 0., Floor = 3.; bool bDown = true; };
		FFoot Foot[2];
		FX Stood;
		double Rested = 0., Waited = 0., Goes = 9., Walked = 9.; // (at rest for so long; since they set off)
	};
}
