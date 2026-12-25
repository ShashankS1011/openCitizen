#pragma once

#include "SpaceBodyRig.h"

// A foot does not jump. Clips, joins, turns on the spot and planted prints each hand over to the next, and where two of them do not
// agree a foot is suddenly somewhere else. Whatever the reason, here it becomes a step: it stays where it was last seen, comes off the
// ground and is put down where the pose now has it, one foot after the other. No engine types: Tools/qa/body runs it on recorded poses.
namespace SpaceBody
{
	class FFeet
	{
	public:
		bool bFresh = true;
		bool bLowStep = true;
		bool bTold = false; // another motion has taken over in this frame: what does not carry on is a jump, however small
		bool bTake = false; // a captured take of steps plays on by itself: however quick a foot is there, it is the performer's own step (-TakeFeet)
		int Steps = 0; // (how often, for the log)

		void Solve(FPose& P, const FInput& In)
		{
			const FX Body{FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}, {In.World[0], In.World[1], In.World[2]}};
			const double Dt = In.Dt;
			FX Raw[2]; for (int S = 0; S < 2; ++S) { Raw[S] = Body*P.B[Of(Foot, S)]; }
			const FV Went = (Body.T-Stood.T)*(1./std::max(Dt, 1.e-3));
			// (Aboard something under way, or put somewhere else: where the feet were tells nothing.)
			const bool bCarried = std::abs(Went.Across(Body.R.Turn({0.,0.,1.})).Size()-In.Speed) > 60.+.5*In.Speed;
			if (bFresh || In.bDead || In.bOther || In.bAir || bCarried || In.Seated > .02f || In.Speed > 330.f || Dt <= 0. || Dt > .3)
			{
				for (int S = 0; S < 2; ++S) { Leg[S] = {}; Leg[S].Raw = Leg[S].Shown = Raw[S]; }
				Stood = Body; bFresh = false; Drop = {}; return;
			}
			Stood = Body;
			const FV Up = Body.R.Turn({0.,0.,1.});
			bool bStepped = false;
			for (int S = 0; S < 2; ++S)
			{
				FLeg& L = Leg[S];
				const FV Move = Raw[S].T-L.Raw.T;
				const double Pace = Move.Size()/Dt;
				// Faster than a foot swings at this pace, and not simply gathering speed.
				const bool bJump = !(bTake && !bTold) && Pace > 300.+3.1*In.Speed && Pace > L.Pace*2.2+90.;
				const bool bOff = bTold && Since > .5 && (Move-L.Went*Dt).Size() > 5.;
				L.Went = bJump || bOff ? FV{} : Move*(1./Dt);
				L.Pace = Pace; L.Raw = Raw[S];
				if ((bJump || bOff) && (Raw[S].T-L.Shown.T).Size() > 5.)
				{
					L.Off = L.Shown.T-Raw[S].T; L.Turn = (L.Shown.R*Raw[S].R.Inv()).Vec();
					L.Off = L.Off.Capped(75.);
					L.Age = 0.; L.Long = std::clamp(.17+.0045*L.Off.Size(), .20, .44)*(1.-.35*Ease(40., 200., In.Speed));
					L.High = std::min(8.5, 1.5+.24*L.Off.Across(Up).Size());
					// (One that is up already goes on from there: lifted once more on top of it, it came to knee height.)
					if (bLowStep) { L.High = std::max(.5, L.High-std::max(0., L.Off.Dot(Up))); }
					++Steps; bStepped = true;
				}
			}
			Since = bStepped ? 0. : Since+Dt; // (not one little step after the other)
			double Short = 0.;
			for (int S = 0; S < 2; ++S)
			{
				FLeg& L = Leg[S]; const FLeg& O = Leg[1-S];
				FX Goal = Raw[S];
				if (L.Age < L.Long)
				{
					const bool bWaits = L.Age <= 0. && O.Age > 0. && O.Age < .62*O.Long;
					if (!bWaits) { L.Age += Dt; }
					else { L.Off = (L.Shown.T-Raw[S].T).Capped(75.); L.Turn = (L.Shown.R*Raw[S].R.Inv()).Vec(); } // (stands where it stood)
					const double T = std::clamp(L.Age/L.Long, 0., 1.), Left = 1.-Ease5((T-.08)/.84), Arc = 16.*T*T*(1.-T)*(1.-T);
					Goal.T = Raw[S].T+L.Off*Left+Up*(L.High*Arc);
					Goal.R = (FQ::Of(L.Turn*Left)*Raw[S].R).Unit();
				}
				L.Goal = {Body.R.Inv()*Goal.R, Body.Local(Goal.T)};
				if (L.Age > 0. && L.Age < L.Long)
				{
					// Round the leg that stands and not through it: +X is the left. (Where the pose itself crosses them, as far as it does.)
					const double Own = S == 0 ? 1. : -1., T = L.Age/L.Long;
					const FV Beside = Body.Local(O.Shown.T), Meant = P.B[Of(Foot, S)].T-P.B[Of(Foot, 1-S)].T;
					const double Room = std::min(13., std::max(Own*Meant.X, 6.))*(1.-Ease(14., 34., std::abs(L.Goal.T.Y-Beside.Y)));
					const double Lacks = Room-Own*(L.Goal.T.X-Beside.X);
					if (Lacks > 0.) { L.Goal.T.X += Own*std::min(Lacks, 26.)*Ease(0., .22, T)*(1.-Ease(.82, 1., T)); Goal.T = Body.At(L.Goal.T); }
				}
				L.Shown = Goal;
				const FV Hip = P.B[Of(Thigh, S)].T, D = L.Goal.T-Hip;
				const double Long = .996*((P.B[Of(Calf, S)].T-Hip).Size()+(P.B[Of(Foot, S)].T-P.B[Of(Calf, S)].T).Size()), Flat = std::hypot(D.X, D.Y);
				if (L.Age < L.Long && Flat < Long) { Short = std::max(Short, -D.Z-std::sqrt(Long*Long-Flat*Flat)); }
			}
			// Where the leg would not reach, the hips come down to it.
			Drop.X += (std::min(Short, 7.)-Drop.X)*(1.-std::exp(-Dt*(Short > Drop.X ? 24. : 8.)));
			const bool bBusy = Leg[0].Age < Leg[0].Long || Leg[1].Age < Leg[1].Long || Drop.X > .05;
			if (!bBusy) { return; }
			for (FX& B : P.B) { B.T.Z -= Drop.X; }
			for (int S = 0; S < 2; ++S) { LayLeg(P, S, Leg[S].Goal); }
		}

		static double Ease5(double T) { T = std::clamp(T, 0., 1.); return T*T*T*(10.+T*(6.*T-15.)); }

		/** Ankle and sole to a new place, the knee bending the way it bent. */
		static void LayLeg(FPose& P, int Side, const FX& Goal)
		{
			const int A = Of(Thigh, Side), B = Of(Calf, Side), C = Of(Foot, Side), D = Of(Ball, Side);
			const FV H = P.B[A].T, K = P.B[B].T, F = P.B[C].T;
			const double L1 = (K-H).Size(), L2 = (F-K).Size();
			const FV Raw = Goal.T-H, Dir = Raw.Unit({0.,0.,-1.}), Old = (F-H).Unit({0.,0.,-1.});
			const double Far = std::clamp(Raw.Size(), std::abs(L1-L2)+1., (L1+L2)*.9985);
			// (On a straight leg the knee tells little: ahead, the way the thigh is turned.)
			const FV Ahead = (FV{0.,1.,.1}).Across(Dir).Unit();
			FV Bent = (K-H).Across(Old);
			// (A nearly straight one may even point back, by a hair: that is not the way it bends when the foot comes nearer.)
			if (const double Back = -Bent.Dot(Ahead); Back > 0. && Bent.Size() < 5.) { Bent += Ahead*Back; }
			const FV Bend = (FQ::Between(Old, Dir).Turn(Bent)+Ahead*std::max(0., 3.-Bent.Size())).Across(Dir).Unit(Ahead);
			const double Cos = std::clamp((L1*L1+Far*Far-L2*L2)/(2.*L1*Far), -1., 1.);
			const FV Knee = H+(Dir*Cos+Bend*std::sqrt(1.-Cos*Cos))*L1, Ankle = H+Dir*Far;
			const FX Toe = P.B[C].To(P.B[D]);
			P.B[A].R = (FQ::Between(K-H, Knee-H)*P.B[A].R).Unit();
			P.B[B] = {(FQ::Between(F-K, Ankle-Knee)*P.B[B].R).Unit(), Knee};
			P.B[C] = {Goal.R, Ankle};
			P.B[D] = P.B[C]*Toe;
		}

	private:
		struct FLeg { FX Raw, Shown, Goal; FV Off, Turn, Went; double Age = 1., Long = .2, High = 0., Pace = 0.; };
		FLeg Leg[2];
		FX Stood;
		FV Drop;
		double Since = 9.;
	};
}
