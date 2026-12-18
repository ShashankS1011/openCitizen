#pragma once

#include "CoreMinimal.h"

class FJsonObject;

namespace SpaceSaffronMarket
{
	// Substitute only the authored Sundial versions. The older restaurant
	// furniture elsewhere in the world has a different plan and origin.
	void OpenCounters(const FString& Name, const TSharedPtr<FJsonObject>& Report);

	// Returns the number of new posts. Existing bakery and clinic staff
	// keep their IDs, names and stories while using the fitted worktops.
	int32 Apply(const FString& Name, const FString& Folder, const TSharedPtr<FJsonObject>& Report, int32 ConcordCount);
}
