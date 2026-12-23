#pragma once

#include "CoreMinimal.h"

class ASpaceNpc;
class UWorld;

/** Next to the tape (-BodyTape): bodythings_<stage>.csv, what the bones of everybody near go through in the world, and the boxes of what
 * they carry. Tools/qa/body/body_check.py reads it with the tape.
 *   T,frame,who,part,cm,thing     how deep the middle of a limb is inside something solid
 *   L,frame,who,thing,place,turn,half size     something they carry, in the body's own space
 *   A,frame,who,cm     in the air: how far the lowest point of them is above what is under it, from 25 cm on (nobody seated or aboard; vaults are in it)
 *   F,frame,who,place,front|back     what the act they are at is about, in the body's own space, and which side of them belongs toward it */
namespace SpaceBodyThings
{
	void Stage(int Id);
	void Write(UWorld& World);
	void Close();
	/** Every tick of an act that is about something: where that is in the world (cm), and whether their back belongs to it (a seat, a wall leant on). Costs nothing without a tape. */
	void Focus(const ASpaceNpc& Who, const FVector& AtCm, bool bBack = false);
}
