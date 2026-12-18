#pragma once

#include "CoreMinimal.h"

class FJsonObject;

namespace SpaceMeridianFinishes
{
	// Stamp the fitted visual layer only after its host streets were
	// accepted. No change to circulation, seats or resident identities.
	void Apply(const FString& Name,const FString& Directory,const TSharedPtr<FJsonObject>& Report);
}
