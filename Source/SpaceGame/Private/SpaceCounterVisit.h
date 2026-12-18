#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

namespace SpaceCounterVisit
{
	// Both tests use the actual face seen by the player, not just a live
	// role somewhere behind a shop, a projected capsule or a static marker.
	bool Validate(const ASpaceSite& Site, ASpaceCharacter& Walker, const FString& Role,
		const FVector& ExpectedFeetCm, FString& Note);
}
