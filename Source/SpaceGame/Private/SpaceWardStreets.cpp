#include "SpaceWardStreets.h"

#include "Async/Async.h"
#include "Dom/JsonObject.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

const FSpaceWardStreets* FSpaceWardStreets::Get()
{
	// (Never taken down: the reader may still be at it when the world goes.)
	static FSpaceWardStreets* One = new FSpaceWardStreets;
	int32 None = 0;
	if (One->State.compare_exchange_strong(None, 1)) { Async(EAsyncExecution::ThreadPool, [] { One->Read(); }); }
	return One->State.load() == 2 ? One : nullptr;
}

void FSpaceWardStreets::Read()
{
	const double Began = FPlatformTime::Seconds();
	const FString Folder = FPaths::ProjectContentDir()/TEXT("Places");
	FString Text;
	TArray<uint8> Plan;
	if (!FFileHelper::LoadFileToString(Text, *(Folder/TEXT("meridian_next_people_streets_v1.json"))) || !FFileHelper::LoadFileToArray(Plan, *(Folder/TEXT("meridian_next_quarters_v1.json"))))
	{
		UE_LOG(LogTemp, Display, TEXT("[ward] no streets for the people of Meridian: as before"));
		State = 3; return;
	}
	TSharedPtr<FJsonObject> Doc;
	const TArray<TSharedPtr<FJsonValue>>* Streets = nullptr;
	FString Of;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Doc) || !Doc || !Doc->TryGetArrayField(TEXT("streets"), Streets) || !Doc->TryGetStringField(TEXT("plan"), Of))
	{
		UE_LOG(LogTemp, Warning, TEXT("[ward] the streets for the people of Meridian cannot be read"));
		State = 3; return;
	}
	uint8 Hash[20];
	FSHA1::HashBuffer(Plan.GetData(), Plan.Num(), Hash);
	if (!BytesToHex(Hash, 20).Equals(Of, ESearchCase::IgnoreCase))
	{
		UE_LOG(LogTemp, Error, TEXT("[quarters] REFUSED the streets for the people of Meridian: they were measured on another plan"));
		State = 3; return;
	}
	double Metres = 0.;
	for (const TSharedPtr<FJsonValue>& Each : *Streets)
	{
		const TSharedPtr<FJsonObject>* Row = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Numbers = nullptr;
		if (!Each->TryGetObject(Row) || !(*Row)->TryGetArrayField(TEXT("points"), Numbers) || Numbers->Num() < 6) { continue; }
		const auto Number = [&](const TCHAR* Name, const double Else) { double V = Else; (*Row)->TryGetNumberField(Name, V); return V; };
		FString Kind; (*Row)->TryGetStringField(TEXT("kind"), Kind);
		// (Nobody stops to talk on a flight of steps, nor in a gap one goes through one after the other.)
		const double Half = FMath::Min(Number(TEXT("left"), 3.), Number(TEXT("right"), 3.));
		if (Kind == TEXT("upper") || Number(TEXT("stairs"), 0.) > 1. || Number(TEXT("narrowest"), 3.) < 1.3) { continue; }
		FPiece& Piece = Pieces.AddDefaulted_GetRef();
		for (int32 I = 0; I+2 < Numbers->Num(); I += 3) { Piece.PointsM.Emplace((*Numbers)[I]->AsNumber(), (*Numbers)[I+1]->AsNumber(), (*Numbers)[I+2]->AsNumber()); }
		Piece.HalfCm = static_cast<float>(FMath::Clamp(Half*100., 60., 420.));
		Piece.PerMetre = Kind == TEXT("market") ? .33f : Kind == TEXT("ordinary") ? .14f : .05f;
		Metres += Number(TEXT("length"), 0.);
		const int32 Id = Pieces.Num()-1;
		FIntPoint Last(MAX_int32, MAX_int32);
		for (const FVector3f& At : Piece.PointsM)
		{
			const FIntPoint Cell(FMath::FloorToInt32(At.X/CellM), FMath::FloorToInt32(At.Y/CellM));
			if (Cell != Last) { Cells.FindOrAdd(Cell).AddUnique(Id); Last = Cell; }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[ward] %d stretches of street for the people of Meridian, %.1f km, read in %.0f ms"), Pieces.Num(), Metres*.001, 1000.*(FPlatformTime::Seconds()-Began));
	State = Pieces.IsEmpty() ? 3 : 2;
}

TOptional<double> FSpaceWardStreets::GroundBelow(const FVector& AtM, const double DeepM) const
{
	const FIntPoint Middle(FMath::FloorToInt32(AtM.X/CellM), FMath::FloorToInt32(AtM.Y/CellM));
	TOptional<double> Best;
	for (int32 X = -1; X <= 1; ++X) for (int32 Y = -1; Y <= 1; ++Y)
	{
		const TArray<int32>* Cell = Cells.Find(Middle+FIntPoint(X, Y));
		if (!Cell) { continue; }
		for (const int32 Id : *Cell) for (const FVector3f& P : Pieces[Id].PointsM)
		{
			if (FVector2D::DistSquared(FVector2D(P.X, P.Y), FVector2D(AtM)) > 45.*45. || P.Z > AtM.Z+7. || P.Z < AtM.Z-DeepM) { continue; }
			if (P.Z > AtM.Z-7.) { return {}; }
			if (!Best || P.Z > *Best) { Best = P.Z; }
		}
	}
	return Best;
}

void FSpaceWardStreets::Near(const FVector& AtM, const double RangeM, TArray<int32>& Out) const
{
	Out.Reset();
	// (A stretch is at most 60 m long: one cell further, for those with no point in reach.)
	const int32 Most = FMath::CeilToInt32(RangeM/CellM)+1;
	const FIntPoint Middle(FMath::FloorToInt32(AtM.X/CellM), FMath::FloorToInt32(AtM.Y/CellM));
	TSet<int32> Had;
	for (int32 X = -Most; X <= Most; ++X) for (int32 Y = -Most; Y <= Most; ++Y)
	{
		const TArray<int32>* Cell = Cells.Find(Middle+FIntPoint(X, Y));
		if (!Cell) { continue; }
		for (const int32 Id : *Cell)
		{
			bool bAlready = false;
			Had.Add(Id, &bAlready);
			if (bAlready) { continue; }
			const TArray<FVector3f>& P = Pieces[Id].PointsM;
			for (int32 I = 1; I < P.Num(); ++I)
			{
				// (On this level: another street runs over the roofs.)
				if (FMath::Abs(.5*(P[I-1].Z+P[I].Z)-AtM.Z) < 7. && FMath::PointDistToSegmentSquared(AtM, FVector(P[I-1]), FVector(P[I])) < RangeM*RangeM) { Out.Add(Id); break; }
			}
		}
	}
}
