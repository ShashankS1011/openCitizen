#include "SpaceShipSystems.h"

#include "SpaceShrike.h"
#include "SpaceWyvernSecond.h"
#include "Algo/Sort.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	// What each kind of bay asks of the plant when a standard component is fitted and running,
	// and how much the ship misses it when it is gone (for deciding what to mend first).
	struct FKindInfo
	{
		double Draw;
		double Urgency;
		double WearRate; // against the common rate
	};
	const FKindInfo Kinds[static_cast<int32>(ESpaceBay::Count)] = {
		{0.00, 10.0, 0.8}, // power plant
		{0.22, 6.0, 0.7},  // shield
		{0.15, 8.0, 1.0},  // engine (each)
		{0.10, 5.0, 0.5},  // jump drive
		{0.04, 4.0, 0.7},  // cooler
		{0.05, 3.0, 0.5},  // life support
		{0.04, 6.0, 0.4},  // flight computer
		{0.16, 5.0, 0.7},  // capacitor
		{0.00, 3.0, 0.3},  // fuel tank
		{0.03, 4.0, 0.8},  // gun (each)
		{0.04, 1.0, 0.6},  // mining laser
		{0.06, 3.0, 0.8},  // turret
		{0.00, 0.5, 0.1},  // cargo racks
	};

	constexpr double PlantOutput = 1.10;      // a standard plant in good order feeds a standard fit with a little over
	constexpr double WearOutSeconds = 4800.0; // of flying, for a standard component at ordinary work
	constexpr double FaultEvery = 5.0;        // seconds between throws of the dice

	struct FLampMeta
	{
		FVector PosM = FVector::ZeroVector;
		bool bCockpit = false;
		bool bHangar = false;
		bool bFlood = false;
		float RadiusM = 11.5f;
		float Lumens = 190000.f;
		float SourceRadiusCm = 16.f;
		FLinearColor Color = FLinearColor(1.f, 0.93f, 0.82f);
	};

	struct FShipClassExtra
	{
		TArray<FLampMeta> Lamps;
		bool bHasRecoveryDoor = false;
		FVector RecoveryDoorM = FVector::ZeroVector;
		FVector RecoveryDoorOut = -FVector::ForwardVector;
		TArray<TArray<FVector>> RecoveryPaths;
	};

	TMap<FString, FShipClassExtra>& ExtrasMap()
	{
		static TMap<FString, FShipClassExtra> Extras;
		return Extras;
	}

	bool ClassifyInteriorLamp(const FString& LampKind, FLampMeta& OutMeta)
	{
		if (LampKind == TEXT("footwell"))
		{
			// A weak warm lamp at the pedals, below what the pilot looks over.
			OutMeta.bCockpit = true;
			OutMeta.RadiusM = 1.5f;
			OutMeta.Lumens = 14000.f;
			OutMeta.SourceRadiusCm = 5.f;
			OutMeta.Color = FLinearColor(1.f, 0.74f, 0.48f);
			return true;
		}
		if (LampKind == TEXT("cockpit") || LampKind.Contains(TEXT("cockpit")))
		{
			OutMeta.bCockpit = true;
			OutMeta.RadiusM = 6.0f;
			OutMeta.Lumens = 95000.f;
			OutMeta.SourceRadiusCm = 12.f;
			OutMeta.Color = FLinearColor(1.f, 0.93f, 0.82f);
			return true;
		}
		if (LampKind == TEXT("hangar_flood"))
		{
			OutMeta.bHangar = true;
			OutMeta.bFlood = true;
			OutMeta.RadiusM = 28.0f;
			OutMeta.Lumens = 520000.f;
			OutMeta.SourceRadiusCm = 60.f;
			OutMeta.Color = FLinearColor(0.95f, 0.97f, 1.f);
			return true;
		}
		if (LampKind == TEXT("hangar"))
		{
			OutMeta.bHangar = true;
			OutMeta.RadiusM = 22.0f;
			OutMeta.Lumens = 320000.f;
			OutMeta.SourceRadiusCm = 40.f;
			OutMeta.Color = FLinearColor(0.98f, 0.95f, 0.88f);
			return true;
		}
		if (LampKind == TEXT("vehicle_hall_flood"))
		{
			OutMeta.bFlood = true;
			OutMeta.RadiusM = 18.0f;
			OutMeta.Lumens = 340000.f;
			OutMeta.SourceRadiusCm = 45.f;
			OutMeta.Color = FLinearColor(0.96f, 0.96f, 0.94f);
			return true;
		}
		if (LampKind == TEXT("vehicle_hall"))
		{
			OutMeta.RadiusM = 16.0f;
			OutMeta.Lumens = 240000.f;
			OutMeta.SourceRadiusCm = 32.f;
			OutMeta.Color = FLinearColor(1.f, 0.94f, 0.85f);
			return true;
		}
		if (LampKind == TEXT("cabin") || LampKind.Contains(TEXT("cabin")))
		{
			OutMeta.RadiusM = 11.5f;
			OutMeta.Lumens = 190000.f;
			OutMeta.SourceRadiusCm = 16.f;
			OutMeta.Color = FLinearColor(1.f, 0.93f, 0.82f);
			return true;
		}
		if (LampKind == TEXT("lift_shaft"))
		{
			OutMeta.RadiusM = 9.0f;
			OutMeta.Lumens = 140000.f;
			OutMeta.SourceRadiusCm = 16.f;
			OutMeta.Color = FLinearColor(0.95f, 0.96f, 1.f);
			return true;
		}
		if (LampKind == TEXT("bridge") || LampKind.Contains(TEXT("bridge")))
		{
			OutMeta.bCockpit = true;
			OutMeta.RadiusM = 12.0f;
			OutMeta.Lumens = 185000.f;
			OutMeta.SourceRadiusCm = 18.f;
			OutMeta.Color = FLinearColor(0.98f, 0.95f, 0.88f);
			return true;
		}
		if (LampKind == TEXT("engine") || LampKind == TEXT("engineering"))
		{
			OutMeta.RadiusM = 16.0f;
			OutMeta.Lumens = 230000.f;
			OutMeta.SourceRadiusCm = 24.f;
			OutMeta.Color = FLinearColor(0.96f, 0.96f, 1.f);
			return true;
		}
		if (LampKind == TEXT("corridor") || LampKind == TEXT("cargo") || LampKind == TEXT("cargo_ramp"))
		{
			OutMeta.RadiusM = 13.5f;
			OutMeta.Lumens = 200000.f;
			OutMeta.SourceRadiusCm = 20.f;
			OutMeta.Color = FLinearColor(1.f, 0.94f, 0.84f);
			return true;
		}
		if (LampKind == TEXT("bunk"))
		{
			OutMeta.RadiusM = 6.5f;
			OutMeta.Lumens = 80000.f;
			OutMeta.SourceRadiusCm = 12.f;
			OutMeta.Color = FLinearColor(1.f, 0.88f, 0.72f);
			return true;
		}
		return false;
	}

	FSpaceBaySpec Bay(const ESpaceBay Kind, const FString& Name, const FVector& At, const FVector& Stand, const FVector& Panel, const bool bOptional = false)
	{
		FSpaceBaySpec Spec;
		Spec.Kind = Kind;
		Spec.Name = Name;
		Spec.AtM = At;
		Spec.StandM = Stand;
		Spec.PanelM = Panel;
		Spec.bOptional = bOptional;
		return Spec;
	}

	FSpaceShipClass Wyvern()
	{
		// The courier the game starts with. Her machinery is reached through panels along the
		// cabin walls (port side: r = -1.5; starboard: +1.5) and beside the cockpit's second seats.
		FSpaceShipClass Ship;
		Ship.Id = TEXT("wyvern");
		Ship.Name = TEXT("Wyvern");
		Ship.Maker = TEXT("Tessel Yards");
		Ship.Role = TEXT("courier");
		Ship.What = TEXT("A twin-boom dropship: a pilot, three berths, sixteen tonnes in the hold. Lands anywhere.");
		Ship.Size = 1;
		Ship.Price = 48000;
		Ship.HullPoints = 100.0;
		Ship.ShieldPoints = 100.0;
		Ship.HoldKg = 16000.0;
		Ship.Berths = 3;
		const double Wall = 1.5;
		const double Stand = 0.8;
		const double High = 1.45;
		Ship.Bays = {
			Bay(ESpaceBay::PowerPlant, TEXT("Power plant"), FVector(-2.5, 0.0, 2.9), FVector(-3.0, -Stand, 0.0), FVector(-3.0, -Wall, High)),
			Bay(ESpaceBay::JumpDrive, TEXT("Jump drive"), FVector(-7.0, -2.4, 2.2), FVector(-1.9, -Stand, 0.0), FVector(-1.9, -Wall, High)),
			Bay(ESpaceBay::Engine, TEXT("Port engine"), FVector(-0.3, -5.6, 1.82), FVector(-0.8, -Stand, 0.0), FVector(-0.8, -Wall, High)),
			Bay(ESpaceBay::Cooler, TEXT("Cooler"), FVector(-4.2, -2.0, 2.6), FVector(0.3, -Stand, 0.0), FVector(0.3, -Wall, High)),
			Bay(ESpaceBay::LifeSupport, TEXT("Life support"), FVector(1.5, -1.6, 0.4), FVector(1.4, -Stand, 0.0), FVector(1.4, -Wall, High)),
			Bay(ESpaceBay::Capacitor, TEXT("Weapons capacitor"), FVector(6.5, 0.0, -0.3), FVector(2.4, -Stand, 0.0), FVector(2.4, -Wall, High)),
			Bay(ESpaceBay::Shield, TEXT("Shield generator"), FVector(0.5, 0.0, 3.0), FVector(-3.0, Stand, 0.0), FVector(-3.0, Wall, High)),
			Bay(ESpaceBay::FuelTank, TEXT("Jump fuel tank"), FVector(-7.0, 2.4, 2.2), FVector(-1.9, Stand, 0.0), FVector(-1.9, Wall, High)),
			Bay(ESpaceBay::Engine, TEXT("Starboard engine"), FVector(-0.3, 5.6, 1.82), FVector(-0.8, Stand, 0.0), FVector(-0.8, Wall, High)),
			Bay(ESpaceBay::CargoRack, TEXT("Cargo racks"), FVector(-1.0, 1.6, 1.0), FVector(0.3, Stand, 0.0), FVector(0.3, Wall, High), true),
			Bay(ESpaceBay::Avionics, TEXT("Flight computer"), FVector(6.8, 0.0, 0.6), FVector(1.4, Stand, 0.0), FVector(1.4, Wall, High)),
			Bay(ESpaceBay::Utility, TEXT("Mining laser"), FVector(7.6, 0.0, -0.9), FVector(2.4, Stand, 0.0), FVector(2.4, Wall, High), true),
			Bay(ESpaceBay::Gun, TEXT("Port cannon"), FVector(8.0, -0.24, -0.74), FVector(3.7, -0.55, 0.0), FVector(3.9, -1.42, 0.7)),
			Bay(ESpaceBay::Gun, TEXT("Starboard cannon"), FVector(8.0, 0.24, -0.74), FVector(3.7, 0.55, 0.0), FVector(3.9, 1.42, 0.7)),
		};
		Ship.Outline = {FVector2D(9.05, 0.0), FVector2D(9.05, 0.43), FVector2D(8.62, 0.66), FVector2D(6.0, 1.35), FVector2D(3.0, 1.6), FVector2D(1.0, 1.7), FVector2D(0.9, 4.9), FVector2D(2.6, 5.0),
			FVector2D(2.9, 5.6), FVector2D(2.6, 6.2), FVector2D(-1.2, 6.3), FVector2D(-1.9, 7.5), FVector2D(-2.4, 6.3), FVector2D(-3.7, 6.2), FVector2D(-3.7, 5.0), FVector2D(-1.6, 4.9),
			FVector2D(-1.7, 2.9), FVector2D(-10.9, 2.9), FVector2D(-11.3, 2.4), FVector2D(-11.3, 1.9), FVector2D(-4.2, 1.9), FVector2D(-4.2, 0.0)};
		Ship.Mesh = TEXT("/Game/Ships/Wyvern/SM_ship_wyvern");
		Ship.GearM = 1.5;
		Ship.EyeM = FVector(5.0, 0.0, 1.37);
		Ship.SeatM = FVector(5.1, 0.0, 0.0);
		Ship.StandBySeatM = FVector(4.3, 0.0, 0.0);
		Ship.BoardM = FVector(-8.3, 0.0, -1.5);
		// Everywhere one can stand: cabin, doorway and cockpit, with a little slack below the floor.
		Ship.Rooms = {FBox(FVector(-3.9, -1.6, -0.3), FVector(7.3, 1.6, 2.6))};
		// The box round the whole ship, gear and wings and all, that is stopped by solid things.
		Ship.HullMiddleM = FVector(-1.13, 0.0, 2.235);
		Ship.HullHalfM = FVector(10.2, 7.55, 3.745);
		Ship.Muzzles = {FVector(8.6, -0.24, -0.74), FVector(8.6, 0.24, -0.74)};
		Ship.LampsM = {FVector(-2.2, 0.0, 2.1), FVector(1.2, 0.0, 2.1), FVector(4.3, 0.0, 1.9)};
		FShipClassExtra& WyvernExtra = ExtrasMap().FindOrAdd(Ship.Id);
		WyvernExtra.Lamps.Reset();
		for (int32 LampIdx = 0; LampIdx < Ship.LampsM.Num(); ++LampIdx)
		{
			FLampMeta Meta;
			ClassifyInteriorLamp(LampIdx == 2 ? TEXT("cockpit") : TEXT("cabin"), Meta);
			Meta.PosM = Ship.LampsM[LampIdx];
			WyvernExtra.Lamps.Add(Meta);
		}
		const auto Post = [&Ship](const TCHAR* Name, const TCHAR* Role, const FVector& At, const bool bSeat)
		{
			FSpacePostSpec& Spec = Ship.Posts.AddDefaulted_GetRef();
			Spec.Name = Name;
			Spec.Role = Role;
			Spec.AtM = At;
			Spec.bSeat = bSeat;
		};
		Post(TEXT("second_port"), TEXT("navigator"), FVector(3.95, -1.0, 0.0), false);
		Post(TEXT("second_starboard"), TEXT("gunner"), FVector(3.95, 1.0, 0.0), false);
		Post(TEXT("cabin"), TEXT("engineer"), FVector(-1.2, 1.05, 0.0), false);
		Ship.WalkNodes = {FVector(-3.2, 0.0, 0.0), FVector(-1.0, 0.0, 0.0), FVector(1.0, 0.0, 0.0), FVector(2.6, 0.0, 0.0), FVector(3.6, 0.0, 0.0), FVector(4.3, 0.0, 0.0)};
		Ship.WalkEdges = {FIntPoint(0, 1), FIntPoint(1, 2), FIntPoint(2, 3), FIntPoint(3, 4), FIntPoint(4, 5)};
		return Ship;
	}

	// --- classes read from their makers' reports ------------------------------------------

	bool Point(const TSharedPtr<FJsonObject>& In, const TCHAR* Field, FVector& Out)
	{
		if (!In.IsValid())
		{
			return false;
		}
		const TSharedPtr<FJsonObject>* AsObject = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* AsArray = nullptr;
		if (In->TryGetObjectField(Field, AsObject))
		{
			Out = FVector((*AsObject)->GetNumberField(TEXT("f")), (*AsObject)->GetNumberField(TEXT("r")), (*AsObject)->GetNumberField(TEXT("u")));
			return true;
		}
		if (In->TryGetArrayField(Field, AsArray) && AsArray->Num() >= 3)
		{
			Out = FVector((*AsArray)[0]->AsNumber(), (*AsArray)[1]->AsNumber(), (*AsArray)[2]->AsNumber());
			return true;
		}
		return false;
	}

	bool Box(const TSharedPtr<FJsonObject>& In, FBox& Out)
	{
		// {"f": [a, b], "r": [a, b], "u": [a, b]}
		const TArray<TSharedPtr<FJsonValue>>* F = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* U = nullptr;
		if (!In.IsValid() || !In->TryGetArrayField(TEXT("f"), F) || !In->TryGetArrayField(TEXT("r"), R) || !In->TryGetArrayField(TEXT("u"), U) || F->Num() < 2 || R->Num() < 2 || U->Num() < 2)
		{
			return false;
		}
		Out = FBox(FVector((*F)[0]->AsNumber(), (*R)[0]->AsNumber(), (*U)[0]->AsNumber()), FVector((*F)[1]->AsNumber(), (*R)[1]->AsNumber(), (*U)[1]->AsNumber()));
		return true;
	}

	const TArray<TSharedPtr<FJsonValue>>& List(const TSharedPtr<FJsonObject>& In, const TCHAR* Field)
	{
		static const TArray<TSharedPtr<FJsonValue>> None;
		const TArray<TSharedPtr<FJsonValue>>* Out = nullptr;
		return In.IsValid() && In->TryGetArrayField(Field, Out) ? *Out : None;
	}

	ESpaceBay KindOf(const FString& Name)
	{
		static const TCHAR* Names[] = {TEXT("power_plant"), TEXT("shield_generator"), TEXT("engine"), TEXT("jump_drive"), TEXT("cooler"), TEXT("life_support"), TEXT("avionics"),
			TEXT("weapons_capacitor"), TEXT("fuel_tank"), TEXT("gun"), TEXT("utility"), TEXT("turret"), TEXT("cargo_rack")};
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
		{
			if (Name == Names[Index])
			{
				return static_cast<ESpaceBay>(Index);
			}
		}
		if (Name == TEXT("shield"))
		{
			return ESpaceBay::Shield;
		}
		if (Name == TEXT("capacitor"))
		{
			return ESpaceBay::Capacitor;
		}
		return ESpaceBay::Count;
	}

	FString Tidy(const FString& Name)
	{
		// "engine_port_outer" to "Engine port outer"
		FString Out = Name.Replace(TEXT("_"), TEXT(" "));
		return Out.Left(1).ToUpper() + Out.Mid(1);
	}

	FString BaseShipId(const FString& ShipId)
	{
		FString Lower = ShipId.ToLower();
		if (Lower.EndsWith(TEXT("_v7")) || Lower.EndsWith(TEXT("_v6")) || Lower.EndsWith(TEXT("_v5")))
		{
			return Lower.Left(Lower.Len() - 3);
		}
		return Lower;
	}

	FString ShipTitleForId(const FString& ShipId)
	{
		const FString Base = BaseShipId(ShipId);
		if (Base == TEXT("wyvern")) { return TEXT("Wyvern"); }
		if (Base == TEXT("shrike")) { return TEXT("Shrike"); }
		if (Base == TEXT("halcyon")) { return TEXT("Halcyon"); }
		if (Base == TEXT("bastion")) { return TEXT("Bastion"); }
		if (Base == TEXT("citadel")) { return TEXT("Citadel"); }
		if (Base == TEXT("kestrel")) { return TEXT("Kestrel"); }
		if (Base == TEXT("sovereign")) { return TEXT("Sovereign"); }
		if (Base == TEXT("nightjar")) { return TEXT("Nightjar"); }
		if (Base == TEXT("foundry")) { return TEXT("Foundry"); }
		return Base.IsEmpty() ? FString(TEXT("Wyvern")) : (Base.Left(1).ToUpper() + Base.Mid(1));
	}

	bool ResolveExistingMeshObjectPath(const FString& RawPath, FString& OutObjectPath)
	{
		if (!RawPath.StartsWith(TEXT("/Game/")))
		{
			return false;
		}
		auto BuildObjPath = [](const FString& Path) -> FString
		{
			if (Path.Contains(TEXT(".")))
			{
				return Path;
			}
			const FString Asset = FPackageName::GetShortName(Path);
			return Path + TEXT(".") + Asset;
		};
		auto TryCandidate = [&OutObjectPath, &BuildObjPath](const FString& Candidate) -> bool
		{
			const FString ObjPath = BuildObjPath(Candidate);
			const FString PkgPath = FPackageName::ObjectPathToPackageName(ObjPath);
			if (FPackageName::DoesPackageExist(PkgPath))
			{
				OutObjectPath = ObjPath;
				return true;
			}
			return false;
		};
		if (TryCandidate(RawPath))
		{
			return true;
		}
		const FString PkgOnly = FPackageName::ObjectPathToPackageName(RawPath);
		int32 SlashIdx = INDEX_NONE;
		if (PkgOnly.FindLastChar(TEXT('/'), SlashIdx))
		{
			const FString Dir = PkgOnly.Left(SlashIdx + 1);
			const FString Leaf = PkgOnly.Mid(SlashIdx + 1);
			const FString AltLeaf = Leaf.StartsWith(TEXT("SM_")) ? Leaf.Mid(3) : (TEXT("SM_") + Leaf);
			if (TryCandidate(Dir + AltLeaf))
			{
				return true;
			}
		}
		return false;
	}

	TArray<FString> BuildCandidateMeshPaths(const FString& ShipId, const FString& Title, const bool bPreferV6)
	{
		const FString Base = BaseShipId(ShipId);
		const FString EffTitle = Title.IsEmpty() ? ShipTitleForId(ShipId) : Title;
		const FString V6Base = Base == TEXT("citadel") ? TEXT("bastion") : Base;
		const FString V6Title = Base == TEXT("citadel") ? TEXT("Bastion") : EffTitle;
		const FString V7Path = FString::Printf(TEXT("/Game/Art/Ships/V7/%s/SM_%s_v7"), *V6Title, *V6Base);
		const FString V6Path = FString::Printf(TEXT("/Game/Art/Ships/V6/%s/SM_%s_v6"), *V6Title, *V6Base);
		const FString V5Path = FString::Printf(TEXT("/Game/Art/Ships/V5/%s/SM_%s_v5"), *V6Title, *V6Base);
		const FString LegacyPath = FString::Printf(TEXT("/Game/Ships/%s/SM_ship_%s"), *EffTitle, *Base);

		const bool bHasV5Family = (V6Base == TEXT("wyvern") || V6Base == TEXT("shrike") || V6Base == TEXT("halcyon") || V6Base == TEXT("bastion"));
		const bool bHasLegacyFamily = bHasV5Family || (Base == TEXT("citadel"));

		TArray<FString> Out;
		if (bPreferV6)
		{
			Out.Add(V7Path);
			Out.Add(V6Path);
			if (bHasV5Family)
			{
				Out.Add(V5Path);
			}
			if (bHasLegacyFamily)
			{
				Out.Add(LegacyPath);
			}
		}
		else
		{
			if (bHasLegacyFamily)
			{
				Out.Add(LegacyPath);
			}
			Out.Add(V7Path);
			Out.Add(V6Path);
			if (bHasV5Family)
			{
				Out.Add(V5Path);
			}
		}
		return Out;
	}

	void ReadDecks(FSpaceShipClass& Ship, const TSharedPtr<FJsonObject>& Root)
	{
		Ship.Decks.Reset();
		const TSharedPtr<FJsonObject>* DecksObj = nullptr;
		if (Root.IsValid() && Root->TryGetObjectField(TEXT("decks"), DecksObj) && DecksObj && (*DecksObj).IsValid())
		{
			for (const auto& Entry : (*DecksObj)->Values)
			{
				if (Entry.Value.IsValid() && Entry.Value->Type == EJson::Number)
				{
					Ship.Decks.Add(TPair<FString, double>(FString(Entry.Key), Entry.Value->AsNumber()));
				}
			}
			Algo::Sort(Ship.Decks, [](const TPair<FString, double>& A, const TPair<FString, double>& B)
			{
				return A.Value < B.Value;
			});
		}
	}

	/** Her moving parts, from her maker's report ("parts"; see part_motions in Tools/blender/make_ship_v3.py). */
	/** Her compartments by name, and the doors and stairs between them, from her plans; then laid out for holding. */
	void ReadCompartments(FSpaceShipClass& Ship, const TSharedPtr<FJsonObject>& Root)
	{
		Ship.Compartments.Reset();
		Ship.Passes.Reset();
		Ship.EntryPass = -1;
		const TArray<TSharedPtr<FJsonValue>>& TopRooms = List(Root, TEXT("rooms"));
		const TArray<TSharedPtr<FJsonValue>>* RoomValues = &TopRooms;
		const TSharedPtr<FJsonObject>* WalkBounds = nullptr;
		if (TopRooms.IsEmpty() && Root->TryGetObjectField(TEXT("walk_bounds"), WalkBounds) && WalkBounds && (*WalkBounds).IsValid())
		{
			RoomValues = &List(*WalkBounds, TEXT("rooms"));
		}
		for (const TSharedPtr<FJsonValue>& Value : *RoomValues)
		{
			const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
			const TSharedPtr<FJsonObject>* Bounds = nullptr;
			FSpaceRoomSpec Room;
			if (Each.IsValid() && Each->TryGetObjectField(TEXT("box"), Bounds) && Box(*Bounds, Room.Box))
			{
				Each->TryGetStringField(TEXT("name"), Room.Name);
				Room.Label = Each->HasField(TEXT("label")) ? Each->GetStringField(TEXT("label")) : Room.Name.ToUpper();
				Ship.Compartments.Add(Room);
			}
		}
		// A small ship with no rooms of her own: her cabin and her cockpit, with the doorway between.
		const TSharedPtr<FJsonObject>* Cabin = nullptr;
		const TSharedPtr<FJsonObject>* Cockpit = nullptr;
		if (Ship.Compartments.IsEmpty() && Root->TryGetObjectField(TEXT("cabin"), Cabin) && Root->TryGetObjectField(TEXT("cockpit"), Cockpit))
		{
			FSpaceRoomSpec Aft;
			FSpaceRoomSpec Fore;
			if (Box(*Cabin, Aft.Box) && Box(*Cockpit, Fore.Box))
			{
				Aft.Name = TEXT("cabin");
				Aft.Label = TEXT("CABIN");
				Fore.Name = TEXT("cockpit");
				Fore.Label = TEXT("COCKPIT");
				Ship.Compartments.Add(Aft);
				Ship.Compartments.Add(Fore);
				FSpacePassSpec Door;
				Door.Name = TEXT("cockpit");
				Door.Room[0] = 0;
				Door.Room[1] = 1;
				const TSharedPtr<FJsonObject>* Way = nullptr;
				const double DoorF = Root->TryGetObjectField(TEXT("door"), Way) ? (*Way)->GetNumberField(TEXT("f")) : (Aft.Box.Max.X + Fore.Box.Min.X) * 0.5;
				Door.MouthM[0] = Door.MouthM[1] = FVector(DoorF, 0.0, 0.0);
				Ship.Passes.Add(Door);
			}
		}
		const auto Named = [&Ship](const FString& Name)
		{
			for (int32 Index = 0; Index < Ship.Compartments.Num(); ++Index)
			{
				if (Ship.Compartments[Index].Name == Name)
				{
					return Index;
				}
			}
			return -1;
		};
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("doors")))
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			const TArray<TSharedPtr<FJsonValue>>* Between = nullptr;
			FSpacePassSpec Door;
			if (!Each.IsValid() || !Point(Each, TEXT("at"), Door.MouthM[0]) || !Each->TryGetArrayField(TEXT("between"), Between) || Between->Num() < 2)
			{
				continue;
			}
			Door.Name = Each->GetStringField(TEXT("name"));
			Door.MouthM[1] = Door.MouthM[0];
			Door.Room[0] = Named((*Between)[0]->AsString());
			Door.Room[1] = Named((*Between)[1]->AsString());
			if (Door.Room[0] < 0 && Door.Room[1] < 0)
			{
				continue;
			}
			// (Outside on the first side, always.)
			if (Door.Room[1] < 0)
			{
				Swap(Door.Room[0], Door.Room[1]);
			}
			Ship.EntryPass = Door.Room[0] < 0 && Ship.EntryPass < 0 ? Ship.Passes.Num() : Ship.EntryPass;
			Ship.Passes.Add(Door);
		}
		// (Her plans give one stair as itself, or several as a list.)
		TArray<TSharedPtr<FJsonValue>> Stairs = List(Root, TEXT("stairs"));
		const TSharedPtr<FJsonObject>* OneStair = nullptr;
		if (Stairs.IsEmpty() && Root->TryGetObjectField(TEXT("stairs"), OneStair))
		{
			Stairs.Add(MakeShared<FJsonValueObject>(*OneStair));
		}
		for (const TSharedPtr<FJsonValue>& Value : Stairs)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			FSpacePassSpec Stair;
			if (Each.IsValid() && Point(Each, TEXT("foot"), Stair.MouthM[0]) && Point(Each, TEXT("head"), Stair.MouthM[1]))
			{
				Stair.Name = Each->HasField(TEXT("name")) ? Each->GetStringField(TEXT("name")) : FString(TEXT("stairs"));
				Stair.bStairs = true;
				Ship.Passes.Add(Stair);
			}
		}
		// The way in from outside, if her plans name no door for it: her ramp, at its hinge.
		if (Ship.EntryPass < 0 && !Ship.DoorM.IsZero() && Ship.Compartments.Num() > 0)
		{
			FSpacePassSpec Ramp;
			Ramp.Name = TEXT("ramp");
			Ramp.MouthM[0] = Ramp.MouthM[1] = Ship.DoorM;
			Ship.EntryPass = Ship.Passes.Num();
			Ship.Passes.Add(Ramp);
		}
		Ship.LayOutCompartments();
		// Where her crew sleep, eat and talk off watch.
		Ship.Bunks.Reset();
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("bunks")))
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			FSpaceBunkSpec Bunk;
			if (Each.IsValid() && Point(Each, TEXT("point"), Bunk.StandM) && Point(Each, TEXT("bed"), Bunk.BedM))
			{
				Point(Each, TEXT("faces"), Bunk.Faces);
				Bunk.Faces = Bunk.Faces.GetSafeNormal(UE_SMALL_NUMBER, -FVector::RightVector);
				Ship.Bunks.Add(Bunk);
			}
		}
		Ship.Mess.Reset();
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("mess")))
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			FSpacePostSpec Seat;
			if (Each.IsValid() && Point(Each, TEXT("seat"), Seat.SeatM) && Point(Each, TEXT("stand"), Seat.AtM))
			{
				Seat.Name = Each->GetStringField(TEXT("name"));
				Seat.Role = TEXT("mess");
				Point(Each, TEXT("faces"), Seat.Faces);
				Seat.bSeat = true;
				Ship.Mess.Add(Seat);
			}
		}
		const TSharedPtr<FJsonObject>* Galley = nullptr;
		if (Root->TryGetObjectField(TEXT("galley"), Galley))
		{
			Point(*Galley, TEXT("stand"), Ship.GalleyM);
			Point(*Galley, TEXT("faces"), Ship.GalleyFaces);
		}
	}

	void ReadParts(FSpaceShipClass& Ship, const TSharedPtr<FJsonObject>& Root, const FString& Title)
	{
		Ship.Parts.Reset();
		const bool bUnifiedV6Hull = Ship.bPreferV6Mesh || Ship.Id.EndsWith(TEXT("_v6")) || Ship.Id.EndsWith(TEXT("_v7"));
		int32 LoadedV7Parts = 0;
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("parts")))
		{
			const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
			if (!Each.IsValid())
			{
				continue;
			}
			FSpacePartSpec Part;
			Part.Name = Each->GetStringField(TEXT("name"));
			Part.Drive = Each->GetStringField(TEXT("drive"));
			FString ExplicitMesh;
			const bool bHasExplicitField = Each->TryGetStringField(TEXT("ue_static_mesh"), ExplicitMesh);
			// Skip static translucent glass sub-meshes in report["parts"]: ASpaceShip::Dress() owns the
			// single non-Nanite HullGlassOverlay (/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass) so glass is never double-rendered.
			if (Part.Drive.Equals(TEXT("static"), ESearchCase::IgnoreCase)
				&& (Part.Name.Equals(TEXT("glass"), ESearchCase::IgnoreCase)
					|| Part.Name.EndsWith(TEXT("_glass"), ESearchCase::IgnoreCase)
					|| ExplicitMesh.EndsWith(TEXT("_glass"), ESearchCase::IgnoreCase)))
			{
				continue;
			}
			const bool bHasExplicitV7Mesh = bHasExplicitField
				&& ExplicitMesh.StartsWith(TEXT("/Game/Art/Ships/"))
				&& FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(ExplicitMesh));
			if (bUnifiedV6Hull && !bHasExplicitV7Mesh)
			{
				// Unsplit monolithic V6/V7 hulls never fall back to legacy V1 /Game/Ships/<Title>/SM_part_* meshes.
				continue;
			}
			Part.Mesh = bHasExplicitV7Mesh
				? ExplicitMesh
				: FString::Printf(TEXT("/Game/Ships/%s/SM_part_%s"), *Title, *Part.Name);
			FString ForwardAxis;
			Part.bXForwardAsset = bHasExplicitV7Mesh
				|| (Each->TryGetStringField(TEXT("asset_forward"), ForwardAxis) && ForwardAxis == TEXT("+X"));
			Each->TryGetStringField(TEXT("category"), Part.Category);
			Each->TryGetStringField(TEXT("collision_mode"), Part.CollisionMode);
			Part.bRamp = Part.Drive == TEXT("ramp");
			// (The Shrike in fitted plates folds her legs in another way than the ship she replaces.)
			const TSharedPtr<FJsonObject>* Fitted = nullptr;
			const TSharedPtr<FJsonObject> Moves = Each->TryGetObjectField(TEXT("fitted"), Fitted) && shrike::ArmouredShrike() ? *Fitted : Each;
			const TArray<TSharedPtr<FJsonValue>>& Window = List(Moves, TEXT("window"));
			if (Window.Num() >= 2)
			{
				Part.Window = FVector2D(Window[0]->AsNumber(), Window[1]->AsNumber());
			}
			for (const TSharedPtr<FJsonValue>& TurnValue : List(Moves, TEXT("turns")))
			{
				const TSharedPtr<FJsonObject> TurnObj = TurnValue.IsValid() ? TurnValue->AsObject() : nullptr;
				if (!TurnObj.IsValid())
				{
					continue;
				}
				FSpacePartTurn Turn;
				Point(TurnObj, TEXT("pivot"), Turn.PivotM);
				Point(TurnObj, TEXT("axis"), Turn.Axis);
				Turn.Deg = TurnObj->GetNumberField(TEXT("deg"));
				Part.Turns.Add(Turn);
			}
			Point(Moves, TEXT("slide"), Part.SlideM);
			if (Point(Each, TEXT("stow_scale"), Part.StowScale))
			{
				Part.StowScale.X = FMath::Clamp(Part.StowScale.X, 0.05, 4.0);
				Part.StowScale.Y = FMath::Clamp(Part.StowScale.Y, 0.05, 4.0);
				Part.StowScale.Z = FMath::Clamp(Part.StowScale.Z, 0.05, 4.0);
			}
			Part.bLevel = Each->HasField(TEXT("level")) && Each->GetBoolField(TEXT("level"));
			Point(Each, TEXT("pivot"), Part.PivotM);
			const TSharedPtr<FJsonObject>* Aim = nullptr;
			if (Each->TryGetObjectField(TEXT("aim"), Aim))
			{
				Part.bAim = true;
				Point(*Aim, TEXT("from"), Part.AimFromM);
				Point(*Aim, TEXT("to"), Part.AimToM);
			}
			const TSharedPtr<FJsonObject>* Frame = nullptr;
			if (Each->TryGetObjectField(TEXT("frame"), Frame))
			{
				Point(*Frame, TEXT("x"), Part.FrameX);
				Point(*Frame, TEXT("y"), Part.FrameY);
				Point(*Frame, TEXT("z"), Part.FrameZ);
			}
			FString ParentName;
			if (Each->TryGetStringField(TEXT("parent"), ParentName))
			{
				Part.Parent = Ship.Parts.IndexOfByPredicate([&ParentName](const FSpacePartSpec& Other) { return Other.Name == ParentName; });
			}
			Ship.Parts.Add(Part);
			if (bHasExplicitV7Mesh)
			{
				++LoadedV7Parts;
			}
		}
		// (A parent named after its child is found once all are read.)
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("parts")))
		{
			FString ParentName;
			const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
			const int32 Index = Ship.Parts.IndexOfByPredicate([&Each](const FSpacePartSpec& Part) { return Each.IsValid() && Part.Name == Each->GetStringField(TEXT("name")); });
			if (Index != INDEX_NONE && Each->TryGetStringField(TEXT("parent"), ParentName))
			{
				Ship.Parts[Index].Parent = Ship.Parts.IndexOfByPredicate([&ParentName](const FSpacePartSpec& Other) { return Other.Name == ParentName; });
			}
		}
		Ship.BellyM = ((!bUnifiedV6Hull || LoadedV7Parts > 0) && Root->HasField(TEXT("belly_m"))) ? Root->GetNumberField(TEXT("belly_m")) : 0.0;
		Ship.LandingLightsM.Reset();
		Ship.bHasForwardBeam = false;
		Ship.ForwardBeamM = FVector::ZeroVector;
		if (Point(Root, TEXT("forward_beam_m"), Ship.ForwardBeamM))
		{
			Ship.bHasForwardBeam = true;
		}
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("lights")))
		{
			const TSharedPtr<FJsonObject> LightObj = Value.IsValid() ? Value->AsObject() : nullptr;
			FVector At;
			if (!LightObj.IsValid() || !Point(LightObj, TEXT("point"), At))
			{
				continue;
			}
			const FString LightKind = LightObj->GetStringField(TEXT("kind"));
			if (LightKind == TEXT("landing"))
			{
				Ship.LandingLightsM.Add(At);
			}
			else if (!Ship.bHasForwardBeam && (LightKind == TEXT("forward_beam") || LightKind == TEXT("searchlight")))
			{
				Ship.ForwardBeamM = At;
				Ship.bHasForwardBeam = true;
			}
		}
		if (!Ship.bHasForwardBeam)
		{
			Ship.ForwardBeamM = FVector(
				Ship.HullMiddleM.X + Ship.HullHalfM.X * 0.82,
				0.0,
				FMath::Max(Ship.HullMiddleM.Z - Ship.HullHalfM.Z * 0.20, -Ship.GearM + 0.55));
			Ship.bHasForwardBeam = true;
		}
		// Lifts, and the doors of a hangar's mouths.
		Ship.Lifts.Reset();
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("elevators")))
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			const TSharedPtr<FJsonObject>* Car = nullptr;
			FSpaceLiftSpec Lift;
			if (!Each.IsValid() || !Each->TryGetObjectField(TEXT("car_floor_box"), Car) || !Box(*Car, Lift.CarM))
			{
				continue;
			}
			Lift.Name = Each->GetStringField(TEXT("name"));
			Lift.Drive = Each->GetStringField(TEXT("drive"));
			for (const TSharedPtr<FJsonValue>& StopValue : List(Each, TEXT("stops")))
			{
				const TSharedPtr<FJsonObject> At = StopValue->AsObject();
				FSpaceLiftStop Stop;
				if (At.IsValid() && Point(At, TEXT("call_point"), Stop.CallM))
				{
					Stop.Deck = At->GetStringField(TEXT("deck"));
					Stop.OffsetM = At->GetNumberField(TEXT("car_offset_u"));
					At->TryGetStringField(TEXT("door_drive"), Stop.DoorDrive);
					Lift.RiseM = FMath::Max(Lift.RiseM, Stop.OffsetM);
					Lift.Stops.Add(Stop);
				}
			}
			if (Lift.Stops.Num() >= 2)
			{
				for (FSpacePartSpec& Part : Ship.Parts)
				{
					Part.bLinear = Part.bLinear || Part.Drive == Lift.Drive;
				}
				Ship.Lifts.Add(Lift);
			}
		}
		Ship.MouthDrives.Reset();
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("deck_openings")))
		{
			FString Drive;
			if (Value->AsObject().IsValid() && Value->AsObject()->TryGetStringField(TEXT("door_drive"), Drive))
			{
				Ship.MouthDrives.Add(Drive);
			}
		}
		Ship.NozzlesM.Reset();
		for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("engine_nozzles")))
		{
			FVector At;
			if (Value->AsObject().IsValid() && Point(Value->AsObject(), TEXT("point"), At))
			{
				Ship.NozzlesM.Add(FVector4(At.X, At.Y, At.Z, Value->AsObject()->HasField(TEXT("radius")) ? Value->AsObject()->GetNumberField(TEXT("radius")) : 0.5));
			}
		}
		const TSharedPtr<FJsonObject>* Ramp = nullptr;
		TSharedPtr<FJsonObject> RampObj;
		if (Root->TryGetObjectField(TEXT("ramp"), Ramp) && Ramp && (*Ramp).IsValid())
		{
			RampObj = *Ramp;
		}
		else
		{
			const TArray<TSharedPtr<FJsonValue>>& RampsArr = List(Root, TEXT("ramps"));
			if (RampsArr.Num() > 0 && RampsArr[0].IsValid())
			{
				RampObj = RampsArr[0]->AsObject();
			}
		}
		if (RampObj.IsValid() && RampObj->HasField(TEXT("hinge_f")))
		{
			Ship.DoorM = FVector(RampObj->GetNumberField(TEXT("hinge_f")), RampObj->HasField(TEXT("hinge_r")) ? RampObj->GetNumberField(TEXT("hinge_r")) : 0.0,
				RampObj->HasField(TEXT("hinge_u")) ? RampObj->GetNumberField(TEXT("hinge_u")) : 0.0);
			double HalfW = 0.0;
			if (RampObj->TryGetNumberField(TEXT("half_width"), HalfW) && HalfW > 0.0)
			{
				Ship.RampHalfM = HalfW;
			}
			else if (RampObj->TryGetNumberField(TEXT("width"), HalfW) && HalfW > 0.0)
			{
				Ship.RampHalfM = HalfW * 0.5;
			}
			// (A ramp that runs out some other way than astern says which, and how wide it is.)
			FVector Out;
			if (Point(RampObj, TEXT("out"), Out) && !Out.IsNearlyZero())
			{
				Ship.RampOut = Out.GetSafeNormal2D();
				Ship.bSideRamp = true;
			}
		}
		ReadCompartments(Ship, Root);
		ReadDecks(Ship, Root);
		SpaceShips::ParseShipElevators(Root, Ship, Ship.ShipElevators);
	}

	void ReadInteriorLamps(FSpaceShipClass& Ship, const TSharedPtr<FJsonObject>& Root)
	{
		TArray<FLampMeta> Parsed;
		for (const TSharedPtr<FJsonValue>& LightVal : List(Root, TEXT("lights")))
		{
			FVector At;
			const TSharedPtr<FJsonObject> Each = LightVal->AsObject();
			const FString LampKind = Each.IsValid() ? Each->GetStringField(TEXT("kind")) : FString();
			FLampMeta Meta;
			if (ClassifyInteriorLamp(LampKind, Meta) && Point(Each, TEXT("point"), At))
			{
				const double DropZ = LampKind == TEXT("bunk") ? 0.1 : 0.2;
				Meta.PosM = At - FVector(0.0, 0.0, DropZ);
				Parsed.Add(Meta);
			}
		}
		if (!Parsed.IsEmpty())
		{
			Ship.LampsM.Reset(Parsed.Num());
			for (const FLampMeta& Meta : Parsed)
			{
				Ship.LampsM.Add(Meta.PosM);
			}
			ExtrasMap().FindOrAdd(Ship.Id).Lamps = MoveTemp(Parsed);
		}
	}

	/** The Wyvern's moving parts, from her maker's report as the content build copies it (Content/Ships/wyvern.json). */
	void ReadOwnParts(FSpaceShipClass& Ship, const FString& Title)
	{
		FString Text;
		TSharedPtr<FJsonObject> Root;
		if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Ships") / (Ship.Id + TEXT(".json"))))
			&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root.IsValid())
		{
			ReadParts(Ship, Root, Title);
			ReadInteriorLamps(Ship, Root);
		}
	}

	/** What a report says of a ship's shape, laid over what the game says of her kind. False if there is no report. */
	bool ReadReport(FSpaceShipClass& Ship, const FString& Title)
	{
		const FString ReportPath = SpaceShips::ResolveReportPath(Ship.Id);
		return !ReportPath.IsEmpty() && SpaceShips::ParseSpecFromFile(ReportPath, Ship, Title, nullptr);
	}

	bool Shrike(FSpaceShipClass& Ship)
	{
		Ship.Id = TEXT("shrike");
		Ship.Name = TEXT("Shrike");
		Ship.Maker = TEXT("Varda Aerospace");
		Ship.Role = TEXT("fighter");
		Ship.What = TEXT("A single-seat interceptor: four guns, twin engines, quick on the stick. No hold to speak of and no berths; climbed into by her ladder.");
		Ship.Size = 1;
		Ship.Price = 64000;
		Ship.HullPoints = 70.0;
		Ship.ShieldPoints = 80.0;
		Ship.HoldKg = 2000.0;
		Ship.Berths = 0;
		Ship.Speed = 1.35;
		Ship.Agility = 1.5;
		Ship.TurnRate = FVector(2.9, 1.75, 1.3);
		Ship.bWalkIn = false;
		if (!ReadReport(Ship, TEXT("Shrike")))
		{
			return false;
		}
		// Her machinery is all reached through one service hatch by the ladder.
		const FVector Stand = Ship.BoardM;
		const FVector Hatch = Ship.BoardM + FVector(0.0, 0.62, 1.45);
		Ship.Bays = {
			Bay(ESpaceBay::PowerPlant, TEXT("Power plant"), FVector(-3.5, 0.0, 0.6), Stand, Hatch),
			Bay(ESpaceBay::Shield, TEXT("Shield generator"), FVector(-2.0, 0.0, 1.0), Stand, Hatch),
			Bay(ESpaceBay::Engine, TEXT("Port engine"), FVector(-5.5, -1.18, 0.2), Stand, Hatch),
			Bay(ESpaceBay::Engine, TEXT("Starboard engine"), FVector(-5.5, 1.18, 0.2), Stand, Hatch),
			Bay(ESpaceBay::JumpDrive, TEXT("Jump drive"), FVector(-4.2, 0.0, 0.3), Stand, Hatch),
			Bay(ESpaceBay::Cooler, TEXT("Cooler"), FVector(-3.0, 0.9, 0.4), Stand, Hatch),
			Bay(ESpaceBay::LifeSupport, TEXT("Life support"), FVector(-1.0, 0.5, 0.2), Stand, Hatch),
			Bay(ESpaceBay::Avionics, TEXT("Flight computer"), FVector(2.5, 0.0, 0.3), Stand, Hatch),
			Bay(ESpaceBay::Capacitor, TEXT("Weapons capacitor"), FVector(1.5, 0.0, -0.1), Stand, Hatch),
			Bay(ESpaceBay::FuelTank, TEXT("Jump fuel tank"), FVector(-2.2, -0.9, 0.3), Stand, Hatch),
		};
		static const TCHAR* GunNames[] = {TEXT("Port chin cannon"), TEXT("Starboard chin cannon"), TEXT("Port wing cannon"), TEXT("Starboard wing cannon")};
		for (int32 Index = 0; Index < Ship.Muzzles.Num() && Index < 4; ++Index)
		{
			Ship.Bays.Add(Bay(ESpaceBay::Gun, GunNames[Index], Ship.Muzzles[Index] - FVector(0.8, 0.0, 0.0), Stand, Hatch));
		}
		Ship.Outline = {FVector2D(5.79, 0.0), FVector2D(2.6, 0.75), FVector2D(0.6, 1.2), FVector2D(-0.4, 2.0), FVector2D(-0.6, 4.7), FVector2D(-1.9, 4.7), FVector2D(-2.4, 2.0), FVector2D(-4.0, 1.9),
			FVector2D(-6.5, 1.6), FVector2D(-6.5, 0.0)};
		return true;
	}

	bool Halcyon(FSpaceShipClass& Ship)
	{
		Ship.Id = TEXT("halcyon");
		Ship.Name = TEXT("Halcyon");
		Ship.Maker = TEXT("Aurelian Works");
		Ship.Role = TEXT("corvette");
		Ship.What = TEXT("A crewed ship: a bridge, an engine room, quarters for six, two turrets and ninety tonnes in the hold.");
		Ship.Size = 2;
		Ship.Price = 390000;
		Ship.HullPoints = 340.0;
		Ship.ShieldPoints = 260.0;
		Ship.HoldKg = 90000.0;
		Ship.Berths = 6;
		Ship.Speed = 0.8;
		Ship.Agility = 0.55;
		Ship.TurnRate = FVector(0.95, 0.6, 0.5);
		Ship.Bays.Reset();
		if (!ReadReport(Ship, TEXT("Halcyon")))
		{
			return false;
		}
		Ship.Solid = TEXT("/Game/Ships/Halcyon/SM_ship_collision");
		Ship.TurretBase = TEXT("/Game/Ships/Halcyon/SM_turret_base");
		Ship.TurretGuns = TEXT("/Game/Ships/Halcyon/SM_turret_guns");
		// Whatever her plans did not place is given a bay by the pilot's seat, so that she is whole.
		const FVector Stand = Ship.StandBySeatM;
		const auto Want = [&Ship, &Stand](const ESpaceBay Kind, const TCHAR* Name, const bool bOptional)
		{
			for (const FSpaceBaySpec& Each : Ship.Bays)
			{
				if (Each.Kind == Kind)
				{
					return;
				}
			}
			Ship.Bays.Add(Bay(Kind, Name, Ship.SeatM + FVector(0.0, 0.0, 1.0), Stand, Ship.SeatM + FVector(-0.6, 0.9, 1.2), bOptional));
		};
		Want(ESpaceBay::PowerPlant, TEXT("Power plant"), false);
		Want(ESpaceBay::Shield, TEXT("Shield generator"), false);
		Want(ESpaceBay::Engine, TEXT("Main engine"), false);
		Want(ESpaceBay::JumpDrive, TEXT("Jump drive"), false);
		Want(ESpaceBay::Cooler, TEXT("Cooler"), false);
		Want(ESpaceBay::LifeSupport, TEXT("Life support"), false);
		Want(ESpaceBay::Avionics, TEXT("Flight computer"), false);
		Want(ESpaceBay::Capacitor, TEXT("Weapons capacitor"), false);
		Want(ESpaceBay::FuelTank, TEXT("Jump fuel tank"), false);
		for (int32 Index = 0; Index < Ship.Muzzles.Num(); ++Index)
		{
			Ship.Bays.Add(Bay(ESpaceBay::Gun, Index % 2 == 0 ? TEXT("Port cannon") : TEXT("Starboard cannon"), Ship.Muzzles[Index] - FVector(1.0, 0.0, 0.0), Stand, Ship.SeatM + FVector(0.4, Index % 2 == 0 ? -0.9 : 0.9, 0.9)));
		}
		for (const FSpaceTurretSpec& Turret : Ship.Turrets)
		{
			FVector At = Stand;
			for (const FSpacePostSpec& Post : Ship.Posts)
			{
				if (Post.Name == Turret.Post)
				{
					At = Post.AtM;
				}
			}
			Ship.Bays.Add(Bay(ESpaceBay::Turret, Tidy(Turret.Name), Turret.MountM, At + FVector(-0.7, 0.0, 0.0), At + FVector(0.3, 0.0, 1.1)));
		}
		Ship.Bays.Add(Bay(ESpaceBay::Utility, TEXT("Mining laser"), Ship.SeatM + FVector(2.0, 0.0, -1.0), Stand, Ship.SeatM + FVector(-0.6, -0.9, 1.2), true));
		return true;
	}

	/** The carriers: the Bastion, a light carrier, and the Citadel, a fleet carrier. Both land on their own gear and are read from their makers' reports the same way. */
	bool CarrierClass(FSpaceShipClass& Ship, const bool bCapital)
	{
		Ship.Id = TEXT("bastion");
		Ship.Name = TEXT("Bastion");
		Ship.Maker = TEXT("Concord Naval Yards");
		Ship.Role = TEXT("carrier");
		Ship.What = TEXT("A light carrier: a flight deck for three fighters, two turrets, a crew of a dozen. Slow to turn and hard to kill.");
		Ship.Size = 3;
		Ship.Price = 1450000;
		Ship.HullPoints = 950.0;
		Ship.ShieldPoints = 620.0;
		Ship.HoldKg = 160000.0;
		Ship.Berths = 12;
		Ship.Speed = 0.62;
		Ship.Agility = 0.35;
		Ship.TurnRate = FVector(0.5, 0.36, 0.3);
		if (bCapital)
		{
			Ship.Id = TEXT("citadel");
			Ship.Name = TEXT("Citadel");
			Ship.Role = TEXT("fleet carrier");
			Ship.What = TEXT("A fleet carrier: a hangar through her from stern to bow for eight fighters, a vehicle deck with a side ramp, twelve turrets, and berths for twenty-two. Lands on open ground.");
			Ship.Size = 5;
			Ship.Price = 9800000;
			Ship.HullPoints = 2600.0;
			Ship.ShieldPoints = 2000.0;
			Ship.HoldKg = 900000.0;
			Ship.Berths = 22;
			Ship.Speed = 0.42;
			Ship.Agility = 0.2;
			Ship.TurnRate = FVector(0.22, 0.16, 0.14);
		}
		Ship.Bays.Reset();
		if (!ReadReport(Ship, bCapital ? TEXT("Citadel") : TEXT("Bastion")))
		{
			return false;
		}
		Ship.Solid = bCapital ? TEXT("/Game/Ships/Citadel/SM_ship_collision") : TEXT("/Game/Ships/Bastion/SM_ship_collision");
		// Citadel uses her own dedicated heavy capital twin-barrel naval turrets (falls back to Halcyon if not yet imported).
		const bool bHasCitadelTurret = bCapital && FPackageName::DoesPackageExist(TEXT("/Game/Ships/Citadel/SM_turret_base"));
		Ship.TurretBase = bHasCitadelTurret ? TEXT("/Game/Ships/Citadel/SM_turret_base") : TEXT("/Game/Ships/Halcyon/SM_turret_base");
		Ship.TurretGuns = bHasCitadelTurret ? TEXT("/Game/Ships/Citadel/SM_turret_guns") : TEXT("/Game/Ships/Halcyon/SM_turret_guns");
		if (bHasCitadelTurret)
		{
			Ship.TurretPivotM = FVector(0.26, 0.0, 0.98);
			Ship.TurretMuzzlesM = {FVector(5.20, -0.50, 0.0), FVector(5.20, 0.50, 0.0)};
		}
		const FVector Stand = Ship.StandBySeatM;
		const auto Want = [&Ship, &Stand](const ESpaceBay Kind, const TCHAR* Name)
		{
			for (const FSpaceBaySpec& Each : Ship.Bays)
			{
				if (Each.Kind == Kind)
				{
					return;
				}
			}
			Ship.Bays.Add(Bay(Kind, Name, Ship.SeatM + FVector(0.0, 0.0, 1.0), Stand, Ship.SeatM + FVector(-0.6, 0.9, 1.2)));
		};
		Want(ESpaceBay::PowerPlant, TEXT("Power plant"));
		Want(ESpaceBay::Shield, TEXT("Shield generator"));
		Want(ESpaceBay::Engine, TEXT("Main engine"));
		Want(ESpaceBay::JumpDrive, TEXT("Jump drive"));
		Want(ESpaceBay::Cooler, TEXT("Cooler"));
		Want(ESpaceBay::LifeSupport, TEXT("Life support"));
		Want(ESpaceBay::Avionics, TEXT("Flight computer"));
		Want(ESpaceBay::Capacitor, TEXT("Weapons capacitor"));
		Want(ESpaceBay::FuelTank, TEXT("Jump fuel tank"));
		for (int32 Index = 0; Index < Ship.Muzzles.Num(); ++Index)
		{
			Ship.Bays.Add(Bay(ESpaceBay::Gun, Index % 2 == 0 ? TEXT("Port cannon") : TEXT("Starboard cannon"), Ship.Muzzles[Index] - FVector(1.0, 0.0, 0.0), Stand, Ship.SeatM + FVector(0.4, Index % 2 == 0 ? -0.9 : 0.9, 0.9)));
		}
		for (const FSpaceTurretSpec& Turret : Ship.Turrets)
		{
			FVector At = Stand;
			for (const FSpacePostSpec& Post : Ship.Posts)
			{
				if (Post.Name == Turret.Post)
				{
					At = Post.AtM;
				}
			}
			Ship.Bays.Add(Bay(ESpaceBay::Turret, Tidy(Turret.Name), Turret.MountM, At + FVector(-0.7, 0.0, 0.0), At + FVector(0.3, 0.0, 1.1)));
		}
		return true;
	}

	bool Citadel(FSpaceShipClass& Ship)
	{
		return CarrierClass(Ship, true);
	}

	bool Bastion(FSpaceShipClass& Ship)
	{
		return CarrierClass(Ship, false);
	}

	/** Plans list the guns' muzzles and no bays for them: give each its own, after all others so that older saves keep their places. They are worked on where the capacitor that feeds them stands. */
	void AddGunBays(FSpaceShipClass& Ship)
	{
		if (Ship.Muzzles.IsEmpty() || Ship.Bays.ContainsByPredicate([](const FSpaceBaySpec& Each) { return Each.Kind == ESpaceBay::Gun; }))
		{
			return;
		}
		const FSpaceBaySpec* Feed = Ship.Bays.FindByPredicate([](const FSpaceBaySpec& Each) { return Each.Kind == ESpaceBay::Capacitor; });
		const FVector Stand = Feed ? Feed->StandM : Ship.StandBySeatM;
		const FVector Panel = Feed ? Feed->PanelM : Ship.SeatM + FVector(0.4, 0.0, 1.0);
		const FVector Along = FVector::CrossProduct(((Stand - Panel) * FVector(1.0, 1.0, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), FVector::UpVector);
		for (int32 Index = 0; Index < Ship.Muzzles.Num(); ++Index)
		{
			TArray<FString> Words;
			(Ship.MuzzleNames.IsValidIndex(Index) ? Ship.MuzzleNames[Index] : FString()).ParseIntoArray(Words, TEXT("_"));
			const TCHAR* Side = Ship.Muzzles[Index].Y < 0.0 ? TEXT("Port") : TEXT("Starboard");
			Words.RemoveAll([](const FString& Word) { return Word == TEXT("port") || Word == TEXT("stbd") || Word == TEXT("starboard"); });
			if (Words.Num() < 2)
			{
				Words.Add(TEXT("cannon"));
			}
			FSpaceBaySpec Spec;
			Spec.Kind = ESpaceBay::Gun;
			Spec.Name = FString::Printf(TEXT("%s %s"), Side, *FString::Join(Words, TEXT(" ")));
			Spec.AtM = Ship.Muzzles[Index] - FVector(1.0, 0.0, 0.0);
			Spec.StandM = Stand;
			Spec.PanelM = Panel + Along * ((Index - (Ship.Muzzles.Num() - 1) * 0.5) * 0.22) - FVector(0.0, 0.0, 0.32);
			Ship.Bays.Add(Spec);
		}
	}

	bool LoadV6HeroClass(FSpaceShipClass& Ship, const TCHAR* Id, const TCHAR* Name, const TCHAR* Maker, const TCHAR* Role, const TCHAR* What,
		const int32 Size, const int32 Price, const double HullPts, const double ShieldPts, const double HoldKg, const int32 Berths,
		const double Speed, const double Agility, const FVector& TurnRate, const bool bWalkIn, const TCHAR* Title)
	{
		Ship = FSpaceShipClass();
		Ship.Id = Id;
		Ship.Name = Name;
		Ship.Maker = Maker;
		Ship.Role = Role;
		Ship.What = What;
		Ship.Size = Size;
		Ship.Price = Price;
		Ship.HullPoints = HullPts;
		Ship.ShieldPoints = ShieldPts;
		Ship.HoldKg = HoldKg;
		Ship.Berths = Berths;
		Ship.Speed = Speed;
		Ship.Agility = Agility;
		Ship.TurnRate = TurnRate;
		Ship.bWalkIn = bWalkIn;
		Ship.bPreferV6Mesh = true;
		const FString ReportPath = SpaceShips::ResolveReportPath(Ship.Id);
		if (ReportPath.IsEmpty() || !SpaceShips::ParseSpecFromFile(ReportPath, Ship, Title, nullptr))
		{
			return false;
		}
		AddGunBays(Ship);
		return true;
	}

	TArray<FSpaceShipClass>& List()
	{
		static TArray<FSpaceShipClass> All = []
		{
			FSpaceShipClass First = Wyvern();
			ReadOwnParts(First, TEXT("Wyvern"));
			First.FallbackMeshes = BuildCandidateMeshPaths(First.Id, TEXT("Wyvern"), false);
			return TArray<FSpaceShipClass>{First};
		}();
		return All;
	}

	double HealthFactor(const float Health)
	{
		// A damaged machine still does most of its work; a nearly dead one does none.
		return Health < 0.08f ? 0.0 : 0.4 + 0.6 * Health;
	}
}

ESpaceBay SpaceShips::BayKindOf(const FString& Name)
{
	return KindOf(Name);
}

TArray<FString> SpaceShips::V6FleetIds()
{
	return {
		TEXT("wyvern_v6"),
		TEXT("shrike_v6"),
		TEXT("halcyon_v6"),
		TEXT("bastion_v6"),
		TEXT("kestrel_v6"),
		TEXT("sovereign_v6"),
	};
}

TArray<FString> SpaceShips::V7FleetIds()
{
	return {
		TEXT("wyvern_v7"),
		TEXT("shrike_v7"),
		TEXT("halcyon_v7"),
		TEXT("bastion_v7"),
		TEXT("kestrel_v7"),
		TEXT("sovereign_v7"),
		TEXT("nightjar_v7"),
		TEXT("foundry_v7"),
	};
}

FString SpaceShips::ResolveReportPath(const FString& ShipId)
{
	const FString Lower = ShipId.ToLower();
	const bool bIsV7 = Lower.EndsWith(TEXT("_v7"));
	const bool bIsV6OrNew = Lower.EndsWith(TEXT("_v6")) || Lower == TEXT("kestrel") || Lower == TEXT("sovereign") || Lower == TEXT("nightjar") || Lower == TEXT("foundry");
	const FString Base = BaseShipId(Lower);
	const FString V7Id = Base + TEXT("_v7");
	const FString V6Id = Lower.EndsWith(TEXT("_v6")) ? Lower : (Base + TEXT("_v6"));

	TArray<FString> Candidates;
	if (bIsV7)
	{
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / TEXT("V7") / (V7Id + TEXT("_report.json")));
		Candidates.Add(FPaths::ProjectDir() / TEXT("SourceAssets") / TEXT("generated") / TEXT("ships_v7") / V7Id / (V7Id + TEXT("_report.json")));
	}
	if (bIsV6OrNew || bIsV7)
	{
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / TEXT("V6") / (V6Id + TEXT("_report.json")));
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / (V6Id + TEXT(".json")));
		Candidates.Add(FPaths::ProjectDir() / TEXT("SourceAssets") / TEXT("generated") / TEXT("ships_v6") / V6Id / (V6Id + TEXT("_report.json")));
		if (Base != TEXT("kestrel") && Base != TEXT("sovereign") && Base != TEXT("nightjar") && Base != TEXT("foundry"))
		{
			Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / (Base + TEXT(".json")));
		}
	}
	else
	{
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / (Lower + TEXT(".json")));
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / TEXT("V7") / (V7Id + TEXT("_report.json")));
		Candidates.Add(FPaths::ProjectDir() / TEXT("SourceAssets") / TEXT("generated") / TEXT("ships_v7") / V7Id / (V7Id + TEXT("_report.json")));
		Candidates.Add(FPaths::ProjectContentDir() / TEXT("Ships") / TEXT("V6") / (V6Id + TEXT("_report.json")));
		Candidates.Add(FPaths::ProjectDir() / TEXT("SourceAssets") / TEXT("generated") / TEXT("ships_v6") / V6Id / (V6Id + TEXT("_report.json")));
	}

	for (const FString& Path : Candidates)
	{
		if (FPaths::FileExists(Path))
		{
			return Path;
		}
	}
	return FString();
}

FString SpaceShips::ResolveMeshPath(const FString& ShipId, const FString& Title, const bool bPreferV6)
{
	const TArray<FString> Candidates = BuildCandidateMeshPaths(ShipId, Title, bPreferV6);
	for (const FString& Candidate : Candidates)
	{
		FString ResolvedObj;
		if (ResolveExistingMeshObjectPath(Candidate, ResolvedObj))
		{
			return FPackageName::ObjectPathToPackageName(ResolvedObj);
		}
	}
	return Candidates.Num() > 0 ? Candidates[0] : FString();
}

bool SpaceShips::ResolveHullStaticMeshObjectPath(const FSpaceShipClass& ShipClass, FString& OutObjectPath)
{
	// Track A1 Safe Split-Hull Auto-Swap: for V7 ships, prefer `/Game/Art/Ships/V7/<Ship>/SM_<ship>_hull_static`
	// ONLY when BOTH the split static hull AND >= 1 articulated `Parts/` mesh from report["parts"] exist on disk.
	// Otherwise stay seamlessly on the monolithic `SM_<ship>` with zero regression when split parts are absent.
	if (ShipClass.bPreferV6Mesh || ShipClass.Id.EndsWith(TEXT("_v7")))
	{
		bool bHasLiveSplitParts = false;
		for (const FSpacePartSpec& Part : ShipClass.Parts)
		{
			if (Part.Mesh.StartsWith(TEXT("/Game/Art/Ships/V7/"))
				&& Part.Mesh.Contains(TEXT("/Parts/"))
				&& FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Part.Mesh)))
			{
				bHasLiveSplitParts = true;
				break;
			}
		}
		if (bHasLiveSplitParts)
		{
			const FString Base = BaseShipId(ShipClass.Id);
			const FString V7Base = (Base == TEXT("citadel")) ? TEXT("bastion") : Base;
			const FString V7Title = (Base == TEXT("citadel")) ? TEXT("Bastion") : ShipTitleForId(ShipClass.Id);
			const FString SplitHullPkg = FString::Printf(TEXT("/Game/Art/Ships/V7/%s/SM_%s_v7_hull_static"), *V7Title, *V7Base);
			if (ResolveExistingMeshObjectPath(SplitHullPkg, OutObjectPath))
			{
				return true;
			}
		}
	}

	TArray<FString> Candidates;
	if (!ShipClass.Mesh.IsEmpty())
	{
		Candidates.AddUnique(ShipClass.Mesh);
	}
	for (const FString& Fallback : ShipClass.FallbackMeshes)
	{
		if (!Fallback.IsEmpty())
		{
			Candidates.AddUnique(Fallback);
		}
	}
	for (const FString& Derived : BuildCandidateMeshPaths(ShipClass.Id, ShipTitleForId(ShipClass.Id), ShipClass.bPreferV6Mesh))
	{
		Candidates.AddUnique(Derived);
	}
	for (const FString& Candidate : Candidates)
	{
		if (ResolveExistingMeshObjectPath(Candidate, OutObjectPath))
		{
			return true;
		}
	}
	return false;
}

namespace
{
	/** Normalizes legacy snake_case modular kit folder paths to their real PascalCase UE 5.8 Content folders
	 *  and falls back to the canonical physicalized military elevator cab StaticMesh when missing/empty. */
	FString NormalizeShipElevatorCabMeshPath(const FString& RawPath)
	{
		static const FString DefaultCabObjPath = TEXT("/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive");
		static const TPair<const TCHAR*, const TCHAR*> KitFolderAliases[] = {
			{ TEXT("/Game/Art/Modular/outpost_interior_military_kit/"),   TEXT("/Game/Art/Modular/OutpostInteriorMilitaryKit/") },
			{ TEXT("/Game/Art/Modular/outpost_interior_industrial_kit/"), TEXT("/Game/Art/Modular/OutpostInteriorIndustrialKit/") },
			{ TEXT("/Game/Art/Modular/outpost_interior_frontier_kit/"),   TEXT("/Game/Art/Modular/OutpostInteriorFrontierKit/") },
		};

		auto BuildObjPath = [](const FString& InPath) -> FString
		{
			if (InPath.Contains(TEXT(".")))
			{
				return InPath;
			}
			return InPath + TEXT(".") + FPackageName::GetShortName(InPath);
		};

		auto TryResolve = [&BuildObjPath](const FString& Candidate, FString& OutResolved) -> bool
		{
			if (!Candidate.StartsWith(TEXT("/Game/")))
			{
				return false;
			}
			const FString ObjPath = BuildObjPath(Candidate);
			const FString PkgPath = FPackageName::ObjectPathToPackageName(ObjPath);
			if (FPackageName::DoesPackageExist(PkgPath))
			{
				OutResolved = ObjPath;
				return true;
			}
			return false;
		};

		FString Resolved;
		if (!RawPath.IsEmpty())
		{
			if (TryResolve(RawPath, Resolved))
			{
				return Resolved;
			}
			for (const auto& Alias : KitFolderAliases)
			{
				if (RawPath.StartsWith(Alias.Key))
				{
					const FString Remapped = FString(Alias.Value) + RawPath.Mid(FCString::Strlen(Alias.Key));
					if (TryResolve(Remapped, Resolved))
					{
						return Resolved;
					}
					return BuildObjPath(Remapped);
				}
			}
		}

		if (TryResolve(DefaultCabObjPath, Resolved))
		{
			return Resolved;
		}
		return RawPath.IsEmpty() ? DefaultCabObjPath : RawPath;
	}
}

void SpaceShips::ParseShipElevators(const TSharedPtr<FJsonObject>& Root, const FSpaceShipClass& ShipContext, TArray<FSpaceShipElevatorSpec>& OutElevators)
{
	OutElevators.Reset();
	if (Root.IsValid())
	{
		const TArray<TSharedPtr<FJsonValue>>& ElevEntries = List(Root, TEXT("elevators"));
		for (int32 EntryIdx = 0; EntryIdx < ElevEntries.Num(); ++EntryIdx)
		{
			const TSharedPtr<FJsonObject> Obj = ElevEntries[EntryIdx].IsValid() ? ElevEntries[EntryIdx]->AsObject() : nullptr;
			if (!Obj.IsValid())
			{
				continue;
			}
			// Legacy animated-part lifts ("car_floor_box" + "drive") stay in Ship.Lifts.
			const TSharedPtr<FJsonObject>* LegacyCarBox = nullptr;
			if (Obj->TryGetObjectField(TEXT("car_floor_box"), LegacyCarBox) && !Obj->HasField(TEXT("shaft_id")) && !Obj->HasField(TEXT("cab_pos")))
			{
				continue;
			}

			FSpaceShipElevatorSpec Elev;
			if (!Obj->TryGetStringField(TEXT("shaft_id"), Elev.ShaftId) || Elev.ShaftId.IsEmpty())
			{
				if (!Obj->TryGetStringField(TEXT("name"), Elev.ShaftId) || Elev.ShaftId.IsEmpty())
				{
					Elev.ShaftId = FString::Printf(TEXT("%s_elev_%d"), *ShipContext.Id, EntryIdx);
				}
			}
			Obj->TryGetStringField(TEXT("domain"), Elev.Domain);
			Obj->TryGetStringField(TEXT("style"), Elev.Style);

			double SpeedMps = 3.2;
			if (Obj->TryGetNumberField(TEXT("speed_mps"), SpeedMps))
			{
				Elev.SpeedMps = FMath::Max(SpeedMps, 0.5);
			}

			FVector CabSizeM(2.2, 2.2, 2.6);
			if (Point(Obj, TEXT("cab_size_m"), CabSizeM))
			{
				Elev.CabSizeM = FVector(FMath::Max(CabSizeM.X, 1.0), FMath::Max(CabSizeM.Y, 1.0), FMath::Max(CabSizeM.Z, 2.0));
			}

			Obj->TryGetNumberField(TEXT("cab_yaw_deg"), Elev.CabYawDeg);
			Point(Obj, TEXT("cab_pos"), Elev.CabOriginLocalM);
			FString RawCabMeshPath;
			Obj->TryGetStringField(TEXT("cab_ue_static_mesh"), RawCabMeshPath);
			Elev.CabMeshPath = NormalizeShipElevatorCabMeshPath(RawCabMeshPath);

			const TArray<TSharedPtr<FJsonValue>>& StopArr = List(Obj, TEXT("stops"));
			for (int32 i = 0; i < StopArr.Num(); ++i)
			{
				const TSharedPtr<FJsonObject> StopObj = StopArr[i].IsValid() ? StopArr[i]->AsObject() : nullptr;
				if (!StopObj.IsValid())
				{
					continue;
				}
				FSpaceShipElevatorStopSpec Stop;
				double FloorNum = static_cast<double>(i);
				StopObj->TryGetNumberField(TEXT("floor_idx"), FloorNum);
				Stop.FloorIdx = FMath::RoundToInt32(FloorNum);
				if (!StopObj->TryGetStringField(TEXT("label"), Stop.Label) || Stop.Label.IsEmpty())
				{
					if (!StopObj->TryGetStringField(TEXT("deck"), Stop.Label) || Stop.Label.IsEmpty())
					{
						Stop.Label = FString::Printf(TEXT("DECK %d"), Stop.FloorIdx);
					}
				}
				if (!StopObj->TryGetNumberField(TEXT("z_m"), Stop.ZLocalM))
				{
					StopObj->TryGetNumberField(TEXT("car_offset_u"), Stop.ZLocalM);
				}
				if (!Point(StopObj, TEXT("portal_pos"), Stop.PortalLocalM))
				{
					Stop.PortalLocalM = FVector(Elev.CabOriginLocalM.X, Elev.CabOriginLocalM.Y, Stop.ZLocalM);
				}
				FVector DoorFacing;
				if (Point(StopObj, TEXT("door_facing"), DoorFacing) && FVector2D(DoorFacing.X, DoorFacing.Y).SizeSquared() > 1.0e-6)
				{
					// SM_oim_elevator_cab_interactive opens along Blender -Y (= UE +Y at Yaw=0).
					// Rotating (0, +1, 0) by UE FRotator(0, Yaw, 0) gives (-sin(Yaw), cos(Yaw), 0),
					// so matching ship-space DoorFacing=(dx, dy) requires Yaw = atan2(-dx, dy).
					double Yaw = FMath::RadiansToDegrees(FMath::Atan2(-DoorFacing.X, DoorFacing.Y));
					Yaw = FMath::Fmod(Yaw, 360.0);
					if (Yaw < 0.0)
					{
						Yaw += 360.0;
					}
					Stop.DoorFacingYawDeg = Yaw;
					Stop.bHasDoorFacing = true;
				}
				Elev.Stops.Add(MoveTemp(Stop));
			}

			if (Elev.Stops.IsEmpty())
			{
				const TArray<TSharedPtr<FJsonValue>>& StopsZArr = List(Obj, TEXT("stops_z_m"));
				for (int32 i = 0; i < StopsZArr.Num(); ++i)
				{
					if (!StopsZArr[i].IsValid())
					{
						continue;
					}
					FSpaceShipElevatorStopSpec Stop;
					Stop.FloorIdx = i;
					Stop.Label = FString::Printf(TEXT("DECK %d"), i);
					Stop.ZLocalM = StopsZArr[i]->AsNumber();
					Stop.PortalLocalM = FVector(Elev.CabOriginLocalM.X, Elev.CabOriginLocalM.Y, Stop.ZLocalM);
					Elev.Stops.Add(MoveTemp(Stop));
				}
			}

			if (Elev.Stops.Num() < 2)
			{
				continue;
			}

			const TArray<TSharedPtr<FJsonValue>>& PanelArr = List(Obj, TEXT("call_panels"));
			for (const TSharedPtr<FJsonValue>& PanelVal : PanelArr)
			{
				const TSharedPtr<FJsonObject> PanelObj = PanelVal.IsValid() ? PanelVal->AsObject() : nullptr;
				FVector PanelPosM;
				if (!PanelObj.IsValid() || !Point(PanelObj, TEXT("pos"), PanelPosM))
				{
					continue;
				}
				int32 MatchedStopIdx = INDEX_NONE;
				double FloorNum = 0.0;
				if (PanelObj->TryGetNumberField(TEXT("floor_idx"), FloorNum))
				{
					const int32 FloorIdx = FMath::RoundToInt32(FloorNum);
					for (int32 i = 0; i < Elev.Stops.Num(); ++i)
					{
						if (Elev.Stops[i].FloorIdx == FloorIdx)
						{
							MatchedStopIdx = i;
							break;
						}
					}
				}
				if (MatchedStopIdx == INDEX_NONE)
				{
					double BestDiff = TNumericLimits<double>::Max();
					for (int32 i = 0; i < Elev.Stops.Num(); ++i)
					{
						const double Diff = FMath::Abs((PanelPosM.Z - 1.35) - Elev.Stops[i].ZLocalM);
						if (Diff < BestDiff)
						{
							BestDiff = Diff;
							MatchedStopIdx = i;
						}
					}
				}
				Elev.CallPanelLocalM.Add(PanelPosM);
				Elev.CallPanelStopIdx.Add(FMath::Max(MatchedStopIdx, 0));
			}

			if (Elev.CallPanelLocalM.IsEmpty())
			{
				for (int32 i = 0; i < Elev.Stops.Num(); ++i)
				{
					Elev.CallPanelLocalM.Add(Elev.Stops[i].PortalLocalM + FVector(0.0, 0.0, 1.35));
					Elev.CallPanelStopIdx.Add(i);
				}
			}

			OutElevators.Add(MoveTemp(Elev));
		}
	}

	// Clean synthetic multi-deck lift fallback when decks >= 2 and no explicit canonical elevators[] or legacy lifts exist.
	if (OutElevators.IsEmpty() && ShipContext.Lifts.IsEmpty() && ShipContext.bWalkIn && ShipContext.Decks.Num() >= 2)
	{
		FSpaceShipElevatorSpec Synth;
		Synth.ShaftId = FString::Printf(TEXT("%s_deck_lift"), ShipContext.Id.IsEmpty() ? TEXT("ship") : *ShipContext.Id);
		Synth.Domain = TEXT("ship");
		Synth.Style = TEXT("ship_deck_lift");
		Synth.SpeedMps = 3.2;
		Synth.CabSizeM = FVector(2.2, 2.2, 2.6);
		Synth.CabMeshPath = NormalizeShipElevatorCabMeshPath(FString());
		Synth.bSynthetic = true;

		FVector2D ShaftXY(ShipContext.HullMiddleM.X, ShipContext.HullMiddleM.Y);
		FVector2D PortalOffsetXY = FVector2D::ZeroVector;
		double SynthDoorYawDeg = 0.0;
		bool bHasSynthFacing = false;
		bool bFoundAnchor = false;
		for (const FSpacePassSpec& Pass : ShipContext.Passes)
		{
			if (Pass.bStairs)
			{
				ShaftXY = FVector2D(Pass.MouthM[0].X, Pass.MouthM[0].Y);
				bFoundAnchor = true;
				break;
			}
		}
		// Prefer an inter-deck doorway (e.g., Sovereign V7 eng_bulkhead connecting lower engineering to upper spine)
		// offset slightly onto the lower-deck side so the lift never lands inside a central reactor core.
		if (!bFoundAnchor)
		{
			for (const FSpacePassSpec& Pass : ShipContext.Passes)
			{
				if (ShipContext.Compartments.IsValidIndex(Pass.Room[0]) && ShipContext.Compartments.IsValidIndex(Pass.Room[1]))
				{
					const double Z0 = ShipContext.Compartments[Pass.Room[0]].Box.Min.Z;
					const double Z1 = ShipContext.Compartments[Pass.Room[1]].Box.Min.Z;
					if (FMath::Abs(Z0 - Z1) > 1.5)
					{
						const int32 LowSide = Z0 <= Z1 ? 0 : 1;
						const FVector LowerAnchor = Pass.MouthM[LowSide] + Pass.IntoM[LowSide] * 1.3;
						ShaftXY = FVector2D(LowerAnchor.X, LowerAnchor.Y);
						const FVector2D Facing(-Pass.IntoM[LowSide].X, -Pass.IntoM[LowSide].Y);
						if (Facing.SizeSquared() > 1.0e-6)
						{
							const FVector2D UnitFacing = Facing.GetSafeNormal();
							PortalOffsetXY = UnitFacing * 1.25;
							double Yaw = FMath::RadiansToDegrees(FMath::Atan2(-UnitFacing.X, UnitFacing.Y));
							Yaw = FMath::Fmod(Yaw, 360.0);
							if (Yaw < 0.0)
							{
								Yaw += 360.0;
							}
							SynthDoorYawDeg = Yaw;
							bHasSynthFacing = true;
						}
						bFoundAnchor = true;
						break;
					}
				}
			}
		}
		if (!bFoundAnchor)
		{
			for (const FSpaceRoomSpec& Room : ShipContext.Compartments)
			{
				if (Room.Name.Contains(TEXT("engineering")))
				{
					const FVector Center = Room.Box.GetCenter();
					ShaftXY = FVector2D(Center.X, Center.Y);
					bFoundAnchor = true;
					break;
				}
			}
		}
		if (!bFoundAnchor && !ShipContext.Compartments.IsEmpty())
		{
			const FVector Center = ShipContext.Compartments[0].Box.GetCenter();
			ShaftXY = FVector2D(Center.X, Center.Y);
		}

		Synth.CabOriginLocalM = FVector(ShaftXY.X, ShaftXY.Y, ShipContext.Decks[0].Value);
		if (bHasSynthFacing)
		{
			Synth.CabYawDeg = SynthDoorYawDeg;
		}
		for (int32 i = 0; i < ShipContext.Decks.Num(); ++i)
		{
			FSpaceShipElevatorStopSpec Stop;
			Stop.FloorIdx = i;
			Stop.Label = Tidy(ShipContext.Decks[i].Key).ToUpper();
			Stop.ZLocalM = ShipContext.Decks[i].Value;
			Stop.PortalLocalM = FVector(ShaftXY.X + PortalOffsetXY.X, ShaftXY.Y + PortalOffsetXY.Y, Stop.ZLocalM);
			if (bHasSynthFacing)
			{
				Stop.DoorFacingYawDeg = SynthDoorYawDeg;
				Stop.bHasDoorFacing = true;
			}
			Synth.Stops.Add(MoveTemp(Stop));
			Synth.CallPanelLocalM.Add(FVector(ShaftXY.X + PortalOffsetXY.X, ShaftXY.Y + PortalOffsetXY.Y, ShipContext.Decks[i].Value + 1.35));
			Synth.CallPanelStopIdx.Add(i);
		}
		OutElevators.Add(MoveTemp(Synth));
	}
}

bool SpaceShips::ParseSpec(const TSharedPtr<FJsonObject>& Root, FSpaceShipClass& Ship, const FString& Title, FSpaceShipParseResult* OutResult)
{
	FSpaceShipParseResult LocalResult;
	if (!Root.IsValid())
	{
		if (OutResult)
		{
			*OutResult = LocalResult;
		}
		return false;
	}

	const bool bIsV6 = Ship.bPreferV6Mesh || Ship.Id.EndsWith(TEXT("_v6")) || Ship.Id.EndsWith(TEXT("_v7"));
	const FString EffTitle = Title.IsEmpty() ? ShipTitleForId(Ship.Id) : Title;
	Ship.FallbackMeshes = BuildCandidateMeshPaths(Ship.Id, EffTitle, bIsV6);
	if (bIsV6)
	{
		Ship.Mesh = ResolveMeshPath(Ship.Id, EffTitle, true);
	}
	else
	{
		Ship.Mesh = FString::Printf(TEXT("/Game/Ships/%s/SM_ship_%s"), *EffTitle, *Ship.Id);
	}

	double GearVal = Ship.GearM;
	if (Root->TryGetNumberField(TEXT("gear_m"), GearVal))
	{
		Ship.GearM = GearVal;
	}
	Point(Root, TEXT("pilot_eye"), Ship.EyeM);
	Point(Root, TEXT("seat"), Ship.SeatM);
	Ship.StandBySeatM = Ship.SeatM - FVector(0.8, 0.0, 0.0);
	Point(Root, TEXT("stand_by_seat"), Ship.StandBySeatM);
	if (!Point(Root, TEXT("ramp_foot"), Ship.BoardM))
	{
		Point(Root, TEXT("boarding_point"), Ship.BoardM);
	}
	const TSharedPtr<FJsonObject>* Hull = nullptr;
	if (Root->TryGetObjectField(TEXT("hull_box"), Hull))
	{
		Point(*Hull, TEXT("middle"), Ship.HullMiddleM);
		Point(*Hull, TEXT("half"), Ship.HullHalfM);
	}
	Ship.Muzzles.Reset();
	Ship.MuzzleNames.Reset();
	for (const TSharedPtr<FJsonValue>& Gun : List(Root, TEXT("guns")))
	{
		FVector At;
		if (Gun.IsValid() && Point(Gun->AsObject(), TEXT("point"), At))
		{
			Ship.Muzzles.Add(At);
			FString Called;
			Gun->AsObject()->TryGetStringField(TEXT("name"), Called);
			Ship.MuzzleNames.Add(Called);
		}
	}
	Ship.LampsM.Reset();
	ExtrasMap().FindOrAdd(Ship.Id).Lamps.Reset();
	ReadInteriorLamps(Ship, Root);

	// The rooms: everywhere one can stand, with a little slack (supports top-level "rooms" and "walk_bounds.rooms").
	Ship.Rooms.Reset();
	const TArray<TSharedPtr<FJsonValue>>& TopRooms = List(Root, TEXT("rooms"));
	const TArray<TSharedPtr<FJsonValue>>* EffectiveRooms = &TopRooms;
	const TSharedPtr<FJsonObject>* WalkBounds = nullptr;
	if (TopRooms.IsEmpty() && Root->TryGetObjectField(TEXT("walk_bounds"), WalkBounds) && WalkBounds && (*WalkBounds).IsValid())
	{
		EffectiveRooms = &List(*WalkBounds, TEXT("rooms"));
	}
	for (const TSharedPtr<FJsonValue>& Room : *EffectiveRooms)
	{
		FBox Space;
		const TSharedPtr<FJsonObject>* Bounds = nullptr;
		if (Room.IsValid() && Room->AsObject().IsValid() && Room->AsObject()->TryGetObjectField(TEXT("box"), Bounds) && Box(*Bounds, Space))
		{
			Ship.Rooms.Add(Space.ExpandBy(FVector(0.35, 0.35, 0.3)));
		}
	}
	FString ClassField;
	if (Root->TryGetStringField(TEXT("class"), ClassField) && ClassField.Equals(TEXT("fighter"), ESearchCase::IgnoreCase) && Ship.Rooms.IsEmpty())
	{
		Ship.bWalkIn = false;
	}
	else if (!Ship.Rooms.IsEmpty())
	{
		Ship.bWalkIn = true;
	}
	if (Ship.Rooms.Num() > 1)
	{
		// Rooms on several decks, with stairs, doors and a ramp between: anywhere within the hull counts as aboard.
		Ship.Rooms.Add(FBox(Ship.HullMiddleM - Ship.HullHalfM - FVector(0.0, 0.0, 0.6), Ship.HullMiddleM + Ship.HullHalfM));
	}
	const TSharedPtr<FJsonObject>* Inside = nullptr;
	FBox Whole;
	if (Ship.Rooms.IsEmpty() && Ship.bWalkIn && Root->TryGetObjectField(TEXT("interior"), Inside) && Box(*Inside, Whole))
	{
		Ship.Rooms.Add(Whole.ExpandBy(FVector(0.3, 0.05, 0.3)));
	}

	// Posts for the crew.
	Ship.Posts.Reset();
	for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("stations")))
	{
		const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
		if (!Each.IsValid())
		{
			continue;
		}
		FSpacePostSpec Post;
		Each->TryGetStringField(TEXT("name"), Post.Name);
		Each->TryGetStringField(TEXT("role"), Post.Role);
		const bool bSeatGiven = Point(Each, TEXT("seat"), Post.SeatM);
		Point(Each, TEXT("faces"), Post.Faces);
		Post.Faces = Post.Faces.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		Post.AtM = Post.SeatM;
		if (!Point(Each, TEXT("stand"), Post.AtM) && bSeatGiven)
		{
			Post.AtM = Post.SeatM - Post.Faces * 0.75;
		}
		Post.bSeat = bSeatGiven && FVector::Dist(Post.SeatM, Post.AtM) > 0.3;
		Post.Role = Post.Role == TEXT("systems") || Post.Role == TEXT("engineer") ? FString(TEXT("engineer")) : Post.Role;
		if (Post.Name != TEXT("pilot") && Post.Role != TEXT("pilot"))
		{
			Ship.Posts.Add(Post);
		}
	}

	// Machinery, where her plans put it ("components" with fallback to "systems").
	const TArray<TSharedPtr<FJsonValue>>& ComponentsList = !List(Root, TEXT("components")).IsEmpty()
		? List(Root, TEXT("components"))
		: List(Root, TEXT("systems"));
	if (!ComponentsList.IsEmpty())
	{
		Ship.Bays.Reset();
	}
	TMap<FString, int32> BayByName;
	for (const TSharedPtr<FJsonValue>& Value : ComponentsList)
	{
		const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
		if (!Each.IsValid())
		{
			continue;
		}
		FString RawKind;
		Each->TryGetStringField(TEXT("kind"), RawKind);
		const ESpaceBay Kind = KindOf(RawKind);
		if (Kind == ESpaceBay::Count)
		{
			++LocalResult.UnknownBayCount;
			LocalResult.UnknownBayKinds.Add(RawKind);
			continue;
		}
		FSpaceBaySpec Spec;
		Spec.Kind = Kind;
		FString RawName;
		Each->TryGetStringField(TEXT("name"), RawName);
		Spec.Name = Tidy(RawName);
		Point(Each, TEXT("point"), Spec.AtM);
		Spec.StandM = Spec.AtM;
		Point(Each, TEXT("stand"), Spec.StandM);
		FVector Size(1.0, 1.0, 1.6);
		Point(Each, TEXT("size"), Size);
		const FVector Toward = ((Spec.StandM - Spec.AtM) * FVector(1.0, 1.0, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector(0.0, 1.0, 0.0));
		const double Reach = FMath::Abs(Toward.X) * Size.X * 0.5 + FMath::Abs(Toward.Y) * Size.Y * 0.5;
		const double StandDist2D = FVector::Dist2D(Spec.StandM, Spec.AtM);
		Spec.PanelM = StandDist2D > Reach + 1.45
			? (Spec.StandM - Toward * 0.55)
			: (Spec.AtM + Toward * FMath::Min(Reach + 0.03, StandDist2D - 0.35));
		Spec.PanelM.Z = Spec.StandM.Z + FMath::Clamp(Size.Z * 0.8, 0.6, 1.45);
		BayByName.Add(RawName, Ship.Bays.Num());
		Ship.Bays.Add(Spec);
		++LocalResult.ParsedBays;
	}

	Ship.Conduits.Reset();
	for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("conduits")))
	{
		const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
		const TSharedPtr<FJsonObject>* Junction = nullptr;
		if (!Each.IsValid() || !Each->TryGetObjectField(TEXT("junction"), Junction))
		{
			++LocalResult.InvalidConduitCount;
			continue;
		}
		FSpaceConduitSpec Spec;
		FString FromName;
		FString ToName;
		Each->TryGetStringField(TEXT("from"), FromName);
		Each->TryGetStringField(TEXT("to"), ToName);
		const int32* From = BayByName.Find(FromName);
		const int32* To = BayByName.Find(ToName);
		if (From && To && *From != *To && Point(*Junction, TEXT("point"), Spec.JunctionM) && Point(*Junction, TEXT("stand"), Spec.StandM))
		{
			Spec.From = *From;
			Spec.To = *To;
			Ship.Conduits.Add(Spec);
			++LocalResult.ParsedConduits;
		}
		else
		{
			++LocalResult.InvalidConduitCount;
		}
	}

	Ship.Turrets.Reset();
	for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("turrets")))
	{
		const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
		FSpaceTurretSpec Turret;
		if (Each.IsValid() && Point(Each, TEXT("mount"), Turret.MountM))
		{
			Each->TryGetStringField(TEXT("name"), Turret.Name);
			Point(Each, TEXT("up"), Turret.Up);
			Point(Each, TEXT("forward"), Turret.Forward);
			Each->TryGetStringField(TEXT("gunner_station"), Turret.Post);
			Each->TryGetStringField(TEXT("base_mesh"), Turret.BaseMesh);
			Each->TryGetStringField(TEXT("guns_mesh"), Turret.GunsMesh);
			FString TurretFwdAxis;
			Turret.bXForwardAsset = Turret.BaseMesh.StartsWith(TEXT("/Game/Art/Ships/"))
				|| (Each->TryGetStringField(TEXT("asset_forward"), TurretFwdAxis) && TurretFwdAxis == TEXT("+X"));
			Point(Each, TEXT("pivot_m"), Turret.PivotM);
			Point(Each, TEXT("camera_eye_m"), Turret.CameraEyeM);
			const TArray<TSharedPtr<FJsonValue>>* TurretMuzzleArr = nullptr;
			if (Each->TryGetArrayField(TEXT("muzzles_m"), TurretMuzzleArr))
			{
				for (const TSharedPtr<FJsonValue>& MVal : *TurretMuzzleArr)
				{
					const TArray<TSharedPtr<FJsonValue>>* Coords = nullptr;
					if (MVal.IsValid() && MVal->TryGetArray(Coords) && Coords->Num() >= 3)
					{
						Turret.MuzzlesM.Add(FVector((*Coords)[0]->AsNumber(), (*Coords)[1]->AsNumber(), (*Coords)[2]->AsNumber()));
					}
				}
			}
			const TArray<TSharedPtr<FJsonValue>>* YawLim = nullptr;
			if (Each->TryGetArrayField(TEXT("yaw_limits_deg"), YawLim) && YawLim->Num() >= 2)
			{
				Turret.YawLimitsDeg = FVector2D((*YawLim)[0]->AsNumber(), (*YawLim)[1]->AsNumber());
			}
			const TArray<TSharedPtr<FJsonValue>>* PitchLim = nullptr;
			if (Each->TryGetArrayField(TEXT("pitch_limits_deg"), PitchLim) && PitchLim->Num() >= 2)
			{
				Turret.PitchLimitsDeg = FVector2D((*PitchLim)[0]->AsNumber(), (*PitchLim)[1]->AsNumber());
			}
			double SlewDegPerS = 0.0;
			if (Each->TryGetNumberField(TEXT("slew_deg_per_s"), SlewDegPerS) && SlewDegPerS > 1.0)
			{
				Turret.SlewRateRadPerS = FMath::DegreesToRadians(SlewDegPerS);
			}
			double RecoilVal = 0.0;
			if (Each->TryGetNumberField(TEXT("recoil_m"), RecoilVal) && RecoilVal >= 0.0)
			{
				Turret.RecoilM = RecoilVal;
			}
			Ship.Turrets.Add(Turret);
		}
	}

	// Ensure every declared turret mount has a fitted, repairable ESpaceBay::Turret bay so
	// V7 turrets fire cleanly in combat & free flight (mirroring legacy Halcyon/Citadel).
	if (!Ship.Turrets.IsEmpty())
	{
		int32 ExistingTurretBays = 0;
		for (const FSpaceBaySpec& ExistingBay : Ship.Bays)
		{
			if (ExistingBay.Kind == ESpaceBay::Turret)
			{
				++ExistingTurretBays;
			}
		}
		for (int32 TurretIdx = ExistingTurretBays; TurretIdx < Ship.Turrets.Num(); ++TurretIdx)
		{
			const FSpaceTurretSpec& Turret = Ship.Turrets[TurretIdx];
			FVector StandPos = Ship.StandBySeatM;
			FVector StandFace = FVector::ForwardVector;
			for (const FSpacePostSpec& Post : Ship.Posts)
			{
				if (Post.Name == Turret.Post)
				{
					StandPos = Post.AtM;
					StandFace = Post.Faces.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
					break;
				}
			}
			FSpaceBaySpec TurretBay;
			TurretBay.Kind = ESpaceBay::Turret;
			TurretBay.Name = Turret.Name.IsEmpty()
				? FString::Printf(TEXT("Turret %d"), TurretIdx + 1)
				: Tidy(Turret.Name);
			TurretBay.AtM = Turret.MountM;
			TurretBay.StandM = StandPos;
			TurretBay.PanelM = StandPos + StandFace * 0.55 + FVector(0.0, 0.0, 1.15);
			TurretBay.bOptional = false;
			Ship.Bays.Add(TurretBay);
			++LocalResult.ParsedBays;
		}
	}

	Ship.DeckBays.Reset();
	FShipClassExtra& ShipExtra = ExtrasMap().FindOrAdd(Ship.Id);
	ShipExtra.RecoveryPaths.Reset();
	ShipExtra.bHasRecoveryDoor = false;
	for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("fighter_bays")))
	{
		const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
		FSpaceDeckBay DeckBay;
		if (Each.IsValid() && Point(Each, TEXT("point"), DeckBay.AtM))
		{
			Point(Each, TEXT("nose"), DeckBay.Nose);
			for (const TSharedPtr<FJsonValue>& Step : List(Each, TEXT("launch_path")))
			{
				const TArray<TSharedPtr<FJsonValue>>* Triple = nullptr;
				if (Step.IsValid() && Step->TryGetArray(Triple) && Triple->Num() >= 3)
				{
					DeckBay.PathM.Add(FVector((*Triple)[0]->AsNumber(), (*Triple)[1]->AsNumber(), (*Triple)[2]->AsNumber()));
				}
			}
			TArray<FVector> RecPath;
			for (const TSharedPtr<FJsonValue>& Step : List(Each, TEXT("recovery_path")))
			{
				const TArray<TSharedPtr<FJsonValue>>* Triple = nullptr;
				if (Step.IsValid() && Step->TryGetArray(Triple) && Triple->Num() >= 3)
				{
					RecPath.Add(FVector((*Triple)[0]->AsNumber(), (*Triple)[1]->AsNumber(), (*Triple)[2]->AsNumber()));
				}
			}
			Ship.DeckBays.Add(DeckBay);
			ShipExtra.RecoveryPaths.Add(MoveTemp(RecPath));
		}
	}
	const TSharedPtr<FJsonObject>* Door = nullptr;
	if (Root->TryGetObjectField(TEXT("deck_opening"), Door))
	{
		Point(*Door, TEXT("centre"), Ship.DeckDoorM);
		Point(*Door, TEXT("normal"), Ship.DeckDoorOut);
		Ship.RecoveryDoorM = Ship.DeckDoorM;
		Ship.RecoveryDoorOut = Ship.DeckDoorOut;
	}
	for (const TSharedPtr<FJsonValue>& OpeningVal : List(Root, TEXT("deck_openings")))
	{
		const TSharedPtr<FJsonObject> OpeningObj = OpeningVal.IsValid() ? OpeningVal->AsObject() : nullptr;
		if (!OpeningObj.IsValid())
		{
			continue;
		}
		FVector OpenCentre = FVector::ZeroVector;
		FVector OpenNormal = FVector::ForwardVector;
		const bool bGotCentre = Point(OpeningObj, TEXT("centre"), OpenCentre) || Point(OpeningObj, TEXT("at"), OpenCentre);
		const bool bGotNormal = Point(OpeningObj, TEXT("normal"), OpenNormal) || Point(OpeningObj, TEXT("out"), OpenNormal);
		if (!bGotCentre || !bGotNormal)
		{
			continue;
		}
		FString UseField;
		FString NameField;
		OpeningObj->TryGetStringField(TEXT("use"), UseField);
		OpeningObj->TryGetStringField(TEXT("name"), NameField);
		if (UseField == TEXT("recovery") || NameField == TEXT("stern"))
		{
			ShipExtra.bHasRecoveryDoor = true;
			ShipExtra.RecoveryDoorM = OpenCentre;
			ShipExtra.RecoveryDoorOut = OpenNormal.GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector);
			Ship.RecoveryDoorM = ShipExtra.RecoveryDoorM;
			Ship.RecoveryDoorOut = ShipExtra.RecoveryDoorOut;
		}
		else if (UseField == TEXT("launch") || NameField == TEXT("bow") || Ship.DeckDoorM.IsZero())
		{
			Ship.DeckDoorM = OpenCentre;
			Ship.DeckDoorOut = OpenNormal.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			if (!ShipExtra.bHasRecoveryDoor)
			{
				Ship.RecoveryDoorM = Ship.DeckDoorM;
				Ship.RecoveryDoorOut = Ship.DeckDoorOut;
			}
		}
	}

	Ship.WalkNodes.Reset();
	Ship.WalkEdges.Reset();
	const TSharedPtr<FJsonObject>* Graph = nullptr;
	if (Root->TryGetObjectField(TEXT("walk_graph"), Graph))
	{
		for (const TSharedPtr<FJsonValue>& Node : List(*Graph, TEXT("nodes")))
		{
			FVector At;
			if (Node.IsValid() && Point(Node->AsObject(), TEXT("at"), At))
			{
				Ship.WalkNodes.Add(At);
			}
		}
		for (const TSharedPtr<FJsonValue>& Edge : List(*Graph, TEXT("edges")))
		{
			const TArray<TSharedPtr<FJsonValue>>* Pair = nullptr;
			if (Edge.IsValid() && Edge->TryGetArray(Pair) && Pair->Num() >= 2)
			{
				Ship.WalkEdges.Add(FIntPoint(static_cast<int32>((*Pair)[0]->AsNumber()), static_cast<int32>((*Pair)[1]->AsNumber())));
			}
		}
	}

	// A plain outline from her bounds, for the plan: a nose, her full beam amidships, a square stern.
	const TSharedPtr<FJsonObject>* Bounds = nullptr;
	FBox Reach;
	if (Ship.Id == TEXT("wyvern_v7"))
	{
		// Traced from her own skin: the blunt nose, the shoulders, the swept wing and its fin, the engine pods aft.
		Ship.Outline = {FVector2D(10.62, 0.0), FVector2D(10.6, .52), FVector2D(10.44, .9), FVector2D(10.18, 1.3), FVector2D(9.27, 1.68), FVector2D(7.97, 1.95), FVector2D(5.0, 2.5), FVector2D(3.6, 2.75),
			FVector2D(3.4, 3.75), FVector2D(2.7, 3.95), FVector2D(2.6, 5.05), FVector2D(1.5, 5.4), FVector2D(-3.0, 10.2), FVector2D(-4.5, 11.0), FVector2D(-7.6, 11.0), FVector2D(-7.1, 8.6), FVector2D(-6.1, 5.2),
			FVector2D(-8.0, 5.75), FVector2D(-10.2, 6.0), FVector2D(-10.3, 5.4), FVector2D(-9.6, 3.3), FVector2D(-7.8, 3.1), FVector2D(-7.4, 1.2), FVector2D(-7.4, 0.0)};
		if (wyvern2::Chosen())
		{
			// Traced from the second hull: one body from the blunt nose to the ramp, engines in its shoulders, tips swept aft.
			Ship.Outline = {FVector2D(10.57, 0.0), FVector2D(10.55, .95), FVector2D(10.3, 1.17), FVector2D(9.0, 1.6), FVector2D(7.5, 1.92), FVector2D(6.0, 2.3), FVector2D(5.0, 2.7), FVector2D(4.4, 3.02),
				FVector2D(4.75, 3.3), FVector2D(4.4, 4.4), FVector2D(4.1, 4.9), FVector2D(2.0, 5.4), FVector2D(0.9, 6.0), FVector2D(-3.6, 9.9), FVector2D(-4.4, 10.42), FVector2D(-6.0, 10.87), FVector2D(-8.3, 10.98),
				FVector2D(-7.6, 9.9), FVector2D(-6.65, 6.5), FVector2D(-6.75, 5.75), FVector2D(-8.6, 5.95), FVector2D(-8.9, 4.85), FVector2D(-9.65, 4.7), FVector2D(-9.65, 3.35), FVector2D(-7.0, 3.05), FVector2D(-6.95, 0.0)};
		}
	}
	if (Ship.Outline.IsEmpty() && Root->TryGetObjectField(TEXT("bounds"), Bounds) && Box(*Bounds, Reach))
	{
		const double Long = Reach.Max.X - Reach.Min.X;
		const double Beam = Reach.Max.Y;
		Ship.Outline = {FVector2D(Reach.Max.X, 0.0), FVector2D(Reach.Max.X - Long * 0.28, Beam * 0.3), FVector2D(Reach.Max.X - Long * 0.5, Beam * 0.45), FVector2D(Reach.Max.X - Long * 0.62, Beam),
			FVector2D(Reach.Min.X + Long * 0.18, Beam), FVector2D(Reach.Min.X + Long * 0.12, Beam * 0.5), FVector2D(Reach.Min.X, Beam * 0.45), FVector2D(Reach.Min.X, 0.0)};
	}

	const TSharedPtr<FJsonObject>* TurretModel = nullptr;
	if (Root->TryGetObjectField(TEXT("turret_model"), TurretModel))
	{
		FVector PivotM;
		if (Point(*TurretModel, TEXT("pitch_pivot"), PivotM))
		{
			Ship.TurretPivotM = PivotM;
		}
		const TArray<TSharedPtr<FJsonValue>>* MuzzleArr = nullptr;
		if ((*TurretModel)->TryGetArrayField(TEXT("muzzles"), MuzzleArr) && MuzzleArr->Num() > 0)
		{
			Ship.TurretMuzzlesM.Reset();
			for (const TSharedPtr<FJsonValue>& Entry : *MuzzleArr)
			{
				const TArray<TSharedPtr<FJsonValue>>* Coords = nullptr;
				if (Entry.IsValid() && Entry->TryGetArray(Coords) && Coords->Num() >= 3)
				{
					Ship.TurretMuzzlesM.Add(FVector((*Coords)[0]->AsNumber(), (*Coords)[1]->AsNumber(), (*Coords)[2]->AsNumber()));
				}
			}
		}
	}

	ReadParts(Ship, Root, EffTitle);

	// Audit flags for V6 parity diagnostics.
	const TSharedPtr<FJsonObject>* ClearcoatAudit = nullptr;
	if (Root->TryGetObjectField(TEXT("clearcoat_audit"), ClearcoatAudit) && ClearcoatAudit && (*ClearcoatAudit).IsValid())
	{
		bool bZeroPass = false;
		(*ClearcoatAudit)->TryGetBoolField(TEXT("zero_clearcoat_pass"), bZeroPass);
		LocalResult.bZeroClearcoatPass = bZeroPass && List(*ClearcoatAudit, TEXT("clearcoat_violations")).IsEmpty();
	}
	const TSharedPtr<FJsonObject>* SightAudit = nullptr;
	if (Root->TryGetObjectField(TEXT("sightline_audit"), SightAudit) && SightAudit && (*SightAudit).IsValid())
	{
		bool bPass100 = false;
		(*SightAudit)->TryGetBoolField(TEXT("pass_100pct_clear"), bPass100);
		LocalResult.bSightlineClearPass = bPass100;
	}
	else if ((Root->TryGetObjectField(TEXT("cockpit_sightline_audit"), SightAudit) || Root->TryGetObjectField(TEXT("bridge_sightline_audit"), SightAudit))
		&& SightAudit && (*SightAudit).IsValid())
	{
		bool bCenterClear = false;
		(*SightAudit)->TryGetBoolField(TEXT("center_cone_clear"), bCenterClear);
		LocalResult.bSightlineClearPass = bCenterClear;
	}

	LocalResult.bSuccess = true;
	LocalResult.ParsedRooms = Ship.Compartments.Num();
	LocalResult.ParsedDecks = Ship.Decks.Num();
	LocalResult.ParsedElevators = Ship.ShipElevators.Num();
	LocalResult.bWalkableInterior = Ship.bWalkIn && Ship.Compartments.Num() > 0;
	if (OutResult)
	{
		*OutResult = LocalResult;
	}
	return true;
}

bool SpaceShips::ParseSpecFromFile(const FString& FilePath, FSpaceShipClass& OutShip, const FString& Title, FSpaceShipParseResult* OutResult)
{
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *FilePath)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)
		|| !Root.IsValid())
	{
		if (OutResult)
		{
			*OutResult = FSpaceShipParseResult();
			OutResult->ReportPath = FilePath;
		}
		return false;
	}
	const bool bOk = ParseSpec(Root, OutShip, Title, OutResult);
	if (OutResult)
	{
		OutResult->ReportPath = FilePath;
	}
	return bOk;
}

const TArray<FSpaceShipClass>& SpaceShips::Classes()
{
	return List();
}

const FSpaceShipClass& SpaceShips::Class(const FString& Id)
{
	for (const FSpaceShipClass& Each : List())
	{
		if (Each.Id == Id)
		{
			return Each;
		}
	}
	return List()[0];
}

bool SpaceShips::Has(const FString& Id)
{
	for (const FSpaceShipClass& Each : List())
	{
		if (Each.Id == Id)
		{
			return true;
		}
	}
	return false;
}

namespace SpaceShips
{
	int32 InteriorLampCount(const FString& ClassId)
	{
		if (const FShipClassExtra* Extra = ExtrasMap().Find(ClassId))
		{
			return Extra->Lamps.Num();
		}
		return Class(ClassId).LampsM.Num();
	}

	bool InteriorLamp(const FString& ClassId, const int32 Index, FVector& OutPosM, float& OutRadiusCm, float& OutLumens,
		float& OutSourceRadiusCm, bool& bOutCockpit, bool& bOutHangar, bool& bOutFlood, FLinearColor& OutColor)
	{
		if (const FShipClassExtra* Extra = ExtrasMap().Find(ClassId))
		{
			if (Extra->Lamps.IsValidIndex(Index))
			{
				const FLampMeta& Meta = Extra->Lamps[Index];
				OutPosM = Meta.PosM;
				OutRadiusCm = Meta.RadiusM * 100.f;
				OutLumens = Meta.Lumens;
				OutSourceRadiusCm = Meta.SourceRadiusCm;
				bOutCockpit = Meta.bCockpit;
				bOutHangar = Meta.bHangar;
				bOutFlood = Meta.bFlood;
				OutColor = Meta.Color;
				return true;
			}
		}
		const FSpaceShipClass& ShipClass = Class(ClassId);
		if (!ShipClass.LampsM.IsValidIndex(Index))
		{
			return false;
		}
		OutPosM = ShipClass.LampsM[Index];
		OutRadiusCm = 1150.f;
		OutLumens = 190000.f;
		OutSourceRadiusCm = 16.f;
		bOutCockpit = false;
		bOutHangar = false;
		bOutFlood = false;
		OutColor = FLinearColor(1.f, 0.93f, 0.82f);
		return true;
	}

	bool RecoveryDoor(const FString& ClassId, FVector& OutDoorM, FVector& OutDoorOut)
	{
		if (const FShipClassExtra* Extra = ExtrasMap().Find(ClassId); Extra && Extra->bHasRecoveryDoor)
		{
			OutDoorM = Extra->RecoveryDoorM;
			OutDoorOut = Extra->RecoveryDoorOut;
			return true;
		}
		const FSpaceShipClass& ShipClass = Class(ClassId);
		OutDoorM = ShipClass.DeckDoorM;
		OutDoorOut = ShipClass.DeckDoorOut;
		return !ShipClass.DeckDoorM.IsZero();
	}

	bool RecoveryPath(const FString& ClassId, const int32 BayIndex, TArray<FVector>& OutPathM)
	{
		if (const FShipClassExtra* Extra = ExtrasMap().Find(ClassId); Extra && Extra->RecoveryPaths.IsValidIndex(BayIndex) && !Extra->RecoveryPaths[BayIndex].IsEmpty())
		{
			OutPathM = Extra->RecoveryPaths[BayIndex];
			return true;
		}
		return false;
	}
}

void SpaceShips::LoadBuilt()
{
	static bool bDone = false;
	if (bDone)
	{
		return;
	}
	bDone = true;
	FSpaceShipClass Fighter;
	if (Shrike(Fighter))
	{
		Register(Fighter);
	}
	FSpaceShipClass Corvette;
	if (Halcyon(Corvette))
	{
		Register(Corvette);
	}
	FSpaceShipClass Carrier;
	if (Bastion(Carrier))
	{
		Register(Carrier);
	}
	FSpaceShipClass Capital;
	if (Citadel(Capital))
	{
		Register(Capital);
	}

	// Register all 6 V6 Star-Citizen Polaris-grade hero ships across all 3 manufacturers.
	FSpaceShipClass V6Ship;
	if (LoadV6HeroClass(V6Ship, TEXT("wyvern_v6"), TEXT("Wyvern V6"), TEXT("Tessel Yards"), TEXT("courier"),
		TEXT("Polaris-grade twin-boom lifting-body courier: walkable airlock, cargo hold, hab/systems deck and unobstructed 2-seat cockpit."),
		1, 54000, 120.0, 115.0, 18000.0, 3, 1.05, 1.05, FVector(1.9, 1.15, 0.85), true, TEXT("Wyvern")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("shrike_v6"), TEXT("Shrike V6"), TEXT("Varda Aerospace"), TEXT("fighter"),
		TEXT("Have-Glass stealth interceptor: single-seat cockpit entered by ladder, exterior hatch S1 component service, 4 forward cannons."),
		1, 72000, 80.0, 90.0, 2000.0, 0, 1.4, 1.55, FVector(2.9, 1.75, 1.3), false, TEXT("Shrike")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("halcyon_v6"), TEXT("Halcyon V6"), TEXT("Tessel Yards"), TEXT("corvette"),
		TEXT("Heavy 2-deck corvette: rover hold, 2-story engine cathedral, 6 crew berths, multi-deck lift and panoramic 5-seat cockpit."),
		2, 420000, 380.0, 290.0, 96000.0, 6, 0.82, 0.58, FVector(0.95, 0.6, 0.5), true, TEXT("Halcyon")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("bastion_v6"), TEXT("Bastion V6"), TEXT("Tessel Yards"), TEXT("carrier"),
		TEXT("5-deck capital carrier: through-deck 8-fighter hangar, reactor cathedral, starboard conning tower bridge and 12 heavy turrets."),
		3, 2800000, 1800.0, 1400.0, 480000.0, 22, 0.52, 0.28, FVector(0.35, 0.25, 0.22), true, TEXT("Bastion")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("kestrel_v6"), TEXT("Kestrel V6"), TEXT("Varda Aerospace"), TEXT("gunship"),
		TEXT("Asymmetric twin-boom stealth recon and strike gunship: walkable ops cabin, aft drive bay and tandem cockpit."),
		2, 210000, 220.0, 190.0, 24000.0, 2, 1.15, 1.1, FVector(1.7, 1.05, 0.8), true, TEXT("Kestrel")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("sovereign_v6"), TEXT("Sovereign V6"), TEXT("Aurelian Works"), TEXT("frigate"),
		TEXT("Asymmetric 2-deck deep-space exploration and salvage frigate: reactor cathedral, officers' mess, ready room and starboard panoramic bridge."),
		2, 580000, 480.0, 360.0, 140000.0, 5, 0.78, 0.5, FVector(0.85, 0.55, 0.45), true, TEXT("Sovereign")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("nightjar_v6"), TEXT("Nightjar V6"), TEXT("Varda Aerospace"), TEXT("corvette"),
		TEXT("Swept Have-Glass stealth spec-ops corvette: covert ventral drop ramp, tactical briefing bay and unobstructed 3-seat stealth flight deck."),
		2, 340000, 280.0, 240.0, 42000.0, 4, 1.08, 0.92, FVector(1.45, 0.95, 0.72), true, TEXT("Nightjar")))
	{
		Register(V6Ship);
	}
	if (LoadV6HeroClass(V6Ship, TEXT("foundry_v6"), TEXT("Foundry V6"), TEXT("Aurelian Works"), TEXT("miner"),
		TEXT("Deep-space heavy mining and ore-refinery ship: twin mining mandibles, 4 ventral ore hoppers, 2 decks, multi-deck lift and panoramic bridge."),
		3, 760000, 720.0, 420.0, 320000.0, 6, 0.62, 0.38, FVector(0.65, 0.42, 0.36), true, TEXT("Foundry")))
	{
		Register(V6Ship);
	}

	// Register all 8 bespoke V7 ship-specific hero classes across all 3 manufacturers.
	FSpaceShipClass V7Ship;
	if (LoadV6HeroClass(V7Ship, TEXT("wyvern_v7"), TEXT("Wyvern"), TEXT("Tessel Yards"), TEXT("courier"),
		TEXT("A courier with her engines set in her shoulders and room to live in: an airlock, a hold, a bunk and a galley behind a cockpit for two. Quick for her size and easy to keep running."),
		1, 56000, 120.0, 115.0, 18000.0, 3, 1.05, 1.05, FVector(1.9, 1.15, 0.85), true, TEXT("Wyvern")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("shrike_v7"), TEXT("Shrike"), TEXT("Varda Aerospace"), TEXT("fighter"),
		TEXT("A single-seat interceptor, hard to see and harder to follow. Four cannons in the nose, a clear canopy all round, and next to nothing for cargo."),
		1, 74000, 80.0, 90.0, 2000.0, 0, 1.4, 1.55, FVector(2.9, 1.75, 1.3), false, TEXT("Shrike")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("halcyon_v7"), TEXT("Halcyon"), TEXT("Tessel Yards"), TEXT("corvette"),
		TEXT("A two-deck corvette for a crew of six. She carries a rover in her hold, an engine hall two decks high and a lift between them."),
		2, 430000, 380.0, 290.0, 96000.0, 6, 0.82, 0.58, FVector(0.95, 0.6, 0.5), true, TEXT("Halcyon")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("bastion_v7"), TEXT("Bastion"), TEXT("Concord Naval Yards"), TEXT("carrier"),
		TEXT("A fleet carrier of five decks. Eight fighters launch straight through her hangar, and twelve heavy turrets keep others away from it."),
		3, 2850000, 1800.0, 1400.0, 480000.0, 22, 0.52, 0.28, FVector(0.35, 0.25, 0.22), true, TEXT("Bastion")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("kestrel_v7"), TEXT("Kestrel"), TEXT("Varda Aerospace"), TEXT("gunship"),
		TEXT("A gunship built for scouting and quick strikes. Two sit one behind the other up front, with a small working cabin and the drives behind them."),
		2, 215000, 220.0, 190.0, 24000.0, 2, 1.15, 1.1, FVector(1.7, 1.05, 0.8), true, TEXT("Kestrel")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("sovereign_v7"), TEXT("Sovereign"), TEXT("Aurelian Works"), TEXT("frigate"),
		TEXT("A frigate for long voyages and salvage far from any port, with a mess for her officers and a wide bridge."),
		2, 595000, 480.0, 360.0, 140000.0, 5, 0.78, 0.5, FVector(0.85, 0.55, 0.45), true, TEXT("Sovereign")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("nightjar_v7"), TEXT("Nightjar"), TEXT("Varda Aerospace"), TEXT("corvette"),
		TEXT("A quiet corvette for landings nobody should hear about: a ramp under her belly, a briefing room and a flight deck for three."),
		2, 350000, 280.0, 240.0, 42000.0, 4, 1.08, 0.92, FVector(1.45, 0.95, 0.72), true, TEXT("Nightjar")))
	{
		Register(V7Ship);
	}
	if (LoadV6HeroClass(V7Ship, TEXT("foundry_v7"), TEXT("Foundry"), TEXT("Aurelian Works"), TEXT("miner"),
		TEXT("A mining ship that crushes and refines what she digs. Two cutting arms in front, four ore hoppers below, and a bridge hung out over the work."),
		3, 780000, 720.0, 420.0, 320000.0, 6, 0.62, 0.38, FVector(0.65, 0.42, 0.36), true, TEXT("Foundry")))
	{
		Register(V7Ship);
	}
}

TArray<FVector> FSpaceShipClass::Walk(const FVector& From, const FVector& To) const
{
	TArray<FVector> Out;
	if (WalkNodes.Num() < 2)
	{
		Out.Add(To);
		return Out;
	}
	const auto Nearest = [this](const FVector& At)
	{
		int32 Best = 0;
		for (int32 Index = 1; Index < WalkNodes.Num(); ++Index)
		{
			Best = FVector::DistSquared(WalkNodes[Index], At) < FVector::DistSquared(WalkNodes[Best], At) ? Index : Best;
		}
		return Best;
	};
	const int32 Start = Nearest(From);
	const int32 End = Nearest(To);
	// The shortest way through the joined points (there are few of them: every one is looked at).
	TArray<double> Far;
	TArray<int32> Came;
	TArray<bool> Done;
	Far.Init(1.0e18, WalkNodes.Num());
	Came.Init(-1, WalkNodes.Num());
	Done.Init(false, WalkNodes.Num());
	Far[Start] = 0.0;
	for (int32 Round = 0; Round < WalkNodes.Num(); ++Round)
	{
		int32 Next = -1;
		for (int32 Index = 0; Index < WalkNodes.Num(); ++Index)
		{
			if (!Done[Index] && (Next < 0 || Far[Index] < Far[Next]))
			{
				Next = Index;
			}
		}
		if (Next < 0 || Far[Next] > 1.0e17 || Next == End)
		{
			break;
		}
		Done[Next] = true;
		for (const FIntPoint& Edge : WalkEdges)
		{
			const int32 Other = Edge.X == Next ? Edge.Y : Edge.Y == Next ? Edge.X : -1;
			if (WalkNodes.IsValidIndex(Other) && !Done[Other])
			{
				const double Through = Far[Next] + FVector::Dist(WalkNodes[Next], WalkNodes[Other]);
				if (Through < Far[Other])
				{
					Far[Other] = Through;
					Came[Other] = Next;
				}
			}
		}
	}
	TArray<FVector> Back;
	for (int32 At = End; At >= 0 && Back.Num() <= WalkNodes.Num(); At = Came[At])
	{
		Back.Add(WalkNodes[At]);
		if (At == Start)
		{
			break;
		}
	}
	for (int32 Index = Back.Num() - 1; Index >= 0; --Index)
	{
		Out.Add(Back[Index]);
	}
	// (No need to go to the first point and back if the next one is nearer the way.)
	if (Out.Num() >= 2 && FVector::Dist(From, Out[1]) < FVector::Dist(Out[0], Out[1]))
	{
		Out.RemoveAt(0);
	}
	Out.Add(To);
	return Out;
}

void SpaceShips::Register(const FSpaceShipClass& Class)
{
	for (FSpaceShipClass& Each : List())
	{
		if (Each.Id == Class.Id)
		{
			Each = Class;
			return;
		}
	}
	List().Add(Class);
}

double FSpaceBay::Working() const
{
	if (Item < 0 || !bOn || IsFailed())
	{
		return 0.0;
	}
	return SpaceItems::Type(Item).Power * HealthFactor(Health) * Fed * (Heat >= 1.f ? 0.6 : 1.0);
}

// --- fitting out ------------------------------------------------------------------------------

void FSpaceShipSystems::Fit(const FSpaceShipClass& InClass)
{
	Class = InClass.Id;
	ClassSize = InClass.Size;
	BayList.Reset();
	for (const FSpaceBaySpec& Spec : InClass.Bays)
	{
		FSpaceBay& Bay = BayList.AddDefaulted_GetRef();
		Bay.Kind = Spec.Kind;
		Bay.Name = Spec.Name;
		Bay.AtM = Spec.AtM;
		Bay.StandM = Spec.StandM;
		Bay.PanelM = Spec.PanelM;
		if (!Spec.bOptional)
		{
			const TArray<int32> Choices = SpaceItems::ForBay(Spec.Kind, InClass.Size);
			Bay.Item = Choices.IsEmpty() ? -1 : Choices[0];
		}
	}
	LayConduits(InClass);
	Tick(0.0, FLoad());
}

void FSpaceShipSystems::LayConduits(const FSpaceShipClass& InClass)
{
	ConduitList.Reset();
	const auto Run = [this, &InClass](const FSpaceConduit::EKind Kind, const int32 From, const int32 To, const TCHAR* Word)
	{
		if (From < 0 || To < 0 || From == To)
		{
			return;
		}
		FSpaceConduit& Line = ConduitList.AddDefaulted_GetRef();
		Line.Kind = Kind;
		Line.From = From;
		Line.To = To;
		Line.Name = FString::Printf(TEXT("%s to %s"), Word, *BayList[To].Name.ToLower());
		// Where its junction box is: as the class's plans say, or else overhead between the
		// two places someone stands to work on its ends.
		Line.StandM = (BayList[From].StandM + BayList[To].StandM) * 0.5;
		Line.JunctionM = Line.StandM + FVector(0.0, 0.0, 2.3);
		for (const FSpaceConduitSpec& Spec : InClass.Conduits)
		{
			if ((Spec.From == From && Spec.To == To) || (Spec.From == To && Spec.To == From))
			{
				Line.StandM = Spec.StandM;
				Line.JunctionM = Spec.JunctionM;
			}
		}
	};
	const int32 Plant = BayOf(ESpaceBay::PowerPlant);
	const int32 Cooler = BayOf(ESpaceBay::Cooler);
	const int32 Computer = BayOf(ESpaceBay::Avionics);
	const int32 Tank = BayOf(ESpaceBay::FuelTank);
	for (int32 Index = 0; Index < BayList.Num(); ++Index)
	{
		if (Kinds[static_cast<int32>(BayList[Index].Kind)].Draw > 0.0)
		{
			Run(FSpaceConduit::EKind::Power, Plant, Index, TEXT("Power"));
		}
	}
	Run(FSpaceConduit::EKind::Coolant, Cooler, Plant, TEXT("Coolant"));
	Run(FSpaceConduit::EKind::Coolant, Cooler, BayOf(ESpaceBay::Capacitor), TEXT("Coolant"));
	Run(FSpaceConduit::EKind::Coolant, Cooler, BayOf(ESpaceBay::JumpDrive), TEXT("Coolant"));
	for (int32 Which = 0; BayOf(ESpaceBay::Engine, Which) >= 0; ++Which)
	{
		Run(FSpaceConduit::EKind::Data, Computer, BayOf(ESpaceBay::Engine, Which), TEXT("Control line"));
	}
	Run(FSpaceConduit::EKind::Fuel, Tank, BayOf(ESpaceBay::JumpDrive), TEXT("Fuel line"));
}

// --- running ----------------------------------------------------------------------------------

void FSpaceShipSystems::Tick(const double DeltaSeconds, const FLoad& Load)
{
	// What the plant gives, and what everything wants.
	Output = 0.0;
	Demand = 0.0;
	int32 Guns = 0;
	for (const FSpaceBay& Bay : BayList)
	{
		Guns += Bay.Kind == ESpaceBay::Gun ? 1 : 0;
	}
	const double GunTurn = Guns > 2 ? 2.0 / Guns : 1.0;
	for (FSpaceBay& Bay : BayList)
	{
		if (!Bay.IsFitted())
		{
			continue;
		}
		const FSpaceItemType& Item = SpaceItems::Type(Bay.Item);
		if (Bay.Kind == ESpaceBay::PowerPlant)
		{
			Output += Bay.bOn ? PlantOutput * Item.Power * HealthFactor(Bay.Health) * (Bay.Heat >= 1.f ? 0.6 : 1.0) : 0.0;
		}
		else if (Bay.bOn && !Bay.IsFailed())
		{
			// (A better component asks a little more. Guns take turns: four of them ask no more than a pair.)
			Demand += (Bay.Kind == ESpaceBay::Gun ? GunTurn : 1.0) * Kinds[static_cast<int32>(Bay.Kind)].Draw * (0.7 + 0.3 * Item.Power);
		}
	}
	Share = Output <= 1.0e-6 ? 0.0 : (Demand <= 1.0e-6 ? 1.0 : FMath::Clamp(Output / Demand, 0.0, 1.0));
	for (FSpaceBay& Bay : BayList)
	{
		Bay.Fed = Kinds[static_cast<int32>(Bay.Kind)].Draw > 0.0 ? static_cast<float>(Share) : 1.f;
	}
	// A broken run delivers nothing: no power, and the far end is on its own.
	for (const FSpaceConduit& Line : ConduitList)
	{
		if (Line.Kind == FSpaceConduit::EKind::Power && Line.IsBroken() && BayList.IsValidIndex(Line.To))
		{
			BayList[Line.To].Fed = 0.f;
		}
		else if ((Line.Kind == FSpaceConduit::EKind::Data || Line.Kind == FSpaceConduit::EKind::Fuel) && Line.IsBroken() && BayList.IsValidIndex(Line.To))
		{
			// An engine with no word from the computer runs at a crawl; a drive with no fuel not at all.
			BayList[Line.To].Fed *= Line.Kind == FSpaceConduit::EKind::Data ? 0.35f : 0.f;
		}
	}
	if (DeltaSeconds <= 0.0)
	{
		return;
	}

	// Heat: the plant makes it with the work it does, the capacitor when the guns fire, the
	// drive as it charges; the cooler carries it off down its lines.
	const double Cooling = Rating(ESpaceBay::Cooler);
	const auto CooledBy = [this, Cooling](const int32 Index)
	{
		for (const FSpaceConduit& Line : ConduitList)
		{
			if (Line.Kind == FSpaceConduit::EKind::Coolant && Line.To == Index)
			{
				return Line.IsBroken() ? 0.0 : Cooling;
			}
		}
		return Cooling;
	};
	for (int32 Index = 0; Index < BayList.Num(); ++Index)
	{
		FSpaceBay& Bay = BayList[Index];
		double Makes = 0.0;
		if (Bay.Kind == ESpaceBay::PowerPlant)
		{
			Makes = Load.bFlying ? 0.012 + 0.012 * Load.Thrust + (Load.bFiring ? 0.006 : 0.0) : 0.002;
		}
		else if (Bay.Kind == ESpaceBay::Capacitor)
		{
			Makes = Load.bFiring ? 0.03 : 0.0;
		}
		else if (Bay.Kind == ESpaceBay::JumpDrive)
		{
			Makes = Load.bCharging ? 0.03 : 0.0;
		}
		Bay.Heat = static_cast<float>(FMath::Clamp(Bay.Heat + DeltaSeconds * (Makes - (0.012 + 0.06 * CooledBy(Index)) * Bay.Heat), 0.0, 1.0));
		// Run past its limit, a machine cooks.
		if (Bay.Heat >= 1.f && Bay.IsFitted())
		{
			const bool bWasSound = Bay.Health > 0.5f;
			Bay.Health = FMath::Max(Bay.Health - static_cast<float>(DeltaSeconds * 0.012), 0.f);
			if (bWasSound && Bay.Health <= 0.5f)
			{
				Tell(Bay.Name.ToUpper() + TEXT(" OVERHEATING"));
			}
		}
	}

	if (!Load.bFlying)
	{
		return;
	}
	// Wear: everything that runs wears, the harder it works the faster.
	for (FSpaceBay& Bay : BayList)
	{
		if (!Bay.IsFitted() || !Bay.bOn)
		{
			continue;
		}
		double Work = 0.6;
		switch (Bay.Kind)
		{
		case ESpaceBay::Engine: Work = 0.35 + Load.Thrust; break;
		case ESpaceBay::Capacitor:
		case ESpaceBay::Gun: Work = Load.bFiring ? 2.0 : 0.3; break;
		case ESpaceBay::Shield: Work = Load.bShielding ? 2.0 : 0.5; break;
		case ESpaceBay::JumpDrive: Work = Load.bCharging ? 3.0 : 0.2; break;
		default: break;
		}
		const double Rate = Kinds[static_cast<int32>(Bay.Kind)].WearRate * Work / (WearOutSeconds * FMath::Max(SpaceItems::Type(Bay.Item).Power, 0.5));
		Bay.Wear = static_cast<float>(FMath::Min(Bay.Wear + DeltaSeconds * Rate, 1.0));
	}
	// And now and then something gives out. A new ship almost never; a worn one often.
	FaultClock += DeltaSeconds;
	while (FaultClock >= FaultEvery)
	{
		FaultClock -= FaultEvery;
		for (FSpaceBay& Bay : BayList)
		{
			if (!Bay.IsFitted() || Bay.IsFailed())
			{
				continue;
			}
			const double Chance = FaultEvery * (2.0e-6 + 2.5e-4 * Bay.Wear * Bay.Wear) * (Bay.Heat > 0.9f ? 6.0 : 1.0);
			if (Roll() < Chance)
			{
				Bay.Health = FMath::Max(Bay.Health - static_cast<float>(0.12 + 0.3 * Roll()), 0.f);
				Tell(Bay.Name.ToUpper() + (Bay.IsFailed() ? TEXT(" HAS FAILED") : TEXT(" FAULT")));
			}
		}
		for (FSpaceConduit& Line : ConduitList)
		{
			const double Worn = BayList.IsValidIndex(Line.To) ? BayList[Line.To].Wear : 0.f;
			if (Line.Health > 0.f && Roll() < FaultEvery * (1.0e-6 + 1.2e-4 * Worn * Worn))
			{
				const bool bWasWhole = !Line.IsBroken();
				Line.Health = FMath::Max(Line.Health - static_cast<float>(0.3 + 0.5 * Roll()), 0.f);
				Tell(Line.Name.ToUpper() + (Line.IsBroken() && bWasWhole ? TEXT(" HAS PARTED") : TEXT(" LEAKING")));
			}
		}
	}
}

double FSpaceShipSystems::Rating(const ESpaceBay Kind) const
{
	double Total = 0.0;
	int32 Count = 0;
	for (const FSpaceBay& Bay : BayList)
	{
		if (Bay.Kind == Kind)
		{
			Total += Bay.Working();
			++Count;
		}
	}
	return Count > 0 ? Total / Count : 0.0;
}

double FSpaceShipSystems::RatingOf(const int32 Bay) const
{
	return BayList.IsValidIndex(Bay) ? BayList[Bay].Working() : 0.0;
}

bool FSpaceShipSystems::Has(const ESpaceBay Kind) const
{
	return BayList.ContainsByPredicate([Kind](const FSpaceBay& Bay) { return Bay.Kind == Kind && Bay.IsFitted(); });
}

int32 FSpaceShipSystems::BayOf(const ESpaceBay Kind, int32 Which) const
{
	for (int32 Index = 0; Index < BayList.Num(); ++Index)
	{
		if (BayList[Index].Kind == Kind && Which-- == 0)
		{
			return Index;
		}
	}
	return -1;
}

void FSpaceShipSystems::SetBayGroupOnline(const ESpaceBay Kind, const bool bOnline)
{
	for (FSpaceBay& Bay : BayList)
	{
		if (Bay.Kind == Kind)
		{
			Bay.bOn = bOnline;
		}
	}
	Tick(0.0, FLoad());
}

bool FSpaceShipSystems::IsBayGroupOnline(const ESpaceBay Kind) const
{
	bool bHasAny = false;
	for (const FSpaceBay& Bay : BayList)
	{
		if (Bay.Kind == Kind && Bay.IsFitted())
		{
			bHasAny = true;
			if (Bay.bOn)
			{
				return true;
			}
		}
	}
	return !bHasAny;
}

float FSpaceShipSystems::MaxCoreHeat() const
{
	float Peak = 0.f;
	for (const FSpaceBay& Bay : BayList)
	{
		if (Bay.IsFitted())
		{
			Peak = FMath::Max(Peak, Bay.Heat);
		}
	}
	return Peak;
}

void FSpaceShipSystems::VentHeat(const float CoolingShare)
{
	const float Drop = FMath::Clamp(CoolingShare, 0.f, 1.f);
	for (FSpaceBay& Bay : BayList)
	{
		if (Bay.IsFitted())
		{
			Bay.Heat = FMath::Max(0.f, Bay.Heat - Drop);
		}
	}
}

double FSpaceShipSystems::ExtraHoldKg() const
{
	double Total = 0.0;
	for (const FSpaceBay& Bay : BayList)
	{
		if (Bay.Kind == ESpaceBay::CargoRack && Bay.IsFitted())
		{
			// A set of racks is three quarters again of a small ship's hold, more in a bigger hull.
			Total += 12000.0 * (ClassSize == 1 ? 1.0 : ClassSize == 2 ? 3.5 : 9.0);
		}
	}
	return Total;
}

// --- harm and mending -------------------------------------------------------------------------

FString FSpaceShipSystems::Hit(const double Damage, const FVector& AtShipM)
{
	// A light hit usually only marks the plating; a heavy one usually finds something.
	if (Roll() > FMath::Clamp(Damage / 22.0, 0.18, 0.85))
	{
		return FString();
	}
	// Whatever is nearest is likeliest.
	double Total = 0.0;
	TArray<double> Weights;
	for (const FSpaceBay& Bay : BayList)
	{
		Weights.Add(Bay.IsFitted() ? 1.0 / (FVector::DistSquared(Bay.AtM, AtShipM) + 3.0) : 0.0);
		Total += Weights.Last();
	}
	for (const FSpaceConduit& Line : ConduitList)
	{
		const FVector Middle = BayList.IsValidIndex(Line.From) && BayList.IsValidIndex(Line.To) ? (BayList[Line.From].AtM + BayList[Line.To].AtM) * 0.5 : Line.JunctionM;
		Weights.Add(0.45 / (FVector::DistSquared(Middle, AtShipM) + 3.0));
		Total += Weights.Last();
	}
	if (Total <= 0.0)
	{
		return FString();
	}
	double Pick = Roll() * Total;
	int32 Chosen = 0;
	for (; Chosen < Weights.Num() - 1 && Pick > Weights[Chosen]; ++Chosen)
	{
		Pick -= Weights[Chosen];
	}
	const float Harm = static_cast<float>(Damage * 0.011 * (0.6 + 0.8 * Roll()));
	FString Said;
	if (Chosen < BayList.Num())
	{
		FSpaceBay& Bay = BayList[Chosen];
		const float Before = Bay.Health;
		Bay.Health = FMath::Max(Bay.Health - Harm, 0.f);
		if (Before >= 0.08f && Bay.IsFailed())
		{
			Said = Bay.Name.ToUpper() + TEXT(" DESTROYED");
		}
		else if (Before > 0.6f && Bay.Health <= 0.6f)
		{
			Said = Bay.Name.ToUpper() + TEXT(" DAMAGED");
		}
	}
	else
	{
		FSpaceConduit& Line = ConduitList[Chosen - BayList.Num()];
		const bool bWasWhole = !Line.IsBroken();
		Line.Health = FMath::Max(Line.Health - Harm * 2.2f, 0.f);
		if (bWasWhole && Line.IsBroken())
		{
			Said = Line.Name.ToUpper() + TEXT(" CUT");
		}
	}
	return Said;
}

TArray<FSpaceFault> FSpaceShipSystems::Faults(const float Below) const
{
	TArray<FSpaceFault> Out;
	for (int32 Index = 0; Index < BayList.Num(); ++Index)
	{
		const FSpaceBay& Bay = BayList[Index];
		if (Bay.IsFitted() && Bay.Health < FMath::Min(Below, FieldLimit(Index) - 0.02f))
		{
			FSpaceFault& Fault = Out.AddDefaulted_GetRef();
			Fault.Index = Index;
			Fault.Health = Bay.Health;
			Fault.Name = Bay.Name;
			Fault.StandM = Bay.StandM;
			Fault.AtM = Bay.PanelM;
			Fault.Urgency = Kinds[static_cast<int32>(Bay.Kind)].Urgency * (1.0 - Bay.Health) * (Bay.IsFailed() ? 2.0 : 1.0);
		}
	}
	for (int32 Index = 0; Index < ConduitList.Num(); ++Index)
	{
		const FSpaceConduit& Line = ConduitList[Index];
		if (Line.Health < Below)
		{
			FSpaceFault& Fault = Out.AddDefaulted_GetRef();
			Fault.bConduit = true;
			Fault.Index = Index;
			Fault.Health = Line.Health;
			Fault.Name = Line.Name;
			Fault.StandM = Line.StandM;
			Fault.AtM = Line.JunctionM;
			const double Weight = BayList.IsValidIndex(Line.To) ? Kinds[static_cast<int32>(BayList[Line.To].Kind)].Urgency : 1.0;
			Fault.Urgency = Line.IsBroken() ? Weight * 1.5 : Weight * 0.25 * (1.0 - Line.Health);
		}
	}
	Out.Sort([](const FSpaceFault& A, const FSpaceFault& B) { return A.Urgency > B.Urgency; });
	return Out;
}

float FSpaceShipSystems::WorstHealth() const
{
	float Worst = 1.f;
	for (const FSpaceBay& Bay : BayList)
	{
		Worst = Bay.IsFitted() ? FMath::Min(Worst, Bay.Health) : Worst;
	}
	for (const FSpaceConduit& Line : ConduitList)
	{
		Worst = FMath::Min(Worst, Line.Health);
	}
	return Worst;
}

float FSpaceShipSystems::MeanHealth() const
{
	float Total = 0.f;
	int32 Count = 0;
	for (const FSpaceBay& Bay : BayList)
	{
		if (Bay.IsFitted())
		{
			Total += Bay.Health;
			++Count;
		}
	}
	return Count > 0 ? Total / Count : 1.f;
}

float FSpaceShipSystems::FieldLimit(const int32 Bay) const
{
	return BayList.IsValidIndex(Bay) ? 1.f - 0.45f * BayList[Bay].Wear : 1.f;
}

float FSpaceShipSystems::Mend(const FSpaceFault& What, const float Amount, const bool bYard)
{
	if (What.bConduit)
	{
		if (!ConduitList.IsValidIndex(What.Index))
		{
			return 0.f;
		}
		FSpaceConduit& Line = ConduitList[What.Index];
		const float Before = Line.Health;
		Line.Health = FMath::Min(Line.Health + Amount, 1.f);
		return Line.Health - Before;
	}
	if (!BayList.IsValidIndex(What.Index) || !BayList[What.Index].IsFitted())
	{
		return 0.f;
	}
	FSpaceBay& Bay = BayList[What.Index];
	const float Before = Bay.Health;
	Bay.Health = FMath::Max(Bay.Health, FMath::Min(Bay.Health + Amount, bYard ? 1.f : FieldLimit(What.Index)));
	return Bay.Health - Before;
}

int32 FSpaceShipSystems::RepairBill() const
{
	double Bill = 0.0;
	for (const FSpaceBay& Bay : BayList)
	{
		Bill += Bay.IsFitted() ? (1.0 - Bay.Health) * SpaceItems::Type(Bay.Item).Price * 0.35 : 0.0;
	}
	for (const FSpaceConduit& Line : ConduitList)
	{
		Bill += (1.0 - Line.Health) * 150.0 * ClassSize;
	}
	return FMath::CeilToInt32(Bill);
}

int32 FSpaceShipSystems::OverhaulBill() const
{
	double Bill = RepairBill();
	for (const FSpaceBay& Bay : BayList)
	{
		Bill += Bay.IsFitted() ? Bay.Wear * SpaceItems::Type(Bay.Item).Price * 0.22 : 0.0;
	}
	return FMath::CeilToInt32(Bill);
}

void FSpaceShipSystems::RepairAll(const bool bOverhaul)
{
	for (FSpaceBay& Bay : BayList)
	{
		Bay.Health = 1.f;
		Bay.Heat = 0.f;
		Bay.Wear = bOverhaul ? 0.f : Bay.Wear;
	}
	for (FSpaceConduit& Line : ConduitList)
	{
		Line.Health = 1.f;
	}
}

bool FSpaceShipSystems::Fits(const int32 Bay, const int32 Item) const
{
	if (!BayList.IsValidIndex(Bay))
	{
		return false;
	}
	const FSpaceItemType& Type = SpaceItems::Type(Item);
	return Type.Kind == ESpaceItemKind::Component && Type.Bay == BayList[Bay].Kind && Type.Size == ClassSize;
}

FSpaceStack FSpaceShipSystems::Swap(const int32 Bay, const int32 Item, const float Condition)
{
	FSpaceStack Out;
	if (!BayList.IsValidIndex(Bay) || (Item >= 0 && !Fits(Bay, Item)))
	{
		return Out;
	}
	FSpaceBay& Slot = BayList[Bay];
	if (Slot.IsFitted())
	{
		Out.Type = Slot.Item;
		Out.Count = 1;
		// What comes out is as good as it was in the ship: its hurts and its hours both count.
		Out.Condition = FMath::Clamp(Slot.Health * (1.f - 0.5f * Slot.Wear), 0.f, 1.f);
	}
	Slot.Item = Item;
	Slot.Health = Item >= 0 ? FMath::Clamp(Condition, 0.05f, 1.f) : 1.f;
	Slot.Wear = Item >= 0 ? FMath::Clamp((1.f - Condition) * 0.6f, 0.f, 1.f) : 0.f;
	Slot.Heat = 0.f;
	Slot.bOn = true;
	Tick(0.0, FLoad());
	return Out;
}

FString FSpaceShipSystems::TakeNews()
{
	FString Out = MoveTemp(News);
	News.Reset();
	return Out;
}

void FSpaceShipSystems::Tell(const FString& Words)
{
	// (One thing at a time: the latest is what the pilot most needs to know.)
	News = Words;
}

double FSpaceShipSystems::Roll()
{
	Dice = Dice * 1664525u + 1013904223u;
	return static_cast<double>((Dice >> 8) & 0xFFFFFF) / 16777216.0;
}

TSharedRef<FJsonObject> FSpaceShipSystems::Save() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetStringField(TEXT("class"), Class);
	TArray<TSharedPtr<FJsonValue>> Bays;
	for (const FSpaceBay& Bay : BayList)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetStringField(TEXT("item"), Bay.IsFitted() ? SpaceItems::Type(Bay.Item).Id : FString());
		Each->SetNumberField(TEXT("health"), Bay.Health);
		Each->SetNumberField(TEXT("wear"), Bay.Wear);
		Each->SetBoolField(TEXT("on"), Bay.bOn);
		Bays.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("bays"), Bays);
	TArray<TSharedPtr<FJsonValue>> Lines;
	for (const FSpaceConduit& Line : ConduitList)
	{
		Lines.Add(MakeShared<FJsonValueNumber>(Line.Health));
	}
	Out->SetArrayField(TEXT("lines"), Lines);
	return Out;
}

void FSpaceShipSystems::Load(const TSharedPtr<FJsonObject>& From)
{
	if (!From.IsValid())
	{
		return;
	}
	FString Id;
	if (From->TryGetStringField(TEXT("class"), Id))
	{
		Fit(SpaceShips::Class(Id));
	}
	const TArray<TSharedPtr<FJsonValue>>* Bays = nullptr;
	if (From->TryGetArrayField(TEXT("bays"), Bays))
	{
		for (int32 Index = 0; Index < Bays->Num() && Index < BayList.Num(); ++Index)
		{
			const TSharedPtr<FJsonObject> Each = (*Bays)[Index]->AsObject();
			if (!Each.IsValid())
			{
				continue;
			}
			const FString Item = Each->GetStringField(TEXT("item"));
			BayList[Index].Item = Item.IsEmpty() ? -1 : SpaceItems::Find(Item);
			BayList[Index].Health = static_cast<float>(Each->GetNumberField(TEXT("health")));
			BayList[Index].Wear = static_cast<float>(Each->GetNumberField(TEXT("wear")));
			BayList[Index].bOn = Each->GetBoolField(TEXT("on"));
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Lines = nullptr;
	if (From->TryGetArrayField(TEXT("lines"), Lines))
	{
		for (int32 Index = 0; Lines->Num() == ConduitList.Num() && Index < Lines->Num(); ++Index) // (saved before the ship had all her lines: they start sound)
		{
			ConduitList[Index].Health = static_cast<float>((*Lines)[Index]->AsNumber());
		}
	}
	Tick(0.0, FLoad());
}

// --- compartments: holding her against boarders --------------------------------------------------

void FSpaceShipClass::LayOutCompartments()
{
	// First resolve stair/ramp room indices and align inter-deck door mouths to each room's deck floor.
	for (FSpacePassSpec& Pass : Passes)
	{
		for (int32 Side = 0; Side < 2; ++Side)
		{
			if (Pass.Room[Side] < 0 && (Pass.bStairs || (Side == 1 && Pass.Name == TEXT("ramp"))))
			{
				Pass.Room[Side] = RoomOf(Pass.MouthM[Side] + FVector(0.0, 0.0, 0.2));
			}
		}
		if (!Pass.bStairs && Compartments.IsValidIndex(Pass.Room[0]) && Compartments.IsValidIndex(Pass.Room[1]))
		{
			const double Z0 = Compartments[Pass.Room[0]].Box.Min.Z;
			const double Z1 = Compartments[Pass.Room[1]].Box.Min.Z;
			if (FMath::Abs(Z0 - Z1) > 1.5 && FMath::IsNearlyEqual(Pass.MouthM[0].Z, Pass.MouthM[1].Z, 0.25))
			{
				Pass.MouthM[0].Z = Z0;
				Pass.MouthM[1].Z = Z1;
			}
		}
	}

	// Synthesize open-archway/inter-deck passes from walk_graph edges whenever two rooms are connected
	// by walkable floor without an explicit doors[] entry (e.g. Wyvern airlock<->cargo, Kestrel vestibule<->cockpit,
	// Sovereign spine<->mess/ready_room).
	if (Compartments.Num() >= 2 && WalkNodes.Num() >= 2 && !WalkEdges.IsEmpty())
	{
		auto AreDirectlyLinked = [this](const int32 A, const int32 B) -> bool
		{
			for (const FSpacePassSpec& Existing : Passes)
			{
				if ((Existing.Room[0] == A && Existing.Room[1] == B)
					|| (Existing.Room[0] == B && Existing.Room[1] == A))
				{
					return true;
				}
			}
			return false;
		};

		for (const FIntPoint& Edge : WalkEdges)
		{
			if (!WalkNodes.IsValidIndex(Edge.X) || !WalkNodes.IsValidIndex(Edge.Y))
			{
				continue;
			}
			const FVector& Pa = WalkNodes[Edge.X];
			const FVector& Pb = WalkNodes[Edge.Y];
			const int32 Ra = RoomOf(Pa + FVector(0.0, 0.0, 0.2));
			const int32 Rb = RoomOf(Pb + FVector(0.0, 0.0, 0.2));
			if (!Compartments.IsValidIndex(Ra) || !Compartments.IsValidIndex(Rb) || Ra == Rb || AreDirectlyLinked(Ra, Rb))
			{
				continue;
			}
			FSpacePassSpec OpenWay;
			OpenWay.Name = FString::Printf(TEXT("%s_%s"), *Compartments[Ra].Name, *Compartments[Rb].Name);
			OpenWay.Room[0] = Ra;
			OpenWay.Room[1] = Rb;
			OpenWay.bStairs = FMath::Abs(Pa.Z - Pb.Z) > 0.8;
			if (OpenWay.bStairs)
			{
				OpenWay.MouthM[0] = Pa;
				OpenWay.MouthM[1] = Pb;
			}
			else
			{
				const FVector Mid = (Pa + Pb) * 0.5;
				OpenWay.MouthM[0] = FVector(Mid.X, Mid.Y, Compartments[Ra].Box.Min.Z);
				OpenWay.MouthM[1] = FVector(Mid.X, Mid.Y, Compartments[Rb].Box.Min.Z);
			}
			Passes.Add(MoveTemp(OpenWay));
		}
	}

	for (FSpacePassSpec& Pass : Passes)
	{
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const int32 Room = Pass.Room[Side];
			FVector Into = FVector::ForwardVector;
			if (Pass.bStairs)
			{
				// On from the stair's end, the way the stair runs (down past the foot, up past the head).
				const FVector Run = (Pass.MouthM[1] - Pass.MouthM[0]) * FVector(1.0, 1.0, 0.0);
				Into = (Side == 1 ? Run : -Run).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			}
			else if (Compartments.IsValidIndex(Room))
			{
				// Through a doorway: square to the bulkhead, toward the room's middle.
				const FVector Toward = (Compartments[Room].Box.GetCenter() - Pass.MouthM[Side]) * FVector(1.0, 1.0, 0.0);
				Into = FMath::Abs(Toward.X) >= FMath::Abs(Toward.Y) ? FVector(FMath::Sign(Toward.X), 0.0, 0.0) : FVector(0.0, FMath::Sign(Toward.Y), 0.0);
				Into = Into.IsNearlyZero() ? FVector::ForwardVector : Into;
			}
			else
			{
				// Outside: away from the room on the other side.
				const int32 Other = Pass.Room[1 - Side];
				const FVector Away = Compartments.IsValidIndex(Other) ? (Pass.MouthM[Side] - Compartments[Other].Box.GetCenter()) * FVector(1.0, 1.0, 0.0) : -FVector::ForwardVector;
				Into = FMath::Abs(Away.X) >= FMath::Abs(Away.Y) ? FVector(FMath::Sign(Away.X), 0.0, 0.0) : FVector(0.0, FMath::Sign(Away.Y), 0.0);
				Into = Into.IsNearlyZero() ? -FVector::ForwardVector : Into;
			}
			Pass.IntoM[Side] = Into;
		}
	}
}

int32 FSpaceShipClass::RoomOf(const FVector& AtM) const
{
	int32 Best = -1;
	double BestVolume = 1.0e18;
	for (int32 Index = 0; Index < Compartments.Num(); ++Index)
	{
		const FBox Space = Compartments[Index].Box.ExpandBy(FVector(0.3, 0.3, 0.35));
		const double Volume = Compartments[Index].Box.GetVolume();
		if (Space.IsInsideOrOn(AtM) && Volume < BestVolume)
		{
			Best = Index;
			BestVolume = Volume;
		}
	}
	return Best;
}

int32 FSpaceShipClass::RoomNamed(const FString& Called) const
{
	for (int32 Index = 0; Index < Compartments.Num(); ++Index)
	{
		if (Compartments[Index].Name == Called)
		{
			return Index;
		}
	}
	if (Called == TEXT("bridge"))
	{
		int32 PassageFallback = -1;
		for (int32 Index = 0; Index < Compartments.Num(); ++Index)
		{
			const FString& CompName = Compartments[Index].Name;
			if (CompName.Contains(TEXT("bridge")) || CompName.Contains(TEXT("cockpit")) || CompName.Contains(TEXT("flight_deck")))
			{
				const bool bIsPassage = CompName.Contains(TEXT("corridor")) || CompName.Contains(TEXT("lobby")) || CompName.Contains(TEXT("hall"));
				if (!bIsPassage)
				{
					return Index;
				}
				if (PassageFallback < 0)
				{
					PassageFallback = Index;
				}
			}
		}
		return PassageFallback;
	}
	if (Called == TEXT("engineering"))
	{
		for (int32 Index = 0; Index < Compartments.Num(); ++Index)
		{
			const FString& CompName = Compartments[Index].Name;
			if (CompName.Contains(TEXT("engineering")) || CompName.Contains(TEXT("reactor")))
			{
				return Index;
			}
		}
		return -1;
	}
	if (Called == TEXT("cargo"))
	{
		for (int32 Index = 0; Index < Compartments.Num(); ++Index)
		{
			const FString& CompName = Compartments[Index].Name;
			if (CompName.Contains(TEXT("cargo")) || CompName.Contains(TEXT("hangar")) || CompName.Contains(TEXT("drop_bay")))
			{
				return Index;
			}
		}
		return -1;
	}
	return -1;
}

TArray<int32> FSpaceShipClass::PassesBetween(const int32 From, const int32 To) const
{
	TArray<int32> Out;
	if (!Compartments.IsValidIndex(From) || !Compartments.IsValidIndex(To) || From == To)
	{
		return Out;
	}
	// Few rooms: a plain search outward from the first, by passes.
	TArray<int32> CameBy;
	CameBy.Init(-2, Compartments.Num());
	CameBy[From] = -1;
	TArray<int32> Frontier = {From};
	while (Frontier.Num() > 0 && CameBy[To] == -2)
	{
		TArray<int32> Next;
		for (const int32 Room : Frontier)
		{
			for (int32 Index = 0; Index < Passes.Num(); ++Index)
			{
				const FSpacePassSpec& Pass = Passes[Index];
				for (int32 Side = 0; Side < 2; ++Side)
				{
					const int32 Other = Pass.Room[1 - Side];
					if (Pass.Room[Side] == Room && Compartments.IsValidIndex(Other) && CameBy[Other] == -2)
					{
						CameBy[Other] = Index;
						Next.Add(Other);
					}
				}
			}
		}
		Frontier = Next;
	}
	if (CameBy[To] == -2)
	{
		return Out;
	}
	for (int32 Room = To; Room != From && Out.Num() <= Passes.Num();)
	{
		const int32 Index = CameBy[Room];
		Out.Insert(Index, 0);
		Room = Passes[Index].Room[0] == Room ? Passes[Index].Room[1] : Passes[Index].Room[0];
	}
	return Out;
}

int32 FSpaceShipClass::Hops(const int32 From, const int32 To) const
{
	if (From == To)
	{
		return 0;
	}
	const TArray<int32> Way = PassesBetween(From, To);
	return Way.IsEmpty() ? 99 : Way.Num();
}

bool FSpaceShipClass::HoldSpot(const int32 Pass, const int32 Room, const int32 Slot, FVector& OutAtM, FVector& OutFaceM) const
{
	if (!Passes.IsValidIndex(Pass) || !Compartments.IsValidIndex(Room))
	{
		return false;
	}
	const FSpacePassSpec& Way = Passes[Pass];
	const int32 Side = Way.Room[0] == Room ? 0 : Way.Room[1] == Room ? 1 : -1;
	if (Side < 0)
	{
		return false;
	}
	const FVector Mouth = Way.MouthM[Side];
	const FVector Into = Way.IntoM[Side];
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Into);
	// Back from the mouth and to one side of it, behind the bulkhead's edge: one each side, then a second rank further back.
	const double Back = 1.7 + 1.3 * (Slot / 2);
	const double Aside = (Slot % 2 == 0 ? 1.0 : -1.0) * (Way.bStairs ? 0.7 : 1.05);
	FVector At = Mouth + Into * Back + Across * Aside;
	// Within the room's own walls.
	const FBox Inner = Compartments[Room].Box.ExpandBy(FVector(-0.45, -0.45, 0.0));
	if (Inner.IsValid)
	{
		At.X = FMath::Clamp(At.X, FMath::Min(Inner.Min.X, Inner.Max.X), FMath::Max(Inner.Min.X, Inner.Max.X));
		At.Y = FMath::Clamp(At.Y, FMath::Min(Inner.Min.Y, Inner.Max.Y), FMath::Max(Inner.Min.Y, Inner.Max.Y));
	}
	At.Z = Compartments[Room].Box.Min.Z;
	OutAtM = At;
	OutFaceM = ((Mouth - At) * FVector(1.0, 1.0, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, -Into);
	return true;
}

FVector FSpaceShipClass::ShelterSpot(const int32 Room, const int32 Slot, const FVector& AwayM) const
{
	if (!Compartments.IsValidIndex(Room))
	{
		return AwayM;
	}
	const FBox Space = Compartments[Room].Box;
	const FVector Middle = Space.GetCenter();
	// The far half of the room from whatever is feared, spread out a little.
	const FVector From = ((Middle - AwayM) * FVector(1.0, 1.0, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Extent = Space.GetExtent();
	const double Reach = FMath::Max(0.0, FMath::Min(FMath::Abs(From.X) > 0.5 ? Extent.X : Extent.Y, 4.0) - 0.9);
	const FVector Across = FVector::CrossProduct(FVector::UpVector, From);
	FVector At = Middle + From * Reach * 0.7 + Across * ((Slot % 3) - 1) * 0.9;
	At.X = FMath::Clamp(At.X, Space.Min.X + 0.5, Space.Max.X - 0.5);
	At.Y = FMath::Clamp(At.Y, Space.Min.Y + 0.5, Space.Max.Y - 0.5);
	At.Z = Space.Min.Z;
	return At;
}
