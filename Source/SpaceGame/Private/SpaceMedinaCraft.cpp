#include "SpaceMedinaCraft.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceCityInteriors.h"
#include "SpaceFacadeKit.h"
#include "SpaceKharisSigns.h"
#include "SpacePlaceLayer.h"

namespace MedinaCraft
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;
	using FBinding = FSpaceMedinaCraft::FBinding;

	static constexpr int32 Pieces = 64;
	static constexpr int32 Addresses = 1139;

	static bool SourceMatches(const FDoc& Report, const FDoc& Plan, const FString& SiteName, const FString& Manifest,
		const TCHAR* ExpectedSchema = TEXT("mos_karran_craft_v1"))
	{
		FString Schema, Site, Expected, Version;
		int32 Seed = 0, SourceSeed = 0;
		if (!Report || !Plan || !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != ExpectedSchema
			|| !Plan->TryGetStringField(TEXT("site"), Site) || Site != SiteName
			|| !Report->TryGetStringField(TEXT("version"), Version) || Version != TEXT("mos_karran_v4")
			|| !Plan->TryGetNumberField(TEXT("base_seed"), SourceSeed) || !Report->TryGetNumberField(TEXT("seed"), Seed)
			|| SourceSeed != Seed || !Plan->TryGetStringField(TEXT("interiors_sha1"), Expected))
		{
			return false;
		}
		// When the water-guild layer is enabled its loader already checked
		// these bytes. Reuse that exact hash, or verify an independent load.
		FString Known;
		if (Report->TryGetStringField(TEXT("medina_interiors_sha1"), Known))
		{
			return Known.Equals(Expected, ESearchCase::IgnoreCase);
		}
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Manifest)) { return false; }
		FSHAHash Actual;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Actual.Hash);
		return Actual.ToString().Equals(Expected, ESearchCase::IgnoreCase);
	}

	static bool CheckKit(const FDoc& Report, const FDoc& Plan, TArray<FString>& Parts, int32 Count = Pieces,
		const TCHAR* Prefix = TEXT("kh01_"), const TCHAR* Folder = TEXT("/Game/Art/Modular/KharisCraft/SM_"))
	{
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances")})
		{
			const FRows *A = nullptr, *B = nullptr;
			if (!Report->TryGetArrayField(Key, A) || !Plan->TryGetArrayField(Key, B) || B->IsEmpty())
			{
				return false;
			}
		}
		const FRows& Paths = Plan->GetArrayField(TEXT("blocks"));
		const FRows& Ids = Plan->GetArrayField(TEXT("block_part_ids"));
		const FRows* Required = nullptr;
		if (!Plan->TryGetArrayField(TEXT("required"), Required) || Paths.Num() != Count
			|| Ids.Num() != Count || Required->Num() != Count) { return false; }
		Parts.Reserve(Count);
		for (int32 I = 0; I < Count; ++I)
		{
			FString Id, Path, Package;
			if (!Ids[I]->TryGetString(Id) || !Id.StartsWith(Prefix) || Parts.Contains(Id)
				|| !Paths[I]->TryGetString(Path) || !(*Required)[I]->TryGetString(Package)
				|| Package != Folder + Id || Path != Package + TEXT(".SM_") + Id)
			{
				return false;
			}
			Parts.Add(MoveTemp(Id));
		}
		return true;
	}

	static bool CheckAnchors(const FDoc& Report, const FDoc& Plan)
	{
		const FRows* Anchors = nullptr;
		if (!Plan->TryGetArrayField(TEXT("anchors"), Anchors) || Anchors->IsEmpty()) { return false; }
		const FRows& Old = Report->GetArrayField(TEXT("instances"));
		const FRows& Ids = Report->GetArrayField(TEXT("block_part_ids"));
		for (const auto& Item : *Anchors)
		{
			const FRows *Row = nullptr, *Source = nullptr;
			int32 Index = INDEX_NONE, Model = INDEX_NONE;
			FString Part;
			if (!Item->TryGetArray(Row) || (Row->Num() != 6 && Row->Num() != 9) || !(*Row)[0]->TryGetNumber(Index)
				|| !(*Row)[1]->TryGetString(Part) || !Old.IsValidIndex(Index)
				|| !Old[Index]->TryGetArray(Source) || !Numbers(Source, Row->Num())
				|| !(*Source)[0]->TryGetNumber(Model) || !Ids.IsValidIndex(Model) || Ids[Model]->AsString() != Part)
			{
				return false;
			}
			// Some courtyard arches and stall canopies use a scaled kit.
			// Their trim is cut at the installed size, so verify the full transform.
			for (int32 D = 2; D < Row->Num(); ++D)
			{
				double V = 0.;
				if (!(*Row)[D]->TryGetNumber(V) || !FMath::IsFinite(V) || FMath::Abs(V - (*Source)[D]->AsNumber()) > .002)
				{
					return false;
				}
			}
		}
		return true;
	}

	static bool Bind(const FRows& Items, int32 Count, const TArray<FString>& Parts, TArray<FBinding>& Out, bool bPictures)
	{
		for (const auto& Item : Items)
		{
			const FRows* Row = nullptr;
			int32 Index = INDEX_NONE, Module = INDEX_NONE;
			FString Original;
			if (!Item->TryGetArray(Row) || Row->Num() != 3 || !(*Row)[0]->TryGetNumber(Index)
				|| Index < 0 || Index >= Count || !(*Row)[1]->TryGetString(Original)
				|| !(*Row)[2]->TryGetNumber(Module) || !Parts.IsValidIndex(Module)
				|| (bPictures ? !Original.StartsWith(TEXT("pp01_")) : Original != TEXT("arch_credenza_low"))
				|| Out.ContainsByPredicate([Index](const FBinding& Q){ return Q.Index == Index; }))
			{
				return false;
			}
			Out.Add(FBinding{Index, MoveTemp(Original), Parts[Module]});
		}
		return true;
	}

	static bool Furniture(const FDoc& Plan, const TArray<FString>& Parts, FSpaceMedinaCraft& Layer)
	{
		const FDoc* AddressesById = nullptr;
		if (!Plan->TryGetObjectField(TEXT("homes"), AddressesById) || (*AddressesById)->Values.Num() != Addresses)
		{
			return false;
		}
		Layer.Rooms.Reserve(Addresses);
		for (const auto& Pair : (*AddressesById)->Values)
		{
			const FDoc* Home = nullptr;
			const FRows *Survey = nullptr, *Fixed = nullptr, *Tables = nullptr, *Mounts = nullptr;
			FSpaceMedinaCraft::FRoom Room;
			if (!Pair.Value->TryGetObject(Home) || !(*Home)->TryGetArrayField(TEXT("survey"), Survey)
				|| !Numbers(Survey, 6) || !(*Home)->TryGetStringField(TEXT("shell"), Room.Shell)
				|| !(*Home)->TryGetArrayField(TEXT("fixed"), Fixed) || Fixed->Num() > 16
				|| !(*Home)->TryGetArrayField(TEXT("tables"), Tables) || !(*Home)->TryGetArrayField(TEXT("mounts"), Mounts)
				|| !(*Survey)[4]->TryGetNumber(Room.PropCount) || !(*Survey)[5]->TryGetNumber(Room.DetailCount)
				|| !Bind(*Tables, Room.PropCount, Parts, Room.Tables, false)
				|| !Bind(*Mounts, Room.DetailCount, Parts, Room.Mounts, true)) { return false; }
			Room.OriginM = FVector((*Survey)[0]->AsNumber(), (*Survey)[1]->AsNumber(), (*Survey)[2]->AsNumber());
			Room.Yaw = (*Survey)[3]->AsNumber();
			for (const auto& V : *Fixed)
			{
				const FRows* Row = nullptr;
				int32 Module = INDEX_NONE;
				if (!V->TryGetArray(Row) || !Numbers(Row, 6) || !(*Row)[0]->TryGetNumber(Module)
					|| !Parts.IsValidIndex(Module)) { return false; }
				const FVector XYZ((*Row)[1]->AsNumber(), (*Row)[2]->AsNumber(), (*Row)[3]->AsNumber());
				const double Width = (*Row)[5]->AsNumber();
				if (XYZ.GetAbsMax() > 28. || Width < .25 || Width > 1.85) { return false; }
				Room.Fixed.Add(FSpaceMedinaCraft::FFixed{Parts[Module], XYZ, (*Row)[4]->AsNumber(), Width});
			}
			Layer.Rooms.Add(FString(FStringView(Pair.Key)), MoveTemp(Room));
		}
		return true;
	}
	// Seven fittings carry words. With the quiet signs the rooms take their twins without words, where those are installed.
	static void Quieten(FSpaceMedinaCraft& Layer)
	{
		TMap<FString, FString> Twins;
		for (const TCHAR* Name : {TEXT("oasis"), TEXT("refuge"), TEXT("brass"), TEXT("notes"), TEXT("shifts"), TEXT("receiver"), TEXT("survey")})
		{
			const FString Twin = FString(TEXT("kh01_quiet_")) + Name;
			if (FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/KharisCraft/SM_") + Twin))
			{
				Twins.Add(FString(TEXT("kh01_")) + Name, Twin);
			}
		}
		int32 Changed = 0;
		const auto Swap = [&Twins, &Changed](FString& Part)
		{
			if (const FString* Twin = Twins.Find(Part)) { Part = *Twin; ++Changed; }
		};
		for (auto& Pair : Layer.Rooms)
		{
			for (auto& It : Pair.Value.Fixed) { Swap(It.Part); }
			for (auto& It : Pair.Value.Mounts) { Swap(It.Part); }
		}
		UE_LOG(LogTemp, Display, TEXT("[medina-craft] %d of 7 fittings without words, used %d times"), Twins.Num(), Changed);
	}

	// The placement row stays in the usual six-value layer format. Reuse
	// the measured anchor's uniform scale only after Resolve has verified
	// and remapped every package. Reject the whole addition on any mismatch.
	// Size of the original furnished hall above the foundation. Coordinates
	// of an elevation start at floor level, in the unit's right-handed frame.
	static bool FacadeSize(const FString& Model, FVector& HalfSize)
	{
		if (Model == TEXT("cdi2_interior_bounty_armory_guild_16m"))
		{
			HalfSize = FVector(8.0, 8.0, 8.0);
			return true;
		}
		if (Model == TEXT("cdi2_interior_ship_parts_garage_20m"))
		{
			HalfSize = FVector(10.0, 8.0, 8.0);
			return true;
		}
		if (Model == TEXT("cdi3_interior_blackmarket_smuggler_den_18m"))
		{
			HalfSize = FVector(9.0, 8.0, 8.0);
			return true;
		}
		if (Model == TEXT("cdi_interior_city_cantina_bar_16m"))
		{
			HalfSize = FVector(8.0, 8.0, 8.4);
			return true;
		}
		if (Model == TEXT("cdi_interior_industrial_dive_diner_16m"))
		{
			HalfSize = FVector(8.0, 7.0, 5.2);
			return true;
		}
		if (Model == TEXT("cdi_interior_medbay_clinic_16m"))
		{
			HalfSize = FVector(8.0, 8.0, 5.2);
			return true;
		}
		if (Model == TEXT("cdi_interior_tech_market_shop_16m"))
		{
			HalfSize = FVector(8.0, 7.0, 5.2);
			return true;
		}
		return false;
	}

	static bool FitFacades(const FDoc& Plan, const TArray<FString>& Parts, FRows& Extra)
	{
		const FRows& Anchors = Plan->GetArrayField(TEXT("anchors"));
		const FRows& Packages = Plan->GetArrayField(TEXT("required"));
		const FRows& Rows = Plan->GetArrayField(TEXT("instances"));
		const FRows* Mounts = nullptr;
		if (Anchors.Num() != SpaceFacadeKit::Hosts || !SpaceFacadeKit::Whole(Extra.Num())
			|| !Plan->TryGetArrayField(TEXT("mounts"), Mounts) || Mounts->Num() != Extra.Num())
		{
			return false;
		}
		for (int32 I = 0; I < Parts.Num(); ++I)
		{
			if (Parts[I] != SpaceFacadeKit::Names[I] || (I < SpaceFacadeKit::SolidModels
				&& !FPackageName::DoesPackageExist(Packages[I]->AsString()+TEXT("_c")))) { return false; }
		}
		TArray<FVector> Sizes;
		Sizes.Reserve(Anchors.Num());
		int32 Previous = INDEX_NONE;
		for (const auto& Item : Anchors)
		{
			const FRows& Host = Item->AsArray();
			FVector Size;
			int32 Index = INDEX_NONE;
			if (Host.Num() != 9 || !Host[0]->TryGetNumber(Index) || Index <= Previous
				|| Host[6]->AsNumber() != 0. || Host[7]->AsNumber() != 0.
				|| Host[8]->AsNumber() < .87 || Host[8]->AsNumber() > .97
				|| !FacadeSize(Host[1]->AsString(), Size)) { return false; }
			Previous = Index;
			Sizes.Add(Size);
		}
		int32 Last = INDEX_NONE, Bodies = 0;
		for (int32 J = 0; J < Extra.Num(); ++J)
		{
			const FRows* Mount = nullptr;
			const FRows& Row = Extra[J]->AsArray();
			const FRows& Original = Rows[J]->AsArray();
			int32 Parent = INDEX_NONE, Face = INDEX_NONE, Kind = INDEX_NONE;
			if (!(*Mounts)[J]->TryGetArray(Mount) || !Numbers(Mount, 5)
				|| !(*Mount)[0]->TryGetNumber(Parent) || !Anchors.IsValidIndex(Parent)
				|| (Parent != Last && Parent != Last + 1)
				|| !(*Mount)[1]->TryGetNumber(Face) || Face < 0 || Face > 3
				|| !Original[0]->TryGetNumber(Kind) || !Parts.IsValidIndex(Kind) || Original[1]->AsNumber() != 0.)
			{
				return false;
			}
			Last = Parent;
			Bodies += Kind < SpaceFacadeKit::SolidModels ? 1 : 0;
			const FRows& Host = Anchors[Parent]->AsArray();
			const FVector& Size = Sizes[Parent];
			const double HalfWidth = (Face % 2) ? Size.Y : Size.X;
			const double Depth = (Face % 2) ? Size.X : Size.Y;
			const double Lateral = (*Mount)[2]->AsNumber();
			const double Height = (*Mount)[3]->AsNumber();
			const double Offset = (*Mount)[4]->AsNumber();
			const double Scale = Host[8]->AsNumber();
			const double Bearing = Host[5]->AsNumber() + 90.*Face;
			const double A = FMath::DegreesToRadians(Bearing);
			const double C = FMath::Cos(A), S = FMath::Sin(A);
			const double X = (Row[2]->AsNumber() - Host[2]->AsNumber()) / Scale;
			const double Y = (Row[3]->AsNumber() - Host[3]->AsNumber()) / Scale;
			const double Z = (Row[4]->AsNumber() - Host[4]->AsNumber()) / Scale;
			if (FMath::Abs(Lateral) > HalfWidth + .001 || Offset < 0. || Offset > 2.001
				|| Height < -.77 || Height > Size.Z - .32
				|| FMath::Abs(FMath::FindDeltaAngleDegrees(Bearing, Row[5]->AsNumber())) > .002
				|| FMath::Abs(X*C + Y*S - Lateral) > .002 || FMath::Abs(Y*C - X*S + Depth + Offset) > .002
				|| FMath::Abs(Z - Height) > .002) { return false; }
			FRows Scaled = Row;
			Scaled.Add(MakeShared<FJsonValueNumber>(0.));
			Scaled.Add(MakeShared<FJsonValueNumber>(0.));
			Scaled.Add(MakeShared<FJsonValueNumber>(Scale));
			Extra[J] = MakeShared<FJsonValueArray>(MoveTemp(Scaled));
		}
		return Last + 1 == Anchors.Num() && Bodies == SpaceFacadeKit::SolidCount;
	}

	static void ApplyFacades(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_facades_v1.json");
		FDoc Plan;
		FString Text;
		FRows Blocks, Ids, Extra;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_facades_v1"))
			|| !CheckKit(Report, Plan, Parts, SpaceFacadeKit::Models, TEXT("kc01_"), TEXT("/Game/Art/Modular/KharisFacades/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, SpaceFacadeKit::Models, Blocks, Ids, Extra)
			|| !FitFacades(Plan, Parts, Extra))
		{
			UE_LOG(LogTemp, Error, TEXT("[kharis-facades] REFUSED: incompatible elevation survey or missing mesh. Keeping original storefronts"));
			return;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[kharis-facades] Applied %d models, %d fitted parts, %d with collision, %d occupied halls"),
			SpaceFacadeKit::Models, Extra.Num(), SpaceFacadeKit::SolidCount, SpaceFacadeKit::Hosts);
	}

	static bool FitWindworks(const FDoc& Plan, FRows& Extra)
	{
		const FRows& Anchors = Plan->GetArrayField(TEXT("anchors"));
		const FRows* Mounts = nullptr;
		if (!Plan->TryGetArrayField(TEXT("mounts"), Mounts) || !Numbers(Mounts, Extra.Num())) { return false; }
		for (int32 J = 0; J < Extra.Num(); ++J)
		{
			int32 Parent = INDEX_NONE;
			if (!(*Mounts)[J]->TryGetNumber(Parent) || !Anchors.IsValidIndex(Parent)) { return false; }
			const FRows& Seat = Anchors[Parent]->AsArray();
			const FRows& Row = Extra[J]->AsArray();
			const FString Host = Seat[1]->AsString();
			const bool bPier = Host == TEXT("fs_courtyard_arch_8m");
			const bool bDome = Host == TEXT("fs_roof_dome_4m");
			const double Scale = Seat.Num() == 9 ? Seat[8]->AsNumber() : 1.;
			if (Scale <= 0. || (Seat.Num() == 9 && (Seat[6]->AsNumber() != 0. || Seat[7]->AsNumber() != 0.)))
			{
				return false;
			}
			const double Bearing = Seat[5]->AsNumber();
			const double Angle = FMath::Abs(FMath::FindDeltaAngleDegrees(Bearing, Row[5]->AsNumber()));
			const double X = Row[2]->AsNumber() - Seat[2]->AsNumber();
			const double Y = Row[3]->AsNumber() - Seat[3]->AsNumber();
			if (FMath::Abs(Row[4]->AsNumber() - Seat[4]->AsNumber()) > .002
				|| (Angle > .002 && !((bPier || bDome) && FMath::Abs(Angle - 180.) < .002)
					&& !(bDome && FMath::Abs(Angle - 90.) < .002)))
			{
				return false;
			}
			if (bPier)
			{
				// Only the two measured pier centre lines are valid offsets.
				const double A = FMath::DegreesToRadians(Bearing);
				const double C = FMath::Cos(A), S = FMath::Sin(A);
				if (FMath::Abs(Y*C - X*S) > .002 || FMath::Abs(FMath::Abs(X*C + Y*S) - 3.375*Scale) > .002)
				{
					return false;
				}
			}
			else if (FMath::Abs(X) > .002 || FMath::Abs(Y) > .002) { return false; }
			if (Scale != 1.)
			{
				FRows Scaled = Row;
				Scaled.Add(MakeShared<FJsonValueNumber>(0.));
				Scaled.Add(MakeShared<FJsonValueNumber>(0.));
				Scaled.Add(MakeShared<FJsonValueNumber>(Scale));
				Extra[J] = MakeShared<FJsonValueArray>(MoveTemp(Scaled));
			}
		}
		return true;
	}

	static void ApplyWindworks(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_windworks_v1.json");
		constexpr int32 Count = 18;
		FDoc Plan;
		FString Text;
		FRows Blocks, Ids, Extra;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_windworks_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("kw01_"), TEXT("/Game/Art/Modular/KharisWindworks/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Extra)
			|| !FitWindworks(Plan, Extra))
		{
			UE_LOG(LogTemp, Error, TEXT("[kharis-windworks] REFUSED: incomplete kit or stale survey. Keeping the Medina craft layer"));
			return;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[kharis-windworks] Applied %d meshes, %d fittings, %d verified hosts"),
			Count, Extra.Num(), Plan->GetArrayField(TEXT("anchors")).Num());
	}

	static bool AcceptsStreetPart(const FString& Part, const FString& Host)
	{
		if (Part == TEXT("kt01_harp") || Part == TEXT("kt01_vane") || Part == TEXT("kt01_span") || Part == TEXT("kt01_pocket"))
		{
			return Host == TEXT("fs_street_lantern_post");
		}
		if (Part == TEXT("kt01_iris") || Part == TEXT("kt01_lattice")) { return Host == TEXT("fs_int_floor_4m"); }
		if (Part == TEXT("kt01_basin")) { return Host == TEXT("mkf_civic_planter_bench_4m"); }
		if (Part == TEXT("kt01_rain") || Part == TEXT("kt01_cistern") || Part == TEXT("kt01_scuppers"))
		{
			return Host == TEXT("fs_curved_bay_4m");
		}
		if (Part == TEXT("kt01_dyer") || Part == TEXT("kt01_spring") || Part == TEXT("kt01_winding"))
		{
			return Host == TEXT("fs_wall_adobe_4m");
		}
		return Host == TEXT("fs_awning_canopy_4m") &&
			(Part == TEXT("kt01_spill") || Part == TEXT("kt01_lapis") || Part == TEXT("kt01_madder"));
	}

	// The two survey anchors of a stay may have different yaws, base
	// heights and scales. The second one must still be a structural host.
	static bool StreetWall(const FString& Host)
	{
		return Host == TEXT("fs_wall_adobe_4m") || Host == TEXT("fs_wall_corrugated_4m")
			|| Host == TEXT("fs_corner_buttress_4m") || Host == TEXT("fs_curved_bay_4m")
			|| Host == TEXT("fs_roof_terrace_4m") || Host == TEXT("fs_roof_corrugated_shed_4m")
			|| Host == TEXT("fs_roof_dome_4m") || Host == TEXT("sh2_salvage_dome_roof_4m")
			|| Host == TEXT("fs_courtyard_arch_8m") || Host == TEXT("sh2_cantilever_balcony_wall_4m")
			|| Host == TEXT("kwg_wall_corner_bastion_16m") || Host == TEXT("kwg_wall_attached_slum_shanties_16m");
	}

	static bool FitStreet(const FDoc& Plan, const TArray<FString>& Parts, FRows& Extra)
	{
		const FRows& Anchors = Plan->GetArrayField(TEXT("anchors"));
		const FRows& Source = Plan->GetArrayField(TEXT("instances"));
		const FRows* Mounts = nullptr;
		if (!Plan->TryGetArrayField(TEXT("mounts"), Mounts) || Mounts->Num() != Extra.Num()
			|| Extra.Num() != Source.Num() || Extra.Num() != 2304) { return false; }
		int32 OpenSocket = INDEX_NONE;
		FVector Eye = FVector::ZeroVector;
		double Axis = 0.;
		for (int32 J = 0; J < Extra.Num(); ++J)
		{
			const FRows* Mount = nullptr;
			int32 OwnerIndex = INDEX_NONE, MateIndex = INDEX_NONE, Module = INDEX_NONE;
			if (!(*Mounts)[J]->TryGetArray(Mount) || !Numbers(Mount, 4)
				|| !(*Mount)[0]->TryGetNumber(OwnerIndex) || !Anchors.IsValidIndex(OwnerIndex)
				|| !(*Mount)[1]->TryGetNumber(MateIndex) || (MateIndex != INDEX_NONE && !Anchors.IsValidIndex(MateIndex))
				|| !Source[J]->AsArray()[0]->TryGetNumber(Module) || !Parts.IsValidIndex(Module))
			{
				return false;
			}
			const FRows& Base = Anchors[OwnerIndex]->AsArray();
			const FString Host = Base[1]->AsString();
			const FString& Part = Parts[Module];
			const FRows& Row = Extra[J]->AsArray();
			const double Scale = (*Mount)[3]->AsNumber();
			const double ParentScale = Base.Num() == 9 ? Base[8]->AsNumber() : 1.;
			const double Pitch = (*Mount)[2]->AsNumber();
			const double Yaw = Row[5]->AsNumber();
			const FVector P(Row[2]->AsNumber(), Row[3]->AsNumber(), Row[4]->AsNumber());
			const FVector Origin(Base[2]->AsNumber(), Base[3]->AsNumber(), Base[4]->AsNumber());
			if (Scale < .69 || Scale > 1.35 || ParentScale <= 0.
				|| (Base.Num() == 9 && (Base[6]->AsNumber() != 0. || Base[7]->AsNumber() != 0.)))
			{
				return false;
			}
			// Every cable follows its own clutch. The socket can swivel up to
			// the outer detent while its eye stays fixed in site coordinates.
			if (OpenSocket != INDEX_NONE)
			{
				const bool bStay = Part == TEXT("kt01_pin") || Part == TEXT("kt01_link") || Part == TEXT("kt01_stay")
					|| Part == TEXT("kt01_beam") || Part == TEXT("kt01_outrigger") || Part == TEXT("kt01_yard");
				if (!bStay || OwnerIndex != OpenSocket || MateIndex == INDEX_NONE || !P.Equals(Eye,.002)
					|| !StreetWall(Anchors[MateIndex]->AsArray()[1]->AsString()) || FMath::Abs(Pitch) > 35.01
					|| FMath::Abs(FMath::FindDeltaAngleDegrees(Axis, Yaw)) > 72.01) { return false; }
				OpenSocket = INDEX_NONE;
			}
			else
			{
				if (Pitch != 0. || FMath::Abs(Scale - ParentScale) > .00001) { return false; }
				const double Angle = FMath::Abs(FMath::FindDeltaAngleDegrees(Base[5]->AsNumber(), Yaw));
				if (Part == TEXT("kt01_pulley") || Part == TEXT("kt01_journal"))
				{
					const double A = FMath::DegreesToRadians(Yaw);
					const FVector Out(FMath::Cos(A), FMath::Sin(A), 0.);
					const FVector Delta = (P - Origin) / Scale;
					if (Host != TEXT("sh2_multilayer_catenary_canopy_8m")
						|| (Angle > .002 && FMath::Abs(Angle - 180.) > .002)
						|| FMath::Abs(FVector::DotProduct(Delta, Out) - 3.884) > .002
						|| FMath::Abs(FMath::Abs(Delta.Y*Out.X - Delta.X*Out.Y) - 1.75) > .002
						|| FMath::Abs(Delta.Z - 3.95) > .002) { return false; }
					if (MateIndex == INDEX_NONE)
					{
						OpenSocket = OwnerIndex;
						Eye = P + (Out*.185 + FVector::UpVector*.42)*Scale;
						Axis = Yaw;
					}
					else if (Part != TEXT("kt01_pulley") ||
						Anchors[MateIndex]->AsArray()[1]->AsString() != TEXT("fs_street_lantern_post")) { return false; }
				}
				else if (!AcceptsStreetPart(Part, Host) || !P.Equals(Origin,.002) || Angle > .002 || MateIndex != INDEX_NONE)
				{
					return false;
				}
			}
			if (Pitch != 0. || Scale != 1.)
			{
				FRows Posed = Row;
				Posed.Add(MakeShared<FJsonValueNumber>(Pitch));
				Posed.Add(MakeShared<FJsonValueNumber>(0.));
				Posed.Add(MakeShared<FJsonValueNumber>(Scale));
				Extra[J] = MakeShared<FJsonValueArray>(MoveTemp(Posed));
			}
		}
		return OpenSocket == INDEX_NONE;
	}

	static void ApplyStreet(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		constexpr int32 Count = 24;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_street_v1.json");
		FDoc Plan;
		FString Text;
		FRows Blocks, Ids, Extra;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_street_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("kt01_"), TEXT("/Game/Art/Modular/KharisStreet/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Extra)
			|| !FitStreet(Plan, Parts, Extra))
		{
			UE_LOG(LogTemp, Error, TEXT("[kharis-street] REFUSED: incomplete kit or stale survey. Keeping existing street"));
			return;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[kharis-street] Applied %d meshes, %d fittings, %d verified hosts"),
			Count, Extra.Num(), Plan->GetArrayField(TEXT("anchors")).Num());
	}

	// Every tower is self supporting once mounted. No visual or physical part
	// is inserted until all anchors and collision packages have been checked.
	static bool FitsSkyline(const FDoc& Plan, const TArray<FString>& Parts)
	{
		const FRows& Anchors = Plan->GetArrayField(TEXT("anchors"));
		const FRows& Rows = Plan->GetArrayField(TEXT("instances"));
		if (Rows.Num() != Anchors.Num()) { return false; }
		for (const auto& Package : Plan->GetArrayField(TEXT("required")))
		{
			if (!FPackageName::DoesPackageExist(Package->AsString() + TEXT("_c"))) { return false; }
		}
		TSet<int32> Used;
		TSet<FString> Seen;
		for (int32 J = 0; J < Rows.Num(); ++J)
		{
			const FRows& Seat = Anchors[J]->AsArray();
			const FRows& Row = Rows[J]->AsArray();
			int32 Parent = INDEX_NONE, Slot = INDEX_NONE;
			if (!Seat[0]->TryGetNumber(Parent) || Used.Contains(Parent) || !Row[0]->TryGetNumber(Slot)
				|| !Parts.IsValidIndex(Slot) || FMath::Abs(Row[2]->AsNumber() - Seat[2]->AsNumber()) > .002
				|| FMath::Abs(Row[3]->AsNumber() - Seat[3]->AsNumber()) > .002
				|| FMath::Abs(Row[5]->AsNumber() - Seat[5]->AsNumber()) > .002
				|| (Seat.Num() == 9 && (Seat[6]->AsNumber() != 0. || Seat[7]->AsNumber() != 0.))) { return false; }
			const FString Host = Seat[1]->AsString();
			const FString& Part = Parts[Slot];
			const double Scale = Seat.Num() == 9 ? Seat[8]->AsNumber() : 1.;
			double Level = 0.;
			if (Part == TEXT("ksky_dockmaster") && Parent == 64 && Host == TEXT("sh2_atmo_condenser_spire_32m"))
			{
				Level = 30.31;
			}
			else if (Part == TEXT("ksky_cistern") && Parent == 123 && Host == TEXT("sh3_windcatcher_adobe_tower_16m"))
			{
				Level = 32.17;
			}
			else if (Part == TEXT("ksky_bazaar") && Parent == 181 && Host == TEXT("fs_roof_dome_4m"))
			{
				Level = 25.14;
			}
			else if ((Part == TEXT("ksky_gate") || Part == TEXT("ksky_post"))
				&& Host == TEXT("kwg_wall_corner_bastion_16m") && Scale == 1.)
			{
				Level = Seat[4]->AsNumber() + 11.48;
			}
			else if ((Part == TEXT("ksky_windmill") || Part == TEXT("ksky_kiln") || Part == TEXT("ksky_dryer")
				|| Part == TEXT("ksky_tall_dryer") || Part == TEXT("ksky_still"))
				&& Host == TEXT("fs_roof_dome_4m") && Scale >= 1.05 && Scale <= 1.3)
			{
				Level = Seat[4]->AsNumber() + 1.635 * Scale;
			}
			else { return false; }
			if (FMath::Abs(Row[4]->AsNumber() - Level) > .002) { return false; }
			Used.Add(Parent);
			Seen.Add(Part);
		}
		return Seen.Num() == Parts.Num();
	}

	static bool ApplySkyline(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_skyline_v1.json");
		constexpr int32 Count = 10;
		FDoc Plan;
		FString Text;
		FRows Blocks, Ids, Extra;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_skyline_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("ksky_"), TEXT("/Game/Art/Modular/KharisSkyline/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Extra)
			|| !FitsSkyline(Plan, Parts))
		{
			UE_LOG(LogTemp, Error, TEXT("[kharis-skyline] REFUSED: incomplete kit or stale survey"));
			return false;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[kharis-skyline] Applied %d mesh pairs on %d verified roofs"), Count, Extra.Num());
		return true;
	}

	// Replace the complete wall at the existing instance only after every
	// window has an exact match. These pieces contain the original collider.
	static bool ApplyWindows(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		constexpr int32 Count = 9;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_windows_v1.json");
		FString Text;
		FDoc Plan;
		FRows Blocks, Ids, Insert;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_windows_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("ksw_"), TEXT("/Game/Art/Modular/KharisWindows/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Insert)) { return false; }
		for (const auto& Package : Plan->GetArrayField(TEXT("required")))
		{
			if (!FPackageName::DoesPackageExist(Package->AsString()+TEXT("_c"))) { return false; }
		}
		const FRows& Seats = Plan->GetArrayField(TEXT("anchors"));
		if (Seats.Num()!=Insert.Num()) { return false; }
		FRows Rows = Report->GetArrayField(TEXT("instances"));
		const FString Host = TEXT("fs_wall_window_shutter_4m");
		const int32 Slot = Ids.IndexOfByPredicate([&Host](const auto& V){ return V->AsString()==Host; });
		if (Slot == INDEX_NONE) { return false; }
		int32 At = 0;
		TSet<int32> Seen;
		for (int32 I=0; I<Rows.Num(); ++I)
		{
			const FRows* Old = nullptr;
			int32 Mesh = INDEX_NONE;
			if (!Rows[I]->TryGetArray(Old) || Old->IsEmpty() || !(*Old)[0]->TryGetNumber(Mesh)) { return false; }
			if (Mesh!=Slot) { continue; }
			if (!Seats.IsValidIndex(At) || Old->Num()!=6) { return false; }
			const FRows& Seat = Seats[At]->AsArray();
			const FRows& NewRow = Insert[At]->AsArray();
			int32 Anchor = INDEX_NONE, NewSlot = INDEX_NONE;
			if (!Seat[0]->TryGetNumber(Anchor) || Anchor!=I || Seat[1]->AsString()!=Host
				|| !NewRow[0]->TryGetNumber(NewSlot) || !Ids.IsValidIndex(NewSlot)
				|| !Ids[NewSlot]->AsString().EndsWith(TEXT("_window_shutter"))) { return false; }
			for (int32 K=1; K<6; ++K)
			{
				if (NewRow[K]->AsNumber()!=(*Old)[K]->AsNumber()) { return false; }
			}
			Seen.Add(NewSlot);
			Rows[I]=Insert[At++];
		}
		if (At!=Insert.Num() || Seen.Num()!=Count) { return false; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Rows));
		UE_LOG(LogTemp, Display, TEXT("[kharis-windows] Replaced %d shutters with %d fitted mesh pairs"), At, Count);
		return true;
	}

	// Only the mesh changes. Retain each source row including its palette,
	// tier, yaw and optional non-unit scale. Other roof-mounted works resolve
	// first against their original hosts. Publish the revision atomically.
	static bool ApplyEaves(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		constexpr int32 Count = 24;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_eaves_v1.json");
		FString Text;
		FDoc Plan;
		FRows Blocks, Ids, Insert;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_eaves_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("ke01_roof_"), TEXT("/Game/Art/Modular/KharisEaves/SM_"))
			|| !CheckAnchors(Report, Plan) || Plan->GetArrayField(TEXT("anchors")).Num()!=1918
			|| !Resolve(Report, Plan, Count, Blocks, Ids, Insert) || Insert.Num()!=2797) { return false; }
		for (const auto& Package : Plan->GetArrayField(TEXT("required")))
		{
			if (!FPackageName::DoesPackageExist(Package->AsString()+TEXT("_c"))) { return false; }
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Insert);
		UE_LOG(LogTemp, Display, TEXT("[kharis-eaves] Fitted %d roof supports using %d mesh pairs"), Insert.Num(), Count);
		return true;
	}

	static bool ApplyRoofs(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		constexpr int32 Count = 14;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_roofs_v1.json");
		FString Text;
		FDoc Plan;
		FRows Blocks, Ids, Insert;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_roofs_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("krf_roof_"), TEXT("/Game/Art/Modular/KharisRoofs/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Insert)) { return false; }
		for (const auto& Package : Plan->GetArrayField(TEXT("required")))
		{
			if (!FPackageName::DoesPackageExist(Package->AsString()+TEXT("_c"))) { return false; }
		}
		const FRows& Seats = Plan->GetArrayField(TEXT("anchors"));
		if (Seats.Num() != Insert.Num()) { return false; }
		FRows Rows = Report->GetArrayField(TEXT("instances"));
		TSet<int32> Seen;
		int32 Previous = INDEX_NONE;
		for (int32 I=0; I<Seats.Num(); ++I)
		{
			const FRows& Seat = Seats[I]->AsArray();
			const FRows& NewRow = Insert[I]->AsArray();
			int32 Anchor = INDEX_NONE, NewSlot = INDEX_NONE;
			if (!Seat[0]->TryGetNumber(Anchor) || Anchor <= Previous || Seat[1]->AsString() != TEXT("fs_roof_dome_4m")
				|| !NewRow[0]->TryGetNumber(NewSlot) || !Ids.IsValidIndex(NewSlot)
				|| !Ids[NewSlot]->AsString().StartsWith(TEXT("krf_roof_"))) { return false; }
			Previous = Anchor;
			const FRows& Old = Rows[Anchor]->AsArray();
			for (int32 K=1; K<6; ++K)
			{
				if (NewRow[K]->AsNumber() != Old[K]->AsNumber()) { return false; }
			}
			if (Old.Num() == 9 && (Old[6]->AsNumber()!=0. || Old[7]->AsNumber()!=0. || Old[8]->AsNumber()<=0.)) { return false; }
			Seen.Add(NewSlot);
			FRows Replacement = Old;
			Replacement[0] = NewRow[0];
			Rows[Anchor] = MakeShared<FJsonValueArray>(MoveTemp(Replacement));
		}
		if (Seen.Num() != Count) { return false; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Rows));
		UE_LOG(LogTemp, Display, TEXT("[kharis-roofs] Fitted %d replacements using %d mesh pairs"), Seats.Num(), Count);
		return true;
	}

	// Keep the existing terrace numbers outside the surveyed cut and fill.
	// Freeze the old caravan file as its workyards are placed after the site.
	static bool FitsFringe(const FDoc& Report, const FDoc& Plan)
	{
		FString Expected;
		TArray<uint8> Bytes;
		if (!Plan->TryGetStringField(TEXT("caravan_sha1"), Expected)
			|| !FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir() / TEXT("Data/Caravan.json"))))
		{
			return false;
		}
		FSHAHash Actual;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Actual.Hash);
		if (!Actual.ToString().Equals(Expected, ESearchCase::IgnoreCase)) { return false; }
		for (const auto& Package : Plan->GetArrayField(TEXT("required")))
		{
			if (!FPackageName::DoesPackageExist(Package->AsString() + TEXT("_c"))) { return false; }
		}
		const FRows& Rows = Plan->GetArrayField(TEXT("instances"));
		if (Plan->GetArrayField(TEXT("anchors")).Num() != 24 || Rows.Num() != 237) { return false; }
		// Resolve already checked every slot and the six finite numbers.
		for (const auto& Entry : Rows)
		{
			const FRows& Row = Entry->AsArray();
			const double R2 = FMath::Square(Row[2]->AsNumber()) + FMath::Square(Row[3]->AsNumber());
			if (Row[1]->AsNumber() != 0. || R2 < 336.*336. || R2 > 516.*516.
				|| Row[4]->AsNumber() < 0. || Row[4]->AsNumber() > 19. || FMath::Abs(Row[5]->AsNumber()) > 360.)
			{
				return false;
			}
		}
		const FDoc* Field = nullptr;
		const FRows *Heights = nullptr, *Weights = nullptr, *Changes = nullptr;
		constexpr int32 Width = 401;
		int32 W = 0, H = 0;
		double Pitch = 0., X = 0., Y = 0., Datum = 0., Inside = 0.;
		if (!Report->TryGetObjectField(TEXT("terrace_field"), Field) || !Field || !Field->IsValid()
			|| !(*Field)->TryGetNumberField(TEXT("grid_w"), W) || W != Width
			|| !(*Field)->TryGetNumberField(TEXT("grid_h"), H) || H != Width
			|| !(*Field)->TryGetNumberField(TEXT("grid_res_m"), Pitch) || Pitch != 4.
			|| !(*Field)->TryGetNumberField(TEXT("origin_x_m"), X) || X != -800.
			|| !(*Field)->TryGetNumberField(TEXT("origin_y_m"), Y) || Y != -800.
			|| !(*Field)->TryGetNumberField(TEXT("datum_z_m"), Datum) || Datum != 0.
			|| !(*Field)->TryGetNumberField(TEXT("inner_radius_m"), Inside) || Inside != 560.
			|| !(*Field)->TryGetArrayField(TEXT("heights_m"), Heights) || Heights->Num() != W * H
			|| !(*Field)->TryGetArrayField(TEXT("weights"), Weights) || Weights->Num() != W * H
			|| !Plan->TryGetArrayField(TEXT("changes"), Changes) || Changes->Num() != 6671)
		{
			return false;
		}
		int32 Last = INDEX_NONE;
		for (const auto& Edit : *Changes)
		{
			const FRows* Values = nullptr;
			int32 Index = INDEX_NONE;
			double Z = 0., Weight = 0.;
			if (!Edit->TryGetArray(Values) || !Numbers(Values, 3) || !(*Values)[0]->TryGetNumber(Index)
				|| (*Values)[0]->AsNumber() != Index || Index <= Last || !Heights->IsValidIndex(Index) || !(*Heights)[Index]->TryGetNumber(Z)
				|| !(*Weights)[Index]->TryGetNumber(Weight) || Weight != 255.
				|| FMath::Abs(Z - (*Values)[1]->AsNumber()) > .00001
				|| FMath::Abs((*Values)[2]->AsNumber() - Z) > 2.9)
			{
				return false;
			}
			const double R2 = FMath::Square(X + (Index % W) * Pitch) + FMath::Square(Y + (Index / W) * Pitch);
			if (R2 < 328.*328. || R2 > 536.*536.) { return false; }
			Last = Index;
		}
		return true;
	}

	static bool ApplyFringe(const FString& Name, const FString& Manifest, const FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_fringe_v1.json");
		constexpr int32 Count = 18;
		FDoc Plan;
		FString Text;
		FRows Blocks, Ids, Extra;
		TArray<FString> Parts;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !SourceMatches(Report, Plan, Name, Manifest, TEXT("mos_karran_fringe_v1"))
			|| !CheckKit(Report, Plan, Parts, Count, TEXT("kf01_"), TEXT("/Game/Art/Modular/KharisFringe/SM_"))
			|| !CheckAnchors(Report, Plan) || !Resolve(Report, Plan, Count, Blocks, Ids, Extra)
			|| !FitsFringe(Report, Plan))
		{
			UE_LOG(LogTemp, Error, TEXT("[kharis-fringe] REFUSED: stale survey or missing kit. Keeping the original approaches"));
			return false;
		}
		// Shallow-copy one row of shared values. Change only verified samples.
		// The site, rendered terrain, and movement use the same field.
		const FDoc Field = Report->GetObjectField(TEXT("terrace_field"));
		FRows Heights = Field->GetArrayField(TEXT("heights_m"));
		const FRows& Changes = Plan->GetArrayField(TEXT("changes"));
		for (const auto& Edit : Changes)
		{
			const FRows& Row = Edit->AsArray();
			Heights[static_cast<int32>(Row[0]->AsNumber())] = Row[2];
		}
		Field->SetArrayField(TEXT("heights_m"), MoveTemp(Heights));
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[kharis-fringe] Applied %d pairs, %d placements, %d local height edits"),
			Count, Extra.Num(), Changes.Num());
		return true;
	}
}

TSharedPtr<FSpaceMedinaCraft> FSpaceMedinaCraft::Apply(const FString& Name, const TSharedPtr<FJsonObject>& Report)
{
	using namespace SpacePlaceLayer;
	if (Name != TEXT("mos_karran_v2") || !Report || !Report->HasTypedField<EJson::Array>(TEXT("medina_fitted_towers"))
		|| FParse::Param(FCommandLine::Get(), TEXT("NoMedinaCraft"))) { return nullptr; }
	const FString Manifest = FSpaceCityInteriorManifest::ResolveSidecarPath(Name);
	const FString File = FPaths::GetPath(Manifest) / TEXT("mos_karran_craft_v1.json");
	TSharedPtr<FSpaceMedinaCraft> Layer = MakeShared<FSpaceMedinaCraft>();
	FDoc Plan;
	FString Text;
	FRows Blocks, Ids, Extra;
	TArray<FString> Parts;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
		|| !MedinaCraft::SourceMatches(Report, Plan, Name, Manifest)
		|| !MedinaCraft::CheckKit(Report, Plan, Parts) || !MedinaCraft::CheckAnchors(Report, Plan)
		|| !MedinaCraft::Furniture(Plan, Parts, *Layer) || !Resolve(Report, Plan, MedinaCraft::Pieces, Blocks, Ids, Extra))
	{
		UE_LOG(LogTemp, Error, TEXT("[medina-craft] REFUSED: incomplete or stale craft layer. Keeping the existing architecture"));
		return nullptr;
	}
	if (SpaceKharisSigns::Quiet()) { MedinaCraft::Quieten(*Layer); }
	Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
	Append(Report, TEXT("instances"), Extra);
	UE_LOG(LogTemp, Display, TEXT("[medina-craft] %d static pieces, %d street fittings, %d interiors"),
		MedinaCraft::Pieces, Extra.Num(), Layer->Rooms.Num());
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisWindworks")))
	{
		MedinaCraft::ApplyWindworks(Name, Manifest, Report);
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisStreet")))
	{
		MedinaCraft::ApplyStreet(Name, Manifest, Report);
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisSkyline")))
	{
		Layer->bSkyline = MedinaCraft::ApplySkyline(Name, Manifest, Report);
		Layer->bLongShells = Layer->bSkyline && FParse::Param(FCommandLine::Get(), TEXT("KharisShells"));
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisWindows")) && !MedinaCraft::ApplyWindows(Name, Manifest, Report))
	{
		UE_LOG(LogTemp, Error, TEXT("[kharis-windows] REFUSED: incompatible window plan or kit. Keeping old walls"));
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisRoofs")) && !MedinaCraft::ApplyRoofs(Name, Manifest, Report))
	{
		UE_LOG(LogTemp, Error, TEXT("[kharis-roofs] REFUSED: incompatible roof plan or mesh pair. Keeping the original domes"));
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisEaves")) && !MedinaCraft::ApplyEaves(Name, Manifest, Report))
	{
		UE_LOG(LogTemp, Error, TEXT("[kharis-eaves] REFUSED: stale opening survey or missing supports. Keeping original slabs"));
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisFringe")))
	{
		Layer->bFringe = MedinaCraft::ApplyFringe(Name, Manifest, Report);
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("KharisFacades")))
	{
		MedinaCraft::ApplyFacades(Name, Manifest, Report);
	}
	return Layer;
}

const FSpaceMedinaCraft::FRoom* FSpaceMedinaCraft::Match(const FSpaceCityBuildingInterior& Unit) const
{
	const FRoom* Fitted = Rooms.Find(Unit.BuildingId);
	if (!Fitted || Unit.ShellPartId != Fitted->Shell || !Unit.bHasLocalOrigin
		|| !Unit.LocalOriginM.Equals(Fitted->OriginM, .002) || FMath::Abs(FMath::FindDeltaAngleDegrees(Unit.YawDeg, Fitted->Yaw)) > .005
		|| Unit.ArchDetails.Num() != Fitted->DetailCount || Unit.Props.Num() != Fitted->PropCount) { return nullptr; }
	return Fitted;
}

const FString* FSpaceMedinaCraft::FRoom::Picture(int32 Index, const FString& Material) const
{
	for (const auto& It : Mounts) { if (It.Index == Index && It.Original == Material) { return &It.Part; } }
	return nullptr;
}

const FString* FSpaceMedinaCraft::FRoom::Tabletop(int32 Index, const FString& Part) const
{
	for (const auto& It : Tables) { if (It.Index == Index && It.Original == Part) { return &It.Part; } }
	return nullptr;
}
