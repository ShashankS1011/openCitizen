#pragma once

#include "CoreMinimal.h"
#include "SpaceSmartObjectRegistry.h"

class ASpaceSite;
class UWorld;

/**
 * Is there room for a person at a place? The plans set furniture against walls, arches and each other, and a place that came with the
 * furniture may then lie inside one of them. Such a place is not given out, whoever asks: a stall stays unmanned, a machine unused.
 */
namespace SpacePlaceRoom
{
	enum class EIs : uint8 { NotToBeTold, Free, Blocked };

	/** The place alone, whatever site it belongs to. Only what is built and stays counts, not people or vehicles. */
	EIs Test(const UWorld& World, const FVector& Up, const FSpaceSmartObjectClaim& Place);

	/** For a customer whose own place is blocked: another one along the same front, or the place unchanged. */
	bool Beside(const UWorld& World, const FVector& Up, FSpaceSmartObjectClaim& Place, TFunctionRef<bool(const FVector&)> Taken);

	/** What a site's book of places asks, once for each. */
	FSpaceSmartObjectRegistry::FRoom For(const ASpaceSite& Site);
}
