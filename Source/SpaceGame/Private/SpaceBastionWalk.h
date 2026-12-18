#pragma once

// Surveyed centres in the west bay of the original 16 m corner tower.
// Keep the forward and return checks on the same furniture clearances.
namespace SpaceBastionWalk
{
	struct Mark { double X,Y; };
	inline constexpr Mark Hall[] = {
		{-4.87625,-7.20}, {-1.517,-6.38}, {-1.434,-4.482},
		{-1.511,-2.608}, {-1.785,-.783}, {-1.820,.864}
	};
	inline constexpr Mark Loft[] = {
		{-2.18,-2.862}, {-2.01,-1.758}, {-1.820,.864}
	};
	inline constexpr Mark Car={-1.82,3.854};
}
