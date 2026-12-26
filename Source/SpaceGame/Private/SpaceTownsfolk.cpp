#include "SpaceTownsfolk.h"
#include "SpaceFarCrowd.h"
#include "SpaceDailyPose.h"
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

bool FSpaceTownsfolk::Strolls()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStrollers"));
	return !bPrior;
}

bool FSpaceTownsfolk::Goods()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorGoods"));
	return !bPrior;
}

FSpaceTownsfolk::EDoes FSpaceTownsfolk::Does(const ASpaceNpc& Who)
{
	const FSpaceDailyLife* Life = Who.Daily.Get();
	if (const auto Job = FSpaceCarryErrand::Of(Who); Job && !Job->Over()) { return EDoes::Carry; }
	const bool bAtSlot = Who.bHasSmartClaim && Who.bArrivedAtSmartSlot, bKeeps = Who.RawRole == TEXT("merchant") || Who.RawRole == TEXT("trader") || Who.RawRole == TEXT("bartender") || Who.RawRole == TEXT("barista");
	if ((Life && Life->AtWork()) || (bAtSlot && Who.ActiveSmartClaim.SlotKindMask&(ESpaceSmartSlotKind::StandWorkbenchRepair|ESpaceSmartSlotKind::StandConsoleOperate))) { return EDoes::Work; }
	if (Who.StreetVelocity.Size() > 25.) { return EDoes::Stroll; }
	if (bAtSlot && (Who.ActiveSmartClaim.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter)) { return bKeeps ? EDoes::Work : EDoes::Buy; }
	if (Life && Who.GetWorld() && Who.GetWorld()->GetTimeSeconds() < Life->InLineTill) { return EDoes::Buy; }
	if (Who.Sitting > .5) { return EDoes::Rest; }
	FVector Goods;
	if ((Life && FSpaceDailyStreet::Before(Who, Goods, true)) || (bAtSlot && (Who.ActiveSmartClaim.SlotKindMask&ESpaceSmartSlotKind::StandKioskBrowse)) || (Who.Errand == ASpaceNpc::EErrand::Browse && Who.bThere && !Who.ChatWith.IsValid())) { return EDoes::Look; }
	if ((Life && Life->Company()) || Who.ChatWith.IsValid()) { return EDoes::Talk; }
	return bAtSlot || (Life && Life->Act() != SpaceDaily::EAct::None) ? EDoes::Rest : EDoes::Idle;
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
	// (On the walk itself, not on what stands beside it: the snap takes a floor up to 60 cm higher, and somebody stood on the water of a raised pool. -PriorHighGround)
	static const bool bPriorHigh = FParse::Param(FCommandLine::Get(), TEXT("PriorHighGround"));
	if (!bPriorHigh && (Floor-At).Dot(Site.GetActorUpVector()) > 32.) { return false; }
	return !Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor)
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Actor.Get());
		return IsValid(Other) && !Other->IsAway() && FVector::DistSquared(Floor, Other->FloorAt) < Apart*Apart;
	});
}

bool FSpaceTownsfolk::TalkFits(const ASpaceSite& Site, const FVector& At, const AActor* A, const AActor* B) const
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("TalkPlace")); // (until a film has shown it better)
	if (!bOn) { return true; }
	const FVector Up = Site.GetActorUpVector();
	for (const TObjectPtr<AActor>& Actor : Site.People)
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Who) || Who == A || Who == B || Who->Way.IsEmpty() || !Who->Daily || !Who->Daily->Laden()) { continue; }
		FVector From = Who->FloorAt;
		double Gone = 0.;
		for (const FVector& To : Who->Way)
		{
			if (FMath::Abs((To-At).Dot(Up)) < 250. && FMath::PointDistToSegment(At, From, To) < 170.) { return false; }
			// (Further off than this, they are done talking before anybody comes.)
			if ((Gone += FVector::Dist(From, To)) > 3000.) { break; }
			From = To;
		}
	}
	// Two who talk take up a metre and a half; whoever passes wants more than one beside them.
	const FVector One = FVector::VectorPlaneProject(FMath::Abs(Up.X) < .9 ? FVector::ForwardVector : FVector::RightVector, Up).GetSafeNormal();
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(TalkPlace), false);
	FCollisionResponseParams Scenery; Scenery.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	for (int32 I = 0; I < 4; ++I)
	{
		const FVector Dir = One.RotateAngleAxis(45.*I, Up)*420., Mid = At+Up*100.;
		double Free = 0.;
		for (const double Sign : {1., -1.})
		{
			FHitResult Hit;
			Free += Site.GetWorld()->LineTraceSingleByChannel(Hit, Mid, Mid+Dir*Sign, ECC_Visibility, Query, Scenery) ? Hit.Distance : 420.;
		}
		if (Free < 420.) { return false; }
	}
	return true;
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

ASpaceNpc* FSpaceTownsfolk::Make(ASpaceSite& Site, const TCHAR* As, const FVector& Floor, const FVector& Facing, const uint32 Seed)
{
	ASpaceNpc* Who = Site.GetWorld()->SpawnActor<ASpaceNpc>();
	if (!Who) { return nullptr; }
	Who->Stand(As, Seed ? Seed : Looks(Site, As, Floor), Floor, Facing, Site.GetActorUpVector(), -1, true);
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
	// Not beside a place somebody may come to: they ended up 60 cm apart, with their arms in each other.
	static const bool bPriorApart = FParse::Param(FCommandLine::Get(), TEXT("PriorApart"));
	const auto Alone = [&](const FVector& Spot)
	{
		bool bPlace = false;
		if (!bPriorApart) { Site.SmartObjects().VisitOpenSlots(Spot, 1.15f, ~ESpaceSmartSlotKind::CoverAny, false, [&](int32, double) { bPlace = true; }); }
		return !bPlace;
	};
	if (!Room(Site, At-Way*(.5*Apart), 250., A) || !Room(Site, At+Way*(.5*Apart), 250., B) || FMath::Abs((A-B).Dot(Up)) > 9. || !Alone(A) || !Alone(B) || !TalkFits(Site, At)) { return 0; }
	const FVector Out = (Up^Way)*(Dice.FRand() < .5f ? 1. : -1.);
	const bool bThree = Dice.FRand() < .36f && Room(Site, At+Out*(.86*Apart), 95., C) && FMath::Abs((C-A).Dot(Up)) < 9. && Alone(C);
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

int32 FSpaceTownsfolk::Corners(ASpaceSite& Site, const bool bFull, TFunctionRef<bool()> MakeRoom)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCorners"));
	if (bPrior || !Ward || Share < .4) { return 0; }
	TArray<int32> Near;
	for (const int32 I : LinesBy) { if (LineIs.IsValidIndex(I) && LineIs[I].Y > .1 && FVector::DistSquared(Lines[I].Key, Lines[I].Value) > 250.*250. && FMath::PointDistToSegmentSquared(Eye, Lines[I].Key, Lines[I].Value) < 1800.*1800.) { Near.Add(I); } }
	if (Near.IsEmpty()) { return 0; }
	const FVector Up = Site.GetActorUpVector();
	const UWorld& World = *Site.GetWorld();
	const APlayerController* PC = World.GetFirstPlayerController();
	FCollisionQueryParams Sight(FName(TEXT("TownCorner")), false, PC ? PC->GetPawn() : nullptr);
	FCollisionResponseParams Things; Things.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	const auto Blocked = [&](const FVector& A, const FVector& B) { return World.LineTraceTestByChannel(A, B, ECC_Visibility, Sight, Things); };
	int32 Came = 0;
	for (int32 Turn = 0; Turn < (bArrived ? 2*Near.Num() : 6) && Came < (bArrived ? 12 : 3); ++Turn)
	{
		CornerAt = (CornerAt+1)%(2*Near.Num());
		const int32 Which = Near[CornerAt/2];
		const auto& Line = Lines[Which];
		const FVector Way = FVector::VectorPlaneProject(CornerAt%2 ? Line.Key-Line.Value : Line.Value-Line.Key, Up).GetSafeNormal();
		if (Way.IsNearlyZero()) { continue; }
		const FVector Floor = FMath::ClosestPointOnSegment(Eye, Line.Key, Line.Value), From = Floor+Up*165.;
		FHitResult Hit;
		const double Far = World.LineTraceSingleByChannel(Hit, From, From+Way*4500., ECC_Visibility, Sight, Things) ? Hit.Distance : 4500.;
		if (Far < 1000.) { continue; } // (a wall: nobody looks that way for long)
		// Somebody there already, at a size one sees them at?
		const bool bThere = Site.People.ContainsByPredicate([&](const TObjectPtr<AActor>& Actor)
		{
			const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
			if (!IsValid(Who) || Who->IsAway()) { return false; }
			const FVector To = Who->FloorAt+Up*150.-From;
			const double Off = To.Size();
			return Off > 250. && Off < 3300. && To.Dot(Way) > .87*Off && !Blocked(From, From+To*(1.-50./Off));
		});
		if (bThere) { continue; }
		const FVector Side = Up^Way;
		bool bFilled = false, bRoom = !bFull;
		for (int32 Try = 0; Try < 9 && !bFilled; ++Try)
		{
			const FVector Middle = Floor+Way*Dice.FRandRange(800.f, FMath::Min(Far-150., 2700.));
			const FVector At = Middle+Side*((Dice.FRand() < .5f ? 1. : -1.)*Dice.FRandRange(.3f, .78f)*FMath::Clamp(HalfOf(Middle), 130., 600.));
			// (Seen from the corner, and not from where one is now.)
			if (Blocked(From, At+Up*150.)) { continue; }
			if (bArrived ? FVector::DistSquared(At, Lens) < 420.*420. : FVector::DistSquared(At, Lens) < 700.*700. || !Blocked(Lens, At+Up*165.) || !Blocked(Lens, At+Up*60.)) { continue; }
			if (!bRoom && !MakeRoom()) { break; } // (one goes for this view, not one for every try)
			bRoom = true;
			int32 Made = Dice.FRand() < .6f ? Stand(Site, At, 60.+110.*Dice.FRand()) : 0;
			if (!Made)
			{
				// Or somebody on their way, towards the corner.
				FVector A;
				if (!Room(Site, At, 170., A)) { continue; }
				ASpaceNpc* One = Make(Site, Role(Site), A, -Way);
				if (!One) { return Came; }
				Here.Add({One});
				One->Pace = Dice.FRandRange(98.f, 140.f);
				SetOff(Site, *One);
				Made = 1;
			}
			Came += Made; bFilled = true;
		}
		(bFilled ? Filled : Bare) += 1;
	}
	return Came;
}

void FSpaceTownsfolk::Onward(const int32 Line, const bool bBack, TArray<TPair<int32, bool>, TInlineAllocator<8>>& Out) const
{
	const FVector End = bBack ? Lines[Line].Key : Lines[Line].Value;
	for (const int32 I : LinesBy)
	{
		if (I == Line || !LineIs.IsValidIndex(I)) { continue; }
		if (FVector::DistSquared(Lines[I].Key, End) < 130.*130.) { Out.Emplace(I, false); }
		else if (FVector::DistSquared(Lines[I].Value, End) < 130.*130.) { Out.Emplace(I, true); }
	}
}

int32 FSpaceTownsfolk::AtWall(ASpaceSite& Site, const FVector& At, const FVector& Side)
{
	const FVector Up = Site.GetActorUpVector();
	FCollisionQueryParams Query(FName(TEXT("TownWall")), true);
	FCollisionResponseParams Built; Built.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	for (const double Hand : {1., -1.})
	{
		FHitResult Hit;
		const FVector From = At+Up*127., Out = Side*Hand;
		if (!Site.GetWorld()->LineTraceSingleByChannel(Hit, From, From+Out*320., ECC_Visibility, Query, Built) || Hit.Distance < 20.) { continue; }
		const FVector Front = FVector::VectorPlaneProject(-Hit.ImpactNormal, Up).GetSafeNormal();
		if (Front.Dot(Out) < .9) { continue; }
		FVector Floor;
		if (!Room(Site, Hit.ImpactPoint-Up*127.-Front*51., 150., Floor)) { continue; }
		// (A shop's open front has a wall too, four metres in: at the height of the knees there has to be one as well, and as near.)
		FHitResult Low;
		if (!Site.GetWorld()->LineTraceSingleByChannel(Low, Floor+Up*52., Floor+Up*52.+Front*90., ECC_Visibility, Query, Built) || FMath::Abs(Low.Distance-51.) > 14.) { continue; }
		ASpaceNpc* One = Make(Site, Dice.FRand() < .6f ? TEXT("mechanic") : TEXT("worker"), Floor, Front);
		if (!One) { return 0; }
		Here.Add({One});
		One->bOnWalks = true;
		TArray<FVector> There{Floor};
		One->Begin(ASpaceNpc::EErrand::Inspect, Floor, 50.+80.*Dice.FRand(), INDEX_NONE, &There);
		One->ErrandFace = Front;
		return 1;
	}
	return 0;
}

int32 FSpaceTownsfolk::Prepare(ASpaceSite& Site, int32 All, const int32 MostHere, TFunctionRef<bool()> MakeRoom)
{
	if (!Ward || Share < .3 || LinesBy.IsEmpty()) { return 0; }
	const FVector Up = Site.GetActorUpVector();
	const UWorld& World = *Site.GetWorld();
	const double Now = World.GetTimeSeconds();
	const APlayerController* PC = World.GetFirstPlayerController();
	FCollisionQueryParams Sight(FName(TEXT("TownSeen")), false, PC ? PC->GetPawn() : nullptr);
	FCollisionResponseParams Things; Things.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	const auto Blocked = [&](const FVector& A, const FVector& B) { return World.LineTraceTestByChannel(A, B, ECC_Visibility, Sight, Things); };
	const auto Hidden = [&](const FVector& At)
	{
		const double Off = FVector::Dist(At, Lens);
		if (bArrived) { return Off > 420.; }
		if (Off > 1500. && Ahead.Dot((At-Lens)/Off) < .2) { return true; }
		return Off > 700. && Blocked(Lens, At+Up*165.) && Blocked(Lens, At+Up*60.);
	};
	const auto Hides = [&](const FVector& At, const FVector& Side, const double Wide) { return Hidden(At) && (bArrived || (Hidden(At+Side*Wide) && Hidden(At-Side*Wide))); };
	const auto Level = [&](const FVector& V) { return FVector::VectorPlaneProject(V, Up).GetSafeNormal(); };
	// Which line one is on.
	int32 On = INDEX_NONE;
	double Best = 1500.*1500.;
	for (const int32 I : LinesBy)
	{
		if (!LineIs.IsValidIndex(I) || FVector::DistSquared(Lines[I].Key, Lines[I].Value) < 30.*30.) { continue; }
		if (const double Off = FMath::PointDistToSegmentSquared(Eye, Lines[I].Key, Lines[I].Value); Off < Best) { Best = Off; On = I; }
	}
	if (On == INDEX_NONE) { return 0; }

	// Every place one can come to from here in forty metres, and the view on from it.
	TArray<FView> Views, Front;
	const FVector Foot = FMath::ClosestPointOnSegment(Eye, Lines[On].Key, Lines[On].Value);
	for (const bool bBack : {false, true})
	{
		const FVector End = bBack ? Lines[On].Key : Lines[On].Value, Way = Level(bBack ? Lines[On].Key-Lines[On].Value : Lines[On].Value-Lines[On].Key);
		Front.Add({Foot, Way, Way.Dot(Ahead) > 0. ? 0. : 700., FVector::Dist(Foot, End), On, bBack}); // (first the way they look)
	}
	TSet<int32> Done;
	for (int32 I = 0; I < Front.Num() && I < 220 && Views.Num() < 40; ++I)
	{
		const FView V = Front[I];
		if (V.On > 4500. || V.Way.IsNearlyZero()) { continue; }
		if (!Views.ContainsByPredicate([&](const FView& W) { return FVector::DistSquared(W.At, V.At) < 500.*500. && W.Way.Dot(V.Way) > .94; })) { Views.Add(V); }
		if (V.Left > 900.) { Front.Add({V.At+(( V.bBack ? Lines[V.Line].Key : Lines[V.Line].Value)-V.At).GetSafeNormal()*900., V.Way, V.On+900., V.Left-900., V.Line, V.bBack}); continue; }
		TArray<TPair<int32, bool>, TInlineAllocator<8>> Next;
		Onward(V.Line, V.bBack, Next);
		for (const auto& [Line, bBack] : Next)
		{
			bool bWas = false;
			Done.Add(2*Line+bBack, &bWas);
			if (bWas) { continue; }
			const FVector& From = bBack ? Lines[Line].Value : Lines[Line].Key; const FVector& To = bBack ? Lines[Line].Key : Lines[Line].Value;
			Front.Add({From, Level(To-From), V.On+V.Left, FVector::Dist(From, To), Line, bBack});
		}
	}
	Views.Sort([](const FView& A, const FView& B) { return A.On < B.On; });
	if (Views.Num() > 16) { Views.SetNum(16); }

	int32 Came = 0;
	const int32 Allow = bArrived ? 12 : 2, Tries = bArrived ? 14 : 8; // (twice a second: no more than that in one frame)
	const auto Makes = [&](const int32 Many) // room for so many more, one going for each
	{
		for (int32 I = 0; I < Many; ++I) { if (All+Came+I < MostHere) { continue; } if (!MakeRoom()) { ++NoRoomLeft; return I > 0; } --All; }
		return true;
	};
	// Bare as they look now: somebody turns into it from a side way, or comes past from behind.
	if (!bArrived && View > 1 && InView < .7*View && Now > CalledAt+2.)
	{
		for (int32 Try = 0; Try < 24; ++Try)
		{
			const int32 Which = LinesBy[Dice.RandRange(0, LinesBy.Num()-1)];
			if (!LineIs.IsValidIndex(Which) || LineIs[Which].Y < .1) { continue; }
			int32 Line = Which;
			bool bBack = Dice.FRand() < .5f;
			const FVector At = FMath::Lerp(Lines[Line].Key, Lines[Line].Value, Dice.FRand());
			if (FVector::DistSquared(At, Eye) > 4500.*4500. || !Hidden(At)) { continue; }
			const FVector Goes = Level(bBack ? Lines[Line].Key-Lines[Line].Value : Lines[Line].Value-Lines[Line].Key);
			// Where they are after six and after twelve metres, going straight on.
			FVector P = At;
			bool bShows = false;
			for (int32 Step = 0; Step < 2 && !bShows; ++Step)
			{
				double Left = 600.;
				for (int32 Turn = 0; Turn < 12 && Left > 0.; ++Turn)
				{
					const FVector End = bBack ? Lines[Line].Key : Lines[Line].Value;
					const double Far = FVector::Dist(P, End);
					if (Far > Left) { P += (End-P)*(Left/Far); break; }
					Left -= Far; 
					const FVector Way = Level(bBack ? Lines[Line].Key-Lines[Line].Value : Lines[Line].Value-Lines[Line].Key);
					TArray<TPair<int32, bool>, TInlineAllocator<8>> Next;
					Onward(Line, bBack, Next);
					P = End;
					double Most = -.5; int32 To = INDEX_NONE; bool bTo = false;
					for (const auto& [N, bN] : Next) { if (const double D = Way.Dot(Level(bN ? Lines[N].Key-Lines[N].Value : Lines[N].Value-Lines[N].Key)); D > Most) { Most = D; To = N; bTo = bN; } }
					if (To == INDEX_NONE) { break; }
					Line = To; bBack = bTo;
				}
				const FVector To = P+Up*150.-Lens;
				const double Off = To.Size();
				bShows = Off > 400. && Off < 3800. && To.Dot(Ahead) > .82*Off && !Blocked(Lens, Lens+To*(1.-50./Off));
			}
			FVector A;
			if (!bShows || !Room(Site, At+(Up^Goes)*(Dice.FRandRange(-.5f, .5f)*LineIs[Which].X), 170., A) || !Hidden(A)) { continue; }
			if (!Makes(1)) { break; }
			const bool bBears = Dice.FRand() < .34f && !FSpaceCarryErrand::Enough(Site, A);
			ASpaceNpc* One = Make(Site, bBears ? (Dice.FRand() < .5f ? TEXT("dockhand") : TEXT("worker")) : Role(Site), A, Goes);
			if (!One) { break; }
			Here.Add({One}); Here.Last().Serves = Now+8.;
			One->Pace = Dice.FRandRange(112.f, 150.f);
			if (SetOff(Site, *One) && bBears) { FSpaceCarryErrand::Haul(*One, 0., Dice.FRand()*.89); }
			CalledAt = Now; ++Called; ++Came;
			break;
		}
	}
	for (int32 Turn = 0; Turn < (bArrived ? Views.Num() : FMath::Min(6, Views.Num())) && Came < Allow; ++Turn)
	{
		// (What they come to first is looked at every time, the rest in turn.)
		const int32 Which = bArrived || Turn < 3 ? Turn : 3+(ViewAt++)%FMath::Max(1, Views.Num()-3);
		if (!Views.IsValidIndex(Which)) { continue; }
		const FView& V = Views[Which];
		const double Busy = LineIs[V.Line].Y, Want = (Busy > .25 ? 10. : Busy > .1 ? 5. : 1.)*Share;
		const FVector From = V.At+Up*165.;
		FHitResult Hit;
		const double Far = World.LineTraceSingleByChannel(Hit, From, From+V.Way*4000., ECC_Visibility, Sight, Things) ? Hit.Distance : 4000.;
		if (Far < 900.) { continue; } // (a wall: nobody looks that way for long)
		TArray<const ASpaceNpc*, TInlineAllocator<32>> Have;
		for (const auto& Actor : Site.People)
		{
			const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
			if (!IsValid(Who) || Who->IsAway()) { continue; }
			const FVector To = Who->FloorAt+Up*150.-From;
			const double Off = To.Size();
			if (Off > 250. && Off < 3300. && To.Dot(V.Way) > .84*Off && !Blocked(From, From+To*(1.-50./Off))) { Have.Add(Who); }
		}
		for (FOne& One : Here) { if (Have.Contains(One.Who.Get())) { One.Serves = FMath::Max(One.Serves, Now); } }
		if (Have.Num() >= .7*Want) { continue; }
		// (From where they stand now: whatever is seen from here is in view already, and nobody is put there. Somebody walks in, above.)
		if (!bArrived && FVector::DistSquared(V.At, Foot) < 250.*250.) { continue; }
		bool bFilled = false;
		for (int32 Try = 0; Try < Tries && !bFilled; ++Try)
		{
			const FVector Middle = V.At+V.Way*Dice.FRandRange(500.f, FMath::Clamp(Far-150., 700., 2800.));
			int32 By = INDEX_NONE;
			double Near = 900.*900.;
			for (const int32 I : LinesBy) { if (LineIs.IsValidIndex(I)) { if (const double Off = FMath::PointDistToSegmentSquared(Middle, Lines[I].Key, Lines[I].Value); Off < Near) { Near = Off; By = I; } } }
			if (By == INDEX_NONE) { continue; }
			const FVector Along_ = Level(Lines[By].Value-Lines[By].Key), Side = Up^Along_;
			if (Along_.IsNearlyZero()) { continue; }
			const FVector At = FMath::ClosestPointOnSegment(Middle, Lines[By].Key, Lines[By].Value)+Side*((Dice.FRand() < .5f ? 1. : -1.)*Dice.FRandRange(.3f, .78f)*FMath::Min<double>(LineIs[By].X, 600.));
			const FVector To = At+Up*150.-From;
			if (To.Dot(V.Way) < .84*To.Size() || Blocked(From, At+Up*150.) || !Hides(At, Side, 90.)) { continue; }
			// (Those who stand stay in the picture and those who walk leave it: with half of them made to stand, two of three stood.)
			const bool bStrolls = Strolls();
			const float What = Dice.FRand(), Talks = !bStrolls ? .5f : TalkShare > .26 ? 0.f : .22f, Mends = Talks+(bStrolls ? .08f : .18f), Bears = bStrolls ? Mends+.14f : .8f, Pairs = bStrolls ? .66f : .9f;
			const int32 Many = What < Talks ? 2 : What >= Pairs ? 2 : 1;
			FVector A, B;
			if (!Room(Site, At, 170., A)) { continue; }
			if (!Makes(Many)) { break; }
			int32 Made = What < Talks ? Stand(Site, At, (bStrolls ? 30. : 60.)+(bStrolls ? 60. : 110.)*Dice.FRand()) : What < Mends ? AtWall(Site, At, Side) : 0;
			if (!Made)
			{
				const FVector Goes = Along_*(Along_.Dot(V.Way) < 0. == Dice.FRand() < .65f ? 1. : -1.); // (two of three towards whoever comes)
				const bool bBears = What < Bears && (!bStrolls || What >= Mends) && !FSpaceCarryErrand::Enough(Site, A);
				ASpaceNpc* One = Make(Site, bBears ? (Dice.FRand() < .5f ? TEXT("dockhand") : TEXT("worker")) : Role(Site), A, Goes);
				if (!One) { return Came; }
				Here.Add({One});
				One->Pace = Dice.FRandRange(98.f, 140.f);
				Made = 1;
				const bool bGoes = SetOff(Site, *One);
				if (bGoes && bBears) { FSpaceCarryErrand::Haul(*One, 0., Dice.FRand() < .3f ? .95 : Dice.FRand()*.89); }
				else if (bGoes && What >= Pairs && Room(Site, At+Side*68., 60., B) && FMath::Abs((A-B).Dot(Up)) < 12.)
				{
					if (ASpaceNpc* Two = Make(Site, Role(Site), B, One->Facing)) {
						Here.Add({Two}); Two->Pace = One->Pace; SetOff(Site, *Two); FSpaceDailyStreet::SideBySide(*One, *Two, 60.+90.*Dice.FRand()); Made = 2;
						// (And now and then a third on the other side.)
						FVector C;
						if (bStrolls && Dice.FRand() < .3f && Room(Site, At-Side*68., 60., C) && FMath::Abs((A-C).Dot(Up)) < 12. && Makes(3))
						{
							if (ASpaceNpc* Three = Make(Site, Role(Site), C, One->Facing)) { Here.Add({Three}); Three->Pace = One->Pace; SetOff(Site, *Three); FSpaceDailyStreet::AThird(*One, *Three); Made = 3; }
						}
					}
				}
			}
			for (int32 I = Here.Num()-1; I >= FMath::Max(0, Here.Num()-Made); --I) { Here[I].Serves = Now+4.; }
			Came += Made; bFilled = true;
		}
		(bFilled ? Filled : Bare) += 1;
	}
	return Came;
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
		const bool bBears = !bTwo && Dice.FRand() < .34f && !FSpaceCarryErrand::Enough(Site, A);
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
		if (!bTwo && Dice.FRand() < (Goods() && LookShare < .12 ? .5f : .28f))
		{
			for (const int32 I : StallsBy)
			{
				const FStall& Stall = Stalls[I];
				if ((Stall.For == EFor::Buy || Stall.For == EFor::Look) && S.Has(Stall.At, 900.) && (Stall.At-At).Dot(S.Way)*Goes > 1200. && !Kept(Stall.At) && Dice.FRand() < .3f) { Shop = &Stall; break; }
			}
		}
		FVector A, B;
		if (!Room(Site, At, 170., A) || (bTwo && (!Room(Site, At+Side*68., 95., B) || FMath::Abs((A-B).Dot(Up)) > 12.))) { continue; }
		const bool bBears = !bTwo && !Shop && Dice.FRand() < .36f && !FSpaceCarryErrand::Enough(Site, A);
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
			if (Far < 165. || Far > 300. || A.Facing.Dot(Gap) < .75*Far || B.Facing.Dot(-Gap) < .75*Far || !TalkFits(*A.Site, A.FloorAt+.5*Gap, &A, &B)) { continue; }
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

void FSpaceTownsfolk::FarAlong(ASpaceSite& Site, const TArray<int32>& Of)
{
	if (FSpaceFarCrowd::Asked() < 1 || LineIs.Num() != Lines.Num()) { return; }
	BeginFar(Site, Of);
}

void FSpaceTownsfolk::BeginFar(ASpaceSite& Site, const TArray<int32>& Of)
{
	TArray<FSpaceFarCrowd::FWay> Ways;
	for (const int32 I : Of) { if (Lines.IsValidIndex(I)) { Ways.Add({Lines[I].Key, Lines[I].Value, LineIs[I].X}); } }
	if (Ways.IsEmpty()) { return; }
	Far = MakeShared<FSpaceFarCrowd>();
	auto& Does_ = Far->Town;
	Does_.Call = [this, Here_ = TWeakObjectPtr<ASpaceSite>(&Site)](const TCHAR* As, const uint32 Seed, const FVector& At, const FVector& Ahead_, const double Speed, const bool bStands) -> AActor*
	{
		ASpaceSite* In = Here_.Get();
		FVector Floor;
		// (Not on top of something: somebody came to be on a planter, stood there with one foot over the edge and dropped off it.)
		if (!In || !Room(*In, At, 60., Floor) || FMath::Abs((Floor-At).Dot(In->GetActorUpVector())) > 28.) { return nullptr; }
		ASpaceNpc* Who = Make(*In, As, Floor, Ahead_, Seed);
		if (!Who) { return nullptr; }
		Here.Add({Who});
		Who->Pace = Speed; Who->Daily->bPlain = true;
		if (!bStands) { SetOff(*In, *Who); }
		Who->SetActorHiddenInGame(true);
		return Who;
	};
	Does_.Talk = [this](AActor& A, AActor& B) { FSpaceDailyStreet::Gather(*CastChecked<ASpaceNpc>(&A), *CastChecked<ASpaceNpc>(&B), 40.+80.*Dice.FRand(), Dice.RandRange(0, 96), Dice.FRand() < .3f); };
	Does_.Walk = [this](AActor& A, AActor& B) { FSpaceDailyStreet::SideBySide(*CastChecked<ASpaceNpc>(&A), *CastChecked<ASpaceNpc>(&B), 50.+90.*Dice.FRand()); };
	Does_.See = [](AActor& Actor)
	{
		ASpaceNpc& Who = *CastChecked<ASpaceNpc>(&Actor);
		FSpaceFarCrowd::FBody Is;
		Is.At = Who.FloorAt; Is.Facing = FVector::VectorPlaneProject(Who.Facing, Who.Up).GetSafeNormal(UE_SMALL_NUMBER, Who.Facing); Is.Speed = Who.StreetVelocity.Size();
		Is.bDressed = Who.HasAppearance() && Who.Body && Who.Body->GetSkeletalMeshAsset();
		if (Is.bDressed)
		{
			// (Unseen, their legs would stand still.)
			if (Who.IsHidden()) { Who.Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; }
			Is.Split = (Who.Body->GetSocketLocation(TEXT("foot_l"))-Who.Body->GetSocketLocation(TEXT("foot_r"))).Dot(Is.Facing)/FMath::Max(.5, Who.GetActorScale3D().X);
		}
		const auto& Shown = Who.Daily ? Who.Daily->Shown().Shown : SpaceDaily::FShown{};
		Is.bFree = Who.Mood == ASpaceNpc::EMood::Calm && !Who.IsOutOfIt() && !Who.bHasSmartClaim && !Who.InFocus() && !Who.InStreetTalk() && !Who.OnNeighbourWalk() && !Who.ChatWith.IsValid() && Who.Daily && !Who.Daily->Company() && !Who.Daily->Errand
			&& Shown.Item[0] == SpaceDaily::EItem::None && Shown.Item[1] == SpaceDaily::EItem::None;
		return Is;
	};
	Does_.Show = [](AActor& Actor)
	{
		ASpaceNpc& Who = *CastChecked<ASpaceNpc>(&Actor);
		Who.SetActorHiddenInGame(false);
		if (Who.Body && Who.HasDistantBody()) { Who.Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered; }
	};
	Does_.Pace = [](AActor& Actor, const double Speed, const double Seconds)
	{
		ASpaceNpc& Who = *CastChecked<ASpaceNpc>(&Actor);
		if (const double Is = Who.StreetVelocity.Size(); Is > 60.) { Who.Pace = FMath::Clamp(Who.Pace+(Speed-Is)*FMath::Min(1., 1.5*Seconds), 70., 190.); }
	};
	Does_.Nudge = [](AActor& Actor, const FVector& By)
	{
		ASpaceNpc& Who = *CastChecked<ASpaceNpc>(&Actor);
		if (FVector Floor; Who.FloorUnder(Who.FloorAt+By, Floor) && FMath::Abs((Floor-Who.FloorAt).Dot(Who.Up)) < 20.) { Who.WalkedFrom += Floor-Who.FloorAt; Who.FloorAt = Floor; }
	};
	Does_.LetGo = [this, Here_ = TWeakObjectPtr<ASpaceSite>(&Site)](AActor& Actor)
	{
		ASpaceNpc* Who = CastChecked<ASpaceNpc>(&Actor);
		const int32 At = Here.IndexOfByPredicate([Who](const FOne& One) { return One.Who == Who; });
		ASpaceSite* In = Here_.Get();
		if (!In || At == INDEX_NONE || Who->Site != In) { return false; }
		In->People.RemoveSingle(Who); Who->Destroy(); Here.RemoveAtSwap(At);
		return true;
	};
	Does_.Hidden = [this, Here_ = TWeakObjectPtr<ASpaceSite>(&Site)](const FVector& At, const bool bWall)
	{
		const ASpaceSite* In = Here_.Get();
		const FVector To = At-Lens;
		const double Off = To.Size();
		if (!In || Off < 400.) { return false; } // (their shadow, or their feet at the edge of the picture)
		if (!bWall && Ahead.Dot(To/Off) < .2) { return true; }
		const FVector Up = In->GetActorUpVector(), Side = 38.*FVector::CrossProduct(Up, To).GetSafeNormal();
		const APlayerController* PC = In->GetWorld()->GetFirstPlayerController();
		FCollisionQueryParams Sight(FName(TEXT("TownHidden")), false, PC ? PC->GetPawn() : nullptr);
		for (const FVector& Part : {Up*165., Up*105.+Side, Up*105.-Side, Up*30.}) { if (!In->GetWorld()->LineTraceTestByChannel(Lens, At+Part, ECC_Visibility, Sight)) { return false; } }
		return true;
	};
	Does_.Unseen = [this, Here_ = TWeakObjectPtr<ASpaceSite>(&Site)](const FVector& At) { const ASpaceSite* In = Here_.Get(); return In && Unseen(*In, At); };
	const FString Region = Site.People.IsEmpty() || !Cast<ASpaceNpc>(Site.People[0]) ? FString() : Cast<ASpaceNpc>(Site.People[0])->WardrobeRegion();
	// Company stands before stalls, a step behind whoever is served there, and by benches.
	for (const FStall& Stall : Stalls)
	{
		if (Stall.For == EFor::Sell || Stall.Facing.IsNearlyZero()) { continue; }
		const FVector Before = Stall.At+Stall.Facing.GetSafeNormal()*(Stall.For == EFor::Seat || Stall.For == EFor::Table ? 210. : -170.);
		FVector Floor;
		const bool bHere = Ways.ContainsByPredicate([&](const FSpaceFarCrowd::FWay& Way) { return FMath::PointDistToSegment(Before, Way.From, Way.To) < Way.Half+80.; });
		if (bHere && !Far->Spots.ContainsByPredicate([&](const FVector& Each) { return FVector::DistSquared(Each, Before) < 900.*900.; }) && Room(Site, Before, 140., Floor)) { Far->Spots.Add(Floor); }
	}
	// (Three hundred on 150 m of street stood shoulder to shoulder. Three of them to five metres of way: whoever is near by comes on top. -FarDense: as many as asked for.)
	double Long = 0.;
	for (const auto& Way : Ways) { Long += .01*FVector::Dist(Way.From, Way.To); }
	static const bool bDense = FParse::Param(FCommandLine::Get(), TEXT("FarDense"));
	Far->Begin(*Site.GetWorld(), Site.GetActorUpVector(), Ways, bDense ? FSpaceFarCrowd::Asked() : FMath::Min(FSpaceFarCrowd::Asked(), FMath::RoundToInt32(Long*.6)), Region);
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
	if (bBig && !Far && FSpaceFarCrowd::Asked() > 0 && LineIs.Num() == Lines.Num())
	{
		TArray<int32> Ways;
		for (int32 I = 0; I < Lines.Num(); ++I)
		{
			if (FVector::Dist(Lines[I].Key, Lines[I].Value) > 200. && FMath::PointDistToSegment(Eye, Lines[I].Key, Lines[I].Value) < 22000.) { Ways.Add(I); }
		}
		BeginFar(Site, Ways);
	}
	if (Far) { Far->SeenFrom(Lens); Far->Out(Abroad(Site.GetSiteTimeOfDayHours())); Far->Call(); }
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
	TalkShare = There.All > 7 ? static_cast<double>(There.Talking)/There.All : 0.;
	int32 Looking = 0;
	for (const auto& Actor : Site.People)
	{
		const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
		Looking += IsValid(Who) && !Who->IsAway() && !Who->IsOutOfIt() && !Who->IsHidden() && FVector::DistSquared(Who->FloorAt, Eye) < SeenCm*SeenCm && Does(*Who) == EDoes::Look;
	}
	LookShare = There.All > 7 ? static_cast<double>(Looking)/There.All : 0.;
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
		UE_LOG(LogTemp, Display, TEXT("[town] %s, %.1f h: %.0f m of walk near, wanted %d, there %d (talking %d, walking %d, selling %d, seated %d, at something %d, with a load %d, of the same looks within 15 m %d, standing too close %d, in the street %d, in view down it %d of %d), ours %d; empty views filled %d, not filled %d (called in from a side way %d, nobody free to go %d, out of the rooms %d); no room at %d counters, %d stalls, %d screens, %d tables"),
			*Site.SiteName(), Hour, MetresNear, Wanted, There.All, There.Talking, There.Walking, There.Selling, There.Seated, There.Busy, There.Laden, There.Twins, There.Close, OnStreet, InView, View, Here.Num(), Filled, Bare, Called, NoRoomLeft, FromRooms, Refused[0], Refused[1], Refused[2], Refused[4]);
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
	static const bool bPriorSeen = FParse::Param(FCommandLine::Get(), TEXT("PriorSeen"));
	const bool bSeen = Ward && !bPriorSeen && !bPriorInSight;
	const bool bHidden = !bSeen && !bPriorInSight && !bWet && View-InView > 2 && There.All > MostHere-4;
	if (Lack > 1 && FarTalk < (View > 6 ? 6 : 3) && Now > AheadAt+(bArrived ? 0. : 2.)) { AheadAt = Now; Room -= DownThere(Site); }
	// First of all what one sees from here and from where one comes to next.
	if (!bWet && bSeen)
	{
		Room -= Prepare(Site, There.All, MostHere, [&]()
		{
			// Whoever is furthest off, seen from none of those places, and out of sight now: behind the houses, in a shop, in a lane nobody looks into.
			int32 Last = INDEX_NONE;
			double Off = 900.*900.;
			for (int32 I = 0; I < Here.Num(); ++I)
			{
				const ASpaceNpc* Who = Here[I].Who.Get();
				if (!Who || Now-Here[I].Serves < 6. || !MayGo(Here[I]) || Who->InStreetTalk() || Who->OnNeighbourWalk() || Who->InFocus()) { continue; }
				if (const double D = FVector::DistSquared(Who->FloorAt, Eye); D > Off && Unseen(Site, Who->FloorAt)) { Off = D; Last = I; }
			}
			if (Last != INDEX_NONE && Dismiss(Last)) { return true; }
			static const bool bPriorLend = FParse::Param(FCommandLine::Get(), TEXT("PriorLend"));
			const bool bLent = !bPriorLend && Site.Patrons() && Site.Patrons()->Lend(Site, Eye, [&](const FVector& At) { return Unseen(Site, At); });
			FromRooms += bLent;
			return bLent;
		});
	}
	else if (!bWet)
	{
		Room -= Corners(Site, There.All >= MostHere, [&]()
		{
			// Whoever is furthest off and out of sight, and at nothing.
			int32 Last = INDEX_NONE;
			double Off = 2600.*2600.;
			for (int32 I = 0; I < Here.Num(); ++I)
			{
				const ASpaceNpc* Who = Here[I].Who.Get();
				if (!Who || Here[I].bPlaced || !MayGo(Here[I]) || (Who->Daily && Who->Daily->Company())) { continue; }
				if (const double D = FVector::DistSquared(Who->FloorAt, Eye); D > Off && Unseen(Site, Who->FloorAt)) { Off = D; Last = I; }
			}
			return Last != INDEX_NONE && Dismiss(Last);
		});
	}
	int32 Walk = bWet ? 0 : FMath::Clamp(FMath::Max(Street-OnStreet, (Lack+1)/2), 0, MostHere-There.All);
	// (Whoever is on the way to a street that is far from here is not in it yet: a town that wanted twenty-one had forty-two, all across its pad.)
	static const bool bPriorTown = FParse::Param(FCommandLine::Get(), TEXT("PriorTownSum"));
	if (!Ward && !bPriorTown) { Walk = FMath::Min(Walk, FMath::Max(0, Wanted+4-There.All)); }
	if (bOpen && !bWet && Groups*5 < Wanted && Now > MetAt+4. && (!Strolls() || TalkShare < .26)) { Meet(Site); }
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
