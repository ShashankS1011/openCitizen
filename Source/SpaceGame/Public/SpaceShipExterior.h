#pragma once

#include "CoreMinimal.h"

class APlanetActor;
class UMaterialInstanceDynamic;
class UStaticMesh;
class UStaticMeshComponent;
enum class ESpaceFaction : uint8;
struct FSpaceShipClass;
struct FSpaceWyvernLift;
struct FSpaceWyvernLanding;

// Lightweight exterior for unboardable small craft. The actor owns each
// registered component. No duplicate flight deck, lights, screens or crew.
struct FSpaceShipExterior
{
	static UStaticMesh* ResolveHull(const FString& ObjectPath);
	void Build(UStaticMeshComponent& Hull, const FSpaceShipClass& Kind, const FString& Package,
		ESpaceFaction Faction, bool bHasPilot, bool bLands);
	void Pose(double Gear, double Ramp, double StrokeM = 0.0);
	void Contact(const AActor& Craft, const APlanetActor* Planet, double Dt,
		double Gear, double Ramp, double StrokeM, bool bLanded, double GapM);
	bool HasMovingParts() const { return !Moving.IsEmpty(); }
	FSpaceWyvernLift* LiftDrives() const { return Lift.Get(); }
	void Clear();

private:
	friend struct FRaiderAirRun;
	FString Model;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Layers;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Moving;
	TWeakObjectPtr<UMaterialInstanceDynamic> Reactor;
	TSharedPtr<FSpaceWyvernLift> Lift;
	TSharedPtr<FSpaceWyvernLanding> Landing;
	TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> LoadingLights;
	double AppliedSag = 0.;
	double LastGear = -1.0;
	double LastRamp = -1.0;
	double LastStrokeM = -1.0;
};

