// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/FightLegs.cpp -o /tmp/fightlegs && /tmp/fightlegs
#include "SpaceFightLegs.h"
#include <cstdio>
#include <cstring>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }

/** Somebody on their right side: the ground is to the right of them, and the left leg is above the right one by this much, and crosses it by that. */
static FPose Lies(double Above, double Cross)
{
	FPose P;
	for (int S = 0; S < 2; ++S)
	{
		const double X = S ? -9. : 9., Foot1 = S ? -9.+Cross : -9.+Above;
		P.B[Of(Thigh, S)] = {FQ{}, {X, 0., 92.}}; P.B[Of(Calf, S)] = {FQ{}, {S ? X : X-3., 12., 52.}}; P.B[Of(Foot, S)] = {FQ{}, {Foot1, S ? -4. : 0., 12.}}; P.B[Of(Ball, S)] = {FQ{}, {Foot1, S ? 9. : 13., 5.}};
	}
	return P;
}
int main()
{
	const FV Up{1., 0., 0.}; const double Floor = -15., Dt = 1./30.;
	const auto Lack = [](const FPose& P) { const auto M = FLegsOff::Nearest(P); return M.Near-M.Far; };
	{
		FLegsOff L; FPose P = Lies(16., 0.); const FPose Own = P; bool bMoved = false;
		for (int I = 0; I < 30; ++I) { P = Own; bMoved |= L.Solve(P, Up, Floor, Dt); }
		Say(!bMoved && !std::memcmp(&P, &Own, sizeof(P)), "legs that are clear of each other are left alone, bit for bit");
	}
	{
		FLegsOff L; FPose P = Lies(2., 0.); std::printf("     %.1f cm too near\n", Lack(P)); const FPose Own = P;
		for (int I = 0; I < 30; ++I) { P = Own; L.Solve(P, Up, Floor, Dt); }
		std::printf("     %.1f cm too near after a second, the lower foot %.1f cm over the ground\n", Lack(P), P.B[Of(Foot, 1)].T.Dot(Up)-Floor);
		Say(Lack(P) < 1., "the upper leg lies on the lower one"); Say(P.B[Of(Foot, 1)].T.Dot(Up)-Floor > 5.5, "and presses it into nothing");
		bool bLong = true; for (int S = 0; S < 2; ++S) { bLong &= std::abs((P.B[Of(Calf, S)].T-P.B[Of(Thigh, S)].T).Size()-(Own.B[Of(Calf, S)].T-Own.B[Of(Thigh, S)].T).Size()) < .01 && std::abs((P.B[Of(Foot, S)].T-P.B[Of(Calf, S)].T).Size()-(Own.B[Of(Foot, S)].T-Own.B[Of(Calf, S)].T).Size()) < .01; }
		Say(bLong, "no leg gets longer or shorter");
	}
	{
		// One leg swings through the other and back: no leap of what is added to it.
		FLegsOff L; double Most = 0.; FV Was[2];
		for (int I = 0; I < 120; ++I)
		{
			FPose P = Lies(10.*std::cos(I*.12), 0.); const FPose Own = P; L.Solve(P, Up, Floor, Dt);
			for (int S = 0; S < 2; ++S) { const FV Off = P.B[Of(Foot, S)].T-Own.B[Of(Foot, S)].T; if (I) { Most = std::max(Most, (Off-Was[S]).Size()/Dt); } Was[S] = Off; }
		}
		std::printf("     what is added changes by %.0f cm/s at most\n", Most); Say(Most < 220., "and nothing leaps where they pass");
	}
	std::printf("%s\n", Bad ? "FAILED" : "all right"); return Bad;
}
