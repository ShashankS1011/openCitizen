#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

/** What the weather means to people in the street (SpaceDailyLife). -PriorRainLife: they take no notice of it. */
namespace SpaceDailyRain
{
	/** How hard it rains or snows where the player is, 0 to 1. Said by the game mode as it draws it. */
	inline double Falling = 0.;

	/** How much of the ground round the player is white, 0 to 1: lying snow throws the light of the sky back up. */
	inline double SnowLies = 0.;

	/** For the tests: no weather at all, for as long as this is set (APlanetActor::Climate). */
	inline bool bHoldDry = false;

	inline bool Falls()
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRainLife"));
		return !bPrior && Falling > .18;
	}

	/** Something overhead: a roof, an awning, an umbrella. */
	inline bool Roofed(const UWorld& World, const FVector& Feet, const FVector& Up, const AActor* Self = nullptr)
	{
		FHitResult Met;
		return World.LineTraceSingleByChannel(Met, Feet+Up*188., Feet+Up*1400., ECC_Visibility, FCollisionQueryParams(TEXT("RainOverhead"), true, Self));
	}
}
