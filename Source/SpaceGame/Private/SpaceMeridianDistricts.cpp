#include "SpaceMeridianDistricts.h"

#include "SpacePlaceLayer.h"

namespace
{
	constexpr double Kerb = 37.;
	FIntPoint DistrictTile(const FVector2D& P)
	{
		return { FMath::FloorToInt32(P.X/64.), FMath::FloorToInt32(P.Y/64.) };
	}
}

double FSpaceMeridianDistricts::FLot::DistanceSquared(const FVector2D& P) const
{
	FVector2D A = Boundary.Last();
	bool bInside = false;
	double D2 = Kerb*Kerb+1.;
	for (const FVector2D& B : Boundary)
	{
		const FVector2D E = B-A;
		const FVector2D V = P-A;
		if ((A.Y>P.Y) != (B.Y>P.Y) && V.X < E.X*(V.Y/E.Y)) { bInside = !bInside; }
		const double T = FMath::Clamp((V | E)/FMath::Max(E.SizeSquared(),1.e-9),0.,1.);
		D2 = FMath::Min(D2,(V-T*E).SizeSquared());
		A=B;
	}
	return bInside ? 0. : D2;
}

bool FSpaceMeridianDistricts::Build(const TSharedPtr<FJsonObject>& Plan)
{
	using namespace SpacePlaceLayer;
	const FRows* Source = nullptr;
	if (!Plan || !Plan->TryGetArrayField(TEXT("wards"),Source) || Source->IsEmpty()) { return false; }
	FSpaceMeridianDistricts Fresh;
	Fresh.Lots.Reserve(Source->Num());
	TMap<int32,int32> Addresses;
	for (const auto& Item : *Source)
	{
		const FRows* R = nullptr;
		if (!Item->TryGetArray(R) || R->Num()<19 || R->Num()%2!=1 || !Numbers(R,R->Num())) { return false; }
		auto Value=[R](int32 I) { return (*R)[I]->AsNumber(); };
		const int32 Index=Fresh.Lots.AddDefaulted();
		auto& Lot=Fresh.Lots[Index];
		auto& Q=Lot.Profile;
		Q.Block=static_cast<int32>(Value(0));
		Addresses.Add(Q.Block,Index);
		for (int32 I=1; I<13; ++I)
		{
			const double Limit=I==4 || I==5 ? 2. : 1.;
			if (Value(I)<0 || Value(I)>Limit) { return false; }
		}
		Q.Wealth=Value(1); Q.Wear=Value(2); Q.Industry=Value(3); Q.Drainage=Value(4);
		Q.Gain=Value(5); Q.Saturation=Value(6);
		Q.Primary=FLinearColor(Value(7),Value(8),Value(9));
		Q.Secondary=FLinearColor(Value(10),Value(11),Value(12));
		FBox2D Extent(ForceInit);
		for (int32 I=13; I<R->Num(); I+=2)
		{
			FVector2D P(Value(I),Value(I+1));
			if (P.GetAbsMax()>25000.) { return false; }
			Extent+=P;
			Lot.Boundary.Add(P);
		}
		const auto A=DistrictTile(Extent.Min-FVector2D(Kerb,Kerb));
		const auto B=DistrictTile(Extent.Max+FVector2D(Kerb,Kerb));
		if (B.X-A.X>60 || B.Y-A.Y>60) { return false; }
		for (int32 X=A.X; X<=B.X; ++X)
		{
			for (int32 Y=A.Y; Y<=B.Y; ++Y)
			{
				Fresh.Grid.FindOrAdd(FIntPoint(X,Y)).Add(Index);
			}
		}
	}
	// A pavement section may span several blocks of one district. The
	// arithmetic centre of a waterfront section may even lie in the canal.
	const FRows* Surfaces=nullptr;
	if (Plan->TryGetArrayField(TEXT("paving_profiles"),Surfaces))
	{
		for (const auto& Value : *Surfaces)
		{
			const FRows* Row=nullptr;
			FString Path;
			int32 Bid=0;
			if (!Value->TryGetArray(Row) || Row->Num()!=2 || !(*Row)[0]->TryGetString(Path)
				|| !(*Row)[1]->TryGetNumber(Bid) || !Addresses.Contains(Bid)) { return false; }
			Fresh.Paving.Add(Path,Fresh.Lots[Addresses.FindChecked(Bid)].Profile);
		}
	}
	*this=MoveTemp(Fresh);
	return true;
}

const FSpaceMeridianDistricts::FProfile* FSpaceMeridianDistricts::At(const FVector& CityMetres) const
{
	const FVector2D P(CityMetres.X,CityMetres.Y);
	const auto* List=Grid.Find(DistrictTile(P));
	if (!List) { return nullptr; }
	double Best=Kerb*Kerb;
	const FProfile* Match=nullptr;
	for (int32 Index : *List)
	{
		const FLot& Lot=Lots[Index];
		const double D2=Lot.DistanceSquared(P);
		if (D2>=Best) { continue; }
		Best=D2;
		Match=&Lot.Profile;
		if (Best<.000001) { break; }
	}
	return Match;
}

const FSpaceMeridianDistricts::FProfile* FSpaceMeridianDistricts::Surface(const FString& Path) const
{
	return Paving.Find(Path);
}
