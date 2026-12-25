// c++ -std=c++20 -O2 -I Source/SpaceGame/Public Tests/Characters/PaceStep.cpp -o /tmp/pacestep && /tmp/pacestep
#include "SpaceBodyStep.h"
#include <array>
#include <cstdio>
using namespace SpaceBody;

int main()
{
	int Bad = 0;
	const auto Say = [&](bool Ok, const char* What, double Is, double Was) { std::printf("%s  %s: %.2f (before %.2f)\n", Ok ? "ok" : "BAD", What, Is, Was); Bad += !Ok; };
	// Steps a minute at the paces of a street, against what is measured of people (about 85 at 80 cm/s, 105 at 120, 120 at 157).
	for (const auto& [V, From, To] : {std::array{60., 65., 85.}, std::array{80., 78., 95.}, std::array{100., 88., 104.}, std::array{128., 98., 116.}, std::array{157., 108., 126.}})
	{
		FStepPace P; P.Advance(V, 78., 1., 1., 1., true, true, true, 1./30.);
		Say(60.*V/(78.*P.Size) > From && 60.*V/(78.*P.Size) < To, "steps a minute", 60.*V/(78.*P.Size), 60.*V/78.);
	}
	{ FStepPace P; P.Advance(80., 78., 1., 1., 1., false, true, true, .03); Say(P.Size == 1. && P.Walks == 0., "on stairs, size", P.Size, 1.); }
	{
		FStepPace P; double Jump = 0., Was = 1.;
		for (int I = 0; I < 120; ++I) { const double T = I/30.; P.Advance(T < 2. ? 80. : 0., 78., 1., std::clamp(T < 2. ? T/.3 : (2.3-T)/.3, 0., 1.), 1., true, T > .7, false, 1./30.); Jump = std::max(Jump, std::abs(P.Size-Was)*30.*30.); Was = P.Size; }
		Say(Jump < 18. && P.Size > .97, "feet moved by a change of pace, cm/s", Jump, 0.);
	}
	// A crouched walk: legs of 85 cm, hips 80 over the ankles, a foot under them, the other behind.
	FStep S; FV Foot[2]; double Rise = 0., Was = 0., Leap = 0.;
	const auto Leg = [](double Y, double Lift) { const FV H{0., 0., 88.}, F{0., Y, 8.+Lift}; const FV D = F-H; const double L = D.Size(); const double B = std::sqrt(std::max(0., 42.5*42.5-.25*L*L)); return FStep::FLeg{H, H+D*.5+FV{0., B, 0.}, F, {0., Y+13., 2.4+Lift}}; };
	for (int I = 0; I < 240; ++I)
	{
		const double P = std::fmod(I/30.*1.2, 2.); // one foot goes back while the other comes forward
		const auto At = [&](double Q) { Q = std::fmod(Q, 2.); return Q < 1. ? Leg(27.-54.*Q, 0.) : Leg(-27.+54.*Ease(Q-1.), 10.*std::sin(3.1416*(Q-1.))); };
		const FStep::FLeg L[2] = {At(P), At(P+1.)};
		Rise = S.Fit(L, .75, {0., 1., 0.}, 1., 1./30., Foot);
		if (I > 60) { Leap = std::max(Leap, std::abs(Rise-Was)*30.); }
		Was = Rise;
		for (int K = 0; K < 2; ++K) { const FV Hip = L[K].Hip+FV{0., 0., Rise}; if (L[K].Ball.Z < 3. && (Foot[K]-Hip).Size() > 85.*.9915) { ++Bad; std::printf("BAD  a leg too long: %.3f\n", (Foot[K]-Hip).Size()/85.); } }
	}
	Say(Rise > 2.5 && Rise < 6., "hips rise by, cm", Rise, 0.); Say(Leap < 40., "and no faster than, cm/s", Leap, 0.);
	for (const double Deg : {-19., 15., 57., -80.})
	{
		const double T = Deg/57.29578; const double Now = Deg+57.29578*ArmFor({0., std::sin(T), -std::cos(T)}, .7);
		Say(std::abs(Deg) > 40. ? std::abs(Now-Deg) < .01 : std::abs(Now+3.) < .80*std::abs(Deg+3.), "an arm at so many degrees", Now, Deg);
	}
	return Bad;
}
