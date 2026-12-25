// Somebody walks down a lane where others stand and come their way: do they go by in one easy line, or left, right and left again? (SpacePassBy::FPass)
//   clang++ -std=c++20 -O2 -ISource/SpaceGame/Public Tests/Characters/PassSwing.cpp -o /tmp/passswing && /tmp/passswing
#include "SpacePassBy.h"
#include <algorithm>
#include <cstdio>
#include <random>
#include <vector>
struct FTold { double Swings = 0., Turned = 0., Pace = 0.; int Close = 0; };
static double Uniform(std::mt19937& Dice, double Low, double High) { return std::uniform_real_distribution<double>(Low, High)(Dice); }
/** Swings: over twelve degrees one way and back again within 1.2 s. */
struct FSwings
{
	double Heading = 0., Run = 0., Last = 0., At = -9., Turned = 0.; int Count = 0;
	void Look(double H, double T)
	{
		const double D = (H-Heading)*57.29578; Heading = H; Turned += std::abs(D);
		if (D*Run >= 0.) { Run += D; return; }
		if (std::abs(Run) > 12.) { Count += Last*Run < 0. && T-At < 1.2; Last = Run; At = T; }
		Run = D;
	}
};
static FTold Lane(double Density, bool bEased, double Dt, bool bAhead = false)
{
	std::mt19937 Dice(7); FTold Told; double Walked = 0., Seconds = 0.;
	for (int Turn = 0; Turn < 200; ++Turn)
	{
		struct FOne { double X, Y, V, More; };
		std::vector<FOne> Others;
		for (int I = 0; I < int(Density*300.); ++I)
		{
			const double X = Uniform(Dice, 300., 6000.), Y = Uniform(Dice, -250., 250.); bool bFree = true;
			for (auto& O : Others) { bFree = bFree && std::hypot(O.X-X, O.Y-Y) > 130.; }
			if (!bFree) { continue; }
			const bool bGoes = Uniform(Dice, 0., 1.) < .25;
			Others.push_back({X, Y, bGoes ? -Uniform(Dice, 70., 110.) : 0., bGoes ? 0. : 20.});
		}
		double X = 0., Y = 0., T = 0., Least = 1e9; const double Pace = Uniform(Dice, 75., 105.);
		SpacePassBy::FPass Pass; Pass.bEased = Pass.bEarly = Pass.bLooks = bEased; FSwings Swings;
		for (; X < 6000. && T < 120.; T += Dt)
		{
			const double Way = std::atan2(-Y, 600.), C = std::cos(Way), S = std::sin(Way);
			std::vector<SpacePassBy::FNear> Near;
			for (size_t I = 0; I < Others.size(); ++I)
			{
				const double GX = Others[I].X-X, GY = Others[I].Y-Y, V = Others[I].V;
				if (GX*GX+GY*GY < SpacePassBy::FPass::Sees*SpacePassBy::FPass::Sees) { Near.push_back({unsigned(I+5), GX*C+GY*S, GY*C-GX*S, V*C, -V*S, Others[I].More}); }
			}
			// (The nearest twelve, as in the game.)
			std::sort(Near.begin(), Near.end(), [](const auto& A, const auto& B) { return A.X*A.X+A.Y*A.Y < B.X*B.X+B.Y*B.Y; }); if (Near.size() > 12) { Near.resize(12); }
			Pass.Step(Dt, Pace, Near.data(), int(Near.size()), [](double) { return 210.; });
			const double Heading = Way+Pass.Slant;
			X += Pace*Pass.Slow*std::cos(Heading)*Dt; Y += Pace*Pass.Slow*std::sin(Heading)*Dt;
			for (auto& O : Others) { O.X += O.V*Dt; Least = std::min(Least, std::hypot(O.X-X, O.Y-Y)); }
			Swings.Look(Heading-(bAhead ? SpacePassBy::KeepsAhead(Pass.Slant) : 0.), T); // (of the body, not of the way)
		}
		Walked += X; Seconds += T; Told.Swings += Swings.Count; Told.Turned += Swings.Turned; Told.Close += Least < 45.;
	}
	Told.Swings *= 60./Seconds; Told.Turned *= 60./Seconds; Told.Pace = Walked/Seconds;
	return Told;
}
/** Two who come straight at one another, and both make room. */
static FTold Meeting(bool bEased, double Free)
{
	std::mt19937 Dice(3); FTold Told; double Seconds = 0.;
	for (int Turn = 0; Turn < 400; ++Turn)
	{
		double X[2] = {0., 800.}, Y[2] = {0., Uniform(Dice, -60., 60.)}, V[2] = {Uniform(Dice, 75., 120.), Uniform(Dice, 75., 120.)}, Least = 1e9, T = 0.;
		SpacePassBy::FPass Pass[2]; FSwings Swings[2]; for (auto& P : Pass) { P.bEased = P.bEarly = P.bLooks = bEased; }
		for (; T < 8.; T += .05)
		{
			for (int I = 0; I < 2; ++I)
			{
				const double S = I ? -1. : 1.; const int O = 1-I;
				const SpacePassBy::FNear N{unsigned(O+5), (X[O]-X[I])*S, (Y[O]-Y[I])*S, -V[O]*std::cos(Pass[O].Slant), -V[O]*std::sin(Pass[O].Slant), 0.};
				Pass[I].Step(.05, V[I], &N, 1, [Free](double) { return Free; });
			}
			for (int I = 0; I < 2; ++I) { const double S = I ? -1. : 1., Goes = V[I]*Pass[I].Slow*.05; X[I] += S*Goes*std::cos(Pass[I].Slant); Y[I] += S*Goes*std::sin(Pass[I].Slant); Swings[I].Look(Pass[I].Slant, T); }
			Least = std::min(Least, std::hypot(X[0]-X[1], Y[0]-Y[1]));
		}
		Seconds += 2.*T; Told.Close += Least < 45.; for (auto& S : Swings) { Told.Swings += S.Count; Told.Turned += S.Turned; }
	}
	Told.Swings *= 60./Seconds; Told.Turned *= 60./Seconds;
	return Told;
}
int main()
{
	bool bWell = true;
	const auto Say = [](const char* What, const FTold& Was, const FTold& Is)
	{
		std::printf("%s: swings a minute %.1f, were %.1f; turned %.0f degrees a minute, were %.0f; closer than 45 cm %d times, were %d; pace %.0f, was %.0f\n",
			What, Is.Swings, Was.Swings, Is.Turned, Was.Turned, Is.Close, Was.Close, Is.Pace, Was.Pace);
	};
	for (const double Density : {.02, .05, .15}) for (const double Dt : {1./60., .05, .2})
	{
		const FTold Was = Lane(Density, false, Dt), Is = Lane(Density, true, Dt);
		std::printf("%.2f people a square metre, looked at every %.2f s", Density, Dt); Say("", Was, Is);
		const FTold Ahead = Lane(Density, true, Dt, true); std::printf("   the chest kept ahead: "); Say("", Is, Ahead);
		bWell = bWell && Ahead.Swings <= Is.Swings+.05 && Ahead.Turned < .75*Is.Turned;
		bWell = bWell && Is.Swings <= 1.2 && Is.Turned < .8*Was.Turned && Is.Close <= Was.Close+4 && Is.Pace > Was.Pace-3.;
	}
	for (const double Deg : {-40., -10., 0., 5., 20., 40.}) { const double Off = SpacePassBy::KeepsAhead(Deg/57.29578)*57.29578; std::printf("way %.0f degrees off, body %.1f\n", Deg, Deg-Off); bWell = bWell && Off*Deg >= 0. && std::abs(Off) <= 16. && std::abs(Off) <= std::abs(Deg); }
	for (const double Free : {210., 60., 30.})
	{
		const FTold Was = Meeting(false, Free), Is = Meeting(true, Free);
		std::printf("%.0f cm free beside them, ", Free); Say("two who meet", Was, Is);
		bWell = bWell && Is.Close <= Was.Close+4;
	}
	{
		// Two in the way of a narrow lane, the farther one more so: it is the first who is asked to make room, for what they lack.
		SpacePassBy::FPass Pass; Pass.bEased = Pass.bEarly = true;
		const SpacePassBy::FNear Two[] = {{5u, 260., 18., 0., 0., 20.}, {6u, 520., -2., 0., 0., 20.}};
		Pass.Step(.04, 124., Two, 2, [](double) { return 20.; });
		std::printf("two in a narrow lane: %u is asked, %.0f cm short, %.0f at the worst\n", Pass.Tight, Pass.Short, Pass.Lacks);
		bWell = bWell && Pass.Tight == 5u && Pass.Short > 34. && Pass.Lacks >= Pass.Short;
		const SpacePassBy::FNear One = {5u, 260., 75., 0., 0., 20.}; SpacePassBy::FPass Open; Open.Step(.04, 124., &One, 1, [](double) { return 210.; });
		bWell = bWell && !Open.Tight && Open.Short == 0.;
	}
	std::puts(bWell ? "well" : "NOT WELL");
	return !bWell;
}
