#pragma once

#include <algorithm>
#include <cmath>

/**
 * Into a berth and out of it: down on its edge, the legs swung up and over, then back onto the pillow. Every point is laid
 * for one instant of that, so a sleeper called to quarters gets up by the same way they lay down.
 *
 * Berth space, in metres: x toward the foot of the mattress, y out over its edge to the aisle, z above the deck. The origin
 * is on the deck under the middle of the mattress. Plain C++, so it can be drawn and tested away from the game.
 */
namespace SpaceBerth
{
	struct FPoint
	{
		double X = 0., Y = 0., Z = 0.;
		FPoint operator+(const FPoint& B) const { return {X+B.X, Y+B.Y, Z+B.Z}; }
		FPoint operator-(const FPoint& B) const { return {X-B.X, Y-B.Y, Z-B.Z}; }
		FPoint operator*(double S) const { return {X*S, Y*S, Z*S}; }
		double Dot(const FPoint& B) const { return X*B.X + Y*B.Y + Z*B.Z; }
		double Size() const { return std::sqrt(Dot(*this)); }
		FPoint Unit() const { const double S = Size(); return S > 1.e-9 ? *this*(1./S) : FPoint{0.,0.,1.}; }
	};

	struct FBed
	{
		double Top = .62;     // where a body settles on the covers
		double Edge = .37;    // from the middle of the mattress to its open side
		double Stand = .67;   // to where they stand beside it
		double Foot = .66;    // as far down as an ankle can lie
		double Side = 1.;     // +1 when the foot of the bed is to the left of someone sitting on its edge
		double Scale = 1.;    // of the person
	};

	struct FPose
	{
		FPoint Pelvis;
		FPoint Ahead, Up;                 // the torso's own axes
		FPoint Knee[2], Ankle[2];         // left, right, in berth space
		FPoint Elbow[2], Wrist[2];        // left, right, in the torso's space from the pelvis: x left, y ahead, z up
	};

	template <int N> double Track(const double (&At)[N], const double (&Value)[N], const double T)
	{
		// Monotone cubic through the keys: no overshoot, so nothing dips through the mattress between them.
		if (T <= At[0]) { return Value[0]; }
		if (T >= At[N-1]) { return Value[N-1]; }
		int I = 0;
		while (T > At[I+1]) { ++I; }
		const auto Slope = [&](int K) { return (Value[K+1]-Value[K])/(At[K+1]-At[K]); };
		const auto Tangent = [&](int K)
		{
			if (K == 0 || K == N-1) { return 0.; }
			const double A = Slope(K-1), B = Slope(K);
			return A*B <= 0. ? 0. : 2.*A*B/(A+B);
		};
		const double H = At[I+1]-At[I], U = (T-At[I])/H, U2 = U*U, U3 = U2*U;
		return (2*U3-3*U2+1)*Value[I] + (U3-2*U2+U)*H*Tangent(I) + (3*U2-2*U3)*Value[I+1] + (U3-U2)*H*Tangent(I+1);
	}

	/** Where the knee must be for a leg of this length to reach from hip to ankle, bending toward Pole. */
	inline FPoint Bend(const FPoint& Hip, FPoint& Ankle, const FPoint& Pole, const double Thigh, const double Shin)
	{
		FPoint Along = Ankle-Hip;
		const double Far = std::min(Along.Size(), (Thigh+Shin)*.995);
		Along = Along.Unit();
		Ankle = Hip + Along*Far;
		const double Down = std::clamp((Thigh*Thigh+Far*Far-Shin*Shin)/(2.*Far), -Thigh, Thigh);
		const FPoint Out = (Pole - Along*Pole.Dot(Along)).Unit();
		return Hip + Along*Down + Out*std::sqrt(std::max(0., Thigh*Thigh-Down*Down));
	}

	/** T runs from 0, on their feet with their back to the berth, to 1, asleep. */
	inline FPose Sample(const FBed& Bed, const double T)
	{
		constexpr double Turn90 = 1.5707963267948966;
		const double Seat = Bed.Top + .1*Bed.Scale;
		const double Stood = .95*Bed.Scale;
		FPose P;
		{
			const double At[] = {0., .12, .24, .36, .62, .86, 1.};
			const double X[] = {0., 0., 0., 0., .02, .05, .06};
			const double Y[] = {Bed.Stand, Bed.Stand-.17, Bed.Edge-.1, Bed.Edge-.11, Bed.Edge-.2, .06, .03};
			const double Z[] = {Stood, Stood-.1, Seat+.01, Seat, Seat+.02, Seat, Seat-.01};
			P.Pelvis = {Track(At, X, T), Track(At, Y, T), Track(At, Z, T)};
		}
		double Yaw, Back;
		{
			// (Leaning forward to sit, as anyone must; then round, and down onto an elbow, and flat.)
			const double At[] = {0., .12, .24, .36, .62, .8, 1.};
			const double Round[] = {0., 0., 0., .06, .86, 1., 1.};
			const double Recline[] = {0., -31., -13., 4., 33., 66., 86.};
			Yaw = Track(At, Round, T)*Turn90;
			Back = Track(At, Recline, T)*Turn90/90.;
		}
		const FPoint Level{std::sin(Yaw), std::cos(Yaw), 0.};
		P.Ahead = Level*std::cos(Back) + FPoint{0.,0.,1.}*std::sin(Back);
		P.Up = FPoint{0.,0.,1.}*std::cos(Back) - Level*std::sin(Back);
		// Seated facing the aisle their left is toward the foot of the bed (or, with Side at -1, their right).
		const FPoint Left{std::cos(Yaw)*Bed.Side, -std::sin(Yaw)*Bed.Side, 0.};
		for (int Limb = 0; Limb < 2; ++Limb)
		{
			const double Sign = Limb == 0 ? 1. : -1.;
			const bool bLeads = Sign*Bed.Side > 0.; // the leg nearer the foot of the bed goes up first
			const double Lag = bLeads ? 0. : .07;
			const double At[] = {0., .24, .37+Lag, .47+Lag, .60+Lag, .80+Lag*.5, 1.};
			const double Way = Sign*Bed.Side*.1;
			const double X[] = {Way, Way*1.15, Way*1.2, bLeads ? .33 : .2, bLeads ? .56 : .47, bLeads ? Bed.Foot : Bed.Foot-.09, bLeads ? Bed.Foot : Bed.Foot-.11};
			const double Y[] = {Bed.Stand-.02, Bed.Stand, Bed.Stand, Bed.Edge+.24, bLeads ? .2 : .34, bLeads ? -.06 : .14, bLeads ? -.07 : .13};
			const double Z[] = {.09, .09, .1, bLeads ? .56 : .5, Bed.Top+.19, Bed.Top+.085, Bed.Top+.075};
			P.Ankle[Limb] = {Track(At, X, T), Track(At, Y, T), Track(At, Z, T)};
			const FPoint Hip = P.Pelvis + Left*(Sign*.092*Bed.Scale) - P.Up*(.02*Bed.Scale);
			// Knees go the way they face, and up once they are lying down.
			const double Lie = std::clamp((T-.4)/.3, 0., 1.);
			const FPoint Pole = Level*(1.-.9*Lie) + FPoint{0.,0.,1.}*(.25+.75*Lie) + Left*(Sign*(.04+.17*Lie));
			P.Knee[Limb] = Bend(Hip, P.Ankle[Limb], Pole, .43*Bed.Scale, .42*Bed.Scale);
			const double Hands[] = {0., .16, .27, .44, .66, .84, 1.};
			// Beside them, down to the edge, a push behind, then folded over the middle.
			const double Ex[] = {.26, .27, .29, .30, .33, .30, .27}, Ey[] = {-.03, -.07, -.12, -.13, -.15, -.03, .02}, Ez[] = {.20, .21, .22, .22, .22, .2, .21};
			const double Wx[] = {.27, .27, .25, .26, .33, .2, bLeads ? .05 : .03}, Wy[] = {.07, .1, .02, -.01, -.2, .12, .17};
			const double Wz[] = {-.05, -.04, -.03, -.02, .02, .13, bLeads ? .14 : .22};
			P.Elbow[Limb] = FPoint{Sign*Track(Hands, Ex, T), Track(Hands, Ey, T), Track(Hands, Ez, T)}*Bed.Scale;
			P.Wrist[Limb] = FPoint{Sign*Track(Hands, Wx, T), Track(Hands, Wy, T), Track(Hands, Wz, T)}*Bed.Scale;
		}
		return P;
	}
}
