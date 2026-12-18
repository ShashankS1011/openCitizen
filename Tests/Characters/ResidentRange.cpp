#include "SpaceResidentRange.h"
#include <cassert>
#include <cstdio>
#include <cmath>

using SpaceResidentRange::FPolicy;

int main()
{
	constexpr int LandingRoster = 16 + 2 * 8;
	assert(SpaceResidentRange::IsSmallDock(false,LandingRoster));
	assert(!SpaceResidentRange::IsSmallDock(true,LandingRoster));
	assert(!SpaceResidentRange::IsSmallDock(false,48));
	const FPolicy dock{SpaceResidentRange::IsSmallDock(false,LandingRoster),false,1.,5}, city{false,false,1.,5}, old{true,true,1.,5};
	assert(dock.FullRadius(2)>4500. && dock.FullRadius(3)==city.FullRadius(3));
	assert(city.FullRadius(0)==2850. && city.PrepareRadius()>city.FullRadius(0));
	assert(dock.KeepAround(true)>dock.KeepAround(false));
	assert(dock.PrepareRadius()>dock.FullRadius(0));
	for (int i=0;i<9;++i)
	{
		assert(!dock.SlotFree(98+i,98,2800.,false,0));
		assert(dock.SlotFree(98+i,98,320.,false,0));
		assert(dock.SlotFree(98+i,98,2300.,true,0));
		assert(city.SlotFree(98+i,98,840.,false,0)==(i>=3));
	}
	assert(dock.SlotFree(107,98,2800.,false,0));
	assert(dock.SlotFree(0,UINT64_MAX,2900.,false,0));
	assert(!dock.SlotFree(108,98,2800.,false,1));
	assert(!dock.SlotFree(107,98,100.,true,4));
	// Two pad approaches at 6.5 m/s, turning to walk back each time.
	// A streamed rig should appear at the dock, and survive the return.
	for (int hz:{24,30,36,40,48,60,90,144})
	{
		for (auto rule:{dock,old})
		{
			bool full=false;
			int cold=0, hitches=0;
			for (int i=0;i<11*hz;++i)
			{
				const double distance=4020.-650.*std::min(2.7,2.7-std::abs(std::fmod(double(i)/hz,5.4)-2.7));
				const bool behind=std::fmod(double(i)/hz,5.4)>2.7;
				const bool detailed=(!behind || distance<rule.KeepAround(full))
					&& (full ? std::sqrt(.69)*distance : distance) < rule.FullRadius(1);
				if (detailed && !full) { if (i) { ++hitches; } else { ++cold; } }
				full=detailed;
			}
			if (rule.Prior) { assert(hitches==2 && !cold); }
			else { assert(!hitches && cold==1); }
		}
	}
	std::puts("pad turns, frame spacing, near and far priority passed");
}
