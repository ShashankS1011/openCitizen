// crowd: how near people pass one another, how many different walks one sees in a minute, and whether two who go together ever go in step
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/crowd.cpp -o crowd && ./crowd <tapes>
#include "tape.h"
#include <algorithm>
#include <cmath>
#include <set>
using namespace SpaceBody;
struct Row { FV At, To; double Speed, Swing, Dt; std::string Clip; bool Own, Counts; };
struct Pass { double Least = 1e9, Time = 0, Under = 0; bool Moving = false; unsigned Frame = 0; std::string A, B; };
int main(int N, char** Arg)
{
	for (int K = 1; K < N; ++K)
	{
		FTape T; if (!T.Read(Arg[K])) { continue; }
		std::map<unsigned, std::map<unsigned, Row>> By; const float From = T.Frames.front().Time;
		std::map<unsigned, float> When;
		for (const auto& R : T.Frames)
		{
			const auto& I = R.In; const FX M{FQ{I.WorldTurn[0], I.WorldTurn[1], I.WorldTurn[2], I.WorldTurn[3]}, {I.World[0], I.World[1], I.World[2]}};
			const std::string& W = T.Words[R.Label]; std::vector<std::string> P(1); for (char C : W) { if (C == '|') { P.emplace_back(); } else { P.back() += C; } }
			By[R.Frame][R.Who] = {M.At({R.After.B[Pelvis].T.X, R.After.B[Pelvis].T.Y, 0.}), M.R.Turn({0., 1., 0.}), I.Speed, R.After.B[Of(Foot, 0)].T.Y-R.After.B[Of(Foot, 1)].T.Y, I.Dt, P.size() > 2 ? P[2] : W,
				bool(I.bOwnEyes), !I.bDead && !I.bOther};
			When[R.Frame] = R.Time;
		}
		std::map<std::pair<unsigned, unsigned>, Pass> Pairs; std::map<std::pair<unsigned, unsigned>, std::vector<std::pair<double, double>>> Steps;
		std::map<int, std::set<std::string>> Walks; std::map<int, std::set<unsigned>> Walkers; std::map<std::string, std::set<unsigned>> Of1; std::map<std::string, double> Long; double Walked = 0.; int Together = 0, InStep = 0; double Secs = 0, StepSecs = 0; std::map<std::pair<unsigned,unsigned>, std::pair<double, unsigned>> Same;
		struct FGoing { std::vector<double> F; unsigned At = 0; double Dt = 0.; }; std::map<std::pair<unsigned, unsigned>, FGoing> Going;
		const auto Judge = [&](std::pair<unsigned, unsigned> Id, std::vector<std::pair<double, double>>& S, unsigned F)
		{
			if (S.size() < 45) { return; }
			double A = 0, B = 0, AA = 0, BB = 0, AB = 0; for (auto [X, Y] : S) { A += X; B += Y; } A /= S.size(); B /= S.size();
			for (auto [X, Y] : S) { AA += (X-A)*(X-A); BB += (Y-B)*(Y-B); AB += (X-A)*(Y-B); }
			const double C = AB/std::sqrt(std::max(1., AA*BB)); ++Together; Secs += 1.5;
			if (C > .9) { ++InStep; StepSecs += 1.5; auto& X = Same[Id]; X.first += 1.5; X.second = F; }
		};
		for (auto& [F, All] : By)
		{
			for (auto A = All.begin(); A != All.end(); ++A)
			{
				if (!A->second.Counts) { continue; }
				if (A->second.Speed > 40. && A->second.Speed < 220.) { Long[A->second.Clip] += A->second.Dt; Walked += A->second.Dt; }
				if (A->second.Speed > 40. && A->second.Speed < 220.) { const int Minute = int((When[F]-From)/60.f); Walks[Minute].insert(A->second.Clip); Walkers[Minute].insert(A->first); Of1[A->second.Clip].insert(A->first); }
				for (auto B = std::next(A); B != All.end(); ++B)
				{
					if (!B->second.Counts) { continue; }
					const auto Id = std::make_pair(A->first, B->first); const double D = (A->second.At-B->second.At).Size();
					const bool bMoves = std::max(A->second.Speed, B->second.Speed) > 40.;
					if (D < 150.) { auto& P = Pairs[Id]; if (D < P.Least && bMoves) { P = {D, P.Time, P.Under, true, F, A->second.Clip, B->second.Clip}; } if (D < 45. && bMoves) { P.Under += A->second.Dt; } }
					auto& S = Steps[Id]; const bool bWith = D < 250. && std::min(A->second.Speed, B->second.Speed) > 40. && A->second.To.Dot(B->second.To) > .9 && A->second.Dt < .06 && B->second.Dt < .06;
					if (bWith) { auto& G = Going[Id]; G.F.push_back(D); G.At = F; G.Dt += A->second.Dt; }
					if (bWith) { S.push_back({A->second.Swing, B->second.Swing}); if (S.size() == 45) { Judge(Id, S, F); S.clear(); } } else { S.clear(); }
				}
			}
		}
		for (auto& [Id, G] : Going)
		{
			if (G.Dt < 4.) { continue; } std::sort(G.F.begin(), G.F.end());
			std::printf("   go together for %.0f s: %u and %u, %.0f cm from middle to middle (the nearest tenth %.0f), until %u\n", G.Dt, Id.first, Id.second, G.F[G.F.size()/2], G.F[G.F.size()/10], G.At);
		}
		int Near[5] = {}; for (auto& [Id, P] : Pairs) { if (P.Moving) { ++Near[P.Least < 30. ? 0 : P.Least < 45. ? 1 : P.Least < 60. ? 2 : P.Least < 100. ? 3 : 4]; } }
		std::printf("== %d, %.0f s. Pairs by how near they pass, middle to middle: under 30 cm %d, 30-45 %d, 45-60 %d, 60-100 %d\n", T.Stage, T.Frames.back().Time-From, Near[0], Near[1], Near[2], Near[3]);
		std::vector<std::pair<double, std::string>> L; for (auto& [Id, P] : Pairs) { if (P.Moving && P.Least < 45.) { char C[300]; std::snprintf(C, 300, "   %4.0f cm at %u, nearer than 45 cm for %.1f s: %u %s (%.0f cm/s), %u %s (%.0f cm/s)", P.Least, P.Frame, P.Under, Id.first, P.A.c_str(), By[P.Frame][Id.first].Speed, Id.second, P.B.c_str(), By[P.Frame][Id.second].Speed); L.push_back({P.Least, C}); } }
		std::sort(L.begin(), L.end()); for (size_t I = 0; I < std::min<size_t>(8, L.size()); ++I) { std::puts(L[I].second.c_str()); }
		for (auto& [M, S] : Walks) { std::printf("   minute %d: %zu walkers, %zu different clips\n", M+1, Walkers[M].size(), S.size()); }
		for (auto& [C, W] : Of1) { std::printf("      %-44s %3zu people, %4.1f%% of the time walked\n", C.c_str(), W.size(), 100.*Long[C]/std::max(.01, Walked)); }
		std::printf("   two going the same way side by side: %.0f s, in step %.0f s\n", Secs, StepSecs);
		for (auto& [Id, X] : Same) { if (X.first >= 3.) { std::printf("      in step for %.0f s: %u and %u, until %u\n", X.first, Id.first, Id.second, X.second); } }
	}
}
