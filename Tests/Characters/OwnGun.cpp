// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/OwnGun.cpp -o /tmp/owngun && /tmp/owngun
// Through their own eyes a raised weapon is where the aim put it, whatever the body behind it is still doing.
#include "SpaceBodyGun.h"
#include "SpaceBodyFeet.h"
#include <cstdio>
using namespace SpaceBody;

/** Somebody upright with arms that hang a little bent, feet Toe radians round to their left. */
static FPose Upright(const double Toe = 0.)
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 88.}};
	for (int I = 1; I < Count; ++I)
	{
		FV Off{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			Off = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{14.*Side, 0., 0.} : J == Lower ? FV{3.*Side, -4., -26.} : J == Hand ? FV{0., 7., -23.} : J == Thigh ? FV{10.*Side, 0., -4.} : J == Calf ? FV{0., 5., -40.} : J == Foot ? FV{0., -5., -39.} : J == Ball ? FV{0., 13., -3.} : FV{0., 1., -3.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, Off};
	}
	for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, {(FQ::Of(FV{0., 0., Toe})*P.B[Of(Foot, S)].R).Unit(), P.B[Of(Foot, S)].T}); }
	return P;
}

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.4f\n", bOk ? "ok " : "BAD", What, V); };
	// Hands before the chest as the aim has them; the body still bent, turned and lower.
	FPose Aim = Upright(); for (int S = 0; S < 2; ++S) { ReachTo(Aim, S, {FQ::Of(FV{.3, .2, S ? .5 : -.5}), {S ? -4. : 6., S ? 28. : 44., 138.}}); }
	const int R = Of(Hand, 1), L = Of(Hand, 0);
	double Off = 0., Other = 0., Turned = 0., Bones = 0.;
	for (int I = 0; I < 40; ++I)
	{
		FPose P = Upright(); const double A = I/39.;
		TurnFrom(P, Spine1, FQ::Of(FV{-.7*A, .3*A, .9*A})); for (FX& B : P.B) { B.T += FV{4.*A, -9.*A, -14.*A}; }
		FInput In; In.Dt = 1.f/30.f; In.Armed = In.Aim = In.Link = 1.f; In.bOwnEyes = 1;
		FOwnGun().Solve(P, Aim, In);
		Off = std::max(Off, (P.B[R].T-Aim.B[R].T).Size()); Other = std::max(Other, (P.B[L].T-Aim.B[L].T).Size()); Turned = std::max(Turned, (P.B[R].R*Aim.B[R].R.Inv()).Unit().Vec().Size()*57.3);
		for (int B = 1; B < Count; ++B) { Bones = std::max(Bones, std::abs((P.B[B].T-P.B[Above(B)].T).Size()-(Aim.B[B].T-Aim.B[Above(B)].T).Size())); }
	}
	Say(Off < .03, "raised: the hand with the weapon is off by cm", Off); Say(Turned < .05, "and turned by degrees", Turned); Say(Other < .05, "the hand on the fore-end, cm", Other); Say(Bones < .05, "no bone is longer, cm", Bones);
	// Raised, it is there from the first frame, however little the aim is up yet; lowered, the body takes it back evenly, and down it is none of this solve's business.
	double Step = 0., Late = 0.; FV Last; FOwnGun Gun;
	for (int I = 0; I <= 120; ++I)
	{
		FPose P = Upright(); FInput In; In.Dt = 1.f/60.f; In.Armed = 1.f; In.Aim = I <= 60 ? I/60.f : (120-I)/60.f; In.bOwnEyes = 1; const FPose Was = P;
		Gun.Solve(P, Aim, In);
		if (I == 0 || I == 120) { Say((P.B[R].T-Was.B[R].T).Size() < 1.e-6, "lowered: left alone, cm", (P.B[R].T-Was.B[R].T).Size()); }
		if (I > 0 && I <= 60) { Late = std::max(Late, (P.B[R].T-Aim.B[R].T).Size()); }
		if (I > 60) { Step = std::max(Step, (P.B[R].T-Last).Size()); }
		Last = P.B[R].T;
	}
	Say(Late < .03, "on the way up: behind the aim by cm", Late);
	Say(Step < 2.6, "lowered over sixty frames: cm in the quickest", Step);
	{ FPose P = Upright(); const FPose Was = P; FInput In; In.Armed = In.Aim = 1.f; FOwnGun().Solve(P, Aim, In); Say((P.B[R].T-Was.B[R].T).Size() < 1.e-6, "seen from outside: left alone, cm", (P.B[R].T-Was.B[R].T).Size()); }
	return Bad;
}
