#pragma once

#include "CoreMinimal.h"

// The Wyvern's instrument console, taken as one piece. Every part of it (displays, bezels, switch
// rails, attitude globe, vane pointers) is modelled at full size around From. This is where the
// finished console stands: smaller, lower and a hand further from the pilot, with its top edge
// under the sill of the windscreen. wyvern_dash.py places what is baked into the hull with the
// same three numbers.
namespace wyvern::console
{
	constexpr double Scale = .78;
	inline const FVector From(732., 0., 107.);
	inline const FVector To(742., 0., 100.);

	inline FTransform Placement()
	{
		return FTransform(FQuat::Identity, To - From*Scale, FVector(Scale));
	}
}
