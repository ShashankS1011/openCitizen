#pragma once

#include "SpacePlaceLayer.h"

// After the active streets and finishes have resolved, the original part IDs
// and instance rows still identify each host. Only replace rendered packages.
// A partial import must never leave live signal lenses on the wrong housing.
namespace SpaceMeridianFittings
{
	using namespace SpacePlaceLayer;

	inline bool SeatPromenadeLight(const FDoc& Report, int32 Lantern)
	{
		// The library entrance vacated a boulevard socket. Its light used
		// to shine into empty air. Follow the surviving porch lamp only if
		// BOTH the original light and the new mounting are still present.
		const FRows *Instances = nullptr, *Lights = nullptr;
		if (!Report->TryGetArrayField(TEXT("instances"), Instances)
			|| !Report->TryGetArrayField(TEXT("lights"), Lights)) { return false; }

		constexpr double X = 441.442, Y = 890.326, Z = 11.51;
		bool bFound = false;
		for (const auto& Item : *Instances)
		{
			const FRows* Row = nullptr;
			if (Item && Item->TryGetArray(Row) && Row->Num() == 6 && (*Row)[0]
				&& (*Row)[0]->AsNumber() == Lantern && Numbers(Row, 6)
				&& FMath::Abs((*Row)[2]->AsNumber() - X) < .001
				&& FMath::Abs((*Row)[3]->AsNumber() - Y) < .001
				&& FMath::Abs((*Row)[4]->AsNumber() - Z) < .001)
			{
				bFound = true;
				break;
			}
		}
		if (!bFound) { return false; }

		for (int32 Index = 0; Index < Lights->Num(); ++Index)
		{
			const FDoc* Lamp = nullptr;
			const FRows* At = nullptr;
			FString Kind;
			const auto& Item = (*Lights)[Index];
			if (!Item || !Item->TryGetObject(Lamp) || !(*Lamp)
				|| !(*Lamp)->TryGetStringField(TEXT("kind"), Kind) || Kind != TEXT("street_lamp")
				|| !(*Lamp)->TryGetArrayField(TEXT("point"), At) || !Numbers(At, 3)
				|| FMath::Abs((*At)[0]->AsNumber() - 436.) > .001
				|| FMath::Abs((*At)[1]->AsNumber() - 891.35) > .001
				|| FMath::Abs((*At)[2]->AsNumber() - 17.31) > .001) { continue; }

			FDoc Adjusted = MakeShared<FJsonObject>();
			Adjusted->Values = (*Lamp)->Values;
			FRows Point = {MakeShared<FJsonValueNumber>(X), MakeShared<FJsonValueNumber>(Y),
				MakeShared<FJsonValueNumber>(Z + 4.17)};
			Adjusted->SetArrayField(TEXT("point"), MoveTemp(Point));
			Adjusted->SetNumberField(TEXT("lumens_suggested"), 4000.);
			Adjusted->SetNumberField(TEXT("source_radius_m"), .19);
			Adjusted->SetNumberField(TEXT("radius_m"), 8.);
			FRows Updated = *Lights;
			Updated[Index] = MakeShared<FJsonValueObject>(Adjusted);
			Report->SetArrayField(TEXT("lights"), MoveTemp(Updated));
			return true;
		}
		return false;
	}

	inline bool Apply(const FDoc& Report)
	{
		const FRows *Source = nullptr, *Ids = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("blocks"), Source)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Ids)
			|| Source->Num() != Ids->Num()) { return false; }

		struct FMount
		{
			const TCHAR* Folder;
			const TCHAR* Old;
			const TCHAR* Replacement;
		};
		static constexpr FMount Mounts[] = {
			{TEXT("MicroKitUrbanStreetscape"), TEXT("mkst_tall_civic_streetlamp_7m"), TEXT("ft01_boulevard_lamp")},
			{TEXT("MicroKitFrontier"), TEXT("mkf_street_lamp_arch_4m"), TEXT("ft01_arch_lamp")},
			{TEXT("MeridianStreets"), TEXT("sl01_lamp"), TEXT("ft01_promenade_lamp")},
			{TEXT("MeridianStreets"), TEXT("sl01_signal"), TEXT("ft01_signal_lamp")}
		};
		FRows Blocks = *Source;
		int32 Lantern = INDEX_NONE;
		for (const FMount& Mount : Mounts)
		{
			const FString Path = FString::Printf(TEXT("/Game/Art/Modular/%s/SM_%s.SM_%s"),
				Mount.Folder, Mount.Old, Mount.Old);
			const FString Target = FString(TEXT("/Game/Art/Modular/MeridianFittings/SM_")) + Mount.Replacement;
			if (!FPackageName::DoesPackageExist(Target)
				|| !FPackageName::DoesPackageExist(Target + TEXT("_c"))) { return false; }

			bool bMatched = false;
			for (int32 Index = 0; Index < Ids->Num(); ++Index)
			{
				if (!(*Ids)[Index] || (*Ids)[Index]->AsString() != Mount.Old) { continue; }
				// Winter Garden can carry a second reference to the civic mast.
				if (!Blocks[Index] || Blocks[Index]->AsString() != Path) { return false; }
				Blocks[Index] = MakeShared<FJsonValueString>(Target + TEXT(".SM_") + Mount.Replacement);
				if (FStringView(Mount.Old) == TEXT("sl01_lamp")) { Lantern = Index; }
				bMatched = true;
			}
			if (!bMatched) { return false; }
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		const bool bSeated = SeatPromenadeLight(Report, Lantern);
		UE_LOG(LogTemp, Display, TEXT("[meridian-fittings] 4 fixture families, promenade light moved=%d"), bSeated ? 1 : 0);
		return true;
	}
}
