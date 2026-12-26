#pragma once

#include "SpaceBodyJoints.h"
#include "SpaceBodyHold.h"

/**
 * No joint turns faster than people's do. Where two things want the same arm by turns, an aim comes from behind, or a stance is swapped for
 * another, a pose leaps a quarter turn from one frame to the next; then the joint takes the few frames it needs and is there. A hand is off
 * its grip or a foot off its mark for as long, which nobody sees next to a limb that flickers.
 */
namespace SpaceBody
{
	struct FPace
	{
		bool bFresh = true, bArmsOnly = false, bFloor = true; // (bFloor: not with -PriorPaceFloor)
		bool bHandWay = true; // (not with -PriorHandWay)
		FQ Was[Count]; double Low[2][2] = {}; // how high ankle and ball were
		int Held = 0; // (frames in which something was held back: for the tests)

		/** Degrees a second; nothing for what is left alone (fingers, toes). */
		static double Most(int I)
		{
			static const double Trunk[SideL] = {0., 240., 240., 240., 240., 240., 280., 280., 290.}; // (and see Together)
			if (I < SideL) { return Trunk[I]; }
			switch ((I-SideL)%PerSide)
			{
			case Collar: return 330.; case Upper: return 760.; case Lower: return 940.; case Hand: return 860.;
			case Thigh: return 740.; case Calf: return 960.; case Foot: return 860.;
			default: return 0.;
			}
		}

		/** From how the body before this one was last seen: what is held at once (a load on the shoulder, a cup) leapt there in one frame. */
		void From(const FPose& Old)
		{
			for (int I = 1; I < Count; ++I) { Was[I] = Old.B[Above(I)].To(Old.B[I]).R; }
			for (int S = 0; S < 2; ++S) { Low[S][0] = Old.B[Of(Foot, S)].T.Z; Low[S][1] = Old.B[Of(Ball, S)].T.Z; }
			bFresh = false;
		}

		void Solve(FPose& P, const FInput& In)
		{
			const bool bNew = bFresh || In.Dt <= 0.f || In.Dt > .3f || In.bDead; bFresh = false;
			const double Runs = 1.+.45*Ease(250., 400., In.Speed); // (the heel of a run strikes faster than any foot of somebody who walks)
			FQ Then1[Count]; for (int I = 0; I < Count; ++I) { Then1[I] = Was[I]; }
			const FPose Raw = P; bool bAny = false, bOn[Count] = {};
			// The five joints of a back, and the two of a neck, share what they can do: in a run one of them alone turns fast, and the next one back.
			static constexpr double Together[2] = {375., 300.}, Shoulder = 840.; double Arm[2] = {1., 1.}; double Share[2] = {1., 1.};
			if (!bNew && !bArmsOnly)
			{
				FV Sum[2];
				for (int I = 1; I <= Neck2; ++I) { FV& All = Sum[I >= Neck1]; All = All+(Was[I].Inv()*Raw.B[I-1].To(Raw.B[I]).R).Unit().Vec(); }
				for (int K = 0; K < 2; ++K) { if (const double A = Sum[K].Size(), Can = Together[K]*In.Dt/57.29578; A > Can) { Share[K] = Can/A; } }
			}
			// So do collarbone and upper arm: each at its fastest, a sleeve went by in two frames.
			for (int S = 0; S < 2 && !bNew; ++S)
			{
				const int U = Of(Upper, S), C = Of(Collar, S);
				const FQ Then = (Was[C]*Was[U]).Unit(), Here = Raw.B[Above(C)].To(Raw.B[U]).R;
				if (const double A = (Then.Inv()*Here).Unit().Vec().Size(), Can = Shoulder*In.Dt/57.29578; A > Can) { Arm[S] = Can/A; }
			}
			bool bLate[2] = {false, false};
			for (int I = 1; I < Count; ++I)
			{
				FX Own = Raw.B[Above(I)].To(Raw.B[I]);
				const int J = I < SideL ? -1 : (I-SideL)%PerSide;
				if (bHandWay && !bNew && J >= Upper && J <= Hand)
				{
					const int S = (I-SideL)/PerSide; const double A = (Was[I].Inv()*Own.R).Unit().Vec().Size(); bLate[S] |= A > Most(I)*In.Dt/57.29578 || (J == Upper && Arm[S] < 1.);
					bOn[I] = bOn[Above(I)]; P.B[I] = bOn[I] ? P.B[Above(I)]*Own : Raw.B[I]; Was[I] = Own.R;
					continue;
				}
				// (Kept also when no time went by, as in the first look at anybody: or the next one begins with every bone at nought.)
				if (const double Fast = Most(I)*(I >= SideL && (I-SideL)%PerSide >= Thigh ? Runs : 1.); Fast > 0.)
				{
					const double Can = Fast*In.Dt/57.29578;
					if (!bNew && !(bArmsOnly && (I < SideL || (I-SideL)%PerSide >= Thigh)))
					{
						const FV By = (Was[I].Inv()*Own.R).Unit().Vec(); const double A = By.Size(), Part = std::min(I <= Neck2 ? Share[I >= Neck1] : (I-SideL)%PerSide <= Upper ? Arm[(I-SideL)/PerSide] : 1., A > Can ? Can/A : 1.);
						if (Part < 1.) { Own.R = (Was[I]*FQ::Of(By*Part)).Unit(); bOn[I] = bAny = true; }
					}
					Was[I] = Own.R;
				}
				// (Parents first; what hangs from nothing that was held stays as it is, to the bit.)
				if (bOn[I] |= bOn[Above(I)]; bOn[I]) { P.B[I] = P.B[Above(I)]*Own; }
			}
			for (int S = 1; S >= 0; --S) // (the left one last: it goes where the weapon in the right one is by now)
			{
				if (!bLate[S] && !(S == 0 && bLate[1] && In.Link > .5f)) { continue; }
				bAny = true; Arrive(P, Raw, Then1, S, Arm[S], In); for (int I = Of(Upper, S); I <= Of(Hand, S); ++I) { Was[I] = P.B[Above(I)].To(P.B[I]).R; }
			}
			Held += bAny;
			// Thigh, calf and foot each on their own shortest way: a leg that goes from the one knee to the other swung its foot through the ground, twenty
			// centimetres deep. It goes no lower than where it was or is to be, and the knee gives.
			for (int S = 0; S < 2; ++S)
			{
				const int F = Of(Foot, S), T = Of(Thigh, S), C = Of(Calf, S), B = Of(Ball, S);
				const double Dips = std::max(std::min(Raw.B[F].T.Z, Low[S][0])-P.B[F].T.Z, std::min(Raw.B[B].T.Z, Low[S][1])-P.B[B].T.Z)-2.; // (two of them nobody sees)
				if (bFloor && !bNew && bOn[F] && Dips > .3)
				{
					const FV Hip = P.B[T].T, Knee = P.B[C].T, Is = P.B[F].T; FV To = Is+FV{0., 0., Dips}; const double L1 = (Knee-Hip).Size(), L2 = (Is-Knee).Size();
					FV Way = To-Hip; const double Far = std::clamp(Way.Size(), std::abs(L1-L2)+1., L1+L2-.2); Way = Way.Unit({0., 0., -1.}); To = Hip+Way*Far;
					const FV Out = (Knee-Hip).Across(Way).Unit(P.B[T].R.Turn({0., 1., 0.})); const double Along = (L1*L1-L2*L2+Far*Far)/(2.*Far);
					const FV Bent = Hip+Way*Along+Out*std::sqrt(std::max(0., L1*L1-Along*Along));
					const FX Toe = P.B[F].To(P.B[B]); const FQ Foot_ = P.B[F].R;
					P.B[T].R = (FQ::Between(Knee-Hip, Bent-Hip)*P.B[T].R).Unit();
					const FQ Shin = (FQ::Between(Is-Knee, To-Bent)*P.B[C].R).Unit(); P.B[C] = {Shin, Bent}; P.B[F] = {Foot_, To};
					// (A quarter faster than else, for a frame or two; not more.)
					const FV Own[2] = {P.B[T].To(P.B[C]).T, P.B[C].To(P.B[F]).T};
					for (const int I : {T, C, F})
					{
						FQ R = P.B[Above(I)].To(P.B[I]).R; const FV By = (Then1[I].Inv()*R).Unit().Vec(); const double A = By.Size(), Can = 1.25*Most(I)*Runs*In.Dt/57.29578;
						if (A > Can) { R = (Then1[I]*FQ::Of(By*(Can/A))).Unit(); }
						const FX New = P.B[Above(I)]*FX{R, I == T ? P.B[Above(I)].To(P.B[T]).T : Own[I == F]}; Was[I] = R; if (I != F) { const FQ Next = P.B[I == T ? C : F].R; P.B[I] = New; P.B[I == T ? C : F] = {Next, New.At(Own[I == C])}; } else { P.B[F] = New; }
					}
					P.B[B] = P.B[F]*Toe;
				}
				Low[S][0] = P.B[F].T.Z; Low[S][1] = P.B[B].T.Z;
			}
		}

	private:
		/** An arm that is late. Each joint on its own shortest way took the hand half a metre off its path, and once round behind the back, where all the hand had
		 * to do was to go from the grip to the belt. So the hand goes straight there, past the body and not through it, and the elbow round behind it. */
		void Arrive(FPose& P, const FPose& Raw, const FQ* Then, int S, double Shares, const FInput& In) const
		{
			const int C = Of(Collar, S), U = Of(Upper, S), L = Of(Lower, S), H = Of(Hand, S); const double Dt = In.Dt;
			const auto Off = [&](int I) { return Raw.B[Above(I)].To(Raw.B[I]).T; };
			FX Old[4]; Old[0] = P.B[Above(C)]*FX{Then[C], Off(C)}; for (int I = 0; I < 3; ++I) { Old[I+1] = Old[I]*FX{Then[U+I], Off(U+I)}; }
			FX To = Raw.B[H];
			if (S == 0 && In.Link > 0.f) { const FX Both = P.B[Of(Hand, 1)]*Raw.B[Of(Hand, 1)].To(Raw.B[H]); To = {Mix(To.R, Both.R, Ease(In.Link)), Mix(To.T, Both.T, Ease(In.Link))}; } // (one weapon in both)
			const FV Is = Old[3].T, Way = To.T-Is, Root = P.B[U].T; const double Far = Way.Size(), Can = 640.*Dt, Lu = Off(L).Size(), Lf = Off(H).Size();
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Mid = P.B[Spine3].T;
			const auto Round = [&](const FV& V) { return (V-Mid).Across(Tall); };
			FX Fingers[Hand+PerSide]; for (int I = H; I <= Of(Pinky3, S); ++I) { Fingers[I-H] = Raw.B[H].To(Raw.B[I]); }
			// Every joint on its own way home first, with most of what it can do: so the arm always unwinds.
			const auto Goes = [&](int I, const FQ& Home, double Part) { const FV By = (Then[I].Inv()*Home).Unit().Vec(); return (Then[I]*FQ::Of(By*std::min(I == U ? Shares : 1., Part*Most(I)*Dt/57.29578/std::max(1.e-6, By.Size())))).Unit(); };
			const auto Fast = [&](int I) { return (Then[I].Inv()*P.B[Above(I)].To(P.B[I]).R).Unit().Vec().Size()/(Most(I)*Dt/57.29578); };
			FX Base[3]; Base[0] = P.B[C]*FX{Goes(U, Raw.B[C].To(Raw.B[U]).R, .9), Off(U)}; Base[1] = Base[0]*FX{Goes(L, Raw.B[U].To(Raw.B[L]).R, .9), Off(L)}; Base[2] = Base[1]*FX{Then[H], Off(H)};
			// The rest of it takes the hand sideways, back to its way.
			const double On = std::clamp((Base[2].T-Is).Dot(Way.Unit()), std::min(Far, .3*Can), std::min(Far, Can));
			FV Goal = Is+Way.Unit()*On;
			if (const FV Now = Round(Goal); (Goal-Mid).Dot(Tall) < 42.)
			{
				const double Least = std::min({24., Round(Is).Size(), Round(To.T).Size()});
				if (Now.Size() < Least) { Goal += (Now+Tall.Cross(Left)*3.).Unit(Tall.Cross(Left))*Least-Now; } // (in front, where there is a choice)
			}
			const FQ Lies = Raw.B[L].To(Raw.B[H]).R;
			for (double Part = 1.; ; Part = Part > .06 ? Part*.7 : 0.)
			{
				const FV At = Base[2].T+(Goal-Base[2].T)*Part, Dir = (At-Root).Unit(); const double Long = std::clamp((At-Root).Size(), std::abs(Lu-Lf)+1., Lu+Lf-.01);
				const double Along = std::clamp((Lu*Lu+Long*Long-Lf*Lf)/(2.*Long), -Lu, Lu), Bow = std::sqrt(std::max(0., Lu*Lu-Along*Along));
				const FV Had = (Base[1].T-Root).Across((Base[2].T-Root).Unit());
				for (int I = 0; I < 3; ++I) { P.B[U+I] = Base[I]; }
				if (Part > 0.) { LayArm(P, S, Root+Dir*Along+FQ::Between(Base[2].T-Root, Dir).Turn(Had).Across(Dir).Unit((FV{0., -1., -.3}).Across(Dir).Unit())*Bow, Root+Dir*Long, Base[2].R); }
				const double Both = ((Then[C]*Then[U]).Unit().Inv()*P.B[Above(C)].To(P.B[U]).R).Unit().Vec().Size()/(840.*Dt/57.29578);
				if (Part <= 0. || std::max({Fast(U), Fast(L), Both}) <= 1.) { break; }
			}
			// The wrist holds what is in the hand the way it points: a rifle a little askew takes the other hand on it half a metre off.
			const FV Askew = (Lies.Inv()*(P.B[L].R.Inv()*To.R)).Unit().Vec();
			P.B[H].R = (P.B[L].R*Goes(H, (Lies*FQ::Of(Askew*std::min(1., .6/std::max(1.e-6, Askew.Size())))).Unit(), .99)).Unit();
			for (int I = H+1; I <= Of(Pinky3, S); ++I) { P.B[I] = P.B[H]*Fingers[I-H]; }
		}
	};
}
