// posture <tapes>: how every act is held: for each moment where every part of the body points. For posture.py.
#include "tape.h"
#include "solve.h"
#include <algorithm>

using namespace SpaceBody;

namespace
{
	constexpr int Many = 14;
	const char* Names[Many] = {"face", "crown of the head", "chest, front", "chest, upright", "hips, upright", "hips, front", "left upper arm", "right upper arm", "left forearm", "right forearm", "left thigh", "right thigh", "left shin", "right shin"};

	/** Directions and not turns: a sleeve wrung round an arm that points where it should is seen by nobody. Arms and head against the chest, legs and chest against the hips. */
	void Look(const FPose& P, FV (&Out)[Many])
	{
		const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
		const FV Side = (P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T).Unit(), Up = (P.B[Spine2].T-P.B[Pelvis].T).Across(Side).Unit({0., 0., 1.}), Ahead = Up.Cross(Side);
		const auto Chest = [&](const FV& V) { return FV{V.Dot(Left), V.Dot(Front), V.Dot(Tall)}.Unit(); };
		const auto Hips = [&](const FV& V) { return FV{V.Dot(Side), V.Dot(Ahead), V.Dot(Up)}.Unit(); };
		Out[0] = Chest(P.B[Head].R.Turn({0., 1., 0.})); Out[1] = Chest(P.B[Head].R.Turn({1., 0., 0.}));
		Out[2] = Hips(Front); Out[3] = Hips(Tall); Out[4] = Up; Out[5] = Ahead;
		for (int S = 0; S < 2; ++S)
		{
			Out[6+S] = Chest(P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T); Out[8+S] = Chest(P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T);
			Out[10+S] = Hips(P.B[Of(Calf, S)].T-P.B[Of(Thigh, S)].T); Out[12+S] = Hips(P.B[Of(Foot, S)].T-P.B[Of(Calf, S)].T);
		}
	}
}

int main(int Num, char** Args)
{
	for (int I = 1; I < Num; ++I)
	{
		FTape T; if (!T.Read(Args[I])) { continue; }
		Resolve(T);
		std::map<std::uint32_t, float> Next;
		for (const FFrame& F : T.Frames)
		{
			// (Ten looks a second are plenty, and no more of whoever is near the camera.)
			if (F.In.bDead || F.In.Dt <= 0.f || F.Time < Next[F.Who]) { continue; }
			Next[F.Who] = F.Time+.1f;
			std::printf("%d\t%u\t%u\t%.2f\t%s\t%.2f\t%.2f\t%s", T.Stage, F.Frame, F.Who, F.Time, T.Words[F.Label].c_str(), F.In.Seated, F.In.Kneel, T.Words[F.Garment].c_str());
			FV Was[Many], Is[Many]; Look(F.Before, Was); Look(F.After, Is);
			for (int K = 0; K < Many; ++K) { std::printf("\t%.3f %.3f %.3f %.1f", Is[K].X, Is[K].Y, Is[K].Z, 57.29578*std::acos(std::clamp(Is[K].Dot(Was[K]), -1., 1.))); }
			std::puts("");
		}
	}
	std::printf("#parts"); for (const char* N : Names) { std::printf("\t%s", N); } std::puts("");
}
