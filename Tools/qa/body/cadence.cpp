// cadence tape.bin ...: how people walk at each pace: steps a minute and cm a step against what people take (SpaceBodyStep.h), how bent the knee is that carries them, how far the hips rise.
// c++ -std=c++20 -O2 -I Source/SpaceGame/Public Tools/qa/body/cadence.cpp -o /tmp/cadence
#include "tape.h"
#include "SpaceBodyStep.h"
#include <algorithm>
#include <map>
#include <vector>
using namespace SpaceBody;

int main(int Count, char** Args)
{
	struct FPaceOf { double Time = 0., Way = 0., Legs = 0.; int Steps = 0, Frames = 0; std::vector<double> Knee, Bob; };
	struct FOne { const FFrame* Last = nullptr; double Ahead = 0., Low = 1.e9, High = -1.e9; };
	std::map<int, FPaceOf> Paces;
	const auto Mid = [](std::vector<double>& V) { std::sort(V.begin(), V.end()); return V.empty() ? 0. : V[V.size()/2]; };
	for (int A = 1; A < Count; ++A)
	{
		FTape Tape;
		if (!Tape.Read(Args[A])) { continue; }
		std::map<unsigned, FOne> People;
		for (const auto& R : Tape.Frames)
		{
			FOne& One = People[R.Who]; const FFrame* Last = One.Last; One.Last = &R;
			const std::string& Label = Tape.Words[R.Label];
			if (!Last || R.Time-Last->Time > .12 || R.In.Speed < 45. || R.In.Speed > 175. || R.In.bDead || R.In.bOther || R.In.Armed > .1
				|| Label.find("Walk") == std::string::npos || Label.find("Loop") == std::string::npos) { One.Ahead = 0.; continue; }
			const FPose& P = R.After; FPaceOf& At = Paces[int(R.In.Speed/15.)*15];
			const auto Is = [&](int Part, int Side) { return P.B[Of(Part, Side)].T; };
			At.Time += R.Time-Last->Time; At.Way += R.In.Speed*(R.Time-Last->Time);
			At.Legs += (Is(Thigh, 0)-Is(Calf, 0)).Size()+(Is(Foot, 0)-Is(Calf, 0)).Size(); ++At.Frames;
			One.Low = std::min(One.Low, P.B[Pelvis].T.Z); One.High = std::max(One.High, P.B[Pelvis].T.Z);
			const double Gap = Is(Foot, 0).Y-Is(Foot, 1).Y, Ahead = Gap > 4. ? 1. : Gap < -4. ? -1. : 0.;
			if (Ahead != 0. && One.Ahead != 0. && Ahead != One.Ahead) { ++At.Steps; At.Bob.push_back(One.High-One.Low); One.Low = 1.e9; One.High = -1.e9; }
			if (Ahead != 0.) { One.Ahead = Ahead; }
			for (int S = 0; S < 2; ++S)
			{
				const FV H = Is(Thigh, S), K = Is(Calf, S), F = Is(Foot, S);
				if (std::abs(F.Y-H.Y) < 7. && Is(Foot, !S).Z > F.Z+4.) { At.Knee.push_back(180.-57.3*std::acos(std::clamp((H-K).Unit().Dot((F-K).Unit()), -1., 1.))); }
			}
		}
	}
	std::printf("cm/s  walked s  steps/min (people)  cm a step (people)  knee under them (10 to 20)  hips rise, cm (3 to 5)\n");
	for (auto& [From, P] : Paces)
	{
		if (P.Steps < 8) { continue; }
		const double V = P.Way/P.Time, Step = P.Way/P.Steps, Theirs = StepFor(V, P.Legs/P.Frames/84.7);
		std::printf("%4.0f %8.0f %10.0f (%.0f) %14.0f (%.0f) %22.0f %22.1f\n", V, P.Time, 60.*P.Steps/P.Time, 60.*V/Theirs, Step, Theirs, Mid(P.Knee), Mid(P.Bob));
	}
}
