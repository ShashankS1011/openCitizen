#pragma once

#include "CoreMinimal.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/StrongObjectPtr.h"

// Optional variant of the existing Meridian NEXT canopy pair. The linden
// carries the shared bark finish. The olive needs just a slot override on
// its site component. No mutation of either published tree or its palette.
namespace SpaceMeridianBark
{
	struct FPair
	{
		TStrongObjectPtr<UStaticMesh> Olive;
		TStrongObjectPtr<UStaticMesh> Linden;
		int32 TwigSlot = INDEX_NONE;
		int32 BarkSlot = INDEX_NONE;

		static int32 FindWoodSlot(UStaticMesh* Tree, const TCHAR* Name)
		{
			if (!Tree || Tree->GetStaticMaterials().Num() != 2) { return INDEX_NONE; }
			for (int32 Index = 0; Index < 2; ++Index)
			{
				const auto* Finish = Tree->GetMaterial(Index);
				const auto* Leaves = Tree->GetMaterial(1 - Index);
				if (Finish && Leaves && Finish->GetName() == Name && Leaves->GetName() == TEXT("MI_MeridianLeaf"))
				{
					return Index;
				}
			}
			return INDEX_NONE;
		}

		bool Prepare(UStaticMesh* Crown, UStaticMesh* Shade)
		{
			const int32 Twigs = FindWoodSlot(Crown, TEXT("MI_PBR_WarmWood"));
			const int32 Bark = FindWoodSlot(Shade, TEXT("MI_MeridianBark"));
			const UBodySetup* Body = Shade ? Shade->GetBodySetup() : nullptr;
			if (Twigs == INDEX_NONE || Bark == INDEX_NONE || !Body
				|| Body->CollisionTraceFlag != CTF_UseComplexAsSimple || !Shade->HasValidNaniteData()
				|| Crown->GetMaterial(1 - Twigs) != Shade->GetMaterial(1 - Bark))
			{
				return false;
			}
			Olive.Reset(Crown);
			Linden.Reset(Shade);
			TwigSlot = Twigs;
			BarkSlot = Bark;
			return true;
		}

		UMaterialInterface* FinishFor(UStaticMesh* Mesh) const
		{
			return Mesh && Mesh == Olive.Get() ? Linden->GetMaterial(BarkSlot) : nullptr;
		}
	};
}
