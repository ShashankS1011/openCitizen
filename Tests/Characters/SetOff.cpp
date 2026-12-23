// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/SetOff.cpp -o /tmp/setoff && /tmp/setoff
// From a stand into a walk that is mixed in over a fifth of a second: neither foot may slide over the floor.
#include "SpaceBodyPlant.h"
#include <cstdio>
using namespace SpaceBody;

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.2f\n", bOk ? "ok " : "BAD", What, V); };
	constexpr double Dt = 1./30.;
	double Slid[2] = {}, Fast = 0., Left = 0.;
	for (const bool bNew : {false, true})
	{
		FPlant Plant; Plant.bSetsOff = bNew; FV Was[2]; double Y = 0.; double Low[2] = {};
		for (int F = 0; F < 75; ++F)
		{
			const double T = F*Dt-.6, Speed = std::clamp(T*360., 0., 110.), In = std::clamp(T/.2, 0., 1.); Y += Speed*Dt;
			FInput I; I.Dt = float(Dt); I.Speed = float(Speed); I.World[1] = float(Y); I.WorldTurn[3] = 1.f;
			FPose P;
			for (int S = 0; S < 2; ++S)
			{
				// (A walk of 110 cm a stride: each foot half the time on the ground and going back under them there.)
				const double Phase = std::fmod(std::max(T, 0.)/1.+.5*S+.2, 1.); const bool bDown = Phase < .55;
				const double Along = bDown ? 30.-110.*Phase : -30.5+60.5*(Phase-.55)/.45, High = bDown ? 0. : 9.*std::sin(3.14159*(Phase-.55)/.45);
				const FV Ball0{S ? -9. : 9., (1.-In)*(S ? 4. : -4.)+In*Along, 2.4+In*High};
				P.B[Of(Ball, S)] = {FQ{}, Ball0}; P.B[Of(Foot, S)] = {FQ{}, Ball0+FV{0., -13., 6.}};
			}
			Plant.Solve(P, P, I, false);
			for (int S = 0; S < 2; ++S)
			{
				const FV Ball0 = Plant.Goal[S].At(FV{0., 13., -6.})+FV{0., Y, 0.};
				if (F > 2 && T < .45) { if (Ball0.Z < 2.9 && Was[S].Z < 2.9) { Low[S] += std::hypot(Ball0.X-Was[S].X, Ball0.Y-Was[S].Y); } if (bNew) { Fast = std::max(Fast, (Ball0-Was[S]).Size()/Dt); } }
				if (bNew && F == 74) { Left = std::max(Left, (Ball0-FV{0., Y, 0.}-P.B[Of(Ball, S)].T).Size()); }
				Was[S] = Ball0;
			}
		}
		Slid[bNew] = std::max(Low[0], Low[1]);
	}
	Say(Slid[0] > 8., "cm slid over the floor before", Slid[0]);
	Say(Slid[1] < 3., "and now", Slid[1]);
	Say(Fast < 480., "cm/s the fastest foot", Fast);
	Say(Left < 3., "cm from the walk two seconds later", Left);
	std::puts(Bad ? "NOT WELL" : "all well");
	return Bad;
}
