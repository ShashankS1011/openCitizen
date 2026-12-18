#pragma once

#include "CoreMinimal.h"

class APlayerController;
class ASpaceNpc;

// Optional readback of the evaluated pupil and eyelid joints. The sampler
// never changes the speaker, gaze target, camera or stage acceptance rule.
struct FSpaceGazeReview
{
	static bool Enabled();
	void Measure(int32 Id, double Time, double Dt, ASpaceNpc* Speaker,
		const APlayerController* Player, bool Reading, bool Service);
	void Save(int32 Id, const FString& Folder);

private:
	int32 Stage = INDEX_NONE;
	FString Csv;
};
