#pragma once

#include <algorithm>
#include <cmath>

// Nobody is at full pace from one frame to the next, or stops dead. Where people go is decided in steps like that; the body follows on a
// spring, a tenth of a second of its way behind: it gets under way, and it runs out over the last step, always over ground they have
// already been on, and comes to rest where it was to stop. And who is sent to and fro on one spot stands. No engine types (Tests/Characters/Coast.cpp).
namespace SpaceBody
{
	inline double Length(double V) { return std::abs(V); }
	template <typename V> double Length(const V& A) { return A.Size(); }

	/** Nobody walks off backwards: how much of their pace they may go at, by how far they still have to turn (degrees) and how fast they go (cm/s). */
	inline double MayGo(double Left, double Going)
	{
		const double Way = std::clamp((Going-20.)/60., 0., 1.), Free = 45.+25.*Way, None = 85.+40.*Way;
		const double T = std::clamp((None-Left)/(None-Free), 0., 1.);
		return T*T*(3.-2.*T);
	}

	/**
	 * Setting off at a run: cm/s after Dt, from Was towards Wants. Our captured people take .41 to .70 s until they run; told the whole speed at
	 * once, somebody was at 2.8 m/s after a fifth of a second. (Stops are as hard as in the captures as they are, and are left alone.)
	 */
	inline double Gather(double Was, double Wants, double Dt)
	{
		constexpr double Hard = 760.;
		return Wants <= Was ? Wants : std::min(Wants, std::max(Was, 0.)+Hard*std::max(Dt, 0.));
	}

	template <typename V> struct TCoast
	{
		V Off{}, Speed{}, Told{}, Drift{}; // cm and cm/s
		double Busy = 0., Held = 0.;       // how fast they have been going whichever way, and how much of it led nowhere

		/** Now: how fast their place goes. Share: 0 where the body has to be exactly there. */
		void Go(const V& Now, double Share, double Dt)
		{
			if (Dt <= 0. || Dt > .5) { *this = {}; Told = Now; return; }
			constexpr double Rate = 5.2, Behind = .1;
			const double Lately = 1.-std::exp(-4.*Dt);
			Drift = Drift+(Now-Drift)*Lately; Busy += (Length(Now)-Busy)*Lately;
			const double T = Busy > 4. ? std::clamp((Length(Drift)/Busy-.2)/.3, 0., 1.) : 1.;
			Held = Share*(1.-T*T*(3.-2.*T));
			Speed = Speed-(Now-Told)*Share; Told = Now;
			const V Goal = Now*(-Behind*Share*(1.-Held));
			const double R = Share < .5 ? 14. : Rate*(1.-.65*Held), E = std::exp(-R*Dt);
			const V Gap = Off-Goal, C = Speed+Gap*R;
			Off = Goal+(Gap+C*Dt)*E;
			Speed = (Speed-C*(R*Dt))*E;
		}
		/** How fast the legs have to go. */
		V Goes() const { return (Told+Speed)*(1.-Held); }
	};
}
