// clang++ -std=c++20 -I Source/SpaceGame/Private Tests/Characters/FightRise.cpp -o /tmp/rise && /tmp/rise
// (/tmp/rise <n> [armed] writes one of them out, to be drawn.)
// Getting up as filmed: it begins as they lie and ends as they stand, nothing goes into the ground, no joint leaps, and the foot that stands stays put.
#include <iterator>
#include "SpaceFightRise.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
using namespace SpaceFightRise;
static int Bad = 0;
static void Check(bool bOk, const char* What, double Got) { if (!bOk) { ++Bad; } std::printf("%s %s (%.3f)\n", bOk ? "ok  " : "FAIL", What, Got); }
static FPoint World(const FPose& P, const FPoint& In) { const FPoint L{P.Ahead.Y*P.Up.Z-P.Ahead.Z*P.Up.Y, P.Ahead.Z*P.Up.X-P.Ahead.X*P.Up.Z, P.Ahead.X*P.Up.Y-P.Ahead.Y*P.Up.X}; return P.Pelvis+L*In.X+P.Ahead*In.Y+P.Up*In.Z; }
int main(int N, char** A)
{
	for (int Kind = 0; Kind < SpaceFightLie::Kinds; ++Kind) for (int Other = 0; Other < 2; ++Other) for (unsigned Taste = 0; Taste < 4; ++Taste)
	{
		SpaceFightLie::FHow How; How.Kind = Kind; How.bOther = Other;
		FTake Take = Pick(How, Taste);
		const bool bArmed = N > 2; // (as the game does it: the weapon in the right hand, and up over the left)
		if (bArmed && Kind != SpaceFightLie::Curled && !bPushesLeft(Take)) { Take.bOther = !Take.bOther; }
		const FPose Lies = SpaceFightLie::At(How, 1., 0.), Stands = SpaceDowned::Rise(1., 1.);
		const double Secs = Take.Secs()/.84/1.5;
		double Leap = 0., Low = 9., Slide = 0., Thigh = 0.; FPose Was = Lies; FPoint Foot[2] = {Lies.Ankle[0], Lies.Ankle[1]};
		const int Frames = int(Secs*30);
		for (int I = 0; I <= Frames; ++I)
		{
			FPose P = Sample(Take, Lies, Stands, double(I)/Frames, 1.);
			if (bArmed) { const FPose Up = SpaceFightDown::Up(double(I)/Frames, 1.); P.Elbow[1] = Up.Elbow[1]; P.Wrist[1] = Up.Wrist[1]; }
			const FPoint Now[] = {P.Pelvis, P.Knee[0], P.Knee[1], P.Ankle[0], P.Ankle[1], World(P, P.Elbow[0]), World(P, P.Elbow[1]), World(P, P.Wrist[0]), World(P, P.Wrist[1])};
			const FPoint Then[] = {Was.Pelvis, Was.Knee[0], Was.Knee[1], Was.Ankle[0], Was.Ankle[1], World(Was, Was.Elbow[0]), World(Was, Was.Elbow[1]), World(Was, Was.Wrist[0]), World(Was, Was.Wrist[1])};
			for (int K = 0; K < 9; ++K) { if (I) Leap = std::max(Leap, (Now[K]-Then[K]).Size()); Low = std::min(Low, Now[K].Z); }
			for (int L = 0; L < 2; ++L) { if (I > Frames*.5 && P.Ankle[L].Z < .10 && Was.Ankle[L].Z < .10) { FPoint D = P.Ankle[L]-Was.Ankle[L]; D.Z = 0.; Slide += D.Size(); } }
			if (N > 1 && atoi(A[1]) == Kind*8+Other*4+int(Taste)) { std::printf("P %.3f", double(I)/Frames); const FPoint Neck = P.Pelvis+P.Up*.5, Top = P.Pelvis+P.Up*.72; for (const FPoint& Q : {P.Pelvis, Neck, Top, P.Knee[0], P.Ankle[0], P.Knee[1], P.Ankle[1], World(P, P.Elbow[0]), World(P, P.Wrist[0]), World(P, P.Elbow[1]), World(P, P.Wrist[1])}) std::printf(" %.3f %.3f %.3f", Q.X, Q.Y, Q.Z); std::puts(""); }
			Was = P;
		}
		if (N > 1) { continue; }
		char Name[96]; std::snprintf(Name, 96, "kind %d%s taste %u, %.1f s: ", Kind, Other ? " other" : "", Taste, Secs);
		std::printf("%s\n", Name);
		Check(Leap < .16, "furthest any joint goes in a frame, m", Leap); Check(Low > .0, "lowest joint, m", Low); Check(Slide < .22, "feet on the ground slide, m, in the second half", Slide);
		const FPoint End = Ends(Take, 1.); Check((Was.Pelvis-Stands.Pelvis-End).Size() < .005, "ends as they stand", (Was.Pelvis-Stands.Pelvis-End).Size());
	}
	// Under fire: over onto the belly if they do not lie on it, and up no further than a crouch.
	const auto Moves = [](const FPose& P, const FPose& Was, double& Leap, double& Low, const int Most)
	{
		const FPoint Now[] = {P.Pelvis, P.Knee[0], P.Knee[1], P.Ankle[0], P.Ankle[1], World(P, P.Elbow[0]), World(P, P.Elbow[1]), World(P, P.Wrist[0]), World(P, P.Wrist[1])};
		const FPoint Then[] = {Was.Pelvis, Was.Knee[0], Was.Knee[1], Was.Ankle[0], Was.Ankle[1], World(Was, Was.Elbow[0]), World(Was, Was.Elbow[1]), World(Was, Was.Wrist[0]), World(Was, Was.Wrist[1])};
		for (int K = 0; K < Most; ++K) { Leap = std::max(Leap, (Now[K]-Then[K]).Size()); Low = std::min(Low, Now[K].Z); }
	};
	for (int Kind = 0; Kind < 4 && N <= 1; ++Kind) for (unsigned Taste = 0; Taste < 4; ++Taste) for (int Other = 0; Other < 2; ++Other)
	{
		const ELow From = static_cast<ELow>(Kind);
		const FTake Take = SpaceFightRise::Low(From, Taste, Other > 0);
		// (Told from where that begins, however they lie: on the back, or curled up on that side.)
		SpaceFightLie::FHow How; How.Kind = From == ELow::Side ? SpaceFightLie::Curled : 0; How.bOther = Other > 0;
		const FPose First = Row(Take, 0, 1.), Whole = SpaceFightLie::At(How, 1., 0.);
		const double Turn = std::atan2(Whole.Up.X, Whole.Up.Y)-std::atan2(First.Up.X, First.Up.Y);
		const FPose Round = Reframed(Whole, Turn, {});
		const FPose Lies = From == ELow::Belly ? First : Reframed(Whole, Turn, {First.Pelvis.X-Round.Pelvis.X, First.Pelvis.Y-Round.Pelvis.Y, 0.}), Stands = Crouched(Take, 1.);
		const double Secs = Take.Secs()/.84/(From == ELow::Belly ? 1.35 : From == ELow::Side ? 1.6 : 1.85); const int Frames = int(Secs*30); FPose Was = Lies; double Leap = 0., Low = 9., High = 0.;
		for (int I = 1; I <= Frames; ++I) { const FPose P = Sample(Take, Lies, Stands, double(I)/Frames, 1.); Moves(P, Was, Leap, Low, 7); High = std::max(High, (P.Pelvis+P.Up*.55).Z); Was = P; }
		std::printf("low, way %d, taste %u%s, %.1f s, chest at first (%.2f %.2f) for (%.2f %.2f)\n", Kind, Taste, Other ? " other" : "", Secs, Lies.Ahead.X, Lies.Ahead.Z, First.Ahead.X, First.Ahead.Z);
		Check(Leap < .19, "furthest any joint goes in a frame, m", Leap); Check(Low > .0, "lowest joint, m", Low); Check(High < 1.12, "no higher than a crouch, neck, m", High);
		Check(Lies.Ahead.X*First.Ahead.X+Lies.Ahead.Y*First.Ahead.Y+Lies.Ahead.Z*First.Ahead.Z > .3, "lies on the side it begins on", Lies.Ahead.Dot(First.Ahead));
	}
	if (N <= 1) { std::printf("%d wrong\n", Bad); }
	return Bad;
}
