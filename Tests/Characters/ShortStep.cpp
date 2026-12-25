// c++ -std=c++20 -O2 -I Source/SpaceGame/Public Tests/Characters/ShortStep.cpp -o /tmp/shortstep && /tmp/shortstep
#include "SpaceBodyShort.h"
#include <cstdio>
using namespace SpaceBody;

int main()
{
	int Bad = 0;
	const auto Say = [&](bool Ok, const char* What, double Is, double Was) { std::printf("%s  %s: %.2f (before %.2f)\n", Ok ? "ok" : "BAD", What, Is, Was); Bad += !Ok; };
	for (double Hz : {30., 60.}) for (double Far : {20., 45., 90., 200.})
	{
		const double Dt = 1./Hz; double Left[2] = {Far, Far}, V[2] = {}, Top[2] = {}, Jolt[2] = {}, T[2] = {};
		for (int K = 0; K < 2; ++K) while (Left[K] > 6. && T[K] < 9.)
		{
			const double New = std::min(K ? 26.+1.9*Left[K] : ShortStep(Left[K], V[K], 128., 1., Dt), 128.);
			if (T[K] < .2) { Jolt[K] = std::max(Jolt[K], New); }
			V[K] = New; Top[K] = std::max(Top[K], New); Left[K] -= New*Dt; T[K] += Dt;
		}
		std::printf("%.0f cm at %.0f frames\n", Far, Hz);
		Say(T[0] < 9., "there after, s", T[0], T[1]); Say(Jolt[0] < 30., "pace in the first fifth of a second", Jolt[0], Jolt[1]);
		Say(Far > 50. || Top[0] < 78., "fastest", Top[0], Top[1]); Say(V[0] < 45., "pace on arriving", V[0], V[1]);
	}
	// From a walk they go on at that pace; the way behind them they do not take backwards at a walk.
	Say(ShortStep(300., 128., 128., 1., 1./30.) > 127., "out of a walk", ShortStep(300., 128., 128., 1., 1./30.), 128.);
	double V = 0.; for (int I = 0; I < 90; ++I) { V = ShortStep(150., V, 128., -.9, 1./30.); } Say(V < 6., "with their back to it", V, 128.);
	V = 0.; for (int I = 0; I < 90; ++I) { V = ShortStep(40., V, 128., -.9, 1./30.); } Say(V > 30. && V < 65., "a short step back", V, 102.);
	// Out of somebody's way they go sideways or backwards, and keep looking at those they talk to.
	V = 0.; double Gone = 0., Time = 0.; for (; Gone < 82. && Time < 9.; Time += 1./30.) { V = ShortStep(88.-Gone, V, 128., -.9, 1./30., true); Gone += V/30.; }
	Say(Time < 3. && !LooksAhead(88., -.9, true) && LooksAhead(88., -.9), "a step and a half back in company, s", Time, 9.);
	return Bad;
}
