#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceViaductSurvey
{
	struct FView
	{
		FVector Stand;
		FVector Eye;
		FVector Target;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 448 && Id <= 451; }

	inline const FView& View(int32 Id)
	{
		// Three pedestrian tripods 1.631 m above the pavement. The last
		// view crosses the industrial yard below the East Bank bowstring.
		static const FView Views[] = {
			{{-341.48,808.365,23.657}, {-349.04,807.72,25.291}, {-359.32,806.21,31.218}, 84.f},
			{{511.505,867.505,11.498}, {507.11,868.20,13.198}, {480.66,895.61,21.341}, 72.f},
			{{92.06,435.28,5.14}, {88.17,440.66,6.771}, {43.455,474.123,25.422}, 75.f},
			{{1913.,738.,26.14}, {1913.,738.,59.}, {1954.,853.,58.7}, 85.f}
		};
		check(IsShot(Id));
		return Views[Id - 448];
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
			if ((Id == 448 && Name == TEXT("SM_meridian_next_chunk_14"))
				|| ((Id == 449 || Id == 450) && (Name == TEXT("SM_th01_pier") || Name == TEXT("SM_meridian_next_chunk_17")))
				|| (Id == 451 && Name == TEXT("SM_meridian_next_chunk_25")))
			{
				bBaseLoaded |= bLive;
			}
			if (!Name.StartsWith(TEXT("SM_hv37_"))) { continue; }
			const bool bUnique = !Names.Contains(Name);
			Names.Add(Name);
			Parts += Count;
			if (!bUnique || !bLive || Batch->GetCollisionEnabled() != ECollisionEnabled::NoCollision
				|| !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianViaduct/"))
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
			&& (bRequested ? Valid == 20 && Names.Num() == 20 && Parts == 1519 && Slots == 130 : Names.IsEmpty());
		Note += FString::Printf(TEXT(" span_survey=%d viaduct=%d base=%d groups=%d/%d instances=%d slots=%d drift_cm=%.3f"),
			bPass, bRequested, bBaseLoaded, Valid, Names.Num(), Parts, Slots, Drift);
		return bPass;
	}
}
