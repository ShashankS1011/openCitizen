// The way on foot round a ship (Source/SpaceGame/Public/SpaceHullWay.h).
// clang++ -std=c++20 -ISource/SpaceGame/Public Tests/Characters/HullWay.cpp -o /tmp/hullway && /tmp/hullway
#include "SpaceHullWay.h"

#include <cstdio>
#include <random>

using namespace SpaceHullWay;

static Shape Both(std::vector<P> Half) { Shape Out; for (P A : Half) { Out.push_back(A); Out.push_back({A.X, -A.Y}); } return Around(Out); }

int main()
{
	// A fighter with a long nose and swept wings, a big ship, and a box.
	const Shape Ships[] = {Both({{7.5, 0.}, {3., 1.1}, {-1., 5.6}, {-4., 6.8}, {-6.5, 2.}}), Both({{31., 0.}, {20., 6.}, {0., 11.}, {-24., 9.}}), Both({{5., 3.}, {-5., 3.}})};
	std::mt19937 Dice(7);
	int Bad = 0, Gone = 0, Straight = 0, Within = 0;
	double Worst = 0.;
	for (const Shape& Hull : Ships)
	{
		const Shape In = Grown(Hull, .5), Out = Grown(Hull, .85);
		double Reach = 0.;
		for (const P& Each : Out) { Reach = std::max(Reach, std::hypot(Each.X, Each.Y)); }
		std::uniform_real_distribution<double> At(-1.5*Reach, 1.5*Reach);
		for (int I = 0; I < 200000; ++I)
		{
			const P A{At(Dice), At(Dice)}, B{At(Dice), At(Dice)};
			if (Depth(In, A) > 0.)
			{
				// Out of her: the nearest way, and really out.
				const P E = Edge(Out, A);
				Bad += Depth(In, E) > 0.; ++Within;
				continue;
			}
			if (Depth(In, B) > 0.) { continue; }
			if (!Crosses(In, A, B)) { ++Straight; continue; }
			++Gone;
			Shape Way = Round(Out, A, B);
			Way.push_back(B);
			P Last = A; double Long = 0.; bool bThrough = false;
			for (const P& Each : Way) { bThrough |= Crosses(In, Last, Each); Long += Far(Last, Each); Last = Each; }
			if (bThrough || Way.size() < 2) { if (++Bad < 6) { std::printf("through her: from %.2f %.2f to %.2f %.2f by %zu\n", A.X, A.Y, B.X, B.Y, Way.size()-1); } }
			Worst = std::max(Worst, Long-Far(A, B));
		}
	}
	std::printf("straight %d, round her %d, out of her %d, wrong %d, longest detour %.1f m\n", Straight, Gone, Within, Bad, Worst);
	return Bad != 0;
}
