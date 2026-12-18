#include "SpaceMeridianShops.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace SpaceMeridianShops
{
	using namespace SpacePlaceLayer;
	constexpr int32 Streets = 1001;
	constexpr int32 Halls = 34;
	constexpr int32 ModuleCount = 45;
	constexpr int32 Fittings = 7;
	constexpr int32 MarketStart = Streets * (1 + Fittings);
	constexpr int32 RowCount = MarketStart + Halls * 4;
	constexpr const TCHAR* Kit = TEXT("/Game/Art/Modular/MeridianShops/SM_");
	constexpr const TCHAR* Arcade = TEXT("urb_shopfront_arcade_24m");
	constexpr const TCHAR* OriginalArcade = TEXT("/Game/Art/Modular/urban_street_kit/SM_urb_shopfront_arcade_24m.SM_urb_shopfront_arcade_24m");
	constexpr const TCHAR* OriginalBazaar = TEXT("/Game/Art/Modular/city_diversity_interiors_kit_w2/SM_cdi2_interior_covered_market_bazaar_24m.SM_cdi2_interior_covered_market_bazaar_24m");
	constexpr const TCHAR* Bazaar = TEXT("cdi2_interior_covered_market_bazaar_24m");

	static bool Contact(const FString& Id)
	{
		return Id == TEXT("ms01_arcade") || Id == TEXT("ms01_ribbon") || Id == TEXT("ms01_petal")
			|| Id == TEXT("ms01_switch") || Id == TEXT("ms01_wicker") || Id == TEXT("ms01_shut");
	}

	static bool Inventory(const FDoc& Plan, const FDoc& Report, const FString& Name)
	{
		FString City, Schema;
		if (!Plan || !Report || !Plan->TryGetStringField(TEXT("site"),City) || City!=Name
			|| !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("meridian_shops_v1")) { return false; }
		for (const TCHAR* Field : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances")})
		{
			const FRows *Original=nullptr, *New=nullptr;
			if (!Report->TryGetArrayField(Field,Original) || Original->IsEmpty()
				|| !Plan->TryGetArrayField(Field,New) || New->IsEmpty()) { return false; }
		}
		const FRows& Objects=Plan->GetArrayField(TEXT("blocks"));
		const FRows& Names=Plan->GetArrayField(TEXT("block_part_ids"));
		const FRows* Required=nullptr;
		if (Objects.Num()!=ModuleCount || Names.Num()!=ModuleCount
			|| Plan->GetArrayField(TEXT("instances")).Num()!=RowCount
			|| !Plan->TryGetArrayField(TEXT("required"),Required) || Required->Num()!=ModuleCount) { return false; }
		TSet<FString> Seen;
		int32 Solids=0;
		for (int32 I=0; I<ModuleCount; ++I)
		{
			FString Id, Path, Package;
			if (!Names[I]->TryGetString(Id) || !Id.StartsWith(TEXT("ms01_")) || Seen.Contains(Id)
				|| !(*Required)[I]->TryGetString(Package) || Package!=FString(Kit)+Id
				|| !Objects[I]->TryGetString(Path) || Path!=Package+TEXT(".SM_")+Id) { return false; }
			if (Contact(Id))
			{
				++Solids;
				if (!FPackageName::DoesPackageExist(Package+TEXT("_c"))) { return false; }
			}
			Seen.Add(Id);
		}
		return Solids==6;
	}

	static bool Fitted(const FRows& Old, const FRows& Next, const FRows& Ids, const FString& Id,
		const FVector& Local, bool bReplace=false)
	{
		// Resolve has already checked the six numeric entries and the Id index.
		const int32 Part=static_cast<int32>(Next[0]->AsNumber());
		if (!Ids.IsValidIndex(Part) || Ids[Part]->AsString()!=Id
			|| Next[1]->AsNumber()!=(bReplace ? Old[1]->AsNumber() : 0.)) { return false; }
		const FVector Origin(Old[2]->AsNumber(),Old[3]->AsNumber(),Old[4]->AsNumber());
		const double Yaw=Old[5]->AsNumber();
		const FVector New(Next[2]->AsNumber(),Next[3]->AsNumber(),Next[4]->AsNumber());
		return New.Equals(Origin+Local.RotateAngleAxis(Yaw,FVector::UpVector),.0002)
			&& FMath::Abs(FMath::UnwindDegrees(Next[5]->AsNumber()-Yaw))<.0002;
	}

	// Construct a local candidate copy. No city data changes until the last
	// replacement, portal, physical support and overlay has been validated.
	static bool Install(const FDoc& Plan, const FDoc& Report)
	{
		const FRows *Shops=nullptr, *Markets=nullptr;
		FRows Objects, Ids, Extra;
		if (!Plan->TryGetArrayField(TEXT("shops"),Shops) || Shops->Num()!=Streets
			|| !Plan->TryGetArrayField(TEXT("markets"),Markets) || Markets->Num()!=Halls
			|| !Resolve(Report,Plan,ModuleCount,Objects,Ids,Extra) || Extra.Num()!=RowCount) { return false; }
		FRows Instances=Report->GetArrayField(TEXT("instances"));
		TSet<int32> Hosts;
		int32 Closed=0;
		for (int32 I=0; I<Streets+Halls; ++I)
		{
			const bool bStreet=I<Streets;
			const int32 K=I-Streets;
			const auto& Info=bStreet ? (*Shops)[I] : (*Markets)[K];
			const FDoc* Address=nullptr;
			const FRows* Old=nullptr;
			int32 Host=INDEX_NONE, Block=INDEX_NONE;
			if (!Info->TryGetObject(Address) || !(*Address)->TryGetNumberField(TEXT("host"),Host)
				|| !Instances.IsValidIndex(Host) || Hosts.Contains(Host)
				|| !Instances[Host]->TryGetArray(Old) || !Numbers(Old,6)
				|| !(*Old)[0]->TryGetNumber(Block) || !Ids.IsValidIndex(Block)
				|| Ids[Block]->AsString()!=(bStreet ? Arcade : Bazaar)
				|| Objects[Block]->AsString()!=(bStreet ? OriginalArcade : OriginalBazaar)) { return false; }
			Hosts.Add(Host);
			if (!bStreet)
			{
				FString Hall;
				const int32 First=MarketStart+4*K;
				if (!(*Address)->TryGetStringField(TEXT("hall"),Hall)
					|| !Fitted(*Old,Extra[First]->AsArray(),Ids,TEXT("ms01_hall_")+Hall,FVector::ZeroVector)
					|| !Fitted(*Old,Extra[First+1]->AsArray(),Ids,TEXT("ms01_basin"),FVector::ZeroVector)
					|| !Fitted(*Old,Extra[First+2]->AsArray(),Ids,TEXT("ms01_pool"),FVector::ZeroVector)
					|| !Fitted(*Old,Extra[First+3]->AsArray(),Ids,TEXT("ms01_pool_glass"),FVector::ZeroVector)) { return false; }
				continue;
			}
			const int32 First=Streets+Fittings*I;
			FString Run;
			const FRows* Trades=nullptr;
			if (!(*Address)->TryGetStringField(TEXT("run"),Run) || !Contact(TEXT("ms01_")+Run) || Run==TEXT("arcade")
				|| !(*Address)->TryGetArrayField(TEXT("trades"),Trades) || Trades->Num()!=4
				|| !Fitted(*Old,Extra[I]->AsArray(),Ids,TEXT("ms01_arcade"),FVector::ZeroVector,true)
				|| !Fitted(*Old,Extra[First]->AsArray(),Ids,TEXT("ms01_")+Run,FVector(0.,0.,.22))) { return false; }
			if (Run==TEXT("shut")) { ++Closed; }
			for (int32 J=0; J<4; ++J)
			{
				FString Trade;
				if (!(*Trades)[J]->TryGetString(Trade)
					|| !Fitted(*Old,Extra[First+1+J]->AsArray(),Ids,TEXT("ms01_case_")+Trade,FVector(5.8*J-8.7,0.,.22))) { return false; }
				if ((J==1 || J==2) && !Fitted(*Old,Extra[First+4+J]->AsArray(),Ids,TEXT("ms01_blade_")+Trade,
					FVector(J==1 ? -5.8 : 5.8,-1.95,5.55))) { return false; }
			}
			Instances[Host]=Extra[I];
		}
		if (Closed!=22) { return false; }
		Instances.Reserve(Instances.Num()+RowCount-Streets);
		for (int32 I=Streets; I<RowCount; ++I) { Instances.Add(Extra[I]); }
		Report->SetArrayField(TEXT("blocks"),MoveTemp(Objects));
		Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"),MoveTemp(Instances));
		UE_LOG(LogTemp,Display,TEXT("[shops] %d open, %d shutters, %d markets, %d placements"),Streets-Closed,Closed,Halls,RowCount);
		return true;
	}

	void Apply(const FString& Name, const FString& Directory, const FDoc& Report)
	{
		if (Name!=TEXT("meridian_next_v2") || !FParse::Param(FCommandLine::Get(),TEXT("MeridianShops"))) { return; }
		FString Text;
		FDoc Plan;
		if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_shops_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan)
			|| !Inventory(Plan,Report,Name) || !Install(Plan,Report))
		{
			UE_LOG(LogTemp,Display,TEXT("[shops] Changed or missing street, market, module, contact or pose. Keeping original buildings."));
		}
	}

	void ConfigureFitting(const FString& Name, UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		// The replacement architectural hull keeps the city's normal culling.
		// The paired run carries the counter and portal sweeps. Stock, blade
		// signs and basin inserts inherit those contacts or the original hall.
		const bool bGoods=Name.Contains(TEXT("ms01_case_"));
		const bool bBlade=Name.Contains(TEXT("ms01_blade_"));
		const bool bPool=Name.Contains(TEXT("ms01_pool"));
		const bool bMarket=bPool || Name.Contains(TEXT("ms01_hall_")) || Name.EndsWith(TEXT("_basin"));
		if (bGoods || bBlade || bMarket) { Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		if (bPool) { Shapes.SetCastShadow(false); }
		Shapes.SetCullDistances(bMarket ? 8800 : 13500, bMarket ? 13000 : 19500);
		Shapes.bCastFarShadow=false;
		Shapes.bAffectDistanceFieldLighting=false;
	}
}
