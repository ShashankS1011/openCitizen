#pragma once

#include "CoreMinimal.h"

class FJsonObject;

namespace SpaceCapitalQuay
{
	// Append a surveyed expansion to NEXT, independently of Atlas Walk.
	void Apply(const FString& Name, const FString& Folder, const TSharedPtr<FJsonObject>& Report, int32 ConcordCount);
}
