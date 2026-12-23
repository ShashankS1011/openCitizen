// The captured starts, stops, corners and turns (Saved/AutoQA/body_clips.txt, written by the game with -BodyTape), played along made-up routes
// with the code of the game (SpaceBodyStride.h): what is found for them, how far it is bent, where it ends, and how much a planted foot slides.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public Tools/qa/body/stride_check.cpp -o /tmp/stride_check && /tmp/stride_check body_clips.txt [list]
#include "SpaceBodyStride.h"
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
using namespace SpaceBody;
struct FClip { std::string Name; double Length = 0, X = 0, Y = 0, Yaw = 0; int Moves = 0, Lock = 0; std::vector<std::vector<double>> F; };
static EStride KindOf(const std::string& N)
{
	const auto Has = [&N](const char* P) { return N.find(P) != std::string::npos; };
	if (Has("Stand_Turn")) { return EStride::Turn; }
	if (Has("backstep") || Has("Start_B") || Has("Reface_Stop")) { return EStride::None; }
	return Has("Reface_Start") ? EStride::Away : Has("Walk_Start_F") ? EStride::Start : Has("Walk_Stop_F") ? EStride::Stop : Has("Walk_Turn") ? (Has("180") ? EStride::Back : EStride::Corner) : EStride::None;
}
static FSpot Ball(const FClip& C, size_t F, int I) { const auto& V = C.F[F]; return Seen({V[0], V[1], V[2]/57.29578}, {V[9+6*I], V[10+6*I], 0.}); }
int main(int N, char** A)
{
	FILE* In = std::fopen(A[1], "r"); if (!In) { return 1; }
	std::vector<FClip> Clips; char Line[1024];
	while (std::fgets(Line, sizeof Line, In))
	{
		if (!std::strncmp(Line, "clip ", 5)) { FClip C; char Name[256]; int Loop; std::sscanf(Line, "clip %255s %lf %d %d %d %lf %lf %lf", Name, &C.Length, &C.Moves, &C.Lock, &Loop, &C.X, &C.Y, &C.Yaw); C.Name = Name; Clips.push_back(C); }
		else if (Line[0] == 'f') { std::vector<double> V; char* P = Line+1; for (char* E; ; P = E) { const double D = std::strtod(P, &E); if (E == P) { break; } V.push_back(D); } Clips.back().F.push_back(V); }
	}
	std::vector<FStrideTake> Takes; std::vector<std::vector<double>> Heights;
	const bool bList = N > 2;
	if (bList) { puts("take                                              s    root x   root y    turn | extracted x  y  yaw | used from  to  speed in, out  lead"); }
	for (size_t C = 0; C < Clips.size(); ++C)
	{
		FStrideTake T; T.Kind = KindOf(Clips[C].Name); T.Clip = int(C);
		if (T.Kind == EStride::None) { continue; }
		for (const auto& V : Clips[C].F)
		{
			const FSpot R{V[0], V[1], V[2]/57.29578}; FStance S;
			for (int I = 0; I < 2; ++I) { const FSpot P = Seen(R, {V[6+6*I], V[7+6*I], 0.}); S.Foot[I][0] = P.X; S.Foot[I][1] = P.Y; }
			T.Root.push_back(R); T.Feet.push_back(S);
		}
		T.Measure();
		if (T.Kind == EStride::None) { continue; }
		const FSpot All = Seen(T.At(T.Begins), T.At(T.Ends));
		if (bList) { printf("%-46s %5.2f %7.1f %7.1f %7.1f | %6.1f %6.1f %6.1f | %4.2f-%4.2f to %4.2f  %4.0f %4.0f  %4.0f\n", Clips[C].Name.c_str(), T.Length(), All.X, All.Y, T.Turns*57.3, Clips[C].X, Clips[C].Y, Clips[C].Yaw, T.Begins, T.Latest, T.Ends, T.Speed(T.Begins+.05), T.Speed(T.Ends-.05), FStride::LeadOf(T, T.Begins, All)); }
		Takes.push_back(T);
	}
	{
		// As they were filmed: how fast a ball of a foot moves that is down.
		std::map<int, std::pair<double, int>> As; double Low = 99.;
		for (const auto& T : Takes) { const FClip& C = Clips[T.Clip]; for (size_t F = size_t(T.Begins*30.)+1; F < size_t(T.Ends*30.); ++F) { for (int I = 0; I < 2; ++I) { Low = std::min(Low, C.F[F][11+6*I]); if (C.F[F][11+6*I] < 2.6 && C.F[F-1][11+6*I] < 2.6) { auto& S = As[int(T.Kind)]; S.first += 30.*std::hypot(C.F[F][9+6*I]-C.F[F-1][9+6*I], C.F[F][10+6*I]-C.F[F-1][10+6*I]); ++S.second; } } } }
		printf("as filmed (lowest ball %.1f cm):", Low); for (auto& [K, S] : As) { printf("  kind %d %.1f cm/s of %d", K, S.first/S.second, S.second); } puts("");
	}
	printf("%zu takes\n", Takes.size());
	const char* Names[] = {"", "setting off", "off another way", "stopping", "a corner", "right about", "turning", "aside"};
	struct FSum { int Asked = 0, Found = 0; double Cost = 0, Far = 0, More = 0, End = 0, WorstEnd = 0, Slide = 0, Planted = 0, WorstSlide = 0, Jump = 0; std::map<std::string, int> Which; };
	std::map<int, FSum> Sums; unsigned Seed = 7; const auto Rand = [&Seed](double L, double H) { Seed = Seed*1664525u+1013904223u; return L+(H-L)*((Seed>>8)&0xffffff)/16777215.; };
	// The stance of a walker comes from the walks themselves: the way into a stop or corner take, at some moment of it.
	std::vector<const FStrideTake*> Walks; for (const auto& T : Takes) { if (T.Kind == EStride::Stop || T.Kind == EStride::Corner || T.Kind == EStride::Back) { Walks.push_back(&T); } }
	for (int Try = 0; Try < 6000 && !Walks.empty(); ++Try)
	{
		FWanted W; W.Kind = EStride(1+Try%6); FSum& Sum = Sums[int(W.Kind)]; ++Sum.Asked;
		FStride Go; Go.Taste = Try*.037; Go.Size = Rand(.94, 1.04);
		const bool bRest = W.Kind == EStride::Start || W.Kind == EStride::Away || W.Kind == EStride::Turn; const double Pace = Rand(112., 140.);
		const FStrideTake& From = *Walks[size_t(Rand(0., Walks.size()-.001))];
		W.Straight = Rand(200., 900.); W.Speed = bRest ? 0. : Pace; W.Pace = Pace; Go.Own = bRest ? Rand(.97, 1.03) : 1.;
		if (!bRest) { W.Feet = From.Stance(Rand(0., .9)); }
		else { for (const auto& T : Takes) { if (T.Kind == EStride::Start) { W.Feet = T.Stance(0.); break; } } }
		const double Side = Rand(0., 1.) < .5 ? -1. : 1.;
		W.To.Turn = W.Kind == EStride::Start ? Rand(-.6, .6) : W.Kind == EStride::Away || W.Kind == EStride::Turn ? Side*Rand(.6, 3.14) : W.Kind == EStride::Corner ? Side*Rand(.85, 2.2) : W.Kind == EStride::Back ? Side*Rand(1.9, 3.14) : Rand(-.1, .1);
		W.bSoon = W.Kind == EStride::Back;
		// Coming nearer frame by frame, as in the game: taken as soon as something fits.
		bool bFound = false; double Phase = Rand(0., 1.);
		for (double Left = bRest ? 0. : 260.; ; Left -= Pace/30.)
		{
			if (!bRest) { W.Feet = From.Stance(std::fmod(Phase += 1./30., 1.05)); W.To.Y = Left; W.To.X = W.Kind == EStride::Stop ? -std::sin(W.To.Turn)*Left : 0.; }
			if (Go.Choose(Takes, W, FStride::Patience(W, Left))) { bFound = true; break; }
			if (bRest || Left < 25. || W.bSoon && Left < 200.) { break; }
		}
		if (!bFound) { continue; }
		++Sum.Found; Sum.Cost += Go.Cost; Sum.Far += std::abs(Go.Far-1.); Sum.More += std::abs(Go.More); ++Sum.Which[Clips[Go.Take->Clip].Name];
		Sum.Jump += bRest ? 0. : Go.Take->Stance(Go.Time).Off(W.Feet);
		FSpot Is; const FClip& C = Clips[Go.Take->Clip]; double Was[2][2] = {}; bool bWas = false;
		while (!Go.Done())
		{
			Is = Put(Is, Go.Step(1./30.));
			const size_t F = std::min(C.F.size()-2, size_t(Go.Time*30.)); const double Q = std::min(1., Go.Time*30.-double(F)); 			for (int I = 0; I < 2; ++I)
			{
				const FSpot P = Put(Is, {(Ball(C, F, I).X*(1.-Q)+Ball(C, F+1, I).X*Q)*Go.Size, (Ball(C, F, I).Y*(1.-Q)+Ball(C, F+1, I).Y*Q)*Go.Size, 0.}); const bool bDown = C.F[F][11+6*I] < 2.6 && C.F[F+1][11+6*I] < 2.6;
				if (bWas && bDown) { const double V = std::hypot(P.X-Was[I][0], P.Y-Was[I][1])*30.; Sum.Slide += V; ++Sum.Planted; Sum.WorstSlide = std::max(Sum.WorstSlide, V); }
				Was[I][0] = P.X; Was[I][1] = P.Y;
			}
			bWas = true;
		}
		const double End = W.Kind == EStride::Stop ? std::hypot(Is.X-W.To.X, Is.Y-W.To.Y) : std::abs(Round(Is.Turn-W.To.Turn))*57.3;
		Sum.End += End; Sum.WorstEnd = std::max(Sum.WorstEnd, End);
	}
	for (auto& [K, S] : Sums)
	{
		const double F = std::max(1, S.Found);
		printf("%-16s found for %4.0f %%  cost %4.1f  way bent %4.1f %%  turn bent %4.1f deg  ends off by %.1f (worst %.1f %s)  feet at the join %.1f cm off  planted feet slide %.1f cm/s\n", Names[K], 100.*S.Found/S.Asked, S.Cost/F, 100.*S.Far/F, 57.3*S.More/F, S.End/F, S.WorstEnd, K == 3 ? "cm" : "deg", S.Jump/F, S.Slide/std::max(1., S.Planted));
		if (bList) { for (auto& [Name, Many] : S.Which) { printf("      %4d %s\n", Many, Name.c_str()); } }
	}
}
