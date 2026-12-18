#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace SpaceCheckout
{
	// Kiosk keys share the frame of the authored hand marker. Offsets
	// are in cm. Positive depth runs away from the operator.
	constexpr double Lateral = 11.;
	constexpr double Depth = .2;
	constexpr double Height = 6.;
	constexpr double Cycle = 5.46;

	struct FStroke
	{
		double Press = 0.;
		double Rest = 0.;
		double Outside = 0.;
		double Withdraw = 0.;
		double Lift = 0.;
		double Settle = 0.;
		double Gesture = 0.;
		double SideRest = 0.;
		double DepthRest = 0.;
	};

	struct FTurn
	{
		bool Active = false;
		double Clock = 0.;
		double Waiting = 0.;
		double Arrival = 0.;
		double Beat = 0.;
		double Hold = 0.;
		double Watch = 0.;
		double LastSample = -1.;
		bool Natural = false;
		double Read = 0.;
		double LookRight = 0.;
		FStroke Left;
		FStroke Right;
	};

	inline double Ease(double t)
	{
		const double u = std::clamp(t, 0., 1.);
		return u * u * (3. - 2. * u);
	}

	inline FStroke Stroke(double time, bool right, double waiting)
	{
		// Hesitate on the total, tap to acknowledge, then check the display
		// before the other hand confirms. Leave a short contact plateau.
		double close = 0., press = 0.;
		for (double event : { right ? .59 : 2.37, right ? 1.04 : 3.61, right ? 3.07 : 4.04 })
		{
			const double dt = time - event;
			close = std::max(close, Ease((dt + .42) / .26) * Ease((.43 - dt) / .24));
			press = std::max(press, Ease((dt + .155) / .115) * Ease((.18 - dt) / .115));
		}
		const double drift = std::sin(time * (6.283185307179586 / Cycle) + (right ? 1.72 : 0.));
		close *= 1. - waiting;
		press *= 1. - waiting;
		const double rest = 1. - close;
		return {press, rest, rest * (2.9 + 1.25 * drift + 3.5 * waiting),
			rest * (3. + 1.65 * drift + 2.35 * waiting),
			(1. - press) * (2.1 + rest * (1.25 - .68 * drift))};
	}

	// The two keys are 11 cm either side of centre and 5.8 cm above
	// the stone. Outside the keypad the heel of a hand can settle without
	// covering either the keys or the recessed scanner window.
	constexpr double Worktop = .2-Height;
	constexpr double Pad = .86;

	inline void Welcome(FStroke& key, bool right, const FTurn& turn, uint32_t seed)
	{
		const bool lead = right != ((seed%5u)==2u);
		const double shift = lead ? .225 : .046;
		key.Settle = Ease((turn.Arrival-shift)/.722);
		key.Gesture = lead ? key.Settle*Ease(turn.Hold) : 0.;
		key.SideRest = (lead ? 15.81 : 18.7)+.68*((seed>>(right?9:3))%5u);
		key.DepthRest = (lead ? 2.18 : 4.02)+.63*((seed>>(right?6:1))%4u);
	}

	struct FTip
	{
		double Side, Depth, AboveKey;
	};

	inline FTip Target(const FStroke& key)
	{
		const double a = key.Settle;
		const double clear = 4.*a*(1.-a);
		return {std::lerp(key.Outside,key.SideRest,a)+key.Gesture*3.9,
				std::lerp(-key.Withdraw,key.DepthRest,a)+key.Gesture*1.86,
				std::lerp(.19+key.Lift,Worktop+Pad,a)+clear*4.2+key.Gesture*11.6};
	}

	inline void Advance(FTurn& turn, double dt, uint32_t seed, bool customer, bool natural=true, double inflection=0.)
	{
		if (!turn.Active)
		{
			turn.Active = true;
			turn.Clock = std::fmod(.2341 * (seed % 241u), Cycle);
		}
		const double delta = std::clamp(dt, 0., .20);
		turn.Waiting = std::lerp(turn.Waiting, customer ? 1. : 0., 1. - std::exp(-delta * (customer ? 10. : 6.)));
		const double rate = .905 + .014 * (seed % 15u);
		turn.Clock = std::fmod(turn.Clock + delta * rate * (1. - turn.Waiting), Cycle);
		turn.Right = Stroke(turn.Clock, true, turn.Waiting);
		turn.Left = Stroke(turn.Clock, false, turn.Waiting);
		turn.Natural=natural;
		if (natural)
		{
			// Move the hands one after the other. The reply beat is a
			// small, asymmetric gesture. Pauses in speech bring it to rest.
			turn.Arrival=std::clamp(turn.Arrival+delta*(customer ? 1.59 : -1.76),0.,1.);
			turn.Beat=std::fmod(turn.Beat+delta,3.97);
			const double x=turn.Beat;
			const double arc=Ease((x-.48)/.52)*Ease((2.06-x)/.63);
			const double emphasis=std::clamp(inflection,0.,1.)*arc;
			turn.Hold=std::lerp(turn.Hold,emphasis,1.-std::exp(-delta*6.77));
			Welcome(turn.Left,false,turn,seed);
			Welcome(turn.Right,true,turn,seed);
		}
		// Eyes lead the hand, occasionally leaving the keys to meet a guest.
		turn.Read = (1. - turn.Waiting) * Ease((turn.Clock - .02) / .3) * Ease((4.76 - turn.Clock) / .38);
		const double ahead = std::fmod(turn.Clock + .21, Cycle);
		turn.LookRight = Stroke(ahead, false, 0.).Rest - Stroke(ahead, true, 0.).Rest;
	}
}

