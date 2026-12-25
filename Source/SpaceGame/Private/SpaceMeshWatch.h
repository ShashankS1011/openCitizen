#pragma once

#include "CoreMinimal.h"

class UWorld;

// Looks, at the moment a test picture is taken, whether the parts near the camera stand in their real shape.
// Nanite keeps the coarsest pages of every mesh in memory and streams the rest; a part whose finer pages never
// came stands there as a handful of huge triangles, and no log line says so.
namespace SpaceMeshWatch
{
	// Writes "[mesh-watch] MESHES #<stage> ..." and returns false when parts that are near, large in the picture
	// and in plain sight have nothing but their coarsest pages.
	bool Look(UWorld& World, const FVector& Eye, const FVector& Ahead, float FovDegrees, int32 Stage);
	// -MeshHeal: after the first picture the streaming pool is emptied once, the camera stays where it is.
	void HealOnce(UWorld& World);
	// After a start or a loaded game: the picture stays dark until the near meshes and the ground underfoot are there,
	// ten seconds at the most, and then fades in. Not in test runs unless they ask with -ArrivalHold; -PriorArrival: never. Not while the player is under way.
	void HoldArrival(UWorld& World);
}
