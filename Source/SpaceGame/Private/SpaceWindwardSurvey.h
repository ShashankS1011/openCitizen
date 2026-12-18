#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/Material.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceSite.h"

namespace SpaceWindwardSurvey
{
	struct FView
	{
		FVector Eye;
		FVector Target;
		FVector Travel;
		FVector Track;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 492 && Id <= 495; }
	inline bool Moving() { return FParse::Param(FCommandLine::Get(), TEXT("WindwardTravel")); }

	inline FView View(int32 Id, double Seconds = 0.)
	{
		// City metres. A lateral walk at the curved port, the chevron balconies,
		// a bank along the high avenue, and a look over the rail at low altitude.
		static const FView Views[] = {
			{{270.7,522.66,7.61}, {254.7,528.06,8.383}, {5.618,.715,.0}, {9.718,.183,.75}, 75.f},
			{{356.03,706.73,21.67}, {363.03,709.73,20.67}, {.26,-5.73,.741}, {-.13,-7.68,1.25}, 75.f},
			{{-496.6,853.6,130.}, {-361.6,956.6,87.}, {26.,-17.7,-13.}, {-28.,23.31,6.}, 72.f},
			{{164.7,449.06,70.5}, {259.7,544.06,53.5}, {48.5,3.04,-20.4}, {24.3,.5,4.}, 68.f}
		};
		check(IsShot(Id));
		FView Result = Views[Id - 492];
		if (Moving())
		{
			// Keep speed constant for the recorder. Ease in during warm-up
			// and finish before the settled pose check, without a camera cut.
			constexpr double Ramp = .36;
			constexpr double Span = 3.8;
			const double Time = FMath::Clamp(Seconds, -Ramp, Span + Ramp);
			const double Ease = Time < 0. ? FMath::Square(Time) : Time > Span ? -FMath::Square(Time - Span) : 0.;
			const double Alpha = (Time + Ease / (2. * Ramp)) / Span;
			Result.Eye += Result.Travel * Alpha;
			Result.Target += Result.Track * Alpha;
		}
		return Result;
	}

	struct FMount
	{
		FString Name;
		FTransform World;
	};

	inline bool Verify(const ASpaceSite& Site, int32 Id, double Seconds, const FVector& Eye, const FVector& Forward,
		float Fov, bool bRequested, FString& Note)
	{
		const FView Lens = View(Id, Seconds);
		const FVector Expected = Site.ToWorld(Lens.Eye);
		const FVector Aim = (Site.ToWorld(Lens.Target) - Expected).GetSafeNormal();
		const double Drift = FVector::Dist(Expected, Eye);
		const bool bLens = Drift < 2. && FVector::DotProduct(Forward, Aim) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		const bool bBay = !FParse::Param(FCommandLine::Get(), TEXT("NoMeridianBays"));
		static const TMap<FString, FString> Fixtures = {
			{TEXT("SM_mw37_wing"), TEXT("SM_mc6_curved_louver_wing_92m")},
			{TEXT("SM_mw37_cape"), TEXT("SM_mc6_bevel_hood_monolith_130m")},
			{TEXT("SM_mw37_slate"), TEXT("SM_mc6_hooded_slate_slab_155m")},
			{TEXT("SM_mw37_crown"), TEXT("SM_mc6_cornice_pilaster_tower_175m")},
			{TEXT("SM_mw37_garden"), TEXT("SM_mc6_arcology_biodome_96m")},
			{TEXT("SM_mw37_sister"), TEXT("SM_mc6_cornice_pilaster_slim_145m")},
			{TEXT("SM_mw37_crescent"), TEXT("SM_cdi2_artdeco_residential_crescent_32m")},
			{TEXT("SM_mw37_loggia"), TEXT("SM_cdi2_artdeco_residential_crescent_32m")},
			{TEXT("SM_mw37_oriel"), TEXT("SM_cdi2_artdeco_residential_crescent_32m")}
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TArray<FMount> Hosts, Skins;
		TSet<FString> Seen;
		int32 Valid = 0, Groups = 0, BayGroups = 0;
		for (const auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			const FString Name = Mesh->GetName();
			const bool bSkin = Name.StartsWith(TEXT("SM_mw37_"));
			if (!bSkin && !Fixtures.FindKey(Name)) { continue; }
			const int32 Count = Batch->GetInstanceCount();
			const bool bLive = Batch->IsRegistered() && Batch->IsVisible() && Count > 0;
			if (bSkin) { ++Groups; }
			if (!bLive) { continue; }
			if (bSkin)
			{
				if (!Fixtures.Contains(Name) || Batch->GetCollisionEnabled() != ECollisionEnabled::NoCollision
					|| !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianWindward/"))) { continue; }
				const TCHAR* Wanted = bBay ? TEXT("M_MeridianBay") : TEXT("MI_PBR_ArchGlass_CurtainWall");
				int32 Found = 0, Nulls = 0;
				for (int32 Slot = 0; Slot < Batch->GetNumMaterials(); ++Slot)
				{
					const UMaterialInterface* Mat = Batch->GetMaterial(Slot);
					if (!Mat) { ++Nulls; }
					else if (Mat->GetName() == Wanted || (bBay && Mat->GetMaterial() && Mat->GetMaterial()->GetName() == Wanted)) { ++Found; }
				}
				if (Found != 1 || Nulls != 0) { continue; }
				if (bBay) { ++BayGroups; }
				Seen.Add(Name);
				++Valid;
			}
			for (int32 I = 0; I < Count; ++I)
			{
				FTransform World;
				if (Batch->GetInstanceTransform(I, World, true) && !World.ContainsNaN())
				{
					(bSkin ? Skins : Hosts).Add(FMount{bSkin ? Fixtures[Name] : Name, World});
				}
			}
		}
		const int32 Total = Hosts.Num();
		// Check each instance and consume its matching original. Repeated
		// placements and orphans both fail even if total counts happen to agree.
		for (const FMount& Skin : Skins)
		{
			const int32 Index = Hosts.IndexOfByPredicate([&](const FMount& Host)
			{
				return Host.Name == Skin.Name && Host.World.Equals(Skin.World, .001);
			});
			if (Index != INDEX_NONE) { Hosts.RemoveAtSwap(Index, 1, EAllowShrinking::No); }
		}
		const bool bMounted = Seen.Num() == Fixtures.Num() && Valid == Groups && Skins.Num() == Total && Hosts.IsEmpty();
		const bool bPass = bLens && Site.IsModularV2() && Site.StreetLife() && Total > 400
			&& (bRequested ? bMounted : Groups == 0);
		Note += FString::Printf(TEXT(" windward_survey=%d exteriors=%d sets=%d groups=%d/%d bay_groups=%d instances=%d hosts=%d unpaired=%d travel=%d drift_cm=%.3f"),
			bPass, bRequested, Seen.Num(), Valid, Groups, BayGroups, Skins.Num(), Total, Hosts.Num(), Moving(), Drift);
		return bPass;
	}
}
