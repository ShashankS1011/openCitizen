// One gesture a turn at most, from its beginning, softly. clang++ -std=c++20 -O2 -ISource/SpaceGame/Public Tests/Characters/TalkHands.cpp
#include "SpaceBodyTalk.h"
#include <cstdio>
static int Wrong = 0;
static void Check(bool bOk, const char* What, double Is) { std::printf("%s %s (%.2f)\n", bOk ? "ok  " : "BAD ", What, Is); Wrong += !bOk; }
int main()
{
	const float Dt = 1.f/30.f; int Turns = 0, With = 0, Twice = 0, Middle = 0; double Quick = 0., Most = 0., Left = 0., Snap = 0.;
	for (unsigned P = 1; P < 200; ++P)
	{
		SpaceBody::FTalkHands H; float Was = 0.f, At = 0.f; bool bTurnWas = false; int Begun = 0;
		for (int F = 0; F < 3000; ++F)
		{
			const bool bTurn = (F/105)%2 == 0;
			if (bTurn && !bTurnWas) { ++Turns; With += Begun > 0; Twice += Begun > 1; Begun = 0; } bTurnWas = bTurn;
			H.Step(bTurn, P%3 == 0, 3.2f, 2.8f, P*97u, Dt);
			if (H.Weight > 0.f && Was <= 0.f) { ++Begun; Middle += H.Time > .2f; }
			else if (H.Weight > .02f && H.Time < At-.001f) { Snap += 1.; }
			Quick = std::max(Quick, double(std::abs(H.Weight-Was)/Dt)); Most = std::max(Most, double(H.Weight)); Was = H.Weight; At = H.Time;
		}
		for (int F = 0; F < 60; ++F) { H.Step(false, false, 3.2f, 2.8f, P, Dt); } Left = std::max(Left, double(H.Weight));
	}
	Check(double(With)/Turns > .45 && double(With)/Turns < .72, "this share of the turns has a gesture", double(With)/Turns);
	Check(Twice == 0, "none has two", Twice); Check(Middle == 0, "none begins in the middle", Middle); Check(Snap == 0., "none jumps back while it is seen", Snap);
	Check(Quick < 2.6, "it comes and goes softly, a second", Quick); Check(Most <= .91, "never at full size", Most); Check(Left < .001, "gone when nobody speaks", Left);
	std::printf("%d wrong\n", Wrong); return Wrong;
}
