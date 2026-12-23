#include "SpaceQuarterWalks.h"

#include "SpaceMeridianRenewal.h"
#include "SpaceSite.h"

namespace SpaceQuarterWalks
{
	using namespace SpacePlaceLayer;
	using SpaceMeridianRenewal::Index;

	// Every knot is indexed in a specific open walk. This keeps all three
	// coordinates of a portal and never welds a bridge to the walkway below.
	static bool Vertices(const FDoc& Network, const FRows& Walks, TArray<FVector>& Out)
	{
		const FRows* Sources = nullptr;
		if (!Network->TryGetArrayField(TEXT("points"), Sources)) { return false; }
		int32 Previous = INDEX_NONE;
		for (const auto& Source : *Sources)
		{
			const FRows *List = nullptr, *Path = nullptr;
			int32 Id = INDEX_NONE, Group = INDEX_NONE;
			if (!Source->TryGetArray(List) || List->Num() < 2 || !Index((*List)[0], Id)
				|| Id <= Previous || !Walks.IsValidIndex(Id) || !Walks[Id]->TryGetArray(Path)
				|| Path->Num() < 8 || (Path->Num()-2)%3 || !Numbers(Path,Path->Num())
				|| !Index((*Path)[1],Group) || (Group != 14 && Group != 15 && Group != 16 && Group != 18)) { return false; }
			Previous = Id;
			int32 Last = INDEX_NONE;
			for (int32 I=1; I<List->Num(); ++I)
			{
				int32 Knot = INDEX_NONE;
				if (!Index((*List)[I],Knot) || Knot <= Last || Knot >= (Path->Num()-2)/3) { return false; }
				Last = Knot;
				const int32 At = 2+3*Knot;
				Out.Emplace((*Path)[At]->AsNumber(),(*Path)[At+1]->AsNumber(),(*Path)[At+2]->AsNumber());
			}
		}
		return !Out.IsEmpty();
	}

	static bool Ends(const FDoc& Data, const TCHAR* Key, int32 Count, TArray<int32>& Out)
	{
		const FRows* List = nullptr;
		if (!Data->TryGetArrayField(Key,List)) { return false; }
		for (const auto& Value : *List)
		{
			int32 Id = INDEX_NONE;
			if (!Index(Value,Id) || Id >= Count || (!Out.IsEmpty() && Id <= Out.Last())) { return false; }
			Out.Add(Id);
		}
		return true;
	}

	static bool Line(const FDoc& Data, const TCHAR* Key, TArray<FVector>& Out)
	{
		const FRows* List = nullptr;
		if (!Data->TryGetArrayField(Key,List) || List->Num() < 2) { return false; }
		for (const auto& Item : *List)
		{
			const FRows* Pt = nullptr;
			if (!Item->TryGetArray(Pt) || !Numbers(Pt,3)) { return false; }
			Out.Emplace((*Pt)[0]->AsNumber(),(*Pt)[1]->AsNumber(),(*Pt)[2]->AsNumber());
		}
		return true;
	}
}

TSharedPtr<FSpaceQuarterWalks> FSpaceQuarterWalks::Read(const TSharedPtr<FJsonObject>& Plan)
{
	using namespace SpaceQuarterWalks;
	const FDoc* Net = nullptr;
	const FRows *Paths = nullptr, *Links = nullptr, *Repairs = nullptr;
	int32 Version = 0;
	auto Result = MakeShared<FSpaceQuarterWalks>();
	if (!Plan->TryGetObjectField(TEXT("walkways"),Net) || !(*Net)->TryGetNumberField(TEXT("version"),Version)
		|| Version != 1 || !Plan->TryGetArrayField(TEXT("walks"),Paths) || !Vertices(*Net,*Paths,Result->Points)
		|| !(*Net)->TryGetArrayField(TEXT("edges"),Links) || Links->IsEmpty() || Links->Num()%2
		|| !Ends(*Net,TEXT("portals"),Result->Points.Num(),Result->Portals) || Result->Portals.IsEmpty()
		|| !Ends(*Net,TEXT("doors"),Result->Points.Num(),Result->Doors)
		|| !(*Net)->TryGetArrayField(TEXT("approaches"),Repairs)) { return {}; }
	if ((*Net)->HasField(TEXT("upper")) && !Ends(*Net,TEXT("upper"),Result->Points.Num(),Result->Upper)) { return {}; }
	Result->Edges.Reserve(Links->Num()/2);
	for (int32 I=0; I<Links->Num(); I+=2)
	{
		int32 A = INDEX_NONE, B = INDEX_NONE;
		if (!Index((*Links)[I],A) || !Index((*Links)[I+1],B) || A >= B || !Result->Points.IsValidIndex(B)) { return {}; }
		Result->Edges.Emplace(A,B);
	}
	for (const auto& Repair : *Repairs)
	{
		const FDoc* Data = nullptr;
		FString Path;
		FGrade Grade;
		if (!Repair->TryGetObject(Data) || !(*Data)->TryGetStringField(TEXT("name"),Path)
			|| Path.IsEmpty() || !(*Data)->TryGetBoolField(TEXT("closed"),Grade.bClosed)
			|| !Line(*Data,TEXT("original"),Grade.Original) || !Line(*Data,TEXT("points"),Grade.Tested)) { return {}; }
		Result->Grades.Add(Path, MoveTemp(Grade));
	}
	if (!Result->ReadVisits(*Net) || !Result->Activity.Read(Plan,*Paths,Result->Points)) { return {}; }
	UE_LOG(LogTemp,Display,TEXT("[quarter-activity] places=%d slots=%d"),Result->Activity.Places().Num(),Result->Activity.SlotCount());
	return Result;
}

void FSpaceQuarterWalks::Bind(const ASpaceSite& Site, const TSharedPtr<FJsonValue>& Path, bool bClosed,
	const TArray<FVector>& Positions, int32 Index, bool bPassage)
{
	const TSharedPtr<FJsonObject>* Object = nullptr;
	FString Name;
	if (!Path->TryGetObject(Object) || !(*Object)->TryGetStringField(TEXT("name"),Name)) { return; }
	for (auto It = Grades.CreateConstKeyIterator(Name); It; ++It)
	{
		const FGrade& Grade = It.Value();
		if (Grade.bClosed != bClosed || Grade.Original.Num() != Positions.Num()) { continue; }
		bool bSame = true;
		for (int32 I=0; I<Positions.Num(); ++I)
		{
			if (!Site.ToWorld(Grade.Original[I]).Equals(Positions[I],.005)) { bSame=false; break; }
		}
		if (!bSame) { continue; }
		TArray<FVector>& FittedPath = (bPassage ? Passages : Streets).Add(Index);
		FittedPath.Reserve(Grade.Tested.Num());
		for (const FVector& P : Grade.Tested) { FittedPath.Add(Site.ToWorld(P)); }
		return;
	}
}

const TArray<FVector>* FSpaceQuarterWalks::Approach(int32 Index, bool bPassage) const
{
	return (bPassage ? Passages : Streets).Find(Index);
}
