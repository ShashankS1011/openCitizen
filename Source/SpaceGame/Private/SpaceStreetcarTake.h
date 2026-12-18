#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

// No timetable controls, kinematic writes or special passenger powers.
// The probes walk out into traffic, stop in a door and use a real seat.
struct FSpaceStreetcarTake
{
	static bool IsScenario(int32 Id) { return Id>=183 && Id<=185; }
	bool Begin(int32 Scenario, ASpaceSite& Town, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;

private:
	enum class ELeg
	{
		Road, Clear, Resume, Platform, Enter, Hold, Board, Aisle, Depart, Stroll, Return, Choose, Sit, Seat, Ride,
		Stand, Door, Exit, Alight, Look, End
	};

	TWeakObjectPtr<ASpaceSite> Site;
	FTransform Crossing = FTransform::Identity;
	FVector LastLook = FVector::ZeroVector;
	FVector StableFoot = FVector::ZeroVector;
	FVector LastAxis = FVector::ZeroVector;
	FVector Landing = FVector::ZeroVector;
	ELeg Leg = ELeg::Road;
	int32 Id = INDEX_NONE;
	int32 Car = INDEX_NONE;
	int32 From = INDEX_NONE;
	int32 To = INDEX_NONE;
	int32 Calls = 0;
	int32 Stops = 0;
	int32 Photos = 0;
	int32 Seat = INDEX_NONE;
	double Clock = 0.;
	double Wait = 0.;
	double Hold = 0.;
	double Crossed = 0.;
	double AtStart = 0.;
	double Distance = 0.;
	double Course = 0.;
	double Driver = 0.;
	double DriverTime = 0.;
	double FreeLook = 0.;
	double Gaze = 0.;
	double SeatSlip = 0.;
	double Sway = 0.;
	double WorstFloor = 0.;
	double Backward = 0.;
	double Forward = 0.;
	double Brake = 1.e6;
	double Slowed = 0.;
	double StopTime = 0.;
	int32 Unsafe = 0;
	bool bPrompt = false;
	bool bReturn = false;
	bool bKitAtEntry = false;
	bool bKitInSeat = false;
	bool bKitOnReturn = false;

public:
	bool Finished() const { return Leg == ELeg::End; }
};

