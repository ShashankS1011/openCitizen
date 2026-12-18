#pragma once

#include <algorithm>
#include <cmath>

// A site may populate a few ticks before the arriving hull is placed.
// Treat the painted landing area on this level as reserved even on that
// first frame. It remains available to walkers on other decks and to the
// service crew, whose destinations and approaches use the actual ship.
namespace SpacePadWalk
{
	inline bool Reserved(double FlatDistanceSqM, double HeightM, double WidthM)
	{
		// Include the resident's shoulder in the stand clearance.
		const double RadiusM = .5 * WidthM + .42;
		return WidthM > 0. && std::abs(HeightM) <= 1.35 &&
			FlatDistanceSqM < RadiusM * RadiusM;
	}

	// Preserve the original walk, foot direction and stable roster key.
	// Prefer the next authored point, then the preceding one. Paths may
	// be open, so never interpolate from the last point back to the first.
	template<class TryPoint>
	bool Start(int First, int Count, TryPoint&& Try)
	{
		if (First < 0 || First >= Count) { return false; }
		if (Try(First, First, 0.)) { return true; }
		for (int Span = 1; Span < Count; ++Span)
		{
			if (First + Span < Count && Try(First + Span, First + Span, 0.)) { return true; }
			if (First >= Span && Try(First - Span, First - Span, 0.)) { return true; }
		}
		// A short link can run between two pads. Check midpoints and
		// shoulders before retiring this spawn. Every result is subject
		// to the same floor/capsule validation as the initial point.
		for (int Segment = 1; Segment < Count; ++Segment)
		{
			for (double Share : {.5, .25, .75})
			{
				if (Try(Segment-1, Segment, Share)) { return true; }
			}
		}
		return false;
	}
}
