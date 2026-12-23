#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceNpc;
class ASpaceSite;

/** Opt-in AutoQA take: eight people in a row on the landing pad, for looking at what they wear. Run with -ResidentBudget=16. */
struct FSpaceWardrobeTake
{
	static bool IsScenario(int32 Id) { return Id == 755 || Id == 756; }

	void Start(int32 Id, ASpaceSite& Site, const FVector& At, const FVector& Forward, const FVector& Up);
	void Step(int32 Id, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	bool Finish(FString& Note);

private:
	TArray<TWeakObjectPtr<ASpaceNpc>> Row;
	FVector Ahead = FVector::ForwardVector, Side = FVector::RightVector, Up = FVector::UpVector;
	int32 Stills = 0;
};
