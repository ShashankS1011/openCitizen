#include "SpaceRefreshment.h"
#include "SpaceCounterService.h"

#include <cassert>
#include <limits>

static void CheckCounter()
{
	using namespace SpaceCounterService;
	static_assert(Index(EDrink::None) < 0 && Index(EDrink::Spice) == 1);
	for (int cup = 0; cup < Count; ++cup)
	{
		// Full-rate numerical sweep, including the transition to friction.
		auto last = Shelf(cup);
		double speed = 0.;
		for (int frame = 0; frame <= 3100; ++frame)
		{
			const double age = frame*.001;
			const auto p = Pour(cup,age);
			assert(p.Y >= last.Y-1.e-6 && p.Y < 69.4 && p.Z == 0.);
			assert(p.X >= 4.6 && p.X < 35.);
			assert(std::hypot(p.X,p.Y-54.6) > 12.85);
			for (int i = 0; i < Count; ++i)
			{
				if (i == cup) { continue; }
				const auto neighbour = Shelf(i);
				assert(std::hypot(p.X-neighbour.X,p.Y-neighbour.Y) > 9.1);
			}
			const double next = (p.Y-last.Y)*1000.;
			assert(std::abs(next-speed) < .70);
			speed = next;
			last = p;
			if (age >= PickupAt)
			{
				assert(std::hypot(p.X-Edge.X,p.Y-Edge.Y) < .0001);
			}
			assert(Take(age) >= 0. && Take(age) <= 1.);
		}
		assert(Take(PickupAt)==1. && Take(ClearAt)==0.);
	}
	// Simulate the host approach from the positions reached on foot at
	// Highport and the capital. Include late frames and obstructed routes.
	assert(StepAmount(-.5,90.) == 0. && StepAmount(EndStep,10.) == 0.);
	assert(StepAmount(.32,205.) == 0. && StepAmount(.61,0.) == 0.);
	for (double hz : {14.,25.,60.,144.})
	{
		for (double remaining : {2.,13.,48.,86.,130.,182.})
		{
			for (int i = 0; i < 2.*hz; ++i)
			{
				const double t = i/hz;
				double move = StepAmount(t,remaining);
				assert(move >= 0. && move <= 1.);
				remaining -= move*156./hz;
				if (t >= EndStep) { assert(remaining < 2. && remaining >= 0.); }
			}
		}
	}
	for (unsigned seed : {108u,109u,45u,178u})
	{
		for (double hz : {14.,25.,60.,144.})
		{
			FPose motion;
			double span = 0.;
			for (int i = 0; i < 19*hz; ++i)
			{
				Perform(motion,1./hz,seed,false,-1,-1.);
				// Keep even the twisted corners over stone and clear
				// of the three cups, the spill mat and the coaster.
				const double a = std::abs(motion.Turn);
				const double w = 11.94*std::cos(a)+7.16*std::sin(a);
				const double h = 7.16*std::cos(a)+11.94*std::sin(a);
				assert(motion.Linen.X-w > -39.8 && motion.Linen.X+w < 1.);
				assert(motion.Linen.Y-h > -2.2 && motion.Linen.Y+h < 28.);
				span = std::max(span,std::abs(motion.Linen.X+19.5));
			}
			assert(span > 5.5);
			for (int i = 0; i < hz*3.; ++i)
			{
				const double age = i/hz;
				Perform(motion,1./hz,seed,true,2,age);
				if (age > .52 && age < 1.08)
				{
					assert(std::abs(motion.Fingertips.X-motion.Cups[2].X)<.01);
					assert(std::abs(motion.Fingertips.Y+4.68-motion.Cups[2].Y)<.01);
				}
			}
			assert(motion.Attention > .999 && motion.LookDown < .01);
		}
	}
}

int main()
{
	CheckCounter();
	using namespace SpaceRefreshment;
	static_assert(Cost(EDrink::Tea) == 2 && Cost(EDrink::Spice) == 5 && Cost(EDrink::Roast) == 3);

	FPortion Mug;
	assert(!Mug.Receive(EDrink::None) && !Mug.Sip() && !Mug.Resume());
	assert(Mug.Receive(EDrink::Tea) && !Mug.Resume() && Mug.Sip() && !Mug.Sip());
	assert(!Mug.Tick(1.2f));
	Mug.Stow();
	assert(!Mug.IsSipping() && Mug.Remaining == 3 && !Mug.Sip());
	assert(!Mug.Receive(EDrink::Spice) && Mug.Resume() && Mug.Sip());
	assert(Mug.Tick(SwallowAt));
	Mug.Stow();
	assert(Mug.Remaining == 2 && Mug.Resume() && Mug.Sip());
	assert(!Mug.Tick(std::numeric_limits<float>::quiet_NaN()));
	assert(!Mug.Tick(-.5f) && Mug.Tick(9.f) && Mug.Remaining == 1 && !Mug.IsSipping());
	assert(Mug.Sip() && Mug.Tick(1.5f) && Mug.Remaining == 0 && !Mug.CanReceive());
	Mug.Stow();
	assert(Mug.CanReceive() && !Mug.Resume());

	// The authored gesture should be independent of game and animation tick rate.
	for (float Hz : {5.f, 18.7f, 25.f, 60.f, 144.f, 240.f})
	{
		assert(Mug.Receive(EDrink::Roast));
		int Count = 0;
		for (int i = 0; i < FPortion::Servings; ++i)
		{
			assert(Mug.Sip());
			while (Mug.IsSipping())
			{
				const auto Key = PoseAt(Mug.Time);
				assert(Key.Lift >= 0 && Key.Lift <= 1 && Key.Tilt >= 0 && Key.Tilt <= 1);
				assert(Key.Swallow >= 0 && Key.Swallow <= 1);
				if (Key.Swallow > .5f) { assert(Key.Lift == 1.f && Key.Tilt > .3f); }
				if (Mug.Tick(1.f / Hz)) { ++Count; }
			}
			assert(!Mug.Tick(4.f) && Count == i + 1);
		}
		assert(!Mug.bOut && Mug.CanReceive() && Mug.Remaining == 0);
	}
	assert(PoseAt(0.f).Lift == 0 && PoseAt(Duration + .001f).Lift == 0);
	assert(PoseAt(SwallowAt).Lift == 1 && PoseAt(SwallowAt).Tilt == 1);
}
