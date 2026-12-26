#pragma once

#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"
#include "SpaceBodyHold.h"

// Standing at ease. The one idle clip has everybody's weight in the middle between the feet; people stand on one leg and rest the other:
// the hips go over the foot that carries, that side of the pelvis is the higher one, the free knee gives, the shoulders tilt the other
// way and the head stays level. Every so often they change legs, and in between they are still. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	/** The hand to a new place, the elbow where it was as nearly as it fits. */
	inline void ReachTo(FPose& P, int S, const FX& To)
	{
		const FV A = P.B[Of(Upper, S)].T, E = P.B[Of(Lower, S)].T, W = P.B[Of(Hand, S)].T;
		const double Lu = (E-A).Size(), Lf = (W-E).Size(), D = std::clamp((To.T-A).Size(), std::abs(Lu-Lf)+1., (Lu+Lf)*.9995);
		const FV Dir = (To.T-A).Unit(), Wrist = A+Dir*D;
		const double C = std::clamp((Lu*Lu+D*D-Lf*Lf)/(2.*D), -Lu, Lu);
		LayArm(P, S, A+Dir*C+(E-A).Across(Dir).Unit((FV{0., -1., -.3}).Across(Dir).Unit())*std::sqrt(std::max(0., Lu*Lu-C*C)), Wrist, To.R.Unit());
	}

	/** A hand that is still on its way to where it will rest holds nothing yet: it may be led round a knee. Is: as joined to the motion before; Raw: as it came. */
	inline void OnTheWay(FInput& In, const FPose& Is, const FPose& Raw)
	{
		if (In.Armed > .5f || In.Link > .1f) { return; }
		for (int S = 0; S < 2; ++S)
		{
			const FX& A = Is.B[Of(Hand, S)]; const FX& B = Raw.B[Of(Hand, S)];
			In.Hold[S] *= float(1.-Ease(4., 14., (A.T-B.T).Size()));
		}
	}

	/** After whatever has moved the trunk or the hips: a hand that is somewhere for a reason is still there. (Was: the pose before all that.) */
	struct FKept { double At[2] = {0., 0.}; };
	inline void KeepHands(FPose& P, const FPose& Was, const FInput& In, FKept& Kept)
	{
		if (In.bDead || In.bOther) { return; }
		for (int S = 0; S < 2; ++S)
		{
			// (And with it the other one, where one thing is in both.)
			// (Taken up over a moment: a hand that is told to hold from one frame to the next does not jump to where it should have been.)
			double& Holds = Kept.At[S];
			const double Wants = Mix(In.Hold[S], std::max(In.Hold[0], In.Hold[1]), std::min(1., 2.5*In.Link)), Step = 8.*In.Dt;
			Holds += std::clamp(Wants-Holds, -Step, Step);
			const FX& Is = P.B[Of(Hand, S)]; const FX& Due = Was.B[Of(Hand, S)];
			const FV Turn = (Due.R*Is.R.Inv()).Unit().Vec();
			if (Holds < .01 || ((Is.T-Due.T).Size() < .01 && Turn.Size() < .0005)) { continue; }
			ReachTo(P, S, {FQ::Of(Turn*Holds)*Is.R, Mix(Is.T, Due.T, Holds)});
		}
	}

	class FRest
	{
	public:
		bool bFresh = true;
		double Own = 0.; // -1 to 1, somebody's own for good
		bool bPriorTall = false;
		double Yields = 0.; // to a captured fidget that shifts the weight itself, 0 to 1
		double Load = 0.; // (for the log: -1 all on the right foot, 1 all on the left)
		// People who wait: more weight on the one leg, hip and trunk turned off the line of the feet. The people who were recorded waiting stood square, as one does
		// between two takes. Whose recording shifts its weight, Led: the leg goes by that, and by the clock only where it never does.
		bool bAtEase = false, bLed = false;

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			if (bFresh || In.bDead || In.bOther || In.bAir || Dt <= 0. || Dt > .3) { *this = Kept(); bFresh = false; return; }
			const FV L = P.B[Of(Foot, 0)].T, R = P.B[Of(Foot, 1)].T, Apart{L.X-R.X, L.Y-R.Y, 0.};
			const double Wide = Apart.Size();
			// (Nothing for a fighter, for one on the way somewhere, or for feet set too close or too far for it.)
			const bool bStands = In.Speed < 6.f && !In.bWalking && In.Seated < .02f && In.Kneel < .02f && In.Cover < .05f && In.Aim < .05f && In.Reload < 0.f && !In.bOwnEyes
				&& L.X-R.X > 7. && Wide < 52. && std::abs(L.Z-R.Z) < 9.;
			Still = bStands ? Still+Dt : 0.;
			if (bStands) { Between = Between.Size() > 1. ? Mix(Between, Apart, 1.-std::exp(-Dt*8.)) : Apart; } // (setting off, by the stance they leave and not by the stride)
			const double Wish = Still > .5 ? (1.-.9*std::max(In.Hold[0], In.Hold[1]))*(1.-Yields) : 0.; // (at a job they stand the way the job wants)
			Share.Go(Wish, Wish < Share.At ? (Still > .5 ? 3.5 : 7.) : 2.2, Dt);
			if (Still <= 0. && Share.At < .004 && Up.At < .02) { Side = 0; Over.At = Over.Speed = 0.; Between = {}; return; }
			if (Still > 0.)
			{
				const FV Mid = (L+R)*.5, Hip = P.B[Pelvis].T-Mid;
				// They come to rest on the foot they stopped over.
				if (Side == 0) { Side = Hip.Dot(Between) >= 0. ? 1 : -1; Next = Wait(); }
				if (bAtEase && bLed)
				{
					Leans += (std::clamp(Hip.Dot(Between)/std::max(Between.Dot(Between), 25.), -.5, .5)-Leans)*(1.-std::exp(-1.6*Dt));
					if (Side*Leans < -.07 && Since > 4.) { Side = -Side; Next = 1.5*Wait(); Since = 0.; }
					Since += Dt;
				}
				if ((Next -= Dt) <= 0.) { Side = -Side; Next = Wait(); Since = 0.; }
			}
			Ease1 += ((bAtEase ? 1. : 0.)-Ease1)*(1.-std::exp(-2.*Dt));
			Over.Go(Side*(.62+.10*Ease1+.13*Roll(3)), 2.9+.5*Own-.5*Ease1, Dt);
			Load = Over.At*Share.At;
			if (std::abs(Load) < .004 && Share.At < .01 && Up.At < .02 && Still <= .5) { return; }

			const FX Feet[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			const double Had[2] = {(Feet[0].T-P.B[Of(Thigh, 0)].T).Size(), (Feet[1].T-P.B[Of(Thigh, 1)].T).Size()};
			const double Moving = std::clamp(1.-std::abs(Over.At)/.6, 0., 1.)*Share.At;
			// (From where the pose has them between the feet: what a clip and the older small shifts do every few seconds is mostly taken up, or
			// they would rock on the one leg they stand on.)
			const double Is = std::clamp((P.B[Pelvis].T-(L+R)*.5).Dot(Between)/std::max(Between.Dot(Between), 25.), -.5, .5);
			FV Shift = (Between*(.5*Load-.8*Is*Share.At)).Capped(9.+3.*Ease1);
			Shift.Z = -.35*std::abs(Load)-.9*Moving; // (through the middle on softer knees)
			// (At ease the hips turn as well, some people more and some less, and part of it stays in the shoulders.)
			const double Much = 1.+.35*Roll(21), Round = -Load*Mix(.055, .13+.07*Roll(22), Ease1);
			const FV Tilt{0., -Load*Mix(.095, .125*Much, Ease1), Round}; // the side that carries up, the free one a little forward
			for (FX& B : P.B) { B.T += Shift; }
			const FQ Turn = FQ::Of(Tilt); const FV O = P.B[Pelvis].T;
			for (FX& B : P.B) { B = {(Turn*B.R).Unit(), O+Turn.Turn(B.T-O)}; }
			// The back brings the shoulders round again and a little beyond; neck and head give that back.
			static const double Bow[4] = {.42, .40, .34, .26};
			for (int I = 0; I < 4; ++I) { TurnFrom(P, Spine1+I, FQ::Of(FV{0., -Tilt.Y*Bow[I], -Tilt.Z*Bow[I]*Mix(.62, .30+.28*Roll(23), Ease1)})); }
			TurnFrom(P, Neck1, FQ::Of({0., Tilt.Y*.20, 0.})); TurnFrom(P, Head, FQ::Of({0., Tilt.Y*.14, 0.}));
			if (Ease1 > .001) { double Left = Tilt.Z*Ease1; for (int I = 0; I < 4; ++I) { Left -= Tilt.Z*Bow[I]*Mix(.62, .30+.28*Roll(23), Ease1)*Ease1; } TurnFrom(P, Neck1, FQ::Of({0., 0., -.4*Left})); TurnFrom(P, Head, FQ::Of({0., 0., -.5*Left})); }
			// Both feet stay where they are (a stride keeps the reach it had); where a leg would come out too short the hips come down.
			double Short = 0.;
			for (int S = 0; S < 2; ++S)
			{
				const FV H = P.B[Of(Thigh, S)].T, D = Feet[S].T-H;
				const double Long = std::max(Had[S], .9965*((P.B[Of(Calf, S)].T-H).Size()+(P.B[Of(Foot, S)].T-P.B[Of(Calf, S)].T).Size())), Flat = std::hypot(D.X, D.Y);
				if (Flat < Long) { Short = std::max(Short, -D.Z-std::sqrt(Long*Long-Flat*Flat)); }
			}
			if (Short > 0.) { for (FX& B : P.B) { B.T.Z -= std::min(Short, 5.); } }
			// Whoever has come to rest stands up: the hips rise until the leg that carries is nearly straight. (Where feet are laid on the ground
			// the hips keep a hand's breadth of reach in store, more on uneven ground, and people stood about for good with both knees bent.)
			double Room = 9., Knee = 0.;
			for (int S = 0; S < 2; ++S)
			{
				const FV H = P.B[Of(Thigh, S)].T, D = Feet[S].T-H, K = P.B[Of(Calf, S)].T;
				const double Long = std::cos((3.5+1.*Own)/57.29578)*((K-H).Size()+(P.B[Of(Foot, S)].T-K).Size()), Flat = std::hypot(D.X, D.Y);
				Room = std::min(Room, Flat < Long ? D.Z+std::sqrt(Long*Long-Flat*Flat) : 0.);
				Knee = std::max(Knee, 57.29578*std::acos(std::clamp((K-H).Unit().Dot((P.B[Of(Foot, S)].T-K).Unit()), -1., 1.)));
			}
			// (Not somebody who is on their way down to a seat or crouches.)
			const double Rise = std::clamp(Room, 0., 6.)*(Still > .5 && !bPriorTall ? 1.-Ease(48., 62., Knee) : 0.);
			Up.Go(Rise, Rise < Up.At ? 7. : 2.6, Dt);
			if (const double Now = std::clamp(Up.At, 0., std::max(0., Room)); Now > 0.) { for (FX& B : P.B) { B.T.Z += Now; } }
			for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Feet[S]); }
		}

	private:
		struct FOne { double At = 0., Speed = 0.; void Go(double Goal, double Rate, double Dt) { const double E = std::exp(-Rate*Dt), Off = At-Goal, C = Speed+Off*Rate; At = Goal+(Off+C*Dt)*E; Speed = (Speed-C*Rate*Dt)*E; } };
		FOne Share, Over, Up;
		double Ease1 = 0., Leans = 0., Since = 0.;
		int Side = 0; unsigned Times = 0;
		double Next = 0., Still = 0.;
		FV Between;

		FRest Kept() const { FRest New; New.Own = Own; New.Times = Times; New.bPriorTall = bPriorTall; New.Yields = Yields; New.bAtEase = bAtEase; New.bLed = bLed; New.Ease1 = bAtEase; return New; }
		double Roll(unsigned Salt) const { const unsigned H = (unsigned(std::int64_t((Own+2.)*1.e6))+Salt*7919u+Times*104729u)*2654435761u; return (H>>16)/32767.5-1.; }
		/** Restless people every seven seconds or so, calm ones after half a minute; never on the beat. */
		double Wait() { ++Times; return (16.+7.*Own)*(1.+.45*Roll(1)); }
	};
}
