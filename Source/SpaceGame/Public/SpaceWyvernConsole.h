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

	// In the second ship (SCALE and TO of wyvern2_dash.py): both displays and their keys stand whole in the resting view.
	constexpr double SecondScale = .74;
	inline const FVector SecondTo(745., 0., 107.);

	inline FTransform Placement(const bool bSecond = false)
	{
		const double Size = bSecond ? SecondScale : Scale;
		return FTransform(FQuat::Identity, (bSecond ? SecondTo : To) - From*Size, FVector(Size));
	}
}
