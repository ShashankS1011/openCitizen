#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

// Repeatable street views for comparing unchanged geometry to the optional
// galleries. The player stands on permanent paving, clear of both the lens
// and the two moving Dispatch lanes.
namespace SpaceGallerySurvey
{
	struct FView
	{
		FVector Stand;
		FVector Eye;
		FVector Target;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 480 && Id <= 483; }

	inline const FView& View(int32 Id)
	{
		static const FView Views[] = {
			{{336.2487,309.9827,3.7055}, {335.2938,307.5107,5.322}, {323.8159,277.7975,10.57}, 69.f},
			{{92.092,279.819,3.682}, {95.2384,278.9878,5.294}, {113.1908,257.3784,12.426}, 68.f},
			{{-99.0114,269.9498,4.14}, {-96.297,270.117,5.75}, {-60.79,280.641,10.649}, 60.f},
			{{-52.9758,311.431,3.64}, {-53.429,314.042,5.258}, {-55.628,326.711,5.496}, 68.f}
		};
		check(IsShot(Id));
		return Views[Id - 480];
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
		struct FAnchor
		{
			const TCHAR* Mesh;
			FVector Centre;
		};
		static const FAnchor Survey[] = {
			{TEXT("SM_mg39_v_watch"), {328.959,272.247,6.476}},
			{TEXT("SM_mg39_v_folio"), {110.972,248.855,6.476}},
			{TEXT("SM_mg39_v_rain"), {-60.795,271.12,3.86}},
			{TEXT("SM_mg39_lee"), {-54.417,322.417,3.64}},
			{TEXT("SM_mg39_v_post"), {-61.06,348.5,3.64}},
			{TEXT("SM_mg39_tide"), {120.76623,260.8111,6.36}}
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TSet<FString> Names;
		int32 Parts = 0, Valid = 0, Slots = 0, Solids = 0, Anchored = 0;
		bool bBaseLoaded = false, bCourt = false;
		for (const auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			const FString Name = Mesh->GetName();
			const int32 Count = Batch->GetInstanceCount();
			const bool bLive = Batch->IsRegistered() && Batch->IsVisible() && Count > 0;
			if (Name == TEXT("SM_cp36_grove")) { bCourt |= bLive; }
			if ((Id == 482 && Name == TEXT("SM_meridian_next_chunk_14"))
				|| (Id != 482 && (Name == TEXT("SM_th01_pier") || Name == TEXT("SM_meridian_next_chunk_17"))))
			{
				bBaseLoaded |= bLive;
			}
			if (!Name.StartsWith(TEXT("SM_mg39_"))) { continue; }
			const bool bUnique = !Names.Contains(Name);
			Names.Add(Name);
			Parts += Count;
			const bool bSolid = !Name.StartsWith(TEXT("SM_mg39_v_"));
			const bool bCollision = Batch->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
			if (!bUnique || !bLive || bSolid != bCollision
				|| !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianGalleries/"))
				|| Batch->GetNumMaterials() < 1) { continue; }
			if (bSolid) { ++Solids; }
			bool bOK = true;
			for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
			{
				if (Batch->GetMaterial(Slot)) { ++Slots; }
				else { bOK = false; }
			}
			for (int32 Instance = 0; Instance < Count; ++Instance)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(Instance, Pose, true) || Pose.ContainsNaN())
				{
					bOK = false;
					break;
				}
				const FVector Scale = Pose.GetScale3D();
				if (!Scale.Equals(FVector(Scale.X), .001) || Scale.X < .39 || Scale.X > 1.33
					|| (bSolid && !Scale.Equals(FVector::OneVector, .001))) { bOK = false; }
				if (Count != 1) { continue; }
				for (const FAnchor& Host : Survey)
				{
					if (Name == Host.Mesh && FVector::Dist(Pose.GetLocation(), Site.ToWorld(Host.Centre)) < 2.)
					{
						++Anchored;
					}
				}
			}
			if (bOK) { ++Valid; }
		}
		const int32 ExpectedKinds = bCourt ? 25 : 23;
		const bool bInstalled = Valid == ExpectedKinds && Names.Num() == ExpectedKinds
			&& Parts == (bCourt ? 475 : 265) && Solids == (bCourt ? 8 : 6)
			&& Slots == (bCourt ? 207 : 187) && Anchored == UE_ARRAY_COUNT(Survey);
		const bool bPass = bLens && bBaseLoaded && Site.IsModularV2() && Site.StreetLife()
			&& (bRequested ? bInstalled : Names.IsEmpty());
		Note += FString::Printf(TEXT(" gallery_survey=%d galleries=%d court=%d groups=%d/%d instances=%d anchors=%d solids=%d slots=%d drift_cm=%.3f"),
			bPass, bRequested, bCourt, Valid, Names.Num(), Parts, Anchored, Solids, Slots, Drift);
		return bPass;
	}
}
