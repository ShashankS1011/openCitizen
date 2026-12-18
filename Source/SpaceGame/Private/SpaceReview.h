#pragma once
#include "CoreMinimal.h"

// Packaged AutoQA only. -AutoQAClips=42,45 -ClipAt=-1 -ClipSeconds=6 -ClipFPS=24
// The clip time is relative to each scenario's measurement interval.
namespace SpaceReview
{
	void Tick(int32 View, double Seconds, const FString& ShotDir, int32* OutFrame = nullptr);
	// Opt in with -AsyncReviewShots on a QA run. Preserve each requested
	// lossless still without stalling the simulation or the movie clock.
	void CollectStill();
	void Finish();
}
