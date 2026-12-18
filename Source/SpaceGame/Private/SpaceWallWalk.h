#pragma once

#include "CoreMinimal.h"

class FJsonValue;

namespace SpaceWallWalk
{
	using FRows = TArray<TSharedPtr<FJsonValue>>;

	// Populate the optional exterior retrofit only after validating every
	// source transform, package and elevator address. The array is retained
	// with the site report until the matching room manifest is loaded.
	bool Apply(const FString& SidecarFolder, int32 Seed, FRows& Parts, FRows& Blocks, FRows& Instances, FRows& Towers);
}
