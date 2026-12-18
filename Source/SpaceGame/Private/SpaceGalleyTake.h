#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class ASpaceSite;
class APlanetActor;
class ACameraActor;

/** A regular customer's visit. Teleport only between shot locations,
 * use the actual talk, purchase, inventory and seat controls in each. */
struct FSpaceGalleyTake
{
	void Start();
	void Visit(ASpaceGameMode& Realm, ASpaceCharacter& Walker, ASpaceSite& Site, APlanetActor& World,
		ACameraActor& Camera, bool& bExternal, const FString& Folder, double Dt);
	bool Finish(FString& Note) const;

private:
	enum class EStep : uint8 { Approach, Talk, Ask, Order, Goodbye, Standing, Stow, Unpack, FindSeat, Sit, Seated, FinishCup, Leave, Done, Failed };
	EStep Step = EStep::Approach;
	TWeakObjectPtr<ASpaceNpc> Server;
	FString Error;
	FString SeatName;
	int32 Before = 0;
	int32 Slot = INDEX_NONE;
	int32 Swallows = 0;
	int32 FramesAtLip = 0;
	int32 InView = 0;
	double BestView = 2.;
	int32 Stills = 0;
	double Time = 0.;
	double ClosestCm = 1000.;
	double WorstCm = 0.;
	double Tilt = 0.;
	double SeatCm = 1000.;
	bool bUsedLip = false;
	bool bSide = false;
	bool bStowChecked = false;
	bool bPaid = false;
	bool bSeat = false;
	bool bLeave = false;
	bool bMeasured = false;
	bool bShot = false;

	void Next(EStep NewStep);
	void Fail(const FString& Reason);
	void Measure(ASpaceCharacter& Walker);
	bool ChooseSeat(ASpaceCharacter& Walker, ASpaceSite& Site, APlanetActor& World);
};
