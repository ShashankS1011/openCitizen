#pragma once

#include "CoreMinimal.h"
#include "SpaceFlightSound.h"

class ASpaceShip;
class APlayerController;
struct FSpaceWyvernSound;

// Optional flight QA. Collect only the game-side mixer controls during the
// pass, then render a dry stereo take at exit even if the device was disabled.
struct FSpaceWyvernRecorder
{
	void Observe(ASpaceShip& Ship, APlayerController& Player, double Dt);
	bool WriteWave(const FString& Path) const;
private:
	struct FPoint
	{
		spaceflight::sound::Mix Targets;
		int32 Frames;
	};
	TSharedPtr<FSpaceWyvernSound> Probe;
	TArray<FPoint> Points;
	double Elapsed = 0.;
	int32 TotalFrames = 0;
};
