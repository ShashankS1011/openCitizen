#pragma once

#include "SpaceBodyRig.h"

/**
 * A bag or a tool box hangs from the hand. It was fixed to it like a sixth finger, and tipped and stopped with it. It is a weight below
 * a handle: it comes after the hand when they set off, swings on when they stop, and a leg is in its way on the one side. The grip on
 * the handle takes most of the swing out again within two swings. In world directions, cm; no engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FHang
	{
		bool bFresh = true;
		FV Way{0., 0., -1.}; // from the hand to the weight, one long

		/**
		 * Hand: where it holds the handle. Up: away from the ground. Out: level, from their middle to the hand. Long: from the hand to the bottom of it.
		 * Free: 0 where it cannot swing (it touches the ground, or two hands have it).
		 */
		void Go(const FV& Hand, const FV& Up, const FV& Out, double Long, double Free, double Dt)
		{
			const FV Moved = Hand-Was; Was = Hand;
			if (bFresh || Dt <= 0. || Dt > .12 || Moved.Size() > 60.) { bFresh = false; Way = Up*-1.; Goes = {}; Pace = {}; bPaced = false; return; }
			const FV Now = Moved*(1./Dt), Push = bPaced ? ((Now-Pace)*(Gives/Dt)).Capped(1100.) : FV{};
			Pace = Now; bPaced = true;
			const double L = .62*Long; // (where its weight is)
			constexpr int Parts = 4; const double T = Dt/Parts;
			for (int I = 0; I < Parts; ++I)
			{
				const FV Force = Up*-981.-Push;
				Goes = Goes+(Force-Way*Force.Dot(Way))*(T/L);
				Goes = Goes*std::exp(-(4.6+22.*(1.-Free))*T);
				Way = (Way+Goes*T).Unit(); Goes = Goes-Way*Goes.Dot(Way);
			}
			// The leg, and as far as a wrist lets it.
			const double In = -Way.Dot(Out);
			if (In > Inward) { Way = (Way+Out*(In-Inward)).Unit(); Goes = Goes+Out*std::max(0., -Goes.Dot(Out)); }
			const FV Aside = Way.Across(Up); const double Far = Aside.Size(), Most = Widest*Free+.03;
			if (Far > Most) { Way = (Aside*(Most/Far)-Up*std::sqrt(1.-Most*Most)).Unit(); const FV D = Aside*(1./Far); Goes = Goes-D*std::max(0., Goes.Dot(D)); }
		}

		double Inward = .05, Widest = .42, Gives = .6; // (Gives: how much of what the hand does gets through a grip)

	private:
		FV Was, Pace, Goes; // (Goes: how fast Way turns, a second)
		bool bPaced = false;
	};
}
