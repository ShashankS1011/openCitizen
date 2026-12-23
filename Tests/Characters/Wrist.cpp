// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Wrist.cpp -o /tmp/wrist && /tmp/wrist
#include "SpaceBodyWrist.h"
#include "SpaceBodyPace.h"
#include <cstdio>
using namespace SpaceBody;

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.1f\n", bOk ? "ok " : "BAD", What, V); };
	FPose Was; for (int I = 1; I < Count; ++I) { Was.B[I] = Was.B[Above(I)]*FX{FQ{}, {0., 0., 5.}}; }
	const int H = Of(Hand, 0), L = Of(Lower, 0), Tip = H+2;
	const FQ Rest = FQ::Of({.1, .5, -.2});
	FWrist Wrist; FPace Pace; FInput In; In.Dt = 1.f/30.f;
	double Fastest = 0., Furthest = 0., Flat = 0., Loose = 0.; FPose Then;
	// As a magazine change asks for it: round past half a turn within a few frames, held there on both sides of it, and straight back.
	const double Asked[] = {60., 60., 90., 130., 170., 185., 175., 190., 178., 183., 170., 120., 60., 30., 10., 5., 5., 5., 5., 5.};
	for (int K = 0; K < 20; ++K)
	{
		FPose P = Was; const double A = Asked[K]/57.29578;
		const FX Old = P.B[H]; const FQ To = P.B[L].R*FQ{std::sin(.5*A), 0., 0., std::cos(.5*A)}*Rest;
		for (int I = H; I < Of(Thigh, 0); ++I) { P.B[I] = FX{To, Old.T}*Old.To(P.B[I]); }
		const FPose Given = P;
		Wrist.Solve(P, 0, Rest, 1.);
		Loose = std::max(Loose, std::abs((P.B[Tip].T-P.B[H].T).Size()-(Given.B[Tip].T-Given.B[H].T).Size()));
		const FQ Q = (P.B[L].R.Inv()*P.B[H].R*Rest.Inv()).Unit(); Furthest = std::max(Furthest, Q.Vec().Size()*57.29578);
		if (K < 2) { Flat = std::max(Flat, (Given.B[H].R.Inv()*P.B[H].R).Unit().Vec().Size()*57.29578); }
		Pace.Solve(P, In);
		if (K) { Fastest = std::max(Fastest, ((Then.B[L].R.Inv()*Then.B[H].R).Unit().Inv()*(P.B[L].R.Inv()*P.B[H].R)).Unit().Vec().Size()*57.29578*30.); }
		Then = P;
	}
	Say(Flat < 1.e-6, "a turn within reach is left alone, degrees", Flat);
	Say(Furthest < 94.1, "never further than a wrist goes, degrees", Furthest);
	Say(Fastest < 861., "nor faster than a wrist, degrees a second", Fastest);
	Say(Loose < 1.e-9, "the fingers stay on the hand, cm", Loose);
	FWrist Off; FPose P = Was; P.B[H].R = P.B[L].R*FQ{1., 0., 0., 0.}*Rest; const FQ Q = P.B[H].R; Off.Solve(P, 0, Rest, 0.);
	Say((Q.Inv()*P.B[H].R).Unit().Vec().Size() < 1.e-9, "nothing outside a magazine change", 0.);
	std::puts(Bad ? "SOMETHING IS WRONG" : "all well"); return Bad;
}
