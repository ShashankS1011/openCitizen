// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Hang.cpp -o /tmp/hang && /tmp/hang
#include "SpaceBodyHang.h"
#include <cstdio>
using namespace SpaceBody;

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.2f\n", bOk ? "ok " : "BAD", What, V); };
	const auto Deg = [](double R) { return R*57.29578; };
	double After[3] = {};
	for (int K = 0; K < 3; ++K)
	{
		// Stands 1 s, walks 3 s at 130 cm/s with an arm that goes 8 cm to and fro, and stops within a third of a second.
		const double Dt = K == 0 ? 1./30. : K == 1 ? 1./60. : 1./120.;
		FHang H; double Y = 0., Stand = 0., Walk = 0., Least = 9., Stop = 0., Late = 0., In = 0.; FV Last = H.Way; double Fast = 0.;
		for (double T = 0.; T < 7.; T += Dt)
		{
			const double V = T < 1. ? 0. : T < 4. ? std::min(1., (T-1.)/.4)*130. : std::max(0., 1.-(T-4.)/.33)*130.; Y += V*Dt;
			const double Arm = 8.*std::sin(6.283*(T-1.)*.95)*(V/130.);
			H.Go({24.+.6*std::sin(12.*T)*(V/130.), Y+Arm, 60.+1.2*std::sin(12.*T)*(V/130.)}, {0.,0.,1.}, {1.,0.,0.}, 34., 1., Dt);
			const double Along = Deg(std::atan2(H.Way.Y, -H.Way.Z));
			if (T < 1.) { Stand = std::max(Stand, std::abs(Along)); } else if (T > 2. && T < 4.) { Walk = std::max(Walk, Along); Least = std::min(Least, Along); }
			else if (T > 4. && T < 5.) { Stop = std::max(Stop, Along); } else if (T > 6.5) { Late = std::max(Late, std::abs(Along)); }
			In = std::max(In, Deg(-H.Way.X)); if (T > .1) { Fast = std::max(Fast, Deg((H.Way-Last).Size())/Dt); } Last = H.Way;
		}
		After[K] = Stop;
		if (K == 0)
		{
			Say(Stand < .01, "degrees while they stand", Stand); Say(Walk > 3. && Walk < 24. && Least < -3. && Least > -24., "degrees forward while they walk", Walk);
			Say(Stop > 6. && Stop < 25., "swings on when they stop", Stop); Say(Late < 1., "and hangs still two and a half seconds later", Late);
			Say(In < 3.2, "into the leg at most", In); Say(Fast < 260., "degrees a second at most", Fast);
		}
	}
	Say(std::abs(After[0]-After[2]) < 5., "degrees between 30 and 120 pictures a second", After[0]-After[2]);
	FHang H; for (int I = 0; I < 40; ++I) { H.Go({24.+I*4., 0., 60.}, {0.,0.,1.}, {1.,0.,0.}, 34., 0., 1./30.); }
	Say(Deg(std::acos(-H.Way.Z)) < 2., "degrees on the ground or in two hands", Deg(std::acos(-H.Way.Z)));
	H.Go({9000., 0., 60.}, {0.,0.,1.}, {1.,0.,0.}, 34., 1., 1./30.);
	Say(H.Way.Z < -.9999, "straight down after a leap", H.Way.Z);
	std::puts(Bad ? "NOT WELL" : "all well");
	return Bad;
}
