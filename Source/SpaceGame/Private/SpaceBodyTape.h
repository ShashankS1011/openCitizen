#pragma once

#include "CoreMinimal.h"
#include "SpaceBodyRig.h"

/** -BodyTape: every pose of every detailed body, before and after the last solves, into bodytape_<stage>.bin beside the
 * pictures of a run. Tools/qa/body reads it: how much of whom is inside whom, how the feet slide, what jumps. */
namespace SpaceBodyTape
{
	bool On();
	/** From the game's thread, as a stage begins. */
	void Stage(int32 Id);
	/** From any thread. Label: what they are doing, in words. Ago: how many frames before this one it was. */
	void Put(uint32 Who, const FString& Garment, const FString& Label, const SpaceBody::FInput& In, const SpaceBody::FPose& Before, const SpaceBody::FPose& After, int32 Ago = 0);
	/** The place the body's world transform is counted from, in this stage. */
	FVector Origin(const FVector& First);
	void Close();
}
