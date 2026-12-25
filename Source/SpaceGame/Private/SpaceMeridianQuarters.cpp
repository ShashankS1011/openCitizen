#include "SpaceMeridianQuarters.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceMeridianEdge.h"
#include "SpaceMeridianMends.h"
#include "SpaceMeridianWindward.h"
#include "SpaceMeridianRenewal.h"
#include "SpacePlaceLayer.h"
#include "SpaceQuarterStamp.h"
#include "SpaceQuarterLights.h"
#include "SpaceQuarterWalks.h"

namespace SpaceMeridianQuarters
{
	using namespace SpacePlaceLayer;

	static bool Pinned(const FString& Source, const TCHAR* Expected)
	{
		const FTCHARToUTF8 Bytes(*Source);
		FSHAHash Hash;
		FSHA1::HashBuffer(Bytes.Get(), Bytes.Length(), Hash.Hash);
		return Hash.ToString().Equals(Expected, ESearchCase::IgnoreCase);
	}

	// Register an existing concourse on its terrace after the original city
	// layers have resolved their addresses. The low portal's stairs belong to
	// tier 3, so earlier comparison levels retain the whole old assembly.
	static bool ConcourseFloors(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Instances)
	{
		if (Level < 3 || !Plan->HasField(TEXT("concourse_floors"))) { return true; }
		const FRows* Changes = nullptr;
		if (!Plan->TryGetArrayField(TEXT("concourse_floors"), Changes) || Changes->IsEmpty()) { return false; }
		int32 Prev = INDEX_NONE;
		for (const auto& Value : *Changes)
		{
			const FRows *Change = nullptr, *Old = nullptr;
			int32 I = INDEX_NONE, Kind = INDEX_NONE;
			if (!Value->TryGetArray(Change) || !Numbers(Change,6) ||
				!SpaceMeridianRenewal::Index((*Change)[0],I) || I <= Prev || !Instances.IsValidIndex(I) ||
				!Instances[I]->TryGetArray(Old) || !Numbers(Old,6) ||
				!SpaceMeridianRenewal::Index((*Old)[0],Kind) || !Ids.IsValidIndex(Kind) ||
				Ids[Kind]->AsString() != TEXT("urb_transit_hub_plaza_48m")) { return false; }
			for (int32 J=1; J<=4; ++J)
			{
				if ((*Old)[J+1]->AsNumber() != (*Change)[J]->AsNumber()) { return false; }
			}
			if (FMath::Abs((*Change)[5]->AsNumber()-(*Old)[4]->AsNumber()) > 4.) { return false; }
			FRows Fitted = *Old;
			Fitted[4] = (*Change)[5];
			Instances[I] = MakeShared<FJsonValueArray>(MoveTemp(Fitted));
			Prev = I;
		}
		return true;
	}

	// Moving an elevated gallery means moving each of its existing modules,
	// preserving the original address, yaw, palette and local collision. The
	// corresponding abutments belong to the same signed level-three package.
	static bool FitSpans(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Instances)
	{
		if (Level < 3 || !Plan->HasField(TEXT("span_refits"))) { return true; }
		const FRows* Changes = nullptr;
		if (!Plan->TryGetArrayField(TEXT("span_refits"), Changes) || Changes->IsEmpty()) { return false; }
		int32 Prev = INDEX_NONE;
		for (const auto& Value : *Changes)
		{
			const FRows *Change = nullptr, *Old = nullptr, *Source = nullptr, *Target = nullptr;
			int32 I = INDEX_NONE, Kind = INDEX_NONE;
			FString Key;
			if (!Value->TryGetArray(Change) || Change->Num() != 4 ||
				!SpaceMeridianRenewal::Index((*Change)[0], I) || I <= Prev || !Instances.IsValidIndex(I) ||
				!Instances[I]->TryGetArray(Old) || !Numbers(Old, 6) ||
				!SpaceMeridianRenewal::Index((*Old)[0], Kind) || !Ids.IsValidIndex(Kind) ||
				!(*Change)[1]->TryGetString(Key) || Ids[Kind]->AsString() != Key ||
				(Key != TEXT("mkvm_open_mezzanine_catwalk_6m") && Key != TEXT("mkvm_enclosed_glass_skybridge_8m")
				 && Key != TEXT("mc3_armored_skybridge_16m")) ||
				!(*Change)[2]->TryGetArray(Source) || !Numbers(Source, 4) ||
				!(*Change)[3]->TryGetArray(Target) || !Numbers(Target, 4)) { return false; }
			double Moved = 0.;
			for (int32 J = 0; J < 4; ++J)
			{
				const double Before = (*Source)[J]->AsNumber(), After = (*Target)[J]->AsNumber();
				if (Before != (*Old)[J+2]->AsNumber() || (J == 3 && Before != After)) { return false; }
				Moved += FMath::Square(After - Before);
			}
			if (Moved <= 0. || Moved > 14.*14.) { return false; }
			FRows Fitted = {(*Old)[0], (*Old)[1]};
			Fitted.Append(*Target);
			Instances[I] = MakeShared<FJsonValueArray>(MoveTemp(Fitted));
			Prev = I;
		}
		UE_LOG(LogTemp, Display, TEXT("[quarters] Realigned %d skybridge modules"), Changes->Num());
		return true;
	}

	// Keep the signed stock addresses stable. A destination replaces XYZ
	// and optionally yaw. Pitch, roll, scale and palette stay on the host.
	static bool FitFixtures(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Instances)
	{
		if (Level < 3 || !Plan->HasField(TEXT("fixture_refits"))) { return true; }
		const FRows* Changes = nullptr;
		if (!Plan->TryGetArrayField(TEXT("fixture_refits"), Changes) || Changes->IsEmpty()) { return false; }
		static const TSet<FString> Allowed {
			TEXT("mkst_tree_grate_planter_bed_4m"), TEXT("meridian_next_olive_crown"),
			TEXT("mkf_civic_planter_bench_4m"), TEXT("mkhs_sculpted_olive_tree_planter_3m"),
			TEXT("mkf_water_cistern_pod"), TEXT("mkl_vending_dispenser_unit"),
			TEXT("mkst_solar_shade_pergola_6m"), TEXT("mku_grimy_vending_kiosk_2m"),
			TEXT("mkst_terraced_amphitheater_bench_6m"), TEXT("sub_vertical_transfer_core_12m"),
			TEXT("mkf_awning_membrane_civic_4m"), TEXT("mkf_sculpted_planter_tree"),
			TEXT("mkl_atrium_planter_bench_4m"), TEXT("mkl_potted_palm_planter"),
			TEXT("mkst_civic_water_fountain_dispenser_2m"), TEXT("mkst_low_path_bollard_cluster_4m"),
			TEXT("mkst_neighborhood_holo_map_kiosk_3m"), TEXT("mkst_parcel_drop_locker_bank_4m"),
			TEXT("mkst_tall_civic_streetlamp_7m"), TEXT("mktr_emergency_comm_pillar_2m"),
			TEXT("mktr_platform_bench_and_shelter_6m"), TEXT("mktr_ticket_holo_kiosk_2m"),
			TEXT("mku_industrial_air_scrubber_3m"), TEXT("mku_worn_holo_menu_board_2m"),
			TEXT("mkst_cafe_bistro_patio_set_3m"), TEXT("mkst_street_food_synth_cart_3m"),
			TEXT("mkf_street_kiosk_counter_4m"), TEXT("mkst_public_comm_booth_pod_3m"),
			// Equal pieces that give way to different ones in the squares and streets.
			TEXT("st2_civic_plaza_monument_16m"), TEXT("mkhs_holo_art_pedestal_2m"),
			TEXT("mkhs_brass_wayfinding_monolith_3m"), TEXT("mkf_aeroponic_foliage_cluster"),
			TEXT("mkl_holo_directory_kiosk")
		};
		int32 Prev = INDEX_NONE, Removed = 0;
		for (const auto& Value : *Changes)
		{
			const FRows *Change = nullptr, *Old = nullptr, *Source = nullptr, *Target = nullptr;
			int32 I = INDEX_NONE, Kind = INDEX_NONE;
			FString Key;
			if (!Value->TryGetArray(Change) || Change->Num() != 4 ||
				!SpaceMeridianRenewal::Index((*Change)[0], I) || I <= Prev || !Instances.IsValidIndex(I) ||
				!Instances[I]->TryGetArray(Old) || (!Numbers(Old, 6) && !Numbers(Old, 9)) ||
				!SpaceMeridianRenewal::Index((*Old)[0], Kind) || !Ids.IsValidIndex(Kind) ||
				!(*Change)[1]->TryGetString(Key) || !Allowed.Contains(Key) || Ids[Kind]->AsString() != Key ||
				!(*Change)[2]->TryGetArray(Source) || !Numbers(Source, Old->Num()-2) ||
				!(*Change)[3]->TryGetArray(Target) ||
				(!Target->IsEmpty() && !Numbers(Target, 3) && !Numbers(Target, 4))) { return false; }
			Prev = I;
			for (int32 J = 0; J < Source->Num(); ++J)
			{
				if ((*Source)[J]->AsNumber() != (*Old)[J+2]->AsNumber()) { return false; }
			}
			// Five decorative cores occupy road centrelines on the signed
			// survey. Never displace a working platform or station portal.
			if (Key == TEXT("sub_vertical_transfer_core_12m") &&
				(!Target->IsEmpty() || !(I == 11347 || I == 11356 || I == 11712 || I == 11715 || I == 11724)))
			{
				return false;
			}
			if (Target->IsEmpty())
			{
				Instances[I] = MakeShared<FJsonValueArray>(FRows{});
				++Removed;
				continue;
			}
			double Moved = 0.;
			FRows Fitted = *Old;
			for (int32 J = 0; J < Target->Num(); ++J)
			{
				const double After = (*Target)[J]->AsNumber(), Delta = After - (*Source)[J]->AsNumber();
				if (J < 3) { Moved += FMath::Square(Delta); }
				if ((J == 2 && FMath::Abs(Delta) > 2.1) || (J == 3 && FMath::Abs(After) > 360.)) { return false; }
				Fitted[J+2] = (*Target)[J];
			}
			// A round booth with its back to the street is turned where it stands.
			const bool bTurned = Target->Num() == 4 && Fitted[5]->AsNumber() != (*Old)[5]->AsNumber();
			if ((Moved <= 0. && !bTurned) || Moved > 80.*80.) { return false; }
			Instances[I] = MakeShared<FJsonValueArray>(MoveTemp(Fitted));
		}
		UE_LOG(LogTemp, Display, TEXT("[quarters] Relocated %d street fixtures, retired %d"), Changes->Num()-Removed, Removed);
		return true;
	}

	// Keep original block indices. Changing only the package makes the
	// street and its matching collision switch together, after any guest
	// house host replacement, without renumbering a single site address.
	static bool FitGround(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Blocks)
	{
		if (Level < 3) { return true; }
		if (!Plan->HasField(TEXT("ground_refits"))) { return !Plan->HasField(TEXT("fixture_refits")); }
		const FDoc* Changes = nullptr;
		const FRows* Parts = nullptr;
		const FRows* Required = nullptr;
		FString Receipt;
		if (!Plan->TryGetObjectField(TEXT("ground_refits"), Changes)
			|| !(*Changes)->TryGetStringField(TEXT("receipt"), Receipt) || Receipt.Len() != 64
			|| !(*Changes)->TryGetArrayField(TEXT("parts"), Parts)
			|| !Plan->TryGetArrayField(TEXT("required"), Required)
			|| !Plan->HasField(TEXT("fixture_refits"))) { return false; }
		// The east loop retessellates two more tiles. Never accept only one
		// of its new pavement edges, or pair it with an older ground receipt.
		// The boulevard survey corrects terrace perimeters on every ward.
		// The last one also has the designed signs, and piers at the sea of the full-size planet.
		const bool bBoulevards = Receipt == TEXT("a0dcfcd89f81841d08512fb1c9addccb50e7d0c638d7a1d71aea228d6ddf5d53")
			|| Receipt == TEXT("a548cf3c4adcb5ea55a9657409fe2e0dae1e52bcfcd9161ad3e76ce8c098db6d");
		const bool bEastLoop = bBoulevards || Receipt == TEXT("ff5033dde8952b39cf97748c80790a5d483b7ac1e9e2d548556b4f0df292ec83");
		if ((!bEastLoop && Receipt != TEXT("af21c2120fefc28f047f13dee8a4c6b1163c016c0a0f8bcad9e11caf1b9c8943"))
			|| Parts->Num() != (bBoulevards ? 34 : (bEastLoop ? 10 : 8))) { return false; }
		int32 Replaced = 0;
		for (int32 Tile = 0; Tile < 34; ++Tile)
		{
			// Keep the pier last, after the host tile has been redirected.
			const bool bPier = Tile == 33;
			if (!bBoulevards && !bPier)
			{
				const bool bOld = Tile == 14 || Tile == 17 || Tile == 19 || Tile == 21 ||
					Tile == 22 || Tile == 23 || Tile == 27;
				if (!bOld && !(bEastLoop && (Tile == 25 || Tile == 26))) { continue; }
			}
			const FString Key = bPier ? FString(TEXT("th01_pier")) : FString::Printf(TEXT("meridian_next_chunk_%02d"), Tile);
			if (!Parts->ContainsByPredicate([&Key](const auto& V) { return V->AsString() == Key; })) { return false; }
			const FString Mesh = TEXT("SM_") + Key;
			const FString Target = TEXT("/Game/Art/Modular/MeridianGround/") + Mesh;
			for (const FString& Package : {Target, Target + TEXT("_c")})
			{
				if (!Required->ContainsByPredicate([&Package](const auto& V) { return V->AsString() == Package; })) { return false; }
			}
			const FString Source = FString::Printf(TEXT("/Game/Art/Modular/%s/%s.%s"),
				bPier ? TEXT("TernHouse") : TEXT("meridian_next_ground_kit"), *Mesh, *Mesh);
			const int32 Slot = Blocks.IndexOfByPredicate([&Source](const auto& V) { return V->AsString() == Source; });
			if (Slot == INDEX_NONE && bPier) { continue; }
			if (!Ids.IsValidIndex(Slot) || Ids[Slot]->AsString() != Key) { return false; }
			Blocks[Slot] = MakeShared<FJsonValueString>(Target + TEXT(".") + Mesh);
			++Replaced;
		}
		UE_LOG(LogTemp, Display, TEXT("[quarters] Fitted %d ground pairs"), Replaced);
		return true;
	}

	// The split shells end at a structural floor. Older comparison runs
	// can switch off e.g. the Winter Garden and expose six more original towers.
	// Check the actual surviving host transforms before changing any mesh slot.
	static bool MatchTowerFloors(const FRows& Ids, const FRows& Current, const FRows& Added, bool bAllHosts)
	{
		struct FFrame { const TCHAR* Host; const TCHAR* Top; };
		static constexpr FFrame Frames[] = {
			{TEXT("mc6_cornice_pilaster_tower_175m"), TEXT("ub49_crown_pier_")},
			{TEXT("mc6_cornice_pilaster_slim_145m"),  TEXT("ub49_crown_hall_")},
			{TEXT("mc6_hooded_slate_slab_155m"),      TEXT("ub49_crown_cape_")},
			{TEXT("mc6_bevel_hood_monolith_130m"),    TEXT("ub49_crown_ridge_")},
			{TEXT("urb_dense_midrise_row_48m"),       TEXT("ub49_crown_row_")},
			{TEXT("rf3_cracker_monolith_150m"),       TEXT("ub49_cracker_")},
		};
		// The earlier six-tower city keeps its terraces and crackers whole.
		const int32 Known = UE_ARRAY_COUNT(Frames) - (bAllHosts ? 0 : 2);
		TArray<int8> Kinds;
		Kinds.Init(0, Ids.Num());
		for (int32 I = 0; I < Ids.Num(); ++I)
		{
			const FString Id = Ids[I]->AsString();
			for (int32 F = 0; F < Known; ++F)
			{
				if (Id == Frames[F].Host) { Kinds[I] = -int8(F + 1); break; }
				if (!Id.StartsWith(Frames[F].Top)) { continue; }
				if (FCString::Strcmp(Frames[F].Host, TEXT("urb_dense_midrise_row_48m")) == 0)
				{
					const FString Tail = Id.Mid(FCString::Strlen(Frames[F].Top));
					if (!(Tail == TEXT("quay") || Tail == TEXT("lantern") || Tail == TEXT("kept")
						|| Tail == TEXT("strand") || Tail == TEXT("weir"))) { return false; }
					Kinds[I] = int8(F + 1);
				}
				else if (FCString::Strcmp(Frames[F].Host, TEXT("rf3_cracker_monolith_150m")) == 0)
				{
					const FString Tail = Id.Mid(FCString::Strlen(Frames[F].Top));
					if (!(Tail == TEXT("hearth") || Tail == TEXT("gantry") || Tail == TEXT("derrick")
						|| Tail == TEXT("still") || Tail == TEXT("radiator") || Tail == TEXT("yoke"))) { return false; }
					Kinds[I] = int8(F + 1);
				}
				else if (Id.EndsWith(TEXT("_stock")) || Id.EndsWith(TEXT("_twins"))
					|| Id.EndsWith(TEXT("_needle")) || Id.EndsWith(TEXT("_cascade")))
				{
					Kinds[I] = int8(F + 1);
				}
				break;
			}
		}
		struct FJoint { int8 Type; FVector4d Pose; };
		TArray<FJoint> Pending;
		const auto Collect = [&](const FRows& Rows, bool bUpper, bool bAddedBases = false)
		{
			for (const auto& Row : Rows)
			{
				const FRows* R = nullptr;
				int32 I = INDEX_NONE;
				if (!Row || !Row->TryGetArray(R)) { return false; }
				// Stage preserves the absolute indices of retired buildings.
				if (!bUpper && !bAddedBases && R->IsEmpty()) { continue; }
				if (R->IsEmpty() || !SpaceMeridianRenewal::Index((*R)[0], I)
					|| !Kinds.IsValidIndex(I)) { return false; }
				const int8 Type = Kinds[I];
				if (!Type) { continue; }
				// An earlier quarter can contain another complete terrace on
				// the same HISM slot. Collect it before matching any upper.
				const bool bTerrace = Type < 0 && Ids[I]->AsString() == TEXT("urb_dense_midrise_row_48m");
				if ((bAddedBases && !bTerrace) || (bUpper && bTerrace)) { continue; }
				if ((Type > 0) != bUpper || !Numbers(R, 6)) { return false; }
				const FVector4d Pose((*R)[2]->AsNumber(), (*R)[3]->AsNumber(), (*R)[4]->AsNumber(), (*R)[5]->AsNumber());
				const int32 Found = Pending.IndexOfByPredicate([&](const FJoint& J) { return J.Pose == Pose; });
				if (bUpper)
				{
					if (Found == INDEX_NONE || Pending[Found].Type != -Type) { return false; }
					Pending.RemoveAtSwap(Found, 1, EAllowShrinking::No);
				}
				else
				{
					if (Found != INDEX_NONE) { return false; }
					Pending.Add(FJoint{ Type, Pose });
				}
			}
			return true;
		};
		if (!Collect(Current, false) || !Collect(Added, false, true)) { return false; }
		const int32 Expected = Pending.Num();
		if (!Expected || !Collect(Added, true) || !Pending.IsEmpty()) { return false; }
		UE_LOG(LogTemp, Display, TEXT("[quarters] Matched %d tower shafts to their upper floors"), Expected);
		return true;
	}

	// Replace the rendered shell and its collision at the same mesh slot.
	// The stock address is used by doors, lobbies, skybridges and navigation.
	// All modifications stay in this local transaction until Assemble succeeds.
	static bool FitTowerBases(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Blocks,
		const FRows& Current, const FRows& Added)
	{
		if (Level < 3 || !Plan->HasField(TEXT("tower_refits"))) { return true; }
		const FDoc* Set = nullptr;
		const FRows *Parts = nullptr, *Required = nullptr;
		FString Receipt;
		if (!Plan->TryGetObjectField(TEXT("tower_refits"), Set)
			|| !(*Set)->TryGetStringField(TEXT("receipt"), Receipt) || Receipt.Len() != 64
			|| !(*Set)->TryGetArrayField(TEXT("parts"), Parts) || Parts->IsEmpty()
			|| !Plan->TryGetArrayField(TEXT("required"), Required)) { return false; }
		// 6 or 16 towers; with 17 the cube offices keep only their ground floor, under new houses.
		if ((Parts->Num() != 6 && Parts->Num() != 16 && Parts->Num() != 17)
			|| !MatchTowerFloors(Ids, Current, Added, Parts->Num() >= 16)) { return false; }
		TSet<FString> Replaced;
		for (const auto& Item : *Parts)
		{
			FString Key;
			if (!Item->TryGetString(Key)) { return false; }
			const bool bTerrace = Key == TEXT("urb_dense_midrise_row_48m");
			const bool bPortico = Key.StartsWith(TEXT("meridian_next_tower_"));
			const bool bCracker = Key == TEXT("rf3_cracker_monolith_150m");
			const bool bOffice = Key == TEXT("cdi_diagrid_corporate_midrise_32m");
			if ((!bTerrace && !bPortico && !bCracker && !bOffice && !Key.StartsWith(TEXT("mc6_"))) || Replaced.Contains(Key)
				|| Key.Contains(TEXT("/")) || Key.Contains(TEXT("."))) { return false; }
			const FString Mesh = TEXT("SM_") + Key;
			const FString Folder = bTerrace ? TEXT("/Game/Art/Modular/urban_street_kit/") :
				bCracker ? TEXT("/Game/Art/Modular/refinery_v3/") :
				bOffice ? TEXT("/Game/Art/Modular/city_diversity_interiors_kit/") :
				bPortico ? TEXT("/Game/Art/Modular/meridian_next_ground_kit/") : TEXT("/Game/Art/Modular/megacity_v6/");
			const FString Original = Folder + Mesh + TEXT(".") + Mesh;
			const int32 Slot = Blocks.IndexOfByPredicate([&Original](const auto& V)
				{ return V->AsString() == Original; });
			if (!Ids.IsValidIndex(Slot) || Ids[Slot]->AsString() != Key) { return false; }
			const FString Target = TEXT("/Game/Art/Modular/MeridianPodia/") + Mesh;
			for (const FString& Package : {Target, Target + TEXT("_c")})
			{
				if (!Required->ContainsByPredicate([&Package](const auto& V)
					{ return V->AsString() == Package; })) { return false; }
			}
			Blocks[Slot] = MakeShared<FJsonValueString>(Target + TEXT(".") + Mesh);
			Replaced.Add(Key);
		}
		UE_LOG(LogTemp, Display, TEXT("[quarters] Fitted %d tower pairs"), Replaced.Num());
		return true;
	}

	FString LayoutFile()
	{
		const FString Name = TEXT("meridian_next_quarters_v1.json");
#if !UE_BUILD_SHIPPING
		// Try a finished layout before it is installed: -QuarterTrial=<folder with the layout>. Its
		// new parts must be in the package. Speed and memory, not the last detail: changed parts are the old ones.
		FString Trial;
		if (FParse::Value(FCommandLine::Get(), TEXT("QuarterTrial="), Trial)) { return Trial / Name; }
#endif
		return FPaths::ProjectContentDir() / TEXT("Places") / Name;
	}

	static bool OnTrial()
	{
#if !UE_BUILD_SHIPPING
		FString Trial;
		return FParse::Value(FCommandLine::Get(), TEXT("QuarterTrial="), Trial);
#else
		return false;
#endif
	}

	static bool Assemble(const FString& Directory, const FString& Base, const FDoc& Report, int32 Level,
		TSharedPtr<FSpaceQuarterLights>& Lights, TSharedPtr<FSpaceQuarterWalks>& Streets)
	{
		FString Text;
		FDoc Plan;
		FString Schema, Parent;
		// Match the cook to both immutable files. This also catches old loose
		// reports and half-installed updates before any cells are appended.
		if (!Report || !Pinned(Base, SpaceQuarterStamp::Parent) ||
			!FFileHelper::LoadFileToString(Text, *(OnTrial() ? LayoutFile() : Directory / TEXT("meridian_next_quarters_v1.json"))) ||
			(!OnTrial() && !Pinned(Text, SpaceQuarterStamp::Layout)) ||
			!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan ||
			!Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_quarters_v1") ||
			!Plan->TryGetStringField(TEXT("site"), Parent) || Parent != TEXT("meridian_next_v2"))
		{
			return false;
		}
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances")})
		{
			const FRows *Existing = nullptr, *Layer = nullptr;
			if (!Report->TryGetArrayField(Key, Existing) || !Plan->TryGetArrayField(Key, Layer)
				|| Existing->IsEmpty() || Layer->IsEmpty()) { return false; }
		}
		const FRows* Bounds = nullptr;
		int32 Required = 0;
		if (!Plan->TryGetNumberField(TEXT("package_count"), Required) || Required < 1 ||
			!Plan->TryGetArrayField(TEXT("cuts"), Bounds) || !Numbers(Bounds, 3))
		{
			return false;
		}
		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, Required, Blocks, Ids, Extra)) { return false; }
		int32 Prior = 0;
		int32 Count = 0;
		for (int32 I = 0; I < Bounds->Num(); ++I)
		{
			int32 Limit = 0;
			if (!(*Bounds)[I]->TryGetNumber(Limit) || Limit < Prior || Limit > Extra.Num()) { return false; }
			if (I < Level) { Count = Limit; }
			Prior = Limit;
		}
		if (Prior != Extra.Num() || Count <= 0) { return false; }
		FRows Current = Report->GetArrayField(TEXT("instances"));
		if (!SpaceMeridianRenewal::Stage(Plan, Level, Ids, Current) ||
			!ConcourseFloors(Plan, Level, Ids, Current) || !FitSpans(Plan, Level, Ids, Current) ||
			!FitFixtures(Plan, Level, Ids, Current) || !FitGround(Plan, Level, Ids, Blocks) ||
			!FitTowerBases(Plan, Level, Ids, Blocks, Current, Extra)) { return false; }
		if (Level == 3 && Plan->HasField(TEXT("walkways")))
		{
			Streets = FSpaceQuarterWalks::Read(Plan);
			if (!Streets) { return false; }
		}
		// Retain the signed local field for the existing streets as well as
		// these additions. Only the site build uses the contours.
		for (const TCHAR* Name : { TEXT("wards"), TEXT("paving_profiles") })
		{
			const FRows* Values=nullptr;
			if (Plan->TryGetArrayField(Name,Values)) { Report->SetArrayField(Name,*Values); }
		}
		Lights = FSpaceQuarterLights::Read(Plan, Count);
		Extra.SetNum(Count, EAllowShrinking::No);
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Current.Append(MoveTemp(Extra));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Current));
		UE_LOG(LogTemp, Display, TEXT("[quarters] level=%d added=%d plots=%d markets=%d passages=%d crossings=%d"),
			Level, Count, Plan->GetIntegerField(TEXT("plots")), Plan->GetIntegerField(TEXT("markets")),
			Plan->GetIntegerField(TEXT("passages")), Plan->GetIntegerField(TEXT("crossings")));
		return true;
	}

	bool Requested()
	{
		// The published layout is part of Meridian NEXT, in the checks as in the game.
		// -NoMeridianQuarters shows the city beneath it, for comparison.
		return !FParse::Param(FCommandLine::Get(), TEXT("NoMeridianQuarters"));
	}

	bool Matches()
	{
		if (OnTrial()) { return true; }
		const FString Places = FPaths::ProjectContentDir() / TEXT("Places");
		FString Base, Layout;
		return FFileHelper::LoadFileToString(Base, *(Places / TEXT("meridian_next_v2.json"))) && Pinned(Base, SpaceQuarterStamp::Parent)
			&& FFileHelper::LoadFileToString(Layout, *(Places / TEXT("meridian_next_quarters_v1.json"))) && Pinned(Layout, SpaceQuarterStamp::Layout);
	}

	bool FullDistricts()
	{
		if (!Requested()) { return false; }
		int32 Level = 3;
		FParse::Value(FCommandLine::Get(), TEXT("MeridianQuarterLevel="), Level);
		return Level >= 3;
	}

	TSharedPtr<FSpaceQuarterLights> Apply(const FString& Name, const FString& Directory, const FString& Base,
		const FDoc& Report, TSharedPtr<FSpaceQuarterWalks>& Streets)
	{
		Streets.Reset();
		if (Name != TEXT("meridian_next_v2") || !Requested()) { return {}; }
		TSharedPtr<FSpaceQuarterLights> Lights;
		int32 Level = 3;
		FParse::Value(FCommandLine::Get(), TEXT("MeridianQuarterLevel="), Level);
		if (Level >= 3 && !OnTrial()) { SpaceMeridianEdge::Read(Directory, SpaceQuarterStamp::Layout); }
		if (Level > 0 && !Assemble(Directory, Base, Report, FMath::Min(Level, 3), Lights, Streets))
		{
			UE_LOG(LogTemp, Error, TEXT("[quarters] REFUSED: base, kit or layout mismatch. Keeping existing blocks."));
		}
		else if (Level >= 3 && !OnTrial())
		{
			SpaceMeridianMends::Add(Directory, SpaceQuarterStamp::Layout, Report);
			SpaceMeridianEdge::Apply(Report);
		}
		return Lights;
	}

	/**
	 * Loose street furniture is drawn while it covers about eight pixels at
	 * 1080p. The name rules in ASpaceSite keep a two metre reel with "quay" in
	 * its name for 18 km. -PriorStreetRange restores those distances.
	 */
	static void FitStreetRange(const FString& MeshPath, UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStreetRange"));
		// The land round the city: huts, beds and tools go when they are three pixels wide, the hedges, which stand in rows, at one.
		if (!bPrior && Shapes.GetStaticMesh() && SpaceMeridianEdge::Stands())
		{
			const double Wide = 2. * Shapes.GetStaticMesh()->GetBounds().SphereRadius;
			const bool bHedge = MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianGalleries/SM_mg39_v_"));
			if (bHedge || (Wide < 1600. && (MeshPath.StartsWith(TEXT("/Game/Art/Modular/EdgeYards/SM_ew03_")) || MeshPath.StartsWith(TEXT("/Game/Art/Modular/EdgeWorks/")))))
			{
				const double From = FMath::Clamp(Wide * (bHedge ? 900. : 300.), 20000., 400000.);
				Shapes.SetCullDistances(FMath::RoundToInt32(From), FMath::RoundToInt32(From * 1.35));
				Shapes.bCastFarShadow = false;
				if (Wide < 250.) { Shapes.bAffectDistanceFieldLighting = false; }
				return;
			}
		}
		const FString Head = TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_");
		if (bPrior || !Shapes.GetStaticMesh() || !MeshPath.StartsWith(Head)) { return; }
		static const TCHAR* const Loose[] = {
			TEXT("streetgoods_"), TEXT("streetlife_"), TEXT("verge_"), TEXT("quay_"), TEXT("square_"),
			TEXT("courtgarden_"), TEXT("kitchen_"), TEXT("wash_"), TEXT("salvage."), TEXT("teabreak."),
			TEXT("lathecart."), TEXT("porcelain."), TEXT("mender."), TEXT("roadster."),
			TEXT("rooflife_"), TEXT("wallfront_"), TEXT("plaza_") };
		const FString Name = MeshPath.Mid(Head.Len());
		// The windows of a whole wall and a whole roof belong to the building: they stay as long as it is more than a dot.
		if (Name.StartsWith(TEXT("wallfront_sides_")) || Name.StartsWith(TEXT("rooflife_deck_")))
		{
			Shapes.SetCullDistances(450000, 600000);
			Shapes.bCastFarShadow = false;
			return;
		}
		// The rooms of the guildhouses are seen only through their gates and windows.
		if (Name.StartsWith(TEXT("guildhall_")))
		{
			Shapes.SetCullDistances(60000, 80000);
			Shapes.bCastFarShadow = false;
			return;
		}
		bool bFits = false;
		for (const TCHAR* Key : Loose) { bFits |= Name.StartsWith(Key); }
		if (!bFits) { return; }
		// A part goes when it is about three pixels wide on a 1080p screen, so nothing
		// is seen to vanish: a 1.5 m trolley at 450 m, a 4 m canopy at 1.2 km.
		const double Across = 2. * Shapes.GetStaticMesh()->GetBounds().SphereRadius;
		const double Near = FMath::Clamp(Across * 300., 20000., 200000.);
		Shapes.SetCullDistances(FMath::RoundToInt32(Near), FMath::RoundToInt32(Near * 1.35));
		Shapes.bCastFarShadow = false;
		// Stalls, kitchens and roofs still take part in the bounced light.
		if (Across < 250.) { Shapes.bAffectDistanceFieldLighting = false; }
	}

	void Configure(const FString& MeshPath, UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		// The country's own trees round the city: just as the planet draws them, in their own bark and leaves, and never cut off.
		const bool bSways = MeshPath.StartsWith(TEXT("/Game/Planet/Wild/SM_Tree_"));
		if (bSways || MeshPath.StartsWith(TEXT("/Game/BlackAlder/")))
		{
			Shapes.EmptyOverrideMaterials();
			Shapes.SetCullDistances(0, 0);
			Shapes.SetCastShadow(true);
			Shapes.bCastFarShadow = false;
			Shapes.bUseAsOccluder = false;
			Shapes.bAffectDistanceFieldLighting = false;
			Shapes.bAffectDynamicIndirectLighting = false;
			// (The newer woods move in the wind, close by, by their own height.)
			Shapes.bEvaluateWorldPositionOffset = bSways;
			if (bSways && Shapes.GetStaticMesh())
			{
				Shapes.SetDefaultCustomPrimitiveDataFloat(0, static_cast<float>(Shapes.GetStaticMesh()->GetBounds().BoxExtent.Z * .02));
				Shapes.WorldPositionOffsetDisableDistance = 11000;
			}
			return;
		}
		FitStreetRange(MeshPath, Shapes);
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPodia/SM_urb_dense_midrise_row_48m.")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPodia/SM_rf3_cracker_monolith_150m.")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_cracker_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_office_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_hood_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_gardenhouse_")))
		{
			Shapes.SetCullDistances(1500000, 1800000);
			Shapes.SetCastShadow(Shapes.HasValidNaniteData());
			return;
		}
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPodia/SM_mc6_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPodia/SM_meridian_next_tower_")))
		{
			// This is a physical building. Fit only the material slots, keeping
			// the attached complex collision and the stock traversal settings.
			Shapes.SetCullDistances(1500000, 1800000);
			Shapes.SetCastShadow(Shapes.HasValidNaniteData());
			SpaceMeridianWindward::FitBays(Shapes);
			return;
		}
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianMerchants/SM_mk47_")))
		{
			// Stock sits inside the host shop's worktop or above the clear headroom.
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			Shapes.bAffectDistanceFieldLighting = false;
			if (MeshPath.EndsWith(TEXT("_vapor_broth")))
			{
				Shapes.SetCastShadow(false);
				if (FParse::Param(FCommandLine::Get(), TEXT("NoMerchantSteam")))
				{
					Shapes.SetVisibility(false);
				}
			}
			return;
		}
		const bool bTowerWindows = MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_upper_"));
		const bool bTowerDetail = bTowerWindows || MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_riser_"));
		const bool bPendant = MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_lot")) &&
			MeshPath.Contains(TEXT("_cord"));
		if (bTowerDetail || bPendant ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_wallfront_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_loft_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_sorting_")))
		{
			// Cladding and suspended fixtures have no walk surface. The host
			// supplies collision, and even the highest light needs a close pivot.
			if (bTowerDetail)
			{
				// Match the tower even when a family name contains a prop keyword.
				Shapes.SetCullDistances(1500000, 1800000);
				Shapes.SetCastShadow(Shapes.HasValidNaniteData());
				if (bTowerWindows) { SpaceMeridianWindward::FitBays(Shapes); }
			}
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			return;
		}
		const bool bWorksOverlay = MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_")) &&
			(MeshPath.EndsWith(TEXT("_grade")) || MeshPath.EndsWith(TEXT("_intake")) || MeshPath.EndsWith(TEXT("_diffuser")));
		if (bWorksOverlay || MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPaving/SM_")) ||
			(MeshPath.StartsWith(TEXT("/Game/Art/Modular/Exchange44/SM_ex44_")) && MeshPath.EndsWith(TEXT("_glass"))))
		{
			// Inlaid finishes ride above the original terrace. The exchange
			// glass is backed by the exact hull collision of its host.
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			Shapes.SetCastShadow(false);
			Shapes.bAffectDistanceFieldLighting = false;
			return;
		}
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_crown_")))
		{
			// Match the host tower's range. The roof assemblies have dedicated
			// collision and a separate section for the observation galleries.
			Shapes.SetCullDistances(1500000, 1800000);
			Shapes.SetCastShadow(Shapes.HasValidNaniteData());
			if (MeshPath.EndsWith(TEXT("_gallery")) || MeshPath.EndsWith(TEXT("_twins"))
				|| MeshPath.EndsWith(TEXT("_cascade")) || MeshPath.EndsWith(TEXT("_needle"))
				|| (MeshPath.Contains(TEXT("ub49_crown_row_")) && !MeshPath.EndsWith(TEXT("_kept"))))
			{
				SpaceMeridianWindward::FitBays(Shapes);
			}
		}
		else if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/CourtCity/SM_cc41_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianFrontage/SM_fr46_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianCorners/SM_cr48_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/StairCourt/SM_sc42_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianBeacons/SM_mb43_")))
		{
			// Only the window material is shared. These are real inhabited shells
			// with a walkable pavement, shops, roof and an explicit collision mesh.
			SpaceMeridianWindward::FitBays(Shapes);
		}
		else if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/NightLane/SM_nl41_")))
		{
			if (MeshPath.EndsWith(TEXT("_galley")) || MeshPath.EndsWith(TEXT("_silk")) ||
				MeshPath.EndsWith(TEXT("_arcade")) || MeshPath.EndsWith(TEXT("_balcony")))
			{
				SpaceMeridianWindward::FitBays(Shapes);
			}
			const bool bLetters = MeshPath.Contains(TEXT("/SM_nl41_word_"));
			const bool bFabric = MeshPath.Contains(TEXT("/SM_nl41_cape"));
			if (bLetters || bFabric || MeshPath.EndsWith(TEXT("_glass")))
			{
				Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Shapes.SetCanEverAffectNavigation(false);
				Shapes.bAffectDistanceFieldLighting = false;
				if (!bFabric) { Shapes.SetCastShadow(false); }
			}
		}
	}
}
