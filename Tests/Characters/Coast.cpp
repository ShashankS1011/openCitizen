// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Coast.cpp -o /tmp/coast && /tmp/coast
#include "SpaceBodyCoast.h"
#include <algorithm>
#include <vector>
#include <cstdio>
int main()
{
	int Bad = 0;
	for (const double Pace : {60., 130., 340., 420.}) for (const double Dt : {1./60., 1./30., .1})
	{
		SpaceBody::TCoast<double> C; double Place = 0., Body = 0., Past = 0., Most = 0., Back = 0., To90 = -1., Rest = -1., Was = 0., End = 0.;
		for (double T = 0.; T < 5.; T += Dt)
		{
			const double Told = T > .5 && T < 3. ? Pace : 0.;
			Place += Told*Dt; C.Go(Told, 1., Dt); Body = Place+C.Off;
			const double V = (Body-Was)/Dt; Was = Body;
			if (To90 < 0. && V > .9*Pace) { To90 = T-.5; }
			if (T >= 3.) { End = Place; Past = std::max(Past, Body-Place); if (Rest < 0. && V < .05*Pace) { Rest = T-3.; } Back = std::min(Back, V); }
			Most = std::max(Most, Place-Body);
		}
		const bool Ok = Past < .02*Pace+.5 && Most < .13*Pace && std::abs(Body-End) < .1 && To90 < .5 && Rest < .6;
		Bad += !Ok;
		std::printf("%s pace %3.0f at %2.0f a second: up to it in %.2f s, behind %.0f cm, at rest after %.2f s, past the place %.1f cm, back at %.0f cm/s\n", Ok ? "ok " : "BAD", Pace, 1./Dt, To90, Most, Rest, Past, -Back);
	}
	// Pushed off their spot and walking back to it, over and over: the legs stand and the body hardly stirs.
	{
		SpaceBody::TCoast<double> C; double Place = 0., Lo = 1.e9, Hi = -1.e9, Legs = 0.; const double Dt = 1./30.;
		for (int I = 0; I < 180; ++I)
		{
			const double Told = I%8 == 0 ? 115. : I%8 == 4 ? -115. : 0.;
			Place += Told*Dt; C.Go(Told, 1., Dt);
			if (I > 60) { Lo = std::min(Lo, Place+C.Off); Hi = std::max(Hi, Place+C.Off); Legs = std::max(Legs, std::abs(C.Goes())); }
		}
		const bool Ok = Hi-Lo < 2.2 && Legs < 12.;
		Bad += !Ok;
		std::printf("%s to and fro on the spot (3.8 cm): the body stirs %.1f cm, the legs go %.0f cm/s\n", Ok ? "ok " : "BAD", Hi-Lo, Legs);
	}
	// Setting off at a run, as in the captured starts: .41 to .70 s until they have nine tenths of it.
	for (const double Pace : {260., 347., 420., 560.}) for (const double Dt : {1./60., 1./30.})
	{
		double To90[2], Hard[2];
		for (int Old = 0; Old < 2; ++Old)
		{
			SpaceBody::TCoast<double> C; double Told = 0., Place = 0., Was = 0.; To90[Old] = -1.; Hard[Old] = 0.; std::vector<double> V;
			for (double T = 0.; T < 2.; T += Dt)
			{
				Told = Old ? Pace : SpaceBody::Gather(Told, Pace, Dt); Place += Told*Dt; C.Go(Told, 1., Dt);
				V.push_back((Place+C.Off-Was)/Dt); Was = Place+C.Off; const size_t N = V.size(), K = size_t(.1333/Dt+.5);
				if (To90[Old] < 0. && V.back() > .9*Pace) { To90[Old] = T+Dt; } if (N > K) { Hard[Old] = std::max(Hard[Old], (V[N-1]-V[N-1-K])/(K*Dt)/100.); }
			}
		}
		const bool Ok = To90[0] > .38 && To90[0] < .85 && Hard[0] < 9.;
		Bad += !Ok;
		std::printf("%s run at %.0f cm/s, %.0f a second: there after %.2f s (told at once %.2f), hardest %.1f m/s2 (%.1f)\n", Ok ? "ok " : "BAD", Pace, 1./Dt, To90[0], To90[1], Hard[0], Hard[1]);
	}
	return Bad;
}
