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
		FString Material;            // a material of the city's own in place of the stock one, for roofs
		float Seed = -1.f;           // that material's number for one building
	};

	// Which coat a building wears: its own chance, leaning to the paler ones towards the middle of the city and by
	// neighbourhood. From its place alone, so the far city (Intermediate, farcity3.py) can work out the same.
	int32 CoatAt(double X, double Y, int32 Coats);

	class FTable
	{
	public:
		void Load();
		void Fit(UHierarchicalInstancedStaticMeshComponent& Shapes, int32 Coat = 0);
		// How many coats of paint the table has for this kind of part (1: all of them look alike).
		int32 Coats(const FString& MeshPath) const;
		void Report() const;

	private:
		TMap<FName, FFinish> Finishes;
		TMap<FName, FName> Everywhere;                      // material -> finish
		TMap<FName, TMap<FName, TArray<FName>>> Parts;      // mesh -> material -> finish, or one for each coat
		TMap<TPair<UMaterialInterface*, FName>, TStrongObjectPtr<UMaterialInstanceDynamic>> Made;
		int32 Slots = 0, Faults = 0;
	};
}
