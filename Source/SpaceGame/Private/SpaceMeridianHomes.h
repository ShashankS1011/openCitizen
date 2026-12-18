#pragma once

#include "SpaceSite.h"

// The public street keeps the original building IDs, institutions, NPC schedule,
// chair claims and smart-object indices. Only these particular ground-level
// rooms and their exact enclosing mesh pairs belong to this optional layer.
class FSpaceMeridianHomes
{
public:
	static TSharedPtr<FSpaceMeridianHomes> Apply(const FString& Name, const FString& Directory,
		const TSharedPtr<FJsonObject>& Report);
	void Furnish(FSpaceCityInteriorManifest& City) const;
	static void Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Unit, double LampScale,
		TArray<TWeakObjectPtr<USceneComponent>>& Components);
	static bool Fitted(const FSpaceCityBuildingInterior& B)
	{
		return !B.InteriorDoors.IsEmpty() && B.InteriorDoors[0].FrameStyle == TEXT("home_pocket");
	}

private:
	TMap<FString, FSpaceCityBuildingInterior> Apartments;
};
