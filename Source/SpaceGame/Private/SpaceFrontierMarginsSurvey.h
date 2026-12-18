#pragma once

#include "Components/RectLightComponent.h"
#include "Materials/MaterialInterface.h"
#include "SpaceFrontierSurvey.h"

namespace SpaceFrontierMarginsSurvey
{
	struct FSetting
	{
		int32 HostId;
		FVector EyeM;
		FVector AimM;
		float Fov;
		int32 Modules, Placements, Solids, Lamps, LocalFinishes;
		double Lumens, ApertureM2;
	};

	inline bool IsShot(int32 Id) { return Id >= 484 && Id <= 487; }

	inline const FSetting& Setting(int32 Id)
	{
		// Site metres including eye height. These fixed lenses are shared
		// between control and fitted shots, without a search for a clearer view.
		static const FSetting Shots[] = {
			// At the north handling gate, from the ice onto the paired tracks.
			{431, {134.47, 42.51, 1.66}, {112.78, 21.13, 4.54}, 81.f, 8, 12, 10, 13, 4, 1216200., 2.337379},
			// Beside the pressure cart, looking down the shaded side of the truss.
			{431, {44.39, 2.35, 1.52}, {50.72, 3.98, 2.27}, 83.f, 8, 12, 10, 13, 4, 1216200., 2.337379},
			// Low tripod inside the airlock to keep the whole dish under its lintel.
			{435, {-22.08, 44.50, 1.362}, {-22.14, 46.94, 1.829}, 92.f, 2, 2, 2, 5, 3, 238600., 1.721958},
			// Across the monument to the water collectors in the public square.
			{433, {55.22, 4.65, 1.72}, {42., -9.31, 5.94}, 80.f, 2, 2, 2, 6, 2, 612000., 3.060824}
		};
		return Shots[Id - 484];
	}

	inline int32 HostId(int32 Id) { return IsShot(Id) ? Setting(Id).HostId : Id; }

	inline SpaceOutpostViews::FFrame Frame(int32 Id, const ASpaceSite& Site)
	{
		const auto& Pose = Setting(Id);
		const FVector Eye = Site.ToWorld(Pose.EyeM);
		SpaceOutpostViews::FFrame View{Eye, Site.ToWorld(Pose.AimM), Pose.Fov};
		FHitResult Hit;
		const FVector End = Eye + (View.AimCm - Eye).GetSafeNormal() * 3000.;
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FrontierMarginLens), true);
		View.SightM = Site.GetWorld()->LineTraceSingleByChannel(Hit, Eye, End, ECC_Visibility, Query)
			? Hit.Distance * .01 : 30.;
		return View;
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Direction,
		float Fov, FString& Note)
	{
		const auto& Pose = Setting(Id);
		const double Drift = FVector::Dist(Eye, Site.ToWorld(Pose.EyeM));
		const bool bLens = Drift < 2. && FMath::Abs(Fov - Pose.Fov) < .05f
			&& FVector::DotProduct(Direction, Site.ToWorldDirection(Pose.AimM - Pose.EyeM)) > .99999;
		const FName Mark(TEXT("FrontierMarginsV1"));
		const bool bRequested = FParse::Param(FCommandLine::Get(), TEXT("FrontierMargins"));
		const bool bFitted = Site.ActorHasTag(Mark);
		TSet<FString> Unique, Local;
		int32 Placements = 0, Solids = 0, Lamps = 0, InRange = 0;
		double Lumens = 0., ApertureM2 = 0.;
		bool bReady = bLens && bRequested == bFitted;
		TInlineComponentArray<USceneComponent*> Added;
		Site.GetComponents(Added);
		for (const auto* Part : Added)
		{
			if (!Part || !Part->ComponentHasTag(Mark)) { continue; }
			bReady &= Part->IsRegistered() && Part->IsVisible() && bFitted;
			if (const auto* Group = Cast<UInstancedStaticMeshComponent>(Part))
			{
				const UStaticMesh* Mesh = Group->GetStaticMesh();
				if (!Mesh || !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/FrontierMargins/SM_fm01_")))
				{ return false; }
				Unique.Add(Mesh->GetPathName());
				Placements += Group->GetInstanceCount();
				if (Group->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
				{ Solids += Group->GetInstanceCount(); }
				for (int32 Slot = 0; Slot < Group->GetNumMaterials(); ++Slot)
				{
					const UMaterialInterface* Mat = Group->GetMaterial(Slot);
					if (!Mat || !Mat->GetPathName().StartsWith(TEXT("/Game/Materials/PBR/Instances/MI_")))
					{ return false; }
					if (Mat->GetName().StartsWith(TEXT("MI_PBR_FM_"))) { Local.Add(Mat->GetName()); }
				}
			}
			else if (const auto* Bar = Cast<URectLightComponent>(Part))
			{
				++Lamps;
				Lumens += Bar->Intensity;
				ApertureM2 += Bar->SourceWidth * Bar->SourceHeight * .0001;
				bReady &= !Bar->CastShadows && Bar->IntensityUnits == ELightUnits::Lumens
					&& Bar->Intensity > 0.f && Bar->AttenuationRadius > 0.f && Bar->AttenuationRadius < 900.f;
				if (FVector::Dist(Bar->GetComponentLocation(), Eye) < Bar->MaxDrawDistance)
				{ ++InRange; }
			}
			else { return false; }
		}
		Note += FString::Printf(TEXT(" margins=%d/%d modules=%d placed=%d solid=%d local_finishes=%d lights=%d in_range=%d lm=%.0f aperture_m2=%.5f drift_cm=%.3f"),
			bRequested, bFitted, Unique.Num(), Placements, Solids, Local.Num(), Lamps, InRange, Lumens, ApertureM2, Drift);
		return bReady && (!bFitted || (Unique.Num() == Pose.Modules && Placements == Pose.Placements
			&& Solids == Pose.Solids && Local.Num() == Pose.LocalFinishes && Lamps == Pose.Lamps
			&& FMath::Abs(Lumens - Pose.Lumens) < 1. && FMath::Abs(ApertureM2 - Pose.ApertureM2) < .0001
			&& (Id == 484 || InRange > 0)));
	}
}
