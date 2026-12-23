#include "SpaceStreetLife.h"
#include "SpaceStreetFits.h"
#include "SpaceMeridianQuarters.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceMeridianFinishes.h"
#include "SpaceMeridianFittings.h"
#include "SpaceMeridianSkyline.h"
#include "SpaceMeridianCivic.h"
#include "SpaceMeridianViaduct.h"
#include "SpaceMeridianHarbour.h"
#include "SpaceMeridianGalleries.h"

namespace StreetPlan
{
	using namespace SpacePlaceLayer;

	// Only the old arrangement keeps the props carried on these bearings.
	// Neither the active streets nor a build without this optional kit
	// should instance another surface over the dropped kerbs.
	static void LegacySupports(const FDoc& Report)
	{
		const FString Part = TEXT("mn32_legacy_plinths");
		const FString Package = TEXT("/Game/Art/Modular/MeridianSupports/SM_") + Part;
		if (!Report || !FPackageName::DoesPackageExist(Package)
			|| !FPackageName::DoesPackageExist(Package + TEXT("_c"))) { return; }

		const FRows *Ids = nullptr, *Blocks = nullptr, *Instances = nullptr;
		if (!Report->TryGetArrayField(TEXT("block_part_ids"), Ids)
			|| !Report->TryGetArrayField(TEXT("blocks"), Blocks) || Ids->Num() != Blocks->Num()
			|| !Report->TryGetArrayField(TEXT("instances"), Instances)) { return; }
		for (const auto& Value : *Ids)
		{
			if (Value->AsString() == Part) { return; }
		}
		FRows Row = {MakeShared<FJsonValueNumber>(Ids->Num())};
		for (int32 Index = 0; Index < 5; ++Index) { Row.Add(MakeShared<FJsonValueNumber>(0.)); }
		Append(Report, TEXT("blocks"), {MakeShared<FJsonValueString>(Package + TEXT(".SM_") + Part)});
		Append(Report, TEXT("block_part_ids"), {MakeShared<FJsonValueString>(Part)});
		Append(Report, TEXT("instances"), {MakeShared<FJsonValueArray>(MoveTemp(Row))});
	}

	static constexpr double CapitolPose[] = {32.32, 343.28, 3.5, 0.};

	static bool CapitolSeat(const FDoc& Report, const TCHAR* Prefix, const FRows*& Frame)
	{
		const FRows& Blocks = Report->GetArrayField(TEXT("blocks"));
		const FRows& Ids = Report->GetArrayField(TEXT("block_part_ids"));
		const FRows& Instances = Report->GetArrayField(TEXT("instances"));
		if (Blocks.Num() != Ids.Num()) { return false; }
		const FString Host = TEXT("mer_concord_capitol_140m");
		const FString Package = TEXT("/Game/Art/Modular/arden_meridian/SM_") + Host;
		int32 HostId = INDEX_NONE;
		for (int32 Index = 0; Index < Ids.Num(); ++Index)
		{
			const FString Id = Ids[Index]->AsString();
			if (Id.StartsWith(Prefix)) { return false; }
			if (Id != Host) { continue; }
			if (HostId != INDEX_NONE || Blocks[Index]->AsString() != Package + TEXT(".SM_") + Host) { return false; }
			HostId = Index;
		}
		if (HostId == INDEX_NONE || !FPackageName::DoesPackageExist(Package)) { return false; }
		Frame = nullptr;
		for (const auto& Entry : Instances)
		{
			const FRows* Row = nullptr;
			if (!Entry || !Entry->TryGetArray(Row) || Row->IsEmpty() || !(*Row)[0]
				|| (*Row)[0]->AsNumber() != HostId) { continue; }
			if (Frame || !Numbers(Row, 6)) { return false; }
			Frame = Row;
		}
		// Only the surveyed full-scale seat of the Meridian NEXT Capitol.
		if (!Frame) { return false; }
		for (int32 Axis = 0; Axis < 4; ++Axis)
		{
			if (FMath::Abs((*Frame)[Axis+2]->AsNumber() - CapitolPose[Axis]) > .0001) { return false; }
		}
		return true;
	}

	// Decorative relief only. Append the two fronts together or leave both
	// surveyed pavilions alone. No new landing, doorway, light or walk data.
	static bool FitCapitol(const FDoc& Report)
	{
		const FRows* Frame = nullptr;
		if (!CapitolSeat(Report, TEXT("rv01_"), Frame)) { return false; }
		const FRows& Blocks = Report->GetArrayField(TEXT("blocks"));
		FRows NewBlocks, NewIds, NewRows;
		const double Angle = FMath::DegreesToRadians(18.);
		const double C = FMath::Cos(Angle), S = FMath::Sin(Angle);
		for (const int32 Side : {-1, 1})
		{
			const FString Id = Side < 0 ? TEXT("rv01_tide") : TEXT("rv01_sky");
			const FString Part = TEXT("/Game/Art/Modular/MeridianReliefs/SM_") + Id;
			if (!FPackageName::DoesPackageExist(Part)) { return false; }
			// Each wing ends on a 39 m radius. Start at its mast and
			// step outward by half the 9 m depth of the terminal wall.
			const double X = CapitolPose[0] + Side * (22. + 39.*C + 4.5*S);
			const double Y = CapitolPose[1] - 28. + 39.*S - 4.5*C;
			const double Z = CapitolPose[2] + 17.5;
			FRows Row = {MakeShared<FJsonValueNumber>(Blocks.Num() + NewBlocks.Num()), (*Frame)[1],
				MakeShared<FJsonValueNumber>(X), MakeShared<FJsonValueNumber>(Y),
				MakeShared<FJsonValueNumber>(Z), MakeShared<FJsonValueNumber>(Side * 18.)};
			NewBlocks.Add(MakeShared<FJsonValueString>(Part + TEXT(".SM_") + Id));
			NewIds.Add(MakeShared<FJsonValueString>(Id));
			NewRows.Add(MakeShared<FJsonValueArray>(MoveTemp(Row)));
		}
		Append(Report, TEXT("blocks"), NewBlocks);
		Append(Report, TEXT("block_part_ids"), NewIds);
		Append(Report, TEXT("instances"), NewRows);
		return true;
	}


	static bool Check(const FDoc& Plan,const FDoc& Report,const FString& Name)
	{
		FString Schema,City;
		if (!Plan || !Report || !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("meridian_streets_v1")
			|| !Plan->TryGetStringField(TEXT("site"),City) || City!=Name) { return false; }
		for (const TCHAR* Key:{TEXT("blocks"),TEXT("block_part_ids"),TEXT("instances"),TEXT("npc_spots"),
			TEXT("lights"),TEXT("walk_paths")})
		{
			const FRows *A=nullptr,*B=nullptr;
			if (!Plan->TryGetArrayField(Key,A) || A->IsEmpty() || !Report->TryGetArrayField(Key,B)) { return false; }
		}
		return CheckPeople(Plan,Report,TEXT("street_"));
	}

	static bool Lane(const FDoc& Line,SpaceStreetFlow::FLane& Road,int32 Id)
	{
		const FRows *Grid=nullptr,*Signals=nullptr;
		int32 At,Fleet;
		double Length,Kph,First;
		FString Label;
		static const TCHAR* const Routes[]={TEXT("archives_out"),TEXT("archives_in"),TEXT("courts_out"),TEXT("courts_in"),
			TEXT("dispatch_out"),TEXT("dispatch_in"),TEXT("evening_out")};
		if (!Line || !Line->TryGetStringField(TEXT("id"),Label) || Label!=Routes[Id]
			|| !Line->TryGetArrayField(TEXT("samples"),Grid) || Grid->Num()<120 || Grid->Num()>4500
			|| !Line->TryGetNumberField(TEXT("stop"),At) || !Line->TryGetNumberField(TEXT("vehicles"),Fleet)
			|| !Line->TryGetNumberField(TEXT("length_m"),Length) || !Line->TryGetNumberField(TEXT("kph"),Kph)
			|| !Line->TryGetNumberField(TEXT("offset"),First) || !Line->TryGetNumberField(TEXT("axis"),Road.Axis)
			|| !Line->TryGetArrayField(TEXT("gates"),Signals)
			|| Road.Axis!=(Id<4 ? Id/2 : -1) || Signals->Num()!=(Id<4 ? 2 : 0)) { return false; }
		for (const auto& Tag:*Signals)
		{
			const FDoc* Gate=nullptr;
			int32 Signal;
			double Distance;
			if (!Tag->TryGetObject(Gate) || !(*Gate)->TryGetNumberField(TEXT("signal"),Signal)
				|| (Signal!=0 && Signal!=1) || !(*Gate)->TryGetNumberField(TEXT("distance"),Distance)) { return false; }
			Road.Gates[Signal]=Distance;
		}
		Road.Samples.reserve(Grid->Num());
		for (const auto& Row:*Grid)
		{
			const FRows* A=nullptr;
			if (!Row->TryGetArray(A) || !Numbers(A,9)) { return false; }
			auto& Pose=Road.Samples.emplace_back().Pose;
			Pose.Point={(*A)[0]->AsNumber(),(*A)[1]->AsNumber(),(*A)[2]->AsNumber()};
			Pose.X=(*A)[3]->AsNumber();
			Pose.Y=(*A)[4]->AsNumber();
			for (int J=0; J<4; ++J) { Pose.Tracks[J]=(*A)[5+J]->AsNumber(); }
		}
		if (!Road.Ready(Length,Kph,At,Fleet,First)) { return false; }
		if (Id!=0 && Id!=4) { return Road.Stop<0.; }
		if (Road.Stop<0.) { return false; }
		const auto Place=Road.At(Road.Stop);
		return Id==0 ? Place.Point.Distance({443.5,887.92,11.35})<.012 && Place.X<-.999
			: Place.Point.Distance({-72.08,348.5,3.779})<.012 && Place.Y>.999;
	}

	static bool Refit(const FDoc& Plan,const FRows& Ids,FRows& Instances,const FRows& Extra,
		TMap<int32,FVector2D>& OriginalSites)
	{
		const FRows* Adjustments=nullptr;
		if (!Plan->TryGetArrayField(TEXT("streets"),Adjustments) || Adjustments->Num()!=52+UE_ARRAY_COUNT(SpaceStreetFits::Survey)) { return false; }
		// Keep indices in place for saved entrances and other optional
		// layers. Reuse only the surveyed lane obstructions for street
		// fixtures. A stale model or placement cancels the whole overlay.
		TSet<int32> Used;
		int32 Next=0;
		for (const auto& Change:*Adjustments)
		{
			const FDoc* Item=nullptr;
			const FRows *From=nullptr,*To=nullptr,*Old=nullptr;
			FString Id;
			int32 Index,Part;
			if (!Change->TryGetObject(Item) || !(*Item)->TryGetNumberField(TEXT("host"),Index) || !Instances.IsValidIndex(Index)
				|| Used.Contains(Index) || !Instances[Index]->TryGetArray(Old) || (!Numbers(Old,6) && !Numbers(Old,9))
				|| !(*Item)->TryGetStringField(TEXT("part"),Id) || !(*Old)[0]->TryGetNumber(Part) || !Ids.IsValidIndex(Part)
				|| Ids[Part]->AsString()!=Id || !(*Item)->TryGetArrayField(TEXT("before"),From) || !Numbers(From,Old->Num()-2)
				|| !(*Item)->TryGetArrayField(TEXT("after"),To)) { return false; }
			for (int J=0; J<From->Num(); ++J)
			{
				if (FMath::Abs((*From)[J]->AsNumber()-(*Old)[J+2]->AsNumber())>.001) { return false; }
			}
			Used.Add(Index);
			if (To->IsEmpty())
			{
				if ((!Id.StartsWith(TEXT("mk")) && Id!=TEXT("meridian_next_olive_crown") &&
					Id!=TEXT("cdi_civic_library_pavilion_32m")) || !Extra.IsValidIndex(Next)) { return false; }
				Instances[Index]=Extra[Next++];
			}
			else
			{
				if (!Numbers(From,4) || !Numbers(To,7)) { return false; }
				const SpaceStreetFits::FLandmark* Site=nullptr;
				for (const auto& Fit:SpaceStreetFits::Survey)
				{
					if (Index==Fit.Index) { Site=&Fit; break; }
				}
				if (!Site || Id!=Site->Part) { return false; }
				const double Source[]={Site->X,Site->Y,Site->Base,Site->Yaw};
				const double Target[]={Site->NewX,Site->NewY,Site->Base,Site->Yaw,0.,0.,Site->Scale};
				for (int J=0; J<4; ++J)
				{
					if (FMath::Abs((*From)[J]->AsNumber()-Source[J])>.0001) { return false; }
				}
				for (int J=0; J<7; ++J)
				{
					if (FMath::Abs((*To)[J]->AsNumber()-Target[J])>.0001) { return false; }
				}
				OriginalSites.Add(Index,FVector2D(Site->X,Site->Y));
				FRows Row={(*Old)[0],(*Old)[1]};
				Row.Append(*To);
				Instances[Index]=MakeShared<FJsonValueArray>(MoveTemp(Row));
			}
		}
		for (int32 I=Next; I<Extra.Num(); ++I) { Instances.Add(Extra[I]); }
		return Next==52 && OriginalSites.Num()==UE_ARRAY_COUNT(SpaceStreetFits::Survey);
	}
}

bool FSpaceStreetLife::Parse(const FDoc& Plan)
{
	using namespace SpacePlaceLayer;
	const FRows *Lines=nullptr,*Heads=nullptr;
	if (!Plan->TryGetArrayField(TEXT("lanes"),Lines) || Lines->Num()!=7 ||
		!Plan->TryGetArrayField(TEXT("signals"),Heads) || Heads->Num()!=8) { return false; }
	int32 Total=0;
	Network.Lanes.reserve(Lines->Num());
	for (int32 I=0; I<Lines->Num(); ++I)
	{
		const FDoc* Row=nullptr;
		if (!(*Lines)[I]->TryGetObject(Row) || !StreetPlan::Lane(*Row,Network.Lanes.emplace_back(),I)) { return false; }
		Total+=static_cast<int32>(Network.Lanes.back().Cars.size());
	}
	if (Total!=38) { return false; }
	Network.Signals[0].Centre={400.,880.,11.39};
	Network.Signals[1].Centre={520.,880.,11.50};
	for (const auto& Entry:*Heads)
	{
		const FDoc* Row=nullptr;
		const FRows *A=nullptr,*B=nullptr;
		FHead Head;
		if (!Entry->TryGetObject(Row) || !(*Row)->TryGetNumberField(TEXT("signal"),Head.Junction)
			|| !(*Row)->TryGetNumberField(TEXT("axis"),Head.Axis) || Head.Junction!=Posts.Num()/4 || Head.Axis!=1-Posts.Num()%2
			|| !(*Row)->TryGetArrayField(TEXT("frame"),A) || !Numbers(A,4)
			|| !(*Row)->TryGetArrayField(TEXT("button"),B) || !Numbers(B,3)) { return false; }
		Head.Origin={(*A)[0]->AsNumber(),(*A)[1]->AsNumber(),(*A)[2]->AsNumber()};
		Head.Yaw=(*A)[3]->AsNumber();
		Head.Button={(*B)[0]->AsNumber(),(*B)[1]->AsNumber(),(*B)[2]->AsNumber()};
		Posts.Add(Head);
	}
	return true;
}

TSharedPtr<FSpaceStreetLife> FSpaceStreetLife::Apply(const FString& Name,const FString& Directory,
	const FDoc& Report,int32 After)
{
	using namespace SpacePlaceLayer;
	if (Name!=TEXT("meridian_next_v2")) { return {}; }
	if (FParse::Param(FCommandLine::Get(),TEXT("LegacyMeridianStreets")))
	{
		StreetPlan::LegacySupports(Report);
		return {};
	}
	auto Reject=[&Report](const TCHAR* What)->TSharedPtr<FSpaceStreetLife>
	{
		StreetPlan::LegacySupports(Report);
		UE_LOG(LogTemp,Warning,TEXT("[street-life] Cannot open %s, retaining original streets"),What);
		return {};
	};
	FString Text;
	FDoc Plan;
	FRows Blocks,Ids,Extra;
	if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_streets_v1.json"))) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan) ||
		!StreetPlan::Check(Plan,Report,Name)) { return Reject(TEXT("street manifest")); }
	auto Life=MakeShared<FSpaceStreetLife>();
	if (!Life->Parse(Plan)) { return Reject(TEXT("lane survey")); }
	if (!Resolve(Report,Plan,53,Blocks,Ids,Extra)) { return Reject(TEXT("street assets")); }
	FRows Instances=Report->GetArrayField(TEXT("instances"));
	TMap<int32,FVector2D> OriginalSites;
	if (!StreetPlan::Refit(Plan,Ids,Instances,Extra,OriginalSites)) { return Reject(TEXT("curbs")); }
	FRows Staff=Report->GetArrayField(TEXT("npc_spots"));
	if (After<0 || Staff.Num()<After) { return Reject(TEXT("resident roster")); }
	const auto& NewPeople=Plan->GetArrayField(TEXT("npc_spots"));
	Life->AddedResidents=NewPeople.Num();
	Staff.Insert(NewPeople,Staff.Num()-After);
	Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
	Report->SetArrayField(TEXT("instances"),MoveTemp(Instances));
	Report->SetArrayField(TEXT("npc_spots"),MoveTemp(Staff));
	Append(Report,TEXT("lights"),Plan->GetArrayField(TEXT("lights")));
	Append(Report,TEXT("walk_paths"),Plan->GetArrayField(TEXT("walk_paths")));
	MergeMarkers(Report,Plan);
	SpaceMeridianFinishes::Apply(Name,Directory,Report);
	// Use the kit combinations measured by the district builder. Each
	// optional layer can still fall back when its own packages are absent.
	const TCHAR* Args = FCommandLine::Get();
	const bool bDistricts = SpaceMeridianQuarters::FullDistricts() &&
		!FParse::Param(Args, TEXT("PriorMeridianSkyline"));
	auto UseKit = [Args, bDistricts](const TCHAR* Flag)
	{
		return bDistricts || FParse::Param(Args, Flag);
	};
	if (UseKit(TEXT("MeridianReliefs")))
	{
		const bool bAdded = StreetPlan::FitCapitol(Report);
		UE_LOG(LogTemp, Display, TEXT("[meridian-reliefs] Capitol fronts=%d"), bAdded ? 2 : 0);
	}
	if (UseKit(TEXT("MeridianFittings")))
	{
		Life->bFittedSignals = SpaceMeridianFittings::Apply(Report);
		if (!Life->bFittedSignals)
		{
			UE_LOG(LogTemp, Warning, TEXT("[meridian-fittings] Missing kit or changed sockets, keeping the surveyed posts"));
		}
	}
	if (UseKit(TEXT("MeridianSkyline")) && !SpaceMeridianSkyline::Apply(Report,OriginalSites))
	{
		UE_LOG(LogTemp, Warning, TEXT("[meridian-skyline] Missing kit or changed parcel, keeping the original towers"));
	}
	if (UseKit(TEXT("MeridianCivic")))
	{
		const FRows* Seat = nullptr;
		if (!StreetPlan::CapitolSeat(Report, TEXT("cp36_"), Seat) || !SpaceMeridianCivic::Apply(Report, Directory, *Seat))
		{
			UE_LOG(LogTemp, Warning, TEXT("[meridian-civic] Missing kit or changed survey, keeping the original court"));
		}
		else if (FParse::Param(FCommandLine::Get(), TEXT("HallMeter")))
		{
			static constexpr const double* At = StreetPlan::CapitolPose;
			Life->ChamberOriginM = FVector(At[0], At[1], At[2]);
		}
	}
	if (UseKit(TEXT("MeridianViaduct"))
		&& !SpaceMeridianViaduct::Apply(Report, Directory))
	{
		UE_LOG(LogTemp, Warning, TEXT("[meridian-viaduct] Missing kit or changed rail, keeping the original viaduct"));
	}
	if (UseKit(TEXT("MeridianHarbour"))
		&& !SpaceMeridianHarbour::Apply(Report, Directory, FParse::Param(FCommandLine::Get(), TEXT("HarbourLamps"))))
	{
		UE_LOG(LogTemp, Warning, TEXT("[meridian-harbour] Missing kit or changed shore, keeping the original harbour"));
	}
	if (UseKit(TEXT("MeridianGalleries"))
		&& !SpaceMeridianGalleries::Apply(Report, Directory))
	{
		UE_LOG(LogTemp, Warning, TEXT("[meridian-galleries] Missing kit or changed supports, keeping the original placement"));
	}
	UE_LOG(LogTemp,Display,TEXT("[street-life] Seven lanes, 38 vehicles, 3 walk-ins, %d residents, %d street fixtures"),
		Life->AddedResidents,Extra.Num());
	return Life;
}
