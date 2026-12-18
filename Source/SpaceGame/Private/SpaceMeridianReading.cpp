#include "SpaceMeridianReading.h"

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceMeridianArchive.h"
#include "SpacePlaceLayer.h"

namespace SpaceMeridianReading
{
	using namespace SpacePlaceLayer;

	FString AssetPath(int32 Index)
	{
		check(Index >= 0 && Index < Count);
		return FString::Printf(TEXT("/Game/Art/Modular/MeridianFinishes/Reading/SM_%s.SM_%s"),
			Modules[Index], Modules[Index]);
	}

	const FDiffuser& Lens(int32 Index)
	{
		// The emitting planes are 24 mm forward of the corresponding
		// opal faces. Keep the plan matched to the kit on disk.
		static const FDiffuser Shapes[] = {
			{{422.491, 919.661, 16.323}, {0., -.5665935, -.8239975}, {1., 0., 0.}, .824, .233, 1610., 5.32, false},
			{{421.113, 917.562, 16.569}, {.6273083, .5263935, -.5739287}, {-.6428015, .7660328, 0.}, 1.024, .209, 2620., 5.43, true},
			{{422.029, 910.816, 16.324}, {-.617927, 0., -.7862355}, {0., 1., 0.}, 1.794, .245, 3060., 3.817, false},
			{{419.416, 910.373, 20.039}, {-.5101741, 0., -.8600712}, {0., 1., 0.}, 7.684, .193, 15840., 7.986, false},
			{{438.73748, 908.39637, 19.268}, {-.3328387, -.4934519, -.8035693}, {.8290376, -.5591929, 0.}, 3.412, .222, 6910., 4.597, false}
		};
		static_assert(UE_ARRAY_COUNT(Shapes) == LightCount);
		check(Index >= 0 && Index < LightCount);
		return Shapes[Index];
	}

	static bool MatchVector(const FDoc& Object, const TCHAR* Key, const FVector& Wanted)
	{
		const FRows* Row = nullptr;
		return Object->TryGetArrayField(Key, Row) && Numbers(Row, 3) &&
			FVector((*Row)[0]->AsNumber(), (*Row)[1]->AsNumber(), (*Row)[2]->AsNumber()).Equals(Wanted, .00001);
	}

	static bool MatchNumber(const FDoc& Object, const TCHAR* Key, double Wanted)
	{
		double Value = 0.;
		return Object->TryGetNumberField(Key, Value) && FMath::IsFinite(Value) && FMath::Abs(Value - Wanted) < .00001;
	}

	static bool FittedLight(const TSharedPtr<FJsonValue>& Item, const FDiffuser& Expected)
	{
		const FDoc* Lamp = nullptr;
		const FDoc* Panel = nullptr;
		const FRows* Group = nullptr;
		FString Kind;
		return Item && Item->TryGetObject(Lamp) && (*Lamp)->TryGetStringField(TEXT("kind"), Kind) &&
			Kind == TEXT("meridian_fixture") && MatchVector(*Lamp, TEXT("point"), Expected.At) &&
			MatchVector(*Lamp, TEXT("colour"), Expected.bCool ? FVector(.876, .948, 1.) : FVector(1., .859, .697)) &&
			MatchNumber(*Lamp, TEXT("lumens_suggested"), .47 * Expected.Lumens) &&
			MatchNumber(*Lamp, TEXT("source_radius_m"), .218) && MatchNumber(*Lamp, TEXT("radius_m"), Expected.ReachM) &&
			(*Lamp)->TryGetArrayField(TEXT("panels"), Group) && Group->Num() == 1 && (*Group)[0]->TryGetObject(Panel) &&
			!(*Panel)->HasField(TEXT("shadow")) &&
			MatchVector(*Panel, TEXT("point"), Expected.At) && MatchVector(*Panel, TEXT("aim"), Expected.Aim) &&
			MatchVector(*Panel, TEXT("axis"), Expected.Axis) && MatchNumber(*Panel, TEXT("width_m"), Expected.WidthM) &&
			MatchNumber(*Panel, TEXT("height_m"), Expected.HeightM) && MatchNumber(*Panel, TEXT("lumens"), Expected.Lumens) &&
			MatchNumber(*Panel, TEXT("reach_m"), Expected.ReachM);
	}

	static bool FittedChairs(const FDoc& Report)
	{
		// Exact pod centres and yaws include the gallery seats. A kit that
		// shifts a seat must refit its upholstery before any part is placed.
		struct FSeatDatum { double X, Y, Z, Yaw; };
		static const FSeatDatum Seats[] = {
			{420.507, 909.689, 13.73, 84.}, {420.504, 911.944, 13.73, 94.},
			{420.999, 916.999, 13.73, 87.}, {428.373, 917.04, 13.73, 273.},
			{421.988, 917.412, 17.71, 94.}, {429.344, 917.437, 17.71, 261.}
		};
		const FRows& Blocks = Report->GetArrayField(TEXT("blocks"));
		const int32 Host = Blocks.IndexOfByPredicate([](const auto& Value)
		{
			return Value->AsString() == TEXT("/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_designer_accent_armchair_1m.SM_mkhs_designer_accent_armchair_1m");
		});
		if (Host == INDEX_NONE) { return false; }
		int32 Seen[UE_ARRAY_COUNT(Seats)]{};
		for (const auto& Entry : Report->GetArrayField(TEXT("instances")))
		{
			const FRows* Row = nullptr;
			int32 Index = INDEX_NONE;
			if (!Entry->TryGetArray(Row) || Row->IsEmpty() || !(*Row)[0]->TryGetNumber(Index) || Index != Host ||
				!Numbers(Row, 6) || (*Row)[1]->AsNumber() != 2.) { continue; }
			const FVector Pose((*Row)[2]->AsNumber(), (*Row)[3]->AsNumber(), (*Row)[4]->AsNumber());
			for (int32 I = 0; I < static_cast<int32>(UE_ARRAY_COUNT(Seats)); ++I)
			{
				const FSeatDatum& Seat = Seats[I];
				if (Pose.Equals(FVector(Seat.X, Seat.Y, Seat.Z), .0001) &&
					FMath::Abs((*Row)[5]->AsNumber() - Seat.Yaw) < .0001) { ++Seen[I]; }
			}
		}
		for (int32 Matches : Seen)
		{
			if (Matches != 1) { return false; }
		}
		return true;
	}

	static bool Ready(const FDoc& Plan)
	{
		FString Schema, Site;
		if (!Plan || !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_reading_v1") ||
			!Plan->TryGetStringField(TEXT("site"), Site) || Site != TEXT("meridian_next_v2")) { return false; }
		const FRows *Blocks = nullptr, *Ids = nullptr, *Rows = nullptr, *Packages = nullptr, *Lamps = nullptr;
		if (!Plan->TryGetArrayField(TEXT("blocks"), Blocks) || Blocks->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("block_part_ids"), Ids) || Ids->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("instances"), Rows) || Rows->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("required"), Packages) || Packages->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("lights"), Lamps) || Lamps->Num() != LightCount) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			FString Path, Id, Package;
			const FRows* Row = nullptr;
			if (!(*Ids)[I]->TryGetString(Id) || Id != Modules[I] ||
				!(*Blocks)[I]->TryGetString(Path) || Path != AssetPath(I) ||
				!(*Packages)[I]->TryGetString(Package) || Package != FPackageName::ObjectPathToPackageName(Path) ||
				!(*Rows)[I]->TryGetArray(Row) || !Numbers(Row, 6) || (*Row)[0]->AsNumber() != I || (*Row)[1]->AsNumber() != 0. ||
				!FVector((*Row)[2]->AsNumber(), (*Row)[3]->AsNumber(), (*Row)[4]->AsNumber()).Equals(SpaceMeridianArchive::Datum(), .0001) ||
				FMath::Abs((*Row)[5]->AsNumber()) > .0001) { return false; }
		}
		for (int32 I = 0; I < LightCount; ++I)
		{
			if (!FittedLight((*Lamps)[I], Lens(I))) { return false; }
		}
		return true;
	}

	void Apply(const FString& Directory, const FDoc& Report)
	{
		// Called only after all nine archival shells passed validation.
		FString Source;
		FDoc Plan;
		FRows Blocks, Ids, Extra;
		if (!FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_reading_v1.json"))) ||
			!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) ||
			!Ready(Plan) || !FittedChairs(Report) || !Resolve(Report, Plan, Count, Blocks, Ids, Extra) ||
			Ids.Num() != Count + Report->GetArrayField(TEXT("block_part_ids")).Num())
		{
			UE_LOG(LogTemp, Warning, TEXT("[meridian-reading] Missing or mismatched study fittings, retaining archive"));
			return;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		Append(Report, TEXT("lights"), Plan->GetArrayField(TEXT("lights")));
		UE_LOG(LogTemp, Display, TEXT("[meridian-reading] %d modules, %d chair positions, %d fitted lights"), Count, 6, LightCount);
	}
}
