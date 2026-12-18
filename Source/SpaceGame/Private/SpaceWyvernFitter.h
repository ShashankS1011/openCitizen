#pragma once

#include "CoreMinimal.h"
#include "SpaceWyvernPreflight.h"

class ASpaceGameMode;
class ASpaceNpc;
class ASpaceShip;
enum class ESpaceBay : uint8;

// A visit belongs to the particular airframe on this pad. Residents keep
// their regular schedule, job, route following, dialogue and animation.
struct FSpaceWyvernFitter
{
	using EStation = wyvern::preflight::Station;
	using EStep = wyvern::preflight::Step;

	static bool LookOver(const ASpaceShip* Craft, ASpaceNpc& Worker);
	static bool Watch(const ASpaceShip& Craft, ASpaceNpc& Worker, FVector& Direction);
	static bool KeepClear(const ASpaceShip* Craft, ASpaceNpc& Worker);
	static bool CanAsk(const ASpaceShip* Craft, const ASpaceNpc& Speaker);
	static FString Question(const ASpaceShip& Craft);
	static FString Answer(ASpaceShip& Craft, ASpaceNpc& Speaker);
	static void Call(ASpaceShip& Craft, ASpaceGameMode& Mode);
	static FString Key(const ASpaceShip& Craft);
	static void Tick(ASpaceShip& Craft, double Dt);
	static void Cancel(ASpaceShip& Craft);
	static int32 Lamp(const ASpaceShip& Craft, ESpaceBay Bay);
	static int32 Checking(const ASpaceShip& Craft);

	static const FSpaceWyvernFitter* Active(const ASpaceShip& Craft);
	EStep Step() const { return Check.Now; }
	ASpaceNpc* Resident() const;
	int32 Waypoints(FVector& NextCm, double& BlockedSec) const;
	bool Passed() const { return Check.Passed; }

private:
	static bool Parked(const ASpaceShip& Craft);
	static bool Available(const ASpaceShip& Craft, const ASpaceNpc& Worker);
	static bool Dispatch(const ASpaceShip& Craft, ASpaceNpc& Worker, EStation Station, bool bBooked);
	static bool Send(ASpaceShip& Craft, ASpaceNpc& Worker);
	static bool AtStation(const ASpaceShip& Craft, const ASpaceNpc& Worker, EStation Station, bool bThere);
	static void Release(const ASpaceShip& Craft, ASpaceNpc& Worker);
	static bool Good(const ASpaceShip& Craft);
	FString Summary() const;
	TWeakObjectPtr<ASpaceNpc> Hand;
	wyvern::preflight::Visit Check;
	int32 Retries = 0;
	double Recheck = 0.;
};
