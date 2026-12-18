#pragma once

#include "CoreMinimal.h"
#include "SpaceStreetMotion.h"

class ASpaceCharacter;
class ASpaceNpc;
class ASpaceSite;
class FJsonObject;
class USceneComponent;
class UStaticMeshComponent;
class UTextRenderComponent;
struct FSpaceSmartObjectClaim;

// A single one-way lane, four stops and three cars under independent
// controllers. Kinematics are in site space so the planet can rotate and
// the origin can change without disturbing the route or seated passengers.
struct FSpaceStreetcar
{
	static TSharedPtr<FSpaceStreetcar> Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& HighLine);
	void Tick(ASpaceSite& Site, float DeltaSeconds);
	void Shutdown();
	void ReleaseSeats();
	FString Prompt(const ASpaceCharacter& By) const;
	bool TakeSeat(ASpaceCharacter& By);
	void SetDriver(int32 Car, ASpaceNpc* Driver);
	bool ClearToPause(const FVector& Feet) const;
	bool WaitToCross(const FVector& Feet,const FVector& Way,uint32 Seed,FVector& Look) const;

	static bool RefreshSeat(const ASpaceCharacter& By, FSpaceSmartObjectClaim& Slot);
	static bool FindAisle(const ASpaceCharacter& By, FSpaceSmartObjectClaim& Slot);

	// Observations used by the journey tests. No changes to motion, dwell,
	// doors or schedules are allowed by the tests.
	FTransform Frame(int32 Car) const;
	FTransform Stop(int32 Station) const;
	FTransform Ahead(int32 Car, double Metres) const;
	const SpaceStreetMotion::FCar& Service(int32 Car) const { return Cars[Car].State; }
	const ASpaceNpc* Operator(int32 Car) const;
	int32 Nearest(int32 Station) const;
	double DistanceTo(int32 Car, int32 Station) const;

private:
	static constexpr int32 Seats = 8;
	struct FVehicle
	{
		SpaceStreetMotion::FCar State;
		TWeakObjectPtr<UStaticMeshComponent> Body;
		TWeakObjectPtr<UStaticMeshComponent> Doors[2];
		TWeakObjectPtr<UStaticMeshComponent> Step;
		TWeakObjectPtr<UStaticMeshComponent> Wheels[4];
		TWeakObjectPtr<UTextRenderComponent> Display;
		TWeakObjectPtr<ASpaceNpc> Driver;
		TWeakObjectPtr<ASpaceCharacter> Occupants[Seats];
		FString Legend;
		double Delayed = 0.;
		double BellAt = .68;
	};

	struct FPedestrian
	{
		SpaceStreetMotion::FPoint At;
		ASpaceCharacter* Player = nullptr;
		ASpaceNpc* Local = nullptr;
	};
	SpaceStreetMotion::FRoad Road;
	FVehicle Cars[SpaceStreetMotion::FleetSize];
	FString Labels[SpaceStreetMotion::StopCount];
	TArray<TWeakObjectPtr<USceneComponent>> Components;
	TWeakObjectPtr<ASpaceSite> Home;
	double Wake = 0.;
	double Signs = 0.;

	bool bCurbWait=true;
	bool Read(const TSharedPtr<FJsonObject>& Service);
	bool Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Service);
	void Position(FVehicle& Car, TArrayView<ASpaceCharacter*> Guests, double OldStep, double OldDoor, double OldS);
	void UpdateDriver(FVehicle& Car, const FTransform& Old);
	void Announce(FVehicle& Car);
	int32 Select(const ASpaceCharacter& By, int32& Car) const;
	bool Occupied(const FVehicle& Car, int32 Index) const;
	FTransform PoseAt(double S) const;
};

