#include "SpaceRainHouse.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace RainPlan
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;
	static constexpr const TCHAR* BellOffice=TEXT("medina_gallery_03003");
	static constexpr const TCHAR* Wells=TEXT("medina_house_32261");

	static bool Load(const FString& Name,const FDoc& Report,FDoc& Plan)
	{
		const FString Manifest=FSpaceCityInteriorManifest::ResolveSidecarPath(Name);
		if (!Manifest.EndsWith(TEXT("mos_karran_medina_v1_interior_manifest_v2.json"))) { return false; }
		const FString Path=FPaths::GetPath(Manifest)/TEXT("mos_karran_medina_rain_v1.json");
		FString Text,Schema,Site,Expected;
		TArray<uint8> Bytes;
		int32 Seed,BaseSeed,Staff,BaseStaff,Original;
		if (!FFileHelper::LoadFileToString(Text,*Path)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("mos_karran_medina_rain_v1")
			|| !Plan->TryGetStringField(TEXT("site"),Site) || Site!=Name
			|| !Report->TryGetNumberField(TEXT("seed"),Seed) || !Plan->TryGetNumberField(TEXT("base_seed"),BaseSeed) || Seed!=BaseSeed
			|| !Report->TryGetNumberField(TEXT("seeded_staff_count"),Staff)
			|| !Plan->TryGetNumberField(TEXT("seeded_staff"),BaseStaff) || Staff!=BaseStaff
			|| !Plan->TryGetNumberField(TEXT("expected_staff"),Original) || Original!=130
			|| !Plan->TryGetStringField(TEXT("interiors_sha1"),Expected)
			|| !FFileHelper::LoadFileToArray(Bytes,*Manifest)) { return false; }
		FSHAHash Actual;
		FSHA1::HashBuffer(Bytes.GetData(),Bytes.Num(),Actual.Hash);
		if (!Actual.ToString().Equals(Expected,ESearchCase::IgnoreCase)) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"),TEXT("block_part_ids"),TEXT("instances"),TEXT("walk_paths"),TEXT("npc_spots")})
		{
			const FRows *Old=nullptr,*More=nullptr;
			if (!Report->TryGetArrayField(Key,Old) || !Plan->TryGetArrayField(Key,More) || More->IsEmpty()) { return false; }
		}
		return Report->GetArrayField(TEXT("npc_spots")).Num()==Original
			&& Plan->HasTypedField<EJson::Array>(TEXT("lights"))
			&& Plan->GetArrayField(TEXT("npc_spots")).Num()==7
			&& Plan->GetArrayField(TEXT("instances")).Num()==18
			&& SpacePlaceLayer::CheckPeople(Plan,Report,TEXT("rain_"));
	}

	// Copy all six wall/roof substitutions into a temporary array. Only
	// publish when the four reclaimed fittings and the two door records
	// also match. A truncated overlay must leave the old houses intact.
	static bool Patches(const FDoc& Plan,const FRows& IDs,const FRows& Added,FRows& Existing)
	{
		const FRows *Cuts=nullptr,*Move=nullptr;
		if (!Plan->TryGetArrayField(TEXT("cuts"),Cuts) || Cuts->Num()!=6
			|| !Plan->TryGetArrayField(TEXT("reseat"),Move) || Move->Num()!=4) { return false; }
		const int32 Address[]={3005,32275,32277,32278,32282,32283,3063,32281,54156,56727};
		const TCHAR* Panels[]={TEXT("rh01_register"),TEXT("rh01_ink"),TEXT("rh01_clock"),
			TEXT("rh01_stair"),TEXT("rh01_shop"),TEXT("rh01_wash")};
		TSet<int32> Taken;
		int32 I=0;
		for (const auto* Group : {Cuts,Move})
		{
			for (const auto& Value : *Group)
			{
				const FDoc* Edit=nullptr;
				const FRows *Before=nullptr,*Actual=nullptr,*After=nullptr;
				int32 Index,Part;
				FString OldId;
				if (!Value->TryGetObject(Edit) || !(*Edit)->TryGetNumberField(TEXT("index"),Index)
					|| Index!=Address[I] || !Existing.IsValidIndex(Index)
					|| !(*Edit)->TryGetArrayField(TEXT("original"),Before) || !Existing[Index]->TryGetArray(Actual)
					|| (Actual->Num()!=6 && Actual->Num()!=9) || !Numbers(Before,Actual->Num())
					|| !(*Actual)[0]->TryGetNumber(Part) || !IDs.IsValidIndex(Part)
					|| !(*Edit)->TryGetStringField(TEXT("old_id"),OldId) || IDs[Part]->AsString()!=OldId) { return false; }
				for (int32 K=0;K<Actual->Num();++K)
				{
					double Coordinate;
					if (!(*Actual)[K]->TryGetNumber(Coordinate) ||
						FMath::Abs((*Before)[K]->AsNumber()-Coordinate)>.002) { return false; }
				}
				if (Group==Cuts)
				{
					int32 Entry,NewPart;
					if (!(*Edit)->TryGetNumberField(TEXT("entry"),Entry) || !Added.IsValidIndex(Entry) || Taken.Contains(Entry)
						|| !Added[Entry]->TryGetArray(After) || !Numbers(After,6) || !(*After)[0]->TryGetNumber(NewPart)
						|| !IDs.IsValidIndex(NewPart) || IDs[NewPart]->AsString()!=Panels[I]
						|| FMath::Abs((*After)[2]->AsNumber()-54.447)>.002
						|| FMath::Abs((*After)[3]->AsNumber()-208.934)>.002
						|| FMath::Abs((*After)[4]->AsNumber()-17.69)>.002
						|| FMath::Abs((*After)[5]->AsNumber()-14.)>.002) { return false; }
					Existing[Index]=Added[Entry];
					Taken.Add(Entry);
				}
				else
				{
					if (!(*Edit)->TryGetArrayField(TEXT("changed"),After) || !Numbers(After,9)
						|| (*After)[0]->AsNumber()!=Part || (*After)[1]->AsNumber()!=(*Actual)[1]->AsNumber()
						|| (*After)[8]->AsNumber()<.792 || (*After)[8]->AsNumber()>1.) { return false; }
					for (int32 K=2; K<=4; ++K)
					{
						if (FMath::Abs((*After)[K]->AsNumber()-(*Actual)[K]->AsNumber())>(K==4 ? 4. : 7.)) { return false; }
					}
					Existing[Index]=(*Edit)->TryGetField(TEXT("changed"));
				}
				++I;
			}
		}
		for (int32 J=0;J<Added.Num();++J)
		{
			if (!Taken.Contains(J)) { Existing.Add(Added[J]); }
		}
		return true;
	}

	static bool Triple(const FDoc& Row,const TCHAR* Key,FVector& XYZ)
	{
		const FRows* V=nullptr;
		if (!Row->TryGetArrayField(Key,V) || !Numbers(V,3)) { return false; }
		XYZ={(*V)[0]->AsNumber(),(*V)[1]->AsNumber(),(*V)[2]->AsNumber()};
		return true;
	}
}


bool FSpaceRainHouse::Parse(const FDoc& Plan)
{
	using namespace RainPlan;
	const FRows* Lamps=nullptr;
	if (!Plan->TryGetArrayField(TEXT("fixtures"),Lamps) || Lamps->Num()!=22) { return false; }
	for (const auto& Value : *Lamps)
	{
		const FDoc* Fixture=nullptr;
		FString Unit;
		FVector At,Colour;
		double Lm,Radius,Source;
		if (!Value->TryGetObject(Fixture) || !(*Fixture)->TryGetStringField(TEXT("unit"),Unit)
			|| (Unit!=BellOffice && Unit!=Wells) || !Triple(*Fixture,TEXT("point"),At)
			|| !Triple(*Fixture,TEXT("colour"),Colour) || !(*Fixture)->TryGetNumberField(TEXT("lumens"),Lm)
			|| !(*Fixture)->TryGetNumberField(TEXT("radius_m"),Radius) || !(*Fixture)->TryGetNumberField(TEXT("source_m"),Source)
			|| !(Lm>=0. && Lm<=4600. && Radius>.5 && Radius<=4. && Source>.01 && Source<=.51))
		{
			return false;
		}
		Fixtures.Add({Unit==BellOffice,At,FLinearColor(Colour.X,Colour.Y,Colour.Z),
			static_cast<float>(Lm),static_cast<float>(Radius),static_cast<float>(Source)});
	}
	FSpaceCityInteriorManifest Layer;
	FString Problem;
	if (!Layer.LoadFromJsonObject(Plan,&Problem) || Layer.Buildings.Num()!=2)
	{
		UE_LOG(LogTemp,Display,TEXT("[rain] missing room records %s"),*Problem);
		return false;
	}
	int32 Mask=0;
	for (const auto& Unit : Layer.Buildings)
	{
		const bool bOffice=Unit.BuildingId==BellOffice;
		const FVector Anchor=bOffice ? FVector(54.447,208.934,17.69) : FVector(55.537,223.995,14.19);
		if ((!bOffice && Unit.BuildingId!=Wells) || !Unit.LocalOriginM.Equals(Anchor,.002)
			|| Unit.Rooms.Num()!=(bOffice ? 6 : 10) || Unit.Props.Num()!=(bOffice ? 2 : 1)
			|| Unit.ShellPartId!=TEXT("fs_wall_arch_door_4m")) { return false; }
		Mask|=bOffice ? 1 : 2;
	}
	Interiors=MoveTemp(Layer.Buildings);
	const auto& Staff=Plan->GetArrayField(TEXT("npc_spots"));
	for (int32 I=0; I<4; ++I)
	{
		FVector Position;
		FString Pose;
		if (!Triple(Staff[I]->AsObject(),TEXT("point"),Position)
			|| !Position.Equals(SitePoint(Post(static_cast<Rain::EPost>(I))),.002)
			|| !Staff[I]->AsObject()->TryGetStringField(TEXT("pose"),Pose)
			|| Pose!=(I==1 || I==2 ? TEXT("serve_side") : TEXT("serve"))) { return false; }
	}
	return Mask==3;
}

TSharedPtr<FSpaceRainHouse> FSpaceRainHouse::Apply(const FString& Name,const FDoc& Report)
{
	if (Name!=TEXT("mos_karran_v2") || FParse::Param(FCommandLine::Get(),TEXT("NoRainHouse"))) { return {}; }
	using namespace RainPlan;
	FDoc Plan;
	auto House=MakeShared<FSpaceRainHouse>();
	FRows Blocks,Parts,More;
	if (!Load(Name,Report,Plan) || !House->Parse(Plan)
		|| !SpacePlaceLayer::Resolve(Report,Plan,46,Blocks,Parts,More))
	{
		UE_LOG(LogTemp,Display,TEXT("[rain] missing or mismatched water guild. Keeping the two old shops."));
		return {};
	}
	FRows Rows=Report->GetArrayField(TEXT("instances"));
	if (!Patches(Plan,Parts,More,Rows))
	{
		UE_LOG(LogTemp,Display,TEXT("[rain] surveyed panels moved. Keeping the two old shops."));
		return {};
	}
	House->First=Report->GetArrayField(TEXT("npc_spots")).Num();
	// The check above already hashed the measured city interior sidecar.
	Report->SetStringField(TEXT("medina_interiors_sha1"), Plan->GetStringField(TEXT("interiors_sha1")));
	Report->SetArrayField(TEXT("instances"),MoveTemp(Rows));
	Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Parts));
	for (const TCHAR* Key : {TEXT("npc_spots"),TEXT("walk_paths")})
	{
		SpacePlaceLayer::Append(Report,Key,Plan->GetArrayField(Key));
	}
	SpacePlaceLayer::MergeMarkers(Report,Plan);
	UE_LOG(LogTemp,Display,TEXT("[rain] bridge active %d parts %d links 7 posts from %d, %d fixtures"),
		More.Num(),Plan->GetArrayField(TEXT("walk_paths")).Num(),House->First,House->Fixtures.Num());
	return House;
}

bool FSpaceRainHouse::Fitted(const FSpaceCityBuildingInterior& Unit)
{
	return Unit.BuildingId==RainPlan::BellOffice || Unit.BuildingId==RainPlan::Wells;
}

void FSpaceRainHouse::Furnish(FSpaceCityInteriorManifest& City)
{
	int32 Count=0;
	for (auto& Unit : City.Buildings)
	{
		if (!Fitted(Unit)) { continue; }
		const auto* Fit=Interiors.FindByPredicate([&](const auto& Row){ return Unit.BuildingId==Row.BuildingId; });
		if (!Fit) { continue; }
		// Each parcel retains its address, neighbourhood, door, frame and
		// streaming index. New halls and stair openings are part of the kit.
		City.TotalInteriorDoors-=Unit.InteriorDoors.Num();
		City.TotalInteriorWalls-=Unit.InteriorWalls.Num();
		City.TotalFurnitureProps+=Fit->Props.Num()-Unit.Props.Num();
		City.TotalArchDetails-=Unit.ArchDetails.Num();
		Unit.InteriorWalls.Reset();
		Unit.InteriorDoors.Reset();
		Unit.ArchDetails.Reset();
		Unit.FloorCount=Fit->FloorCount;
		Unit.FootprintM=Fit->FootprintM;
		Unit.Rooms=Fit->Rooms;
		Unit.Props=Fit->Props;
		Unit.bSkybridgeLinked=true;
		++Count;
	}
	UE_LOG(LogTemp,Display,TEXT("[rain] %d doors, 16 spaces, 44 treads"),Count);
}

