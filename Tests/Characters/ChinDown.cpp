// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/ChinDown.cpp -o /tmp/t && /tmp/t
// Nobody stands about looking at the ceiling: a look up is a moment, and longer only at something that is there.
#include "SpaceBodyChin.h"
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
static FPose Back(double By) { FPose P = Stood(); P.B[Head].R = (FQ::Of(FV{By/57.29578, 0., 0.})*P.B[Head].R).Unit(); return P; }
struct FSaw { double At1 = 0., At3 = 0., Fast = 0.; };
template <class F> static FSaw Over(double By, F Set)
{
	FChin C; FInput In; In.Dt = 1.f/30.f; FSaw Out; double Was = By;
	for (int I = 0; I < 90; ++I) { FPose P = Back(By); Set(C, In, P); C.Solve(P, In); const double Is = FChin::Back(P); Out.Fast = std::max(Out.Fast, std::abs(Is-Was)*30.); Was = Is; if (I == 27) { Out.At1 = Is; } if (I == 89) { Out.At3 = Is; } }
	return Out;
}
int main()
{
	const auto None = [](FChin&, FInput&, FPose&) {};
	const FSaw Up = Over(30., None), Little = Over(9., None), Ship = Over(30., [](FChin& C, FInput&, FPose&) { C.Up = 25.; });
	const FSaw Cup = Over(30., [](FChin&, FInput&, FPose& P) { P.B[Of(Hand, 1)].T = P.B[Head].At({9., 14., 0.}); }), Sits = Over(30., [](FChin&, FInput& In, FPose&) { In.Seated = 1.f; });
	std::printf("     30 back: %.1f after .9 s, %.1f after 3 s, at most %.0f deg/s\n", Up.At1, Up.At3, Up.Fast);
	Say(std::abs(Up.At1-30.) < .1, "a look up is let be"); Say(Up.At3 < 13.5 && Up.At3 > 10., "held on, the chin comes down"); Say(Up.Fast < 90., "at the pace of a head");
	Say(std::abs(Little.At3-9.) < .1, "a little is nothing"); Say(std::abs(Ship.At3-30.) < .1, "a ship that is there may be watched");
	Say(std::abs(Cup.At3-30.) < .1, "they may drink"); Say(std::abs(Sits.At3-30.) < .1, "and lean back on a bench");
	return Bad;
}
