#pragma once

#include "SpaceFightDown.h"

/**
 * How the wounded lie. There was one way: on the back, a knee up, a hand on the belly; six of them on one pad looked like people resting.
 * Which it is goes by where the shot came from, what they were doing and what stands behind them. In metres, as in SpaceDowned: x to their
 * left, y ahead, z up; elbows and wrists in the torso's own space from the pelvis. No engine types.
 */
namespace SpaceFightLie
{
	using SpaceBerth::FPoint;
	using SpaceBerth::FPose;

	enum EKind : int { Back, Flung, Curled, Elbow, Slumped, Kinds };

	/** False with -PriorSlump: leaning back at 24 degrees with the hips 31 cm from the wall, the back of the head was ten centimetres in it. */
	inline bool& Sits() { static bool b = true; return b; }

	struct FHow
	{
		int Kind = Back;
		bool bOther = false;   // the other way round, left for right
		double Wall = .8;      // slumped: how far behind where they stood the wall is
	};

	inline double Soft(const double A, const double B, const double T) { const double X = std::clamp((T-A)/(B-A), 0., 1.); return X*X*(3.-2.*X); }

	inline FPose Mirror(const FPose& In)
	{
		const auto M = [](const FPoint& P) { return FPoint{-P.X, P.Y, P.Z}; };
		FPose P;
		P.Pelvis = M(In.Pelvis); P.Ahead = M(In.Ahead); P.Up = M(In.Up);
		for (int I = 0; I < 2; ++I) { P.Knee[I] = M(In.Knee[1-I]); P.Ankle[I] = M(In.Ankle[1-I]); P.Elbow[I] = M(In.Elbow[1-I]); P.Wrist[I] = M(In.Wrist[1-I]); }
		return P;
	}

	/** Lying so. BackDeg from upright, backwards; Roll about their own length, onto their left side. */
	inline FPose Lay(const FPoint& Pelvis, const double BackDeg, const double RollDeg, const FPoint (&Ankle)[2], const FPoint (&KneeTo)[2], const FPoint (&ElbowAt)[2], const FPoint (&Wrist)[2], const double Scale)
	{
		constexpr double Rad = .017453292519943295;
		const FPoint Fore{0., 1., 0.}, High{0., 0., 1.}, Side{1., 0., 0.};
		const double B = BackDeg*Rad, R = RollDeg*Rad;
		FPose P;
		P.Pelvis = Pelvis*Scale;
		P.Up = High*std::cos(B)-Fore*std::sin(B);
		const FPoint Chest = Fore*std::cos(B)+High*std::sin(B);
		P.Ahead = Chest*std::cos(R)+Side*std::sin(R);
		const FPoint Left = Side*std::cos(R)-Chest*std::sin(R);
		for (int I = 0; I < 2; ++I)
		{
			const FPoint Hip = P.Pelvis+Left*((I ? -.092 : .092)*Scale)-P.Up*(.02*Scale);
			P.Ankle[I] = Ankle[I]*Scale;
			P.Knee[I] = SpaceBerth::Bend(Hip, P.Ankle[I], KneeTo[I], .43*Scale, .42*Scale);
			P.Elbow[I] = ElbowAt[I]*Scale;
			P.Wrist[I] = Wrist[I]*Scale;
		}
		return P;
	}

	/** As they lie, alive for Seconds: they breathe, a heel scrapes, they press on where it hurts. (0: nothing stirs.) */
	inline FPose At(const FHow& How, const double Scale, const double Seconds)
	{
		const double Breath = Seconds > 0. ? std::sin(Seconds*2.2) : 0., Slow = Seconds > 0. ? std::sin(Seconds*.83) : 0., Now = Seconds > 0. ? std::pow(std::max(0., std::sin(Seconds*.47)), 6.) : 0.;
		FPose P;
		switch (How.Kind)
		{
		case Flung:
			// Flat, one arm thrown out, the other hand pressed to the breast; one heel draws in and slides away again.
			P = Lay({0., -.43, .125}, 85.+.8*Breath, -6., {{.19, .33-.13*Now, .085}, {-.15, .40, .085}}, {{.55, .15, .45+.5*Now}, {-.5, .1, .35}},
				{{.29, .05, .24}, {-.41, -.035, .43}}, {{.03, .165+.004*Breath, .33}, {-.63, -.05, .54}}, Scale);
			break;
		case Curled:
			// On the left side, folded about it, both arms round the belly.
			P = Lay({0., -.43, .185}, 86.+.8*Breath, 74., {{.27, .06+.03*Slow, .075}, {.17, .17-.05*Now, .13}}, {{1., .1, .02}, {1., .1, .35}},
				{{.15, .20, .29}, {-.25, .08, .22}}, {{-.03, .19, .13}, {-.02, .175, .19+.006*Breath}}, Scale);
			break;
		case Elbow:
			// Up on one elbow, looking down at it, a hand hard on the hip.
			P = Lay({0., -.43, .125}, 60.+1.6*Breath, 10., {{.16, .06, .09}, {-.17, .39-.05*Now, .085}}, {{.2+.05*Slow, .1, .95}, {-.5, .1, .4}},
				{{.21, -.255, .345}, {-.28, .03, .20}}, {{.37, -.15, .155}, {-.12, .16, .05}}, Scale);
			break;
		case Slumped:
		{
			// Sat against whatever is behind them, chin down, one leg out and one drawn in.
			const double Y = Sits() ? -(How.Wall/Scale-.33) : -(How.Wall-.31);
			P = Lay({0., Y, .125}, (Sits() ? 13. : 24.)+.9*Breath, 5., {{.17, Y+.44, .09}, {-.16, Y+.80-.05*Now, .085}}, {{.25+.05*Slow, .1, .95}, {-.45, .1, .4}},
				{{.27, .0, .20}, {-.28, -.03, .19}}, {{.05, .165, .12}, {-.33, .06, -.05}}, Scale);
			break;
		}
		default: P = SpaceDowned::Fall(1., Scale, Seconds); break;
		}
		return How.bOther ? Mirror(P) : P;
	}

	/** From their feet to that. T from 0 to 1. */
	inline FPose Fall(const FHow& How, const double T, const double Scale, const double Seconds)
	{
		const FPose Down = SpaceDowned::Fall(T, Scale, Seconds);
		if (How.Kind == Back && !How.bOther) { return Down; }
		const double To = Soft(How.Kind == Slumped ? .12 : .34, How.Kind == Slumped ? .72 : .96, T);
		return To <= 0. ? Down : SpaceFightDown::Between(Down, At(How, Scale, Seconds), To);
	}

	/** And up from it: first to how the getting up begins, then that. */
	inline FPose Rise(const FHow& How, const double T, const double Scale)
	{
		const FPose Goes = SpaceDowned::Rise(T, Scale);
		if (How.Kind == Back && !How.bOther) { return Goes; }
		const double To = Soft(0., .32, T);
		return To >= 1. ? Goes : SpaceFightDown::Between(At(How, Scale, 0.), Goes, To);
	}
}
