// c++ -std=c++20 -O2 -I Source/SpaceGame/Public Tests/Characters/Lies.cpp -o /tmp/lies && /tmp/lies
#include "SpaceBodyLies.h"
#include <cstdio>
using namespace SpaceBody;

// Somebody sitting slumped, a forearm through their own thigh: it comes to lie beside it, softly, stays there, and a free arm is left alone.
int main()
{
	int Bad = 0;
	const auto Say = [&](bool Ok, const char* What, double Is) { std::printf("%s  %s: %.2f\n", Ok ? "ok" : "BAD", What, Is); Bad += !Ok; };
	FShape Shape; // a thigh as a box about its own bone, and arms of an ordinary thickness
	const int Leg = [&] { for (int S = 0; S < Solids; ++S) { if (BoneOf(S) == Of(Thigh, 1)) { return S; } } return 0; }();
	for (int S = 0; S < Solids; ++S) { Shape.bHas[S] = S == Leg; Shape.Round[S] = 30.; Shape.Mid[S] = {}; for (int I = 0; I < Planes; ++I) { const FV N = Ways().N[I]; Shape.D[S][I] = std::abs(N.X)*8.+std::abs(N.Y)*22.+std::abs(N.Z)*8.; } }
	for (auto& Side : Shape.Arm) for (auto& Part : Side) for (auto& At : Part) { At.R = 4.5; }
	FPose P; for (FX& B : P.B) { B = {FQ{}, FV{0., 0., 30.}}; }
	P.B[Spine4].T = {0., 0., 55.}; P.B[Of(Thigh, 1)].T = {-10., 25., 22.};
	for (int S = 0; S < 2; ++S) { const double X = S ? -18. : 18.; P.B[Of(Upper, S)].T = {X, 0., 60.}; P.B[Of(Lower, S)].T = {X, -4., 32.}; for (int I = Of(Hand, S); I <= Of(Pinky3, S); ++I) { P.B[I].T = {S ? -2. : 30., 18., 20.}; } P.B[Of(Middle1, S)].T += FV{0., 7., -3.}; }
	const auto Deep = [&](const FPose& Q) { FAround B(Q, Shape); B.Within({}, 1.e3); double Most = 0.; const FV E = Q.B[Of(Lower, 1)].T, W = Q.B[Of(Hand, 1)].T; for (int I = 0; I <= 10; ++I) { Most = std::max(Most, B.Depth(E+(W-E)*(I/10.), 3.7)); } return Most; };
	for (double Hz : {10., 30., 60.})
	{
		FLies L; FPose Q, Was; double Fast = 0., Still = 0., Other = 0.;
		for (int F = 0; F < 4*Hz; ++F)
		{
			Q = P; L.Solve(Q, Shape, {0., 0., 1.}, 12., 1./Hz);
			if (F) { const double D = (Q.B[Of(Hand, 1)].T-Was.B[Of(Hand, 1)].T).Size()*Hz; Fast = std::max(Fast, D); if (F > 3*Hz) { Still = std::max(Still, D); } }
			Other = std::max(Other, (Q.B[Of(Hand, 0)].T-P.B[Of(Hand, 0)].T).Size()); Was = Q;
		}
		Say(Deep(P) > 6., "how deep it was, cm", Deep(P)); Say(Deep(Q) < 3., "and is", Deep(Q));
		Say(Fast < 130., "the hand at its fastest, cm/s", Fast); Say(Still < 1., "at rest after three seconds, cm/s", Still); Say(Other < .01, "the free arm moved, cm", Other);
		Say(Q.B[Of(Hand, 1)].T.Z > 11., "the hand above the ground (at 12)", Q.B[Of(Hand, 1)].T.Z);
	}
	return Bad;
}
