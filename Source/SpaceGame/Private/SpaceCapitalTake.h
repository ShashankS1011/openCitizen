#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

// First-person passenger journeys. Only the initial spawn uses placement.
// A ticket must actually transfer the walker and the physical cab must
// carry them with both door sets shut throughout the vertical movement.
struct FSpaceCapitalTake
{
	static bool IsScenario(int32 Id) { return (Id >= 156 && Id <= 161) || (Id >= 178 && Id <= 182); }
	bool Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;
	bool Finished() const { return !Path.IsEmpty() && Leg == Path.Num(); }

private:
	bool BeginGarden(ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note);
	enum class EEvent { Foot, Call, Ride, Reader, Hangar };
	struct FMark
	{
		FVector At = FVector::ZeroVector;
		FVector Face = FVector::ZeroVector;
		FString Photo;
		double Hold = 0.;
		EEvent Event = EEvent::Foot;
	};

	TArray<FMark> Path;
	TWeakObjectPtr<ASpaceSite> Station;
	FVector Up = FVector::ZeroVector;
	FVector Counter = FVector::ZeroVector;
	FVector Last = FVector::ZeroVector;
	FVector Exit = FVector::ZeroVector;
	int32 Id = INDEX_NONE;
	int32 Leg = 0;
	int32 Lift = INDEX_NONE;
	int32 From = INDEX_NONE;
	int32 To = INDEX_NONE;
	int32 Phases = 0;
	int32 PhotoLeg = INDEX_NONE;
	double Dwell = 0.;
	double Travel = 0.;
	double WorstFloor = 0.;
	double WorstSlip = 0.;
	double WorstDrift = 0.;
	double Ride = 0.;
	double GateError = -1.;
	FVector OnBoard = FVector::ZeroVector;
	bool bArrived = false;
	bool bCall = false;
	bool bRide = false;
	bool bMoved = false;
	bool bSealed = true;
	bool bTicket = false;
	bool bDisplay = false;
	bool bRider = true;
};
