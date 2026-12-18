#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

/** End-to-end checks at the hostel, public reservoir and wall houses. All positions
 *  after the first mark are observations or walking targets. */
struct FSpaceMedinaServiceTake
{
	bool Begin(int32 Scenario, ASpaceSite& Town, FVector& Start, FVector& Facing, FString& Note);
	void Step(ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;
	bool Done() const { return Id != 134 && Settled > 2.85; }

private:
	TWeakObjectPtr<ASpaceSite> Town;
	TArray<FVector> Path;
	FVector EndLook = FVector::ZeroVector;
	FVector StartPoint = FVector::ZeroVector;
	FVector Counter = FVector::ZeroVector;
	FVector FinalUp = FVector::ZeroVector;
	FVector CabFacing = FVector::ZeroVector;
	FVector Waiting = FVector::ZeroVector;
	int32 Id = 0;
	int32 Lift = INDEX_NONE;
	int32 FloorCount = 4;
	double ExpectedTravelCm = 1080.;
	int32 From = 0;
	int32 To = 0;
	int32 Leg = 1;
	int32 InCar = 0;
	int32 LastStop = 0;
	int32 Departures = 0;
	int32 Stops = 0;
	int32 Cycles = 0;
	double Time = 0.;
	double Dwell = 0.;
	double Settled = 0.;
	double WorstDropCm = 0.;
	double WorstDeltaCm = 0.;
	double DistanceCm = 0.;
	double Peak = -1.e6;
	bool bWasMoving = false;
	bool bUnsealed = false;
	bool bExit = false;
	bool bCalled = false;
	bool bContact = false;
	bool bStall = false;
	bool bGateShot = false;
	bool bCarShot = false;
	bool bLandingShot = false;
};
