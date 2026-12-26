#pragma once

#include "SpaceDownedPose.h"

/**
 * Thrown off their feet and not done yet: down on their back with the weapon still in the hand, out along the ground; up over an elbow
 * and a knee with it held clear; and hauled along by the collar. The legs, the back and the timing are SpaceDowned's, which were made
 * for somebody who stays down. In metres, as there: x to their left, y ahead, z up.
 */
namespace SpaceFightDown
{
	using SpaceBerth::FPoint;
	using SpaceBerth::FPose;
	using SpaceBerth::Track;

	/** Flat out, thrown rather than folded. T from 0 to 1. */
	inline FPose Thrown(const double T, const double Scale, const double Seconds)
	{
		FPose P = SpaceDowned::Fall(T, Scale, Seconds);
		const double At[] = {0., .2, .42, .62, .86, 1.};
		// The right arm goes out as the left does, further from the body, and the weapon lies along the ground beyond it.
		const double Ex[] = {.26, .31, .36, .37, .36, .36}, Ey[] = {-.03, .02, .02, -.04, -.03, -.03}, Ez[] = {.20, .24, .33, .36, .33, .33};
		const double Wx[] = {.20, .36, .54, .57, .57, .57}, Wy[] = {.15, .16, .10, -.05, -.045, -.045}, Wz[] = {.05, .14, .34, .46, .45, .45};
		P.Elbow[1] = FPoint{-Track(At, Ex, T), Track(At, Ey, T), Track(At, Ez, T)}*Scale;
		P.Wrist[1] = FPoint{-Track(At, Wx, T), Track(At, Wy, T), Track(At, Wz, T)}*Scale;
		return P;
	}

	/** And up again. */
	inline FPose Up(const double T, const double Scale)
	{
		FPose P = SpaceDowned::Rise(T, Scale);
		const double At[] = {0., .16, .33, .46, .60, .80, 1.};
		const double Ex[] = {.36, .34, .33, .32, .31, .29, .26}, Ey[] = {-.03, -.02, .02, .04, .03, .0, -.03}, Ez[] = {.33, .28, .25, .23, .22, .21, .20};
		const double Wx[] = {.57, .50, .42, .37, .34, .28, .20}, Wy[] = {-.045, .02, .14, .20, .22, .20, .15}, Wz[] = {.45, .30, .16, .10, .06, .03, .05};
		P.Elbow[1] = FPoint{-Track(At, Ex, T), Track(At, Ey, T), Track(At, Ez, T)}*Scale;
		P.Wrist[1] = FPoint{-Track(At, Wx, T), Track(At, Wy, T), Track(At, Wz, T)}*Scale;
		return P;
	}

	/** Part of the way from one to another. */
	inline FPose Between(const FPose& A, const FPose& B, const double T)
	{
		const auto Mix = [T](const FPoint& X, const FPoint& Y) { return X*(1.-T)+Y*T; };
		const auto Unit = [](const FPoint& X) { return X*(1./std::max(1.e-6, std::sqrt(X.X*X.X+X.Y*X.Y+X.Z*X.Z))); };
		FPose P;
		P.Pelvis = Mix(A.Pelvis, B.Pelvis);
		P.Ahead = Unit(Mix(A.Ahead, B.Ahead)); P.Up = Unit(Mix(A.Up, B.Up));
		for (int I = 0; I < 2; ++I) { P.Knee[I] = Mix(A.Knee[I], B.Knee[I]); P.Ankle[I] = Mix(A.Ankle[I], B.Ankle[I]); P.Elbow[I] = Mix(A.Elbow[I], B.Elbow[I]); P.Wrist[I] = Mix(A.Wrist[I], B.Wrist[I]); }
		return P;
	}

	/** Hauled backwards by the collar: the shoulders off the ground, the hips and the heels along it. Way is how far they have come, metres. */
	inline FPose Hauled(const double Lifted, const double Scale, const double Way)
	{
		SpaceDowned::FKeys K;
		const double L = std::clamp(Lifted, 0., 1.);
		const double Jog = std::sin(Way*8.5);
		K.Pelvis = {.012*std::sin(Way*4.2), -.43, .125};
		K.Back = 83.-31.*L+1.4*Jog*L;
		// One heel digs in and slides; the other leg trails, turned out.
		K.Ankle[0] = {.13+.02*L, .02+.34*L, .09};
		K.Ankle[1] = {-.18-.02*L, .40, .085};
		K.KneeUp = .9-.25*L;
		K.Splay[0] = .18+.10*L+.03*Jog*L;
		K.Splay[1] = .56;
		K.Elbow[0] = {.31, -.03-.10*L, .24-.03*L};
		K.Wrist[0] = {.39-.03*L, -.035-.23*L, -.01-.02*L};
		K.Elbow[1] = {-.27, .02, .21};
		K.Wrist[1] = {-.05, .15, .13};
		return SpaceDowned::Lay(K, Scale);
	}

	/** By the wrists, the arms out past the head, the way anybody gets hold of somebody that heavy. (By the collar the hands that pulled came no further
	 * than the face, and hauled them along by that.) */
	/** Up: 0 hands just taken, near the ground, 1 drawn along; below nought as it was before anybody had been filmed at it, higher. */
	inline double HaulBack(const double Up) { return Up < 0. ? 63. : 86.-13.*std::min(1., Up); }
	/** Where a wrist is then, m: past the head from FloorAt, and over the floor. */
	inline FPoint HaulWrist(const double Up) { const double U = std::min(1., Up); return Up < 0. ? FPoint{.165, 1.15, .74} : FPoint{.165, 1.34-.09*U, .41+.19*U}; }
	inline FPose HauledByWrists(const double Scale, const double Way, const double Up = -1.)
	{
		SpaceDowned::FKeys K;
		const double Jog = std::sin(Way*8.5);
		K.Pelvis = {.012*std::sin(Way*4.2), -.43, .125};
		K.Back = HaulBack(Up)+1.4*Jog;
		K.Ankle[0] = {.15, .36, .09};
		K.Ankle[1] = {-.20, .40, .085};
		K.KneeUp = .65;
		K.Splay[0] = .28+.03*Jog;
		K.Splay[1] = .56;
		K.Elbow[0] = {.235, .095, .715};
		K.Wrist[0] = {.165, .22, .925};
		K.Elbow[1] = {-.235, .095, .715};
		K.Wrist[1] = {-.165, .22, .925};
		return SpaceDowned::Lay(K, Scale);
	}

	/** From lying there to that and back: the arms go round by the side about the shoulder and the elbow, and do not grow shorter on the way. */
	inline FPose Taken(const FPose& Lies, const FPose& Goes, const double T, const double Scale)
	{
		FPose P = Between(Lies, Goes, T);
		const auto Turned = [](const FPoint& A, const FPoint& B, const FPoint& Out, const double U)
		{
			const double La = std::max(1.e-6, A.Size()), Lb = std::max(1.e-6, B.Size());
			const FPoint Na = A*(1./La), Nb = B*(1./Lb);
			// (Through a third way, out to the side, so that nearly opposite ones have one between them.)
			const FPoint Mid = Na+Nb+Out*1.2;
			const FPoint Via = Mid*(1./std::max(1.e-6, Mid.Size()));
			const double V = 1.-U;
			const FPoint Way = Na*(V*V)+Via*(2.*U*V*1.4)+Nb*(U*U);
			return Way*((La*V+Lb*U)/std::max(1.e-6, Way.Size()));
		};
		for (int I = 0; I < 2; ++I)
		{
			const double Sign = I == 0 ? 1. : -1.;
			const FPoint Joint = FPoint{Sign*.18, -.01, .47}*Scale, Out{Sign*.85, .45, .1};
			const FPoint Upper = Turned(Lies.Elbow[I]-Joint, Goes.Elbow[I]-Joint, Out, T);
			P.Elbow[I] = Joint+Upper;
			P.Wrist[I] = P.Elbow[I]+Turned(Lies.Wrist[I]-Lies.Elbow[I], Goes.Wrist[I]-Goes.Elbow[I], FPoint{Sign*.3, .95, .1}, T);
		}
		return P;
	}
}
