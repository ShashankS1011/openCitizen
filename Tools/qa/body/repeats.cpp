// repeats <tapes>: what makes puppets of a crowd: how often one person does the same thing again, and what people are at while they stand.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/repeats.cpp -o repeats
#include "tape.h"
#include <algorithm>
#include <cmath>
#include <set>
int main(int N, char** A)
{
	for (int K = 1; K < N; ++K)
	{
		FTape T; if (!T.Read(A[K])) { continue; }
		struct FDone { int Times = 0; double Secs = 0.; float Ended = -99.f; }; struct FMan { double Seen = 0., Stands = 0.; std::uint32_t Last = 0; std::string Was[4]; std::map<std::string, FDone> Did; };
		std::map<std::uint32_t, FMan> By; std::map<std::string, double> Stand; double Stood = 0., Waits = 0.;
		for (const FFrame& R : T.Frames)
		{
			const auto& I = R.In; if (I.bDead || I.bOwnEyes) { continue; }
			std::vector<std::string> P(1); for (char C : T.Words[R.Label]) { if (C == '|') { P.emplace_back(); } else { P.back() += C; } } P.resize(5);
			FMan& M = By[R.Who]; const double Dt = std::min(.1f, I.Dt); M.Seen += Dt; if (R.Frame > M.Last+40) { for (auto& W : M.Was) { W.clear(); } } M.Last = R.Frame;
			// What is done over the whole body or the arms: the act, the gesture clip, the fidget.
			const std::string Now[4] = {P[0] == "-" || P[0].empty() ? "" : "act: "+P[0], P[3] == "None" || P[3].empty() ? "" : "gesture: "+P[3], P[4] == "None" || P[4].empty() ? "" : "fidget: "+P[4], ""};
			for (int J = 0; J < 3; ++J)
			{
				if (Now[J].empty()) { M.Was[J] = Now[J]; continue; }
				FDone& D = M.Did[Now[J]]; if (Now[J] != M.Was[J] && R.Time-D.Ended > .6f) { ++D.Times; } D.Secs += Dt; D.Ended = R.Time; M.Was[J] = Now[J];
			}
			if (I.Speed < 12.f && I.Seated < .1f && I.Kneel < .1f)
			{
				M.Stands += Dt; Stood += Dt; const bool bWait = P[2].rfind("MH_Wait", 0) == 0 || P[2].rfind("MH_Own", 0) == 0; Waits += bWait*Dt; Stand[(P[0] == "-" ? std::string("(nothing in their hands)") : P[0])+(bWait ? "  + a captured wait" : "")] += Dt;
			}
		}
		std::printf("== %s\n", A[K]); struct FRow { double Rate; std::string Text; }; std::vector<FRow> L; std::map<std::string, std::pair<int, std::set<std::uint32_t>>> All; double Seen = 0.;
		for (auto& [Id, M] : By)
		{
			Seen += M.Seen;
			for (auto& [What, D] : M.Did)
			{
				All[What].first += D.Times; All[What].second.insert(Id); if (D.Times < 3 || M.Seen < 15.) { continue; }
				char C[300]; const double Rate = D.Times*60./M.Seen; std::snprintf(C, 300, "%5.1f a minute  %3d times in %4.0f s, %4.1f s each  %u  %s", Rate, D.Times, M.Seen, D.Secs/D.Times, Id, What.c_str()); L.push_back({Rate, C});
			}
		}
		std::sort(L.begin(), L.end(), [](const FRow& X, const FRow& Y) { return X.Rate > Y.Rate; }); std::printf("The same again by the same person:\n"); for (size_t I = 0; I < std::min<size_t>(20, L.size()); ++I) { std::printf("  %s\n", L[I].Text.c_str()); }
		std::vector<std::pair<double, std::string>> G; for (auto& [W, V] : All) { G.push_back({V.first*60./Seen, W+"  ("+std::to_string(V.first)+" times, "+std::to_string(V.second.size())+" people)"}); }
		std::sort(G.rbegin(), G.rend()); std::printf("In the whole crowd, times a person and minute:\n"); for (size_t I = 0; I < std::min<size_t>(16, G.size()); ++I) { std::printf("  %5.2f  %s\n", G[I].first, G[I].second.c_str()); }
		std::vector<std::pair<double, std::string>> S; for (auto& [W, V] : Stand) { S.push_back({V, W}); } std::sort(S.rbegin(), S.rend());
		std::printf("Standing, %.0f s in all, %.0f%% in a captured wait:\n", Stood, 100.*Waits/std::max(1., Stood)); for (size_t I = 0; I < std::min<size_t>(26, S.size()); ++I) { std::printf("  %4.1f%%  %s\n", 100.*S[I].first/Stood, S[I].second.c_str()); }
	}
}
