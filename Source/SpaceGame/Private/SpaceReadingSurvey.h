#pragma once

#include "Components/RectLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameters.h"
#include "SpaceArchiveSurvey.h"
#include "SpaceMeridianReading.h"

namespace SpaceReadingSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 464 && Id <= 467; }

	inline const SpaceArchiveSurvey::FView& View(int32 Id)
	{
		// Pedestrian eye height on the study floor and a physical stair
		// tread. The fourth is the longer viewfinder lens on the diorama.
		static const SpaceArchiveSurvey::FView Views[] = {
			{{-8.858, -.426, 2.856}, {-13.568, 4.412, 4.296}, 77.f},
			{{-8.961, 1.805, 2.856}, {-10.246, 1.341, 1.988}, 63.f},
			{{-6.629, 9.724, 2.856}, {-5.981, 8.74, 2.237}, 65.f},
			{{11.775, 3.245, 5.0265}, {6.862, -1.663, 4.734}, 31.f}
		};
		check(IsShot(Id));
		return Views[Id - 464];
	}

	using FBatch = UHierarchicalInstancedStaticMeshComponent;

	inline bool Installed(const ASpaceSite& Site)
	{
		if (!Site.IsModularV2() || Site.SiteName() != TEXT("meridian_next_v2") || !Site.StreetLife()) { return false; }
		TArray<FBatch*> Pieces;
		Site.GetComponents<FBatch>(Pieces);
		const FString Expected = SpaceMeridianReading::AssetPath(0);
		for (const FBatch* Batch : Pieces)
		{
			if (IsValid(Batch) && Batch->GetStaticMesh() && Batch->GetStaticMesh()->GetPathName() == Expected) { return true; }
		}
		return false;
	}

	inline bool CheckCloth(const UMaterialInterface& Material, int32& Seen)
	{
		const FString Label = Material.GetName();
		if (!Label.StartsWith(TEXT("MI_MR38_"))) { return true; }
		struct FTextile { const TCHAR* Name; float TileM; };
		static constexpr FTextile Fabric[] = {
			{TEXT("MI_MR38_LinenCream"), .126f}, {TEXT("MI_MR38_VelvetCrimson"), .162f},
			{TEXT("MI_MR38_VelvetEmerald"), .162f}, {TEXT("MI_MR38_OfficeCarpet"), .282f},
			{TEXT("MI_MR38_VelvetNavy"), .162f}
		};
		for (int32 K = 0; K < static_cast<int32>(UE_ARRAY_COUNT(Fabric)); ++K)
		{
			if (Label != Fabric[K].Name) { continue; }
			const int32 Flag = 1 << K;
			float Size = 0.f, Scale = 0.f;
			if ((Seen & Flag) != 0 ||
				!Material.GetScalarParameterValue(FMaterialParameterInfo(TEXT("PhysicalSizeM")), Size) ||
				!Material.GetScalarParameterValue(FMaterialParameterInfo(TEXT("UVScale")), Scale) || Scale <= .01f ||
				!FMath::IsFinite(Size) || !FMath::IsFinite(Scale) || FMath::Abs(Size / Scale - Fabric[K].TileM) > .00001f)
			{
				return false;
			}
			Seen |= Flag;
			return true;
		}
		return false;
	}

	inline bool Art(const ASpaceSite& Site, FString& Note)
	{
		static constexpr int32 SlotCounts[] = {8, 14, 14, 17, 13, 15};
		static_assert(UE_ARRAY_COUNT(SlotCounts) == SpaceMeridianReading::Count);
		// One bit per fine weave in CheckCloth. The figures, chairs and
		// atlas case are the only pieces carrying these instances.
		static constexpr int32 ClothMasks[] = {0, 0, 3, 31, 0, 16};
		static_assert(UE_ARRAY_COUNT(ClothMasks) == SpaceMeridianReading::Count);
		TArray<FBatch*> Pieces;
		Site.GetComponents<FBatch>(Pieces);
		Pieces.RemoveAll([](const FBatch* Item)
		{
			return !IsValid(Item) || !Item->GetStaticMesh() ||
				!Item->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianFinishes/"));
		});
		const FVector Origin = Site.ToWorld(SpaceMeridianArchive::Datum());
		constexpr int32 Wanted = SpaceMeridianReading::Count + SpaceMeridianArchive::Count;
		int32 Good = 0, Slots = 0, Weaves = 0;
		for (int32 I = 0; I < Wanted; ++I)
		{
			const bool bNew = I < SpaceMeridianReading::Count;
			const FString Path = bNew ? SpaceMeridianReading::AssetPath(I)
				: SpaceMeridianArchive::AssetPath(I - SpaceMeridianReading::Count);
			int32 Copies = 0;
			bool bReady = false;
			for (const FBatch* Batch : Pieces)
			{
				const UStaticMesh* Asset = Batch->GetStaticMesh();
				if (Asset->GetPathName() != Path) { continue; }
				++Copies;
				FTransform Pose;
				bReady = Batch->IsRegistered() && Batch->IsVisible() && Batch->GetInstanceCount() == 1 &&
					Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision &&
					Batch->GetInstanceTransform(0, Pose, true) && !Pose.ContainsNaN() &&
					FVector::Dist(Pose.GetLocation(), Origin) < 1. && Pose.GetScale3D().Equals(FVector::OneVector, .001) &&
					Pose.GetRotation().Equals(Site.GetActorQuat(), .0001) && Batch->GetNumMaterials() > 0 &&
					(!bNew || Batch->GetNumMaterials() == SlotCounts[I]);
				int32 Cloth = 0;
				for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
				{
					const UMaterialInterface* Mat = Batch->GetMaterial(Slot);
					if (!Mat || Mat != Asset->GetMaterial(Slot) ||
						!Mat->GetPathName().StartsWith(TEXT("/Game/Materials/PBR/Instances/MI_"))) { bReady = false; }
					else if (bNew)
					{
						const int32 Previous = Cloth;
						if (!CheckCloth(*Mat, Cloth)) { bReady = false; }
						if (Cloth != Previous) { ++Weaves; }
						++Slots;
					}
				}
				if (bNew && Cloth != ClothMasks[I]) { bReady = false; }
			}
			if (Copies == 1 && bReady) { ++Good; }
			else { Note += FString::Printf(TEXT(" missing_or_misaligned=%s"), *Path); }
		}
		Note += FString::Printf(TEXT(" fitted=%d/%d reading_slots=%d weaves=%d"), Good, Wanted, Slots, Weaves);
		return Good == Wanted;
	}

	inline bool Lighting(const ASpaceSite& Site, FString& Note)
	{
		TArray<URectLightComponent*> Lights;
		Site.GetComponents<URectLightComponent>(Lights);
		int32 Good = 0;
		for (int32 I = 0; I < SpaceMeridianReading::LightCount; ++I)
		{
			const auto& Expected = SpaceMeridianReading::Lens(I);
			const FVector At = Site.ToWorld(Expected.At);
			int32 Matches = 0;
			bool bLive = false;
			for (const URectLightComponent* Bar : Lights)
			{
				if (!IsValid(Bar) || FVector::Dist(Bar->GetComponentLocation(), At) > .5) { continue; }
				++Matches;
				bLive = Bar->IsRegistered() && Bar->IsVisible() && !Bar->CastShadows &&
					Bar->IntensityUnits == ELightUnits::Lumens && FMath::Abs(Bar->Intensity - Expected.Lumens) < .1 &&
					FMath::Abs(Bar->SourceWidth - Expected.WidthM * 100.) < .1 &&
					FMath::Abs(Bar->SourceHeight - Expected.HeightM * 100.) < .1 &&
					FMath::Abs(Bar->AttenuationRadius - Expected.ReachM * 100.) < .1 &&
					FVector::DotProduct(Bar->GetForwardVector(), Site.ToWorldDirection(Expected.Aim)) > .99999 &&
					FVector::DotProduct(Bar->GetRightVector(), Site.ToWorldDirection(Expected.Axis)) > .99999;
			}
			if (Matches == 1 && bLive) { ++Good; }
			else { Note += FString::Printf(TEXT(" diffuser_error=%d"), I); }
		}
		Note += FString::Printf(TEXT(" diffusers=%d/%d"), Good, SpaceMeridianReading::LightCount);
		return Good == SpaceMeridianReading::LightCount;
	}

	inline bool Verify(const ASpaceSite& Site, const AActor* Avatar, int32 Id, const FVector& Eye,
		const FVector& Forward, float Fov, FString& Note)
	{
		const auto& Frame = View(Id);
		const FVector At = Site.ToWorld(SpaceMeridianArchive::Datum() + Frame.Eye);
		const double Drift = FVector::Dist(At, Eye);
		const bool bLens = Drift < 2. && FMath::Abs(Fov - Frame.Fov) < .05f &&
			FVector::DotProduct(Forward, Site.ToWorldDirection(Frame.Target - Frame.Eye)) > .99999;
		const bool bArt = Art(Site, Note);
		const bool bLight = Lighting(Site, Note);
		double Height = -1.;
		if (UWorld* World = Site.GetWorld())
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(MeridianReadingSurvey), false, Avatar);
			for (TActorIterator<ASpaceNpc> Person(World); Person; ++Person) { Query.AddIgnoredActor(*Person); }
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, Eye, Eye - Site.GetActorUpVector() * 206., ECC_Pawn, Query))
			{
				Height = FVector::Dist(Eye, Hit.ImpactPoint);
			}
		}
		const bool bPass = bLens && bArt && bLight && FMath::Abs(Height - 162.6) < 4.;
		Note += FString::Printf(TEXT(" reading_survey=%d lens=%d drift_cm=%.3f eye_cm=%.2f fov=%.1f"),
			bPass, bLens, Drift, Height, Fov);
		return bPass;
	}
}
