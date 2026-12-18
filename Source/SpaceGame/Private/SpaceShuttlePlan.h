#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

namespace SpaceShuttlePlan
{
	int32 Apply(const FString& Name, const FString& Folder, const TSharedPtr<FJsonObject>& Report, int32 Terrace);
}

