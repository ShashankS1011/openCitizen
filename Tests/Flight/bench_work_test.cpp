#include "../../Source/SpaceGame/Private/SpaceBenchWork.h"
#include <cstdio>
#include <cstdlib>
#include <set>
#include <string>
using namespace SpaceBenchWork;
static int Fails = 0;
static void Check(bool Ok, const char* What, double Value) { if (!Ok) { ++Fails; std::printf("FAIL %s (%.3f)\n", What, Value); } }
int main(int argc, char** argv)
{
	if (argc > 1)
	{
		FRoutine R; const auto P = EPlace(std::atoi(argv[1]));
		for (int I = 0; I < 60*40; ++I) { R.Advance(1/60., P, 7, false); const auto& N = R.Now();
			std::printf("%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,%.3f\n", I/60., N.Left.X, N.Left.Y, N.Left.Z, N.Right.X, N.Right.Y, N.Right.Z, N.Body.Lean, N.Body.Side, N.Body.Turn); }
		return 0;
	}
	for (int P = 1; P <= 5; ++P)
	{
		double Fast = 0., Sharp = 0., Low = 99., Near = 99., Still = 0., Longest = 0.;
		for (std::uint32_t Seed = 0; Seed < 60; ++Seed)
		{
			FRoutine R; FHand Was[2], Prior[2]; int N = 0; Still = 0.;
			for (int I = 0; I < 60*120; ++I)
			{
				const bool Talk = I > 60*50 && I < 60*62;
				R.Advance(1/60., EPlace(P), Seed, Talk);
				const FHand Now[2] = {R.Now().Left, R.Now().Right};
				double Speed = 0.;
				for (int H = 0; H < 2; ++H)
				{
					Low = std::min(Low, Now[H].Z);
					if (N > 0) { const double V = std::hypot(std::hypot(Now[H].X-Was[H].X, Now[H].Y-Was[H].Y), Now[H].Z-Was[H].Z)*60.; Speed = std::max(Speed, V); Fast = std::max(Fast, V); }
					if (N > 1)
					{
						const double AX = Now[H].X-2*Was[H].X+Prior[H].X, AY = Now[H].Y-2*Was[H].Y+Prior[H].Y, AZ = Now[H].Z-2*Was[H].Z+Prior[H].Z;
						Sharp = std::max(Sharp, std::sqrt(AX*AX+AY*AY+AZ*AZ)*3600.);
					}
					Prior[H] = Was[H]; Was[H] = Now[H];
				}
				++N;
				if (Now[0].On > .5 && Now[1].On > .5) { Near = std::min(Near, std::hypot(std::hypot(Now[1].X-Now[0].X, Now[1].Y-Now[0].Y), Now[1].Z-Now[0].Z)); }
				Still = Speed < .2 ? Still+1/60. : 0.;
				if (!Talk) { Longest = std::max(Longest, Still); }
			}
		}
		std::printf("place %d: fastest hand %.0f cm/s, sharpest %.0f cm/s2, lowest %.1f cm, hands no nearer than %.1f cm, longest quiet %.1f s\n", P, Fast, Sharp, Low, Near, Longest);
		Check(Fast < 160., "hand speed", Fast); Check(Sharp < 1800., "hand acceleration", Sharp);
		Check(Low > .4, "through the surface", Low); Check(Near > 7.5, "hands collide", Near);
	}
	// Spoken to, they are at rest within three seconds and stay so.
	for (std::uint32_t Seed = 0; Seed < 200; ++Seed)
	{
		FRoutine R; for (int I = 0; I < 60*20+int(Seed)*7; ++I) { R.Advance(1/60., EPlace::Bench, Seed, false); }
		for (int I = 0; I < 180; ++I) { R.Advance(1/60., EPlace::Bench, Seed, true); }
		Check(std::abs(R.Now().Left.X+20.) < 2.5 && std::abs(R.Now().Body.Lean-.045) < .05, "slow to attend", R.Now().Left.X);
	}
	// Neighbours differ.
	FRoutine A, B; double Apart = 0.;
	for (int I = 0; I < 3600; ++I) { A.Advance(1/60., EPlace::Bench, 11, false); B.Advance(1/60., EPlace::Bench, 12, false); Apart += std::abs(A.Now().Right.X-B.Now().Right.X)/3600.; }
	Check(Apart > 2., "neighbours in step", Apart);
	std::printf(Fails ? "%d failed\n" : "bench work ok\n", Fails);
	return Fails != 0;
}
