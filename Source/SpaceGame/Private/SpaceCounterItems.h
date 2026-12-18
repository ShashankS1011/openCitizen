#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// Both the resident streaming request and the counter animation use
// this order. The first three positions coincide with EDrink slots.
namespace SpaceCounterItems
{
	inline constexpr const TCHAR* Parts[] = {TEXT("prop_coffee_cup"), TEXT("prop_spice_tea_cup"),
		TEXT("prop_tea_cup"), TEXT("prop_serving_cloth")};

	inline bool Serves(const FString& Role)
	{
		return Role == TEXT("bartender") || Role == TEXT("barista") || Role == TEXT("barkeep");
	}

	inline bool Prefetch()
	{
		static const bool bEnabled = !FParse::Param(FCommandLine::Get(),TEXT("NoCounterService")) &&
			!FParse::Param(FCommandLine::Get(),TEXT("PriorCounterLoad"));
		return bEnabled;
	}
}

