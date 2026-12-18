#pragma once

#include "CoreMinimal.h"

class FJsonObject;

namespace SpaceConcord
{
	// Returns the number of additional resident anchors. Zero means the
	// unmodified NEXT city was retained.
	int32 Apply(const FString& Name, const FString& Folder, const TSharedPtr<FJsonObject>& Report);
}

