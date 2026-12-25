// People stand and talk across somebody's way: do they go round all of them, behind the backs, and never into the midst? (SpacePassBy::RoundKnot)
//   clang++ -std=c++20 -O2 -ISource/SpaceGame/Public Tests/Characters/ThroughTalk.cpp -o /tmp/throughtalk && /tmp/throughtalk
#include "SpacePassBy.h"
#include <cstdio>
#include <random>
#include <vector>
using SpacePassBy::FStander;
struct FAt { double X, Y; };
/** Walks past; true if the way went between two who talk. Least: how near they came to anybody. */
static bool Walks(const std::vector<FStander>& Talk, bool bKnows, double Pace, double& Least, double& Took)
{
	SpacePassBy::FPass Pass; double X = 0., Y = 0.; const double Dt = 1./30.; bool bThrough = false; Least = 1.e9;
	std::vector<FAt> Path{{1500., 0.}}; double Look = 0.;
	for (Took = 0.; !Path.empty() && Took < 60.; Took += Dt)
	{
		const double Off = std::hypot(Path[0].X-X, Path[0].Y-Y);
		if (Off < 30.) { Path.erase(Path.begin()); continue; }
		const double C = (Path[0].X-X)/Off, S = (Path[0].Y-Y)/Off;
		std::vector<SpacePassBy::FNear> Near; std::vector<FStander> Seen;
		for (size_t I = 0; I < Talk.size(); ++I)
		{
			const double GX = Talk[I].X-X, GY = Talk[I].Y-Y;
			Near.push_back({unsigned(I+5), GX*C+GY*S, GY*C-GX*S, 0., 0., 20.}); Seen.push_back({GX*C+GY*S, GY*C-GX*S, Talk[I].Talk});
		}
		if (bKnows && (Look -= Dt) <= 0.)
		{
			Look = .5; double Out[2][2], Went;
			const int N = SpacePassBy::RoundKnot(Seen.data(), int(Seen.size()), Off, 0., 0., Out, Went);
			for (int I = N-1; I >= 0; --I) { Path.insert(Path.begin(), {X+Out[I][0]*C-Out[I][1]*S, Y+Out[I][0]*S+Out[I][1]*C}); }
			if (N) { continue; }
		}
		Pass.Till = Path.size() > 1 ? Off+90. : 1.e9;
		Pass.Step(Dt, Pace, Near.data(), int(Near.size()), [&](double) { return 210.; });
		const double H = std::atan2(S, C)+Pass.Slant, NX = X+Pace*Pass.Slow*std::cos(H)*Dt, NY = Y+Pace*Pass.Slow*std::sin(H)*Dt;
		for (size_t I = 0; I < Talk.size(); ++I)
		{
			Least = std::min(Least, std::hypot(Talk[I].X-NX, Talk[I].Y-NY));
			for (size_t J = 0; J < I; ++J)
			{
				if (Talk[I].Talk != Talk[J].Talk) { continue; }
				const auto Side = [](double AX, double AY, double BX, double BY, double PX, double PY) { return (BX-AX)*(PY-AY)-(BY-AY)*(PX-AX) > 0.; };
				bThrough |= Side(Talk[I].X, Talk[I].Y, Talk[J].X, Talk[J].Y, X, Y) != Side(Talk[I].X, Talk[I].Y, Talk[J].X, Talk[J].Y, NX, NY) && Side(X, Y, NX, NY, Talk[I].X, Talk[I].Y) != Side(X, Y, NX, NY, Talk[J].X, Talk[J].Y);
			}
		}
		X = NX; Y = NY;
	}
	return bThrough;
}
int main()
{
	std::mt19937 Dice(11); const auto U = [&](double A, double B) { return std::uniform_real_distribution<double>(A, B)(Dice); };
	int Bad = 0, Through[2] = {}, Close[2] = {}, Stuck[2] = {}; double Time[2] = {};
	constexpr int Many = 3000;
	for (int K = 0; K < Many; ++K)
	{
		const double Pace = U(75., 125.); std::vector<FStander> Talk; const int Knots = 1+K%2;
		for (int G = 0; G < Knots; ++G)
		{
			const int Count = 2+(K/2+G)%2; const double R = Count == 2 ? U(50., 85.) : U(60., 80.), A = U(0., 6.283), MX = U(600., 800.), MY = G*U(180., 230.)+U(-60., 60.);
			for (int I = 0; I < Count; ++I) { Talk.push_back({MX+R*std::cos(A+I*6.283185/Count), MY+R*std::sin(A+I*6.283185/Count), unsigned(G+1)}); }
		}
		for (int S = 0; S < 2; ++S) { double Least, Took; Through[S] += Walks(Talk, S, Pace, Least, Took); Close[S] += Least < 45.; Stuck[S] += Took >= 60.; Time[S] += Took/Many; }
	}
	std::printf("through a talk %.1f %% -> %.1f %%, nearer than 45 cm %.1f %% -> %.1f %%, stuck %d -> %d, %.1f s -> %.1f s\n", Through[0]*100./Many, Through[1]*100./Many, Close[0]*100./Many, Close[1]*100./Many, Stuck[0], Stuck[1], Time[0], Time[1]);
	Bad += Stuck[1] > 0 || Through[1]*10 > Through[0] || Close[1] > Close[0] || Time[1] > Time[0]+1.5;
	// The row before the lens, as it was filmed: three, two and two, and the porter from the other side.
	const FStander Row[] = {{640., -121., 1}, {806., 30., 2}, {925., 14., 2}, {875., 120., 2}, {547., -168., 1}};
	double Out[2][2], Went; int N = SpacePassBy::RoundKnot(Row, 5, 1500., 12., 0., Out, Went);
	std::printf("the row: %d points, first %.0f ahead %.0f aside\n", N, N ? Out[0][0] : 0., N ? Out[0][1] : 0.);
	Bad += N < 1 || Out[0][1] < 200.; // (not into the gap beside the other two)
	// One who stands alone, two strangers with room between them, and a talk beside the way: nothing to go round. Going to one of them: neither.
	const FStander One[] = {{500., 10., 0}}, Two[] = {{500., 100., 0}, {520., -100., 0}}, Beside[] = {{500., 90., 1}, {520., 200., 1}}, Goal[] = {{500., 60., 1}, {500., -60., 1}};
	Bad += SpacePassBy::RoundKnot(One, 1, 1500., 0., 0., Out, Went) || SpacePassBy::RoundKnot(Two, 2, 1500., 0., 0., Out, Went) || SpacePassBy::RoundKnot(Beside, 2, 1500., 0., 0., Out, Went) || SpacePassBy::RoundKnot(Goal, 2, 540., 0., 0., Out, Went);
	double X = 0., Lacks = 0.;
	Bad += !SpacePassBy::Crosses(Goal[0], Goal[1], 0., X, Lacks) || std::abs(X-500.) > 1. || std::abs(Lacks-22.) > 1. || SpacePassBy::Crosses(Beside[0], Beside[1], 0., X, Lacks) || SpacePassBy::WaitsAt(60.) > 0.;
	std::printf("%s\n", Bad ? "FAILED" : "ok");
	return Bad;
}
