// A small turn on the spot is taken by the hips, a large one by the feet, and a stop is walked out before either (SpaceBodyLittle.h).
#include "SpaceBodyLittle.h"
#include "SpacePlayerStride.h"
#include "SpaceGait.h"
#include <cstdio>
#include <cstdlib>
#include <cmath>

namespace
{
	int Bad = 0;
	void Check(bool bGood, const char* What) { if (!bGood) { ++Bad; std::printf("FAILED: %s\n", What); } }

	struct FSeen { int Lifts = 0; bool bTurnTake = false; double StopCutAt = 9., End[2] = {}; };

	/** Somebody comes to a stand (or stands) and comes round by Angle at Fast rad/s, from Begins on. */
	FSeen Run(double Angle, double Fast, bool bStops, double Begins)
	{
		using namespace SpacePlayerStride;
		constexpr double Dt = 1./30.;
		FSeen Seen; FState State; SpaceGait::FTurn Turn; SpaceBody::FLittle Little;
		Turn.bQuick = true;
		double Phase = .1, Speed = bStops ? 125. : 0., Gone = 0., Stop = 0.;
		bool bUp[2] = {};
		for (double T = 0.; T < 4.; T += Dt)
		{
			const double Now = bStops && T > .5 ? std::max(0., Speed-600.*Dt) : Speed;
			const double Yaw = T > Begins && Gone < std::abs(Angle) ? std::min(std::abs(Angle)-Gone, Fast*Dt) : 0.;
			Little.Advance(Dt, std::abs(Angle)-Gone, Yaw/Dt);
			FFrame In;
			In.Dt = Dt; In.Travel = Now*Dt; In.Yaw = Yaw; In.Speed = Now < 4. ? 0. : Now; In.Desired = In.Speed; In.Pushing = !bStops || T <= .5; In.Forward = 1.;
			if (Now < 16. && !bStops) { In.Pushing = false; }
			In.FeetStay = Little.Small();
			if (Little.Known()) { In.StopHolds = SpaceBody::FLittle::Stood; }
			const FSample Out = State.Advance(In, 156., Phase);
			if (Out.Stops()) { Stop = Out.Elapsed; }
			if (Out.Turns()) { if (!Seen.bTurnTake && Stop > 0.) { Seen.StopCutAt = Stop; } Seen.bTurnTake = true; }
			Turn.Gives = Little.Small() ? SpaceBody::FLittle::Little : 0.;
			if (Now < 14.) { Turn.Advance(Dt, Yaw); }
			for (int S = 0; S < 2; ++S) { const bool bIs = Turn.Lift[S] > 1.; Seen.Lifts += bIs && !bUp[S]; bUp[S] = bIs; Seen.End[S] = Turn.Yaw[S]; }
			Speed = Now; Gone += Yaw;
		}
		return Seen;
	}
}

int main()
{
	const double Deg = 3.141592653589793/180.;
	for (const bool bNew : {false, true})
	{
		SpaceBody::bTurnSettles = bNew;
		const FSeen Small = Run(12.*Deg, 1.4, false, .5), Large = Run(90.*Deg, 2., false, .5), Walks = Run(16.*Deg, 1.2, true, .6), Round = Run(80.*Deg, 2., true, .6);
		std::printf("%s: 12 degrees %d lifts, 90 degrees %d, stop and 16 degrees %d, stop and 80 degrees %d (stop left at %.2f s)\n", bNew ? "now " : "was ", Small.Lifts, Large.Lifts, Walks.Lifts, Round.Lifts, Round.StopCutAt);
		if (!bNew) { Check(Small.Lifts > 0 && Small.bTurnTake, "without it a small turn steps, or this test shows nothing"); Check(Round.StopCutAt < .3, "without it the stop is cut off"); continue; }
		Check(Small.Lifts == 0 && !Small.bTurnTake, "twelve degrees need no step");
		Check(Walks.Lifts == 0 && !Walks.bTurnTake, "nor do sixteen after a stop");
		Check(std::abs(Small.End[0]) <= SpaceBody::FLittle::Little && std::abs(Small.End[1]) <= SpaceBody::FLittle::Little, "the hips give no more than they may");
		Check(Large.Lifts >= 2 && Large.bTurnTake, "a quarter turn is stepped");
		Check(std::abs(Large.End[0]) < .2 && std::abs(Large.End[1]) < .2, "and the feet come all the way with it");
		Check(Round.StopCutAt >= SpaceBody::FLittle::Stood, "the stop is walked out first");
		// Corrections one after the other add up under the feet, and at last they follow.
		SpaceGait::FTurn Turn; Turn.bQuick = true; Turn.Gives = SpaceBody::FLittle::Little;
		int Lifts = 0; bool bUp = false; double Most = 0.;
		for (int I = 0; I < 600; ++I) { Turn.Advance(1./30., I%60 < 6 ? 1.*Deg : 0.); const bool bIs = std::max(Turn.Lift[0], Turn.Lift[1]) > 1.; Lifts += bIs && !bUp; bUp = bIs; Most = std::max({Most, std::abs(Turn.Yaw[0]), std::abs(Turn.Yaw[1])}); }
		std::printf("sixty degrees in ten corrections: %d lifts, feet at most %.0f degrees off\n", Lifts, Most/Deg);
		Check(Lifts >= 2 && Most < 28.*Deg, "corrections that add up are followed");
	}
	// Where nobody knows how far it goes (the player), all is as it was.
	SpaceBody::bTurnSettles = true;
	SpaceBody::FLittle Unknown; Unknown.Advance(.03, -1., 1.);
	Check(!Unknown.Small() && !Unknown.Known(), "an unknown turn is a large one");
	if (!Bad) { std::puts("little turns: ok"); }
	return Bad ? 1 : 0;
}
