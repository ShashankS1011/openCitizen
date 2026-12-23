#pragma once

#include <algorithm>
#include <cmath>

// Getting down to a job on the floor, or down behind something: where the hips, the ankles and
// the balls of the feet go, for a body with legs of any length. Centimetres in the body's own
// space: +X is its left, +Y forward, +Z up. No engine types: tested on its own.
//
// Down on one knee: the right foot steps back onto its toes, the left goes forward and is
// planted flat, and the hips sink between them until the right knee is on the ground.
// Huddled: both feet stay about where they are, heels up, and the hips drop behind them.
namespace SpaceGroundPose
{
	struct FVec { double X = 0., Y = 0., Z = 0.; };
	inline FVec operator+(const FVec& A, const FVec& B) { return {A.X+B.X, A.Y+B.Y, A.Z+B.Z}; }
	inline FVec operator-(const FVec& A, const FVec& B) { return {A.X-B.X, A.Y-B.Y, A.Z-B.Z}; }
	inline FVec operator*(const FVec& A, double S) { return {A.X*S, A.Y*S, A.Z*S}; }
	inline double Length(const FVec& A) { return std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z); }

	inline double Ease(double T) { T = std::clamp(T, 0., 1.); return T*T*T*(10.+T*(6.*T-15.)); }
	inline FVec Mix(const FVec& A, const FVec& B, double T) { return A+(B-A)*T; }

	// As they stand, left leg first.
	struct FBody
	{
		FVec Hip[2], Ankle[2], Ball[2];
		double Thigh = 42., Calf = 42.;
	};

	struct FLeg
	{
		FVec Ankle, Pole;
		double Pitch = 0.; // the foot turned toes down about its ball, and the toes back up by as much
	};

	struct FTarget
	{
		FVec HipShift;
		FLeg Leg[2];
	};

	constexpr double KneePad = 7.;  // the middle of the joint above the floor
	constexpr double Tuck = 1.10;   // the back foot on its toes

	/** The ankle over a ball that stays put, once the foot is pitched about it. */
	inline FVec AnkleOver(const FBody& B, int Leg, const FVec& Ball, double Pitch)
	{
		const FVec Off = B.Ankle[Leg]-B.Ball[Leg];
		return Ball+FVec{Off.X, Off.Y*std::cos(Pitch)+Off.Z*std::sin(Pitch), -Off.Y*std::sin(Pitch)+Off.Z*std::cos(Pitch)};
	}

	/** The most a hip can stand above an ankle without the leg being pulled straight. */
	inline double Reach(const FBody& B, const FVec& Hip, const FVec& Ankle)
	{
		const double Most = .985*(B.Thigh+B.Calf), Flat = std::hypot(Hip.X-Ankle.X, Hip.Y-Ankle.Y);
		return Ankle.Z+std::sqrt(std::max(Most*Most-Flat*Flat, 1.));
	}

	inline FTarget Settle(const FBody& B, FVec Shift, const FVec (&Ball)[2], const double (&Pitch)[2], const FVec (&Pole)[2])
	{
		FTarget Out;
		for (int Leg = 0; Leg < 2; ++Leg)
		{
			Out.Leg[Leg].Ankle = AnkleOver(B, Leg, Ball[Leg], Pitch[Leg]);
			Out.Leg[Leg].Pitch = Pitch[Leg];
			Out.Leg[Leg].Pole = Pole[Leg];
			Shift.Z = std::min(Shift.Z, std::max(Reach(B, B.Hip[Leg]+Shift, Out.Leg[Leg].Ankle), 0.)-B.Hip[Leg].Z);
		}
		Out.HipShift = Shift;
		return Out;
	}

	/** Progress runs evenly from 0, standing, to 1, down on the knee, and back the same way. */
	/** Splay: the raised knee swung out to the side, so that both arms reach the floor between the legs and not through the thigh. */
	inline FTarget Kneel(const FBody& B, double Progress, double Splay = 0.)
	{
		const double P = std::clamp(Progress, 0., 1.);
		const double Back = Ease(P/.46), Front = Ease((P-.24)/.46), Down = Ease((P-.10)/.90);
		const double Ground = .5*(B.Ball[0].Z+B.Ball[1].Z)-2.;
		// Where it all ends: a thigh nearly upright over the right knee, a square angle at the left one.
		const double HipY = .5*(B.Hip[0].Y+B.Hip[1].Y)-1.;
		const FVec Knee{B.Hip[1].X, HipY+.10*B.Thigh, Ground+KneePad};
		const FVec Hip{B.Hip[1].X, HipY, Knee.Z+B.Thigh*std::sqrt(1.-.10*.10)};
		const FVec Rear = AnkleOver(B, 1, B.Ball[1], Tuck);
		const double Rise = Rear.Z-Knee.Z, Shin = std::sqrt(std::max(B.Calf*B.Calf-Rise*Rise, 1.));

		FVec Ball[2] = {B.Ball[0], B.Ball[1]};
		const double Behind = Knee.Y-Shin-(Rear.Y-B.Ball[1].Y);
		Ball[1].Y += (Behind-B.Ball[1].Y)*Back;
		Ball[1].Z += 4.5*16.*Back*Back*(1.-Back)*(1.-Back);
		const FVec Ahead{B.Ball[0].X+7.+11.*Splay, HipY+.88*B.Thigh+(B.Ball[0].Y-B.Ankle[0].Y), B.Ball[0].Z};
		Ball[0] = Mix(B.Ball[0], Ahead, Front);
		Ball[0].Z += 6.*16.*Front*Front*(1.-Front)*(1.-Front);

		const double Pitch[2] = {0., Tuck*Ease((P-.02)/.72)};
		const FVec Pole[2] = {Mix({.10,1.,.10}, Mix({.26,.90,.42}, {.86,.62,.30}, Splay), Down), Mix({-.08,1.,.10}, {-.05,.72,-.70}, Down)};
		return Settle(B, (Hip-FVec{B.Hip[1].X, B.Hip[1].Y, B.Hip[1].Z})*Down, Ball, Pitch, Pole);
	}

	inline FTarget Huddle(const FBody& B, double Progress)
	{
		const double Down = Ease(Progress), Step = Ease(Progress/.7);
		FVec Ball[2] = {B.Ball[0], B.Ball[1]};
		Ball[0].X += 2.5*Step; Ball[1].X -= 2.5*Step;
		Ball[0].Y += 5.*Step; Ball[1].Y -= 13.*Step;
		Ball[1].Z += 3.*16.*Step*Step*(1.-Step)*(1.-Step);
		const double Pitch[2] = {.24*Down, .62*Down};
		const FVec Front = AnkleOver(B, 0, Ball[0], Pitch[0]), Rear = AnkleOver(B, 1, Ball[1], Pitch[1]);
		const double HipZ = .5*(B.Hip[0].Z+B.Hip[1].Z), HipY = .5*(B.Hip[0].Y+B.Hip[1].Y);
		const double Low = .5*(Front.Z+Rear.Z)+.40*(B.Thigh+B.Calf);
		const FVec Shift{0., (.5*(Front.Y+Rear.Y)-13.-HipY)*Down, (Low-HipZ)*Down};
		const FVec Pole[2] = {{.42*Down+.08,1.,.12}, {-.42*Down-.08,1.,.12}};
		return Settle(B, Shift, Ball, Pitch, Pole);
	}

	/** Where the knee comes out, as the limb solver will put it. */
	inline FVec KneeOf(const FBody& B, const FVec& Hip, const FLeg& Leg)
	{
		const FVec To = Leg.Ankle-Hip;
		const double Far = std::clamp(Length(To), std::abs(B.Thigh-B.Calf)+1.5, .992*(B.Thigh+B.Calf));
		const FVec Dir = To*(1./std::max(Length(To), 1.e-6));
		FVec Bend = Leg.Pole-Dir*(Leg.Pole.X*Dir.X+Leg.Pole.Y*Dir.Y+Leg.Pole.Z*Dir.Z);
		Bend = Bend*(1./std::max(Length(Bend), 1.e-6));
		const double Cos = std::clamp((B.Thigh*B.Thigh+Far*Far-B.Calf*B.Calf)/(2.*B.Thigh*Far), -1., 1.);
		return Hip+(Dir*Cos+Bend*std::sqrt(1.-Cos*Cos))*B.Thigh;
	}
}
