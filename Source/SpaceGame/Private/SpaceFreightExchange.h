#pragma once

#include "CoreMinimal.h"
#include "SpaceFreightShift.h"

class ASpaceSite;
class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceShip;
class FJsonObject;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTextRenderComponent;

/** A staffed dispatch shift in the public hall at the outer rim terminus. */
struct FSpaceFreightExchange
{
	static TSharedPtr<FSpaceFreightExchange> Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source, double DeckZ);
	void Tick(ASpaceSite& Site, float DeltaSeconds);
	FString Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Request(const ASpaceSite& Site, const ASpaceCharacter& By);
	void Leave();
	void Shutdown();

	// Physical QA probes use these read-only values. Progress requires
	// the same line of sight and player key presses as ordinary play.
	const SpaceFreight::FShift& State() const { return Shift; }
	FVector Reader(int32 Panel) const;
	FVector Hull(int32 Bay) const;
	double NearestTraffic(double X) const;
private:
	static constexpr int32 Ports = SpaceFreight::Ports;
	static constexpr int32 Labels = 2 * Ports + 1;
	static constexpr int32 Fleet = 9;
	bool Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source, double DeckZ);
	bool HasPilot(const ASpaceGameMode& Game) const;
	bool InHall(const ASpaceSite& Site, const ASpaceCharacter& Walker) const;
	int32 PanelAt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	void Displays();
	void Vehicles(double Seconds, bool bFullRate);

	FVector Origin = FVector::ZeroVector;
	FVector Screens[Ports + 1] = {};
	FVector Moorings[Ports] = {};
	TWeakObjectPtr<UStaticMeshComponent> Tugs[Ports];
	TWeakObjectPtr<UStaticMeshComponent> Cargo[Fleet];
	TWeakObjectPtr<UTextRenderComponent> Boards[Labels];
	TArray<TWeakObjectPtr<USceneComponent>> Components;
	TWeakObjectPtr<const ASpaceCharacter> Pilot;
	TWeakObjectPtr<ASpaceShip> Ship;
	bool bWithShip = false;
	bool bInSession = false;
	SpaceFreight::FShift Shift;
	FString LastText[Labels];
	double RefreshIn = 0.;
	double NextFreight = 0.;
};
