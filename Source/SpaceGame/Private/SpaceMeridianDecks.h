#pragma once

#include "CoreMinimal.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/StrongObjectPtr.h"

// Each alternative replaces one visual on the host HISM. Its original
// package is still the source for movement, streaming and site metadata.
namespace SpaceMeridianDecks
{
	inline constexpr int32 Tiles[] = {2,6,10,14,17,20,24,28};
	inline constexpr int32 Galleries[] = {7,11,12,14,15,17,18,21,22,25};

	inline bool RibbonsRequested()
	{
		return FParse::Param(FCommandLine::Get(),TEXT("MeridianRibbons"));
	}

	inline bool Requested()
	{
		return RibbonsRequested() || FParse::Param(FCommandLine::Get(),TEXT("MeridianDecks"));
	}

	inline bool IsGallery(int32 Tile)
	{
		for (int32 Number : Galleries) { if (Number == Tile) { return true; } }
		return false;
	}

	inline FString Asset(int32 Tile, bool bGuest)
	{
		return bGuest && Tile == 17 ? FString(TEXT("SM_th01_pier")) :
			FString::Printf(TEXT("SM_meridian_next_chunk_%02d"), Tile);
	}

	inline FString Address(int32 Tile, bool bGuest, bool bRevised, bool bRibbons = false)
	{
		const FString Name = Asset(Tile, bGuest);
		const TCHAR* Folder = bRibbons && IsGallery(Tile) ? TEXT("MeridianRibbons") :
			bRevised ? TEXT("MeridianDecks") :
			(bGuest && Tile == 17 ? TEXT("TernHouse") : TEXT("meridian_next_ground_kit"));
		return FString::Printf(TEXT("/Game/Art/Modular/%s/%s.%s"), Folder, *Name, *Name);
	}

	struct FVisuals
	{
		TMap<FString,TStrongObjectPtr<UStaticMesh>> Loaded;

		bool Prepare(bool bGuest)
		{
			// Two tiles have both a berth and a station. Their ribbon mesh
			// already retains every apron change. Resolve each street once,
			// including the separate Tern House frontage where applicable.
			if (RibbonsRequested() && PrepareSet(bGuest,true)) { return true; }
			return PrepareSet(bGuest,false);
		}

		bool PrepareSet(bool bGuest, bool bRibbons)
		{
			Loaded.Reset();
			TArray<int32,TInlineAllocator<16>> Wanted;
			for (const int32 Tile : Tiles) { Wanted.Add(Tile); }
			if (bRibbons)
			{
				for (const int32 Tile : Galleries) { Wanted.AddUnique(Tile); }
			}
			for (const int32 Tile : Wanted)
			{
				const FString Path = Address(Tile,bGuest,true,bRibbons);
				UStaticMesh* Mesh = FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path))
					? LoadObject<UStaticMesh>(nullptr,*Path) : nullptr;
				const UBodySetup* Body = Mesh ? Mesh->GetBodySetup() : nullptr;
				const int32 Minimum = Tile==21 ? 18 : (IsGallery(Tile) && Tile!=14 && Tile!=17) ? 19 : 25;
				if (!Body || Body->CollisionTraceFlag!=CTF_UseComplexAsSimple || !Mesh->HasValidNaniteData()
					|| Mesh->GetStaticMaterials().Num()<Minimum)
				{
					Loaded.Reset();
					UE_LOG(LogTemp,Warning,TEXT("[meridian-decks] incomplete %s, skipping this set"), *Path);
					return false;
				}
				Loaded.Add(Address(Tile,bGuest,false),TStrongObjectPtr<UStaticMesh>(Mesh));
			}
			UE_LOG(LogTemp,Display,TEXT("[meridian-decks] prepared %d streets, ribbons=%d"),Loaded.Num(),bRibbons);
			return true;
		}

		UStaticMesh* Get(const FString& Path) const
		{
			const auto* Mesh = Loaded.Find(Path);
			return Mesh ? Mesh->Get() : nullptr;
		}
	};
}
