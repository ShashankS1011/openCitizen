#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceKharisSigns.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/StrongObjectPtr.h"

// Exact visual substitutions at the final mesh binding. The report, physical
// kit ids, transforms, sockets, palettes and per-instance weathering stay put.
// Resolve the entire active set first. A missing cart body must never leave
// a second sign hovering over the old menu, even in a partial installation.
struct FSpaceKharisType
{
	static TSharedPtr<FSpaceKharisType> Select(const FString& Name, bool bLocalStalls,
		const TArray<TSharedPtr<FJsonValue>>& Names)
	{
		if (Name != TEXT("mos_karran_v2") || !bLocalStalls) { return nullptr; }
		const bool bLetters = SpaceKharisSigns::Letters();
		if (!bLetters && !SpaceKharisSigns::Quiet()) { return nullptr; }
		struct FSource
		{
			const TCHAR* Library;
			const TCHAR* Source;
			const TCHAR* Visual;
			int32 Slots;
			int32 QuietSlots;
			bool bContact;
		};
		static constexpr FSource Inventory[] = {
			{TEXT("MicroKitUrbanStreetscape"), TEXT("mkst_street_food_synth_cart_3m"), TEXT("cart"), 16, 16, true},
			{TEXT("shanty_v2"), TEXT("sh2_multilayer_catenary_canopy_8m"), TEXT("crossing"), 16, 16, true},
			{TEXT("FrontierShanty"), TEXT("fs_market_stall_4m"), TEXT("stand"), 10, 10, true},
			{TEXT("KharisCraft"), TEXT("kh01_scales"), TEXT("dates"), 18, 19, false},
			{TEXT("shanty_v2"), TEXT("sh2_bazaar_salvage_stall_4m"), TEXT("salvage"), 25, 25, true},
			{TEXT("shanty_v2"), TEXT("sh2_holo_banner_pylon"), TEXT("pylon"), 17, 17, true},
			{TEXT("MicroKitFrontier"), TEXT("mkf_street_kiosk_counter_4m"), TEXT("kiosk"), 29, 29, true},
			{TEXT("MicroKitUnderworldGrunge"), TEXT("mku_worn_holo_menu_board_2m"), TEXT("rates"), 24, 24, true},
			{TEXT("RainHouse"), TEXT("rh01_clay"), TEXT("clay"), 29, 28, true},
			{TEXT("RainHouse"), TEXT("rh01_clock"), TEXT("clock"), 15, 15, true},
			{TEXT("RainHouse"), TEXT("rh01_crown"), TEXT("crown"), 27, 28, true},
			{TEXT("RainHouse"), TEXT("rh01_desk"), TEXT("desk"), 29, 29, true},
			{TEXT("RainHouse"), TEXT("rh01_diverter"), TEXT("diverter"), 25, 24, true},
			{TEXT("RainHouse"), TEXT("rh01_ink"), TEXT("ink"), 15, 14, true},
			{TEXT("RainHouse"), TEXT("rh01_loom"), TEXT("loom"), 23, 24, true},
			{TEXT("RainHouse"), TEXT("rh01_press"), TEXT("press"), 28, 30, true},
			{TEXT("RainHouse"), TEXT("rh01_register"), TEXT("register"), 23, 23, true},
			{TEXT("RainHouse"), TEXT("rh01_sherbet"), TEXT("sherbet"), 20, 20, true},
			{TEXT("RainHouse"), TEXT("rh01_shop"), TEXT("shop"), 18, 17, true},
			{TEXT("RainHouse"), TEXT("rh01_stair"), TEXT("stair"), 17, 20, true},
			{TEXT("RainHouse"), TEXT("rh01_taps"), TEXT("taps"), 27, 27, true},
			{TEXT("RainHouse"), TEXT("rh01_wash"), TEXT("wash"), 18, 19, true},
		};
		TSet<FString> Packages;
		for (const auto& Value : Names)
		{
			if (Value.IsValid()) { Packages.Add(Value->AsString()); }
		}
		const bool bGuild = Packages.Contains(Address(TEXT("RainHouse"), TEXT("rh01_register")));
		const bool bDates = Packages.Contains(Address(TEXT("KharisCraft"), TEXT("kh01_scales")));
		auto Set = MakeShared<FSpaceKharisType>();
		if (!bLetters) { Set->Folder = TEXT("KharisQuiet"); }
		for (const auto& Row : Inventory)
		{
			if (!bGuild && FCString::Strcmp(Row.Library, TEXT("RainHouse")) == 0) { continue; }
			if (!bDates && FCString::Strcmp(Row.Library, TEXT("KharisCraft")) == 0) { continue; }
			const FString Key = Address(Row.Library, Row.Source);
			if (!Packages.Contains(Key) || !Set->Resolve(Key, Row.Visual, bLetters ? Row.Slots : Row.QuietSlots, Row.bContact))
			{
				UE_LOG(LogTemp, Warning, TEXT("[kharis-type] incomplete fit for %s, keeping originals"), Row.Source);
				return nullptr;
			}
		}
		if (!Set->Resolve(TEXT("0"), TEXT("tea"), 6, false)
			|| !Set->Resolve(TEXT("1"), TEXT("oven"), 6, false)
			|| !Set->Resolve(TEXT("2"), TEXT("oasis"), 7, false))
		{
			UE_LOG(LogTemp, Warning, TEXT("[kharis-type] incomplete market set, keeping originals"));
			return nullptr;
		}
		UE_LOG(LogTemp, Display, TEXT("[kharis-type] fitted %s folder=%s visuals=%d guild=%d dates=%d"),
			*Name, Set->Folder, Set->Visuals.Num(), bGuild, bDates);
		return Set;
	}

	UStaticMesh* Get(const FString& Key) const
	{
		const auto* Mesh = Visuals.Find(Key);
		return Mesh ? Mesh->Get() : nullptr;
	}

	UStaticMesh* Interior(const FString& Part) const
	{
		if (Part == TEXT("mku_worn_holo_menu_board_2m"))
		{
			return Get(Address(TEXT("MicroKitUnderworldGrunge"), *Part));
		}
		if (Part == TEXT("mkf_street_kiosk_counter_4m"))
		{
			return Get(Address(TEXT("MicroKitFrontier"), *Part));
		}
		return nullptr;
	}

private:
	TMap<FString, TStrongObjectPtr<UStaticMesh>> Visuals;
	const TCHAR* Folder = TEXT("KharisType");

	static FString Address(const TCHAR* Library, const TCHAR* Part)
	{
		return FString::Printf(TEXT("/Game/Art/Modular/%s/SM_%s.SM_%s"), Library, Part, Part);
	}

	bool Resolve(const FString& Key, const TCHAR* Visual, int32 Slots, bool bContact)
	{
		const FString Asset = FString::Printf(TEXT("ky01_%s"), Visual);
		const FString Path = Address(Folder, *Asset);
		UStaticMesh* Mesh = FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path))
			? LoadObject<UStaticMesh>(nullptr, *Path) : nullptr;
		if (!Mesh || !Mesh->HasValidNaniteData() || Mesh->GetStaticMaterials().Num() != Slots) { return false; }
		for (const auto& Slot : Mesh->GetStaticMaterials())
		{
			if (!Slot.MaterialInterface) { return false; }
		}
		if (bContact)
		{
			const UBodySetup* Body = Mesh->GetBodySetup();
			if (!Body || Body->CollisionTraceFlag != CTF_UseComplexAsSimple) { return false; }
		}
		Visuals.Add(Key, TStrongObjectPtr<UStaticMesh>(Mesh));
		return true;
	}
};
