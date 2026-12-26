// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Slack.cpp -o /tmp/slack && /tmp/slack
// Arms held out by the jacket fit hang again (SpaceBodySlack.h), and nothing jumps while they do.
#include "SpaceBodySlack.h"
#include <cstdio>
using namespace SpaceBody;

/** Upright, the arms this many radians off to the side. */
static FPose Upright(double Off)
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 92.}};
	for (int I = 1; I < Count; ++I)
	{
		FV To{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.; const FV Down{std::sin(Off)*Side, 0., -std::cos(Off)};
			To = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{16.*Side, 0., 0.} : J == Lower ? Down*28. : J == Hand ? (Down+FV{0., .25, 0.}).Unit()*25. : J == Thigh ? FV{10.*Side, 0., -4.} : J == Calf || J == Foot ? FV{0., 0., -42.}
				: J > Hand && J < Thigh ? (J == Index1 || J == Pinky1 || J == Thumb1 ? FV{0., J == Pinky1 ? -3. : 3., -8.} : FV{0., 0., -2.5}) : FV{0., 8., -3.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, To};
	}
	return P;
}
/** Hips, trunk and thighs as rounded blocks about their own bones, this much wider than a body for what is worn. */
static FShape Dressed(const FPose& P, double Coat)
{
	FShape Shape; const auto Block = [&](int Solid, const FV& Half, const FV& Mid)
	{
		Shape.bHas[Solid] = true; Shape.Mid[Solid] = Mid; Shape.Round[Solid] = Half.Size()+1.;
		for (int I = 0; I < Planes; ++I) { const FV N = Ways().N[I]; Shape.D[Solid][I] = std::hypot(N.X*Half.X, N.Y*Half.Y)+std::abs(N.Z)*Half.Z+N.Dot(Mid); }
	};
	Block(0, {16.+Coat, 11.+Coat, 9.}, {0., 0., 0.}); Block(1, {14.+Coat, 11.+Coat, 9.}, {0., 0., 0.}); Block(2, {15.+Coat, 12.+Coat, 9.}, {0., 0., 0.});
	for (int S = 0; S < 2; ++S)
	{
		Block(5+S, {8.+Coat, 9.+Coat, 21.}, {0., 0., -21.});
		for (int K = 0; K < Stations; ++K) { Shape.Arm[S][0][K] = {5.6-.2*K, 0., 0.}; Shape.Arm[S][1][K] = {4.6-.3*K, 0., 0.}; }
	}
	return Shape;
}
static double Angle(const FPose& P, int S) { const FV U = (P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T).Unit(); return std::asin(U.X*(S ? -1. : 1.))*57.29578; }

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.3f\n", bOk ? "ok " : "BAD", What, V); };
	double Widest = 0., Fastest = 0., Held = 0., Apart = 0., Aimed = 0., Thick = 0.;
	for (const double Coat : {0., 1.5, 3., 7.})
	{
		const FShape Shape = Dressed(Upright(.26), Coat); FSlack A; FInput In; In.Dt = 1.f/30.f; double Was = 0.;
		for (int I = 0; I < 900; ++I)
		{
			for (auto& R : A.Raw) { R[0] = R[1] = .08; }
			In.Hold[0] = I >= 600 && I < 750 ? 1.f : 0.f; // (a hand takes hold of something, and lets go)
			FPose P = Upright(.26); const FPose Old = P; A.Solve(P, Shape, In);
			const double Now = Angle(P, 0); if (I) { Fastest = std::max(Fastest, std::abs(Now-Was)/In.Dt); } Was = Now;
			if (I == 599) { (Coat < 5. ? Widest : Thick) = std::max({Coat < 5. ? Widest : Thick, Now, Angle(P, 1)}); std::printf("    clothes %.1f cm thick: %.1f and %.1f degrees\n", Coat, Now, Angle(P, 1)); }
			if (I == 749) { Held = std::max(Held, (P.B[Of(Hand, 0)].T-Old.B[Of(Hand, 0)].T).Size()); }
			for (int S = 0; S < 2; ++S) { Apart = std::max(Apart, std::abs((P.B[Of(Hand, S)].T-P.B[Of(Upper, S)].T).Size()-(Old.B[Of(Hand, S)].T-Old.B[Of(Upper, S)].T).Size())); }
		}
		// Whoever has a weapon keeps it where it is.
		A.bFresh = true; In = {}; In.Dt = 1.f/30.f; In.Armed = 1.f; FPose P; for (int I = 0; I < 60; ++I) { P = Upright(.26); A.Solve(P, Shape, In); }
		Aimed = std::max(Aimed, std::abs(Angle(P, 0)-.26*57.29578));
	}
	Say(Widest < 12.5, "arms that stood 15 degrees off hang closer, degrees", Widest);
	Say(Thick > Widest, "over a thick coat they stay further out, degrees", Thick);
	Say(Fastest < 60., "and get there softly, degrees a second", Fastest);
	Say(Held < .1, "a hand that holds something is left alone, cm", Held);
	Say(Apart < .01, "no arm grows longer, cm", Apart);
	Say(Aimed < .01, "nor is one with a weapon touched, degrees", Aimed);
	std::printf("%d wrong\n", Bad); return Bad != 0;
}
