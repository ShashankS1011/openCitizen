#pragma once

#include "CoreMinimal.h"
#include "SpaceFreightTake.h"

class ASpaceCharacter;
class ASpaceSite;

// A normal first-person walk. The only placement is the start of a take.
// Accumulate evidence before the still so short drops and changes of gravity
// cannot be hidden by stopping on a good floor at the end.
struct FSpaceOrbitalTake
{
	static bool IsScenario(int32 Id) { return (Id >= 111 && Id <= 122) || (Id >= 148 && Id <= 151) || Id == 177; }
	static bool Anchorage(int32 Id) { return Id == 121 || Id == 122 || Id == 151; }
	bool Begin(int32 Scenario, ASpaceSite& Site, FVector& Floor, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Folder, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;

private:
	FSpaceFreightTake Freight;
	TWeakObjectPtr<ASpaceSite> Port;
	TArray<FVector> Route;
	FVector Look = FVector::ForwardVector;
	FVector Staff = FVector::ZeroVector;
	FString Role;
	int32 Id = 0;
	int32 Leg = 1;
	double Elapsed = 0.;
	double HeldOpen = 0.;
	double RollTime = 0.;
	double WorstSlip = 0.;
	double PeakZ = -1.e6;
	double Drop = 0.;
	double MinDeckDot = 1.;
	double MinBodyDot = 1.;
	double MinFoot = 1.e6;
	double MaxFoot = -1.e6;
	int32 Samples = 0;
	int32 MissingDeck = 0;
	bool bMoved = false;
	bool bInterrupted = false;
	bool bBoardShot = false;
	bool bThroughShot = false;
};
