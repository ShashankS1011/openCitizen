#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceMeridianArchive.h"
#include "SpaceSite.h"

namespace SpaceArchiveSurvey
{
	struct FView
	{
		FVector Eye;
		FVector Target;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 410 && Id <= 413; }

	inline const FView& View(int32 Id)
	{
		// Eye height 1.626 m on the pavement, west street, study floor and
		// third stair run. The actual olive crown is to the left in #411.
		static const FView Views[] = {
			{{-2.296, -15.647, 1.7915}, {.120, -8.104, 4.624}, 95.f},
			{{-20.973, -4.773, .969535}, {-15.023, -.001, 5.507}, 76.f},
			{{-9.039, 3.693, 2.856}, {-7.949, 3.403, 2.291}, 63.f},
			{{11.2, 2.28, 4.4385}, {6.319, -2.181, 4.684}, 76.f}
		};
		check(IsShot(Id));
		return Views[Id - 410];
	}

	// A report row or a package on disk alone cannot pass. Inspect the live
	// batches, exact assets, glass companions and reference frames after settle.
	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Forward,
		float Fov, FString& Note)
	{
		using namespace SpaceMeridianArchive;
		const auto& Lens = View(Id);
		const FVector At = Site.ToWorld(Datum());
		const FVector Expected = Site.ToWorld(Datum() + Lens.Eye);
		const FVector Direction = Site.ToWorldDirection(Lens.Target - Lens.Eye);
		const double OffsetCm = FVector::Dist(Expected, Eye);
		const bool bLens = OffsetCm < 2. && FVector::DotProduct(Forward, Direction) > .99999 &&
			FMath::Abs(Fov - Lens.Fov) < .05f;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		Batches.RemoveAll([](const UHierarchicalInstancedStaticMeshComponent* Item)
		{
			return !IsValid(Item) || !Item->GetStaticMesh() || !Item->GetStaticMesh()->GetName().StartsWith(TEXT("SM_ma01_"));
		});
		int32 Found = 0;
		int32 Valid = 0;
		int32 Slots = 0;
		for (int32 I = 0; I < Count; ++I)
		{
			const FString Wanted = AssetPath(I);
			int32 Copies = 0;
			bool bLive = false;
			for (const auto* Batch : Batches)
			{
				const UStaticMesh* Asset = Batch->GetStaticMesh();
				if (Asset->GetPathName() != Wanted) { continue; }
				++Copies;
				FTransform Pose;
				bLive = Batch->IsRegistered() && Batch->IsVisible() && Batch->GetInstanceCount() == 1 &&
					Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision &&
					Batch->GetInstanceTransform(0, Pose, true) && !Pose.ContainsNaN() &&
					FVector::Dist(Pose.GetLocation(), At) < 1. &&
					Pose.GetScale3D().Equals(FVector::OneVector, .001) &&
					Pose.GetRotation().Equals(Site.GetActorQuat(), .0001) && Batch->GetNumMaterials() > 0;
				for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
				{
					if (!Batch->GetMaterial(Slot)) { bLive = false; }
					else { ++Slots; }
				}
			}
			Found += Copies;
			if (Copies == 1 && bLive) { ++Valid; }
			else { Note += FString::Printf(TEXT(" missing_or_misaligned=%s"), Modules[I]); }
		}
		const bool bReady = bLens && Valid == Count && Found == Count && Site.IsModularV2() && Site.StreetLife();
		Note += FString::Printf(TEXT(" archive_survey=%d batches=%d/%d fitted=%d slots=%d fov=%.1f drift_cm=%.3f"),
			bReady, Found, Count, Valid, Slots, Fov, OffsetCm);
		return bReady;
	}
}
