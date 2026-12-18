#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceSoukSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 414 && Id <= 417; }

	struct FLens
	{
		FVector Eye, Target;
		float Fov;
	};

	inline FVector Parcel(const FVector& P)
	{
		// West jamb datum in the original metric site frame, bearing 348 degrees.
		return FVector(-214.939239 + .978147601*P.X + .207911691*P.Y,
						3.667061 - .207911691*P.X + .978147601*P.Y,
						8.36 + P.Z);
	}

	inline const FLens& View(int32 Id)
	{
		static const FLens V[] = {
			{{-4.502,-15.818,.779},{2.725,-8.886,2.323},89.f},
			{{9.348,-4.285,1.626},{5.266,-3.743,1.434},92.f},
			{{7.436,-13.637,1.096},{3.576,-11.19,1.01},86.f},
			{{1.923,-10.882,4.843},{5.568,-11.647,4.531},90.f}
		};
		check(IsShot(Id));
		return V[Id-414];
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Forward,
		float Fov, bool bRequested, FString& Note)
	{
		const auto& Lens = View(Id);
		const FVector At = Site.ToWorld(Parcel(Lens.Eye));
		const FVector Ahead = (Site.ToWorld(Parcel(Lens.Target))-At).GetSafeNormal();
		const double Drift = FVector::Dist(Eye, At);
		const bool bLens = Drift < 2. && FVector::DotProduct(Ahead, Forward) > .99999
			&& FMath::Abs(Fov-Lens.Fov) < .05f;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TSet<FName> Live;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Asset = Batch->GetStaticMesh();
			if (!Asset->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisSouk/SM_ks01_"))) { continue; }
			FTransform Pose;
			if (!Batch->IsRegistered() || !Batch->IsVisible() || Batch->GetInstanceCount() != 1
				|| Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision
				|| !Batch->GetInstanceTransform(0, Pose, true) || Pose.ContainsNaN()
				|| !Pose.GetScale3D().Equals(FVector::OneVector,.001)
				|| Batch->GetNumMaterials() == 0) { continue; }
			bool bReady = true;
			for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
			{
				if (!Batch->GetMaterial(K)) { bReady = false; }
			}
			if (bReady) { Live.Add(Asset->GetFName()); }
		}
		int32 Houses = 0, Rooms = 0, Slots = 0;
		const auto& City = Site.CityInteriors();
		for (int32 J = 0; J < City.Buildings.Num(); ++J)
		{
			const auto& B = City.Buildings[J];
			if (!B.BuildingId.StartsWith(TEXT("medina_souk_")) ||
				!Site.CityInteriorStreamerState().IsActive(J)) { continue; }
			++Houses;
			Rooms += B.Rooms.Num();
			TArray<int32> Registered;
			Site.SmartObjects().GetBuildingSlotIds(FName(*Site.SiteName()), J, Registered);
			Slots += Registered.Num();
		}
		// Stage 414 can also capture the same unchanged lane without the flag.
		const bool bParts = bRequested ? Live.Num() == 20 && Houses == 2 && Rooms == 7 && Slots > 0
			: Id == 414 && Live.IsEmpty() && Houses == 0;
		Note = FString::Printf(TEXT("souk_survey=%d souk=%d parts=%d houses=%d rooms=%d slots=%d fov=%.1f drift_cm=%.3f"),
			bLens && bParts, bRequested, Live.Num(), Houses, Rooms, Slots, Fov, Drift);
		return bLens && bParts;
	}
}
