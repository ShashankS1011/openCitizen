#include "SpaceStreetRhythm.h"

#include <cassert>
#include <cstdio>
#include <cstring>
#include <limits>

using TCHAR = char;
#define TEXT(x) x
#include "SpaceStreetStories.h"
#undef TEXT

int main()
{
	using namespace SpaceStreet;
	static_assert(TopicCount >= 10);
	for (const auto& Scene : Stories)
	{
		assert(std::strlen(Scene.Question) > 7 && std::strlen(Scene.Invitation) > 7);
		assert(std::strcmp(Scene.Votes[0].Choice, Scene.Votes[1].Choice));
		for (const auto& V : Scene.Votes)
		{
			assert(std::strlen(V.Later) >= 16);
			assert(std::strcmp(V.Replies[0], V.Replies[1]));
		}
		for (int Hz : {12, 24, 30, 60, 90, 144})
		{
			const double Dt = 1. / Hz;
			FTurn Turn;
			int Started = 0;
			bool Looked[4] = {};
			const auto Hold = [](int I) { return 1.12 + 1.22 * I; };
			for (int Tick = 0; Tick < 26*Hz && !Turn.Finished; ++Tick)
			{
				const double Prior = Turn.Elapsed;
				const double Length = Turn.Length;
				const bool New = Turn.Advance(Dt);
				if (New)
				{
					assert(Prior + Dt >= Length);
					assert(Turn.Line == Started);
					assert(Turn.Speaker() == Started%2);
					assert(std::strlen(Scene.Lines[Started]) > 8);
					Turn.Length = Hold(Started++);
					assert(Turn.Talking());
				}
				assert(Turn.Response() >= 0. && Turn.Response() <= 1.);
				if (Turn.Response() > .3) { Looked[Turn.Line] = true; }
				if (Turn.Line <= 0) { assert(!Turn.KnowsBoth()); }
				if (Turn.Line >= 2) { assert(Turn.KnowsBoth()); }
			}
			assert(Turn.Finished && Started == 4 && !Turn.Talking());
			for (bool Reacted : Looked) { assert(Reacted); }
		}
	}
	FTurn Turn;
	assert(!Turn.Advance(std::numeric_limits<double>::quiet_NaN()));
	assert(Turn.Visible(false,.39));
	assert(!Turn.Advance(1.));
	assert(Turn.Visible(true, .01));
	assert(Turn.Advance(.01));
	assert(Turn.Line == 0);
	assert(Turn.Visible(false,.30));
	assert(!Turn.Visible(false,.20));
	const auto Cost = [](double Gap, double Rise, double Angle, bool Seated, bool Family)
	{
		return PairCost(235., 375., Gap, Rise, Angle, .97, Seated, false, Family);
	};
	assert(Cost(161.,15.,.92,true,true) >= 0.);
	assert(Cost(161.,15.,.92,true,true) < Cost(161.,15.,.92,true,false));
	assert(Cost(161.,15.,-.1,false,false) > 0.);
	assert(Cost(161.,15.,-.1,true,false) < 0.);
	assert(Cost(161.,242.,.92,false,true) < 0.);
	assert(Cost(350.,0.,.92,false,false) < 0.);
	assert(Cost(78.,0.,.92,false,false) < 0.);
	std::printf("%d subjects, both sides, six frame rates, interruptions and seating passed\n", TopicCount);
}
