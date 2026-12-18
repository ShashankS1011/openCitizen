#pragma once

#include "CoreMinimal.h"

class ASpaceSite;
class FJsonObject;

namespace SpaceFrontierWorks
{
	// Only called for the exact legacy yards, immediately before their original Build path.
	void Fit(ASpaceSite& Site, const FString& Name, const TSharedPtr<FJsonObject>& Report);
}
