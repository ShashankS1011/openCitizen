#pragma once

#include "CoreMinimal.h"

/**
 * Which Port Meridian this run builds. The new one, when all its parts came with the package; -MeridianOld asks for the one before it,
 * whose files stay as they were. (-MeridianNext, which used to ask for the new one, still may be given.)
 */
namespace SpaceMeridianChoice
{
	bool Next();
	/** Name of the place: meridian_next_v2, meridian_v2 or meridian. Kept in a saved game, see FSpaceFactions::Rehouse. */
	FString Site();
}
