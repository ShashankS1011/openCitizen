// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Corner.cpp -o /tmp/corner && /tmp/corner
// A walker goes round a corner in an arc: no leap of direction, hardly a loss of pace, never far off the way, and always there in the end.
#include "SpaceBodyCorner.h"
#include "SpaceBodyCoast.h"
#include <cstdio>
#include <vector>
using namespace SpaceBody;

struct FP { double X = 0., Y = 0.; FP operator+(FP B) const { return {X+B.X, Y+B.Y}; } FP operator-(FP B) const { return {X-B.X, Y-B.Y}; } FP operator*(double S) const { return {X*S, Y*S}; } double Size() const { return std::hypot(X, Y); } };
static double Turned(FP A, FP B) { return std::atan2(A.X*B.Y-A.Y*B.X, A.X*B.X+A.Y*B.Y); }

struct FSeen { double Low = 1.e9, Off = 0., Rate = 0., For = 0.; bool bThere = false; };

/** As FollowRoute goes, with the body on its spring behind. */
static FSeen Walk(std::vector<FP> Way, bool bArc, double Speed, double Dt)
{
	FSeen Out; FP At = Way[0], Face, Steer; const std::vector<FP> Whole = Way; Way.erase(Way.begin()); TCoast<FP> Coast; Face = Steer = (Way[0]-At)*(1./(Way[0]-At).Size());
	for (; Out.For < 40.; Out.For += Dt)
	{
		while (!Way.empty())
		{
			const FP Gap = Way[0]-At; double Near = Way.size() == 1 ? 4. : 30.;
			if (bArc && Way.size() > 1) { const FP On = Way[1]-Way[0]; Near = std::max(Near, FCorner::Early(Turned(Gap, On), Speed, On.Size())); }
			if (Gap.Size() > std::max(Near, Speed*Dt)) { break; }
			Way.erase(Way.begin());
		}
		if (Way.empty()) { Out.bThere = true; break; }
		const FP Gap = Way[0]-At; FP Dir = Gap*(1./Gap.Size()); double Goes = Speed;
		if (bArc)
		{
			const double Left = Turned(Steer, Dir);
			if (std::abs(Left) < 2.4) { const double S = FCorner::Step(Left, Gap.Size(), Speed, Dt); Dir = {Steer.X*std::cos(S)-Steer.Y*std::sin(S), Steer.X*std::sin(S)+Steer.Y*std::cos(S)}; Goes *= FCorner::Pace(Left); }
			Steer = Dir;
		}
		const double Way1 = Turned(Face, Dir), May = MayGo(std::abs(Way1)*57.29578, Coast.Goes().Size()), Come = std::clamp(Way1, -5.*Dt, 5.*Dt);
		Face = {Face.X*std::cos(Come)-Face.Y*std::sin(Come), Face.X*std::sin(Come)+Face.Y*std::cos(Come)};
		const FP Was = Coast.Goes(); At = At+Dir*(Goes*May*Dt); Coast.Go(Dir*(Goes*May), 1., Dt);
		double Near = 1.e9; for (size_t I = 1; I < Whole.size(); ++I) { const FP L = Whole[I]-Whole[I-1], G = At-Whole[I-1]; const double T = std::clamp((G.X*L.X+G.Y*L.Y)/(L.Size()*L.Size()), 0., 1.); Near = std::min(Near, (G-L*T).Size()); }
		Out.Off = std::max(Out.Off, Near);
		if (Out.For > .8 && (Way.size() > 1 || Gap.Size() > 60.)) { Out.Low = std::min(Out.Low, Coast.Goes().Size()); if (Was.Size() > 20.) { Out.Rate = std::max(Out.Rate, std::abs(Turned(Was, Coast.Goes()))/Dt*57.3); } }
	}
	return Out;
}

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V, double W) { Bad += !bOk; std::printf("%s %s: %.1f (before %.1f)\n", bOk ? "ok " : "BAD", What, V, W); };
	for (double Deg : {30., 60., 90., 115.}) for (double Dt : {1./30., 1./60.})
	{
		const double A = Deg/57.29578; const std::vector<FP> Way{{0., 0.}, {300., 0.}, {300.+300.*std::cos(A), 300.*std::sin(A)}};
		const FSeen Old = Walk(Way, false, 128., Dt), New = Walk(Way, true, 128., Dt); std::printf("%.0f degrees at %.0f frames\n", Deg, 1./Dt);
		Say(New.Low > 106. && New.Low >= Old.Low-4., "slowest, cm/s", New.Low, Old.Low); Say(New.Rate < 260., "fastest turn of the way, degrees a second", New.Rate, Old.Rate); Say(New.Off < 32., "furthest off the way, cm", New.Off, Old.Off); Say(New.bThere && New.For < Old.For+.15, "there after, s", New.For, Old.For);
	}
	// Short legs, zigzags and a point right beside them: they always arrive.
	double Longest = 0.; int Lost = 0; double Before = 0.; unsigned Seed = 7; const auto Some = [&](double Low, double High) { Seed = Seed*1664525u+1013904223u; return Low+(High-Low)*(Seed >> 8)/16777215.; };
	for (int K = 0; K < 4000; ++K)
	{
		std::vector<FP> Way{{0., 0.}}; double Head = 0.;
		for (int I = 0; I < 6; ++I) { Head += Some(-2.6, 2.6); const double L = Some(18., 220.); Way.push_back(Way.back()+FP{L*std::cos(Head), L*std::sin(Head)}); }
		const double Speed = Some(70., 160.); const FSeen S = Walk(Way, true, Speed, 1./30.); Before = std::max(Before, Walk(Way, false, Speed, 1./30.).Off); Lost += !S.bThere; Longest = std::max(Longest, S.Off);
	}
	Say(!Lost, "of 4000 crooked ways not finished", Lost, 0.); Say(Longest < 85., "and furthest off any of them, cm", Longest, Before);
	return Bad;
}
