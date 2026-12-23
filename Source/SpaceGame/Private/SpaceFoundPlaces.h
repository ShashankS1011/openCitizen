// Where the settlements stand. Each was once found by a search over its world's land; the results are kept
// in Content/Data/World/found_places.json, so that no place moves when the land or the size of a world changes.
#pragma once

#include "CoreMinimal.h"
#include "PlanetTerrain.h"

namespace SpaceFoundPlaces
{
	/** The kept direction of a place on its world. False if there is none: search, and say so with Note.
	 * -PriorPlaceSearch searches for them all again. */
	bool Find(const FString& Key, const planet::TerrainModel& Terrain, planet::Vec3d& OutDir, planet::Vec3d* OutNorth = nullptr);

	/** Logs a place as a line for the table. */
	void Note(const FString& Key, const planet::TerrainModel& Terrain, const planet::Vec3d& Dir, const planet::Vec3d* North = nullptr);
}
