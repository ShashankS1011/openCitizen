#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// The hands of two who have a word with each other in passing, with no line of their own to time them by. They used to wave each other in for as long
// as a turn lasted, both the same way, beginning somewhere in the middle of it. Now: at most one gesture a turn, from its beginning, as large as this one
// person does it, and in four turns out of ten none. No engine types (Tests/Characters/TalkHands.cpp).
namespace SpaceBody
{
	class FTalkHands
	{
	public:
		int Which = 0;      // 0: none this time; 1: agreeing; 2: against it
		float Time = 0.f;   // into the clip
		float Weight = 0.f; // 0 to 1

		/** bTurn: they are speaking. bAgainst: of another mind. Lengths of the two clips, seconds. */
		void Step(bool bTurn, bool bAgainst, float Agree, float Against, std::uint32_t Seed, float Dt)
		{
			if (Dt <= 0.f) { return; }
			if (!S) { S = Seed*2654435761u | 1u; for (int I = 0; I < 4; ++I) { Roll(); } Large = .5f+.4f*Roll(); }
			// (A gesture that is on is ended before another begins, and it does not come with the very first word.)
			if (bTurn && !bWas && Weight <= .001f) { Which = Roll() < .4f ? 0 : bAgainst ? 2 : 1; Wait = .1f+.5f*Roll(); Time = 0.f; bWas = true; }
			else if (!bTurn) { bWas = false; }
			const float Long = Which == 2 ? Against : Agree;
			Wait -= Dt;
			const bool bOn = Which > 0 && bWas && Wait <= 0.f && Time < Long-.75f;
			if (Which > 0 && (bOn || Share > 0.f)) { Time = std::min(Time+Dt, std::max(Long-.02f, 0.f)); }
			Share = std::clamp(Share+(bOn ? Dt/.55f : -Dt/.7f), 0.f, 1.f);
			Weight = Large*Share*Share*(3.f-2.f*Share);
			if (Weight <= .001f && !bOn && Time > .1f) { Which = 0; }
		}

	private:
		float Roll() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; return static_cast<float>(S >> 8)/16777216.f; }
		std::uint32_t S = 0;
		float Large = .7f, Wait = 0.f, Share = 0.f;
		bool bWas = false;
	};
}
