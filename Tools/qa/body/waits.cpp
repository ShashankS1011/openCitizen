// How long the captured waits really ran in a film, for whom, and what was being done over them: a pair of films with and without them says nothing otherwise.
//   clang++ -std=c++20 -O2 -ISource/SpaceGame/Public -ITools/qa/body Tools/qa/body/waits.cpp -o /tmp/waits && /tmp/waits bodytape_803.bin ...
// Gives 1 if none of them lasted fifteen seconds.
#include "tape.h"
#include <algorithm>
#include <cstdio>
#include <map>
int main(int Count, char** Names)
{
	bool bAny = false;
	for (int I = 1; I < Count; ++I)
	{
		FTape Tape;
		if (!Tape.Read(Names[I])) { continue; }
		struct FRun { std::uint32_t Who; std::string Clip, Over; unsigned From, To; double Long; };
		std::map<std::uint32_t, FRun> On; std::vector<FRun> Runs; std::map<std::uint32_t, double> Last; double Stood = 0., Waited = 0.;
		const auto End = [&](FRun& R) { if (R.Long > .4) { Runs.push_back(R); } };
		for (const FFrame& F : Tape.Frames)
		{
			const std::string& Label = Tape.Words[F.Label];
			std::string Part[3]; size_t At = 0;
			for (auto& P : Part) { const size_t Next = Label.find('|', At); P = Label.substr(At, Next == std::string::npos ? Next : Next-At); if (Next == std::string::npos) { break; } At = Next+1; }
			const bool bWaits = Part[2].rfind("MH_Wait_", 0) == 0 || Part[2].rfind("MH_Own_", 0) == 0 || Part[2].rfind("MH_Talk_", 0) == 0;
			const double Dt = Last.count(F.Who) && F.Time-Last[F.Who] < .3 ? F.Time-Last[F.Who] : 0.; Last[F.Who] = F.Time;
			if (F.In.Speed < 5. && F.In.Armed < .1) { Stood += Dt; Waited += bWaits ? Dt : 0.; }
			auto It = On.find(F.Who);
			if (It != On.end() && (!bWaits || Dt <= 0.)) { End(It->second); On.erase(It); It = On.end(); }
			if (!bWaits) { continue; }
			if (It == On.end()) { It = On.insert({F.Who, {F.Who, Part[2], "", F.Frame, F.Frame, 0.}}).first; }
			FRun& R = It->second; R.To = F.Frame; R.Long += Dt;
			if (R.Clip.find(Part[2]) == std::string::npos) { R.Clip += ", "+Part[2]; }
			if (Part[0].size() > 1 && R.Over.find(Part[0]) == std::string::npos && R.Over.size() < 90) { R.Over += (R.Over.empty() ? "" : ", ")+Part[0]; }
		}
		for (auto& [Who, R] : On) { End(R); }
		std::sort(Runs.begin(), Runs.end(), [](const FRun& A, const FRun& B) { return A.Long > B.Long; });
		std::printf("%s: %.0f s of standing, %.0f %% of it in a captured wait; the longest %.1f s\n", Names[I], Stood, Stood > 0. ? 100.*Waited/Stood : 0., Runs.empty() ? 0. : Runs[0].Long);
		for (size_t K = 0; K < Runs.size() && K < 12; ++K) { std::printf("  %6.1f s  %u  frames %u to %u  %s  | meanwhile: %s\n", Runs[K].Long, Runs[K].Who, Runs[K].From, Runs[K].To, Runs[K].Clip.c_str(), Runs[K].Over.empty() ? "nothing" : Runs[K].Over.c_str()); }
		bAny |= !Runs.empty() && Runs[0].Long >= 15.;
	}
	return !bAny;
}
