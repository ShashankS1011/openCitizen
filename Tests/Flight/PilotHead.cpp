#include "SpacePilotHead.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::head;
	void Check(const bool Good, const char* What) { if (!Good) { std::fprintf(stderr, "FAIL  %s\n", What); std::exit(1); } }
	double Size(const Three& V) { return std::sqrt(V.X*V.X + V.Y*V.Y + V.Z*V.Z); }
}

int main()
{
	State Calm;
	for (int I = 0; I < 600; ++I) { Calm.Step(1./60., {}, {}); }
	Check(Size(Calm.At) == 0. && Size(Calm.Tilt) == 0., "steady flight leaves the view alone");

	// The same half minute of hard flying at three frame rates.
	State End[3];
	const int Rates[3] = {30, 60, 144};
	double Far = 0., Tipped = 0., Fast = 0.;
	for (int R = 0; R < 3; ++R)
	{
		const double Dt = 1./Rates[R];
		for (int I = 0; I < 6*Rates[R]; ++I)
		{
			const double T = I*Dt;
			const Three Was = End[R].At;
			End[R].Step(Dt, {70.*std::sin(T*1.7), 45.*std::sin(T*2.3), 80.*std::sin(T*1.1)}, {3.*std::sin(T*1.9), 1.2*std::sin(T*1.3), .9*std::sin(T*.8)});
			Far = std::max(Far, Size(End[R].At)); Tipped = std::max(Tipped, Size(End[R].Tilt));
			Fast = std::max(Fast, Size({End[R].At.X-Was.X, End[R].At.Y-Was.Y, End[R].At.Z-Was.Z})/Dt);
		}
	}
	std::printf("hard flying: head within %.1f cm and %.1f deg, at most %.0f cm/s\n", Far, Tipped*57.3, Fast);
	Check(Far < 7. && Far > 1.5 && Tipped < .13 && Tipped > .04, "moved, never thrown out of the cockpit view");
	Check(std::abs(End[0].At.X-End[2].At.X) < .5 && std::abs(End[0].Tilt.X-End[2].Tilt.X) < .012, "the same at any frame rate");

	State Back; for (int I = 0; I < 90; ++I) { Back.Step(1./60., {90.,0.,0.}, {}); }
	State Fore; for (int I = 0; I < 90; ++I) { Fore.Step(1./60., {-90.,0.,0.}, {}); }
	Check(Back.At.X < -1. && Back.At.X > -2. && Fore.At.X > 3.5 && Fore.Tilt.Y < -.01, "pressed into the rest, or nodding forward under braking");
	State Right; for (int I = 0; I < 60; ++I) { Right.Step(1./60., {}, {0.,0.,.9}); }
	Check(Right.Tilt.Z > .02, "eyes into the turn");

	// Struck from the right: the hull goes left, the head stays, so it goes right about the cabin and rolls that way.
	State Hit; Hit.Knock({0.,-1.,0.}, 1.);
	double Peak = 0., Lean = 0.;
	for (int I = 0; I < 15; ++I) { Hit.Step(1./60., {}, {}); Peak = std::max(Peak, Hit.At.Y); Lean = std::max(Lean, Hit.Tilt.X); }
	std::printf("a hard knock from the right: %.1f cm, %.1f deg\n", Peak, Lean*57.3);
	Check(Peak > 2. && Lean > .02, "thrown toward the side it came from");
	for (int I = 0; I < 90; ++I) { Hit.Step(1./60., {}, {}); }
	Check(Size(Hit.At) < .05 && Size(Hit.Tilt) < .001, "and settled in a second and a half");

	State Gun; double Shake = 0.;
	for (int I = 0; I < 240; ++I) { if (I % 9 == 0) { Gun.Thump(I % 18 ? 1. : -1., 1.); } Gun.Step(1./60., {}, {}); Shake = std::max(Shake, Size(Gun.At)); }
	std::printf("guns: %.2f cm, %.2f deg\n", Shake, Gun.Tilt.Y*57.3);
	Check(Shake > .1 && Shake < 1.2 && std::abs(Gun.Tilt.Y) < .02, "guns are felt and do not spoil the aim");
	std::puts("Pilot head checks passed");
}
