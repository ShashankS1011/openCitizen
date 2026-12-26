#pragma once

#include "CoreMinimal.h"
#include "PlanetWeather.h"
#include "SpaceWyvernFreight.h"
#include "UObject/StrongObjectPtr.h"

class ASpaceCharacter;
class ASpaceShip;
class ASpaceGameMode;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USpotLightComponent;
class URectLightComponent;
class UDirectionalLightComponent;
class USceneComponent;
class USpaceDiegeticScreenComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FSpacePaint;
struct FSpaceScreenButton;
struct FSpaceCourierRack;

// Ship-local state. The ship owns all movable components. Cached button actions
// retain only a weak reference, so changing hulls also discards the old readers.
struct FSpaceWyvernCabin final : public TSharedFromThis<FSpaceWyvernCabin>
{
	using EFreight = wyvern::cabin::Freight;
	using FHit = wyvern::cabin::Hit;
	using EControl = wyvern::cabin::Control;
	struct FLine
	{
		FString Name;
		FString Detail;
		double Mass = 0.;
		EFreight Family = EFreight::Dry;
		bool bSealed = false;
	};

	bool Install(ASpaceShip& Owner, UStaticMeshComponent* Parent, TFunctionRef<UStaticMesh*(const TCHAR*)> Load);
	void Remove();
	void RetireKit();
	TSharedPtr<FSpaceCourierRack> PortableKit() const { return Courier; }
	void BuildIndicators(TFunctionRef<void(const FVector&, const FVector&, const FLinearColor&, bool)> Plate);
	void Tick(double Dt, const FVector& EyeCm);
	FString Prompt(const ASpaceCharacter& By) const;
	bool Use(ASpaceCharacter& By);
	USpaceDiegeticScreenComponent* Reader(bool bEngineering) const;
	USpaceDiegeticScreenComponent* Bedside() const;
	double DrawerFraction() const { return LockerTravel.Fraction; }
	int32 MovingDrawer() const { return ActiveDrawer; }
	double DeskFraction() const { return Desk.Fraction; }
	/** Where one of the crew stands to the worktop, in the ship's metres: clear of it as it comes down, then up to it. */
	FVector BenchStandM() const;
	/** The middle of the worktop, where the work is. */
	static FVector BenchWorkM();
	double ShadeFraction() const { return Shade.Fraction; }
	int32 CasesLoaded() const;
	double FreightKg() const { return Cargo.Total(); }
	bool IsReading() const { return bReadingLight; }
	int32 FixtureCount() const;
	UPointLightComponent* MountFixture(int32 Index, float& Lumens, FLinearColor& Color);
	bool HasBerthShadows() const { return bKeyOn; }
	bool RampIsLit() const;
	/** How far the day is up outside: 0 at night, 1 with the sun well above the horizon. */
	double Daylight() const;
	bool PanelIsLit() const;

private:
	enum class EAction : int32
	{
		Stow, Ramp, Scan, Desk, CycleLamp, Read, Shade, WorkLight, FreightPrev, FreightNext,
		SelectCase, SelectLine, BayPrev, BayNext, SelectBay, Diagnostics, Fitter, Drawer
	};
	enum class ELamp : int32 { Walkway, Cool, Reading, Lock, Amber, Count };
	TWeakObjectPtr<ASpaceShip> Ship;
	TSharedPtr<FSpaceCourierRack> Courier;
	TArray<TWeakObjectPtr<USceneComponent>> Parts;
	TStrongObjectPtr<UStaticMesh> CaseAssets[wyvern::cabin::Families];
	TStrongObjectPtr<UStaticMesh> Sundries[3];
	/** What lies in a place of the rack while it holds no freight (none before the armoured ship's rooms are imported). */
	UStaticMesh* LooseIn(int32 Bay) const;
	TWeakObjectPtr<UStaticMeshComponent> Cases[wyvern::cabin::CaseCount];
	TWeakObjectPtr<UMaterialInstanceDynamic> Locks[wyvern::cabin::CaseCount];
	TWeakObjectPtr<UMaterialInstanceDynamic> Chill[wyvern::cabin::CaseCount];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lamps[static_cast<int32>(ELamp::Count)];
	TWeakObjectPtr<UStaticMeshComponent> Leaves[wyvern::cabin::LeafCount];
	TWeakObjectPtr<UStaticMeshComponent> DeskMesh;
	TWeakObjectPtr<UBoxComponent> DeskBlock;
	TWeakObjectPtr<UStaticMeshComponent> Drawers[wyvern::cabin::DrawerCount];
	TWeakObjectPtr<UBoxComponent> DrawerBlock;
	TWeakObjectPtr<UPointLightComponent> BerthLight;
	TWeakObjectPtr<UPointLightComponent> TaskLight;
	TWeakObjectPtr<USpotLightComponent> DeskLamp;
	TWeakObjectPtr<USpotLightComponent> BedLamp;
	TWeakObjectPtr<USpotLightComponent> DoorLamp;
	TWeakObjectPtr<USpotLightComponent> RegistryLamp;
	TWeakObjectPtr<USpotLightComponent> HelmLamp;
	TWeakObjectPtr<USpotLightComponent> BerthKey;
	/** Under the lip of the dash, either side of the console (wyvern_dash.py, _kick). */
	TWeakObjectPtr<UPointLightComponent> KneeLamps[2];
	TWeakObjectPtr<URectLightComponent> Canopy;
	TWeakObjectPtr<UPointLightComponent> Bounce;
	/** Daylight through the open ramp, and what the hold sends back of it. */
	TWeakObjectPtr<URectLightComponent> Doorway;
	TWeakObjectPtr<UPointLightComponent> HoldBounce;
	/** Light from the sunlit pad on the underside of the parked ship. */
	TWeakObjectPtr<URectLightComponent> BellyBounce;
	TWeakObjectPtr<URectLightComponent> PodBounce[2]; // the same under each engine pod, which lie beyond its reach
	TWeakObjectPtr<UPointLightComponent> RampLamps[2];
	TWeakObjectPtr<USpotLightComponent> EntryLamp;
	double BellyWas = 0.;
	void UpdateBelly(const FVector& EyeCm);
	double EntryAboard = 0.;
	void UpdateRampLamps(const FVector& EyeCm);
	TWeakObjectPtr<UDirectionalLightComponent> Sun;
	double CanopyWas = 0., CanopySaid = 0.;
	double DoorwayWas = 0., DoorwaySaid = 0.;
	double CanopySec = 0.;
	TWeakObjectPtr<USpaceDiegeticScreenComponent> Readers[3];
	wyvern::cabin::Motion Desk;
	wyvern::cabin::Motion Shade{true, 1.};
	wyvern::cabin::Motion LockerTravel;
	wyvern::cabin::Loading Cargo;
	wyvern::cabin::Tray Arrangement = Cargo.Arrange(0.);
	TArray<FLine> Manifest;
	double CapacityKg = 0.;
	double SampleIn = 0.;
	double ProjectSec = 0.;
	double WeatherSampleSec = 0.;
	planet::Weather Exterior;
	double Extensions[wyvern::cabin::CaseCount] = {};
	int32 Selected = INDEX_NONE;
	int32 CargoLine = 0;
	int32 ServiceBay = 0;
	int32 Lighting = INDEX_NONE;
	float RoomGiven = 1.f, DoorGiven = 1.f;	// what of their strength the lamps have now (SpaceSeatLevel.h)
	int32 ActiveDrawer = INDEX_NONE;
	bool bAwaitingDrawer = false;
	bool bCrewLowered = false; // one of the crew let the worktop down, and will put it up again
	double BenchLookIn = 0.;
	bool bReadingLight = true;
	bool bWorkLight = true;
	bool bPools = false;
	bool bKeyOn = false;
	bool bDiagnostic = false;

	ASpaceGameMode* Game() const;
	FHit Focus(const ASpaceCharacter& By) const;
	void RefreshFreight(const ASpaceGameMode& Mode);
	void MoveBerth();
	void MoveDesk();
	void KeepBench(double Dt);
	void MoveDrawer(double Dt, bool bPresent);
	void DrawBedside(const FSpacePaint* Paint, const FString& Hover, TArray<FSpaceScreenButton>& Buttons);
	void UpdateLighting(bool bPowered, bool bNear);
	void UpdateCanopy(double Dt, const FVector& EyeCm);
	void UpdateDoorway(const FVector& EyeCm);
	void Select(int32 Bay);
	void Perform(EAction Action, int32 Index = 0);
	void Draw(bool bEngineering, const FSpacePaint* Paint, const FString& Hover, TArray<FSpaceScreenButton>& Buttons);
};
