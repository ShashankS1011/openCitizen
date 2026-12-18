#pragma once

#include "CoreMinimal.h"
#include "SpaceAtmosphericEntry.h"

class ASpaceShip;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UProceduralMeshComponent;
class UStaticMeshComponent;

// One translucent draw and two short-range, unshadowed reflections in
// the cockpit. Hidden until the air-relative thermal state warrants it.
struct FSpaceWyvernEntry
{
	static TSharedPtr<FSpaceWyvernEntry> Build(UStaticMeshComponent& Hull);
	void Remove();
	void Tick(const ASpaceShip& Ship, double Dt, bool bInside);
	bool Showing() const { return bVisible; }
	int32 Vertices() const { return Positions.Num(); }
	float LampLumens() const { return LastLumens; }
	double SubmitMs() const { return CpuMs; }

private:
	TWeakObjectPtr<UProceduralMeshComponent> Surface;
	TWeakObjectPtr<UMaterialInstanceDynamic> Film;
	TWeakObjectPtr<UPointLightComponent> Bounce[2];
	TArray<FVector> Positions;
	bool bVisible = false;
	double CpuMs = 0.;
	double Delay = 0.;
	double Phase = 0.;
	float LastLumens = 0.f;
	FVector LastPose = FVector(-1.,0.,0.);
	void Shape(UProceduralMeshComponent& Component, const spaceflight::entry::Thermal& Heat, bool bSwept, bool bIntakes);
};
