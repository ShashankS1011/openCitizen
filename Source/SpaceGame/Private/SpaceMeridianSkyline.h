#pragma once

#include "SpacePlaceLayer.h"

// Replace the chosen shells in place. A second instance at the same parcel
// would leave both the old skin and an invisible obstruction inside the atrium.
namespace SpaceMeridianSkyline
{
	using namespace SpacePlaceLayer;

	struct FParcel
	{
		const TCHAR* Host;
		const TCHAR* Tower;
		double X, Y, Base, Yaw;
	};

	// Checked against the generator and the assembled city in test_meridian_skyline.
	inline constexpr FParcel Survey[] = {
		{TEXT("aerostat"), TEXT("exchange"), 462.6, 1057.4, 15., 180.},
		{TEXT("gatehouse"), TEXT("gnomon"), -237.7, 467.7, 6.5, 180.},
		{TEXT("gatehouse"), TEXT("lens"), 346.34, 465.93, 5.5, 360.},
		{TEXT("gatehouse"), TEXT("tern"), 705.65, 573.71, 8., 0.},
		{TEXT("aerostat"), TEXT("leeward"), 94., 681.59, 11., 360.},
		{TEXT("aerostat"), TEXT("trade"), 462.6, 760., 9.5, 180.},
		{TEXT("aerostat"), TEXT("shoal"), 585.82, 359.44, 4.5, 180.},
		{TEXT("laguna"), TEXT("lagoon"), -262.48, 235.52, 4.5, 180.},
		{TEXT("observatory"), TEXT("headland"), 361.05, 568.93, 5.5, 270.},
		{TEXT("solarium"), TEXT("crescent"), 558.11, 442.58, 7., 0.},
	};

	inline bool Apply(const FDoc& Report, const TMap<int32,FVector2D>& OriginalSites)
	{
		const FRows *Blocks = nullptr, *Ids = nullptr, *Rows = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("blocks"), Blocks)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Ids)
			|| !Report->TryGetArrayField(TEXT("instances"), Rows)
			|| Ids->Num() != Blocks->Num()) { return false; }

		FRows AddedBlocks, AddedIds;
		TMap<int32, TArray<int32>> ByHost;
		for (const FParcel& P : Survey)
		{
			const FString HostId = FString(TEXT("meridian_next_tower_")) + P.Host;
			const FString HostPath = FString::Printf(TEXT("/Game/Art/Modular/meridian_next_ground_kit/SM_%s.SM_%s"),
				*HostId, *HostId);
			const FString Target = FString::Printf(TEXT("mn35_%s_tower"), P.Tower);
			const FString Package = TEXT("/Game/Art/Modular/MeridianSkyline/SM_") + Target;
			if (!FPackageName::DoesPackageExist(Package)
				|| !FPackageName::DoesPackageExist(Package + TEXT("_c"))) { return false; }

			int32 Source = INDEX_NONE;
			for (int32 I = 0; I < Ids->Num(); ++I)
			{
				if (!(*Ids)[I] || (*Ids)[I]->AsString() == Target) { return false; }
				if ((*Ids)[I]->AsString() != HostId) { continue; }
				if (Source != INDEX_NONE || !(*Blocks)[I] || (*Blocks)[I]->AsString() != HostPath) { return false; }
				Source = I;
			}
			if (Source == INDEX_NONE) { return false; }
			ByHost.FindOrAdd(Source).Add(AddedIds.Num());
			AddedIds.Add(MakeShared<FJsonValueString>(Target));
			AddedBlocks.Add(MakeShared<FJsonValueString>(Package + TEXT(".SM_") + Target));
		}

		// One scan, including any active district layers. Stage the changes in
		// private arrays so a missing or moved host keeps all original rows.
		TArray<int32> Found;
		Found.Init(INDEX_NONE, AddedIds.Num());
		for (int32 I = 0; I < Rows->Num(); ++I)
		{
			const FRows* Row = nullptr;
			int32 Source = INDEX_NONE;
			// The survey identifies the original socket. Swap only its mesh
			// and preserve the independently validated street transform.
			const FVector2D* Original = OriginalSites.Find(I);
			const int32 Arity = Original ? 9 : 6;
			if (!(*Rows)[I] || !(*Rows)[I]->TryGetArray(Row) || Row->Num() != Arity
				|| !(*Row)[0] || !(*Row)[0]->TryGetNumber(Source)) { continue; }
			const TArray<int32>* Candidates = ByHost.Find(Source);
			if (!Candidates) { continue; }
			if (!Numbers(Row, Arity) || (*Row)[0]->AsNumber() != Source) { return false; }
			const double X = Original ? Original->X : (*Row)[2]->AsNumber();
			const double Y = Original ? Original->Y : (*Row)[3]->AsNumber();
			for (int32 Index : *Candidates)
			{
				const FParcel& P = Survey[Index];
				if (FMath::Abs(X - P.X) > .0001
					|| FMath::Abs(Y - P.Y) > .0001) { continue; }
				if (Found[Index] != INDEX_NONE || FMath::Abs((*Row)[4]->AsNumber() - P.Base) > .0001
					|| FMath::Abs((*Row)[5]->AsNumber() - P.Yaw) > .0001) { return false; }
				Found[Index] = I;
			}
		}
		if (Found.Contains(INDEX_NONE)) { return false; }
		FRows Updated = *Rows;
		for (int32 I = 0; I < Found.Num(); ++I)
		{
			FRows Row = Updated[Found[I]]->AsArray();
			Row[0] = MakeShared<FJsonValueNumber>(Blocks->Num() + I);
			Updated[Found[I]] = MakeShared<FJsonValueArray>(MoveTemp(Row));
		}
		Append(Report, TEXT("blocks"), AddedBlocks);
		Append(Report, TEXT("block_part_ids"), AddedIds);
		Report->SetArrayField(TEXT("instances"), MoveTemp(Updated));
		UE_LOG(LogTemp, Display, TEXT("[meridian-skyline] %d surveyed towers replaced in place"), Found.Num());
		return true;
	}
}
