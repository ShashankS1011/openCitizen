// Post-sample diagnostics for -ReviewTextureData. Conservative near-field
// candidates only. A bounds hit neither proves visibility nor requests mips.
#pragma once

#include "CoreMinimal.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"

namespace SpaceCoverReview
{
	struct FFootprint
	{
		int32 Count = 0;
		double NearestCm = DBL_MAX;
		double LargestFraction = 0.;
	};

	// Project all eight support points of the local mesh bounds in camera
	// space. Use a one-centimetre near plane for crowns crossing the eye.
	inline bool ScreenBounds(const FBox& Box, const FTransform& ToEye, double HalfX, double HalfY,
		double& Fraction)
	{
		FBox2D Rect(ForceInit);
		bool bInFront = false;
		for (int32 I = 0; I != 8; ++I)
		{
			const FVector P = ToEye.TransformPosition(FVector(
				I & 1 ? Box.Max.X : Box.Min.X, I & 2 ? Box.Max.Y : Box.Min.Y, I & 4 ? Box.Max.Z : Box.Min.Z));
			bInFront |= (P.X > 1.);
			const double D = FMath::Max(P.X, 1.);
			Rect += FVector2D(P.Y / (D * HalfX), P.Z / (D * HalfY));
		}
		if (!bInFront) { return false; }
		const double Width = FMath::Min(1., Rect.Max.X) - FMath::Max(-1., Rect.Min.X);
		const double Height = FMath::Min(1., Rect.Max.Y) - FMath::Max(-1., Rect.Min.Y);
		Fraction = .5 * FMath::Max(Width, Height);
		return Width > 0. && Height > 0.;
	}

	inline void Capture(int32 Id, const FString& Directory, const AActor& Body,
		const FTransform& Eye, float Fov, double Aspect)
	{
		if (Fov <= 1.f || Fov >= 179.f || Aspect <= 0.) { return; }
		const double HalfX = FMath::Tan(FMath::DegreesToRadians(.5 * Fov));
		const double HalfY = HalfX / Aspect;
		const FVector Origin = Eye.GetLocation();
		constexpr float Radius = 3200.f;
		TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Groups;
		Body.GetComponents(Groups);
		TMap<const UMaterialInterface*, TMap<const UStaticMesh*, FFootprint>> Materials;
		int32 Hits = 0;
		for (const UHierarchicalInstancedStaticMeshComponent* Group : Groups)
		{
			if (!IsValid(Group) || !Group->IsRegistered() || !Group->IsVisible() ||
				!Group->GetInstanceCount() || Group->Bounds.GetBox().ComputeSquaredDistanceToPoint(Origin) > Radius * Radius)
			{
				continue;
			}
			const UStaticMesh* Mesh = Group->GetStaticMesh();
			if (!IsValid(Mesh)) { continue; }
			const FBox Local = Mesh->GetBoundingBox();
			FFootprint Patch;
			for (int32 I : Group->GetInstancesOverlappingSphere(Origin, Radius, true))
			{
				FTransform World;
				if (!Group->GetInstanceTransform(I, World, true) || World.GetScale3D().IsNearlyZero()) { continue; }
				double Fraction = 0.;
				if (!ScreenBounds(Local, World.GetRelativeTransform(Eye), HalfX, HalfY, Fraction)) { continue; }
				const double D2 = Local.TransformBy(World).ComputeSquaredDistanceToPoint(Origin);
				if (D2 > Radius * Radius) { continue; }
				Patch.NearestCm = FMath::Min(Patch.NearestCm, FMath::Sqrt(D2));
				Patch.LargestFraction = FMath::Max(Patch.LargestFraction, Fraction);
				++Patch.Count;
			}
			if (!Patch.Count) { continue; }
			Hits += Patch.Count;
			TSet<const UMaterialInterface*> Used;
			for (int32 Slot = 0; Slot < Group->GetNumMaterials(); ++Slot)
			{
				const UMaterialInterface* Mat = Group->GetMaterial(Slot);
				if (!IsValid(Mat) || Used.Contains(Mat)) { continue; }
				Used.Add(Mat);
				FFootprint& Data = Materials.FindOrAdd(Mat).FindOrAdd(Mesh);
				Data.Count += Patch.Count;
				Data.NearestCm = FMath::Min(Data.NearestCm, Patch.NearestCm);
				Data.LargestFraction = FMath::Max(Data.LargestFraction, Patch.LargestFraction);
			}
		}
		FString Rows = TEXT("mesh,material,path,instances,min_cm,max_span\n");
		TArray<UTexture*> Textures;
		for (const auto& Entry : Materials)
		{
			Textures.Reset();
			Entry.Key->GetUsedTextures(Textures);
			for (const UTexture* Texture : Textures)
			{
				if (!IsValid(Texture)) { continue; }
				const FString Path = Texture->GetOutermost()->GetName();
				if (!Path.StartsWith(TEXT("/Game/")) || Path.Contains(TEXT(","))) { continue; }
				for (const auto& Mesh : Entry.Value)
				{
					const FFootprint& P = Mesh.Value;
					Rows.Appendf(TEXT("%s,%s,%s,%d,%.2f,%.6f\n"),
						*Mesh.Key->GetName(), *Entry.Key->GetName(), *Path, P.Count, P.NearestCm, P.LargestFraction);
				}
			}
		}
		const FString File = Directory / FString::Printf(TEXT("cover_%d.csv"), Id);
		if (FFileHelper::SaveStringToFile(Rows, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
		{
			UE_LOG(LogTemp, Display, TEXT("[cover-review] #%d materials=%d candidates=%d"), Id, Materials.Num(), Hits);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[cover-review] Could not save %s"), *File);
		}
	}
}
