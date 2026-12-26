// Somebody stands for a quarter of a second, and in the next frame their body goes at walking pace: a hop of a hand's breadth, or a walk that begins with sliding feet.
// And a dash: from standing to a run and to standing again, all in seven tenths of a second.
// clang++ -std=c++20 -O2 -I Source/SpaceGame/Public Tools/qa/body/hops.cpp -o /tmp/hops && /tmp/hops <bodytape_*.bin>
#include "tape.h"
#include "SpaceBodyHold.h"
#include <map>
using namespace SpaceBody;

int main(int Args, char** Names)
{
	int Hops = 0, Dashes = 0; double All = 0.;
	for (int K = 1; K < Args; ++K)
	{
		FTape T; if (!T.Read(Names[K])) { continue; }
		std::map<unsigned, std::vector<const FFrame*>> People;
		for (const FFrame& F : T.Frames) { All += F.In.Dt; if (!F.In.bOwnEyes && !F.In.bDead && !F.In.bOther) { People[F.Who].push_back(&F); } }
		for (const auto& [Who, V] : People)
		{
			std::vector<double> Pace(V.size(), 0.);
			for (size_t I = 1; I < V.size(); ++I)
			{
				const float* A = V[I-1]->In.World; const float* B = V[I]->In.World;
				Pace[I] = V[I]->Frame-V[I-1]->Frame > 4 ? 0. : FV{B[0]-A[0], B[1]-A[1], B[2]-A[2]}.Size()/std::max(.001f, V[I]->In.Dt);
			}
			for (size_t I = 8; I < V.size(); ++I)
			{
				// (Looked at seldom, they are far off or out of the picture.)
				if (Pace[I] < 60. || V[I]->In.Dt > .06f || !std::all_of(Pace.begin()+I-7, Pace.begin()+I, [](double P) { return P < 8.; })) { continue; }
				double Lasts = 0.; size_t J = I+1; for (; J < V.size() && Lasts < .8 && Pace[J] > 8.; ++J) { Lasts += V[J]->In.Dt; }
				std::printf("%d %u f%u stood, then %.0f cm/s in one frame%s: %s | %s\n", T.Stage, Who, V[I]->Frame, Pace[I], Lasts < .8 ? ", and soon stood again" : "", T.Words[V[I-1]->Label].c_str(), T.Words[V[std::min(I+2, V.size()-1)]->Label].c_str());
				++Hops; I = J;
			}
			for (size_t I = 1; I+1 < V.size(); ++I)
			{
				if (Pace[I] < 25. || Pace[I-1] >= 25. || V[I]->In.Dt > .06f) { continue; }
				double Lasts = 0., Most = 0., Way = 0.; size_t J = I;
				for (; J < V.size() && Pace[J] >= 25. && Lasts < .75; ++J) { Lasts += V[J]->In.Dt; Most = std::max(Most, Pace[J]); Way += Pace[J]*V[J]->In.Dt; }
				// (Leaning out of cover and back is meant to be quick.)
				if (T.Words[V[J-1]->Label].find(" cover") != std::string::npos) { I = J; continue; }
				if (J < V.size() && Lasts < .7 && Most > 180. && Most < 900.) { std::printf("%d %u f%u a dash: %.0f cm in %.2f s, up to %.0f cm/s: %s\n", T.Stage, Who, V[I]->Frame, Way, Lasts, Most, T.Words[V[J-1]->Label].c_str()); ++Dashes; }
				I = J;
			}
		}
	}
	std::printf("%d hops and %d dashes in %.0f s of people\n", Hops, Dashes, All);
}
