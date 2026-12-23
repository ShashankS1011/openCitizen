#pragma once

#include "CoreMinimal.h"

class UStaticMeshComponent;

/** The little display on the back of the rifle's sight: how many are left in it, as it stands now. The model has "30" cut into it for good. */
namespace SpaceGunCounter
{
	void Show(UStaticMeshComponent* Rifle, int32 Rounds, int32 Full);
}
