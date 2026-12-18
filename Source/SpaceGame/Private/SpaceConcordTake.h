#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

// Only the spawn uses placement. Every turn, pause
// and staircase beyond that point goes through normal character movement.
struct FSpaceConcordTake
{
	static bool IsCourt(int32 Scenario) { return Scenario >= 426 && Scenario <= 429; }
	static bool IsScenario(int32 Scenario) { return Scenario == 140 || Scenario == 141 || IsCourt(Scenario); }
	bool Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;
	bool Finished() const { return !Path.IsEmpty() && Leg == Path.Num(); }

private:
	struct FMark
	{
		FVector At = FVector::ZeroVector;
		FVector View = FVector::ZeroVector;
		FString Photo;
		double Wait = 0.;
	};
	TWeakObjectPtr<ASpaceSite> CivicSite;
	TArray<FMark> Path;
	FVector Up = FVector::ZeroVector;
	FVector Counter = FVector::ZeroVector;
	FVector LastPosition = FVector::ZeroVector;
	int32 Id = INDEX_NONE;
	int32 Leg = 0;
	int32 CounterLeg = INDEX_NONE;
	int32 Shutter = INDEX_NONE;
	double AtMark = 0.;
	double Travel = 0.;
	double WorstFloor = 0.;
	double MinHeight = 1.e6;
	double MaxHeight = -1.e6;
	double TimeAtCounter = 0.;
	bool bContact = false;
	bool bArrived = false;
};

