#pragma once

#include "SpaceBodyRig.h"

// Where a weapon is held in a fight while it is not aimed. No engine types: Tools/qa/body can run the same code on recorded poses.
namespace SpaceFightHold
{
	using SpaceBody::FV; using SpaceBody::FQ; using SpaceBody::FX;

	/** A pistol while they wait: close before the breastbone in both hands, the muzzle down and a little to their left, both elbows out and
	 * down. Pointed across them like a rifle, it took the whole right arm through the ribs: past about 30 degrees to the left an arm
	 * that holds something out has nowhere to go. (ShoulderL, ShoulderR: the joints. Hand: the right one now. Barrel: which way it points now.) */
	struct FPistolRest { FX Hand; FV Pole; };
	inline FPistolRest PistolRest(const FV& ShoulderL, const FV& ShoulderR, const FX& Hand, const FV& Barrel, bool bLow)
	{
		const FV Left = FV{ShoulderL.X-ShoulderR.X, ShoulderL.Y-ShoulderR.Y, 0.}.Unit({1., 0., 0.}), Front = FV{0., 0., 1.}.Cross(Left).Unit();
		const FV Way = bLow ? (Left*.34+Front*.62-FV{0., 0., .71}).Unit() : (Left*.10+Front*.62+FV{0., 0., .78}).Unit();
		const FV At = (ShoulderL+ShoulderR)*.5+Front*(bLow ? 28. : 27.)-Left*3.-FV{0., 0., bLow ? 7. : 9.};
		return {{(FQ::Between(Barrel, Way)*Hand.R).Unit(), At}, (Left*-.74-FV{0., 0., .66}-Front*.10).Unit()};
	}
	/** And at a run: a compressed ready. Both hands low before the breastbone, the elbows down by the ribs, the muzzle ahead and at the ground. The clip had it flat
	 * across the chest with the other arm folded under it. */
	inline FPistolRest PistolRun(const FV& ShoulderL, const FV& ShoulderR, const FX& Hand, const FV& Barrel)
	{
		const FV Left = FV{ShoulderL.X-ShoulderR.X, ShoulderL.Y-ShoulderR.Y, 0.}.Unit({1., 0., 0.}), Front = FV{0., 0., 1.}.Cross(Left).Unit();
		const FV Way = (Left*.12+Front*.80-FV{0., 0., .58}).Unit();
		return {{(FQ::Between(Barrel, Way)*Hand.R).Unit(), (ShoulderL+ShoulderR)*.5+Front*27.-Left*3.-FV{0., 0., 17.}}, (Left*-.42-FV{0., 0., .86}-Front*.28).Unit()};
	}
	/** Which way it points then, of itself. */
	inline FV PistolWay(bool bLow) { return bLow ? FV{.34, .62, -.71}.Unit() : FV{.10, .62, .78}.Unit(); }

	/** How folded a leg is under them, 0 standing to 1 sat on the heel: the thigh as it lies. */
	inline double Folded(const FV& Hip, const FV& Knee) { const FV Down = (Knee-Hip).Unit(); return SpaceBody::Ease(-.80, -.25, Down.Z); }

	/** The left wrist on a wounded thigh, once the legs are where they will be shown. Standing, high up on the front of it. Squatting, that
	 * place is in the fold between thigh and belly, with the arm through both: further along then, and on the outer side of their own left
	 * leg, on top of the right one. (Leg: 0 the left, 1 the right.) */
	inline FV OnThigh(int Leg, const FV& Hip, const FV& Knee, FV& Down, FV& Front)
	{
		const double Fold = Folded(Hip, Knee);
		Down = (Knee-Hip).Unit();
		const FV Stands{Leg ? .15 : .30, 1., 0.}, Squats{Leg ? .25 : .75, .25, .75};
		Front = SpaceBody::Mix(Stands, Squats, Fold).Across(Down).Unit({0., 1., 0.});
		return SpaceBody::Mix(Hip, Knee, .30+.36*Fold)+Front*13.5+FV{(Leg ? 4. : 3.)*(1.-Fold), 0., 0.}-Down*4.;
	}

	/** A wrist on the belly or the ribs of somebody who squats comes up over their thighs, as far as it takes: the forearm lies on them, not in them. */
	inline FV OverThighs(FV Wrist, const FV& Elbow, const FV (&Hip)[2], const FV (&Knee)[2], const FV& Crown)
	{
		for (int Pass = 0; Pass < 6; ++Pass)
		{
			double Most = 0.;
			for (int L = 0; L < 2; ++L)
			{
				const FV Line = Knee[L]-Hip[L];
				for (const double T : {.35, .7, 1.})
				{
					const FV At = SpaceBody::Mix(Elbow, Wrist, T);
					const double K = std::clamp((At-Hip[L]).Dot(Line)/std::max(1., Line.Dot(Line)), .15, 1.);
					Most = std::max(Most, 13.5-(At-(Hip[L]+Line*K)).Size());
				}
			}
			if (Most < .1) { break; }
			Wrist += Crown*std::min(Most, 5.);
		}
		return Wrist;
	}

	/** Where the left elbow points when the hand is on a wound and the thighs are up: as wished, or turned outward about the line from shoulder to
	 * wrist until upper arm and forearm are clear of both thighs. Down is where an elbow hangs, and in a squat that is inside the thigh. */
	inline FV ElbowAside(const FV& Shoulder, const FV& Wrist, const FV& Wish, double Upper, double Fore, const FV (&Hip)[2], const FV (&Knee)[2], double Room = 12.5)
	{
		const FV Line = (Wrist-Shoulder).Unit({0., 1., 0.}), From = Wish.Across(Line).Unit({1., 0., 0.});
		const double D = std::clamp((Wrist-Shoulder).Size(), std::abs(Upper-Fore)+1., Upper+Fore-.5), Along = (Upper*Upper-Fore*Fore+D*D)/(2.*D), Off = std::sqrt(std::max(0., Upper*Upper-Along*Along));
		const FV Round = Line.Cross(From);
		const double Way = Round.Dot({1., -.15, .25}) >= 0. ? 1. : -1.;
		FV Best = From; double Least = 1.e9, Before = 0.;
		for (int K = 0; K <= 12; ++K)
		{
			const double A = K*.1745;
			const FV Out = From*std::cos(A)+Round*(Way*std::sin(A)), Elbow = Shoulder+Line*Along+Out*Off;
			double In = K == 0 ? 0. : std::max(0., Shoulder.X-4.-Elbow.X); // (never over to the ribs)
			for (int L = 0; L < 2; ++L)
			{
				const FV Thigh = Knee[L]-Hip[L];
				for (const double T : {.4, .7, 1., 1.3, 1.6, 1.85})
				{
					const FV At = T <= 1. ? SpaceBody::Mix(Shoulder, Elbow, T) : SpaceBody::Mix(Elbow, Wrist, T-1.);
					const double J = std::clamp((At-Hip[L]).Dot(Thigh)/std::max(1., Thigh.Dot(Thigh)), 0., 1.);
					In = std::max(In, Room-(At-(Hip[L]+Thigh*J)).Size());
				}
			}
			if (In < .3)
			{
				// (Between the last that was in and this one: it slides from frame to frame instead of stepping.)
				if (K == 0) { return Out; }
				const double B = A-.1745*std::clamp((.3-In)/std::max(.05, Before-In), 0., 1.);
				return From*std::cos(B)+Round*(Way*std::sin(B));
			}
			if (In < Least-.2) { Least = In; Best = Out; }
			Before = In;
		}
		return Best;
	}

	/** The elbow of the hand that supports a weapon. With the hand up beside the face the usual hint, down and back, lies along the line from
	 * shoulder to hand, and what is left of it points across the chest: out to the side then. */
	inline FV SupportElbow(const FV& Shoulder, const FV& Wrist, const FV& Wish)
	{
		const FV Way = Wish.Unit({0., 0., -1.});
		return SpaceBody::Mix(Way, FV{1., -.1, -.6}.Unit(), SpaceBody::Ease(.70, .90, std::abs((Wrist-Shoulder).Unit({0., 1., 0.}).Dot(Way)))).Unit(Way);
	}

	/** How far a hip has to come up for the leg to have room under it: heel against the seat is as far as a leg folds. Nearer than that, the
	 * joint was level with the ankle and right before it, "knee ahead" meant nothing, and the knee swung about from frame to frame. */
	inline double RoomUnder(const FV& Hip, const FV& Ankle, double Least = 25.)
	{
		const double Flat = std::hypot(Hip.X-Ankle.X, Hip.Y-Ankle.Y);
		return Flat >= Least ? 0. : std::max(0., std::sqrt(Least*Least-Flat*Flat)-(Hip.Z-Ankle.Z));
	}

	/** Which way a knee points, in a stance on planted feet: ahead with the toes, off the floor, out of the ribs and out of whatever else is said
	 * to be in the way. It keeps to the side it has chosen until another is clearly better, and goes there no faster than a knee does. */
	struct FKneeAt { FV Out; bool bHas = false; };
	struct FKneeIn
	{
		FV Hip, Ankle, Toe{0., 1., 0.};
		double Upper = 45., Lower = 42.;
		int Side = 0;                        // 0 left, 1 right
		bool bLow = false;                   // down behind something: the knee of a leg set ahead points up as well, that of one that kneels down
		FV Belly, Chest; bool bTrunk = false; // the line of the trunk, for a thigh to stay out of
	};
	template <typename FBad> FV KneePole(const FKneeIn& In, FKneeAt& Kept, double Dt, const FBad& Bad)
	{
		const FV Line = In.Ankle-In.Hip, Way = Line.Unit({0., 0., -1.});
		const double Far = std::clamp(Line.Size(), 6., In.Upper+In.Lower-.5);
		const double Near = (In.Upper*In.Upper+Far*Far-In.Lower*In.Lower)/(2.*Far), Bend = std::sqrt(std::max(0., In.Upper*In.Upper-Near*Near));
		// (Kneeling with the hips over or ahead of the heel; sat back behind it that is a squat, and the knee comes up.)
		const double Tips = !In.bLow ? 0. : In.Side == 0 ? 1. : SpaceBody::Mix(-1., 1., SpaceBody::Ease(-6., 14., In.Ankle.Y-In.Hip.Y));
		const FV Wish = FV{0., 1., 0.}*.45+In.Toe.Unit()*.55+FV{0., 0., .55*Tips};
		const FV Ahead = Wish.Across(Way).Unit({0., 1., 0.});
		const FV Was = Kept.Out.Across(Way).Unit(Ahead);
		FV Best = Kept.bHas ? Was : Ahead; double Least = 1.e9;
		for (int I = -42; I <= 42; ++I)
		{
			const double Turn = I*.04;
			const FV Out = FQ::Of(Way*Turn).Turn(Ahead), Knee = In.Hip+Way*Near+Out*Bend;
			double Cost = 7.*std::abs(Turn)+((Out.X > 0.) == (In.Side == 0) ? 0. : 3.*std::abs(Out.X))+Bad(Knee);
			if (Kept.bHas) { Cost += 5.*std::min(.8, std::acos(std::clamp(Out.Dot(Was), -1., 1.))); }
			if (In.bTrunk)
			{
				const FV Back = In.Chest-In.Belly;
				for (const double T : {.62, 1.})
				{
					const FV At = SpaceBody::Mix(In.Hip, Knee, T);
					const double K = std::clamp((At-In.Belly).Dot(Back)/std::max(1., Back.Dot(Back)), 0., 1.);
					Cost += 1.6*std::max(0., 23.-(At-(In.Belly+Back*K)).Size());
				}
			}
			if (Cost < Least) { Least = Cost; Best = Out; }
		}
		if (!Kept.bHas || Dt <= 0. || Dt > .3) { Kept.Out = Best; Kept.bHas = true; return Best; }
		const double Gap = std::atan2(Way.Dot(Was.Cross(Best)), Was.Dot(Best)), Step = std::clamp(Gap*std::min(1., Dt*11.), -5.*Dt, 5.*Dt);
		return Kept.Out = FQ::Of(Way*Step).Turn(Was);
	}
}
