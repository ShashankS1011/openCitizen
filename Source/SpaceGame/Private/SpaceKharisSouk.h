#pragma once

#include "CoreMinimal.h"
#include "SpaceCityInteriors.h"

class ASpaceSite;
class USceneComponent;
class FJsonObject;

// Optional paired conversion. Keep the room recipes for an interior reload.
// The district's clocks, hard-wired vendors and existing indices stay intact.
struct FSpaceKharisSouk
{
	static TSharedPtr<FSpaceKharisSouk> Apply(const FString& Name, const TSharedPtr<FJsonObject>& Report);
	void Furnish(FSpaceCityInteriorManifest& City) const;
	static bool Fitted(const FSpaceCityBuildingInterior& Unit);
	static void Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Unit, double Scale,
		TArray<TWeakObjectPtr<USceneComponent>>& Spawned);

private:
	TArray<FSpaceCityBuildingInterior> Rooms;
};
