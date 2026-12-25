#pragma once

#include "CoreMinimal.h"

class UAnimSequence;
struct FSpaceDailyPose;

/** The captured clips of everyday acts (SpaceDailyTakes.h) for the pose. Only with -CaptureActs for now; without it every act goes by its plan. */
namespace SpaceDailyCapture
{
	/** Once, on the game's thread, before anybody begins an act. */
	void Load();
	/** The clip they stand by just now, how much of it and where in it; none: their act has no such clip. Old: what they did with a load before that, below it while the new one comes in. */
	const UAnimSequence* Stand(const FSpaceDailyPose& Pose, float& Share, float& At, bool bOld = false);
	/** The same on foot: its place is the walk's. */
	const UAnimSequence* Walk(const FSpaceDailyPose& Pose);
	/** This is the clip of somebody with the load they have. */
	bool OfLoad(const FSpaceDailyPose& Pose, const UAnimSequence* Clip);
	/** The arms lie on the body on purpose. */
	bool OnBody(const FSpaceDailyPose& Pose);
}
