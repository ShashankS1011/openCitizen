// Which way they face while they are at something. The act says it, and nobody else (-PriorFacing: whoever spoke last).
#include "SpaceDailyLife.h"
#include "SpacePieceFronts.h"

#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceAnimInstance.h"
#include "SpaceBodyThings.h"
#include "SpaceCarryLife.h"
#include "SpaceDailyStreet.h"
#include "SpaceGameMode.h"
#include "SpaceQuarterWalks.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "TimerManager.h"

using namespace SpaceDaily;

namespace
{
	bool PriorFacing() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFacing")); return bPrior; }

	FVector Level(const FVector& Way, const FVector& Up, const FVector& Else) { return FVector::VectorPlaneProject(Way, Up).GetSafeNormal(UE_SMALL_NUMBER, Else); }

	/** How far round to the right To is from Front, radians. */
	double Off(const FVector& Front, const FVector& To, const FVector& Up) { return FMath::Atan2(To.Dot(Up^Front), To.Dot(Front)); }

	bool AtHand(const FAct& Plan)
	{
		for (int I = 0; I < Plan.Count; ++I)
		{
			for (const FHand* H : {&Plan.Steps[I].L, &Plan.Steps[I].R}) { if (H->In == EFrame::Work || H->In == EFrame::Rest || H->In == EFrame::Second) { return true; } }
		}
		return false;
	}

	/** How far to something solid that way, at the height of a counter or of the chest. */
	double Solid(const UWorld& World, const FVector& Floor, const FVector& Up, const FVector& Way, const double Far, const AActor* Who)
	{
		FCollisionQueryParams Query(SCENE_QUERY_STAT(SpaceDailyFacing), true, Who);
		double Best = Far;
		for (const double High : {45., 75., 100., 135.})
		{
			FHitResult Hit;
			if (World.LineTraceSingleByChannel(Hit, Floor+Up*High, Floor+Up*High+Way*Far, ECC_Visibility, Query) && (!Cast<APawn>(Hit.GetActor()) || Cast<ASpaceShip>(Hit.GetActor()))) { Best = FMath::Min(Best, double(Hit.Distance)); }
		}
		return Best;
	}
}

double FSpaceDailyLife::HandsOwn() const
{
	// (One hand held the other elbow, and that arm stayed stretched out over the counter for a minute and a half.)
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("ActHands")); // (until a film has shown it better)
	return !bOn || Routine.Idle() || AtHand(ActOf(Routine.Act())) ? 0. : FMath::Clamp(double(Routine.Now().Weight), 0., 1.);
}

void FSpaceDailyLife::Own(ASpaceNpc& Who, FVector& Want, const double Speed, const double Dt, const bool bArmed)
{
	FSpaceDailyLife* Life = Who.Daily.Get();
	if (!Life) { return; }
	Life->Wished = Want;
	if (PriorFacing() || bArmed || Who.Mood != ASpaceNpc::EMood::Calm || Who.Sitting > .05 || Who.CounterMotion.Active || (Life->Errand && Life->Errand->Busy()) || Life->Fetching) { Life->bFronts = false; return; }
	if (Speed > 18.) { Life->bFronts = false; return; }
	const bool bTalks = Who.bInDialogue || Who.StreetPeer.IsValid() || Who.bYieldingConversationForPlayer;
	FVector Front;
	Life->Idles = Life->Routine.Idle() ? Life->Idles+Dt : 0.;
	// (Between two acts at one place they stay as they are: turned to a passer-by they would begin the next beside it.)
	// (Unless somebody has joined them, or they are after something else by now.)
	const bool bElse = bTalks || !Life->FaceWas.Equals(Who.ErrandFace, .05) || (Life->About != EAbout::Somebody && (Who.ChatWith.IsValid() || (Life->bInCompany && !Life->bAtShop && !Life->bResting)));
	// (A waiter who had come to the table stood with the tray and their back to it, turned to somebody in the street, and took everything away again.)
	static const bool bPriorDuty = FParse::Param(FCommandLine::Get(), TEXT("PriorDutyFace"));
	if (!bPriorDuty && Life->bDuty && Who.bThere && !Who.bInDialogue && !Who.ErrandFace.IsNearlyZero()) { Front = Who.ErrandFace; }
	else if (Life->bFronts && (Life->Idles <= 0. || (Life->Idles < 5. && !bElse))) { Front = Who.Site ? Who.Site->GetActorTransform().TransformVectorNoScale(Life->Front) : Life->Front; }
	else if (Who.IsArrivedAtSmartSlot() && !Who.GetActiveSmartClaim().bHasSeatHip && !bTalks) { Front = Who.GetActiveSmartClaim().FacingWorld; }
	else { Life->bFronts = false; return; }
	Front = Level(Front, Who.Up, Who.Facing);
	const double Round = Off(Front, Want, Who.Up);
	// (Somebody quite behind them they do not see.)
	if (FMath::Abs(Round) > .05 && FMath::Abs(Round) < 2.2 && Life->Heed == 0.) { Life->Heed = FMath::Clamp(Round, -1.05, 1.05); }
	// Spoken to, they finish properly and turn then.
	// (Every frame, that was. With a tool box in the hand there is nothing in between two acts: each new one was cut off as soon as the hands were there, and the
	// box went from hand to hand every second for as long as anybody talked to them. What only hangs from a hand is no reason to face the shop either.)
	static const bool bPriorTalkBag = FParse::Param(FCommandLine::Get(), TEXT("PriorTalkBag"));
	if (bTalks && !bPriorTalkBag && !Life->bDuty && !Life->Routine.Idle() && !AtHand(ActOf(Life->Routine.Act())))
	{
		const auto Hangs = [Life](const int32 Side) { const EItem Has = Life->Routine.Now().Item[Side]; return Has == EItem::Bag || Has == EItem::Toolbox; };
		if (Hangs(0) || Hangs(1)) { Life->bFronts = false; return; }
	}
	if (bTalks) { Life->Enough(0.); }
	Life->Wished = Want = Front;
}

double FSpaceDailyLife::Beyond() const
{
	return Errand && Errand->Busy() ? Errand->Beyond() : Laden() ? 13. : 0.;
}

FFeel FSpaceDailyLife::Feeling() const
{
	FFeel Has = FeelOf(Routine.Act());
	Has.Strength *= FMath::Clamp(Routine.Now().Weight, 0., 1.);
	// (Whoever has the point of a weapon on them, or a quarrel, has it in their face whatever the hands do.)
	if (Wary > 0. && Has.Strength < .55) { Has = {EFeel::Fear, .55}; }
	else if (bCross && Has.Kind != EFeel::Cross) { Has = {EFeel::Cross, bSaying ? .65 : .45}; }
	else if (Has.Strength < .05 && Nodding > 0.) { Has = {EFeel::Smile, .3}; }
	if (const double Strain = Errand ? Errand->Strain() : 0.; Strain > Has.Strength) { Has = {EFeel::Effort, Strain}; }
	return Has.Strength > .02 ? Has : FFeel{};
}

/** Whether they stand where the act belongs, and face it: nobody begins on the way round. */
bool FSpaceDailyLife::UpTo(ASpaceNpc& Who, const FVector& Place, const double Short, const double Dt)
{
	Turned = .01; // (nothing yet: whoever asks goes to another side only once this has been given up)
	// (A moment to see whether they go by themselves.)
	if ((UpFor += Dt) < (Ups == 0 ? .25 : 1.6)) { return false; }
	UpFor = 0.;
	if (++Ups > 5)
	{
		UE_LOG(LogTemp, Display, TEXT("[facing] %s cannot get to the place they serve from: %.0f cm short"), *Who.GetName(), Short);
		Ups = 0; Turned = 0.;
		return false;
	}
	const ASpaceNpc* In = MakeWay(Who, Place);
	if (In) { UE_LOG(LogTemp, Display, TEXT("[facing] %s is %.0f cm short of their place, %s stands in it"), *Who.GetName(), Short, *In->GetName()); return false; }
	// (Six metres off it was a straight line as well, and that went through the door post: a waiter stood at it for half a minute with two plates.)
	static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorWayRound"));
	TArray<FVector> There;
	if (!bPriorRound && Short > 150. && Who.Site) { There = Who.Site->Route(Who.FloorAt, Place); }
	if (There.IsEmpty()) { There.Add(Place); }
	Who.Way = MoveTemp(There); Who.StuckFor = 0.; Who.bThere = false;
	return false;
}

/** Whoever stands about where somebody has to work goes on, or a step to the side. Gives who is still there. */
const ASpaceNpc* FSpaceDailyLife::MakeWay(const ASpaceNpc& Who, const FVector& Place)
{
	const ASpaceNpc* Still = nullptr;
	for (const FSpaceDailyLife* Other : All())
	{
		ASpaceNpc* Npc = const_cast<ASpaceNpc*>(Other->Self.Get());
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->Mood != ASpaceNpc::EMood::Calm || Npc->Sitting > .05) { continue; }
		const FVector Gap = Npc->FloorAt-Place;
		if (FMath::Abs(Gap.Dot(Who.Up)) > 120. || FVector::VectorPlaneProject(Gap, Who.Up).SizeSquared() > 56.*56.) { continue; }
		if (Npc->StreetVelocity.SizeSquared() > 400.) { Still = Npc; continue; } // (on their way already)
		Still = Npc;
		const FVector From = FVector::VectorPlaneProject(Place-Who.FloorAt, Who.Up).GetSafeNormal(), Side = Who.Up^From;
		const double Way = Gap.Dot(Side) < 0. ? -1. : 1.;
		if (FSpaceDailyStreet::StepOver(*Npc, Place+Side*(Way*92.)) || FSpaceDailyStreet::StepOver(*Npc, Place-Side*(Way*92.))) { continue; }
		// (By themselves there: what they were doing is over, and they walk on.)
		if (!Npc->bCrew && !Npc->Daily->bDuty && !Npc->Daily->bInCompany) { Npc->ErrandFor = FMath::Min(Npc->ErrandFor, .2); Npc->Daily->For = FMath::Min(Npc->Daily->For, .1); }
	}
	return Still;
}

bool FSpaceDailyLife::InPlace(ASpaceNpc& Who, const EWhere At, const double Dt)
{
	if (PriorFacing() || At == EWhere::Walk || At == EWhere::Watch || At == EWhere::Table || At == EWhere::Bench || Who.Sitting > .05) { return true; }
	double Round = Wished.IsNearlyZero() ? 0. : FMath::Abs(Off(Who.Facing, Wished, Who.Up));
	// (In the moment of arriving what they wished for is still the way they came: then it is the place that says.)
	if (bDuty && Who.bThere && !Who.ErrandFace.IsNearlyZero()) { Round = FMath::Max(Round, FMath::Abs(Off(Who.Facing, Level(Who.ErrandFace, Who.Up, Who.Facing), Who.Up))); }
	else if (Who.IsArrivedAtSmartSlot() && !Who.GetActiveSmartClaim().bHasSeatHip && FMath::Abs(Off(Who.Facing, Level(Who.GetActiveSmartClaim().FacingWorld, Who.Up, Who.Facing), Who.Up)) > .6) { Round = FMath::Max(Round, .6); }
	double Beside = 0.;
	if (Who.IsArrivedAtSmartSlot() && !Who.GetActiveSmartClaim().bHasSeatHip) { Beside = FVector::VectorPlaneProject(Who.GetActiveSmartClaim().EntryStandWorldCm-Who.FloorAt, Who.Up).Size(); }
	// (On a round it is the place at the counter or the table that they came for. A customer stood in it, they stopped five feet short,
	// counted as arrived, and reached out into the air for the plates.)
	static const bool bPriorPass = FParse::Param(FCommandLine::Get(), TEXT("PriorPass"));
	if (bDuty && Who.bThere && !bPriorPass)
	{
		const double Short = FVector::VectorPlaneProject(Who.ErrandAt-Who.FloorAt, Who.Up).Size();
		if (Short > 14.) { return UpTo(Who, Who.ErrandAt, Short, Dt); }
		Ups = 0; UpFor = 0.;
	}
	if (Round < .21 && Beside < 10.) { Turned = 0.; Stepped = INDEX_NONE; return true; }
	// (Something was in the way as they came, or they were pushed aside: they count as arrived all the same. To the place itself, then; and if that does not come about either, it is given up.)
	const bool bAstray = Beside >= 10.;
	if (bAstray && Stepped != Who.GetActiveSmartClaim().SlotId)
	{
		const FVector Entry = Who.GetActiveSmartClaim().EntryStandWorldCm;
		TArray<FVector> Way;
		if (Beside > 150. && Who.Site) { Way = Who.Site->Route(Who.FloorAt, Entry); }
		if (Way.IsEmpty()) { Way.Add(Entry); }
		Stepped = Who.GetActiveSmartClaim().SlotId; Turned = 0.;
		Who.Way = MoveTemp(Way); Who.StuckFor = 0.; Who.bThere = false; Who.bArrivedAtSmartSlot = false;
		return false;
	}
	if ((Turned += Dt) < (bAstray ? .5 : 4.)) { return false; }
	UE_LOG(LogTemp, Display, TEXT("[facing] %s does not come to stand right: %.0f degrees and %.0f cm off, %s"), *Who.GetName(), FMath::RadiansToDegrees(Round), Beside, *Who.RawRole);
	Turned = 0.; Wait = 6.+6.*Roll();
	if (bAstray) { Stepped = INDEX_NONE; Who.ReleaseActiveSmartClaim(); }
	return false;
}

/** Once as each act begins: what it is about, and so where they face for as long as it lasts. */
void FSpaceDailyLife::Settle(const ASpaceNpc& Who, const EWhere At)
{
	const FVector Up = Who.Up, Floor = Who.FloorAt;
	const FTransform Ground = Who.Site ? Who.Site->GetActorTransform() : FTransform::Identity;
	const FAct& Plan = ActOf(Routine.Act());
	const FTransform Work = Base.IsValid() ? WorkLocal*Base->GetComponentTransform() : WorkLocal;
	FVector Ahead = Who.Facing, Thing = FVector::ZeroVector;
	bFronts = false; About = EAbout::None;
	if (At == EWhere::Walk || At == EWhere::Watch || At == EWhere::None) { return; }
	const bool bWorks = bWork && AtHand(Plan);
	if (At == EWhere::Table)
	{
		if (bWorks) { About = EAbout::Thing; Thing = Work.GetLocation(); }
		else if (Who.IsArrivedAtSmartSlot() && Who.GetActiveSmartClaim().bHasSeatHip)
		{
			// (Nothing before them: then it is the back that belongs to the seat.)
			About = EAbout::Behind; Thing = Who.GetActiveSmartClaim().SeatHipWorldCm-Level(Who.GetActiveSmartClaim().FacingWorld, Up, Ahead)*45.+Up*30.;
		}
	}
	else if (RestAs != EWhere::None)
	{
		bFronts = true;
		if (RestAs == EWhere::Rail) { About = EAbout::Thing; Thing = Work.GetLocation(); }
		else if (const UWorld* World = Who.GetWorld())
		{
			// What they lean on or sit on is felt for, not taken on trust.
			const double Back = Solid(*World, Floor, Up, -Ahead, 90., &Who);
			if (Back < 90.) { About = EAbout::Behind; Thing = Floor-Ahead*FMath::Max(Back, 30.)+Up*100.; }
			else { UE_LOG(LogTemp, Warning, TEXT("[facing] %s has nothing at their back: %s"), *Who.GetName(), ANSI_TO_TCHAR(Plan.Words)); }
		}
	}
	else if (Who.IsArrivedAtSmartSlot() && !Who.GetActiveSmartClaim().bHasSeatHip && At != EWhere::Chat)
	{
		// The place knows better than whoever has just come to it.
		bFronts = true; About = EAbout::Thing;
		Ahead = Level(Who.GetActiveSmartClaim().FacingWorld, Up, Ahead);
		Thing = Who.GetActiveSmartClaim().EntryStandWorldCm+Ahead*60.+Up*100.;
	}
	else if (At == EWhere::Floor) { bFronts = true; About = EAbout::Thing; Thing = Floor+Ahead*45.; }
	else if (FVector Goods; At == EWhere::Shop && FSpaceDailyStreet::Before(Who, Goods, true)) { bFronts = true; About = EAbout::Thing; Thing = Goods; Ahead = Level(Goods-Floor, Up, Ahead); }
	else if (At == EWhere::Chat || (bInCompany && !bResting)) { About = EAbout::Somebody; bFronts = bWorks; } // (what two do together is done face to face)
	else if (bWorks) { bFronts = true; About = EAbout::Thing; Thing = Work.GetLocation(); Ahead = Level(Work.GetUnitAxis(EAxis::X), Up, Ahead); }
	else if (Who.bThere && Who.Errand == ASpaceNpc::EErrand::Browse && !Who.ErrandFace.IsNearlyZero())
	{
		bFronts = true; About = EAbout::Thing; Ahead = Level(Who.ErrandFace, Up, Ahead); Thing = Floor+Ahead*90.+Up*110.;
	}
	FaceWas = Who.ErrandFace;
	Front = Ground.InverseTransformVectorNoScale(Ahead); ThingAt = Ground.InverseTransformPosition(Thing);
}

void FSpaceDailyLife::See(const ASpaceNpc& Who, const EWhere At, const double Speed)
{
	static const bool bCount = FParse::Param(FCommandLine::Get(), TEXT("PlaceFacing"));
	static TSet<FString> Counted;
	static const bool bEvery = bCount && FParse::Param(FCommandLine::Get(), TEXT("EveryPlace"));
	static bool bBegun = false;
	if (bEvery && !bBegun && Clock > 15. && Who.GetWorld()) { bBegun = true; CountEverywhere(*Who.GetWorld()); }
	if (bCount && !bEvery && Clock > 15. && Who.Site && !Counted.Contains(Who.Site->GetName())) { Counted.Add(Who.Site->GetName()); CountPlaces(*Who.Site); }
	FVector Load;
	if (Errand && Errand->Before(Load)) { SpaceBodyThings::Focus(Who, Load); return; }
	const EAct Now = Routine.Idle() ? EAct::None : Routine.Act();
	if (Now != Seen) { Seen = Now; if (Now != EAct::None) { Settle(Who, At); } }
	if (Now == EAct::None || About == EAbout::None || Routine.Stopping() || Speed > 18.) { return; }
	if (About == EAbout::Somebody)
	{
		const ASpaceNpc* With = Cast<ASpaceNpc>(Who.ChatWith.Get());
		With = With ? With : Who.StreetPeer.Get();
		FVector Theirs = With ? With->GetActorLocation() : FVector::ZeroVector;
		if ((With && FVector::DistSquared(Theirs, Who.GetActorLocation()) < FMath::Square(300.)) || FSpaceDailyStreet::Before(Who, Theirs, false)) { SpaceBodyThings::Focus(Who, Theirs); }
		return;
	}
	SpaceBodyThings::Focus(Who, Who.Site ? Who.Site->GetActorTransform().TransformPosition(ThingAt) : ThingAt, About == EAbout::Behind);
}

/** A worker's post that looks at nothing, with something to work at beside it or behind: they turn to that. Once for each place. */
void FSpaceDailyLife::LookRound(ASpaceNpc& Who)
{
	if (PriorFacing() || Who.Errand != ASpaceNpc::EErrand::Post || !Who.bThere || Who.bHasSmartClaim || Who.Sitting > .05 || Who.ErrandFace.IsNearlyZero() || PostAt.Equals(Who.ErrandAt, 5.) || !Who.GetWorld()) { return; }
	PostAt = Who.ErrandAt;
	const FVector Face = Level(Who.ErrandFace, Who.Up, Who.Facing);
	const auto Far = [&](const double Degrees) { return Solid(*Who.GetWorld(), Who.FloorAt, Who.Up, Face.RotateAngleAxis(Degrees, Who.Up), 190., &Who); };
	if (FMath::Min3(Far(-22.), Far(0.), Far(22.)) < 180.) { return; }
	double Best = 150., Turn = 0.;
	for (int32 I = 2; I <= 14; ++I) { if (const double D = Far(22.5*I); D > 32. && D < Best-4.) { Best = D; Turn = 22.5*I; } }
	if (Best > 146.) { return; }
	UE_LOG(LogTemp, Display, TEXT("[facing] %s (%s) turns %.0f degrees to what is beside the post, %.0f cm off"), *Who.GetName(), *Who.RawRole, Turn > 180. ? Turn-360. : Turn, Best);
	Who.ErrandFace = Face.RotateAngleAxis(Turn, Who.Up);
}

void FSpaceDailyLife::CountPlaces(ASpaceSite& Site, const FString& Called)
{
	const UWorld* World = Site.GetWorld();
	if (!World) { return; }
	const FVector Up = Site.GetActorUpVector();
	struct FSum { int32 All = 0, Right = 0, Away = 0, Nothing = 0, Wall = 0; };
	TMap<FString, FSum> Sums;
	// (Thing: what the place itself says the hands go to. A booth is open in front, so nothing need be met on the way to it.)
	const auto Try = [&](const FString& Kind, const FString& Name, const FVector& Floor, const FVector& Facing, const bool bSeat, const TOptional<FVector>& Thing = {})
	{
		const FVector Ahead = Level(Facing, Up, FVector::ForwardVector);
		const auto Far = [&](const double Degrees) { return Solid(*World, Floor, Up, Ahead.RotateAngleAxis(Degrees, Up), 200., nullptr); };
		const double Before = FMath::Min3(Far(-25.), Far(0.), Far(25.)), Behind = FMath::Min3(Far(155.), Far(180.), Far(205.));
		FSum& Sum = Sums.FindOrAdd(Kind);
		++Sum.All;
		// (A seat has its own back behind it; only one that looks into a wall from close by is the wrong way round.)
		const bool bKnown = Thing.IsSet() && FVector::VectorPlaneProject(*Thing-Floor, Up).Size() > 15.;
		const bool bAway = bKnown ? Level(*Thing-Floor, Up, Ahead).Dot(Ahead) < .82 : bSeat ? Before < 20. && Behind > 90. : Before > 170. && Behind < 120.;
		// (With their back to a house and the street before them, as anybody waits at a door: right, but counted by itself.)
		FHitResult Head;
		if (bAway && !bKnown && !bSeat && !Kind.Contains(TEXT("trader")) && !Kind.Contains(TEXT("bartender")) && !Kind.Contains(TEXT("merchant"))
			&& World->LineTraceSingleByChannel(Head, Floor+Up*178., Floor+Up*178.-Ahead*135., ECC_Visibility, FCollisionQueryParams(FName(TEXT("PlaceBack")), true))) { ++Sum.Wall; return; }
		++(bAway ? Sum.Away : Before < 200. || bSeat || bKnown ? Sum.Right : Sum.Nothing);
		if (bAway) { UE_LOG(LogTemp, Warning, TEXT("[facing] WRONG WAY ROUND %s: %s, %.0f cm to what is before it and %.0f to what is behind, at %s"), *Kind, *Name, Before, Behind, *Site.GetActorTransform().InverseTransformPosition(Floor).ToCompactString()); }
	};
	for (const ASpaceSite::FSpot& Spot : Site.PeopleSpots())
	{
		const FVector Floor = Spot.AtCm;
		Try(FString::Printf(TEXT("post, %s %s"), *Spot.Role, *Spot.Pose), Spot.Role, Floor, Spot.Facing, Spot.Pose == TEXT("sit"));
		for (const auto& Window : Spot.Windows) { if (Window.LookSeconds > 0.) { Try(TEXT("window"), Spot.Role, Window.AtCm, Window.Facing, false); } }
	}
	TMap<FString, int32> Blocked;
	int32 Wanted = 0, None = 0;
	for (int32 I = 0, Left = Site.SmartObjects().LiveSlotCount(); I < 60000 && Left > 0; ++I)
	{
		FSpaceSmartObjectClaim Slot;
		if (!Site.SmartObjects().GetSlotInfo(I, Slot)) { continue; }
		--Left;
		if (Slot.SlotKindMask&(ESpaceSmartSlotKind::CombatCoverLow|ESpaceSmartSlotKind::CombatCoverHigh)) { continue; }
		++Wanted;
		if (!Site.SmartObjects().HasRoom(I)) { ++None; ++Blocked.FindOrAdd(Slot.PartId); continue; }
		Site.SmartObjects().GetSlotInfo(I, Slot);
		// (Not only whether they look the way the place says: whether the front of the thing is there.)
		if (const FSpacePropInteractionDef* Def = Site.SmartObjects().FindPropDef(Slot.PartId))
		{
			const FSpaceSmartObjectSlotDef* Of = Def->Slots.FindByPredicate([&](const FSpaceSmartObjectSlotDef& Each) { return Each.SlotName == Slot.SlotName; });
			if (Of && !SpacePieceFronts::Holds(*Def, *Of).Get(true)) { FSum& Sum = Sums.FindOrAdd(TEXT("wrong side of the piece, ")+Slot.PartId); ++Sum.All; ++Sum.Away; continue; }
		}
		Try(FString::Printf(TEXT("slot %x"), Slot.SlotKindMask), Slot.PartId, Slot.EntryStandWorldCm, Slot.FacingWorld, Slot.bHasSeatHip, Slot.bHasHandIK && !Slot.bHasSeatHip ? TOptional<FVector>(Slot.HandIKTargetWorldCm) : TOptional<FVector>());
	}
	Blocked.ValueSort(TGreater<int32>());
	FString Which;
	for (const TPair<FString, int32>& Each : Blocked) { Which += FString::Printf(TEXT("%s%s %d"), Which.IsEmpty() ? TEXT("") : TEXT(", "), *Each.Key, Each.Value); }
	UE_LOG(LogTemp, Display, TEXT("[place] SITE %s: %d of %d places blocked (%s)"), Called.IsEmpty() ? *Site.GetName() : *Called, None, Wanted, *Which);
	FSum Whole;
	for (const TPair<FString, FSum>& Each : Sums)
	{
		Whole.All += Each.Value.All; Whole.Right += Each.Value.Right; Whole.Away += Each.Value.Away; Whole.Nothing += Each.Value.Nothing; Whole.Wall += Each.Value.Wall;
		UE_LOG(LogTemp, Display, TEXT("[facing] PLACES %s: %d, right %d, wrong way round %d, back to a house %d, nothing near %d"), *Each.Key, Each.Value.All, Each.Value.Right, Each.Value.Away, Each.Value.Wall, Each.Value.Nothing);
	}
	UE_LOG(LogTemp, Display, TEXT("[facing] SITE %s: %d places, right %d, wrong way round %d, back to a house %d, nothing near %d"), Called.IsEmpty() ? *Site.GetName() : *Called, Whole.All, Whole.Right, Whole.Away, Whole.Wall, Whole.Nothing);
}

void FSpaceDailyLife::CountEverywhere(UWorld& World)
{
	struct FNext { FString Asset, Title; FVector At = FVector::ZeroVector; FRotator Turn = FRotator::ZeroRotator; int32 Place = -1; TWeakObjectPtr<ASpaceSite> Site; bool bBuilt = false; int32 Waits = 0; };
	const TSharedRef<TArray<FNext>> Left = MakeShared<TArray<FNext>>();
	const ASpaceGameMode* Game = World.GetAuthGameMode<ASpaceGameMode>();
	if (!Game || !Game->Planet) { return; }
	TSet<const ASpaceSite*> Have;
	for (const auto& Entry : Game->ArdenManifestSites)
	{
		FNext& Next = Left->AddDefaulted_GetRef();
		Next.Asset = Entry.AssetId; Next.Title = Entry.Title; Next.Place = Entry.PlaceIndex; Next.Site = Entry.Actor;
		if (Entry.Actor.IsValid()) { Have.Add(Entry.Actor.Get()); continue; }
		// (Where it belongs, so that nothing of another place is in the way of the rays. The ground is not needed for them.)
		const int32 Ground = Entry.PlaceIndex >= 0 && Entry.PlaceIndex < Game->System.Num() ? Game->System.Place(Entry.PlaceIndex).Ground : -1;
		const APlanetActor* Host = Ground >= 0 ? Game->LandableWorlds.FindRef(Ground).Get() : Game->Planet.Get();
		if (!Host) { Left->Pop(); continue; }
		const auto Spot = Entry.GroundDir*(Host->Terrain().radiusM()+Entry.HeightM);
		const FVector Up = PlanetUnreal::Direction(Entry.GroundDir);
		Next.At = Ground >= 0 ? Host->FromPlanetM(Spot) : PlanetUnreal::Position(Spot);
		Next.Turn = FRotationMatrix::MakeFromZ(Up).Rotator();
	}
	for (TActorIterator<ASpaceSite> It(&World); It; ++It) { if (!Have.Contains(*It)) { FNext& Next = Left->AddDefaulted_GetRef(); Next.Asset = It->GetName(); Next.Site = *It; } }
	UE_LOG(LogTemp, Display, TEXT("[facing] %d sites to count"), Left->Num());
	const TSharedRef<FTimerHandle> Clock = MakeShared<FTimerHandle>();
	TWeakObjectPtr<UWorld> Here = &World;
	World.GetTimerManager().SetTimer(*Clock, [Left, Clock, Here]()
	{
		UWorld* In = Here.Get();
		if (!In) { return; }
		if (Left->IsEmpty()) { UE_LOG(LogTemp, Display, TEXT("[facing] all sites counted")); In->GetTimerManager().ClearTimer(*Clock); return; }
		FNext& Next = Left->Last();
		if (Next.Waits++ == 0)
		{
			if (!Next.Site.IsValid() && !Next.At.IsZero())
			{
				ASpaceSite* Made = In->SpawnActor<ASpaceSite>(Next.At, Next.Turn);
				Next.bBuilt = Made != nullptr;
				if (Made && !Made->Build(Next.Asset, Next.Place, Next.Title.ToUpper())) { Made->Destroy(); Made = nullptr; }
				Next.Site = Made;
			}
			if (ASpaceSite* Site = Next.Site.Get(); Site && !Site->GetActorEnableCollision()) { Site->SetActorEnableCollision(true); }
			return;
		}
		// (A moment for its solids to be there.)
		if (Next.Waits < 4) { return; }
		if (ASpaceSite* Site = Next.Site.Get())
		{
			CountPlaces(*Site, Next.Title.IsEmpty() ? Next.Asset : Next.Title);
			if (Next.bBuilt) { Site->Destroy(); }
			else if (Site->IsHidden()) { Site->SetActorEnableCollision(false); }
		}
		else { UE_LOG(LogTemp, Warning, TEXT("[facing] SITE %s could not be built"), *Next.Asset); }
		Left->Pop();
	}, .2f, true);
}

void FSpaceDailyLife::Afoot(ASpaceNpc& Who, const double Dt)
{
	const UWorld* World = Who.GetWorld();
	if (!World || Who.Berth || Who.bCrew || Who.ShipAboard() || Who.OnFlightDeck() || Who.OnDayTrip() || Who.Sitting > .05) { Deck = nullptr; Falls = Ground = 0.; return; }
	if (Ground > 0.)
	{
		Falls += 981.*Dt;
		const double Step = FMath::Min(Ground, Falls*Dt);
		Who.FloorAt -= Who.Up*Step; Ground -= Step;
		if (Ground <= 0.) { Falls = Ground = 0.; Deck = nullptr; Who.Way.Reset(); Who.Errand = ASpaceNpc::EErrand::None; Who.ErrandFor = 0.; Who.bThere = false; Who.bBentToWork = false; }
		return;
	}
	if (Clock < FeltAt || FSpaceDailyLife::SeenCm(Who) > 12000.) { return; }
	FeltAt = Clock+(Deck.IsValid() ? .1 : .5);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SpaceDailyAfoot), true, &Who);
	FHitResult Hit;
	const bool bHeld = World->LineTraceSingleByChannel(Hit, Who.FloorAt+Who.Up*55., Who.FloorAt-Who.Up*55., ECC_Visibility, Query);
	if (bHeld) { Deck = Cast<ASpaceShip>(Hit.GetActor()); return; }
	// (Only from a ship: a floor that merely cannot be felt is still a floor.)
	if (!Deck.IsValid() || !World->LineTraceSingleByChannel(Hit, Who.FloorAt, Who.FloorAt-Who.Up*4000., ECC_Visibility, Query)) { return; }
	Ground = Hit.Distance; Falls = 0.;
	if (Errand) { Errand->Drop(Who); }
	Enough(0.);
	UE_LOG(LogTemp, Display, TEXT("[daily] %s stood on a ship that is gone: down %.0f cm"), *Who.GetName(), Ground);
}

void FSpaceDailyLife::Soles(const ASpaceNpc& Who, const double Speed)
{
	static const bool bCount = FParse::Param(FCommandLine::Get(), TEXT("PlaceFacing")) || FParse::Param(FCommandLine::Get(), TEXT("BodyTape"));
	if (!bCount || Clock < SolesAt) { return; }
	SolesAt = Clock+.2;
	// (The body in detail: the simple one people have from afar does not feel for the ground.)
	const USkeletalMeshComponent* Body = nullptr;
	TInlineComponentArray<USkeletalMeshComponent*> Skins(&Who);
	for (const USkeletalMeshComponent* Skin : Skins) { if (Skin->IsVisible() && Cast<USpaceAnimInstance>(Skin->GetAnimInstance())) { Body = Skin; break; } }
	const UWorld* World = Who.GetWorld();
	if (!Body || !World || Speed > 10. || Who.Sitting > .05 || Who.IsSeated() || Who.IsAway() || Who.IsOutOfIt() || Who.ShipAboard() || Rides.IsValid() || FSpaceDailyLife::SeenCm(Who) > 4000. || !Who.HasVisibleAppearance(.4f)) { OffSince = -1.; bOffTold = false; return; }
	const double Tall = Who.GetActorScale3D().Z;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SpaceDailySoles), true, &Who);
	FCollisionResponseParams Things; Things.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	double Off[2] = {0., 0.};
	FString On;
	for (int32 L = 0; L < 2; ++L)
	{
		// Of heel and ball the one that comes nearer to the ground: a heel may be up, and on a hillside each has ground of its own.
		double Best = 1.e6;
		for (const TPair<const TCHAR*, double>& Part : {TPair<const TCHAR*, double>(L ? TEXT("foot_r") : TEXT("foot_l"), 8.8), TPair<const TCHAR*, double>(L ? TEXT("ball_r") : TEXT("ball_l"), 2.)})
		{
			const FVector At = Body->GetSocketLocation(Part.Key);
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, At+Who.Up*55., At-Who.Up*120., ECC_Visibility, Query, Things)) { continue; }
			const double Gap = (At-Hit.ImpactPoint).Dot(Who.Up)-Part.Value*Tall;
			if (FMath::Abs(Gap) < FMath::Abs(Best)) { Best = Gap; On = Hit.GetComponent() ? Hit.GetComponent()->GetName() : FString(); if (const UStaticMeshComponent* Piece = Cast<UStaticMeshComponent>(Hit.GetComponent()); Piece && Piece->GetStaticMesh()) { On = Piece->GetStaticMesh()->GetName(); } }
		}
		Off[L] = Best > 1.e5 ? 0. : Best;
	}
	if (FMath::Min(FMath::Abs(Off[0]), FMath::Abs(Off[1])) <= 5.) { OffSince = -1.; bOffTold = false; return; }
	if (OffSince < 0.) { OffSince = Clock; }
	if (bOffTold || Clock-OffSince < 1.) { return; }
	bOffTold = true;
	static int32 Told = 0;
	UE_LOG(LogTemp, Warning, TEXT("[soles] %d: %u %s stands with the feet %.0f and %.0f cm off the ground (less than nothing: in it), on %s, %s, a place of its own %d, act %d, frame %llu"), ++Told, Who.GetUniqueID(), *Who.GetName(), Off[0], Off[1], *On,
		Who.bThere ? TEXT("arrived") : TEXT("on the way"), Who.bHasSmartClaim ? 1 : 0, static_cast<int32>(Routine.Idle() ? EAct::None : Routine.Act()), GFrameCounter);
}

bool FSpaceDailyLife::ToSettle(ASpaceNpc& Who, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStandBuilt"));
	FSpaceDailyLife* Life = Who.Daily.Get();
	if (bPrior || !Life) { return false; }
	if (FSpaceDailyLife::SeenCm(Who) > 9000.) { Life->SettleFor = -1.; return false; }
	if (FSpaceDailyLife::SeenCm(Who) > 6000. || Life->SettleFor == 0.) { return false; }
	// (Out for a walk they feel for the floor at every step.)
	if (Life->SettleFor < 0.) { Life->SettleFor = 2.5; }
	Life->SettleFor = FMath::Max(0., Life->SettleFor-Dt);
	return true;
}

/** Somebody who stands there already, on their feet and not only passing. */
const ASpaceNpc* FSpaceDailyLife::WhoStands(const ASpaceNpc& Who, const FVector& At, const double Within)
{
	if (!Who.Site) { return nullptr; }
	for (const auto& Actor : Who.Site->People)
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Other) || Other == &Who || Other->IsAway() || Other->IsOutOfIt() || !Other->bThere || Other->Sitting > .5 || Who.ChatWith.Get() == Other || Who.StreetPeer.Get() == Other) { continue; }
		// (Places of one and the same thing were set out for each other.)
		const bool bSame = Who.bHasSmartClaim && Other->bHasSmartClaim && Who.ActiveSmartClaim.PartnerSlotId == Other->ActiveSmartClaim.SlotId;
		if (!bSame && FVector::DistSquared(Other->FloorAt, At) < Within*Within) { return Other; }
	}
	return nullptr;
}

/** On the last steps of a walk to a place where somebody has come to stand meanwhile: beside them instead, with room for both. */
void FSpaceDailyLife::Beside(ASpaceNpc& Who)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorElbow"));
	if (bPrior || !Who.Site || Who.bThere || Who.Way.IsEmpty() || Who.Way.Num() > 2 || Who.bHasSmartClaim || Who.bCrew || FSpaceDailyLife::SeenCm(Who) > 12000.
		|| !Who.Way.Last().Equals(Who.ErrandAt, 6.) || FVector::DistSquared(Who.FloorAt, Who.ErrandAt) > 420.*420.) { return; }
	// (Their own post is theirs, a seat is where it is, and whoever goes to talk to somebody means to be near.)
	if (Who.Errand == ASpaceNpc::EErrand::Chat || Who.Errand == ASpaceNpc::EErrand::Leave || Who.UsedSpot >= 0) { return; }
	// (A waiter who stopped beside a guest set cup and bowl down on the air, a step and a half from the table: there it is the others who make room.
	// And in a line they stand as close as they mean to.)
	static const bool bPriorDuty = FParse::Param(FCommandLine::Get(), TEXT("PriorDutyBeside"));
	if (!bPriorDuty && Who.Daily && (Who.Daily->bDuty || Who.GetWorld()->GetTimeSeconds() < Who.Daily->InLineTill)) { return; }
	const ASpaceNpc* Other = WhoStands(Who, Who.ErrandAt, 88.);
	if (!Other) { return; }
	const FVector Up = Who.Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector Out = FVector::VectorPlaneProject(Who.FloorAt-Other->FloorAt, Up).GetSafeNormal();
	if (Out.IsNearlyZero()) { return; }
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyBeside), false, &Who);
	// To the side they come from, not straight before the other one's face.
	for (const double Turn : {55., -55., 85., -85., 25., -25., 120., -120.})
	{
		FVector Floor;
		if (!Who.FloorUnder(Other->FloorAt+Out.RotateAngleAxis(Turn, Up)*125., Floor) || FMath::Abs((Floor-Who.ErrandAt) | Up) > 20. || WhoStands(Who, Floor, 100.)) { continue; }
		if (Who.GetWorld()->SweepTestByChannel(Who.FloorAt+Up*98., Floor+Up*98., Upright, ECC_Pawn, FCollisionShape::MakeCapsule(22.f, 62.f), Query)) { continue; }
		UE_LOG(LogTemp, Display, TEXT("[place] %s stops beside %s, %.0f cm from where both were to stand"), *Who.GetName(), *Other->GetName(), FVector::Dist(Floor, Who.ErrandAt));
		Who.ErrandAt = Floor;
		Who.Way.Reset(); Who.Way.Add(Floor);
		return;
	}
}

bool FSpaceDailyLife::SlotFloor(const ASpaceNpc& Who, FVector& Entry, const bool bSeat)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSlotFloor"));
	const UWorld* World = Who.GetWorld();
	const FVector Up = Who.Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	FVector Floor;
	if (!World || !Who.FloorUnder(Entry, Floor)) { return true; }
	const double Off = (Floor-Entry) | Up;
	if (FMath::Abs(Off) > 65.) { return true; }
	const ASpaceGameMode* Game = World->GetAuthGameMode<ASpaceGameMode>();
	// (The player's ship stands on it.)
	if (Game && !Who.bCrew && FSpaceDailyStreet::UnderShip(Game->PlayerShip(), Entry)) { return false; }
	const APlanetActor* Planet = Game ? Game->BodyAt(Entry) : nullptr;
	const bool bLand = Planet && Off < -6. && FVector::Dist(Planet->GroundUnder(Entry), Floor) < 1.;
	// Somebody else on their feet there, whose place is another one: two sets of places can lie half a metre apart. (One's own post is one's own.)
	static const bool bPriorElbow = FParse::Param(FCommandLine::Get(), TEXT("PriorElbow"));
	const bool bOwn = Who.Site && Who.Site->PeopleSpots().IsValidIndex(Who.MySpot) && FVector::DistSquared(Who.Site->PeopleSpots()[Who.MySpot].AtCm, Entry) < 130.*130.;
	if (!bPriorElbow && !bSeat && !bOwn)
	{
		if (const ASpaceNpc* Other = WhoStands(Who, Entry, 72.))
		{
			UE_LOG(LogTemp, Display, TEXT("[place] %s looks for another place: %s stands %.0f cm from it"), *Who.GetName(), *Other->GetName(), FVector::Dist(Other->FloorAt, Entry));
			return false;
		}
	}
	if (bPrior || !bLand) { Entry = Floor; return true; }
	// Found only as the land below: a leg of the seat may have been in the way of feeling for the paving. A plain look says whether it is there.
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailySlotFloor), true, &Who);
	FCollisionResponseParams Built;
	Built.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	const FVector Side = FVector::CrossProduct(Up, FMath::Abs(Up.X) < .9 ? FVector::ForwardVector : FVector::RightVector).GetSafeNormal();
	for (int32 I = 0; I < 5; ++I)
	{
		FHitResult Hit;
		const FVector At = Entry+(I ? Side.RotateAngleAxis(90.*I, Up)*18. : FVector::ZeroVector);
		if (World->LineTraceSingleByChannel(Hit, At+Up*30., At-Up*6., ECC_Visibility, Query, Built) && FMath::Abs((Hit.ImpactPoint-Entry) | Up) < 6.) { Entry += Up*((Hit.ImpactPoint-Entry) | Up); return true; }
	}
	// (Beside the paving, a kerb's height down: whoever stands behind a stall stands on the grass there. Only a seat is too high for it.)
	if (!bSeat && Off > -27.) { Entry = Floor; return true; }
	UE_LOG(LogTemp, Display, TEXT("[slot] no floor is built under the place %s was to have: only the land, %.0f cm below"), *Who.GetName(), -Off);
	return false;
}
