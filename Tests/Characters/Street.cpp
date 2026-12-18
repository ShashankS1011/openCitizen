#include "SpaceFootway.h"
#include "SpaceCheckout.h"
#include "SpaceStreetRhythm.h"

#include <cassert>
#include <cstdio>

int main()
{
	using namespace SpaceFootway;
	const auto Slab = [](double x) { return x < 270. || x > 2670. ? 38. : 0.; };
	// The door apron is raised above a street. A stall and a pit break
	// the direct line so a guiding turn is required before both.
	const auto Clear = [&](FPoint a, FPoint b)
	{
		if (std::hypot(b.X - a.X, b.Y - a.Y) > 3600.) return false;
		for (int i = 0; i <= 100; ++i)
		{
			const double t = i * .01, x = std::lerp(a.X, b.X, t), y = std::lerp(a.Y, b.Y, t);
			if (x > 280. && x < 950. && y > -300. && y < 445.) return false;
			if (x > 1950. && x < 2500. && y < 100.) return false;
			if (std::abs(Slab(x) - 38. - std::lerp(a.Z, b.Z, t)) > 44.) return false;
		}
		return true;
	};
	int probes = 0;
	const auto Probe = [&](FPoint a, FPoint& b)
	{
		++probes;
		b.Z = Slab(b.X) - 38.;
		return Clear(a,b);
	};
	auto path = Find(3550., 0., Probe, Clear);
	assert(path.size() >= 3 && probes <= 660);
	FPoint prev{};
	for (const auto& p : path) { assert(Clear(prev, p)); prev = p; }
	assert(std::abs(prev.X - 3550.) < .01 && prev.Y == 0.);
	assert(Find(12000., 0., Probe, Clear).empty());
	assert(Find(300., 420., Probe, Clear).empty());
	probes = 0;
	assert(Find(3550., 0., Probe, Clear, 3, 7).empty());
	assert(probes <= 7);
	std::printf("Checked %.1f m street delivery via %zu grounded stops\n", prev.X*.01, path.size());

	// A shop display blocks a 4.8 m path to the street and the closest
	// door is shuttered. There is one narrow side aisle to a second exit.
	const auto Store = [](FPoint a, FPoint b)
	{
		for (int i = 0; i <= 100; ++i)
		{
			const double x = std::lerp(a.X,b.X,i*.01), y = std::lerp(a.Y,b.Y,i*.01);
			if (x < -100. || y < -220. || y > 295.) return false;
			if (x > 143. && x < 345. && y < 162.) return false;
			if (x >= 420. && y < 63.) return false;
		}
		return true;
	};
	int attempts = 0, chosen = -1;
	const auto Scan = [&](FPoint a, FPoint& b) { ++attempts; return Store(a,b); };
	std::vector<FPoint> doors{{480.,0.,0.},{489.,115.,0.}};
	assert(!Store({}, doors[1]));
	auto aisle = Connect(doors, chosen, Scan, Store);
	assert(chosen == 1 && aisle.size() >= 2 && attempts <= 280);
	prev = {};
	for (FPoint p : aisle) { assert(Store(prev,p) && Store(p,prev)); prev = p; }
	assert(prev.X == doors[1].X && prev.Y == doors[1].Y);
	attempts = 0;
	assert(Connect({doors.front()}, chosen, Scan, Store, 24).empty());
	assert(chosen == -1 && attempts <= 24);
	assert(Connect({}, chosen, Scan, Store).empty());
	assert(SpaceStreet::SharedBreak(9.55));
	assert(SpaceStreet::SharedBreak(14.5) && SpaceStreet::SharedBreak(20.55));
	assert(!SpaceStreet::SharedBreak(0.) && !SpaceStreet::SharedBreak(12.));
	std::puts("Checked shuttered shop exits, narrow aisles, search budget and breaks");

	using namespace SpaceCheckout;
	for (int seed = 0; seed < 31; ++seed)
	{
		for (int fps : {21, 36, 70, 144})
		{
			FTurn shift;
			int left = 0, right = 0;
			for (int i = 0; i < fps * 7; ++i)
			{
				const auto last = shift;
				Advance(shift, 1./fps, seed, false);
				assert(shift.Active && shift.Clock >= 0. && shift.Clock < Cycle);
				assert(shift.Left.Press * shift.Right.Press < .001);
				for (FStroke key : {shift.Left, shift.Right})
				{
					assert(key.Press >= 0. && key.Press <= 1.);
					assert(key.Lift >= 0. && key.Lift < 5.);
					if (key.Press >= .999)
						assert(key.Lift < .01 && key.Outside < .01 && key.Withdraw < .01);
				}
				if (last.Active) assert(std::abs(last.Right.Lift - shift.Right.Lift) * fps < 52.);
				if (shift.Left.Press > .99) ++left;
				if (shift.Right.Press > .99) ++right;
			}
			assert(left && right);
			for (int j = 0; j < fps; ++j) Advance(shift, 1./fps, seed, true);
			assert(shift.Waiting > .99 && shift.Right.Lift > 2. && shift.Left.Lift > 2.);
		}
	}
	std::puts("Checked 124 counter shifts, press heights, release and attention");
	int settled=0,beats=0,resumed=0;
	for (int seed=0;seed<74;++seed)
	for (int fps : {17,30,60,120})
	{
		FTurn shift;
		for(int n=0;n<fps*17;++n)
		{
			const double now=double(n)/fps;
			const bool customer=now>1. && now<8.;
			const auto before=shift;
			Advance(shift,1./fps,seed,customer,true,now>=3. && now<6.9 ? 1. : 0.);
			assert(shift.Natural);
			bool lifted=false;
			for(bool right:{false,true})
			{
				const auto& key=right?shift.Right:shift.Left;
				const auto here=Target(key);
				const auto old=Target(right?before.Right:before.Left);
				assert(here.AboveKey>=Worktop+Pad-1.e-5);
				assert(here.Side+Lateral<38. && here.Side>=0.);
				if(before.Active)
				{
					const auto d=std::hypot(here.Side-old.Side,here.Depth-old.Depth,here.AboveKey-old.AboveKey);
					assert(d*fps<157.);
				}
				if(here.Side<10.) { assert(here.AboveKey>=.18); }
				if(now>=2.5 && now<2.96)
				{
					assert(here.Side>15. && here.Depth>=2. && here.AboveKey==Worktop+Pad);
					++settled;
				}
				if(key.Gesture>.01)
				{
					assert(!lifted);
					lifted=true;
					if(key.Gesture>.55) { ++beats; }
				}
				if(now>=11. && key.Press>.99999)
				{
					assert(here.Side<.0001 && here.Depth>-.001 && here.AboveKey<.191);
					++resumed;
				}
			}
		}
	}
	assert(settled>1000 && beats>1000 && resumed>1000);
	std::printf("Counter contact: %d settled, %d reply, %d typing samples.\n",settled,beats,resumed);
}
