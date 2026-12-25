// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/CalmHead.cpp -o /tmp/t && /tmp/t
// A head rolled on the shoulder by a captured stand is left a little of it, turning is left alone; and a body that takes the place of another goes on from its arms.
#include "SpaceBodyNeck.h"
#include "SpaceBodyPace.h"
#include <cstdio>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }
/** Upright: trunk, neck and head one above the other, bones along +Z, faces along +Y. */
static FPose Stood()
{
	const FQ Up = FQ::Between({1., 0., 0.}, {0., 0., 1.}); FPose P;
	const FV Face = Up.Turn({0., 1., 0.}); const FQ R = (FQ::Between(Face, {0., 1., 0.})*Up).Unit();
	for (int I = 0; I < Count; ++I) { P.B[I] = {R, {0., 0., 95.+I*8.}}; }
	for (int S = 0; S < 2; ++S) { const double X = S ? -18. : 18.; for (const EBone B : {Collar, Upper, Lower, Hand}) { P.B[Of(B, S)] = {R, {X, 0., B == Collar || B == Upper ? 140. : B == Lower ? 112. : 88.}}; } }
	return P;
}
static void Roll(FPose& P, FV By) { const FQ Q = FQ::Of(By*(1./57.29578)); P.B[Head].R = (Q*P.B[Head].R).Unit(); }
static double Lean(const FPose& P) { return 57.29578*std::acos(std::clamp(P.B[Head].R.Turn({1., 0., 0.}).Z, -1., 1.)); }
int main()
{
	const auto After = [](FV By, float Calms) { FNeck N; FInput In; In.Dt = 1.f/30.f; FPose P; for (int I = 0; I < 30; ++I) { P = Stood(); Roll(P, By); N.Calms = Calms; N.Solve(P, In); } return P; };
	std::printf("     40 deg to the side: %.1f left; 40 back: %.1f; 40 down: %.1f; 5 to the side: %.1f\n", Lean(After({0., 40., 0.}, 1.f)), Lean(After({40., 0., 0.}, 1.f)), Lean(After({-40., 0., 0.}, 1.f)), Lean(After({0., 5., 0.}, 1.f)));
	Say(Lean(After({0., 40., 0.}, 1.f)) < 14., "the shoulder is not laid on"); Say(Lean(After({40., 0., 0.}, 1.f)) < 16., "nor the ceiling looked at");
	const double Down = Lean(After({-40., 0., 0.}, 1.f)); Say(Down > 24. && Down < 33., "their own feet may be"); Say(std::abs(Lean(After({0., 5., 0.}, 1.f))-5.) < .2, "a little is left alone");
	Say(std::abs(Lean(After({0., 40., 0.}, 0.f))-40.) < 1., "and so is everybody else");
	FV Tall; const FPose T = After({0., 0., 35.}, 1.f); Say(std::abs(std::abs(FNeck::TurnOf(T, Tall)*57.29578)-35.) < 1., "turning stays");
	// The distant body had the arm down; the near one has a sack on the shoulder in its first frame.
	const FPose Old = Stood(); FPose New = Old; const FQ Bent = FQ::Of(FV{-110., 0., 0.}*(1./57.29578)); New.B[Of(Upper, 0)].R = (Bent*New.B[Of(Upper, 0)].R).Unit();
	const auto First = [&](bool bFrom)
	{
		FPace F; FInput In; In.Dt = 1.f/30.f; if (bFrom) { F.From(Old); }
		FPose P = New; F.Solve(P, In); const double Went = 57.29578*(Old.B[Of(Upper, 0)].R.Inv()*P.B[Of(Upper, 0)].R).Unit().Vec().Size(); int N = 1;
		for (; N < 60 && (New.B[Of(Upper, 0)].R.Inv()*P.B[Of(Upper, 0)].R).Unit().Vec().Size() > .02; ++N) { P = New; F.Solve(P, In); }
		return std::pair{Went, N};
	};
	std::printf("     the arm goes %.0f deg in the first frame without, %.0f with it, and is there after %d\n", First(false).first, First(true).first, First(true).second);
	Say(First(false).first > 100., "without it the arm is up at once"); Say(First(true).first < 32., "with it, it goes there"); Say(First(true).second < 12, "within .4 s");
	return Bad;
}
