#pragma once

#include "CoreMinimal.h"

class ASpaceSite;
class ASpaceCharacter;
class FJsonObject;
class USceneComponent;
class UStaticMeshComponent;
class UTextRenderComponent;
struct FSpaceFreightExchange;

/**
 * A short-run passenger shuttle in the site's own gravity frame. The deck,
 * two sets of landing doors and two sliding cabin doors are actual moving
 * meshes. There is no camera cut, movement lock or change of possession.
 * Positions within the shuttle timetable are in the report's metre frame.
 */
struct FSpaceOrbitalShuttle
{
	static bool Available(const FString& SiteName);
	static bool IsDisplayOnly(const FString& Path);
	static TSharedPtr<FSpaceOrbitalShuttle> Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Report);
	void Shutdown();
	void LeaveStation();
	const FSpaceFreightExchange* Dispatch() const { return Exchange.Get(); }
	void Tick(ASpaceSite& Site, float DeltaSeconds);
	FString Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Request(const ASpaceSite& Site, const ASpaceCharacter& By);

	// The walking tests only read these values. Travel always uses the same
	// presence sensors, moving gates and load-bearing car as ordinary play.
	bool OpenAt(int32 Platform) const;
	bool Travelling() const;
	FVector CabinFloor() const;
	double StopX(int32 Platform) const { return Stops[FMath::Clamp(Platform, 0, 1)]; }

private:
	enum class EPhase : uint8 { Open, Closing, Locked, Moving, Settling, Opening };
	bool Read(const TSharedPtr<FJsonObject>& Source);
	bool Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source);
	void PlaceDoors();
	void Readouts();
	void Travel(const ASpaceSite& Site, const TArray<AActor*>& Passengers, double Seconds);
	bool Inside(const FVector& LocalM) const;
	bool AtDoor(const FVector& LocalM) const;
	int32 AimedPanel(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	double Distance(double Seconds) const;
	double JourneyTime() const;

	TSharedPtr<FSpaceFreightExchange> Exchange;
	TArray<TWeakObjectPtr<USceneComponent>> Components;
	TWeakObjectPtr<UStaticMeshComponent> Car;
	TWeakObjectPtr<UStaticMeshComponent> Doors[3][2];
	TWeakObjectPtr<UTextRenderComponent> Signs[3];
	FString LastText[3];

	double Stops[2] = {};
	double TrackY = 0.;
	double GateY = 0.;
	double DoorY = 0.;
	double LeafX = 0.;
	double TravelM = 0.;
	double DeckZ = 0.;
	double FloorZ = 0.;
	double X = 0.;
	double DoorFraction = 1.;
	double PhaseTime = 0.;
	double PollIn = 0.;
	double DepartIn = -1.;
	int32 Dock = 0;
	EPhase Phase = EPhase::Open;
	bool bWasAboard = false;
	bool bCalled = false;
	bool bHold = false;
};

