#pragma once

#include "CoreMinimal.h"

class UAnimSequence;

/** Up and down a flight as somebody was captured doing it, one tread to a step (Tools/qa/body/captured/stairs.py). (-PriorStairSteps) */
namespace SpaceStairs
{
	/** Game thread. False as well where the two clips are not in the game. */
	bool On();
	const UAnimSequence* Clip(bool bUp);
}
