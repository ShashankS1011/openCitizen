#pragma once

#include "CoreMinimal.h"

class ASpaceNpc;

/** Who stands near the camera, in which body and with which hair: one line for each, once a second, with -NearPeople. */
namespace SpaceNearPeople
{
	bool Wanted();
	/** -PeopleParts: what the full bodies cost and which part of them. Hair, faces, clothes and all of them are left out in turn, a second each,
	 * again and again; the means come to the log every twelve seconds. Not for looking at. */
	bool Parts();
	void Weigh(const TArray<ASpaceNpc*>& Full, double Now);
	void Log(const ASpaceNpc& Who, double DistanceCm, int32 Rank, bool bInPicture, double FovDeg);
}
