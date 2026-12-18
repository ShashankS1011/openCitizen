#include "SpaceArcades.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace ArcadePlan
{
	using namespace SpacePlaceLayer;
	static bool Compatible(const FDoc& Plan,const FDoc& Report,const FString& Name)
	{
		FString Schema,City,Hash;
		TArray<uint8> Bytes;
		if (!Plan || !Report || !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("meridian_arcades_v1")
			|| !Plan->TryGetStringField(TEXT("site"),City) || City!=Name
			|| !Plan->TryGetStringField(TEXT("interiors_sha1"),Hash)
			|| !FFileHelper::LoadFileToArray(Bytes,*FSpaceCityInteriorManifest::ResolveSidecarPath(Name))) { return false; }
		FSHAHash Digest;
		FSHA1::HashBuffer(Bytes.GetData(),Bytes.Num(),Digest.Hash);
		if (!Digest.ToString().Equals(Hash,ESearchCase::IgnoreCase)) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"),TEXT("block_part_ids"),TEXT("instances"),TEXT("walk_paths"),
			TEXT("lights"),TEXT("npc_spots")})
		{
			const FRows *List=nullptr,*Original=nullptr;
			if (!Plan->TryGetArrayField(Key,List) || List->IsEmpty() || !Report->TryGetArrayField(Key,Original))
			{
				return false;
			}
		}
		// A public locker and the working warehouse behind it must both
		// remain at the surveyed positions or this overlay is unsafe.
		const auto& Rows=Report->GetArrayField(TEXT("instances"));
		const auto& Parts=Report->GetArrayField(TEXT("block_part_ids"));
		auto Fits=[&](int32 Index,const TCHAR* Id,const FVector& Position,double Yaw)
		{
			const FRows* Row=nullptr;
			int32 Part=INDEX_NONE;
			if (!Rows.IsValidIndex(Index) || !Rows[Index]->TryGetArray(Row) || !Numbers(Row,6)
				|| !(*Row)[0]->TryGetNumber(Part) || !Parts.IsValidIndex(Part) || Parts[Part]->AsString()!=Id)
			{
				return false;
			}
			const FVector At((*Row)[2]->AsNumber(),(*Row)[3]->AsNumber(),(*Row)[4]->AsNumber());
			return At.Equals(Position,.002) && FMath::Abs((*Row)[5]->AsNumber()-Yaw)<.002;
		};
		return Fits(30330,TEXT("mkst_parcel_drop_locker_bank_4m"),{436.,1727.3,35.832},.0)
			&& Fits(6457,TEXT("cg1_sorting_warehouse_interior_44m"),{437.45,1742.,37.},90.)
			&& SpacePlaceLayer::CheckPeople(Plan,Report,TEXT("arcade_"));
	}

	static bool Triple(const FDoc& Row,const TCHAR* Field,FVector& Out)
	{
		const FRows* V=nullptr;
		if (!Row->TryGetArrayField(Field,V) || !Numbers(V,3)) { return false; }
		Out=FVector((*V)[0]->AsNumber(),(*V)[1]->AsNumber(),(*V)[2]->AsNumber());
		return true;
	}

	static bool ReturnGate(const FDoc& Plan,const FDoc& Report,FDoc& Line,FRows& Added)
	{
		// Add only the missing direction. Keep both existing platform
		// coordinates, including the return kiosk beside the arrival.
		const FDoc *High=nullptr,*Gate=nullptr;
		const FRows *Existing=nullptr,*New=nullptr;
		if (!Report->TryGetObjectField(TEXT("high_line"),High) ||
			!(*High)->TryGetArrayField(TEXT("transfers"),Existing) ||
			!Plan->TryGetArrayField(TEXT("transfers"),New) || New->Num()!=1 ||
			!(*New)[0]->TryGetObject(Gate)) { return false; }
		const FVector East(495.765,1717.312,34.05),Quay(191.729,246.342,6.36);
		FVector Reader,End,Heading,Normal;
		FString Label,From,To;
		if (!Triple(*Gate,TEXT("reader"),Reader) || !Reader.Equals({149.731,230.678,7.817},.001)
			|| !Triple(*Gate,TEXT("reader_normal"),Normal) || !Normal.Equals({.0,1.,.0},.001)
			|| !Triple(*Gate,TEXT("arrival"),End) || !End.Equals(East,.001)
			|| !Triple(*Gate,TEXT("heading"),Heading) || !Heading.Equals({-.12343,.99235,.0},.001)
			|| !(*Gate)->TryGetStringField(TEXT("label"),Label) || !Label.StartsWith(TEXT("Arcade Express to Uptown East"))
			|| !(*Gate)->TryGetStringField(TEXT("from"),From) || From!=TEXT("crown_quay")
			|| !(*Gate)->TryGetStringField(TEXT("to"),To) || To!=TEXT("uptown_east")) { return false; }
		bool bEast=false,bWest=false;
		for (const auto& Entry:*Existing)
		{
			const FDoc* Old=nullptr;
			FVector P,Q;
			if (!Entry->TryGetObject(Old) || !Triple(*Old,TEXT("reader"),P) || !Triple(*Old,TEXT("arrival"),Q)) { continue; }
			if ((P-Reader).SizeSquared()<2.*2.) { return false; }
			bEast|=Q.Equals(East,.001);
			bWest|=Q.Equals(Quay,.001) && P.Equals({495.923,1716.041,35.06},.001);
		}
		if (!bEast || !bWest) { return false; }
		Line=*High;
		Added=*New;
		return true;
	}

	static int32 Shop(const TSharedPtr<FJsonValue>& Key)
	{
		FString S;
		if (!Key || !Key->TryGetString(S)) { return INDEX_NONE; }
		static const TCHAR* Names[]={TEXT("tempo"),TEXT("selvedge"),TEXT("clement"),TEXT("orchid"),TEXT("lucent"),TEXT("trundle")};
		for (int32 I=0;I<FSpaceArcadeCard::Shops;++I)
		{
			if (Names[I]==S) { return I; }
		}
		return INDEX_NONE;
	}
}

bool FSpaceArcades::Read(const FDoc& Plan)
{
	using namespace ArcadePlan;
	const FRows *Equipment=nullptr,*Addresses=nullptr;
	if (!Plan->TryGetArrayField(TEXT("fixtures"),Equipment) || Equipment->Num()!=20
		|| !Plan->TryGetArrayField(TEXT("arcades"),Addresses) || Addresses->Num()!=96) { return false; }
	for (const auto& V : *Equipment)
	{
		const FDoc* Row=nullptr;
		FVector P,C;
		double Intensity,Radius,Source;
		if (!V->TryGetObject(Row) || !Triple(*Row,TEXT("point"),P) || !Triple(*Row,TEXT("colour"),C)
			|| !(*Row)->TryGetNumberField(TEXT("lumens"),Intensity) || Intensity<=0. || Intensity>7500.
			|| !(*Row)->TryGetNumberField(TEXT("radius_m"),Radius) || Radius<.5 || Radius>7.
			|| !(*Row)->TryGetNumberField(TEXT("source_m"),Source) || Source<.01 || Source>1.) { return false; }
		Fixtures.Add({P,FLinearColor(C.X,C.Y,C.Z),static_cast<float>(Intensity),static_cast<float>(Radius),static_cast<float>(Source)});
	}
	FSpaceCityInteriorManifest Layer;
	FString Error;
	if (!Layer.LoadFromJsonObject(Plan,&Error) || Layer.Buildings.Num()!=Addresses->Num())
	{
		UE_LOG(LogTemp,Display,TEXT("[arcade] %d of %d buildings, %s"),Layer.Buildings.Num(),Addresses->Num(),*Error);
		return false;
	}
	for (int32 I=0;I<Addresses->Num();++I)
	{
		const FDoc* Row=nullptr;
		const FRows *Frame=nullptr,*Shops=nullptr;
		FString Name;
		FBranch Branch;
		const auto& B=Layer.Buildings[I];
		if (!(*Addresses)[I]->TryGetObject(Row) || !(*Row)->TryGetNumberField(TEXT("plot"),Branch.Plot)
			|| Branch.Plot<=0 || Plots.Contains(Branch.Plot) || !(*Row)->TryGetStringField(TEXT("id"),Name)
			|| Name!=FString::Printf(TEXT("mn_%05d"),Branch.Plot) || B.BuildingId!=Name || !Fitted(B)
			|| B.Rooms.Num()!=14 || B.Props.Num()!=6 || !B.InteriorDoors.IsEmpty() || B.FloorCount!=3
			|| !(*Row)->TryGetArrayField(TEXT("origin"),Frame) || !Numbers(Frame,4)
			|| !(*Row)->TryGetStringField(TEXT("precinct"),Branch.Title) || Branch.Title.IsEmpty()
			|| !(*Row)->TryGetArrayField(TEXT("shops"),Shops) || Shops->Num()!=2) { return false; }
		Branch.Origin={(*Frame)[0]->AsNumber(),(*Frame)[1]->AsNumber(),(*Frame)[2]->AsNumber()};
		Branch.Yaw=(*Frame)[3]->AsNumber();
		Branch.Left=Shop((*Shops)[0]);
		Branch.Right=Shop((*Shops)[1]);
		if ((Branch.Left!=0 && Branch.Left!=3 && Branch.Left!=4) || (Branch.Right!=1 && Branch.Right!=2 && Branch.Right!=5)
			|| !B.LocalOriginM.Equals(Branch.Origin,.002) || !FMath::IsNearlyEqual(B.YawDeg,Branch.Yaw,.002)) { return false; }
		for (int32 J=0;J<2;++J)
		{
			const auto& Counter=B.Props[J];
			const FVector P(J==0 ? -11.246 : 11.246,-3.338,.0);
			if (Counter.PartId!=TEXT("arch_checkout_pos_counter") || !Counter.LocalPosM.Equals(P,.005)
				|| !Counter.WorldPosM.Equals(Branch.InSite(P),.005)) { return false; }
		}
		Plots.Add(Branch.Plot,Branch);
	}
	const FBranch* First=Find(FSpaceArcadeCard::Uptown);
	if (!First || First->Left!=Arcade::Tempo || First->Right!=1 || First->Title!=TEXT("UPTOWN")) { return false; }
	Interiors=MoveTemp(Layer.Buildings);
	return true;
}

TSharedPtr<FSpaceArcades> FSpaceArcades::Apply(const FString& Name,const FString& Directory,const FDoc& Report,
	int32 TerraceCount,int32 ShuttleCount,bool bHotel)
{
	using namespace ArcadePlan;
	if (Name!=TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(),TEXT("LegacyMeridianArcades"))) { return nullptr; }
	auto Decline=[](const TCHAR* Cause)->TSharedPtr<FSpaceArcades>
	{
		UE_LOG(LogTemp,Display,TEXT("[arcade] missing or changed %s, keeping the original gallerias"),Cause);
		return nullptr;
	};
	if (!bHotel) { return Decline(TEXT("Tern House desk")); }
	auto Shops=MakeShared<FSpaceArcades>();
	FRows Blocks,Ids,Extra;
	FString Text;
	FDoc Plan;
	if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_arcades_v1.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan) || !Compatible(Plan,Report,Name))
	{
		return Decline(TEXT("street or interior manifest"));
	}
	if (!SpacePlaceLayer::Resolve(Report,Plan,64,Blocks,Ids,Extra)) { return Decline(TEXT("mesh packages")); }
	if (!Shops->Read(Plan)) { return Decline(TEXT("room or shop coordinates")); }
	FDoc Line;
	FRows Added;
	if (!ReturnGate(Plan,Report,Line,Added)) { return Decline(TEXT("Crown Quay express")); }
	FRows Instances=Report->GetArrayField(TEXT("instances"));
	TSet<int32> Used,Hosts;
	for (const auto& V : Plan->GetArrayField(TEXT("arcades")))
	{
		const auto& Row=V->AsObject();
		int32 Index,Entry,Plot,OldPart,NewPart;
		const FRows* Old=nullptr;
		const FRows* New=nullptr;
		if (!Row->TryGetNumberField(TEXT("host"),Index) || !Instances.IsValidIndex(Index) || Hosts.Contains(Index)
			|| !Instances[Index]->TryGetArray(Old) || !Numbers(Old,6) || !(*Old)[0]->TryGetNumber(OldPart)
			|| !Ids.IsValidIndex(OldPart) || Ids[OldPart]->AsString()!=TEXT("cdi3_skybridge_arcade_galleria_28m")
			|| !Row->TryGetNumberField(TEXT("entry"),Entry) || !Extra.IsValidIndex(Entry) || Used.Contains(Entry)
			|| !Extra[Entry]->TryGetArray(New) || !Numbers(New,6) || !(*New)[0]->TryGetNumber(NewPart)
			|| !Ids.IsValidIndex(NewPart) || Ids[NewPart]->AsString()!=TEXT("ap01_markethall")
			|| !Row->TryGetNumberField(TEXT("plot"),Plot) || !Shops->Find(Plot))
		{
			return Decline(TEXT("galleria host"));
		}
		const auto* At=Shops->Find(Plot);
		for (int32 J=0;J<4;++J)
		{
			const double Target=J<3 ? At->Origin[J] : At->Yaw;
			if (FMath::Abs((*Old)[J+2]->AsNumber()-Target)>.002 || FMath::Abs((*New)[J+2]->AsNumber()-Target)>.002)
			{
				return Decline(TEXT("street frame"));
			}
		}
		Hosts.Add(Index);
		Used.Add(Entry);
		Instances[Index]=Extra[Entry];
	}
	for (int32 I=0;I<Extra.Num();++I)
	{
		if (Used.Contains(I)) { continue; }
		const int32 Kind=static_cast<int32>(Extra[I]->AsArray()[0]->AsNumber());
		const FString Part=Ids[Kind]->AsString();
		if (ShuttleCount==0 && (Part==TEXT("ap01_route_lantern") || Part==TEXT("ap01_route_spice"))) { continue; }
		Instances.Add(Extra[I]);
	}
	FRows Staff=Report->GetArrayField(TEXT("npc_spots"));
	const int32 Before=Staff.Num()-TerraceCount-ShuttleCount;
	if (TerraceCount<0 || ShuttleCount<0 || Before<0) { return Decline(TEXT("resident ranges")); }
	Staff.Insert(Plan->GetArrayField(TEXT("npc_spots")),Before);
	Shops->AddedResidents=Plan->GetArrayField(TEXT("npc_spots")).Num();
	// Only now is it safe to replace the exterior addresses. Missing
	// rooms or material packages leave the entire existing district intact.
	Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
	Report->SetArrayField(TEXT("instances"),MoveTemp(Instances));
	Report->SetArrayField(TEXT("npc_spots"),MoveTemp(Staff));
	SpacePlaceLayer::Append(Report,TEXT("walk_paths"),Plan->GetArrayField(TEXT("walk_paths")));
	SpacePlaceLayer::Append(Report,TEXT("lights"),Plan->GetArrayField(TEXT("lights")));
	SpacePlaceLayer::Append(Line,TEXT("transfers"),Added);
	SpacePlaceLayer::MergeMarkers(Report,Plan);
	UE_LOG(LogTemp,Display,TEXT("[arcade] %d sites, %d shops, %d residents, %d passages"),
		Hosts.Num(),2*Hosts.Num(),Shops->AddedResidents,Plan->GetArrayField(TEXT("walk_paths")).Num());
	return Shops;
}

void FSpaceArcades::Furnish(FSpaceCityInteriorManifest& City)
{
	int32 Count=0;
	for (auto& B : City.Buildings)
	{
		if (B.ShellPartId!=TEXT("cdi3_skybridge_arcade_galleria_28m")) { continue; }
		auto* New=Interiors.FindByPredicate([&](const auto& Option){ return Option.BuildingId==B.BuildingId; });
		if (!New) { continue; }
		City.TotalInteriorDoors+=New->InteriorDoors.Num()-B.InteriorDoors.Num();
		City.TotalFurnitureProps+=New->Props.Num()-B.Props.Num();
		City.TotalInteriorWalls-=B.InteriorWalls.Num();
		City.TotalArchDetails-=B.ArchDetails.Num();
		// Keep the original walk-in and persistent people index. Furniture
		// rises with the original sill and does not alter the city grid.
		B.ShellPartId=New->ShellPartId;
		B.FloorCount=New->FloorCount;
		B.Rooms=New->Rooms;
		B.InteriorDoors=New->InteriorDoors;
		B.Props=New->Props;
		B.InteriorWalls.Reset();
		B.ArchDetails.Reset();
		++Count;
	}
	UE_LOG(LogTemp,Display,TEXT("[arcade] fitted %d walk-ins, %d working tills"),Count,2*Count);
}
