// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/StepTo.cpp -o /tmp/t && /tmp/t
// A step out of a stand and into it again ends where they meant to go, facing where they meant to look; and what nobody was filmed doing is left to others.
#include "SpaceBodyStride.h"
#include <cstdio>
#include <vector>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }
/** 1.5 s: half a second of standing, so far to the side and so far round, and standing again. One foot after the other. */
static FStrideTake Made(int Clip, double X, double Y, double Round)
{
	FStrideTake T; T.Kind = EStride::Step; T.Clip = Clip;
	for (int I = 0; I <= 45; ++I)
	{
		const auto Part = [&](double From, double To) { const double T = std::clamp((I/30.-From)/(To-From), 0., 1.); return T*T*(3.-2.*T); };
		const double A = Part(.2, 1.2), L = Part(.25, .7), R = Part(.75, 1.2); T.Root.push_back({X*A, Y*A, Round*A});
		FStance S; const double C = std::cos(-Round*A), N = std::sin(-Round*A);
		for (int F = 0; F < 2; ++F) { const double G = F ? R : L, Gx = X*(G-A)+(F ? -9. : 9.)*std::cos(Round*G), Gy = Y*(G-A)+(F ? -9. : 9.)*std::sin(Round*G); S.Foot[F][0] = Gx*C-Gy*N; S.Foot[F][1] = Gx*N+Gy*C; }
		T.Feet.push_back(S);
	}
	T.Measure(); return T;
}
int main()
{
	const std::vector<FStrideTake> All = {Made(0, 40., 0., 0.), Made(1, -40., 0., 0.), Made(2, 40., 0., 1.)};
	const auto Goes = [&](FSpot To, FSpot& Is)
	{
		FStride S; S.Taste = .4; S.Slants = .62; S.Stretch = 1.42; S.Own = 1.; FWanted W; W.Kind = EStride::Step; W.To = To; Is = {};
		if (!S.Choose(All, W, 13.)) { return -1; }
		for (int I = 0; I < 200 && !S.Done(); ++I) { const FSpot D = S.Step(1./30.); const double C = std::cos(Is.Turn), N = std::sin(Is.Turn); Is = {Is.X+D.X*C-D.Y*N, Is.Y+D.X*N+D.Y*C, Is.Turn+D.Turn}; }
		return S.Take->Clip;
	};
	FSpot Is; const auto Off = [&](FSpot To) { return std::hypot(Is.X-To.X, Is.Y-To.Y)+20.*std::abs(Is.Turn-To.Turn); };
	for (const FSpot To : {FSpot{40., 0., 0.}, FSpot{52., 8., 0.}, FSpot{32., -6., .15}}) { const int Clip = Goes(To, Is); std::printf("     to %.0f %.0f: clip %d, %.2f off\n", To.X, To.Y, Clip, Clip < 0 ? 0. : Off(To)); Say(Clip == 0 && Off(To) < 1., "to the left, and there"); }
	{ const FSpot To{-45., 0., 0.}; Say(Goes(To, Is) == 1 && Off(To) < 1., "to the right, and there"); }
	{ const FSpot To{40., 0., 1.}; Say(Goes(To, Is) == 2 && Off(To) < 1., "round on the way, where that was filmed"); }
	Say(Goes({0., 40., 0.}, Is) < 0, "not ahead by a side step"); Say(Goes({110., 0., 0.}, Is) < 0, "nor three times as far"); Say(Goes({-40., 0., -1.}, Is) < 0, "nor round the other way");
	return Bad;
}
