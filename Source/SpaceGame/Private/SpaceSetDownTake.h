#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceShip;
class AStaticMeshActor;

/** AutoQA stage 914: a fighter comes down on her wheels over low things (solar panels, a crate, a parked bike) under her wing, her
 *  belly and one foot. Pictures of where she comes to rest, and in the log how high that is and whether anything is inside her. */
struct FSpaceSetDownTake
{
	void Start(ASpaceShip& Ship);
	void Step(ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	bool Finish(ASpaceShip& Ship, FString& Note);

private:
	void Lay(ASpaceShip& Ship, int32 Index);
	void Clear();
	FTransform Pad;            // the middle of it, on its surface
	TArray<TWeakObjectPtr<AStaticMeshActor>> Things;
	int32 Case = INDEX_NONE, Shot = 0, Inside = 0;
};
