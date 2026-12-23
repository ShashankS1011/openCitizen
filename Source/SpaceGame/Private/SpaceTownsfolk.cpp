#include "SpaceTownsfolk.h"
#include "SpaceWardStreets.h"
#include "SpaceQuarterPatrons.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyRain.h"
#include "SpaceDailyStreet.h"
#include "SpaceGameMode.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceCarryLife.h"
#include "SpaceMetaHuman.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace SpaceTownsfolk
{
	constexpr double SeenCm = 6000., GoneCm = 12000., Apart = 104.;
	constexpr int32 Most = 30, MostAll = 40, MostSelling = 4;
	constexpr int32 MostWard = 44, MostAllWard = 60; // (with the guests and the walkers a big city has already)

	bool On()
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorTownsfolk")) || FParse::Param(FCommandLine::Get(), TEXT("PriorDaily"));
		return !bPrior;
	}

	/** How much of a town is out of doors at that hour. */
	double Abroad(const double Hour)
	{
		static const FVector2D Day[] = {{0., .1}, {5., .1}, {6.5, .4}, {8.5, .85}, {11., .9}, {12., 1.}, {14., 1.}, {15.5, .85}, {18., 1.}, {20.5, .8}, {22.5, .3}, {24., .1}};
		for (int32 I = 1; I < UE_ARRAY_COUNT(Day); ++I)
		{
			if (Hour <= Day[I].X) { return FMath::Lerp(Day[I-1].Y, Day[I].Y, (Hour-Day[I-1].X)/(Day[I].X-Day[I-1].X)); }
		}
		return .1;
	}

	bool Sells(const FString& Role) { return Role == TEXT("trader") || Role == TEXT("bartender") || Role == TEXT("merchant") || Role == TEXT("water_merchant"); }

	/** Every place of the registry that somebody can stand or sit at. */
	template <typename F> void EachSlot(const ASpaceSite& Site, F&& Do)
	{
		for (int32 I = 0, Left = Site.SmartObjects().LiveSlotCount(); I < 60000 && Left > 0; ++I)
		{
			FSpaceSmartObjectClaim Slot;
			if (!Site.SmartObjects().GetSlotInfo(I, Slot)) { continue; }
			--Left;
			if (Slot.bAllowNpc && !(Slot.SlotKindMask&(ESpaceSmartSlotKind::CombatCoverLow|ESpaceSmartSlotKind::CombatCoverHigh))) { Do(I, Slot); }
		}
	}
}
using namespace SpaceTownsfolk;

void FSpaceTownsfolk::Keepers(ASpaceSite& Site)
{
	// (The big cities have counters and posts of their own making.)
	if (!On() || Site.QuarterWalks || Site.OrbitalShuttle || Site.Spots.Num() > 60) { return; }
	TArray<FStall> Counters;
	EachSlot(Site, [&](const int32 Id, const FSpaceSmartObjectClaim& Slot)
		{ if (Slot.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter) { Counters.Add({Id, Slot.EntryStandWorldCm, Slot.FacingWorld, EFor::Sell}); } });
	int32 Moved = 0;
	for (ASpaceSite::FSpot& Spot : Site.Spots)
	{
		if (!Sells(Spot.Role) || Spot.Pose != TEXT("stand") || Spot.bSocial || !Spot.Windows.IsEmpty()) { continue; }
		int32 Best = INDEX_NONE;
		double Near = 3200.;
		for (int32 I = 0; I < Counters.Num(); ++I)
		{
			const FVector To = Counters[I].At-Spot.AtCm;
			if (FMath::Abs(To.Dot(Site.GetActorUpVector())) < 90. && To.Size() < Near) { Near = To.Size(); Best = I; }
		}
		if (Best == INDEX_NONE) { continue; }
		Spot.AtCm = Counters[Best].At; Spot.Facing = Counters[Best].Facing; Spot.Pose = TEXT("serve"); Spot.bStall = true;
		Counters.RemoveAtSwap(Best);
		++Moved;
	}
	if (Moved > 0) { UE_LOG(LogTemp, Display, TEXT("[town] %s: %d who sell stand behind a counter now"), *Site.SiteName(), Moved); }
}

// What somebody wears and which head they have never changes: asked for once each.
static const FString& Clothes(const FString& Role, const uint32 Seed, const FString& Region)
{
	static TMap<FString, FString> Known;
	const FString Key = FString::Printf(TEXT("%s|%u|%s"), *Role, Seed, *Region);
	if (const FString* Have = Known.Find(Key)) { return *Have; }
	if (Known.Num() > 4000) { Known.Reset(); }
	return Known.Add(Key, SpaceMetaHuman::StreetFigure(Role, static_cast<int32>(Seed), Region));
}

static const FString& Head(const FString& Role, const uint32 Seed)
{
	static TMap<FString, FString> Known;
	const FString Key = FString::Printf(TEXT("%s|%u"), *Role, Seed);
	if (const FString* Have = Known.Find(Key)) { return *Have; }
	if (Known.Num() > 4000) { Known.Reset(); }
	return Known.Add(Key, SpaceMetaHuman::HeadOf(Role, static_cast<int32>(Seed)));
}

FSpaceTownsfolk::FNear FSpaceTownsfolk::Near(const ASpaceSite& Site, const FVector& Eye, const double RangeCm)
{
	FNear Out;
	TArray<TPair<FVector, FString>> Worn;
	for (const auto& Actor : Site.People)
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Who) || Who->IsAway() || Who->IsOutOfIt() || Who->IsHidden() || FVector::DistSquared(Who->FloorAt, Eye) > RangeCm*RangeCm) { continue; }
		++Out.All;
		if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { ++Out.Laden; }
		const FString Looks = Clothes(Who->RawRole, Who->PortraitSeed, Who->WardrobeRegion())+Head(Who->RawRole, Who->PortraitSeed);
		Out.Twins += Worn.ContainsByPredicate([&](const auto& One) { return One.Value == Looks && FVector::DistSquared(One.Key, Who->FloorAt) < 1500.*1500.; });
		Worn.Emplace(Who->FloorAt, Looks);
		if (Who->bThere && Who->Sitting < .5) { Out.Close += FSpaceDailyLife::WhoStands(*Who, Who->FloorAt, 72.) != nullptr; }
		const bool bAtSlot = Who->bHasSmartClaim && Who->bArrivedAtSmartSlot;
		if (bAtSlot && (Who->ActiveSmartClaim.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter)) { ++Out.Selling; }
		else if (Who->Sitting > .5) { ++Out.Seated; }
		else if (Who->StreetVelocity.Size() > 25.) { ++Out.Walking; }
		else if ((Who->Daily && Who->Daily->Company()) || Who->ChatWith.IsValid()) { ++Out.Talking; }
		else if (bAtSlot || (Who->Daily && Who->Daily->Act() != SpaceDaily::EAct::None)) { ++Out.Busy; }
	}
	return Out;
}

int32 FSpaceTownsfolk::Furnish(ASpaceSite& Site)
{
	auto& Slots = Site.SmartObjects();
	const FName Key(*(Site.SiteName()+TEXT(":town")));
	Slots.UnregisterSite(Key);
	const FVector Up = Site.GetActorUpVector();
	int32 Sets = 0;
	TInlineComponentArray<UInstancedStaticMeshComponent*> All(&Site);
	for (const UInstancedStaticMeshComponent* Many : All)
	{
		const UStaticMesh* Mesh = Many ? Many->GetStaticMesh() : nullptr;
		if (!Mesh) { continue; }
		const FString Name = Mesh->GetName();
		const bool bTables = Name.Contains(TEXT("mkst_cafe_bistro_patio_set_3m")), bCart = Name.Contains(TEXT("mkst_street_food_synth_cart_3m"));
		if (!bTables && !bCart) { continue; }
		// (Measured in the model's own file. Which way that lies here is told by the deeper side: the planters of the one, the awning of the other.)
		const FBox Box = Mesh->GetBoundingBox();
		const bool bDeepBack = -Box.Min.Y > Box.Max.Y;
		const double Turn = bTables == bDeepBack ? 1. : -1.;
		for (int32 I = 0; I < Many->GetInstanceCount(); ++I)
		{
			FTransform At;
			if (!Many->GetInstanceTransform(I, At, true)) { continue; }
			const auto Place = [&](const double X, const double Y, const double Z) { return At.TransformPosition(FVector(X, Turn*Y, Z)*100.); };
			const auto Add = [&](const TCHAR* Part, const TCHAR* Slot, const FSpaceSmartObjectRegistry::FFitted& Fit, const EFor For)
			{
				const int32 Id = Slots.RegisterFittedSlot(Key, Part, Slot, Fit);
				if (Id != INDEX_NONE) { Stalls.Add({Id, Fit.EntryCm, Fit.FacingWorld, For, Sets}); }
			};
			const auto Flat = [&](const FVector& Way) { return FVector::VectorPlaneProject(Way, Up).GetSafeNormal(); };
			if (bTables)
			{
				// Four chairs round a table, each a cushion half a metre up.
				static const FVector2D Chairs[] = {{-.85, .285}, {-.18, 1.03}, {.195, -.53}, {.85, .155}};
				const FVector Middle = Place(0., .22, 0.);
				for (const FVector2D& Chair : Chairs)
				{
					FSpaceSmartObjectRegistry::FFitted Fit;
					Fit.bSeat = true;
					Fit.HipCm = Place(Chair.X, Chair.Y, .545);
					const FVector Foot = Place(Chair.X, Chair.Y, 0.);
					Fit.FacingWorld = Flat(Middle-Foot);
					// (From the side away from the planters.)
					const FVector Side = Up^Fit.FacingWorld, Open = Flat(Place(0., 1., 0.)-Place(0., 0., 0.));
					Fit.EntryCm = Foot+Side*(Side.Dot(Open) < 0. ? -62. : 62.);
					// (On the paving, not on the model's own ground: whoever got up stood ten centimetres in it.)
					FVector Floor;
					if (Site.ValidateAndSnapSpawnFloor(Fit.EntryCm, Floor, false, true) && FMath::Abs((Floor-Fit.EntryCm).Dot(Up)) < 30.) { Fit.EntryCm += Up*(Floor-Fit.EntryCm).Dot(Up); }
					Add(TEXT("mkf_civic_planter_bench_4m"), TEXT("bench_seat_1"), Fit, EFor::Table);
				}
			}
			else
			{
				FSpaceSmartObjectRegistry::FFitted Fit;
				const FVector Front = Flat(Place(0., 1., 0.)-Place(0., 0., 0.));
				Fit.EntryCm = Place(0., -1.2, 0.); Fit.FacingWorld = Front;
				Add(TEXT("mkf_street_kiosk_counter_4m"), TEXT("vendor_post"), Fit, EFor::Sell);
				Fit.FacingWorld = -Front;
				for (const double X : {-.62, .62}) { Fit.EntryCm = Place(X, 1.38, 0.); Add(TEXT("mkf_street_kiosk_counter_4m"), TEXT("customer_left"), Fit, EFor::Buy); }
			}
			++Sets;
		}
	}
	return Sets;
}

void FSpaceTownsfolk::Learn(ASpaceSite& Site)
{
	bLearnt = true;
	Dice.Initialize(static_cast<int32>(GetTypeHash(Site.SiteName())*2654435761u+Site.PeopleSeed));
	for (int32 Which = 0; Which < Site.Paths.Num()+Site.Passages.Num(); ++Which)
	{
		const bool bPath = Which < Site.Paths.Num();
		const TArray<FVector>& Points = bPath ? Site.Paths[Which] : Site.Passages[Which-Site.Paths.Num()];
		for (int32 I = 1; I < Points.Num(); ++I) { Lines.Emplace(Points[I-1], Points[I]); }
		if (bPath && !Site.OpenWalks.Contains(Which) && Points.Num() > 2) { Lines.Emplace(Points.Last(), Points[0]); }
	}
	for (const TArray<FVector>& Way : Site.Passages)
	{
		if (Way.Num() < 2) { continue; }
		for (const bool bLast : {false, true})
		{
			const FVector In = bLast ? Way.Last() : Way[0], Out = bLast ? Way.Last(1) : Way[1];
			const bool bOnWalk = Site.Paths.ContainsByPredicate([&](const TArray<FVector>& Points)
			{
				for (int32 I = 1; I < Points.Num(); ++I) { if (FMath::PointDistToSegment(In, Points[I-1], Points[I]) < 300.) { return true; } }
				return false;
			});
			if (!bOnWalk && !Out.Equals(In, 50.)) { Doors.Emplace(In, (Out-In).GetSafeNormal()); }
		}
	}
	EachSlot(Site, [&](const int32 Id, const FSpaceSmartObjectClaim& Slot)
	{
		const bool bScreen = Slot.PartId.Contains(TEXT("holo_map")) || Slot.PartId.Contains(TEXT("comm_booth"));
		Stalls.Add({Id, Slot.EntryStandWorldCm, Slot.FacingWorld, Slot.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter ? EFor::Sell : Slot.bHasSeatHip ? EFor::Seat
			: Slot.SlotKindMask&ESpaceSmartSlotKind::StandKioskBrowse && !bScreen && Slot.Family.Contains(TEXT("stall")) ? EFor::Buy : EFor::Look});
	});
	const int32 Sets = Furnish(Site);
	// (Not up in orbit: a deck has its own company.)
	const ASpaceGameMode* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const APlanetActor* Planet = Game && !Lines.IsEmpty() ? Game->BodyAt(Lines[0].Key) : nullptr;
	bOnGround = Planet && FVector::Dist(Planet->GroundUnder(Lines[0].Key), Lines[0].Key) < 5000.;
	int32 Selling = 0;
	for (const FStall& Each : Stalls) { Selling += Each.Sells(); }
	UE_LOG(LogTemp, Display, TEXT("[town] %s: %d stretches of walk, %d places to stand or sit, %d of them behind a counter, %d cafe tables and food carts, %d doors, on the ground %d"), *Site.SiteName(), Lines.Num(), Stalls.Num(), Selling, Sets, Doors.Num(), bOnGround);
}

bool FSpaceTownsfolk::Unseen(const ASpaceSite& Site, const FVector& At) const
{
	const double Off = FVector::Dist(At, Lens);
	if (bArrived) { return Off > 420.; }
	if (Off < 1500.) { return false; }
	if (Ahead.Dot((At-Lens).GetSafeNormal()) < .2) { return true; }
	const FVector Up = Site.GetActorUpVector();
	const APlayerController* PC = Site.GetWorld()->GetFirstPlayerController();
	FCollisionQueryParams Sight(FName(TEXT("TownSight")), false, PC ? PC->GetPawn() : nullptr);
	return Site.GetWorld()->LineTraceTestByChannel(Lens, At+Up*165., ECC_Visibility, Sight) && Site.GetWorld()->LineTraceTestByChannel(Lens, At+Up*60., ECC_Visibility, Sight);
}

bool FSpaceTownsfolk::Room(const ASpaceSite& Site, const FVector& At, const double Apart, FVector& Floor) const
{
	if (!Site.ValidateAndSnapSpawnFloor(At, Floor, false, true)) { return false; }
	return !Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor)
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Actor.Get());
		return IsValid(Other) && !Other->IsAway() && FVector::DistSquared(Floor, Other->FloorAt) < Apart*Apart;
	});
}

const TCHAR* FSpaceTownsfolk::Role(const ASpaceSite& Site)
{
	static const TCHAR* Green[] = {TEXT("citizen"), TEXT("farmer"), TEXT("traveller"), TEXT("citizen"), TEXT("worker"), TEXT("citizen"), TEXT("mechanic"), TEXT("farmer"), TEXT("traveller"), TEXT("dockhand"), TEXT("citizen"), TEXT("pilot")};
	static const TCHAR* Dry[] = {TEXT("colonist"), TEXT("traveller"), TEXT("scrapper"), TEXT("colonist"), TEXT("worker"), TEXT("traveller"), TEXT("colonist"), TEXT("mechanic")};
	static const TCHAR* City[] = {TEXT("citizen"), TEXT("worker"), TEXT("traveller"), TEXT("citizen"), TEXT("merchant"), TEXT("citizen"), TEXT("traveller"), TEXT("mechanic"), TEXT("citizen"), TEXT("worker"), TEXT("pilot"), TEXT("citizen"), TEXT("traveller")};
	if (Ward) { return City[Dice.RandRange(0, UE_ARRAY_COUNT(City)-1)]; }
	return Site.SitePlace == FSpaceSystem::Kharis ? Dry[Dice.RandRange(0, UE_ARRAY_COUNT(Dry)-1)] : Green[Dice.RandRange(0, UE_ARRAY_COUNT(Green)-1)];
}

uint32 FSpaceTownsfolk::Looks(const ASpaceSite& Site, const TCHAR* As, const FVector& At)
{
	const FString Region = Site.People.IsEmpty() || !Cast<ASpaceNpc>(Site.People[0]) ? FString() : Cast<ASpaceNpc>(Site.People[0])->WardrobeRegion();
	const auto Of = [&](const FString& InRole, const uint32 Seed) { return Clothes(InRole, Seed, Region); };
	// (They walk about: whoever is within a street's length now may be beside them in a minute.)
	TSet<FString> Worn, Whole;
	for (const auto& Actor : Site.People)
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Other) || Other->IsAway() || FVector::DistSquared(Other->FloorAt, At) > 5000.*5000.) { continue; }
		const FString Wears = Of(Other->RawRole, Other->PortraitSeed);
		Worn.Add(Wears); Whole.Add(Wears+Head(Other->RawRole, Other->PortraitSeed));
	}
	uint32 Second = 0;
	for (int32 Try = 0; Try < 16; ++Try)
	{
		const uint32 Seed = Dice.GetUnsignedInt()|1u;
		const FString Wears = Of(As, Seed);
		if (Wears.IsEmpty() || !Worn.Contains(Wears)) { return Seed; }
		if (!Second && !Whole.Contains(Wears+Head(As, Seed))) { Second = Seed; }
	}
	return Second ? Second : Dice.GetUnsignedInt()|1u;
}

ASpaceNpc* FSpaceTownsfolk::Make(ASpaceSite& Site, const TCHAR* As, const FVector& Floor, const FVector& Facing)
{
	ASpaceNpc* Who = Site.GetWorld()->SpawnActor<ASpaceNpc>();
	if (!Who) { return nullptr; }
	Who->Stand(As, Looks(Site, As, Floor), Floor, Facing, Site.GetActorUpVector(), -1, true);
	Who->Settle(&Site, -1, true);
	if (!Who->Daily) { Who->Daily = MakeShared<FSpaceDailyLife>(); }
	Site.People.Add(Who);
	return Who;
}

bool FSpaceTownsfolk::Free(const ASpaceSite& Site, const FStall& Stall) const
{
	if (const double* Until = Shut.Find(Stall.Slot); Until && Site.GetWorld()->GetTimeSeconds() < *Until) { return false; }
	FSpaceSmartObjectClaim Info;
	return FVector::DistSquared(Stall.At, Eye) < SeenCm*SeenCm && Site.SmartObjects().GetSlotInfo(Stall.Slot, Info) && Info.ClaimHandle == INDEX_NONE && Unseen(Site, Stall.At);
}

ASpaceNpc* FSpaceTownsfolk::Settled(ASpaceSite& Site, const FStall& Stall, const TCHAR* As, const double Seconds)
{
	FVector Floor = Stall.At;
	const bool bSeat = Stall.For == EFor::Seat || Stall.For == EFor::Table;
	ASpaceNpc* Who = bSeat || Room(Site, Stall.At, 95., Floor) ? Make(Site, As, Floor, Stall.Facing) : nullptr;
	if (Who && !Who->OccupySmartSlotImmediate(Stall.Slot, Seconds)) { Site.People.RemoveSingle(Who); Who->Destroy(); Who = nullptr; }
	if (!Who) { Shut.Add(Stall.Slot, Site.GetWorld()->GetTimeSeconds()+240.); ++Refused[static_cast<int32>(Stall.For)]; return nullptr; }
	Here.Add({Who, Stall.For, true});
	return Who;
}

bool FSpaceTownsfolk::Sell(ASpaceSite& Site, const FStall& Stall)
{
	ASpaceNpc* Who = Settled(Site, Stall, TEXT("merchant"), 900.);
	if (Who) { Who->VisitPost = Stall.Slot; }
	return Who != nullptr;
}

int32 FSpaceTownsfolk::AtTable(ASpaceSite& Site)
{
	// (A table with nobody at it, the nearer the likelier.)
	TArray<int32> Good;
	for (const int32 I : StallsBy)
	{
		if (Stalls[I].For != EFor::Table || !Free(Site, Stalls[I])) { continue; }
		const FVector At = Stalls[I].At;
		if (!Here.ContainsByPredicate([&](const FOne& One) { return One.For == EFor::Table && One.Who.IsValid() && One.Who->bHasSmartClaim && FVector::DistSquared(One.Who->FloorAt, At) < 260.*260.; })) { Good.Add(I); }
	}
	if (Good.IsEmpty()) { return 0; }
	const int32 Set = Stalls[Good[Dice.RandRange(0, Good.Num()-1)]].Set;
	const int32 Want = Dice.FRand() < .4f ? 3 : 2;
	int32 Made = 0;
	for (const int32 I : Good) { if (Made < Want && Stalls[I].Set == Set) { Made += Settled(Site, Stalls[I], Role(Site), 60.+200.*Dice.FRand()) != nullptr; } }
	return Made;
}

int32 FSpaceTownsfolk::Buying(ASpaceSite& Site)
{
	TArray<int32> Good;
	for (const int32 I : StallsBy)
	{
		if (Stalls[I].For != EFor::Buy || !Free(Site, Stalls[I])) { continue; }
		const FVector At = Stalls[I].At;
		if (Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor)
			{
				const ASpaceNpc* Seller = Cast<ASpaceNpc>(Actor.Get());
				return IsValid(Seller) && Seller->bHasSmartClaim && Seller->bArrivedAtSmartSlot && (Seller->ActiveSmartClaim.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter) && FVector::DistSquared(Seller->FloorAt, At) < 370.*370.;
			})) { Good.Add(I); }
	}
	return !Good.IsEmpty() && Settled(Site, Stalls[Good[Dice.RandRange(0, Good.Num()-1)]], Role(Site), 22.+50.*Dice.FRand()) ? 1 : 0;
}

int32 FSpaceTownsfolk::Mending(ASpaceSite& Site)
{
	using SpaceDaily::EAct;
	TArray<int32> Good;
	for (const int32 I : StallsBy) { if (Stalls[I].For == EFor::Look && Free(Site, Stalls[I])) { Good.Add(I); } }
	if (Good.IsEmpty()) { return 0; }
	const FStall& Stall = Stalls[Good[Dice.RandRange(0, Good.Num()-1)]];
	FSpaceSmartObjectClaim Info;
	if (!Site.SmartObjects().GetSlotInfo(Stall.Slot, Info) || !Info.bHasHandIK || Info.bHasSeatHip) { Shut.Add(Stall.Slot, Site.GetWorld()->GetTimeSeconds()+900.); return 0; }
	const double Long = 70.+90.*Dice.FRand();
	ASpaceNpc* Who = Settled(Site, Stall, TEXT("mechanic"), Long);
	if (!Who) { return 0; }
	Here.Last().bMends = true;
	static const EAct Jobs[] = {EAct::PanelDriver, EAct::PanelScan, EAct::PanelWrench, EAct::PanelLamp, EAct::PanelWipe, EAct::PanelList};
	TArray<TPair<EAct, double>> There;
	const int32 First = Dice.RandRange(0, UE_ARRAY_COUNT(Jobs)-1);
	for (int32 I = 0; I < 5; ++I) { There.Emplace(Jobs[(First+I)%UE_ARRAY_COUNT(Jobs)], 13.+13.*Dice.FRand()); }
	FSpaceDailyLife::Duty(*Who, EAct::None, MoveTemp(There), FTransform(FRotationMatrix::MakeFromXZ(Info.FacingWorld, Site.GetActorUpVector()).ToQuat(), Info.HandIKTargetWorldCm));
	return 1;
}

bool FSpaceTownsfolk::SetOff(ASpaceSite& Site, ASpaceNpc& Who) const
{
	if (Ward)
	{
		// (The quarters have walks of their own, and whoever is out on them goes on along them the way they face.)
		Who.bOnWalks = true;
		return Site.Patrons() && Site.Patrons()->Wander(Who) && !Who.Way.IsEmpty();
	}
	const TArray<FVector>& Nodes = Site.NavNodes();
	if (Nodes.IsEmpty()) { return false; }
	FVector Goal = Who.FloorAt;
	double Best = -1.e9;
	for (int32 I = 0; I < 14; ++I)
	{
		const FVector& Node = Nodes[FMath::Min(Nodes.Num()-1, static_cast<int32>(Who.Chance()*Nodes.Num()))];
		const double Far = FVector::Dist(Node, Who.FloorAt);
		if (Far < 2000. || Far > 14000.) { continue; }
		const double Rank = -FMath::PointDistToSegment(Eye, Who.FloorAt, Node)-600.*Who.Chance();
		if (Rank > Best) { Best = Rank; Goal = Node; }
	}
	if (Best < -1.e8) { return false; }
	Who.Begin(ASpaceNpc::EErrand::Stroll, Goal, 3.+8.*Who.Chance());
	return !Who.Way.IsEmpty() && !Who.bThere;
}

/** Two or three who stand and talk, near something people come to as often as not. How many there are. */
int32 FSpaceTownsfolk::Company(ASpaceSite& Site)
{
	const FVector Up = Site.GetActorUpVector();
	for (int32 Try = 0; Try < 10; ++Try)
	{
		FVector At;
		const float Where = Dice.FRand();
		TArray<int32, TInlineAllocator<16>> Ways;
		if (Where < .25f) { for (int32 I = 0; I < Doors.Num(); ++I) { if (FVector::DistSquared(Doors[I].Key, Eye) < SeenCm*SeenCm && (Streets.IsEmpty() || InStreet(Doors[I].Key, 1500.))) { Ways.Add(I); } } }
		if (!Ways.IsEmpty())
		{
			// Before a door, to one side of the way in.
			const auto& Door = Doors[Ways[Dice.RandRange(0, Ways.Num()-1)]];
			At = Door.Key+Door.Value*Dice.FRandRange(260.f, 420.f)+(Up^Door.Value)*(Dice.FRandRange(150.f, 260.f)*(Dice.FRand() < .5f ? 1. : -1.));
		}
		else if (Where < .5f && Streets.Num() > 1)
		{
			// At a corner, where the two streets cross.
			const FStreet& S = Streets[0]; const FStreet& T = Streets[1];
			const FVector Over = (T.Way-S.Way*T.Way.Dot(S.Way)).GetSafeNormal();
			const double Lean = T.Way.Dot(Over);
			if (FMath::Abs(Lean) < .3) { continue; }
			const FVector Cross = T.At-T.Way*((T.At-S.At).Dot(Over)/Lean);
			At = Cross+S.Way*(Dice.FRandRange(260.f, 480.f)*(Dice.FRand() < .5f ? 1. : -1.))+Over*(Dice.FRandRange(260.f, 480.f)*(Dice.FRand() < .5f ? 1. : -1.));
		}
		else if (!StallsBy.IsEmpty() && Where < .8f)
		{
			const FStall& By = Stalls[StallsBy[Dice.RandRange(0, StallsBy.Num()-1)]];
			// (Where people go by, not round at the back.)
			if (Try < 7 && !Streets.IsEmpty() && !InStreet(By.At, 1000.)) { continue; }
			// (Behind whoever comes to it, clear of them.)
			At = By.Sells() ? By.At+By.Facing*Dice.FRandRange(480.f, 620.f) : By.At-By.Facing*Dice.FRandRange(230.f, 380.f);
			At += (Up^By.Facing)*Dice.FRandRange(-190.f, 190.f);
		}
		else
		{
			const int32 Which = LinesBy[Dice.RandRange(0, LinesBy.Num()-1)];
			const auto& Line = Lines[Which];
			// (More of them where more is going on.)
			if (Ward && Dice.FRand() > LineIs[Which].Y*3.) { continue; }
			const FVector Way = (Line.Value-Line.Key).GetSafeNormal();
			At = FMath::Lerp(Line.Key, Line.Value, Dice.FRand())+(Up^Way)*((Ward ? LineIs[Which].X*Dice.FRandRange(.45f, .72f) : Dice.FRandRange(170.f, 330.f))*(Dice.FRand() < .5f ? 1. : -1.));
		}
		const double Off = FVector::Dist(At, Eye);
		if (Off > SeenCm-400. || !Unseen(Site, At) || (Try < 7 && !Streets.IsEmpty() && !InStreet(At, 850.))) { continue; }
		if (const int32 Made = Stand(Site, At, 35.+110.*Dice.FRand())) { return Made; }
	}
	return 0;
}

int32 FSpaceTownsfolk::Stand(ASpaceSite& Site, const FVector& At, const double Long)
{
	const FVector Up = Site.GetActorUpVector();
	const FVector Way = FVector::VectorPlaneProject(FMath::Abs(Up.X) < .9 ? FVector::ForwardVector : FVector::RightVector, Up).GetSafeNormal().RotateAngleAxis(360.*Dice.FRand(), Up);
	FVector A, B, C;
	if (!Room(Site, At-Way*(.5*Apart), 250., A) || !Room(Site, At+Way*(.5*Apart), 250., B) || FMath::Abs((A-B).Dot(Up)) > 9.) { return 0; }
	const FVector Out = (Up^Way)*(Dice.FRand() < .5f ? 1. : -1.);
	const bool bThree = Dice.FRand() < .36f && Room(Site, At+Out*(.86*Apart), 95., C) && FMath::Abs((C-A).Dot(Up)) < 9.;
	// (Everybody has somewhere to go on to: what they turn to when they have done talking.)
	ASpaceNpc* Two[3] = {Make(Site, Role(Site), A, Way), Make(Site, Role(Site), B, -Way), bThree ? Make(Site, Role(Site), C, -Out) : nullptr};
	int32 Made = 0;
	for (ASpaceNpc* Who : Two) { if (Who) { SetOff(Site, *Who); Here.Add({Who}); ++Made; } }
	if (!Two[0] || !Two[1]) { return Made; }
	FSpaceDailyStreet::Gather(*Two[0], *Two[1], Long, Dice.RandRange(0, 96), Dice.FRand() < .5f);
	if (Two[2]) { FSpaceDailyStreet::JoinIn(*Two[2], *Two[0], Long*(.4+.5*Dice.FRand())); }
	return Made;
}

int32 FSpaceTownsfolk::DownThere(ASpaceSite& Site)
{
	if (!Streets.IsValidIndex(DownStreet)) { return 0; }
	const FStreet& S = Streets[DownStreet];
	const FVector Up = Site.GetActorUpVector(), Side = Up^S.Way;
	const double Here_ = (Eye-S.At).Dot(S.Way), Looks_ = S.Way.Dot(Ahead) < 0. ? -1. : 1.;
	const APlayerController* PC = Site.GetWorld()->GetFirstPlayerController();
	FCollisionQueryParams Sight(FName(TEXT("TownDown")), false, PC ? PC->GetPawn() : nullptr);
	for (int32 Try = 0; Try < 12; ++Try)
	{
		const double Off = bArrived ? Dice.FRandRange(900.f, 6000.f) : Dice.FRandRange(4200.f, 10800.f), From = Here_+Off*Looks_;
		if (From < S.From || From > S.To) { continue; }
		// (To the side, out of the way of those who go through: before a front or by a corner, not in the middle of the street.)
		const FVector At = S.At+S.Way*From+Side*((Dice.FRand() < .5f ? 1. : -1.)*Dice.FRandRange(.5f, .78f)*FMath::Clamp(HalfOf(S.At+S.Way*From), 220., 700.));
		if (!Unseen(Site, At) && FVector::Dist(At, Eye) < 7200.) { continue; }
		// (To be seen by whoever comes up the street: in an arcade half of them stood behind a pillar.)
		const FVector Comes = S.At+S.Way*(From-Looks_*FMath::Min(Off, 2200.)), Level = Up*(At-Comes).Dot(Up);
		static const bool bPriorInSight = FParse::Param(FCommandLine::Get(), TEXT("PriorInSight"));
		if (!bPriorInSight && Try < 10 && Site.GetWorld()->LineTraceTestByChannel(Comes+Level+Up*165., At+Up*150., ECC_Visibility, Sight)) { continue; }
		if (const int32 Made = Stand(Site, At, 70.+110.*Dice.FRand())) { return Made; }
	}
	return 0;
}

double FSpaceTownsfolk::HalfOf(const FVector& P, double* Busy) const
{
	double Best = 600.*600., Half = 330., Often = .14;
	for (const int32 I : LinesBy)
	{
		if (!LineIs.IsValidIndex(I)) { continue; }
		const double Off = FMath::PointDistToSegmentSquared(P, Lines[I].Key, Lines[I].Value);
		if (Off < Best) { Best = Off; Half = LineIs[I].X; Often = LineIs[I].Y; }
	}
	if (Busy) { *Busy = Often; }
	return Half;
}

void FSpaceTownsfolk::Look(const ASpaceSite& Site)
{
	InView = View = FarTalk = 0; DownStreet = INDEX_NONE;
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorDownStreet"));
	if (bPrior || Streets.IsEmpty()) { return; }
	DownStreet = Streets.Num() > 1 && FMath::Abs(Streets[1].Way.Dot(Ahead)) > FMath::Abs(Streets[0].Way.Dot(Ahead)) ? 1 : 0;
	const FStreet& S = Streets[DownStreet];
	const FVector Up = Site.GetActorUpVector(), Way = S.Way*(S.Way.Dot(Ahead) < 0. ? -1. : 1.);
	// A market or the main street 8 to 12 at once, a side street 2 to 4; where the plan says quiet, it is quiet.
	double Busy = .3;
	if (Ward) { HalfOf(Eye, &Busy); double Next = 0.; HalfOf(Eye+Way*2500., &Next); Busy = FMath::Max(Busy, Next); }
	static const bool bPriorInSight = FParse::Param(FCommandLine::Get(), TEXT("PriorInSight"));
	View = FMath::RoundToInt((Busy > .25 ? 10. : Busy > .15 && !bPriorInSight ? 7. : Busy > .1 ? 4. : 1.)*Share);
	const APlayerController* PC = Site.GetWorld()->GetFirstPlayerController();
	FCollisionQueryParams Sight(FName(TEXT("TownView")), false, PC ? PC->GetPawn() : nullptr);
	for (const auto& Actor : Site.People)
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Who) || Who->IsAway()) { continue; }
		const FVector To = Who->FloorAt+Up*150.-Eye;
		const double Off = To.Size(), Along = To.Dot(Way);
		if (Off > 4000. && Off < 11500. && Along > 0. && S.Has(Who->FloorAt, 900.) && Who->Daily && Who->Daily->Company()) { ++FarTalk; }
		if (Off > SeenCm || Along < .84*Off) { continue; }
		InView += !Site.GetWorld()->LineTraceTestByChannel(Eye, Eye+To*(1.-60./FMath::Max(Off, 61.)), ECC_Visibility, Sight);
	}
}

/** Somebody on their way through, or two side by side. */
int32 FSpaceTownsfolk::Passing(ASpaceSite& Site, const bool bTwo)
{
	const FVector Up = Site.GetActorUpVector();
	for (int32 Try = 0; Try < 10; ++Try)
	{
		const int32 Which = LinesBy[Dice.RandRange(0, LinesBy.Num()-1)];
		const auto& Line = Lines[Which];
		if (Ward && Dice.FRand() > LineIs[Which].Y*3.) { continue; }
		const FVector Way = (Line.Value-Line.Key).GetSafeNormal()*(Ward && Dice.FRand() < .5f ? -1. : 1.), Side = Up^Way;
		const double Wide = Ward ? FMath::Clamp(LineIs[Which].X-70., 0., 150.) : 120.;
		const FVector At = FMath::Lerp(Line.Key, Line.Value, Dice.FRand())+Side*(Wide*Dice.FRandRange(-1.f, 1.f));
		const double Off = FVector::Dist(At, Eye);
		if (Off > SeenCm+1500. || !Unseen(Site, At)) { continue; }
		FVector A, B;
		if (!Room(Site, At, 170., A) || (bTwo && (!Room(Site, At+Side*68., 95., B) || FMath::Abs((A-B).Dot(Up)) > 12.))) { continue; }
		// (Every third of those alone is taking something somewhere.)
		const bool bBears = !bTwo && Dice.FRand() < .34f;
		ASpaceNpc* One = Make(Site, bBears ? (Dice.FRand() < .5f ? TEXT("dockhand") : TEXT("worker")) : Role(Site), A, Way);
		if (!One) { return 0; }
		Here.Add({One});
		if (!SetOff(Site, *One)) { return 1; }
		if (bBears) { FSpaceCarryErrand::Haul(*One, 0., Dice.FRand()); }
		if (!bTwo) { return 1; }
		if (const FVector First = FVector::VectorPlaneProject(One->Way[0]-One->FloorAt, Up); First.Size() > 60.) { One->Place(A, First.GetSafeNormal()); }
		ASpaceNpc* Two = Make(Site, Role(Site), B, One->Facing);
		if (!Two) { return 1; }
		Here.Add({Two});
		SetOff(Site, *Two);
		FSpaceDailyStreet::SideBySide(*One, *Two, 50.+90.*Dice.FRand());
		return 2;
	}
	return 0;
}

bool FSpaceTownsfolk::FStreet::Has(const FVector& P, const double Aside) const
{
	const double Along = (P-At).Dot(Way);
	return Along > From-200. && Along < To+200. && (P-At-Way*Along).Size() < Aside;
}

void FSpaceTownsfolk::FindStreets(const FVector& Up)
{
	Streets.Reset();
	// The walks near the eye, each made as long as those that go on straight from it.
	TArray<int32> Near = LinesBy;
	Near.Sort([&](const int32 A, const int32 B) { return FMath::PointDistToSegmentSquared(Eye, Lines[A].Key, Lines[A].Value) < FMath::PointDistToSegmentSquared(Eye, Lines[B].Key, Lines[B].Value); });
	for (const int32 I : Near)
	{
		const auto& Line = Lines[I];
		if (Streets.Num() > 1 || FMath::PointDistToSegment(Eye, Line.Key, Line.Value) > 1500.) { break; }
		FStreet One;
		One.Way = FVector::VectorPlaneProject(Line.Value-Line.Key, Up).GetSafeNormal();
		One.At = Line.Key;
		if (One.Way.IsNearlyZero() || Streets.ContainsByPredicate([&](const FStreet& S) { return FMath::Abs(S.Way.Dot(One.Way)) > .95; })) { continue; }
		for (const auto& Each : Lines)
		{
			const FVector Way = (Each.Value-Each.Key).GetSafeNormal();
			if (FMath::Abs(Way.Dot(One.Way)) < .985) { continue; }
			for (const FVector& P : {Each.Key, Each.Value})
			{
				const double Along = (P-One.At).Dot(One.Way);
				if (FVector::VectorPlaneProject(P-One.At-One.Way*Along, Up).Size() < 250.) { One.From = FMath::Min(One.From, Along); One.To = FMath::Max(One.To, Along); }
			}
		}
		if (One.To-One.From > 3000.) { Streets.Add(One); }
	}
}

int32 FSpaceTownsfolk::Along(ASpaceSite& Site, const bool bTwo)
{
	if (Streets.IsEmpty()) { return 0; }
	const FVector Up = Site.GetActorUpVector();
	for (int32 Try = 0; Try < 14; ++Try)
	{
		// (The one they look down, more often than the one across.)
		const FStreet& S = Streets[Streets.Num() > 1 && Dice.FRand() < (FMath::Abs(Streets[1].Way.Dot(Ahead)) > FMath::Abs(Streets[0].Way.Dot(Ahead)) ? .72f : .28f) ? 1 : 0];
		const double Here_ = (Eye-S.At).Dot(S.Way), Looks_ = S.Way.Dot(Ahead) < 0. ? -1. : 1.;
		// At first anywhere in it; later from behind the eye, or from the far end.
		const bool bBehind = Dice.FRand() < (InView < View ? .2f : .4f);
		const double Off = bArrived ? Dice.FRandRange(-3000.f, 6000.f) : bBehind ? -Dice.FRandRange(1500.f, 3600.f) : Dice.FRandRange(2200.f, 10500.f);
		const double From = Here_+Off*Looks_;
		if (From < S.From || From > S.To) { continue; }
		const FVector Side = Up^S.Way;
		const FVector At = S.At+S.Way*From+Side*Dice.FRandRange(-260.f, 260.f);
		if (!Unseen(Site, At) && FVector::Dist(At, Eye) < 7200.) { continue; }
		// Towards the eye and past it; at the start some are past it already.
		double Goes = Off > 0. ? -Looks_ : Looks_;
		if (bArrived && Dice.FRand() < .3f) { Goes = -Goes; }
		FVector Goal = FVector::ZeroVector;
		double Best = 1500.;
		for (const FVector& Node : Site.NavNodes())
		{
			const double Far = ((Node-At).Dot(S.Way))*Goes;
			if (Far > Best && S.Has(Node, 300.)) { Best = Far*(.75+.25*Dice.FRand()); Goal = Node; }
		}
		if (Goal.IsZero() && !Ward) { continue; }
		// One in four of those alone has come for something at a stall on the way.
		const FStall* Shop = nullptr;
		const auto Kept = [&](const FVector& P) { return Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor) { const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get()); return IsValid(Who) && (FVector::DistSquared(Who->FloorAt, P) < 150.*150. || FVector::DistSquared(Who->ErrandAt, P) < 90.*90.); }); };
		if (!bTwo && Dice.FRand() < .28f)
		{
			for (const int32 I : StallsBy)
			{
				const FStall& Stall = Stalls[I];
				if ((Stall.For == EFor::Buy || Stall.For == EFor::Look) && S.Has(Stall.At, 900.) && (Stall.At-At).Dot(S.Way)*Goes > 1200. && !Kept(Stall.At) && Dice.FRand() < .3f) { Shop = &Stall; break; }
			}
		}
		FVector A, B;
		if (!Room(Site, At, 170., A) || (bTwo && (!Room(Site, At+Side*68., 95., B) || FMath::Abs((A-B).Dot(Up)) > 12.))) { continue; }
		const bool bBears = !bTwo && !Shop && Dice.FRand() < .36f;
		ASpaceNpc* One = Make(Site, bBears ? (Dice.FRand() < .5f ? TEXT("dockhand") : TEXT("worker")) : Role(Site), A, S.Way*Goes);
		if (!One) { return 0; }
		Here.Add({One});
		// From behind they are on their way past, others take their time.
		One->Pace = !bArrived && bBehind ? Dice.FRandRange(150.f, 172.f) : Dice.FRandRange(98.f, 150.f);
		if (Shop) { One->Begin(ASpaceNpc::EErrand::Browse, Shop->At, 14.+22.*Dice.FRand()); One->ErrandFace = Shop->Facing; }
		else if (Ward) { if (!SetOff(Site, *One)) { return 1; } }
		else { One->Begin(ASpaceNpc::EErrand::Stroll, Goal, 2.+4.*Dice.FRand()); }
		if (One->Way.IsEmpty() || One->bThere) { SetOff(Site, *One); return 1; }
		// (A cart drawn along on its float now and then, else a box, a sack, a case.)
		if (bBears) { FSpaceCarryErrand::Haul(*One, 0., Dice.FRand() < .3f ? .95 : Dice.FRand()*.89); }
		if (!bTwo) { return 1; }
		ASpaceNpc* Two = Make(Site, Role(Site), B, One->Facing);
		if (!Two) { return 1; }
		Here.Add({Two});
		Two->Pace = One->Pace;
		if (Ward) { SetOff(Site, *Two); }
		else { Two->Begin(ASpaceNpc::EErrand::Stroll, Goal, 2.+4.*Dice.FRand()); }
		FSpaceDailyStreet::SideBySide(*One, *Two, 60.+90.*Dice.FRand());
		return 2;
	}
	return 0;
}

void FSpaceTownsfolk::Meet(ASpaceSite& Site)
{
	const double Now = Site.GetWorld()->GetTimeSeconds();
	const auto Walks = [&](const FOne& One)
	{
		const ASpaceNpc* Who = One.Who.Get();
		return Who && !One.bMet && !Who->bHasSmartClaim && !Who->bThere && Who->Daily && !Who->Daily->Company() && !Who->Daily->Laden() && !Who->ChatWith.IsValid() && !Who->InStreetTalk() && !Who->OnNeighbourWalk()
			&& !Who->InFocus() && Who->StreetVelocity.Size() > 60. && InStreet(Who->FloorAt, 480.) && FVector::DistSquared(Who->FloorAt, Eye) < 4500.*4500. && FVector::DistSquared(Who->FloorAt, Eye) > 330.*330.;
	};
	for (int32 I = 0; I < Here.Num(); ++I)
	{
		if (!Walks(Here[I])) { continue; }
		for (int32 J = I+1; J < Here.Num(); ++J)
		{
			if (!Walks(Here[J])) { continue; }
			ASpaceNpc& A = *Here[I].Who; ASpaceNpc& B = *Here[J].Who;
			const FVector Gap = B.FloorAt-A.FloorAt;
			const double Far = Gap.Size();
			if (Far < 165. || Far > 300. || A.Facing.Dot(Gap) < .75*Far || B.Facing.Dot(-Gap) < .75*Far) { continue; }
			if (!FSpaceDailyStreet::Gather(A, B, 18.+40.*Dice.FRand(), Dice.RandRange(0, 96), Dice.FRand() < .3f)) { continue; }
			Here[I].bMet = Here[J].bMet = true;
			MetAt = Now;
			UE_LOG(LogTemp, Display, TEXT("[town] %s and %s meet in the street and stop for a word, %.0f cm apart"), *A.GetName(), *B.GetName(), Far);
			return;
		}
	}
}

bool FSpaceTownsfolk::Wards(ASpaceSite& Site)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorWardFolk"));
	if (bPrior || !Site.PassageWalks()) { return false; }
	Ward = FSpaceWardStreets::Get();
	if (!Ward) { return false; }
	// Over the roofs: whoever is in the street below belongs to the picture. (From higher than this nobody is drawn.)
	const FVector AtM = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Eye), true);
	if (const TOptional<double> Ground = Ward->GroundBelow(AtM, 140.)) { Eye = Site.ToWorld(FVector(AtM.X, AtM.Y, *Ground+1.7)); }
	if (!bLearnt) { bLearnt = bOnGround = true; Dice.Initialize(static_cast<int32>(GetTypeHash(Site.SiteName())*2654435761u+Site.PeopleSeed)); }
	if (SortedAt.IsSet() && FVector::DistSquared(SortedAt.GetValue(), Eye) < 1200.*1200.) { return true; }
	TArray<int32> Near;
	Ward->Near(Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Eye), true), .01*SeenCm+12., Near);
	Lines.Reset(); LineIs.Reset();
	for (const int32 Id : Near)
	{
		const FSpaceWardStreets::FPiece& Piece = Ward->Pieces[Id];
		for (int32 I = 1; I < Piece.PointsM.Num(); ++I) { Lines.Emplace(Site.ToWorld(FVector(Piece.PointsM[I-1])), Site.ToWorld(FVector(Piece.PointsM[I]))); LineIs.Emplace(Piece.HalfCm, Piece.PerMetre); }
	}
	return true;
}

void FSpaceTownsfolk::Update(ASpaceSite& Site)
{
	const bool bBig = Site.QuarterPatrons.IsValid();
	if (!On() || Site.OrbitalShuttle || Site.IsHidden() || ASpaceNpc::AreNpcsDisabled() || (!bBig && (Site.Spots.Num() < 8 || Site.NavNodes().IsEmpty()))) { return; }
	const APlayerController* PC = Site.GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager) { return; }
	Lens = Eye = PC->PlayerCameraManager->GetCameraLocation(); Ahead = PC->PlayerCameraManager->GetCameraRotation().Vector();
	if (bBig ? !Wards(Site) : false) { return; }
	if (!bLearnt) { Learn(Site); }
	if (!bOnGround || Lines.IsEmpty()) { return; }
	const bool bJust = !LastEye.IsSet() || FVector::DistSquared(Eye, LastEye.GetValue()) > FMath::Square(6000.);
	// (Flying over the streets: those come and go too fast for anybody to be put there.)
	const bool bHastens = !bJust && FVector::DistSquared(Eye, LastEye.GetValue()) > 1300.*1300.;
	LastEye = Eye;
	Filling = bJust ? 5 : FMath::Max(0, Filling-1);
	bArrived = Filling > 0;
	const double Now = Site.GetWorld()->GetTimeSeconds(), Hour = Site.GetSiteTimeOfDayHours();

	for (int32 I = Here.Num()-1; I >= 0; --I)
	{
		ASpaceNpc* Who = Here[I].Who.Get();
		// Hurt, hired or gone elsewhere: no longer ours to look after.
		if (!Who || Who->Site != &Site || Who->bCrew || Who->bDismissed || Who->IsOutOfIt() || Who->ShipAboard()) { if (Who) { Who->VisitPost = INDEX_NONE; } Here.RemoveAtSwap(I); }
	}
	const auto Dismiss = [&](const int32 I)
	{
		ASpaceNpc* Who = Here[I].Who.Get();
		if (Who->Mood != ASpaceNpc::EMood::Calm || Who->InFocus() || Who->InStreetTalk() || Who->OnNeighbourWalk()) { return false; }
		Who->ReleaseActiveSmartClaim();
		if (Who->Daily) { Who->Daily->Errand.Reset(); }
		Site.People.RemoveSingle(Who);
		Who->Destroy();
		Here.RemoveAtSwap(I);
		return true;
	};
	for (int32 I = Here.Num()-1; I >= 0; --I) { if (FVector::DistSquared(Eye, Here[I].Who->FloorAt) > GoneCm*GoneCm) { Dismiss(I); } }
	// (Whom one has just seen go round the corner is still there when one gets to it.)
	for (const FOne& One : Here) { if (ASpaceNpc* Who = One.Who.Get(); Who && Who->Daily && !bArrived && FVector::DistSquared(Eye, Who->FloorAt) < 1.4*SeenCm*SeenCm && !Unseen(Site, Who->FloorAt)) { Who->Daily->NoteInView(Now); } }
	static const bool bPriorKept = FParse::Param(FCommandLine::Get(), TEXT("PriorInSight"));
	const auto MayGo = [&](const FOne& One) { const ASpaceNpc* Who = One.Who.Get(); return bPriorKept || !Who || !Who->Daily || (One.For != EFor::Sell && !One.bMends && Who->Daily->MayVanish(Now)); };
	if (bStageStands) { for (int32 I = Here.Num()-1; I >= 0; --I) { Dismiss(I); } LastEye.Reset(); return; }

	// How many there is room and reason for.
	if (!SortedAt.IsSet() || FVector::DistSquared(SortedAt.GetValue(), Eye) > 1200.*1200.)
	{
		SortedAt = Eye;
		LinesBy.Reset(); StallsBy.Reset();
		for (int32 I = 0; I < Lines.Num(); ++I) { if (FMath::PointDistToSegmentSquared(Eye, Lines[I].Key, Lines[I].Value) < FMath::Square(SeenCm+1200.)) { LinesBy.Add(I); } }
		for (int32 I = 0; I < Stalls.Num(); ++I) { if (FVector::DistSquared(Eye, Stalls[I].At) < FMath::Square(SeenCm+1200.)) { StallsBy.Add(I); } }
	}
	if (LinesBy.IsEmpty()) { return; }
	FindStreets(Site.GetActorUpVector());
	MetresNear = 0.;
	double Due = 0.;
	for (const int32 Index : LinesBy)
	{
		const auto& Line = Lines[Index];
		const double Long = FVector::Dist(Line.Key, Line.Value);
		const int32 Steps = FMath::Max(1, FMath::CeilToInt(Long/500.));
		for (int32 I = 0; I < Steps; ++I)
		{
			const FVector At = FMath::Lerp(Line.Key, Line.Value, (I+.5)/Steps);
			const double Off = FVector::DistSquared(At, Eye);
			// (Between houses that high one sees one's own street, and the others as far as the corner.)
			if (Off > SeenCm*SeenCm || (Ward && Off > 2600.*2600. && !InStreet(At, 900.))) { continue; }
			MetresNear += .01*Long/Steps;
			if (Ward) { Due += .01*Long/Steps*LineIs[Index].Y; }
		}
	}
	Share = Abroad(Hour)*(1.-.55*(SpaceDailyRain::Falls() ? SpaceDailyRain::Falling : 0.));
	Wanted = FMath::RoundToInt((Ward ? FMath::Min(Due, static_cast<double>(MostWard)) : FMath::Min(MetresNear/9., static_cast<double>(Most)))*Share);
	const int32 MostHere = Ward ? MostAllWard : MostAll;
	Look(Site);
	const FNear There = Near(Site, Eye, SeenCm);
	OnStreet = 0;
	for (const auto& Actor : Site.People)
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
		OnStreet += IsValid(Who) && !Who->IsAway() && !Who->IsOutOfIt() && !Who->bHasSmartClaim && InStreet(Who->FloorAt, 480.) && FVector::DistSquared(Who->FloorAt, Eye) < SeenCm*SeenCm;
	}
	static const double Every = FParse::Param(FCommandLine::Get(), TEXT("CarryDay")) ? 10. : 30.; // (a filmed walk is judged by these)
	if (bJust || Now > SaidAt+Every)
	{
		SaidAt = Now;
		UE_LOG(LogTemp, Display, TEXT("[town] %s, %.1f h: %.0f m of walk near, wanted %d, there %d (talking %d, walking %d, selling %d, seated %d, at something %d, with a load %d, of the same looks within 15 m %d, standing too close %d, in the street %d, in view down it %d of %d), ours %d; no room at %d counters, %d stalls, %d screens, %d tables"),
			*Site.SiteName(), Hour, MetresNear, Wanted, There.All, There.Talking, There.Walking, There.Selling, There.Seated, There.Busy, There.Laden, There.Twins, There.Close, OnStreet, InView, View, Here.Num(), Refused[0], Refused[1], Refused[2], Refused[4]);
	}
	if (Wanted <= 0 || (Ward && bHastens)) { return; }
	// Nobody comes strolling into a fight.
	if (Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor) { const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get()); return IsValid(Who) && Who->Mood != ASpaceNpc::EMood::Calm && FVector::DistSquared(Who->FloorAt, Eye) < 9.e7; })) { return; }

	const bool bOpen = Hour > 6.5 && Hour < 21.5;
	int32 Selling = There.Selling;
	for (const int32 Index : StallsBy)
	{
		const FStall& Stall = Stalls[Index];
		if (!Stall.Sells() || !bOpen || Selling >= MostSelling || !Free(Site, Stall)) { continue; }
		// (One of the town's own keeps it, even when they have gone for a meal.)
		if (Site.Spots.ContainsByPredicate([&](const ASpaceSite::FSpot& Spot) { return Spot.bStall && FVector::DistSquared(Spot.AtCm, Stall.At) < 3600.; })) { continue; }
		if (Sell(Site, Stall)) { ++Selling; if (!bArrived) { break; } }
	}
	// After hours the stalls empty, and the streets with them: one at a time, and nobody before one's eyes.
	if (!bOpen || There.All > MostHere+2)
	{
		for (int32 I = Here.Num()-1; I >= 0; --I)
		{
			if ((bOpen && Here[I].For == EFor::Sell) || (!bOpen && There.All <= Wanted+6 && Here[I].For != EFor::Sell) || (bOpen && !MayGo(Here[I])) || !Unseen(Site, Here[I].Who->FloorAt)) { continue; }
			if (Dismiss(I)) { break; }
		}
	}
	int32 Buyers = 0, Tables = 0, Menders = 0;
	for (FOne& One : Here)
	{
		ASpaceNpc* Who = One.Who.Get();
		if (!Who || !One.bPlaced) { continue; }
		if (!Who->bHasSmartClaim)
		{
			// Got up, or gone on: like anybody else from now on.
			One.bPlaced = One.For == EFor::Sell;
			if (One.bMends) { One.bMends = false; FSpaceDailyLife::Duty(*Who, SpaceDaily::EAct::None, {}, {}); }
			continue;
		}
		if (FVector::DistSquared(Who->FloorAt, Eye) > SeenCm*SeenCm) { continue; }
		Buyers += One.For == EFor::Buy; Tables += One.For == EFor::Table; Menders += One.bMends;
	}
	const bool bWet = SpaceDailyRain::Falls();
	int32 Room = Wanted-There.All-(Selling-There.Selling), Allow = bArrived ? 14 : 3, Groups = There.Talking;
	// What one sees of a town is its street: twelve or so of its people belong on it, whoever else there is behind the houses.
	const int32 Street = Streets.IsEmpty() ? 0 : FMath::Min(Ward ? 24 : 13, FMath::CeilToInt((Ward ? .6 : .44)*Wanted));
	// (And what one sees of a street is what lies before one: thirty people round about were six in the picture.)
	const int32 Lack = bWet ? 0 : FMath::Clamp(View-InView, 0, MostHere-There.All);
	// (Sixty of them within sixty metres, all but three behind the houses and in the shops: the town was full, and the street before one stayed empty.)
	static const bool bPriorInSight = FParse::Param(FCommandLine::Get(), TEXT("PriorInSight"));
	const bool bHidden = !bPriorInSight && !bWet && View-InView > 2 && There.All > MostHere-4;
	if (Lack > 1 && FarTalk < (View > 6 ? 6 : 3) && Now > AheadAt+(bArrived ? 0. : 2.)) { AheadAt = Now; Room -= DownThere(Site); }
	int32 Walk = bWet ? 0 : FMath::Clamp(FMath::Max(Street-OnStreet, (Lack+1)/2), 0, MostHere-There.All);
	if (bOpen && !bWet && Groups*5 < Wanted && Now > MetAt+4.) { Meet(Site); }
	// Talks end and tables empty, and by then the town is full: two or three of those out of sight make way for others.
	if (!bArrived && !bWet && Now > MixedAt+4. && ((bOpen && Room < 3 && (Groups*5 < Wanted || Tables*8 < Wanted)) || Street-OnStreet > Walk || bHidden))
	{
		MixedAt = Now;
		int32 Gone = 0;
		for (int32 I = Here.Num()-1; I >= 0 && Gone < 3; --I)
		{
			const ASpaceNpc* Who = Here[I].Who.Get();
			if (!Here[I].bPlaced && Who && MayGo(Here[I]) && FVector::DistSquared(Who->FloorAt, Eye) < SeenCm*SeenCm && !InStreet(Who->FloorAt, 700.) && Unseen(Site, Who->FloorAt) && Dismiss(I)) { ++Gone; }
		}
		Room = FMath::Max(Room, 0)+Gone;
		Walk = FMath::Clamp(FMath::Max(Street-OnStreet, bHidden ? (View-InView+1)/2 : 0), 0, MostHere-There.All+Gone);
	}
	for (int32 I = 0; I < (bArrived ? 8 : 2) && Walk > 0; ++I)
	{
		const int32 Came = Along(Site, Walk > 1 && Dice.FRand() < .38f);
		if (!Came) { break; }
		Walk -= Came; Room -= Came;
	}
	while (Room > 0 && Allow-- > 0)
	{
		// First whoever is at something: at a table, buying, mending. Then a quarter in talk, and the rest on their way.
		int32 Came = 0;
		if (!bWet && Room > 1 && Tables*5 < Wanted && bOpen) { Came = AtTable(Site); Tables += FMath::Max(Came, 2); }
		else if (Room > 1 && Groups*5 < Wanted && !(bWet && Dice.FRand() < .8f)) { Came = Company(Site); Groups += FMath::Max(Came, 1); }
		else if (Buyers*2 < Selling && bOpen) { Came = Buying(Site); ++Buyers; }
		else if (Menders < 1+(Wanted > 20) && Wanted > 8 && bOpen) { Came = Mending(Site); ++Menders; }
		else if (Room > 1 && Groups*4 < Wanted && !(bWet && Dice.FRand() < .8f)) { Came = Company(Site); Groups += FMath::Max(Came, 1); }
		else { Came = Passing(Site, Room > 1 && Dice.FRand() < .4f); }
		Room -= Came;
	}
}
