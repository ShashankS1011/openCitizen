#include "SpaceQuarterActivity.h"

#include "SpaceMeridianRenewal.h"

namespace SpaceQuarterActivity
{
	using namespace SpacePlaceLayer;
	using FUse = FSpaceQuarterActivity::EUse;
	using FSlot = FSpaceQuarterActivity::FSlot;
	using FPlace = FSpaceQuarterActivity::FPlace;

	static FIntPoint Cell(const FVector& Point)
	{
		return FIntPoint(FMath::FloorToInt(Point.X / 48.), FMath::FloorToInt(Point.Y / 48.));
	}

	static bool Coordinate(const FDoc& Data, const TCHAR* Name, FVector& Out)
	{
		const FRows* Values = nullptr;
		if (!Data->TryGetArrayField(Name, Values) || !Numbers(Values,3)) { return false; }
		Out = FVector((*Values)[0]->AsNumber(), (*Values)[1]->AsNumber(), (*Values)[2]->AsNumber());
		return !Out.ContainsNaN() && Out.GetAbsMax() < 100000.;
	}

	static bool Number(const FDoc& Data, const TCHAR* Name, double& Out)
	{
		return Data->HasTypedField<EJson::Number>(Name) && Data->TryGetNumberField(Name, Out)
			&& Out >= 0. && Out <= 1.;
	}

	static bool Id(const FDoc& Data, const TCHAR* Name, int32& Out)
	{
		return SpaceMeridianRenewal::Index(Data->TryGetField(Name),Out);
	}

	static bool ReadSlot(const FDoc& Data, const TMap<FVector,int32>& Nodes, FSlot& Out)
	{
		FString Use;
		if (!Data->TryGetStringField(TEXT("use"),Use) ||
			!Coordinate(Data,TEXT("point"),Out.Point) || !Coordinate(Data,TEXT("approach"),Out.Approach)
			|| !Coordinate(Data,TEXT("facing"),Out.Facing) || Out.Facing.Z != 0.
			|| FMath::Abs(Out.Facing.SizeSquared()-1.) > .00001
			|| !Number(Data,TEXT("seat_height"),Out.SeatHeight)) { return false; }
		if (Use == TEXT("seat")) { Out.Use=FUse::Seat; }
		else if (Use == TEXT("stand")) { Out.Use=FUse::Stand; }
		else if (Use == TEXT("customer")) { Out.Use=FUse::Customer; }
		else if (Use == TEXT("queue")) { Out.Use=FUse::Queue; }
		else if (Use == TEXT("staff")) { Out.Use=FUse::Staff; }
		else { return false; }
		if (const int32* Node=Nodes.Find(Out.Approach)) { Out.ApproachNode=*Node; }
		return (Out.Use==FUse::Seat)==(Out.SeatHeight>0.);
	}

	static bool ReadPlace(const FDoc& Data, const FRows& Walks, const TMap<FVector,int32>& Nodes, FPlace& Out)
	{
		const FRows *Slots=nullptr, *Path=nullptr;
		int32 Block=INDEX_NONE, Group=INDEX_NONE;
		if (!Data->TryGetStringField(TEXT("id"),Out.Id) || Out.Id.IsEmpty()
			|| !Data->TryGetStringField(TEXT("kind"),Out.Kind) || Out.Kind.IsEmpty()
			|| !Data->TryGetStringField(TEXT("district"),Out.District) || Out.District.IsEmpty()
			|| !Data->TryGetStringField(TEXT("trade"),Out.Trade) || Out.Trade.IsEmpty()
			|| !Number(Data,TEXT("wealth"),Out.Wealth) || !Number(Data,TEXT("seediness"),Out.Seediness)
			|| !Number(Data,TEXT("day"),Out.Day) || !Number(Data,TEXT("night"),Out.Night)
			|| !Id(Data,TEXT("block"),Out.Block) || !Id(Data,TEXT("walk"),Out.Walk)
			|| !Walks.IsValidIndex(Out.Walk) || !Walks[Out.Walk]->TryGetArray(Path)
			|| Path->Num()<8 || (Path->Num()-2)%3 || !Numbers(Path,Path->Num())
			|| !SpaceMeridianRenewal::Index((*Path)[0],Block) || Block!=Out.Block
			|| !SpaceMeridianRenewal::Index((*Path)[1],Group) || (Group!=14 && Group!=15)
			|| !Data->TryGetArrayField(TEXT("slots"),Slots) || Slots->IsEmpty()) { return false; }

		// Shop visits end at a worktop. A café spur begins by the table,
		// ending on the through lane. Both are points on the issued graph.
		const int32 K = Group==14 ? Path->Num()-3 : 2;
		const FVector Stop((*Path)[K]->AsNumber(),(*Path)[K+1]->AsNumber(),(*Path)[K+2]->AsNumber());
		const int32* Meeting=Nodes.Find(Stop);
		if (!Meeting) { return false; }
		Out.MeetingNode=*Meeting;
		Out.Slots.Reserve(Slots->Num());
		for (const auto& Row : *Slots)
		{
			const FDoc* Value=nullptr;
			if (!Row || !Row->TryGetObject(Value) || !*Value ||
				!ReadSlot(*Value,Nodes,Out.Slots.AddDefaulted_GetRef())) { return false; }
		}
		return true;
	}
}

bool FSpaceQuarterActivity::Read(const TSharedPtr<FJsonObject>& Plan, const TArray<TSharedPtr<FJsonValue>>& Walks,
	const TArray<FVector>& Points)
{
	using namespace SpaceQuarterActivity;
	FSpaceQuarterActivity Next;
	if (!Plan) { return false; }
	if (Plan->HasField(TEXT("activity")))
	{
		const FDoc* Data=nullptr;
		const FRows* Rows=nullptr;
		int32 Version=0;
		if (!Plan->TryGetObjectField(TEXT("activity"),Data) || !*Data ||
			!Id(*Data,TEXT("version"),Version) || Version!=1 ||
			!(*Data)->TryGetArrayField(TEXT("places"),Rows)) { return false; }
		TMap<FVector,int32> Nodes;
		Nodes.Reserve(Points.Num());
		for (int32 I=0; I<Points.Num(); ++I) { Nodes.Add(Points[I],I); }
		Next.Venues.Reserve(Rows->Num());
		for (const auto& Row : *Rows)
		{
			const FDoc* Place=nullptr;
			const int32 Index=Next.Venues.Num();
			FPlace& P=Next.Venues.AddDefaulted_GetRef();
			if (!Row || !Row->TryGetObject(Place) || !*Place || !ReadPlace(*Place,Walks,Nodes,P)
				|| Next.ByName.Contains(P.Id))
			{
				UE_LOG(LogTemp,Warning,TEXT("[quarters] Bad activity at row %d, id %s"),Index,*P.Id);
				return false;
			}
			Next.ByName.Add(P.Id,Index);
			Next.Count+=P.Slots.Num();
			for (const FSlot& Slot : P.Slots)
			{
				Next.Cells.FindOrAdd(Cell(Slot.Point)).AddUnique(Index);
			}
		}
	}
	*this=MoveTemp(Next);
	return true;
}

const FSpaceQuarterActivity::FPlace* FSpaceQuarterActivity::Find(const FString& Id) const
{
	const int32* Index=ByName.Find(Id);
	return Index ? &Venues[*Index] : nullptr;
}

void FSpaceQuarterActivity::Nearby(const FVector& AtM, double RadiusM, TArray<int32>& Out) const
{
	using namespace SpaceQuarterActivity;
	Out.Reset();
	if (Venues.IsEmpty() || AtM.ContainsNaN() || !FMath::IsFinite(RadiusM) || RadiusM<0.) { return; }
	const double RangeSq=RadiusM*RadiusM;
	struct FMatch { double D; int32 Id; };
	TArray<FMatch,TInlineAllocator<32>> Matches;
	auto Test = [&](int32 Index)
	{
		double Nearest=TNumericLimits<double>::Max();
		for (const FSlot& S : Venues[Index].Slots)
		{
			Nearest=FMath::Min(Nearest,FVector::DistSquared(S.Point,AtM));
		}
		if (Nearest<=RangeSq) { Matches.Add(FMatch{Nearest,Index}); }
	};
	if (RadiusM>480. || AtM.GetAbsMax()>200000.)
	{
		for (int32 I=0; I<Venues.Num(); ++I) { Test(I); }
	}
	else
	{
		const FIntPoint Low=Cell(AtM-FVector(RadiusM)), High=Cell(AtM+FVector(RadiusM));
		TSet<int32,DefaultKeyFuncs<int32>,TInlineSetAllocator<32>> Seen;
		for (int32 X=Low.X; X<=High.X; ++X)
		{
			for (int32 Y=Low.Y; Y<=High.Y; ++Y)
			{
				if (const auto* Group=Cells.Find(FIntPoint(X,Y)))
				{
					for (int32 Index : *Group)
					{
						bool bAlready=false;
						Seen.Add(Index,&bAlready);
						if (!bAlready) { Test(Index); }
					}
				}
			}
		}
	}
	Matches.Sort([](const FMatch& A,const FMatch& B){ return A.D==B.D ? A.Id<B.Id : A.D<B.D; });
	Out.Reserve(Matches.Num());
	for (const FMatch& Match : Matches) { Out.Add(Match.Id); }
}
