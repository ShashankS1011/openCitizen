#pragma once

#include "CoreMinimal.h"

class FJsonObject;

namespace SpaceWinterGarden
{
	// Add a second public lift, restore the conservatory entrance and replace
	// only verified tower footprints. Streetcar platforms are a separate opt-in.
	int32 Apply(const FString& Name, const FString& Folder, const TSharedPtr<FJsonObject>& Report, int32 ConcordCount);
}
