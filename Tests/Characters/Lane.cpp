// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Lane.cpp -o /tmp/lane && /tmp/lane
// Whoever runs among people touches none of them, whether they stand alone, in a pair, cross the way or come towards them, and is not thrown about by it.
#include "SpaceBodyLane.h"
#include <cstdio>
#include <vector>
using namespace SpaceBody;

struct FOne { double X, Y, VX = 0., VY = 0.; };
struct FSeen { double Near = 1.e9, Off = 0., Swings = 0.; };

static FSeen Run(std::vector<FOne> All, double Speed, double Dt, double WallAt = 1.e9)
{
	FSeen Out; FLane Lane; double X = 0., Y = 0., Aside = 0., Way = 0.;
	for (double T = 0.; T < 4.; T += Dt)
	{
		std::vector<FInTheWay> In; for (FOne& O : All) { O.X += O.VX*Dt; O.Y += O.VY*Dt; if (std::abs(O.X-X) < 420.) { In.push_back({O.X-X, O.Y-Y, O.VX, O.VY}); } Out.Near = std::min(Out.Near, std::hypot(O.X-X, O.Y-Y)); }
		const double Want = Lane.Choose(In.data(), int(In.size()), Speed, Dt);
		// (As ASpaceNpc::Jostle: 900 cm/s2.)
		Aside += std::clamp(Want-Aside, -900.*Dt, 900.*Dt);
		if (Y+Aside*Dt > WallAt) { Lane.Blocked(1.); Aside = 0.; } else { Y += Aside*Dt; }
		X += Speed*Dt; Out.Off = std::max(Out.Off, std::abs(Y));
		if (Aside*Way < -20.*20.) { ++Out.Swings; } if (std::abs(Aside) > 20.) { Way = Aside; }
	}
	return Out;
}

int main()
{
	int Bad = 0; const auto Check = [&](const char* What, FSeen S, double Near, double Off, double Swings = 1.) { const bool bOk = S.Near >= Near && S.Off <= Off && S.Swings <= Swings; Bad += !bOk; if (!bOk) { std::printf("WRONG %s: %.0f cm from somebody, %.0f cm off the way, %.0f swings\n", What, S.Near, S.Off, S.Swings); } };
	for (double Dt : {1./20., 1./30., 1./60., 1./120.}) { for (double Speed : {230., 340., 520.})
	{
		for (double Y : {-50., -30., 0., 10., 45.}) { Check("one who stands", Run({{600., Y}}, Speed, Dt), 48., 115.); }
		Check("two, one on each side", Run({{600., -30.}, {620., 32.}}, Speed, Dt), 48., 150.);
		Check("two with room between them", Run({{600., -75.}, {600., 75.}}, Speed, Dt), 60., 20.);
		Check("one behind the other", Run({{500., 5.}, {720., -40.}}, Speed, Dt), 48., 130.);
		Check("somebody coming", Run({{900., 8., -130., 0.}}, Speed, Dt), 48., 115.);
		Check("somebody crossing", Run({{600., -180., 0., 100.}}, Speed, Dt), 48., 150.);
		Check("a wall on the near side", Run({{600., -10.}}, Speed, Dt, 25.), Speed > 400. ? 22. : 36., 130., 3.); // (to the wall, and back past them)
		Check("nobody", Run({{600., 150.}}, Speed, Dt), 100., .1);
	} }
	std::printf(Bad ? "%d wrong\n" : "A runner goes round people\n", Bad); return Bad != 0;
}
