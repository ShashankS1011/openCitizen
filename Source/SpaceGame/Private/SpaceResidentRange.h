#pragma once

#include <algorithm>
#include <cstdint>

// All distances in cm. A landing pad, an indoor arcade and a street have
// different demands, but all share the same portrait budget. Keep the
// low-cost walking body live while a rig is in flight.
namespace SpaceResidentRange
{
	// Count both shop staff and pedestrians. A 16-post settlement with
	// eight footpaths already has 32 residents. Use the same threshold
	// for the small-dock and urban detail policies.
	inline bool IsSmallDock(bool InteriorCity, int StaffAndWalkers)
	{
		return !InteriorCity && StaffAndWalkers < 48;
	}

	struct FPolicy
	{
		bool SmallDock;
		bool Prior;
		double Lens;
		int Limit;
		// A telescope or a rifle's sight brings people nearer than any step does: how much further everything reaches then.
		double Zoom = 1.;

		double KeepAround(bool Detailed) const
		{
			if (Prior) { return 2250.; }
			if (SmallDock) { return Detailed ? 5600. : 4750.; }
			return Detailed ? 3180. : 2340.;
		}

		double PrepareRadius() const
		{
			return Prior ? 3550. : (SmallDock ? 5600. : 4640.)*Zoom;
		}

		// On small docks a sprint covers the gap to a greeter in a
		// second or two. Prepare the nearest few when the pad first
		// comes into view, retain them on a turn back toward the ship.
		// Large cities keep their existing near-face and room budget.
		double FullRadius(int Rank) const
		{
			if (Prior) { return 2850.; }
			if (SmallDock && Rank < std::min(3,Limit)) { return 4650.; }
			return std::min(3450.*Zoom, 2850.*Lens);
		}

		// A heavy groom can arrive several frames after the CPU build.
		// Don't issue a second such burst on top of the first. A close
		// address or a conversation takes priority over a distant rig.
		bool SlotFree(uint64_t Frame, uint64_t Last, double Distance, bool Focused, int Changes) const
		{
			if (Changes>=4) { return false; }
			if (Prior || Focused || Distance<490.) { return true; }
			if (Changes) { return false; }
			return Last > Frame || Frame-Last >= (Distance<1000. ? 3u : 9u);
		}
	};
}
