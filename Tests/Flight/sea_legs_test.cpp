#include "SpaceSeaLegs.h"

#include <cstdio>
#include <cstdlib>

static void Check(const bool Good, const char* What) { if (!Good) { std::fprintf(stderr, "FAIL  %s\n", What); std::exit(1); } }

int main()
{
	using namespace SpaceSeaLegs;
	FLegs Quiet; FPose P;
	for (int I = 0; I < 300; ++I) { P = Quiet.Step(1./60., 0., 0., .5, .3); }
	Check(!P.Any(), "a steady deck leaves them as they were");

	// Shoved: the deck jumps to their left, so the hips are left behind on the right.
	FPose At[3];
	double MostShift = 0., MostArm = 0., MostSpeed = 0.;
	const int Rates[3] = {20, 60, 144};
	for (int R = 0; R < 3; ++R)
	{
		FLegs Legs; double Was = 0.;
		for (int I = 0; I < Rates[R]*1; ++I)
		{
			const double T = double(I)/Rates[R], Push = 9.*std::exp(-T/.12);
			P = Legs.Step(1./Rates[R], Push, 0., .5, .3);
			if (R > 0) { MostShift = std::max(MostShift, -P.ShiftX); MostArm = std::max(MostArm, std::max(P.ArmL, P.ArmR)); if (I) { MostSpeed = std::max(MostSpeed, std::abs(P.ShiftX-Was)*Rates[R]); } }
			Was = P.ShiftX;
			Check(std::abs(P.ShiftX) <= 8. && P.Drop < 8. && P.Width <= 4.5 && std::abs(P.LeanX) < .18, "never further than legs can carry");
		}
		At[R] = P;
	}
	std::printf("a hard shove: hips %.1f cm, arms %.2f, hips at most %.0f cm/s; a second later %.1f / %.1f / %.1f cm\n", MostShift, MostArm, MostSpeed, At[0].ShiftX, At[1].ShiftX, At[2].ShiftX);
	Check(MostShift > 3. && MostArm > .25 && MostSpeed < 110., "a visible stagger, not a snap");
	Check(std::abs(At[1].ShiftX-At[2].ShiftX) < .6 && std::abs(At[0].ShiftX-At[2].ShiftX) < 1.5, "the same at any frame rate");
	FLegs Legs;
	for (int I = 0; I < 1200; ++I) { P = Legs.Step(1./60., I < 8 ? 9. : 0., 0., .5, .3); }
	Check(std::abs(P.ShiftX) < .05 && P.Drop < .1 && P.ArmL < .01, "and calm again in the end");
	std::puts("Sea legs checks passed");
}
