#pragma once

#include "CoreMinimal.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "UObject/StrongObjectPtr.h"

// The nine decorative plants have no walkable collision. Keep the original
// layout keys, transforms and bounds so they are batched exactly once.
namespace SpaceMeridianNursery
{
	struct FCollection
	{
		TArray<TStrongObjectPtr<UStaticMesh>> Growth;
		TStrongObjectPtr<UMaterialInterface> Soil;
		TStrongObjectPtr<UMaterialInterface> Basin;

		void Prepare(TMap<FString,UStaticMesh*>& Visuals, bool bGardens)
		{
			if (bGardens || FParse::Param(FCommandLine::Get(),TEXT("MeridianBasin")))
			{
				const FString Package = TEXT("/Game/Art/Modular/MeridianNursery/M_MeridianBasin");
				if (FPackageName::DoesPackageExist(Package))
				{
					Basin.Reset(LoadObject<UMaterialInterface>(nullptr,*(Package+TEXT(".M_MeridianBasin"))));
				}
				UE_LOG(LogTemp,Display,TEXT("[meridian-nursery] basin=%d"),Basin.IsValid());
			}
			if (bGardens || FParse::Param(FCommandLine::Get(),TEXT("MeridianLoam")))
			{
				const FString Package = TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_ForestFloorVmcjadofw");
				if (FPackageName::DoesPackageExist(Package))
				{
					Soil.Reset(LoadObject<UMaterialInterface>(nullptr,*(Package+TEXT(".MI_MS_ForestFloorVmcjadofw"))));
				}
				UE_LOG(LogTemp,Display,TEXT("[meridian-nursery] soil=%d"),Soil.IsValid());
			}
			if (!bGardens && !FParse::Param(FCommandLine::Get(),TEXT("MeridianNursery"))) { return; }
			static const TCHAR* Keys[] = {
				TEXT("cp36_plant_rush"),TEXT("cp36_plant_iris"),TEXT("cp36_plant_bay"),
				TEXT("mg39_v_quince"),TEXT("mg39_v_broom"),TEXT("mg39_v_mallow"),
				TEXT("mg39_v_maiden"),TEXT("mg39_v_mat"),TEXT("mg39_v_clover")
			};
			TMap<FString,UStaticMesh*> Ready;
			for (const TCHAR* Key : Keys)
			{
				const FString Name = FString(TEXT("SM_"))+Key;
				const FString Package = TEXT("/Game/Art/Modular/MeridianNursery/")+Name;
				if (!FPackageName::DoesPackageExist(Package))
				{
					UE_LOG(LogTemp,Warning,TEXT("[meridian-nursery] missing %s, keeping the original beds"),*Package);
					Growth.Reset();
					return;
				}
				UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+Name));
				if (!Mesh || Mesh->GetStaticMaterials().Num()!=1 || !Mesh->GetMaterial(0))
				{
					UE_LOG(LogTemp,Warning,TEXT("[meridian-nursery] invalid %s, keeping the original beds"),*Package);
					Growth.Reset();
					return;
				}
				Growth.Emplace(Mesh);
				const FString Origin = Name.StartsWith(TEXT("SM_cp36_")) ? TEXT("MeridianCivic") : TEXT("MeridianGalleries");
				Ready.Add(TEXT("/Game/Art/Modular/")+Origin+TEXT("/")+Name+TEXT(".")+Name,Mesh);
			}
			Visuals.Append(Ready);
			UE_LOG(LogTemp,Display,TEXT("[meridian-nursery] ready=%d"),Growth.Num());
		}

		void Apply(const FString& Path,UHierarchicalInstancedStaticMeshComponent& Shapes) const
		{
			if ((Soil.IsValid() || Basin.IsValid()) && Path.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_lot"))
				&& Path.EndsWith(TEXT("_yard")))
			{
				// Only the insets use these slots. Read the original mesh in case
				// the site has already applied a weathered instance to the bed.
				for (int32 I=0; I<Shapes.GetNumMaterials(); ++I)
				{
					const UMaterialInterface* Finish = Shapes.GetStaticMesh() ? Shapes.GetStaticMesh()->GetMaterial(I) : nullptr;
					if (!Finish) { continue; }
					if (Basin.IsValid() && Finish->GetName()==TEXT("MI_PBR_WaterBasin_Opaque"))
					{
						Shapes.SetMaterial(I,Basin.Get());
					}
					else if (Soil.IsValid() && Finish->GetName()==TEXT("MI_PBR_DesertDirt"))
					{
						Shapes.SetMaterial(I,Soil.Get());
					}
				}
			}
			if (Growth.IsEmpty() || (!Path.Contains(TEXT(".SM_cp36_plant_")) && !Path.Contains(TEXT(".SM_mg39_v_")))) { return; }
			const UStaticMesh* Actual = Shapes.GetStaticMesh();
			for (const TStrongObjectPtr<UStaticMesh>& Item : Growth)
			{
				if (Actual!=Item.Get()) { continue; }
				Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Shapes.SetCanEverAffectNavigation(false);
				// Garden shadows are important to anchoring short plants.
				Shapes.SetCastShadow(Shapes.HasValidNaniteData() && !FParse::Param(FCommandLine::Get(),TEXT("PriorGardenShadows")));
				UE_LOG(LogTemp,Display,TEXT("[meridian-nursery] %s nanite=%d"),*Actual->GetName(),Shapes.HasValidNaniteData());
				return;
			}
		}
	};
}
