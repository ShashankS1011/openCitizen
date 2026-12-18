#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceSite;

/** A real input, seat reservation and return to the pedestrian lane. */
struct FSpaceBenchTake
{
	static bool IsScenario(int32 Id) { return Id==250 || Id==251; }
	bool Begin(int32 Id,ASpaceSite& Site,ASpaceCharacter& Walker,FVector& Floor,FVector& Face);
	void Step(ASpaceCharacter& Walker,ACameraActor& Camera,const FString& Folder,double Time,double Dt);
	bool Finish(const ASpaceCharacter& Walker,const ASpaceSite& Site,const FString& Folder,FString& Note) const;

private:
	int32 Stage = INDEX_NONE, Slot = INDEX_NONE;
	FTransform Base = FTransform::Identity;
	FVector Tripod = FVector::ZeroVector;
	FVector Entry = FVector::ZeroVector;
	FVector Previous = FVector::ZeroVector, PreviousEye = FVector::ZeroVector;
	double LastTime = 0., Arrival = -1., HighStep = 0., HighEye = 0., HipError = 0.;
	int32 Into = 0, Out = 0, Frames = 0, Sat = 0, Eyes = 0;
	bool RequestedLeave = false, Correct = true, Captured = false;
	FString Csv;
};
