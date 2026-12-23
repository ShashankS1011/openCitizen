#pragma once

#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"

class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;

// Finishes with true values for Port Meridian: how much light its paving and walls give back.
// A table says which finish a surface gets: by kind of building, or everywhere. Nothing changes without
// -MeridianFinishes=<table>, and the shared materials are never written to: each finish is a copy in memory.
namespace SpaceMeridianStone
{
	struct FFinish
	{
		FLinearColor Tint = FLinearColor::White;
		float Light = .9f;           // the master's "AlbedoCalibration"
		float Metal = 0.f;
		float RoughLow = .5f, RoughHigh = .8f;
		float Relief = -1.f;         // below 0: as the source has it
		float Size = -1.f;           // metres to one repeat of the scan
		FString Scan;                // another base scan, T_PBR_<Scan>_Col and its maps
	};

	class FTable
	{
	public:
		void Load();
		void Fit(UHierarchicalInstancedStaticMeshComponent& Shapes);
		void Report() const;

	private:
		TMap<FName, FFinish> Finishes;
		TMap<FName, FName> Everywhere;                      // material -> finish
		TMap<FName, TMap<FName, FName>> Parts;              // mesh -> material -> finish
		TMap<TPair<UMaterialInterface*, FName>, TStrongObjectPtr<UMaterialInstanceDynamic>> Made;
		int32 Slots = 0, Faults = 0;
	};
}
