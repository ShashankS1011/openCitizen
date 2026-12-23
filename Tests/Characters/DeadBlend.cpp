// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/DeadBlend.cpp -o /tmp/t && /tmp/t
#include "SpaceBodyBlend.h"
#include <cstdio>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }
int main()
{
	const double Dt = 1./30.; const std::uint8_t Mine[3] = {1, 1, 1};
	auto Turned = [](double A, double B, double C, FQ* Q) { Q[0] = FQ::Of({A, 0., 0.}); Q[1] = FQ::Of({0., B, 0.}); Q[2] = FQ::Of({0., 0., C}); };
	{
		FBlend D; FQ Q[3]; FV Hip; double Off = 0.;
		for (int I = 0; I < 90; ++I) { const double S = .5*std::sin(I*Dt*6.); Turned(S, S, S, Q); const FQ In = Q[1]; Hip = {0., 0., 95.+S}; D.Go(Q, Mine, 3, Hip, false, Dt); Off = std::max(Off, (Q[1]*In.Inv()).Vec().Size()); }
		Say(D.Begun == 0 && Off < 1.e-9, "quick but steady movement is left alone");
	}
	{
		// A swing of 2 rad/s cut to a pose half a radian on: no frame may turn much faster than the swing and the blend need, and it ends exactly on the new one.
		FBlend D; FQ Q[3], Last; FV Hip; double Most = 0., Back = 0., Was = 0.;
		for (int I = 0; I < 40; ++I)
		{
			const double A = I < 15 ? I*Dt*2. : 1.6; Turned(A, A, A, Q); Hip = {0., 0., I < 15 ? 95. : 88.};
			D.Go(Q, Mine, 3, Hip, false, Dt);
			const double Is = Q[0].Vec().X; if (I) { Most = std::max(Most, (Q[0]*Last.Inv()).Vec().Size()); Back = std::max(Back, Was-Is); } Last = Q[0]; Was = Is;
		}
		Say(D.Begun == 1, "a cut is seen once"); Say(Most < .16, "and hidden"); Say(Back < 1.e-6 && Was <= 1.6+1.e-6, "never past the new pose, never back");
		Say(std::abs(Was-1.6) < 1.e-6 && std::abs(Hip.Z-88.) < 1.e-6, "and it ends on it");
	}
	{
		// More than half a circle away on the short side, and drifting over it: it may not swing back round.
		FBlend D; FQ Q[3], Last; FV Hip; double Most = 0.;
		for (int I = 0; I < 30; ++I) { Turned(I < 8 ? 0. : 3.0+.05*(I-8), 0., 0., Q); D.Go(Q, Mine, 3, Hip, false, Dt); if (I) { Most = std::max(Most, (Q[0]*Last.Inv()).Vec().Size()); } Last = Q[0]; }
		Say(Most < .75, "an elbow on the far side keeps the way it set out on");
	}
	{
		FBlend D; FQ Q[3]; FV Hip; Turned(0., 0., 0., Q); for (int I = 0; I < 4; ++I) { Turned(0., 0., 0., Q); D.Go(Q, Mine, 3, Hip, false, Dt); }
		Turned(.05, .05, .05, Q); D.Go(Q, Mine, 3, Hip, true, Dt); Say(D.Begun == 1 && Q[0].Vec().X < .02, "a small change that is announced is taken over smoothly too");
	}
	return Bad;
}
