#pragma once

#include "CoreMinimal.h"

class ASpaceShip;

/**
 * Frames, splitter and fan stand in the air intakes, but no daylight finds its way in there: from outside they were plain black holes.
 * By day each mouth gets what the sky and the lip would throw back into it, as a weak spot from under the lip. By night nothing: it is no lamp.
 * -IntakeLight switches it on (off until its pictures are won); -IntakeGain= scales it.
 */
struct FSpaceIntakeLight
{
	static void Tick(ASpaceShip& Ship);
};
