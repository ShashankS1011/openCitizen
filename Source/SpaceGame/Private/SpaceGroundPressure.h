#pragma once

#include "CoreMinimal.h"

class APlanetActor;
class ASpaceCharacter;
class ASpaceShip;
class UMaterialParameterCollection;

// The nearest living cover has a single, small world-space pressure
// field. Four impulses suffice for either the active ship's lift or two
// footsteps and the plants recovering behind them. Positions are stored
// in the planet frame so a world-origin shift does not move the trail.
struct FSpaceGroundPressure
{
	void Update(UWorld& World, const APlanetActor* Planet, const ASpaceCharacter* Walker,
		const ASpaceShip* Ship, const FVector& Eye, double Dt);
	int32 Source() const { return Kind; }
	double Strength() const { return Peak; }
	int32 Published() const { return Writes; }
	int32 LoadedPads() const { return Contacts; }

private:
	struct FPress
	{
		FVector At = FVector::ZeroVector;
		double Gain = 0.;
	};
	FPress Pulses[4];
	FVector Centre = FVector::ZeroVector;
	FVector Normal = FVector::UpVector;
	double Radius = 0.;
	double Peak = 0.;
	int32 Kind = 0;
	int32 Writes = 0;
	int32 Contacts = 0;
	bool bMissing = false;
	TWeakObjectPtr<const APlanetActor> LastPlanet;
	TWeakObjectPtr<UMaterialParameterCollection> Pressure;
};
