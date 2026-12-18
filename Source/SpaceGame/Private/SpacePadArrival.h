#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceShip;
class ASpaceSite;

// A berth's clear approach volume also includes the apron, and can be
// larger than the walking deck. Resolve a supported start on the live site.
namespace SpacePadArrival
{
	struct FPatch
	{
		FVector Floor = FVector::ZeroVector;
		FVector Facing = FVector::ForwardVector;
		bool bSupport = false;
		bool bRoom = false;
		bool bRamp = false;
		bool bHull = false;
		bool bWalk = false;
		int32 Index = INDEX_NONE;
		bool Clear() const { return bSupport && bRoom && bRamp && bHull && bWalk; }
	};

	FPatch Inspect(const ASpaceSite& Site, const ASpaceShip& Ship, const ASpaceCharacter& Walker, FVector Here);
	FPatch Choose(const ASpaceSite& Site, const ASpaceShip& Ship, const ASpaceCharacter& Walker);
}
