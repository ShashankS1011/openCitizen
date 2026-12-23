// Six who set out as a knot down a passage two metres wide: do they come apart, and does nobody stand still? (SpacePassBy::Follows)
//   clang++ -std=c++20 -O2 -ISource/SpaceGame/Public Tests/Characters/Knot.cpp -o /tmp/knot && /tmp/knot
#include "SpacePassBy.h"
#include <cstdio>
#include <random>
#include <vector>
int main()
{
	std::mt19937 Dice(7); std::uniform_real_distribution<double> U(0., 1.);
	int Knots = 0, Stood = 0; double Least = 1e9, Spread = 0., Before = 0.;
	const int Runs = 400;
	for (int Run = 0; Run < Runs; ++Run)
	{
		struct FOne { double X, Y, Pace, Keeps = 1., Gone = 0.; std::uint32_t Id; };
		std::vector<FOne> All;
		for (int I = 0; I < 6; ++I) { All.push_back({150.*U(Dice), 200.*U(Dice)-100., 100.+30.*U(Dice), 1., 0., std::uint32_t(84000+Dice()%4000)}); }
		const auto Near2 = [&] { int N = 0; for (auto& A : All) { for (auto& B : All) { N += &A != &B && std::hypot(A.X-B.X, A.Y-B.Y) < 100.; } } return N/2; };
		Before += Near2();
		for (double T = 0.; T < 15.; T += .05)
		{
			std::vector<double> Goes;
			for (auto& A : All)
			{
				std::vector<SpacePassBy::FNear> Near;
				for (auto& B : All) { if (&A != &B) { Near.push_back({B.Id, B.X-A.X, B.Y-A.Y, B.Pace*B.Keeps, 0.}); } }
				const double Want = SpacePassBy::Follows(A.Id, A.Pace, Near.data(), int(Near.size()));
				A.Keeps += std::clamp(Want-A.Keeps, -.025, .025);
				Goes.push_back(A.Pace*A.Keeps);
			}
			for (int I = 0; I < 6; ++I) { All[I].X += Goes[I]*.05; All[I].Gone += Goes[I]*.05; Least = std::min(Least, Goes[I]); Stood += Goes[I] < 30.; }
		}
		const int N = Near2(); Knots += N > 1; Spread += N;
	}
	std::printf("pairs closer than a metre: %.1f at first, %.2f after fifteen seconds; still a knot %d of %d; slowest %.0f cm/s, stood %d\n", Before/Runs, Spread/Runs, Knots, Runs, Least, Stood);
	return Stood || Knots > Runs/20;
}
