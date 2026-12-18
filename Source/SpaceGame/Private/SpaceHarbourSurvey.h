#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceHarbourSurvey
{
	struct FView
	{
		FVector Stand;
		FVector Eye;
		FVector Target;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 468 && Id <= 471; }

	inline const FView& View(int32 Id)
	{
		// The first and last cameras sit at walking height. The two middle
		// lenses look back from above the water, with the observer safely
		// placed on the permanent pavement out of shot.
		static const FView Views[] = {
			{{-82.117,241.176,3.8804}, {-75.7,241.,5.49}, {-55.6,239.,8.5}, 75.f},
			{{-43.443,250.73,3.7825}, {-17.56521,219.50152,5.081}, {-2.47710,252.40660,10.339}, 64.f},
			{{350.377,306.135,3.7216}, {370.348,280.545,9.441}, {439.131,287.264,19.8}, 68.f},
			{{225.,299.95,3.6122}, {231.991,298.572,5.258}, {263.842,270.244,7.36}, 67.f}
		};
		check(IsShot(Id));
		return Views[Id - 468];
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Forward,
		float Fov, bool bRequested, FString& Note)
	{
		const FView& Lens = View(Id);
		const FVector Expected = Site.ToWorld(Lens.Eye);
		const FVector Aim = (Site.ToWorld(Lens.Target) - Expected).GetSafeNormal();
		const double Drift = FVector::Dist(Expected, Eye);
		const bool bLens = Drift < 2. && FVector::DotProduct(Forward, Aim) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		int32 Parts = 0, Valid = 0, Slots = 0;
		TSet<FString> Names;
		bool bBaseLoaded = false;
		for (const auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			const FString Name = Mesh->GetName();
			const int32 Count = Batch->GetInstanceCount();
			const bool bLive = Batch->IsRegistered() && Batch->IsVisible() && Count > 0;
			if ((Id <= 469 && Name == TEXT("SM_meridian_next_chunk_14"))
				|| (Id >= 470 && (Name == TEXT("SM_th01_pier") || Name == TEXT("SM_meridian_next_chunk_17"))))
			{
				bBaseLoaded |= bLive;
			}
			if (!Name.StartsWith(TEXT("SM_hp38_"))) { continue; }
			const bool bUnique = !Names.Contains(Name);
			Names.Add(Name);
			Parts += Count;
			if (!bUnique || !bLive || Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision
				|| !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianHarbour/"))
				|| Batch->GetNumMaterials() < 1) { continue; }
			bool bOK = true;
			for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
			{
				if (!Batch->GetMaterial(Slot)) { bOK = false; }
				else { ++Slots; }
			}
			for (int32 Instance = 0; Instance < Count; ++Instance)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(Instance, Pose, true) || Pose.ContainsNaN()
					|| !Pose.GetScale3D().Equals(FVector::OneVector, .001)) { bOK = false; break; }
			}
			if (bOK) { ++Valid; }
		}
		const bool bPass = bLens && bBaseLoaded && Site.IsModularV2() && Site.StreetLife()
			&& (bRequested ? Valid == 14 && Names.Num() == 14 && Parts == 25 && Slots == 127 : Names.IsEmpty());
		Note += FString::Printf(TEXT(" harbour_survey=%d harbour=%d base=%d groups=%d/%d instances=%d slots=%d drift_cm=%.3f"),
			bPass, bRequested, bBaseLoaded, Valid, Names.Num(), Parts, Slots, Drift);
		return bPass;
	}
}
