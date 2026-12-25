// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Palm.cpp -o /tmp/palm && /tmp/palm
// A hand on the hip lies on the clothes, whatever the outfit (SpaceBodyPalm.h): not off them, not in them, bones keep their length, it comes and goes without a jump.
#include "SpaceBodyPalm.h"
#include <cstdio>
using namespace SpaceBody;

/** Upright, the left hand beside the hip, Off cm further out than the hip bone's own side, fingers bent inward. */
static FPose Beside(double Off)
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 95.}};
	for (int I = 1; I < Count; ++I)
	{
		FV To{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			To = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{14.*Side, 0., 0.} : J == Lower ? FV{8.*Side, -4., -25.} : J == Hand ? FV{-4.*Side, 8., -23.} : J == Thigh ? FV{10.*Side, 0., -4.}
				: J == Ball ? FV{0., 14., -6.} : J > Hand && J < Thigh ? ((J-Thumb1)%3 ? FV{-1.6*Side, 1.5, -2.2} : FV{-2.*Side, 1.5*((J-Thumb1)/3)-3., -8.}) : FV{0., 0., -42.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, To};
	}
	const FX H = P.B[Of(Hand, 0)]; MoveHand(P, 0, {H.R, H.T+FV{Off, 0., 0.}});
	return P;
}

int main()
{
	int Wrong = 0; const auto Say = [&](bool bGood, const char* What, double Is) { if (!bGood) { ++Wrong; std::printf("WRONG: %s (%.2f)\n", What, Is); } };
	FInput In; In.Dt = 1.f/30.f; In.To[0] = std::uint8_t(SpaceDaily::EFrame::Hip); In.T[0] = 1.f; In.OnBody[0] = 1.f;
	double Deep = 1.e9, Deeper = 1.e9, Leap = 0.;
	for (const char* Name : {"SKM_Orbital_crew_averagemale", "SKM_Orbital_transit_averagemale", "SKM_Orbital_fitter_averagemale"})
	{
		const FShape Shape = ShapeOf(Name);
		for (double Off : {0., 2., 4., 7.})
		{
			const FPose Was = Beside(Off); FPalm Palm; FPose P, Last;
			for (int I = 0; I < 60; ++I)
			{
				P = Was; In.OnBody[0] = I < 4 || I > 45 ? 0.f : 1.f; Palm.Solve(P, Shape, In);
				if (I) { Leap = std::max(Leap, (P.B[Of(Hand, 0)].T-Last.B[Of(Hand, 0)].T).Size()); } Last = P;
				if (I != 40) { continue; }
				for (int B = Of(Middle1, 0); B <= Of(Middle3, 0); ++B) { Deep = std::min(Deep, FPalm::Cloth(Was, Shape, Was.B[B].T).Out); Deeper = std::min(Deeper, FPalm::Cloth(P, Shape, P.B[B].T).Out); }
				for (int B = Of(Lower, 0); B <= Of(Pinky3, 0); ++B) { const double Long = (P.B[B].T-P.B[Above(B)].T).Size()-(Was.B[B].T-Was.B[Above(B)].T).Size(); Say(std::abs(Long) < .02, "a bone changed its length", Long); }
			}
			Say((P.B[Of(Hand, 0)].T-Was.B[Of(Hand, 0)].T).Size() < 1.e-6, "the hand did not come back to the pose", 0.);
		}
	}
	Say(Deeper > Deep+1. && Deeper > -1.2, "fingers still in the clothes", Deeper); Say(Leap < 3., "the hand jumps, cm a frame", Leap);
	{ FInput Bag = In; Bag.OnBody[0] = 1.f; Bag.Item[0] = 1; const FPose Was = Beside(-10.); FPose P = Was; FPalm Palm; Palm.Solve(P, ShapeOf("SKM_Orbital_crew_averagemale"), Bag); Say((P.B[Of(Hand, 0)].T-Was.B[Of(Hand, 0)].T).Size() < 1.e-9, "a hand with something in it was moved", 0.); }
	std::printf("deepest finger %.1f, then %.1f cm; most in a frame %.2f cm; %d wrong\n", Deep, Deeper, Leap, Wrong);
	return Wrong != 0;
}
