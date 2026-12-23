#pragma once

#include "SpaceBerthPose.h"

/**
 * Shot down aboard, and up again once patched. A moving deck is no place for loose physics, so both are laid by hand: the
 * knees go, they sit hard and drop onto their back with a hand to the wound; and later up over an elbow, to one knee, to
 * their feet. Both meet in the same lying pose, whatever moment the one is broken off for the other.
 *
 * In metres and in their own directions as they stood: x to their left, y ahead, z above the deck, from between their feet.
 * They go down backwards; whoever uses it turns the whole of it toward where there is deck to lie on.
 */
namespace SpaceDowned
{
	using SpaceBerth::FPoint;
	using SpaceBerth::FPose;
	using SpaceBerth::Track;

	constexpr double FallSec = 1.2, RiseSec = 3.8;

	struct FKeys
	{
		double Back = 0.;                 // the torso from upright, degrees, backwards
		FPoint Pelvis, Ankle[2];
		FPoint Elbow[2], Wrist[2];        // in the torso's space from the pelvis, as in SpaceBerth
		double Splay[2] = {.06, .06};     // how far out each knee goes
		double KneeUp = .25;              // how much of a knee's bend is upward and not ahead
	};

	inline FPose Lay(FKeys K, const double Scale)
	{
		constexpr double Rad = .017453292519943295;
		FPose P;
		const FPoint Ahead{0., 1., 0.}, Up{0., 0., 1.}, Left{1., 0., 0.};
		P.Pelvis = K.Pelvis*Scale;
		P.Ahead = Ahead*std::cos(K.Back*Rad) + Up*std::sin(K.Back*Rad);
		P.Up = Up*std::cos(K.Back*Rad) - Ahead*std::sin(K.Back*Rad);
		for (int Limb = 0; Limb < 2; ++Limb)
		{
			const double Sign = Limb == 0 ? 1. : -1.;
			P.Ankle[Limb] = K.Ankle[Limb]*Scale;
			const FPoint Hip = P.Pelvis + Left*(Sign*.092*Scale) - P.Up*(.02*Scale);
			P.Knee[Limb] = SpaceBerth::Bend(Hip, P.Ankle[Limb], Ahead*(1.-K.KneeUp) + Up*K.KneeUp + Left*(Sign*K.Splay[Limb]), .43*Scale, .42*Scale);
			P.Elbow[Limb] = K.Elbow[Limb]*Scale;
			P.Wrist[Limb] = K.Wrist[Limb]*Scale;
		}
		return P;
	}

	/** T from 0, on their feet, to 1, on their back. Alive for Seconds since: the raised knee sways, the chest works. */
	inline FPose Fall(const double T, const double Scale, const double Seconds = 0.)
	{
		FKeys K;
		{
			const double At[] = {0., .16, .36, .58, .72, .86, 1.};
			const double Y[] = {0., -.03, -.17, -.40, -.43, -.43, -.43}, Z[] = {.95, .89, .62, .16, .135, .125, .125};
			// Folding over it, sitting down hard, and the shoulders last: with a small bounce.
			const double Back[] = {0., -17., -24., 12., 52., 86., 83.};
			K.Pelvis = {0., Track(At, Y, T), Track(At, Z, T)};
			K.Back = Track(At, Back, T);
		}
		const double Alive = std::clamp((T-.9)*10., 0., 1.);
		K.Back += Alive*.8*std::sin(Seconds*2.2);
		{
			// The left foot stays about where it was, and that knee up. The right leg goes out from under them.
			const double At[] = {0., .3, .58, .85, 1.};
			const double Lx[] = {.1, .11, .13, .13, .13}, Ly[] = {0., 0., .0, .02, .02}, Lz[] = {.09, .09, .09, .09, .09};
			const double Rx[] = {-.1, -.11, -.14, -.17, -.18}, Ry[] = {0., .06, .28, .40, .40}, Rz[] = {.09, .10, .13, .085, .085};
			K.Ankle[0] = {Track(At, Lx, T), Track(At, Ly, T), Track(At, Lz, T)};
			K.Ankle[1] = {Track(At, Rx, T), Track(At, Ry, T), Track(At, Rz, T)};
			K.KneeUp = .25 + .65*std::clamp((T-.3)/.4, 0., 1.);
			K.Splay[0] = .06 + .12*std::clamp((T-.5)/.4, 0., 1.) + Alive*.05*std::sin(Seconds*.9);
			K.Splay[1] = .06 + .5*std::clamp((T-.5)/.4, 0., 1.);
		}
		{
			const double At[] = {0., .2, .42, .62, .86, 1.};
			// The left arm goes back to catch them, and ends out on the deck. The right comes to where they are hit, and stays.
			const double Ex[] = {.26, .29, .31, .30, .31, .31}, Ey[] = {-.03, -.08, -.15, -.17, -.04, -.03}, Ez[] = {.20, .22, .27, .30, .25, .24};
			const double Wx[] = {.27, .33, .37, .36, .39, .39}, Wy[] = {.07, .04, -.14, -.25, -.04, -.035}, Wz[] = {-.05, .02, .09, .12, .02, -.01};
			const double Rex[] = {.26, .27, .27, .27, .27, .27}, Rey[] = {-.03, .04, .04, .03, .02, .02}, Rez[] = {.20, .22, .22, .21, .21, .21};
			const double Rwx[] = {.27, .12, .05, .05, .05, .05}, Rwy[] = {.07, .18, .16, .155, .15, .15}, Rwz[] = {-.05, .10, .13, .13, .13, .13};
			K.Elbow[0] = {Track(At, Ex, T), Track(At, Ey, T), Track(At, Ez, T)};
			K.Wrist[0] = {Track(At, Wx, T), Track(At, Wy, T), Track(At, Wz, T)};
			K.Elbow[1] = {-Track(At, Rex, T), Track(At, Rey, T), Track(At, Rez, T)};
			K.Wrist[1] = {-Track(At, Rwx, T), Track(At, Rwy, T), Track(At, Rwz, T)};
		}
		return Lay(K, Scale);
	}

	/** T from 0, on their back, to 1, on their feet. */
	inline FPose Rise(const double T, const double Scale)
	{
		FKeys K;
		{
			const double At[] = {0., .16, .33, .44, .54, .66, .80, 1.};
			const double Y[] = {-.43, -.43, -.41, -.33, -.22, -.15, -.05, 0.}, Z[] = {.125, .13, .135, .27, .53, .60, .80, .95};
			const double Back[] = {83., 58., 14., -26., -16., -30., -25., 0.};
			K.Pelvis = {0., Track(At, Y, T), Track(At, Z, T)};
			K.Back = Track(At, Back, T);
		}
		{
			// The left foot is planted already. The right is drawn in round the side, that knee goes down, and it comes up last.
			const double Lat[] = {0., .3, 1.}, Lx[] = {.13, .12, .1}, Ly[] = {.02, .02, 0.};
			K.Ankle[0] = {Track(Lat, Lx, T), Track(Lat, Ly, T), .09};
			const double At[] = {0., .12, .26, .37, .46, .54, .66, .77, .9, 1.};
			const double Rx[] = {-.18, -.19, -.30, -.40, -.30, -.13, -.12, -.12, -.1, -.1};
			const double Ry[] = {.40, .37, .10, -.24, -.48, -.60, -.58, -.28, 0., 0.};
			const double Rz[] = {.085, .085, .1, .12, .12, .10, .11, .17, .09, .09};
			K.Ankle[1] = {Track(At, Rx, T), Track(At, Ry, T), Track(At, Rz, T)};
			K.KneeUp = .9 - .9*std::clamp((T-.26)/.28, 0., 1.) + .25*std::clamp((T-.6)/.3, 0., 1.);
			K.Splay[0] = .18 - .12*std::clamp(T/.5, 0., 1.);
			K.Splay[1] = .56 + .4*std::clamp((T-.12)/.2, 0., 1.) - .9*std::clamp((T-.34)/.2, 0., 1.);
		}
		{
			const double At[] = {0., .14, .33, .44, .54, .68, .82, 1.};
			// Off the elbow, off the hand, then that hand on the knee to push with.
			const double Ex[] = {.31, .27, .30, .31, .29, .29, .28, .26}, Ey[] = {-.03, -.15, -.16, -.10, .09, .12, .05, -.03}, Ez[] = {.24, .24, .29, .25, .26, .27, .22, .20};
			const double Wx[] = {.39, .30, .35, .34, .15, .15, .22, .27}, Wy[] = {-.035, -.03, -.27, -.18, .27, .30, .16, .07}, Wz[] = {-.01, .04, .14, .03, .12, .12, .0, -.05};
			const double Hold[] = {0., .82, 1.};
			const double Rex[] = {.27, .27, .26}, Rey[] = {.02, .04, -.03}, Rez[] = {.21, .22, .20}, Rwx[] = {.05, .05, .27}, Rwy[] = {.15, .16, .07}, Rwz[] = {.13, .13, -.05};
			K.Elbow[0] = {Track(At, Ex, T), Track(At, Ey, T), Track(At, Ez, T)};
			K.Wrist[0] = {Track(At, Wx, T), Track(At, Wy, T), Track(At, Wz, T)};
			K.Elbow[1] = {-Track(Hold, Rex, T), Track(Hold, Rey, T), Track(Hold, Rez, T)};
			K.Wrist[1] = {-Track(Hold, Rwx, T), Track(Hold, Rwy, T), Track(Hold, Rwz, T)};
		}
		return Lay(K, Scale);
	}
}
