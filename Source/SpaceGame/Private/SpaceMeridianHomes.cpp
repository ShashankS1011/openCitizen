#include "SpaceMeridianHomes.h"

#include "Components/SpotLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace MeridianHomes
{
	using namespace SpacePlaceLayer;

	constexpr int32 FittedHalls = 484;
	constexpr int32 RepairedStairs = 107;
	constexpr int32 Homes = FittedHalls + RepairedStairs;
	constexpr int32 ModuleCount = 40;
	constexpr const TCHAR* Folder = TEXT("/Game/Art/Modular/MeridianHomes/SM_");
	constexpr const TCHAR* Chair = TEXT("mkhs_designer_accent_armchair_1m");
	constexpr const TCHAR* Stepped = TEXT("cdi_stepped_terrace_apartments_32m");
	constexpr const TCHAR* Tenement = TEXT("cdi_brutalist_concrete_tenement_32m");
	constexpr const TCHAR* Crescent = TEXT("cdi2_artdeco_residential_crescent_32m");
	constexpr const TCHAR* WalkIn = TEXT("cdi3_interior_walkin_apartment_block_18m");

	static bool Paired(const FString& Name, const FDoc& Report, const FDoc& Plan)
	{
		FString Schema, City, Hash;
		TArray<uint8> Bytes;
		if (!Plan || !Report || !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("meridian_homes_v1")
			|| !Plan->TryGetStringField(TEXT("site"),City) || City!=Name
			|| !Plan->TryGetStringField(TEXT("interiors_sha1"),Hash)
			|| !FFileHelper::LoadFileToArray(Bytes,*FSpaceCityInteriorManifest::ResolveSidecarPath(Name))) { return false; }
		FSHAHash Digest;
		FSHA1::HashBuffer(Bytes.GetData(),Bytes.Num(),Digest.Hash);
		if (!Digest.ToString().Equals(Hash,ESearchCase::IgnoreCase)) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"),TEXT("block_part_ids"),TEXT("instances")})
		{
			const FRows *Before=nullptr, *After=nullptr;
			if (!Report->TryGetArrayField(Key,Before) || Before->IsEmpty()
				|| !Plan->TryGetArrayField(Key,After) || After->IsEmpty()) { return false; }
		}
		const FRows& Names = Plan->GetArrayField(TEXT("block_part_ids"));
		const FRows& Blocks = Plan->GetArrayField(TEXT("blocks"));
		const FRows* Required = nullptr;
		if (Names.Num()!=ModuleCount || Blocks.Num()!=ModuleCount
			|| !Plan->TryGetArrayField(TEXT("required"),Required) || Required->Num()!=ModuleCount) { return false; }
		TSet<FString> Known;
		for (int32 I=0; I<Names.Num(); ++I)
		{
			FString Part, Package, Path;
			if (!Names[I]->TryGetString(Part) || Part.IsEmpty() || Known.Contains(Part)
				|| !(*Required)[I]->TryGetString(Package) || Package!=FString(Folder)+Part
				|| !Blocks[I]->TryGetString(Path) || Path!=Package+TEXT(".SM_")+Part) { return false; }
			Known.Add(Part);
		}
		return Known.Contains(TEXT("mh01_leaf"))
			&& FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_designer_accent_armchair_1m"));
	}

	static bool Doorways(const FSpaceCityBuildingInterior& B, const FString& Part)
	{
		const int32 Count = Part==Crescent ? 2 : 4;
		if (!B.bFullShell || !B.bHasLocalOrigin || B.ShellPartId!=Part || B.FloorCount!=1
			|| B.InteriorDoors.Num()!=Count || B.Rooms.Num()!=(Count==2 ? 11 : 18)
			|| B.Props.Num()<Count || !B.InteriorWalls.IsEmpty()) { return false; }
		for (int32 I=0; I<Count; ++I)
		{
			const FSpaceCityInteriorDoor& D = B.InteriorDoors[I];
			const FSpaceCityInteriorProp& Seat = B.Props[B.Props.Num()-Count+I];
			if (D.DoorId!=FString::Printf(TEXT("home_%s_%d"),*B.BuildingId,I+1)
				|| D.FrameStyle!=TEXT("home_pocket") || D.bIsOpenArch || D.LeafState!=TEXT("closed")
				|| FMath::Abs(D.WidthM-1.6)>.001 || FMath::Abs(D.HeightM-2.4)>.001 || FMath::Abs(D.SwingSign)!=1.
				|| !D.WorldPosM.Equals(B.BuildingLocalToSiteM(D.LocalPosM),.001)
				|| !D.WorldNormal.Equals(FVector(0.,-1.,0.).RotateAngleAxis(B.YawDeg,FVector::UpVector),.001)
				|| Seat.PartId!=Chair || Seat.Category!=TEXT("furniture")
				|| !Seat.WorldPosM.Equals(B.BuildingLocalToSiteM(Seat.LocalPosM),.001)) { return false; }
		}
		return true;
	}
}

TSharedPtr<FSpaceMeridianHomes> FSpaceMeridianHomes::Apply(const FString& Name, const FString& Directory,
	const TSharedPtr<FJsonObject>& Report)
{
	using namespace MeridianHomes;
	if (Name!=TEXT("meridian_next_v2") || !FParse::Param(FCommandLine::Get(),TEXT("MeridianHomes"))) { return nullptr; }
	auto Decline=[](const TCHAR* Why)->TSharedPtr<FSpaceMeridianHomes>
	{
		UE_LOG(LogTemp,Display,TEXT("[homes] changed or missing %s. Keeping the original buildings."),Why);
		return nullptr;
	};
	FString Text;
	FDoc Plan;
	const FRows* Addresses=nullptr;
	if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_homes_v1.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan)
		|| !Paired(Name,Report,Plan)
		|| !Plan->TryGetArrayField(TEXT("homes"),Addresses) || Addresses->Num()!=Homes)
	{
		return Decline(TEXT("address list or base interior manifest"));
	}
	FRows Blocks, Ids, Extra;
	if (!SpacePlaceLayer::Resolve(Report,Plan,ModuleCount,Blocks,Ids,Extra) || Extra.Num()!=6747)
	{
		return Decline(TEXT("architectural pairs, flat modules or placements"));
	}
	FSpaceCityInteriorManifest Layer;
	FString Error;
	if (!Layer.LoadFromJsonObject(Plan,&Error) || Layer.Buildings.Num()!=FittedHalls)
	{
		UE_LOG(LogTemp,Display,TEXT("[homes] parsed %d of %d halls. %s"),Layer.Buildings.Num(),FittedHalls,*Error);
		return Decline(TEXT("furnishings"));
	}
	// No changes to Report until the whole replacement has passed. Original
	// instance indices remain valid for transfers, garages and street crews.
	auto Result=MakeShared<FSpaceMeridianHomes>();
	FRows Instances=Report->GetArrayField(TEXT("instances"));
	TSet<int32> Used;
	TSet<FString> AddressesUsed;
	int32 Flats=0;
	for (int32 I=0; I<Homes; ++I)
	{
		const FDoc* Address=nullptr;
		const FRows *Old=nullptr, *New=nullptr;
		FString Street, Kind;
		int32 Index, PriorPart, NewPart;
		if (!(*Addresses)[I]->TryGetObject(Address)
			|| !(*Address)->TryGetStringField(TEXT("id"),Street) || !Street.StartsWith(TEXT("mn_")) || AddressesUsed.Contains(Street)
			|| !(*Address)->TryGetStringField(TEXT("style"),Kind)
			|| !(*Address)->TryGetNumberField(TEXT("host"),Index) || Used.Contains(Index) || !Instances.IsValidIndex(Index)
			|| !Instances[Index]->TryGetArray(Old) || !Numbers(Old,6) || !(*Old)[0]->TryGetNumber(PriorPart)
			|| !Extra[I]->TryGetArray(New) || !Numbers(New,6) || !(*New)[0]->TryGetNumber(NewPart)
			|| !Ids.IsValidIndex(PriorPart) || !Ids.IsValidIndex(NewPart) || NewPart==PriorPart
			|| !Blocks[NewPart]->AsString().StartsWith(Folder))
		{
			return Decline(TEXT("host address"));
		}
		const FString Part=Ids[NewPart]->AsString();
		if (Ids[PriorPart]->AsString()!=Part || !(
			(I>=FittedHalls && Part==WalkIn && Kind==TEXT("walkin")) ||
			(I<FittedHalls && ((Part==Stepped && Kind==TEXT("step")) ||
				(Part==Tenement && Kind==TEXT("block")) || (Part==Crescent && Kind==TEXT("deco"))))))
		{
			return Decline(TEXT("host family"));
		}
		for (int32 J=1; J<6; ++J)
		{
			if (FMath::Abs((*Old)[J]->AsNumber()-(*New)[J]->AsNumber())>.0001) { return Decline(TEXT("street pose")); }
		}
		if (I<FittedHalls)
		{
			auto& B=Layer.Buildings[I];
			const FVector Point((*New)[2]->AsNumber(),(*New)[3]->AsNumber(),(*New)[4]->AsNumber());
			if (B.BuildingId!=Street || !Doorways(B,Part) || !B.LocalOriginM.Equals(Point,.001)
				|| FMath::Abs(B.YawDeg-(*New)[5]->AsNumber())>.001)
			{
				UE_LOG(LogTemp,Display,TEXT("[homes] template mismatch at %s (%s, %d doors, %d chairs and anchors, %d rooms)"),
					*Street,*B.BuildingId,B.InteriorDoors.Num(),B.Props.Num(),B.Rooms.Num());
				return Decline(TEXT("suite layout"));
			}
			Flats+=B.InteriorDoors.Num();
			Result->Apartments.Add(Street,MoveTemp(B));
		}
		Used.Add(Index);
		AddressesUsed.Add(Street);
		Instances[Index]=Extra[I];
	}
	if (Flats!=1344) { return Decline(TEXT("flat count")); }
	for (int32 I=Homes; I<Extra.Num(); ++I)
	{
		const int32 Part=static_cast<int32>(Extra[I]->AsArray()[0]->AsNumber());
		if (!Ids.IsValidIndex(Part) || !Ids[Part]->AsString().StartsWith(TEXT("mh01_"))
			|| Ids[Part]->AsString()==TEXT("mh01_leaf")) { return Decline(TEXT("module")); }
		Instances.Add(Extra[I]);
	}
	Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
	Report->SetArrayField(TEXT("instances"),MoveTemp(Instances));
	UE_LOG(LogTemp,Display,TEXT("[homes] %d halls, %d flats, %d repaired walk-ins, %d modules"),
		FittedHalls,Flats,RepairedStairs,Extra.Num()-Homes);
	return Result;
}

void FSpaceMeridianHomes::Furnish(FSpaceCityInteriorManifest& City) const
{
	int32 Count=0;
	for (auto& B : City.Buildings)
	{
		const auto* New=Apartments.Find(B.BuildingId);
		if (!New || New->ShellPartId!=B.ShellPartId) { continue; }
		City.TotalInteriorDoors+=New->InteriorDoors.Num()-B.InteriorDoors.Num();
		City.TotalFurnitureProps+=New->Props.Num()-B.Props.Num();
		// Keep the original ID, roster, entrance, envelope and district.
		// The streamed room list includes all original interaction anchors.
		B.Rooms=New->Rooms;
		B.Props=New->Props;
		B.InteriorDoors=New->InteriorDoors;
		++Count;
	}
	UE_LOG(LogTemp,Display,TEXT("[homes] fitted %d halls, %d door records in city"),Count,City.TotalInteriorDoors);
}

// All distances below are in building space. The louvers are visible through
// the windows. Their practical lights stay local to an occupied building and
// retire with its streamed furniture. Narrow cones limit spill through walls.
void FSpaceMeridianHomes::Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Unit, double LampScale,
	TArray<TWeakObjectPtr<USceneComponent>>& Components)
{
	if (!Site.GetWorld() || !Fitted(Unit)) { return; }
	const bool bGarden=Unit.ShellPartId==MeridianHomes::Crescent;
	const bool bWorkshop=Unit.ShellPartId==MeridianHomes::Tenement;
	const FLinearColor Linen(1.f,.818f,.607f);
	const FLinearColor Pearl(.793f,.898f,1.f);
	const FLinearColor Kiln(1.f,.635f,.344f);
	const FLinearColor House=bWorkshop ? Pearl : Linen;
	// These are the short rail diffusers in homes/commons.py and the
	// underside of the hanging cupboards in flats.py. Local X mirrors
	// with the service core. The cupboard rail always runs along local Y.
	static const bool bRails=FParse::Param(FCommandLine::Get(),TEXT("HouseLamps"));
	auto Rail=[&](const FVector& From,FLinearColor Tint,float Lumens,float Reach,bool bKitchen)
	{
		if (!bRails) { return; }
		auto* Panel=NewObject<URectLightComponent>(&Site);
		Panel->SetupAttachment(Site.GetRootComponent());
		Panel->SetMobility(EComponentMobility::Movable);
		Panel->SetRelativeLocation(ASpaceSite::SiteLocalCm(Unit.BuildingLocalToSiteM(From),true));
		// Map the long axis through the same address rotation and handedness
		// conversion as the furniture, including diagonal rows.
		const FVector Across=(bKitchen ? FVector::YAxisVector : FVector::XAxisVector)
			.RotateAngleAxis(Unit.YawDeg,FVector::UpVector);
		Panel->SetRelativeRotation(FRotationMatrix::MakeFromXY(-FVector::UpVector,ASpaceSite::SiteLocalDirection(Across,true)).Rotator());
		Panel->SetIntensityUnits(ELightUnits::Lumens);
		Panel->SetIntensity(static_cast<float>(Lumens*LampScale));
		Panel->SetLightColor(Tint);
		Panel->SetSourceWidth(bKitchen ? 227.f : 124.f);
		Panel->SetSourceHeight(bKitchen ? 5.7f : 12.9f);
		Panel->SetAttenuationRadius(Reach);
		Panel->SetSpecularScale(.68f);
		Panel->SetBarnDoorAngle(74.f);
		Panel->SetBarnDoorLength(7.f);
		Panel->SetCastShadows(false);
		Panel->SetAffectTranslucentLighting(false);
		Panel->SetVolumetricScatteringIntensity(0.f);
		Panel->MaxDrawDistance=bKitchen ? 815.f : 1430.f;
		Panel->MaxDistanceFadeRange=bKitchen ? 240.f : 460.f;
		Panel->RegisterComponent();
		Components.Add(Panel);
	};
	auto Beam=[&](const FVector& From, FLinearColor Tint, double Lumens, float Radius, float Cone, bool bPublic=false)
	{
		auto* Light=NewObject<USpotLightComponent>(&Site);
		Light->SetupAttachment(Site.GetRootComponent());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(ASpaceSite::SiteLocalCm(Unit.BuildingLocalToSiteM(From),true));
		Light->SetRelativeRotation(FRotator(-90.,0.,0.));
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetLightColor(Tint);
		Light->SetInnerConeAngle(Cone*.37f);
		Light->SetOuterConeAngle(Cone);
		Light->SetSourceRadius(bPublic ? 23.f : 14.f);
		Light->SetIntensity(static_cast<float>(Lumens*LampScale));
		Light->SetAttenuationRadius(Radius*100.f);
		Light->SetCastShadows(false);
		Light->SetAffectTranslucentLighting(false);
		Light->SetVolumetricScatteringIntensity(0.f);
		Light->MaxDrawDistance=bPublic ? 2110.f : 1280.f;
		Light->MaxDistanceFadeRange=bPublic ? 610.f : 421.f;
		Light->RegisterComponent();
		Components.Add(Light);
	};
	for (const auto& Room : Unit.Rooms)
	{
		if (Room.RoomId==TEXT("spine"))
		{
			if (!bGarden)
			{
				const double Axis=Room.LocalBoundsM.GetCenter().Y;
				// Every second ceiling panel is a live diffuser. The grille
				// and verticals in between are emissive geometry.
				for (int32 J=-4; J<=4; J+=2) { Beam({J*2.938,Axis,3.027},House,2210.,5.15f,68.f,true); }
			}
		}
		else if (Room.RoomId==TEXT("passage"))
		{
			const double X=Room.LocalBoundsM.GetCenter().X;
			if (bGarden)
			{
				for (int32 J=0; J<5; J+=2) { Beam({X,-4.181+J*1.508,2.54},Linen,825.,3.27f,54.f,true); }
			}
			else
			{
				for (int32 J=0; J<5; J+=2)
				{
					Beam({X,Room.LocalBoundsM.Min.Y+.977+J*1.28,2.973},House,1990.,4.79f,70.f,true);
				}
			}
		}
		else if (Room.Role==TEXT("salon") || Room.Role==TEXT("workshop"))
		{
			const double X=Room.LocalBoundsM.GetCenter().X, Y=Room.LocalBoundsM.Max.Y;
			Beam({X,Y-1.441,2.907},Linen,2190.,4.78f,68.f,true);
			Beam({X,Y-5.151,2.769},Room.LightColorRgb,1850.,4.23f,63.f);
			for (double S : {-1.,1.})
			{
				for (double Offset : {1.512,3.681,5.709})
				{
					Rail({X+S*2.957,Y-Offset,3.004},bWorkshop ? Pearl : Linen,983.f,409.f,false);
				}
			}
		}
		else if (Room.Role==TEXT("bathroom"))
		{
			const double X=Room.LocalBoundsM.GetCenter().X;
			Beam({X,Room.LocalBoundsM.Min.Y+1.367,2.952},Room.LightColorRgb,Room.LightLumens,3.59f,47.f);
		}
	}
	const int32 Count=Unit.InteriorDoors.Num();
	for (int32 I=0; I<Count; ++I)
	{
		const auto& D=Unit.InteriorDoors[I];
		const auto& Chair=Unit.Props[Unit.Props.Num()-Count+I];
		const double X=(I-.5*(Count-1))*7.6, Y=D.LocalPosM.Y;
		const double Hand=-D.SwingSign;
		Beam({D.LocalPosM.X,Y+1.604,3.021},House,1640.,4.39f,65.f);
		Beam({X-2.034*Hand,Y+4.412,3.021},Linen,1020.,3.86f,53.f);
		Rail({X+3.170*Hand,Y+1.641,1.934},Pearl,368.f,178.f,true);
		// Each reading corner has a different suspended task light, paired
		// with the seat when the authoring pass picks the daylight kit.
		const double Arm=FMath::Abs(Chair.LocalPosM.X-X);
		if (Arm<2.05)      { Beam({X+Hand*2.561,Y+5.637,2.146},Kiln,649.,2.77f,61.f); }
		else if (Arm<2.2)  { Beam({X+Hand*1.691,Y+4.728,2.984},Pearl,1190.,4.17f,67.f); }
		else if (Arm<2.35) { Beam({X+Hand*1.981,Y+5.61,2.779},Linen,1130.,3.93f,65.f); }
		else               { Beam({X+Hand*2.467,Y+4.18,2.588},Linen,816.,3.54f,64.f); }
	}
}
