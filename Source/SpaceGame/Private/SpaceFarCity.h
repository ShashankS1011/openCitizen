#pragma once

#include "CoreMinimal.h"

class AActor;

/**
 * The city from far away: one skin of simple blocks in tiles, drawn from the
 * distance where the buildings themselves end. It is an actor of its own, so it
 * stays when the place is put to sleep. Only with -FarCity so far.
 */
namespace SpaceFarCity
{
	/** For Port Meridian with all its quarters, when it is complete. False if switched off or its tiles are missing. */
	bool Raise(AActor& Site);
}
