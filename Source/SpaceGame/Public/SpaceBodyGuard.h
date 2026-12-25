#pragma once

#include "SpaceBodyBlend.h"
#include "SpaceBodyJoints.h"
#include "SpaceBodyRest.h"

// The last guard behind everything that puts a limb somewhere, on their feet and on the ground alike. What was shown last is known here and nowhere
// else, so every change of what draws somebody (another clip, a solve that comes on, a fall, getting up) goes through this one place. Where a joint
// would turn faster than people's do, the limb it belongs to carries on as it was moving and comes over into the new motion within .15 to .25 s
// (dead blending, SpaceBodyBlend.h), and never faster than a joint gets. Whoever stays below that is not touched, to the bit.
// What is fast on purpose says so (Rush): thrown, hit off their feet, dying. Then the limits are those of captured falls and blows.
// No engine types: Tests/Characters/LimbGuard.cpp, and Tools/qa/body plays it on what a run recorded.
namespace SpaceBody
{
	class FGuard
	{
	public:
		enum EGroup { Trunk, Skull, LegL, LegR, ArmR, ArmL, Groups }; // (in this order: the left arm goes to where the weapon in the right hand is by now)
		struct FSay
		{
			double Dt = 0., Rush = 0., Speed = 0.; // Rush: 0 to 1, how much what comes now is fast on purpose
			double Link = 0.;                      // how much the left hand is on what the right one holds
			FV Up = {0., 0., 1.}; double Floor = 0.; // the ground they stand or lie on, in their own space
			bool bFloor = true;                    // (and whether there is any)
			bool bLoose = false;                   // their weight has them: they are only looked at
			bool bLegsOnly = false;                // whoever is being played: the weapon goes with the mouse, and it hangs from the arms, the chest and the hips
		};
		/** Degrees a second, for the joints as the check has them (EJoint). Just over what SpaceBodyPace.h lets through: that has the first word, on their feet. */
		static double Most(const int J, const FSay& Say)
		{
			// (Calm: the limits of Tools/qa/body. Rushed: the fastest thousandth of captured falls, getting up and boxing; CMU 13, 14, 77, 85, 90, 104, 105, 128.)
			static constexpr double Calm[Joints] = {399., 898., 1098., 998., 748., 1098., 998., 599., 399.}, Rushed[Joints] = {600., 1340., 1500., 1500., 1230., 1170., 1500., 1040., 700.};
			// (The back as well: what the single joints of it are let through with adds up to a little over 400 in a sound sprint.)
			const double Quick = Ease(250., 400., Say.Speed), Runs = J >= JHip && J <= JAnkle ? 1.268*(1.+.45*Quick) : J == JBack ? 1.+.13*Quick : 1.;
			return std::max(Calm[J]*Runs, Calm[J]+(Rushed[J]-Calm[J])*Say.Rush);
		}
		static constexpr double Round = 690.; // the hips in the world

		int Times = 0;                       // how often it has stepped in
		int Began = -1; double Over = 0.;    // the joint it stepped in for in this frame (EJoint*2+side; -1 none), and how many times too fast that was
		double Longest = 0.;                 // s, the longest it ever held one limb back
		bool Busy() const { for (const bool B : bLate) { if (B) { return true; } } return false; }
		void Drop() { bHas = false; Ends(); }
		/** Another body in place of this one, with the same bones: from how the old one was last seen. */
		void From(const FPose& Old, const FX& Body) { for (int I = 0; I < Count; ++I) { Joint[I].Set(Own1(Old, Body, I)); } Kept(Old, {}); Ends(); bHas = true; }

		/** Body: where the space of the pose lies in the world. True if anything was held back. */
		bool Solve(FPose& P, const FX& Body, const FSay& Say)
		{
			Began = -1; Over = 0.;
			const double Dt = Say.Dt; const FPose Own = P;
			FQ Q[Count]; for (int I = 0; I < Count; ++I) { Q[I] = Own1(Own, Body, I); }
			if (!bHas || Dt <= 0. || Dt > .3 || Say.bLoose)
			{
				// (Their weight moves them as fast as it does: how fast is kept, to go on from.)
				if (bHas && Say.bLoose && Dt > 0. && Dt <= .3) { for (int I = 0; I < Count; ++I) { Joint[I].Spin = (Q[I]*Joint[I].Last.Inv()).Vec()*(1./Dt); Joint[I].Last = Q[I]; } }
				else { for (int I = 0; I < Count; ++I) { Joint[I].Set(Q[I]); } }
				Ends(); bHas = true; Kept(Own, Say); return false;
			}
			bool bAny = false;
			const auto Lays = [&](const int I) { P.B[I] = P.B[Above(I)]*FX{Q[I], Own.B[Above(I)].To(Own.B[I]).T}; };
			// The hips first: all hangs from them.
			if (Say.bLegsOnly) { Joint[Pelvis].Set(Q[Pelvis]); bTurns = false; }
			else
			{
				const FV By = (Q[Pelvis]*Joint[Pelvis].Last.Inv()).Vec(); const double A = By.Size(), Can = Round*(1.+.65*Say.Rush)*Dt/57.29578;
				if (A > Can) { Q[Pelvis] = (FQ::Of(By*(Can/A))*Joint[Pelvis].Last).Unit(); P.B[Pelvis].R = (Body.R.Inv()*Q[Pelvis]).Unit(); bAny = true; Times += !bTurns; Over = A/Can; }
				bTurns = A > Can; Joint[Pelvis].Go(Q[Pelvis], 1., Dt);
			}
			for (int G = 0; G < Groups; ++G)
			{
				int Has[5], N = 0; const int S = G == LegR || G == ArmR;
				if (G == Trunk) { for (int I = Spine1; I <= Spine5; ++I) { Has[N++] = I; } }
				else if (G == Skull) { for (int I = Neck1; I <= Head; ++I) { Has[N++] = I; } }
				else if (G <= LegR) { for (const int B : {Thigh, Calf, Foot}) { Has[N++] = Of(B, S); } }
				else { for (const int B : {Collar, Upper, Lower, Hand}) { Has[N++] = Of(B, S); } }
				if (Say.bLegsOnly && G != LegL && G != LegR) { for (int I = 0; I < N; ++I) { Joint[Has[I]].Set(Q[Has[I]]); } bLate[G] = false; Age[G] = 9.; continue; }
				// Where the weapon has come to is where the left hand is meant to be.
				const bool bFollows = G == ArmL && Say.Link > .01 && (bLate[ArmR] || bLate[ArmL]);
				if (bFollows)
				{
					for (int I = 0; I < N; ++I) { Lays(Has[I]); }
					const FX Is = P.B[Of(Hand, 0)], Due = P.B[Of(Hand, 1)]*Own.B[Of(Hand, 1)].To(Own.B[Of(Hand, 0)]);
					ReachTo(P, 0, {Mix(Is.R, Due.R, Say.Link), Mix(Is.T, Due.T, Say.Link)});
					for (int I = 0; I < N; ++I) { Q[Has[I]] = (P.B[Above(Has[I])].R.Inv()*P.B[Has[I]].R).Unit(); }
				}
				int Which = -1; const double Fast = Fastest(Q, G, S, Say, Which);
				if (Fast > 1. && Fast > Over) { Over = Fast; Began = Which*2+S; }
				if (Fast > 1. && !bLate[G])
				{
					double Gap = 0.; for (int I = 0; I < N; ++I) { Gap = std::max(Gap, (Q[Has[I]]*Joint[Has[I]].Last.Inv()).Vec().Size()); Joint[Has[I]].Begin(); }
					Length[G] = .15+.1*std::min(1., Gap/1.4); Age[G] = 0.; bLate[G] = true; ++Times;
				}
				if (!bLate[G]) { for (int I = 0; I < N; ++I) { Joint[Has[I]].Go(Q[Has[I]], 1., Dt); } bAny |= bFollows; continue; }
				// (On the weapon it goes with that, which comes over smoothly by itself: joint by joint on its own way it let go of it by a hand's breadth.)
				if (bFollows && Say.Link > .5) { Age[G] = std::max(Age[G], Length[G]); }
				bAny = true; Age[G] += Dt; Longest = std::max(Longest, Age[G]);
				FQ Then[5], Goes[Count]; for (int I = 0; I < N; ++I) { Then[I] = Joint[Has[I]].Last; Goes[Has[I]] = Joint[Has[I]].Go(Q[Has[I]], Ease(std::min(1., Age[G]/Length[G])), Dt); Joint[Has[I]].Last = Then[I]; }
				// And no faster than a joint gets, whatever the new motion has done meanwhile.
				Holds(Goes, Has, N, G, S, Say);
				double Left = 0.;
				for (int I = 0; I < N; ++I) { const int B = Has[I]; Left = std::max(Left, (Q[B]*Goes[B].Inv()).Vec().Size()); Q[B] = Goes[B]; Lays(B); }
				if (G <= LegR && Say.bFloor)
				{
					// (Each joint on its own way swings a boot through the ground: no lower than it was, or is to be.)
					const int F = Of(Foot, S), Toe = Of(Ball, S); Lays(Toe); const auto High = [&](const FV& T) { return T.Dot(Say.Up)-Say.Floor; };
					const double Dips = std::max(std::min(High(Own.B[F].T), Low[S][0])-High(P.B[F].T), std::min(High(Own.B[Toe].T), Low[S][1])-High(P.B[Toe].T))-1.5;
					if (Dips > .3)
					{
						FFeet::LayLeg(P, S, {P.B[F].R, P.B[F].T+Say.Up*Dips}); for (int I = 0; I < N; ++I) { const int B = Has[I]; Goes[B] = (P.B[Above(B)].R.Inv()*P.B[B].R).Unit(); }
						Holds(Goes, Has, N, G, S, Say); for (int I = 0; I < N; ++I) { Q[Has[I]] = Goes[Has[I]]; }
					}
				}
				for (int I = 0; I < N; ++I) { const int B = Has[I]; Joint[B].Spin = (Q[B]*Then[I].Inv()).Vec()*(1./Dt); Joint[B].Last = Q[B]; }
				if (Age[G] >= Length[G] && Left < .01) { bLate[G] = false; }
			}
			if (bAny)
			{
				// (Fingers and toes go along as they are.)
				for (int I = 1; I < Count; ++I) { if (const int B = I < SideL ? 0 : (I-SideL)%PerSide; (B > Hand && B < Thigh) || B == Ball) { Q[I] = Own1(Own, Body, I); } Lays(I); }
			}
			Kept(P, Say);
			return bAny;
		}

	private:
		FCarriedTurn Joint[Count];
		double Age[Groups] = {9., 9., 9., 9., 9., 9.}, Length[Groups] = {}, Low[2][2] = {};
		bool bLate[Groups] = {}, bHas = false, bTurns = false;

		void Ends() { bTurns = false; for (int G = 0; G < Groups; ++G) { bLate[G] = false; Age[G] = 9.; } }
		static FQ Own1(const FPose& Own, const FX& Body, int I) { return I == Pelvis ? (Body.R*Own.B[I].R).Unit() : (Own.B[Above(I)].R.Inv()*Own.B[I].R).Unit(); }
		void Kept(const FPose& P, const FSay& Say) { for (int S = 0; S < 2; ++S) { Low[S][0] = P.B[Of(Foot, S)].T.Dot(Say.Up)-Say.Floor; Low[S][1] = P.B[Of(Ball, S)].T.Dot(Say.Up)-Say.Floor; } }
		static double Turn(const FQ& A, const FQ& B) { return (A.Inv()*B).Unit().Vec().Size()*57.29578; }

		/** How many times too fast the fastest joint of a limb would be. */
		double Fastest(const FQ* Q, int G, int S, const FSay& Say, int& Which) const
		{
			double Worst = 0.; const auto Is = [&](int J, double Deg) { const double By = Deg/(Most(J, Say)*Say.Dt); if (By > Worst) { Worst = By; Which = J; } };
			if (G == Trunk || G == Skull)
			{
				FQ A, B; for (int I = G == Trunk ? Spine1 : Neck1; I <= (G == Trunk ? Spine5 : Head); ++I) { A = A*Joint[I].Last; B = B*Q[I]; }
				Is(G == Trunk ? JBack : JNeck, Turn(A.Unit(), B.Unit()));
			}
			else if (G <= LegR) { Is(JHip, Turn(Joint[Of(Thigh, S)].Last, Q[Of(Thigh, S)])); Is(JKnee, Turn(Joint[Of(Calf, S)].Last, Q[Of(Calf, S)])); Is(JAnkle, Turn(Joint[Of(Foot, S)].Last, Q[Of(Foot, S)])); }
			else
			{
				const int C = Of(Collar, S), U = Of(Upper, S), L = Of(Lower, S), H = Of(Hand, S);
				Is(JCollar, Turn(Joint[C].Last, Q[C])); Is(JShoulder, Turn((Joint[C].Last*Joint[U].Last).Unit(), (Q[C]*Q[U]).Unit())); Is(JElbow, Turn(Joint[L].Last, Q[L])); Is(JWrist, Turn(Joint[H].Last, Q[H]));
			}
			return Worst;
		}
		/** Goes: brought back until none of them is too fast. */
		void Holds(FQ* Goes, const int* Has, int N, int G, int S, const FSay& Say) const
		{
			const auto Part = [](const FQ& From, const FQ& To, double T) { return (From*FQ::Of((From.Inv()*To).Unit().Vec()*T)).Unit(); };
			if (G == Trunk || G == Skull)
			{
				FQ Want[5]; for (int I = 0; I < N; ++I) { Want[I] = Goes[Has[I]]; }
				double T = 1.; int Which = 0;
				for (int Pass = 0; Pass < 6; ++Pass) { const double By = Fastest(Goes, G, S, Say, Which); if (By <= 1.) { return; } T *= .995/By; for (int I = 0; I < N; ++I) { Goes[Has[I]] = Part(Joint[Has[I]].Last, Want[I], T); } }
				return;
			}
			const auto Clamp = [&](int I, int J) { const double A = Turn(Joint[I].Last, Goes[I]), Can = Most(J, Say)*Say.Dt; if (A > Can) { Goes[I] = Part(Joint[I].Last, Goes[I], Can/A); } };
			if (G <= LegR) { Clamp(Has[0], JHip); Clamp(Has[1], JKnee); Clamp(Has[2], JAnkle); return; }
			Clamp(Has[0], JCollar);
			// (The shoulder as it stands to the chest, whatever share the collarbone has in it.)
			const FQ Was = (Joint[Has[0]].Last*Joint[Has[1]].Last).Unit(); FQ To = (Goes[Has[0]]*Goes[Has[1]]).Unit();
			if (const double A = Turn(Was, To), Can = Most(JShoulder, Say)*Say.Dt; A > Can) { To = Part(Was, To, Can/A); Goes[Has[1]] = (Goes[Has[0]].Inv()*To).Unit(); }
			Clamp(Has[2], JElbow); Clamp(Has[3], JWrist);
		}
	};
}
