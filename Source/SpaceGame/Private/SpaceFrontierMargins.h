#pragma once

#include "CoreMinimal.h"

class ASpaceSite;

namespace SpaceFrontierMargins
{
	// Called by the Frontier Works fitter, never by the old block loader.
	void Release(ASpaceSite& Site);
	void Fit(ASpaceSite& Site, const FString& SiteName);
}
