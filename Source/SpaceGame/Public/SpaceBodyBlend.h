#pragma once

#include <vector>

#include "SpaceBodyRest.h"
#include "SpaceBodyPlant.h"

// From one motion into another: "dead blending" (Daniel Holden, 2023). At a change the old motion is not kept as an offset to the new
// one but carried on by itself, from its last pose at its last speed, slowing down; and the new one fades in over it. What is shown lies
// between the two, always, so a knee does not go through and an elbow that lands on the far side does not swing round the head.
// No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	constexpr double CarryHalf = .055; // s: in this time what is carried on loses half its speed

	/** One joint, by its turn against the bone above it. */
	struct FCarriedTurn
	{
		FQ Last, From, Raw; FV Spin, Carry, Way, RawSpin; // (turns as vectors, rad and rad/s)

		void Set(const FQ& Q) { Last = From = Raw = Q; Spin = Carry = Way = RawSpin = {}; }
		/** How far what comes in is from where it was going, rad. */
		double Jump(const FQ& In, double Dt) const { return ((In*Raw.Inv()).Vec()-RawSpin*Dt).Size(); }
		/** (The jump itself is not how it was moving.) */
		void Heard(const FQ& In, double Dt, bool bJumped) { RawSpin = bJumped ? FV{} : (In*Raw.Inv()).Vec()*(1./Dt); Raw = In; }
		void Begin() { From = Last; Carry = Spin.Capped(9.); Way = {}; }
		/** Share: how much of the new motion is shown by now. */
		FQ Go(const FQ& In, double Share, double Dt)
		{
			FQ Out = In;
			if (Share < 1.)
			{
				const double Kept = std::exp(-.6931*Dt/CarryHalf);
				From = (FQ::Of(Carry*((1.-Kept)*CarryHalf/.6931))*From).Unit(); Carry = Carry*Kept;
				FV D = (In*From.Inv()).Vec();
				// (Half way round and further it stays on the side it set out on.)
				if (const double Far = D.Size(); Far > 1.6 && D.Dot(Way) < 0.) { D = D*(1.-6.283185/Far); }
				Way = D;
				Out = (FQ::Of(D*Share)*From).Unit();
			}
			Spin = (Out*Last.Inv()).Vec()*(1./Dt); Last = Out;
			return Out;
		}
	};

	/** The same for the place of the hips, cm. */
	struct FCarriedPlace
	{
		FV Last, From, Raw, Speed, Carry, RawSpeed;
		void Set(const FV& V) { Last = From = Raw = V; Speed = Carry = RawSpeed = {}; }
		double Jump(const FV& In, double Dt) const { return (In-Raw-RawSpeed*Dt).Size(); }
		void Heard(const FV& In, double Dt, bool bJumped) { RawSpeed = bJumped ? FV{} : (In-Raw)*(1./Dt); Raw = In; }
		void Begin() { From = Last; Carry = Speed.Capped(120.); }
		FV Go(const FV& In, double Share, double Dt)
		{
			FV Out = In;
			if (Share < 1.)
			{
				const double Kept = std::exp(-.6931*Dt/CarryHalf);
				From += Carry*((1.-Kept)*CarryHalf/.6931); Carry = Carry*Kept;
				Out = Mix(From, In, Share);
			}
			Speed = (Out-Last)*(1./Dt); Last = Out;
			return Out;
		}
	};

	/** A whole body. */
	class FBlend
	{
	public:
		double Length = .26;    // s from the change until only the new motion is left
		double Slack = .15;      // rad a joint may be off its course in a frame before it counts as a jump
		int Least = 3;          // that many joints together are another motion; one alone is if it is off by Alone
		double Alone = .25, Still = .3, HipSlack = 3.;
		double Lively = 1.;     // runners throw their arms and legs about: so many times the slack
		int Begun = 0;
		bool bEndless = false;  // (-PriorJoinAgain)

		void Drop() { Joint.clear(); }
		bool Has() const { return !Joint.empty(); }
		bool Blends() const { return Age < Length; }
		double Shown() const { return Ease(Age/Length); }

		/** Mine: the joints whose jumps count, and how many times the slack they have. Q: the turns of the joints, Hip: the place of the hips; both are changed. Told: a change was announced. */
		void Go(FQ* Q, const std::uint8_t* Mine, int N, FV& Hip, bool bTold, double Dt)
		{
			if (int(Joint.size()) != N || Dt > .3)
			{
				Joint.resize(N); for (int I = 0; I < N; ++I) { Joint[I].Set(Q[I]); }
				Hips.Set(Hip); Age = 10.; Again = 0.; Row = 0; return;
			}
			if (Dt <= 0.) { for (int I = 0; I < N; ++I) { Q[I] = Joint[I].Last; } Hip = Hips.Last; return; }
			int Jumps = 0; bool bAlone = false, bStill = false;
			// (Who is only posed now and then moves further from one look to the next.)
			// (Nor is every quick moment of what has just begun the next one. Somebody hit, or stepping hard, moves on fast: a join begun anew in every
			// frame showed none of it, and left a foot 40 cm from where it had long been put down.)
			Again = std::max(0., Again-3.*Dt); const double Used = bEndless ? 0. : Again;
			const double Wide = std::max(1., Dt*30.)*Lively*(Age < Length ? 1.7+.6*Used : 1.);
			for (int I = 0; I < N; ++I)
			{
				if (!Mine[I]) { continue; } // (fingers and toes go along and have no say)
				const double J = Joint[I].Jump(Q[I], Dt); const double M = Wide*Mine[I]; Jumps += J > Slack*M; bAlone |= J > Alone*M;
				bStill |= J > Still*std::max(1., Dt*30.)*Lively*(1.+.6*Used);
			}
			const bool bHips = Hips.Jump(Hip, Dt) > HipSlack*Wide;
			// The frame after a jump is only measured: against the speed from before it, it would be the next one.
			const bool bNow = bTold || (bJust ? bStill && (bEndless || Row < 2) : Jumps >= Least || bAlone || bHips); // (some changes take two frames)
			Row = bNow ? Row+1 : 0; Again += bNow ? 1. : 0.;
			for (int I = 0; I < N; ++I) { Joint[I].Heard(Q[I], Dt, bNow); }
			Hips.Heard(Hip, Dt, bNow);
			if (bNow) { for (int I = 0; I < N; ++I) { Joint[I].Begin(); } Hips.Begin(); Age = 0.; ++Begun; }
			bJust = bNow;
			Age += Dt;
			const double Share = Ease(Age/Length);
			for (int I = 0; I < N; ++I) { Q[I] = Joint[I].Go(Q[I], Share, Dt); }
			Hip = Hips.Go(Hip, Share, Dt);
		}

	private:
		std::vector<FCarriedTurn> Joint;
		FCarriedPlace Hips;
		double Age = 10., Again = 0.; // (joins of late)
		int Row = 0;
		bool bJust = false;
	};

	inline double PinLow = 60., PinHigh = 200., PinRate = 12., PinJoin = .5;
	/** The same on somebody's whole body, with what the hands and feet are for. */
	class FCarryOn
	{
	public:
		bool bFresh = true;
		FBlend Whole;
		FPlant Plant; bool bPlants = true;
		double Gives = 5., Draws = 26., Eases = .94;
		bool bKneesThrough = false; // (-PriorKneeFloor)
		bool bKicks = false; // a shot is going through the arms now: quick on purpose, and shown whole
		bool bTold = false;  // another clip or another way of holding a weapon from this frame on: taken over smoothly even where it is too small to notice by itself
		bool bBegan = false; // in this frame (the feet want to know)

		/** A body put in place of another one with the same bones: it begins as the other stood, and comes from there into what it does itself.
		 * Turns: how the bones of the other were turned in its own space; Has: which of them it had. Stands: on its feet, and so on the lower of them:
		 * hung from the hips of the new one it had a boot some centimetres in the floor, and out of there an all but straight knee bent by 45 degrees at once. */
		static FPose As(const FPose& New, const FQ* Turns, const bool* Has, bool bStands = false)
		{
			FPose Out = New;
			if (Has[Pelvis]) { Out.B[Pelvis].R = Turns[Pelvis]; }
			for (int I = 1; I < Count; ++I)
			{
				const int Up = Above(I); const FX Own = New.B[Up].To(New.B[I]);
				Out.B[I] = Out.B[Up]*FX{Has[I] && Has[Up] ? (Turns[Up].Inv()*Turns[I]).Unit() : Own.R, Own.T};
			}
			if (bStands)
			{
				const double Up = std::clamp(std::min(New.B[Of(Ball, 0)].T.Z, New.B[Of(Ball, 1)].T.Z)-std::min(Out.B[Of(Ball, 0)].T.Z, Out.B[Of(Ball, 1)].T.Z), -12., 12.);
				for (FX& B : Out.B) { B.T.Z += Up; }
			}
			return Out;
		}
		void Takes(const FPose& Old, const FInput& In) { FPose P = Old; bFresh = true; bTold = false; Solve(P, In); bTold = Plant.bAgain = true; }

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			// (Down on a seat and up from it the body itself is moved as well: the acts see to that.)
			if ((In.Seated > .02f) != bSat) { bSat = !bSat; bFresh = true; }
			if (bFresh || In.bDead || In.bOther) { Whole.Drop(); bFresh = bBegan = false; if (In.bDead || In.bOther) { return; } }
			static const std::uint8_t* const Judges = [] { static std::uint8_t M[Count]; for (int I = 0; I < Count; ++I) { const int B = I < SideL ? 0 : (I-SideL)%PerSide; M[I] = B < Thumb1 ? 1 : B >= Thigh && B != Ball ? 2 : 0; } // (a knee straightens fast before every heel strike)
 return M; }();
			const FPose Raw = P;
			FQ Q[Count]; for (int I = 0; I < Count; ++I) { Q[I] = I == Pelvis ? P.B[I].R : (P.B[Above(I)].R.Inv()*P.B[I].R).Unit(); }
			FV Hip = P.B[Pelvis].T;
			const bool bHad = Whole.Has();
			const int Was = Whole.Begun;
			Whole.Lively = 1.+Ease(170., 380., In.Speed);
			// A weapon that comes up or goes down moves both arms on its own quick way, and on purpose: that is no jump, and the arms stay with it.
			const double Way = Dt > 0. ? (std::abs(In.Aim-WasAim)+std::abs(In.Link-WasLink)+std::abs(In.Armed-WasArmed))/Dt : 0.;
			WasAim = In.Aim; WasLink = In.Link; WasArmed = In.Armed;
			Raises += std::clamp((In.Armed > .5f && (Way > .4 || bKicks) ? 1. : 0.)-Raises, -5.*Dt, (bKicks ? 25. : 12.)*Dt);
			Whole.Lively *= 1.+2.*Raises;
			Whole.Go(Q, Judges, Count, Hip, bTold, Dt);
			// Hands that hold something in the world, and one thing in both hands: carried on as places, not as what the joints make of them.
			const FX Held = Raw.B[Of(Hand, 1)].To(Raw.B[Of(Hand, 0)]);
			const bool bNew = Whole.Begun != Was;
			FX Put[3] = {Raw.B[Of(Hand, 0)], Raw.B[Of(Hand, 1)], Held};
			for (int S = 0; S < 3; ++S)
			{
				if (!bHad || Dt <= 0. || Dt > .3) { Turn[S].Set(Put[S].R); Place[S].Set(Put[S].T); continue; }
				if (bNew) { Turn[S].Begin(); Place[S].Begin(); }
				Put[S] = {Turn[S].Go(Put[S].R, Whole.Shown(), Dt), Place[S].Go(Put[S].T, Whole.Shown(), Dt)};
			}
			// A foot somebody stands on is not drawn over the floor: what jumps there becomes a step (SpaceBodyFeet.h).
			const double Stand = In.Speed < 300.f && !In.bAir && In.Seated < .02f ? 1. : 0., Pace = 7.*Dt;
			Stands += std::clamp(Stand-Stands, -Pace, Pace);
			bBegan = bNew;
			// Only what is on the ground in the new motion is held to it: a foot that is in the air there comes over with the rest of the leg.
			const FX Body = FX{FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}, {In.World[0], In.World[1], In.World[2]}};
			for (int S = 0; S < 2; ++S)
			{
				const FV Is = Body.At(Raw.B[Of(Ball, S)].T);
				if (bHad && !bNew && Dt > 0. && Dt < .3) { const double Fast = (Is-Trod[S]).Size()/Dt; Pin[S] += std::clamp((1.-Ease(PinLow, PinHigh, Fast))-Pin[S], -PinRate*Dt, PinRate*Dt); }
				if (bNew) { Pin[S] *= PinJoin; }
				Trod[S] = Is;
			}
			// (A hand is taken to its place over a moment, and let go of so: a grip that is there from one frame to the next pulled the arm along.)
			const double Grips[3] = {In.Hold[0], In.Hold[1], In.Armed > .5f ? std::min(1.f, 2.5f*In.Link) : In.Link};
			for (int S = 0; S < 3; ++S) { Grip[S] += std::clamp(Grips[S]-Grip[S], -Pace, Pace); }
			if (bPlants) { if (!bHad) { Plant.bFresh = true; } Plant.Solve(P, Raw, In, bNew); }
			const bool bFeet = bPlants && Plant.bBusy;
			if (!Whole.Blends() && !bFeet && Pull.Size() < .05) { Pull = PullSpeed = {}; return; }
			if (Whole.Blends()) { P.B[Pelvis] = {Q[Pelvis], Hip}; }
			for (int I = 1; I < Count && Whole.Blends(); ++I)
			{
				const FX Own = Raw.B[Above(I)].To(Raw.B[I]);
				P.B[I] = P.B[Above(I)]*FX{Q[I], Own.T};
			}
			if (bPlants && Plant.bShifts) { for (FX& B : P.B) { B.T += Plant.Lean*Stands; } }
			// (Hips that are still elsewhere over a foot that is already down would pull the knee straight and let it snap back: they come as near as the leg needs.)
			const FV Meant = P.B[Pelvis].T;
			for (int Pass = 0; Pass < 2; ++Pass)
			{
				for (int S = 0; S < 2 && Stands > .001; ++S)
				{
					const auto Long = [S](const FPose& Of1) { return (Of1.B[Of(Foot, S)].T-Of1.B[Of(Thigh, S)].T).Size(); };
					const double All = (Raw.B[Of(Calf, S)].T-Raw.B[Of(Thigh, S)].T).Size()+(Raw.B[Of(Foot, S)].T-Raw.B[Of(Calf, S)].T).Size();
					const FV Way = (bPlants ? Mix(P.B[Of(Foot, S)].T, Plant.Goal[S].T, Stands) : Mix(P.B[Of(Foot, S)].T, Raw.B[Of(Foot, S)].T, Stands*Pin[S]))-P.B[Of(Thigh, S)].T;
					if (const double Over = Way.Size()-std::max(.97*All, Long(Raw)); Over > 0.) { const FV Move = Way.Unit()*Over; for (FX& B : P.B) { B.T += Move; } }
				}
			}
			// (Two feet far apart would draw them down between them: only so far, and then a foot gives way. And it takes a moment, both ways.)
			if (bPlants)
			{
				const FV Drawn = P.B[Pelvis].T-Meant, Goal = Drawn.Capped(Gives);
				const double E = std::exp(-Draws*std::clamp(Dt, 0., .1)); const FV C = PullSpeed+(Pull-Goal)*Draws;
				Pull = Goal+(Pull-Goal+C*Dt)*E; PullSpeed = (Pull-Goal)*-Draws+C*E;
				for (FX& B : P.B) { B.T += Pull-Drawn; }
			}
			for (int S = 0; S < 2; ++S)
			{
				if (Stands <= .001) { continue; }
				const FX& Is = P.B[Of(Foot, S)]; const FX& Due = bPlants ? Plant.Goal[S] : Raw.B[Of(Foot, S)]; const double Pins = bPlants ? 1. : Pin[S];
				FX Goal = {Mix(Is.R, Due.R, Stands*Pins), Mix(Is.T, Due.T, Stands*Pins)};
				if (bPlants)
				{
					// (Softly towards the full length of the leg: against its end the knee would snap straight and spring open. As far as the new motion has it, at least.)
					const FV Hip1 = P.B[Of(Thigh, S)].T, Way = Goal.T-Hip1;
					const double All = (Raw.B[Of(Calf, S)].T-Raw.B[Of(Thigh, S)].T).Size()+(Raw.B[Of(Foot, S)].T-Raw.B[Of(Calf, S)].T).Size();
					const double From = std::max(Eases*All, std::min((Raw.B[Of(Foot, S)].T-Raw.B[Of(Thigh, S)].T).Size(), .985*All)), Room = .992*All-From, Is1 = Way.Size();
					if (Is1 > From) { Goal.T = Hip1+Way*((From+Room*(1.-std::exp(-(Is1-From)/Room)))/Is1); }
				}
				FFeet::LayLeg(P, S, Goal);
			}
			// (Half way between standing and kneeling the hips are low already and not yet back, and the knee went through the ground: they stay as high as it needs.)
			for (int Pass = 0; Pass < 4 && !bKneesThrough && Whole.Blends() && Stands > .001; ++Pass)
			{
				double Under = 0.;
				for (int S = 0; S < 2; ++S) { Under = std::max(Under, std::min(5.5, Raw.B[Of(Calf, S)].T.Z)-P.B[Of(Calf, S)].T.Z); }
				if (Under < .1) { break; }
				const FX Feet[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
				for (FX& B : P.B) { B.T.Z += Under*1.3; }
				for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Feet[S]); }
			}
			const double Link = Ease(Grip[2])*(1.-Ease(Raises));
			for (int S = 1; S >= 0; --S)
			{
				// (A weapon at the shoulder points where it is aimed, whatever goes on beneath it; its place may take the moment the rest takes.)
				if (const double A = std::max(Ease(Raises), S == 1 && In.Armed > .5f ? Ease(In.Aim) : 0.); A > .001) { const FX& Due = Raw.B[Of(Hand, S)]; Put[S] = {Mix(Put[S].R, Due.R, A), Mix(Put[S].T, Due.T, Ease(Raises))}; }
				if (const double H = std::max(Ease(Raises), Ease(Grip[S])); H > .001) { const FX Is = P.B[Of(Hand, S)]; ReachTo(P, S, {Mix(Is.R, Put[S].R, H), Mix(Is.T, Put[S].T, H)}); }
			}
			if (Link > .001) { const FX To = P.B[Of(Hand, 1)]*Put[2], Is = P.B[Of(Hand, 0)]; ReachTo(P, 0, {Mix(Is.R, To.R, Link), Mix(Is.T, To.T, Link)}); }
		}

	private:
		FCarriedTurn Turn[3]; FCarriedPlace Place[3];
		double Raises = 0.; float WasAim = 0.f, WasLink = 0.f, WasArmed = 0.f;
		FV Pull, PullSpeed; // (how far the hips have come after the feet)
		FV Trod[2]; double Pin[2] = {1., 1.}; // (a foot on the ground, and where)
		double Stands = 0., Grip[3] = {0., 0., 0.};
		bool bSat = false;
	};
}
