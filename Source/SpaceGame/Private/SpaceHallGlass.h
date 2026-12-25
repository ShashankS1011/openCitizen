#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

// Three furnished halls hold a little clear glass. Nanite cannot draw clear
// glass, so their glass is a small mesh of its own (Tools/unreal/import_hall_glass.py)
// and the room, with all its furniture, another one drawn by Nanite. Room() gives
// that room for the one-piece hall, Fit() puts the glass wherever a room stands.
// Where the two parts are not installed, the one-piece hall stands as before, and also with -PriorHalls.
namespace SpaceHallGlass
{
	inline constexpr const TCHAR* Halls[] = {
		TEXT("/Game/Art/Modular/starport_town_v2/SM_st2_customs_trade_hall_interior_32m"),
		TEXT("/Game/Art/Modular/city_diversity_interiors_kit_w3/SM_cdi3_interior_concord_security_precinct_20m"),
		TEXT("/Game/Art/Modular/arden_outpost_v1/SM_ard_botanical_conservatory_dome_18m"),
	};

	inline UStaticMesh* Part(const FString& Hall, const TCHAR* Tail)
	{
		const FString Name = Hall + Tail;
		return FPackageName::DoesPackageExist(Name)
			? LoadObject<UStaticMesh>(nullptr, *(Name + TEXT(".") + FPackageName::GetShortName(Name))) : nullptr;
	}

	inline UStaticMesh* Room(UStaticMesh* Mesh)
	{
		if (!Mesh || FParse::Param(FCommandLine::Get(), TEXT("PriorHalls"))) { return Mesh; }
		const FString Path = Mesh->GetOutermost()->GetName();
		for (const TCHAR* Hall : Halls)
		{
			if (Path != Hall) { continue; }
			UStaticMesh* Split = Part(Path, TEXT("_room"));
			if (Split && Part(Path, TEXT("_glass"))) { return Split; }
			UE_LOG(LogTemp, Warning, TEXT("[hall-glass] missing the split form of %s, keeping the original one-piece hall (slow from the air)"), *Path);
			return Mesh;
		}
		return Mesh;
	}

	inline void Fit(AActor& Site, TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>>& Blocks)
	{
		TArray<UHierarchicalInstancedStaticMeshComponent*> Rooms;
		for (const auto& Group : Blocks)
		{
			const UStaticMesh* Mesh = Group ? Group->GetStaticMesh() : nullptr;
			if (!Mesh || Group->GetInstanceCount() == 0) { continue; }
			const FString Path = Mesh->GetOutermost()->GetName();
			for (const TCHAR* Hall : Halls)
			{
				if (Path == FString(Hall) + TEXT("_room")) { Rooms.Add(Group); break; }
			}
		}
		int32 Placed = 0;
		for (UHierarchicalInstancedStaticMeshComponent* Room : Rooms)
		{
			UStaticMesh* Glass = Part(Room->GetStaticMesh()->GetOutermost()->GetName().LeftChop(5), TEXT("_glass"));
			if (!Glass) { continue; }
			auto* Panes = NewObject<UHierarchicalInstancedStaticMeshComponent>(&Site);
			Panes->SetStaticMesh(Glass);
			Panes->SetMobility(Room->Mobility);
			Panes->SetupAttachment(Room->GetAttachParent());
			Panes->SetRelativeTransform(Room->GetRelativeTransform());
			// The panes stop a walker as they did when they were part of the room.
			Panes->SetCollisionProfileName(Room->GetCollisionProfileName());
			Panes->SetCollisionEnabled(Room->GetCollisionEnabled());
			Panes->SetCanEverAffectNavigation(false);
			Panes->SetCastShadow(false);
			Panes->bAffectDistanceFieldLighting = false;
			Panes->SetCullDistances(60000, 80000);
			Panes->RegisterComponent();
			TArray<FTransform> Stands;
			Stands.Reserve(Room->GetInstanceCount());
			for (int32 I = 0; I < Room->GetInstanceCount(); ++I)
			{
				Room->GetInstanceTransform(I, Stands.AddDefaulted_GetRef());
			}
			Panes->AddInstances(Stands, false);
			Placed += Stands.Num();
			Blocks.Add(Panes);
		}
		if (Placed > 0) { UE_LOG(LogTemp, Display, TEXT("[hall-glass] glass set in %d halls"), Placed); }
	}
}
