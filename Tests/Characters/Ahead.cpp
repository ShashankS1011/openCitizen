// A knee that comes in bent the wrong way goes to the front; hip and ankle stay (SpaceBodyAhead.h).
//   clang++ -std=c++20 -O2 -ISource/SpaceGame/Public Tests/Characters/Ahead.cpp -o /tmp/ahead && /tmp/ahead
#include "SpaceBodyAhead.h"
#include <cstdio>
using namespace SpaceBody;
/** A thigh from H to K as the people have it (measured on recorded walkers): on the left its X points up the bone and its Y to the front of the knee, on the right both the other way. */
static FQ Lies(const FV& H, const FV& K, int S)
{
	const FQ Left = FQ::Between({1.,0.,0.}, {0.,0.,1.}); // (the right one is the left one, half round about the line across the hips)
	return (FQ::Between({0.,0.,-1.}, (K-H).Unit())*(S ? FQ{1., 0., 0., 0.}*Left : Left)).Unit();
}
int main()
{
	int Bad = 0;
	for (int S = 0; S < 2; ++S) { const FQ Q = Lies({0.,0.,90.}, {0.,0.,48.}, S); const double W = S ? -1. : 1.; Bad += (Q.Turn({1.,0.,0.})-FV{0.,0.,W}).Size() > 1.e-6 || (Q.Turn({0.,1.,0.})-FV{0.,W,0.}).Size() > 1.e-6; }
	for (const double Bend : {-19., -9., -2., 0., 5., 40.}) for (const double Fore : {-30., 0., 30.})
	{
		FPose P; for (int S = 0; S < 2; ++S)
		{
			const double X = S ? -9. : 9., B = Bend/57.29578, W = Fore/57.29578; const FV H{X, 0., 90.}, K = H+FV{0., std::sin(W+.5*B), -std::cos(W+.5*B)}*42., F = K+FV{0., std::sin(W-.5*B), -std::cos(W-.5*B)}*42.;
			P.B[Of(Thigh, S)] = {Lies(H, K, S), H}; P.B[Of(Calf, S)].T = K; P.B[Of(Foot, S)].T = F; P.B[Of(Ball, S)].T = F+FV{0., 14., -7.};
		}
		const FPose Was = P; const bool bDid = FAhead::Solve(P);
		for (int S = 0; S < 2; ++S)
		{
			Bad += (P.B[Of(Foot, S)].T-Was.B[Of(Foot, S)].T).Size() > 1.e-9 || (P.B[Of(Thigh, S)].T-Was.B[Of(Thigh, S)].T).Size() > 1.e-9 || FAhead::Behind(P, S) > .1;
			Bad += std::abs((P.B[Of(Calf, S)].T-P.B[Of(Thigh, S)].T).Size()-42.) > 1.e-6 || std::abs((P.B[Of(Foot, S)].T-P.B[Of(Calf, S)].T).Size()-42.) > 1.e-6;
			Bad += ((P.B[Of(Ball, S)].T-P.B[Of(Foot, S)].T)-FV{0., 14., -7.}).Size() > 1.e-6;
		}
		Bad += Bend > 0. && bDid; Bad += Bend < 0. && !bDid;
	}
	// (No step where the leg goes through straight: a tenth of a degree more in, no more than that out.)
	double Knee = 0., Most = 0.;
	for (int I = 0; I <= 400; ++I)
	{
		const double B = (I-200)*.1/57.29578; FPose P;
		for (int S = 0; S < 2; ++S) { const FV H{0., 0., 90.}, K = H+FV{0., std::sin(.5*B), -std::cos(.5*B)}*42.; P.B[Of(Thigh, S)] = {Lies(H, K, S), H}; P.B[Of(Calf, S)].T = K; P.B[Of(Foot, S)].T = K+FV{0., -std::sin(.5*B), -std::cos(.5*B)}*42.; P.B[Of(Ball, S)].T = P.B[Of(Foot, S)].T+FV{0., 14., -7.}; }
		FAhead::Solve(P); if (I) { Most = std::max(Most, std::abs(P.B[Of(Calf, 0)].T.Y-Knee)); } Knee = P.B[Of(Calf, 0)].T.Y;
	}
	Bad += Most > .05;
	std::printf("knees ahead: %s\n", Bad ? "FAILED" : "ok");
	return Bad;
}
