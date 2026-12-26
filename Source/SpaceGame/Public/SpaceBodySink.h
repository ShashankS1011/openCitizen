#pragma once

#include <vector>

#include "SpaceBodyFeet.h"
#include "SpaceBodyRest.h"

// Down into a squat or onto a knee, and up again, no faster than people do it. What asks for it (a cover pose, a crouched clip, an act) had the hips
// down in .1 to .2 s, at up to 5 m/s; captured, half a metre takes .4 to .5 s, and they never pass 1.8 m/s; shown, half a second, with 1.35 m/s at most (Epic's MM_Rifle/Pistol/Unarmed_Crouch_Entry
// and _Exit). The way there is right as it comes, the trunk forward first and the hips back under it: so it is kept, and shown as slowly as it should be.
// Whoever goes no faster than that is not touched, to the bit. What is fast on purpose says so (Rush).
// No engine types: Tests/Characters/Sink.cpp, and Tools/qa/body plays it on what a run recorded (SINK=1).
namespace SpaceBody
{
	class FSink
	{
	public:
		struct FSay
		{
			double Dt = 0., Speed = 0.; // over the ground, cm/s
			double Rush = 0.;           // 0 to 1: hit, thrown, over a wall
			double Dive = 0.;           // 0 to 1: into a slide. Down only: nobody comes up from cover into a run in one leap
			double Duck = 0.;           // 0 to 1: away from a shot, .3 s instead of .45
			double Base = 0.;           // cm their own place has risen since the last frame (over a step, a stone, the edge of a slab)
			double Armed = 0.;          // 0 to 1: the hands and the eyes are with a weapon, and those are not kept waiting
			double Hold[2] = {0., 0.};  // hands on something in the world stay there (not those on a weapon: it rises with the body)
			bool bOff = false;          // in the air, by their own weight, in a seat: not ours
		};
		bool bFresh = true;
		double Most = 135., Gather = 1200.; // cm/s; cm/s2 that are let through as they come
		double BackMost = 385.;             // degrees a second
		double Goes = 1.4;                 // so much faster up for whoever is already going: longer down than that they went along on one knee
		double Soft = 750.;                // cm/s2, once it has stepped in: they set off and settle as the captured ones do
		int Times = 0;

		/** s that what is shown is behind what is asked for. */
		double Behind() const { return Late; }
		/** 0 to 1: how far they have come of the way up or down they were last told to go. 1: there. */
		double There() const { return Late <= 0. ? 1. : Has; }

		/** True if the pose was changed. */
		bool Solve(FPose& P, const FSay& Say)
		{
			if (bFresh && !(Say.bOff && Owed > 0. && Say.Dt < .3)) { bKnown = false; Owes = Owed = 0.; }
			// (Something else takes them over on the way, a blast say: the height they lack still runs out over .15 s, and does not leap.)
			Stays(Say);
			const double Lacks = Say.bOff && !bFresh && Late > 1.e-4 ? Seen-Asked : 0.;
			const bool bShown = Lay(P, Say); if (Lacks != 0.) { Owes = Lacks; Owed = .15; }
			if (Owed > 0. && Say.Dt > 0.)
			{
				Owed -= Say.Dt; const double By = Owes*Ease(Owed/.15);
				if (Say.bOff && Owed > 0.) { for (FX& B : P.B) { B.T.Z += By; } Follows(P, Say, true); return true; }
				Owed = 0.;
			}
			return Follows(P, Say, bShown) || bShown;
		}

	private:
		double Rises = 0.; // cm/s that their place goes up or down as a whole: a slope, not a step
		/** Their place leaps by a hand's breadth over every edge, and the hips against it by as much the other way: in the world they stay level. What was shown keeps its height in the world. */
		void Stays(const FSay& Say)
		{
			if (bFresh || Say.Dt <= 0. || Say.Dt > .3 || std::abs(Say.Base) > 60.) { Rises = 0.; return; }
			const double By = Say.Base-Rises*Say.Dt; Rises += (Say.Base/Say.Dt-Rises)*std::min(1., Say.Dt/.25);
			if (std::abs(By) < 1.e-6) { return; }
			const auto Down = [By](FPose& P) { for (FX& B : P.B) { B.T.Z -= By; } };
			Shown -= By; Seen -= By; Asked -= By; Start -= By; Down(Was); for (FThen& T : Way) { Down(T.P); }
		}
		bool Lay(FPose& P, const FSay& Say)
		{
			const double Dt = Say.Dt, Z = P.B[Pelvis].T.Z;
			if (bFresh || Say.bOff || Dt <= 0. || Dt > .3) { if (Dt > 0. || bFresh) { bFresh = Say.bOff; Way.clear(); Late = 0.; Speed = 0.; Has = 1.; Shown = Seen = Asked = Z; Was = P; } return false; }
			// (Called up or down again while they are coming over into what they do: on from how they were last seen, not back to the way they had nearly left.)
			if (Meets > 0. && !Way.empty() && !Settled(Z, Dt)) { Way.clear(); Way.push_back({0., Was}); At = 0.; Meets = 0.; Start = Shown = Seen; Speed = Going; }
			// (Fast down only if it is down all the way from here: not over a height they have yet to come to.)
			double Top = Z; for (const FThen& T : Way) { if (T.T > At) { Top = std::max(Top, T.P.B[Pelvis].T.Z); } }
			const double Rush = Ease(std::max(Say.Rush, Top < Shown+1. ? Say.Dive : 0.)), Quick = std::max(Mix(1., 1.6, Ease(Say.Duck)), Z > Shown ? Mix(1., Goes, Ease(60., 200., Say.Speed)) : 1.), Can = Mix(Most*Quick, 900., Rush), Left = std::abs(Z-Shown);
			if (Way.empty())
			{
				// (The hips of somebody who runs turn round from down to up in a frame or two, at every step.)
				const double Lets = Mix(Gather*Quick*Mix(1., 3., Ease(120., 260., Say.Speed)), 20000., Rush)*Dt;
				// (Three centimetres are a step or a jolt, not the beginning of a squat.)
				if (Left < 3.2*Dt*30. || (Z-Shown <= std::clamp(Speed+Lets, Lets, Can)*Dt+1.e-6 && Shown-Z <= std::clamp(-Speed+Lets, Lets, Can)*Dt+1.e-6)) { Speed = (Z-Shown)/Dt; Shown = Seen = Asked = Z; Was = P; return false; }
				Way.push_back({0., Was}); Start = Shown; ++Times; Late = 0.; At = 0.; Meets = 0.;
			}
			// (They gather speed, and go no faster than they can still brake from before it ends.)
			const double Push = Mix(Mix(Gather, Soft, Ease(1., 4., Left))*Quick*Quick, 20000., Rush), Ends = std::min(Can, std::sqrt(2.*Push*Left)+4.);
			const double Up = std::clamp(Speed+Push*Dt, Push*Dt, Z > Shown ? Ends : Can)*Dt, Down = std::clamp(-Speed+Push*Dt, Push*Dt, Z < Shown ? Ends : Can)*Dt;
			const auto Fits = [&](double To) { return To-Shown <= Up+1.e-6 && Shown-To <= Down+1.e-6; };
			// (Longer than this nobody waits for their own body. Down, up and down again within a second: they leave out what is long over and go straight there from where they are.)
			if (Way.back().T-At > .5) { Way.clear(); Way.push_back({0., Was}); At = 0.; }
			Way.push_back({Way.back().T+Dt, P});
			const double Now = Way.back().T, Far = std::max(std::min(Now, At+Dt*(1.+.2*Ease(Late/.12)+3.*Rush)), At);
			// Along the way as far as the hips may go in this frame.
			size_t I = 0; while (I+2 < Way.size() && Way[I+1].T <= At) { ++I; }
			double To = At;
			for (; I+1 < Way.size() && Way[I].T < Far; ++I)
			{
				const double A = std::max(At, Way[I].T), B = std::min(Far, Way[I+1].T), ZB = High(I, B);
				if (Fits(ZB)) { To = B; continue; }
				const double ZA = High(I, A), Edge = ZB > ZA ? Shown+Up : Shown-Down;
				if (std::abs(ZB-ZA) > 1.e-6) { To = std::max(To, A+(B-A)*std::clamp((Edge-ZA)/(ZB-ZA), 0., 1.)); }
				break;
			}
			At = To; Late = Now-At;
			I = 0; while (I+2 < Way.size() && Way[I+1].T <= At) { ++I; }
			if (I > 0) { Way.erase(Way.begin(), Way.begin()+I); }
			const double Part = std::clamp((At-Way[0].T)/std::max(1.e-6, Way[1].T-Way[0].T), 0., 1.);
			const FPose Due = P;
			if (Late > 1.e-4) { Between(Way[0].P, Way[1].P, Part, P); }
			Speed = (P.B[Pelvis].T.Z-Shown)/Dt; Shown = P.B[Pelvis].T.Z;
			// (Nearly there, they come over into what they do by now. Played faster to catch up, the back of somebody who runs off swung too fast.)
			const bool bSettled = Settled(Z, Dt);
			Meets = std::clamp(Meets+(bSettled ? 1. : -1.)*Dt/.3, 0., 1.);
			if (Meets >= 1.) { P = Due; Late = 0.; Speed = (Z-Seen)/Dt; Shown = Z; }
			else if (Late > 1.e-4) { if (Meets > 0.) { const FPose Then = P; Between(Then, Due, Ease(Meets), P); } if (Say.Armed > .01) { Aims(P, Due, Ease(Say.Armed)); } Settle(P, Due, Say); }
			Going = (P.B[Pelvis].T.Z-Seen)/Dt; Seen = P.B[Pelvis].T.Z; Asked = Z; Was = P;
			Has = std::abs(Z-Start) > 4. ? std::clamp((Shown-Start)/(Z-Start), 0., 1.) : 1.;
			if (Late <= 1.e-4) { Way.clear(); Late = 0.; Has = 1.; return false; }
			return true;
		}

		bool Settled(double Z, double Dt) const { return std::abs(Z-Asked) < 70.*Dt && std::abs(Z-Shown) < (Meets > 0. ? 10. : 5.); }
		struct FThen { double T; FPose P; };
		std::vector<FThen> Way; FPose Was;
		double At = 0., Late = 0., Speed = 0., Shown = 0., Start = 0., Has = 1.; // (Shown: how high the hips have come on that way)
		double Seen = 0., Asked = 0., Meets = 0., Going = 0.; // (Going: how fast they were last seen to, cm/s)
		double Owes = 0., Owed = 0.;
		FQ Bent[Neck1]; bool bKnown = false, bTrails = false;

		/** The back closes up to what it does by now, without ever turning faster than a back does. Somebody who comes up and runs off already turns theirs as fast as the pose lets
		 *  them; what the way up had kept back came on top of it in two or three frames, at 450 to 700 degrees a second. */
		bool Follows(FPose& P, const FSay& Say, bool bShown)
		{
			FQ Own[Neck1]; FQ All; FQ Then; for (int I = Spine1; I < Neck1; ++I) { Own[I] = P.B[Above(I)].To(P.B[I]).R; All = All*Own[I]; Then = Then*Bent[I]; }
			const double Can = Mix(BackMost, 900., Ease(Say.Rush))*Say.Dt/57.29578, Goes = (Then.Inv()*All).Unit().Vec().Size();
			if ((Say.bOff && Owed <= 0.) || Say.Dt <= 0. || Say.Dt > .3) { bKnown = bTrails = false; }
			bTrails = bKnown && (bShown || bTrails);
			const bool bHolds = bTrails && Goes > Can;
			if (bHolds)
			{
				const FPose Raw = P; bool bOn[Count] = {};
				for (int I = 1; I < Count; ++I)
				{
					const bool bSpine = I >= Spine1 && I < Neck1; bOn[I] = bSpine || bOn[Above(I)]; if (!bOn[I]) { continue; }
					FX X = Raw.B[Above(I)].To(Raw.B[I]); if (bSpine) { X.R = Mix(Bent[I], X.R, Can/Goes); Own[I] = X.R; }
					P.B[I] = P.B[Above(I)]*X;
				}
			}
			else if (!bShown) { bTrails = false; }
			for (int I = Spine1; I < Neck1; ++I) { Bent[I] = Own[I]; } bKnown = (!Say.bOff || Owed > 0.) && Say.Dt > 0.;
			return bHolds;
		}

		double High(size_t I, double T) const { return Mix(Way[I].P.B[Pelvis].T.Z, Way[I+1].P.B[Pelvis].T.Z, std::clamp((T-Way[I].T)/std::max(1.e-6, Way[I+1].T-Way[I].T), 0., 1.)); }
		static void Between(const FPose& A, const FPose& B, double T, FPose& Out)
		{
			Out.B[Pelvis] = {Mix(A.B[Pelvis].R, B.B[Pelvis].R, T), Mix(A.B[Pelvis].T, B.B[Pelvis].T, T)};
			for (int I = 1; I < Count; ++I)
			{
				const FX X = A.B[Above(I)].To(A.B[I]), Y = B.B[Above(I)].To(B.B[I]);
				Out.B[I] = Out.B[Above(I)]*FX{Mix(X.R, Y.R, T), Mix(X.T, Y.T, T)};
			}
			// (Joint by joint the feet leave the ground they stand on in both.)
			for (int S = 0; S < 2; ++S) { const int F = Of(Foot, S); FFeet::LayLeg(Out, S, {Mix(A.B[F].R, B.B[F].R, T), Mix(A.B[F].T, B.B[F].T, T)}); }
		}
		/** Only the legs and the back take their time. Played as late as those, a weapon came up behind the aim and then had to catch up with it: at the end of one squat in three
		 *  a wrist, a shoulder or the neck turned too fast. So the arms do what they do by now, as far from the shoulders as there; and the head looks where it looks. */
		static void Aims(FPose& P, const FPose& Due, double A)
		{
			const FPose Then = P; bool bOn[Count] = {};
			const FV Rides = Mix(Then.B[Of(Upper, 0)].T, Then.B[Of(Upper, 1)].T, .5)-Mix(Due.B[Of(Upper, 0)].T, Due.B[Of(Upper, 1)].T, .5);
			for (int I = Neck1; I < Count; ++I)
			{
				const bool bRoot = I == Neck1 || I == Of(Collar, 0) || I == Of(Collar, 1); bOn[I] = bRoot || bOn[Above(I)]; if (!bOn[I]) { continue; }
				const FX Is = Then.B[Above(I)].To(Then.B[I]), To = Due.B[Above(I)].To(Due.B[I]);
				P.B[I] = P.B[Above(I)]*FX{Mix(Is.R, To.R, A), Mix(Is.T, To.T, A)};
			}
			// (While the back is still far behind, the head goes only so much further round than it is meant to: or it looked over the shoulder blade.)
			const FQ Own = (Due.B[Spine5].R.Inv()*Due.B[Head].R).Unit(); const FV More = (Own.Inv()*(P.B[Spine5].R.Inv()*Due.B[Head].R)).Unit().Vec();
			P.B[Head].R = Mix(P.B[Head].R, (P.B[Spine5].R*Own*FQ::Of(More.Capped(.44))).Unit(), A);
			for (int S = 1; S >= 0; --S) { const FX Is = P.B[Of(Hand, S)], To = Due.B[Of(Hand, S)]; ReachTo(P, S, {Mix(Is.R, To.R, A), Mix(Is.T, To.T+Rides, A)}); }
		}
		/** Feet that carry somebody along are where they are now, or they would slide; and a hand on something in the world does not leave it. */
		static void Settle(FPose& P, const FPose& Due, const FSay& Say)
		{
			const double Goes = Ease(15., 70., Say.Speed);
			for (int S = 0; S < 2 && Goes > .001; ++S) { const FX Is = P.B[Of(Foot, S)], To = Due.B[Of(Foot, S)]; FFeet::LayLeg(P, S, {Mix(Is.R, To.R, Goes), Mix(Is.T, To.T, Goes)}); }
			for (int S = 0; S < 2; ++S)
			{
				if (Say.Hold[S] <= .01) { continue; }
				const FX Is = P.B[Of(Hand, S)], To = Due.B[Of(Hand, S)]; const double H = Ease(Say.Hold[S]); ReachTo(P, S, {Mix(Is.R, To.R, H), Mix(Is.T, To.T, H)});
			}
		}
	};
}
