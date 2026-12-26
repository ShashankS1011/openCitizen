// The faces people have a reason for: none jumps, each wears off, words keep the mouth. clang++ -std=c++20 -O2 -ISource/SpaceGame/Private -ISource/SpaceGame/Public Tests/Characters/FaceReason.cpp
#include "SpaceFaceReason.h"
#include <cstdio>
using namespace SpaceFaceReason;
static int Wrong = 0;
static void Check(bool bOk, const char* What, double Is) { std::printf("%s %s (%.2f)\n", bOk ? "ok  " : "BAD ", What, Is); Wrong += !bOk; }
int main()
{
	const float Dt = 1.f/30.f;
	double Quick = 0., Startle = 0., Left = 0., Over = 0., Spoken = 0., Longest = 0., Alike = 0.; bool bAll = true;
	for (int K = 0; K < Count; ++K)
	{
		for (int P = 0; P < 60; ++P)
		{
			FFace F; F.Begin(P*911+5); float Was[Parts][2] = {}; double Most = 0., Open = 0.;
			for (int T = 0; T < 600; ++T)
			{
				const bool bOn = T >= 30 && T < 330;
				F.Step(bOn ? All[K].Kind : EFeel::None, .8f, 0.f, 0.f, Dt);
				for (int I = 0; I < Parts; ++I) { for (int S = 0; S < 2; ++S) { (All[K].Kind == EFeel::Fear ? Startle : Quick) = std::max(All[K].Kind == EFeel::Fear ? Startle : Quick, std::abs(double(F.Now[I][S]-Was[I][S]))/Dt); Was[I][S] = F.Now[I][S]; Most = std::max(Most, double(F.Now[I][S])); } }
				if (F.Now[Jaw][0] > .3f) { Open += Dt; }
				if (All[K].Kind == EFeel::Effort && T == 120) { Alike = std::max(Alike, double(std::min(F.Now[BrowDown][0], F.Now[BrowDown][1])/std::max(F.Now[BrowDown][0], F.Now[BrowDown][1]))); }
			}
			bAll &= Most > .12; Over = std::max(Over, Most); Longest = std::max(Longest, Open);
			for (int I = 0; I < Parts; ++I) { Left = std::max(Left, double(std::max(F.Now[I][0], F.Now[I][1]))); }
		}
	}
	Check(bAll, "every reason is seen", 1.); Check(Over < .95, "and none fills a control", Over);
	Check(Quick < 3., "nothing snaps, a second", Quick); Check(Startle < 8., "a fright is quick, no jump, a second", Startle);
	Check(Left < .01, "gone some seconds after", Left); Check(Longest > 1. && Longest < 3.2, "a yawn stands open for, s", Longest);
	Check(Alike < .95, "never the same on both sides", Alike);
	{
		FFace F; F.Begin(3); for (int T = 0; T < 90; ++T) { F.Step(EFeel::Effort, 1.f, 1.f, 0.f, Dt); Spoken = std::max(Spoken, double(F.Mouth)); }
		Check(Spoken < .001, "whoever speaks has the mouth for the words", Spoken); Check(F.Now[BrowDown][0] > .3f, "and the brows still say it", F.Now[BrowDown][0]);
		for (int T = 0; T < 5; ++T) { F.Step(EFeel::Effort, 1.f, 1.f, 1.f, Dt); } Check(F.Now[BrowDown][0] < .001f, "a laugh or a pain has the whole face", F.Now[BrowDown][0]);
	}
	std::printf("%d wrong\n", Wrong); return Wrong;
}
