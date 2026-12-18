#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>
#include "SpaceCallVoice.h"

// Local casting uses the fixed order and coordinates of the authored
// posts, including currently empty ones. No stream order, live positions,
// deaths, or worker schedules participate in the choice.
namespace SpacePortraits
{
struct FHead
{
	uint32_t Face = 0;
	uint32_t Family = 0;
	bool bUpper = false;
	uint32_t Hair = 0;
};

struct FPost
{
	double X, Y, Z;
};

class FRoster
{
	struct FSeen { FPost At; FHead Model; };
	std::vector<FSeen> Used;
	struct FVoiceAt { FPost At; int Cast; };
	std::vector<FVoiceAt> Speakers;

	double Cost(FPost Spot, FHead Model) const
	{
		double Total = 0.;
		for (const FSeen& Prior : Used)
		{
			const bool SameHair = Model.Hair && Model.Hair == Prior.Model.Hair;
			if (!SameHair && Model.Family != Prior.Model.Family) { continue; }
			const double X = Spot.X - Prior.At.X;
			const double Y = Spot.Y - Prior.At.Y;
			const double Z = Spot.Z - Prior.At.Z;
			const double Range = X*X + Y*Y + Z*Z;
			if (SameHair)
			{
				const double Close = std::max(0., 1. - Range/(5100.*5100.));
				Total += .35*Close*Close;
			}
			if (Model.Family != Prior.Model.Family) { continue; }
			// Reserve a little more separation between identical faces
			// than between two cuts sculpted on the same figure.
			const bool Same = Model.Face == Prior.Model.Face;
			const double Radius = Same ? 7300. : 3650.;
			const double Overlap = std::max(0., 1. - Range/(Radius*Radius));
			Total += (Same ? 6. : 1.)*Overlap*Overlap;
		}
		return Total;
	}

public:
	// Assign the four timbres in each register across the neighbourhood.
	// Keep a resident's old voice unless a nearby post already uses it.
	// Accumulate once per post, then compare the candidate seeds in O(1).
	uint32_t Voice(FPost Spot, uint32_t Original, bool Upper, uint32_t Known = 0)
	{
		double Weight[8] = {};
		for (const auto& Prior : Speakers)
		{
			const double X = Spot.X - Prior.At.X;
			const double Y = Spot.Y - Prior.At.Y;
			const double Z = Spot.Z - Prior.At.Z;
			const double Sq = X*X + Y*Y + Z*Z;
			const double Near = std::max(0., 1. - Sq/(6200.*6200.));
			Weight[Prior.Cast] += Near*Near / (1. + Sq/(800.*800.));
		}
		uint32_t Best = Original;
		int VoiceId = SpaceCallVoice::FVoice(Original, Upper).Cast;
		for (uint32_t I=1; I<=16 && Weight[VoiceId]>0.; ++I)
		{
			// Stay outside the sequential range reserved for authored posts.
			uint32_t Key = Original ^ (0x9e3779b9u*I);
			Key = (Key ^ (Key>>16)) * 0x7feb352du;
			Key = (Key ^ (Key>>15)) * 0x846ca68bu;
			const uint32_t Seed = (Key ^ (Key>>16)) | 0x80000000u;
			const int Trial = SpaceCallVoice::FVoice(Seed, Upper).Cast;
			if (Weight[Trial] < Weight[VoiceId])
			{
				Best = Seed;
				VoiceId = Trial;
			}
		}
		// A number exchanged in an older save retains its exact timbre
		// and pitch. Loading that save mustn't recast other residents.
		Speakers.push_back({Spot,VoiceId});
		return Known ? Known : Best;
	}

	template<class Resolve>
	uint32_t Select(FPost At, uint32_t Original, Resolve HeadForSeed)
	{
		uint32_t Best = Original;
		auto Model = HeadForSeed(Original);
		if (!Model.Face || !Model.Family || !Original) { return Original; }
		double Penalty = Cost(At, Model);
		for (uint32_t I=1; I<=12 && Penalty>0.; ++I)
		{
			// Keep the voice register. Names, conversation, timers, inventory
			// and job claims continue to use the resident's original seed.
			const uint32_t Seed = (Original + 0x65C267A5u*I) & 0x7fffffffu;
			if (!Seed) { continue; }
			const auto Proposed = HeadForSeed(Seed);
			if (!Proposed.Face || !Proposed.Family || Proposed.bUpper != Model.bUpper) { continue; }
			const double Trial = Cost(At, Proposed);
			if (Trial < Penalty)
			{
				Best = Seed;
				Model = Proposed;
				Penalty = Trial;
			}
		}
		Used.push_back({At, Model});
		return Best;
	}
};
}
