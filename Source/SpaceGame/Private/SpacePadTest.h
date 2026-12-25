#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class APlanetActor;
class ASpaceCharacter;
class ASpaceShip;
class ASpaceSite;

/**
 * -PlanetCityTest -CityLanding: a scripted player uses the first pad of Port Meridian as a player does. Up the ramp to the seat, up and down
 * again by hand, out over the water and back by the landing computer, out of the seat, down the ramp, off the pad, back aboard and away.
 */
namespace SpacePadTest
{
	struct FStage
	{
		APlanetActor* Planet = nullptr;
		ASpaceSite* City = nullptr;
		ASpaceShip* Ship = nullptr;
		ASpaceCharacter* Walker = nullptr;
		ACameraActor* Camera = nullptr;
		FString Pictures;
		TFunctionRef<void(bool, const FString&)> Check;
	};

	bool Asked();
	/** False once everything has been tried. */
	bool Tick(const FStage& Stage, double Dt);
}
