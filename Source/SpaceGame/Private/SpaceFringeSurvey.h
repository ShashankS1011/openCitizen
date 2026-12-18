#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Materials/MaterialInterface.h"
#include "PlanetActor.h"
#include "SpaceSite.h"

namespace SpaceFringeSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 460 && Id <= 463; }
	struct FLens
	{
		FVector Eye, Target;
		float Fov;
	};

	inline const FLens& View(int32 Id)
	{
		// Absolute site metres for both control and test. A ground-relative
		// camera would move up to 37 cm between takes at the water gallery.
		static const FLens Views[] = {
			{{187.,392.,32.5265}, {146.,346.,21.5985}, 70.f},
			{{132.06,351.38,16.2904}, {151.,348.,19.0462}, 74.f},
			{{-461.48,-209.07,4.5333}, {-429.4,-232.62,8.7025}, 66.f},
			{{171.273,-439.339,18.7679}, {151.5,-390.,7.6821}, 67.f},
		};
		return Views[Id-460];
	}

	inline bool Verify(const ASpaceSite& Site, const APlanetActor& Planet, int32 Id, const FVector& Eye,
		const FVector& Forward, float Fov, bool bRequested, FString& Note)
	{
		const FLens& Lens = View(Id);
		const FVector At = Site.ToWorld(Lens.Eye);
		const FVector Ahead = (Site.ToWorld(Lens.Target)-At).GetSafeNormal();
		const double Drift = FVector::Dist(Eye, At);
		const bool bLens = Drift < 2. && FVector::DotProduct(Ahead, Forward) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		struct FFoot { const TCHAR* Name; FVector Position; double Yaw; };
		const FFoot Feet[] = {
			{TEXT("SM_kf01_dewcomb"), {167.,344.,14.7912}, -17.},
			{TEXT("SM_kf01_gallery"), {146.,349.,14.664}, -8.},
			{TEXT("SM_kf01_keel"), {-436.,-231.,2.4455}, 57.},
			{TEXT("SM_kf01_exchange"), {146.,-392.,2.745}, 81.},
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TSet<FName> Live;
		TSet<FName> Seated;
		int32 Count = 0;
		double Worst = 0.;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			if (!Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisFringe/SM_kf01_"))) { continue; }
			if (!Batch->IsRegistered() || !Batch->IsVisible() || !Batch->HasValidNaniteData()
				|| Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision
				|| Batch->GetNumMaterials() < 1 || !Batch->GetInstanceCount()) { return false; }
			for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
			{
				if (!Batch->GetMaterial(K)) { return false; }
			}
			Live.Add(Mesh->GetFName());
			const FString Key = Mesh->GetName();
			for (int32 K = 0; K < Batch->GetInstanceCount(); ++K)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(K, Pose, true) || Pose.ContainsNaN()
					|| !Pose.GetScale3D().Equals(FVector::OneVector,.001)) { return false; }
				++Count;
				const FVector P = Pose.GetLocation();
				const double Gap = (P - Planet.GroundUnder(P)).Dot(Planet.UpAt(P));
				Worst = FMath::Max(Worst, FMath::Abs(Gap));
				for (const FFoot& Foot : Feet)
				{
					if (Key != Foot.Name || FVector::Dist(P, Site.ToWorld(Foot.Position)) > 2.) { continue; }
					const double A = FMath::DegreesToRadians(Foot.Yaw);
					const FVector Aim = Site.ToWorldDirection(FVector(FMath::Cos(A), FMath::Sin(A), 0.));
					if (FVector::DotProduct(Pose.GetUnitAxis(EAxis::X), Aim) < .99998) { return false; }
					Seated.Add(Mesh->GetFName());
				}
			}
		}
		// Read the actual drawn tile below the featured structure after
		// sampling. The optional ground map is independent of the geometry.
		const FVector Footing = Site.ToWorld(Feet[Id-460].Position);
		double Surface = 0.;
		int32 Level = INDEX_NONE;
		const bool bDrawn = Planet.VisibleGround(Footing, Surface, Level);
		const UMaterialInterface* Ground = Planet.VisibleSurfaceMaterial(Footing);
		UTexture* Map = nullptr;
		const bool bMask = Ground && Ground->GetTextureParameterValue(FMaterialParameterInfo(TEXT("KarrisYards36")), Map)
			&& Map && Map->GetName() == TEXT("T_KarrisYards36");
		const bool bParts = bRequested ? Live.Num() == 18 && Count == 237 && Seated.Num() == 4 && Worst < 34.
			&& bDrawn && FMath::Abs(Surface) < 57. : Live.IsEmpty() && !Count && !bMask;
		const bool bPass = bLens && bParts;
		Note = FString::Printf(TEXT("fringe_ok=%d enabled=%d models=%d placements=%d seated=%d wear=%d level=%d ")
			TEXT("centre_cm=%.2f drawn_cm=%.2f fov=%.1f drift_cm=%.3f"),
			bPass, bRequested, Live.Num(), Count, Seated.Num(), bMask, Level, Worst, Surface, Fov, Drift);
		return bPass;
	}
}
