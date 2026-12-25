// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/HandWay.cpp -o /tmp/handway && /tmp/handway
// A pose that leaps from the grip to the belt: the hand goes there straight and past the body, no joint is faster than a joint, bones keep their length, and it arrives (SpaceBodyPace.h).
#include "SpaceBodyPace.h"
#include "SpaceBodyFeet.h"
#include <cstdio>
using namespace SpaceBody;

static FPose Stands()
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 92.}};
	for (int I = 1; I < Count; ++I)
	{
		FV To{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			To = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{14.*Side, 0., 0.} : J == Lower ? FV{4.*Side, -5., -26.} : J == Hand ? FV{0., 12., -22.} : J == Thigh ? FV{10.*Side, 0., -4.} : J == Ball ? FV{0., 14., -6.} : J > Hand && J < Thigh ? FV{0., 1., -2.5} : FV{0., 0., -42.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, To};
	}
	return P;
}
/** The left hand to a place from the hips, the elbow low. */
static FPose Hands(const FV& At, double Roll)
{
	FPose P = Stands(); const FV Root = P.B[Of(Upper, 0)].T, To = P.B[Pelvis].T+At; const double Lu = (P.B[Of(Lower, 0)].T-Root).Size(), Lf = (P.B[Of(Hand, 0)].T-P.B[Of(Lower, 0)].T).Size();
	const double Far = std::min((To-Root).Size(), Lu+Lf-.5); const FV Dir = (To-Root).Unit(); const double Along = (Lu*Lu+Far*Far-Lf*Lf)/(2.*Far);
	LayArm(P, 0, Root+Dir*Along+(FV{.6, -.3, -1.}).Across(Dir).Unit()*std::sqrt(std::max(0., Lu*Lu-Along*Along)), Root+Dir*Far, FQ::Of(Dir*Roll));
	return P;
}

int main()
{
	int Wrong = 0; const auto Say = [&](bool bGood, const char* What, double Is) { if (!bGood) { ++Wrong; std::printf("WRONG: %s (%.2f)\n", What, Is); } };
	const FV Places[][2] = {{{-30., 45., 52.}, {33., 8., 8.}}, {{33., 8., 8.}, {-30., 45., 52.}}, {{30., 35., 50.}, {-25., 50., 60.}}, {{34., -20., 20.}, {-20., 40., 40.}}};
	for (const auto& Two : Places) for (bool bWay : {false, true})
	{
		FPace Pace; Pace.bHandWay = bWay; FInput In; In.Dt = 1.f/30.f;
		const FPose A = Hands(Two[0], 0.), B = Hands(Two[1], 1.); const FV From = A.B[Of(Hand, 0)].T, To = B.B[Of(Hand, 0)].T, Way = (To-From).Unit();
		FPose Last = A; double Off = 0., Fast = 0., Near = 1.e9; int Took = -1;
		for (int I = 0; I < 40; ++I)
		{
			FPose P = I < 3 ? A : B; Pace.Solve(P, In);
			const FV Is = P.B[Of(Hand, 0)].T; Off = std::max(Off, (Is-From).Across(Way).Size()); Near = std::min(Near, std::hypot(Is.X, Is.Y));
			if (I) { for (int J = Of(Upper, 0); J <= Of(Hand, 0); ++J) { Fast = std::max(Fast, (Last.B[Above(J)].To(Last.B[J]).R.Inv()*P.B[Above(J)].To(P.B[J]).R).Unit().Vec().Size()*57.29578*30./FPace::Most(J)); } }
			for (int J = Of(Lower, 0); J <= Of(Pinky3, 0); ++J) { Say(std::abs((P.B[J].T-P.B[Above(J)].T).Size()-(B.B[J].T-B.B[Above(J)].T).Size()) < .02, "a bone changed its length", J); }
			if (Took < 0 && I >= 3 && (Is-To).Size() < .5) { Took = I-2; }
			Last = P;
		}
		std::printf("%s: %.0f cm to go, %.1f cm off the straight way, %.0f cm from the middle at the least, there after %d frames, fastest joint %.2f of what it can\n", bWay ? "along its way" : "each joint    ", (To-From).Size(), Off, Near, Took, Fast);
		if (bWay) { Say(Fast < 1.02, "a joint too fast", Fast); Say(Took > 0 && Took < 16, "does not arrive", Took); Say(Near > 20., "through the body", Near); }
	}
	std::printf("%d wrong\n", Wrong); return Wrong != 0;
}
