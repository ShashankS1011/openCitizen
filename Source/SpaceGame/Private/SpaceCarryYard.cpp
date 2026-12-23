#include "SpaceCarryYard.h"

#include "Algo/Count.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCarryLife.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyProps.h"
#include "SpaceDailySets.h"
#include "SpaceDailyStreet.h"
#include "SpaceGameMode.h"
#include "SpaceProps.h"
#include "SpaceQuarterPatrons.h"
#include "SpaceShip.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceSite.h"

using SpaceCarry::ELoad;

namespace SpaceCarryYards
{
	constexpr double SeenCm = 9000., GoneCm = 13000., PalletHigh = SpaceDailySets::PalletHigh, Apart = 620.;
	constexpr int32 Across = 3, Levels = 2;

	/** The ground, not the head or shoulders of whoever happens to stand there. */
	const FCollisionResponseParams& NoPeople()
	{
		static const FCollisionResponseParams Surfaces = [] { FCollisionResponseParams Response; Response.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore); return Response; }();
		return Surfaces;
	}

	/** Deep along X. */
	void MakePallet(AActor& Set, USceneComponent* Root, const FVector& Foot, const double Turn, const double Deep, const double Wide)
	{
		SpaceDailySets::Pallet(Set, Root, FTransform(FRotator(0., Turn, 0.), Foot), Deep, Wide);
	}

	// Up on her starboard side, down on her port side. In her own space, in cm.
	constexpr double UpLane = 48., DownLane = -46.;
	void RampWay(const ASpaceShip& Ship, const bool bUp, TArray<FVector>& Out)
	{
		const FVector Top = Ship.Class().DoorM*100., Toe = Ship.Class().BoardM*100.;
		const double Y = bUp ? UpLane : DownLane;
		const FVector Points[] = {FVector(Toe.X-75., Y, Toe.Z), FVector(Toe.X+30., Y, Toe.Z+8.), FVector(Top.X+45., Y, Top.Z)};
		for (int32 I = 0; I < 3; ++I) { Out.Add(Points[bUp ? I : 2-I]); }
	}
}
using namespace SpaceCarryYards;

void FSpaceCarryYards::Close()
{
	for (FYard& Yard : Yards)
	{
		for (FHand& Hand : Yard.Hands)
		{
			if (ASpaceNpc* Who = Hand.Who.Get()) { if (Who->Daily) { Who->Daily->Errand.Reset(); } if (Who->Site) { Who->Site->People.RemoveSingle(Who); } Who->Destroy(); }
		}
		if (AActor* Set = Yard.Set.Get()) { Set->Destroy(); }
	}
	Yards.Reset();
}

/** A clear strip of level ground just outside the pad: a pallet at each end and a lane before them. */
bool FSpaceCarryYards::Build(ASpaceSite& Site, const int32 PadIndex)
{
	const auto& Pad = Site.Pads()[PadIndex];
	UWorld* World = Site.GetWorld();
	const FVector Up = Pad.Up;
	FRandomStream Dice(static_cast<int32>(GetTypeHash(Pad.Name)*2654435761u));
	FCollisionQueryParams Query(FName(TEXT("CarryYard")), false);
	const auto Ground = [&](const FVector& At, FVector& Out)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, At+Up*180., At-Up*160., ECC_Visibility, Query) || Hit.ImpactNormal.Dot(Up) < .985) { return false; }
		Out = Hit.ImpactPoint;
		return true;
	};
	const int32 First = Dice.RandRange(0, 23);
	for (int32 Ring = 0; Ring < 3; ++Ring) for (int32 Turn = 0; Turn < 24; ++Turn)
	{
		const FVector Out = Pad.Nose.RotateAngleAxis((First+Turn*7)%24*15., Up);
		// X out from the pad, the way they face to a load. Y along its edge.
		const FQuat Frame = FRotationMatrix::MakeFromXZ(Out, Up).ToQuat();
		const FVector Middle = Pad.CentreCm+Out*(Pad.SizeM*50.+260.+Ring*230.);
		FVector Floor;
		if (!Ground(Middle, Floor)) { continue; }
		bool bGood = true;
		for (int32 I = 0; I < 21 && bGood; ++I)
		{
			FVector Each;
			bGood = Ground(Floor+Frame.RotateVector(FVector((I%3-1)*85.-25., (I/3-3)*150., 0.)), Each) && FMath::Abs((Each-Floor).Dot(Up)) < 7.;
		}
		const ASpaceGameMode* Game = World->GetAuthGameMode<ASpaceGameMode>();
		for (int32 I = -1; I < 2 && bGood; ++I) for (const double Before : {-110., 45.}) { bGood &= !FSpaceDailyStreet::UnderShip(Game ? Game->PlayerShip() : nullptr, Floor+Frame.RotateVector(FVector(Before, I*.5*Apart, 0.))); }
		if (!bGood || World->OverlapAnyTestByChannel(Floor+Up*125., Frame, ECC_Visibility, FCollisionShape::MakeBox(FVector(150., 480., 100.)), Query)) { continue; }

		FYard Yard;
		Yard.Pad = PadIndex;
		static const ELoad Kinds[] = {ELoad::Crate, ELoad::Tote, ELoad::Sack, ELoad::Carton, ELoad::Tote, ELoad::Case, ELoad::Trunk};
		Yard.Kind = Kinds[Dice.RandRange(0, UE_ARRAY_COUNT(Kinds)-1)];
		// (Of two yards one has something that takes two to lift.)
		if (Yards.ContainsByPredicate([](const FYard& Y) { return Y.Cart == INDEX_NONE && !Y.bHold; }) && !Yards.ContainsByPredicate([](const FYard& Y) { return Y.Kind == ELoad::Trunk; })) { Yard.Kind = ELoad::Trunk; }
		const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(Yard.Kind);
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Set = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
		USceneComponent* Root = NewObject<USceneComponent>(Set);
		Root->SetMobility(EComponentMobility::Movable);
		Set->SetRootComponent(Root);
		Root->RegisterComponent();
		Root->SetWorldTransform(FTransform(Frame, Floor));
		Root->AttachToComponent(Site.GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform);
		Yard.Set = Set;
		const double Step = Load.Wide+13., Wide = Step*Across+8., Deep = Load.Deep+16.;
		const bool bTwo = Yard.Kind == ELoad::Trunk;
		for (int32 End = 0; End < 2; ++End)
		{
			const double Y = (End ? .5 : -.5)*Apart;
			if (bTwo)
			{
				// (On the bare ground: they go straight from the one spot to the other.)
				FVector Bare;
				Ground(Root->GetComponentTransform().TransformPosition(FVector(-20., Y*.9, 0.)), Bare);
				FPlace Place;
				Place.At = FTransform(FRotator(0., 90., 0.), Root->GetComponentTransform().InverseTransformPosition(Bare));
				Yard.Places.Add(Place);
				continue;
			}
			FVector Spot;
			Ground(Root->GetComponentTransform().TransformPosition(FVector(45., Y, 0.)), Spot);
			const double Z = Root->GetComponentTransform().InverseTransformPosition(Spot).Z;
			MakePallet(*Set, Root, FVector(45., Y, Z), 0., Deep, Wide);
			for (int32 I = 0; I < Across*Levels; ++I)
			{
				FPlace Place;
				Place.At = FTransform(FQuat::Identity, FVector(45., Y+(I%Across-1)*Step, Z+PalletHigh+(I/Across)*Load.High));
				if (I >= Across) { Place.Under = Yard.Places.Num()-Across; }
				Yard.Places.Add(Place);
			}
		}
		const int32 Count = bTwo ? 1 : 4+Dice.RandRange(0, 1);
		for (int32 I = 0; I < Count; ++I)
		{
			FPlace& Place = Yard.Places[I];
			Place.Load = SpaceDailyProps::MakeLoad(Yard.Kind, *Set, Root, static_cast<uint32>(Dice.RandRange(1, 1<<24)));
			if (Place.Load.IsValid()) { Place.Load->SetRelativeTransform(Place.At); }
		}
		UE_LOG(LogTemp, Display, TEXT("[carry] a yard beside %s: %d of %s"), *Pad.Name, Count, ANSI_TO_TCHAR(Load.Words));
		Yards.Add(MoveTemp(Yard));
		return true;
	}
	return false;
}

int32 FSpaceCarryYards::Carts() const
{
	int32 Count = 0;
	for (const FYard& Yard : Yards) { Count += Yard.Cart != INDEX_NONE; }
	return Count;
}

/** A cart in the street, seen from where one stands at it: loads on its bed, or on the ground two or three steps to one side. */
bool FSpaceCarryYards::BuildCart(ASpaceSite& Site, const int32 Slot, const FTransform& Stand, const bool bShop)
{
	UWorld* World = Site.GetWorld();
	const FVector Up = Site.GetActorUpVector();
	FVector Ahead = Stand.GetUnitAxis(EAxis::X), Right = Stand.GetUnitAxis(EAxis::Y);
	FRandomStream Dice(static_cast<int32>(static_cast<uint32>(Slot)*2654435761u));
	FCollisionQueryParams Query(FName(TEXT("CarryCart")), true);
	static const ELoad Kinds[] = {ELoad::Carton, ELoad::Tote, ELoad::Sack, ELoad::Parcel, ELoad::Case};
	static const ELoad Stock[] = {ELoad::Carton, ELoad::Parcel, ELoad::Tote, ELoad::Carton};
	const ELoad Kind = bShop ? Stock[Dice.RandRange(0, UE_ARRAY_COUNT(Stock)-1)] : Kinds[Dice.RandRange(0, UE_ARRAY_COUNT(Kinds)-1)];
	const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(Kind);
	const double Off = SpaceCarry::StandOff(Load);
	const auto Top = [&](const FVector& At, const double From, FVector& Out)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, At+Up*From, At-Up*40., ECC_Visibility, Query, NoPeople()) || Hit.bStartPenetrating || Hit.ImpactNormal.Dot(Up) < .97) { return false; }
		Out = Hit.ImpactPoint;
		return true;
	};
	FVector Floor;
	if (!Top(Stand.GetLocation(), 60., Floor)) { UE_LOG(LogTemp, Display, TEXT("[carry] no cart at %d: no floor"), Slot); return false; }
	// The bed: level under the whole of the load, and nothing over it. (A little nearer or further in than arm's length would have it.)
	FVector Bed;
	bool bBed = false;
	for (const double In : {0., 8., 16.})
	{
		const FVector Mid = Floor+Ahead*(Off+In);
		FVector Each;
		if (!Top(Mid, 175., Bed)) { continue; }
		const double High = (Bed-Floor).Dot(Up);
		if (High < (bShop ? 70. : 22.) || High > (bShop ? 114. : 98.)) { continue; }
		bBed = true;
		for (int32 I = 0; I < 4 && bBed; ++I) { bBed = Top(Mid+Ahead*((I&1 ? .42 : -.42)*Load.Deep)+Right*((I&2 ? .42 : -.42)*Load.Wide), 175., Each) && FMath::Abs((Each-Bed).Dot(Up)) < 1.5; }
		if (bBed) { Bed = Mid+Up*(Bed-Mid).Dot(Up); break; }
	}
	// A cart with its bed full: what comes off it goes onto a case of their own, stood on the ground beside it.
	static const bool bPriorOwn = FParse::Param(FCommandLine::Get(), TEXT("PriorOwnCase"));
	constexpr double CaseHigh = 46.;
	const bool bOwn = !bBed && !bShop && !bPriorOwn;
	int32 NoFloor = 0, Uneven = 0, Full = 0;
	FString By;
	for (const double Turn : {180., 90., -90., 135., -135., 60., -60.}) for (const double Back : {70., 120., 25.})
	{
		if (!bOwn || bBed) { break; }
		const FVector Face = Ahead.RotateAngleAxis(Turn, Up), At = Floor+Face*Back, Mid = At+Face*Off, Side = Up^Face;
		FVector Each;
		bBed = Top(At, 60., Each) && FMath::Abs((Each-Floor).Dot(Up)) < 4.;
		NoFloor += !bBed;
		const bool bStand = bBed;
		for (int32 I = 0; I < 4 && bBed; ++I) { bBed = Top(Mid+Face*(I&1 ? 34. : -34.)+Side*(I&2 ? 44. : -44.), 60., Each) && FMath::Abs((Each-Floor).Dot(Up)) < 2.5; }
		if (!bBed) { Uneven += bStand; continue; }
		TArray<FOverlapResult> Met;
		if (World->OverlapMultiByChannel(Met, Mid+Up*62., FRotationMatrix::MakeFromZX(Up, Face).ToQuat(), ECC_Visibility, FCollisionShape::MakeBox(FVector(40., 50., 54.)), Query))
		{
			++Full; bBed = false;
			if (By.IsEmpty() && Met.Num() && Met[0].GetComponent()) { By = Met[0].GetComponent()->GetName(); }
			continue;
		}
		Ahead = Face; Right = Side; Floor = At; Bed = Mid+Up*CaseHigh;
	}
	if (!bBed) { UE_LOG(LogTemp, Display, TEXT("[carry] no %s at %d: no bed, and no room beside it (no floor %d, uneven %d, in the way %d %s)"), bShop ? TEXT("stock") : TEXT("cart"), Slot, NoFloor, Uneven, Full, *By); return false; }
	const FQuat Upright = FRotationMatrix::MakeFromZX(Up, Ahead).ToQuat();
	const FVector StandBed = Bed-Ahead*Off-Up*(Bed-Floor).Dot(Up);
	for (const double Side : {Dice.FRand() < .5 ? -1. : 1., 0.})
	{
		const double Way = Side == 0. ? (Dice.FRand() < .5 ? 1. : -1.) : Side;
		const FVector Out = (Right*Way-Ahead*.35).GetSafeNormal(), Spot = StandBed+Out*(250.+Off);
		FVector Low, Between;
		if (!Top(Spot, 60., Low) || !Top((Spot+StandBed)*.5, 60., Between) || FMath::Abs((Low-Floor).Dot(Up)) > 6. || FMath::Abs((Between-Floor).Dot(Up)) > 6.) { continue; }
		const FQuat Lies = FRotationMatrix::MakeFromZX(Up, Out).ToQuat();
		if (World->OverlapAnyTestByChannel(Low+Up*(Load.High*.5+8.), Lies, ECC_Visibility, FCollisionShape::MakeBox(FVector(.5*Load.Deep+4., .5*Load.Wide+4., .5*Load.High)), Query)
			|| World->SweepTestByChannel(StandBed-Ahead*12.+Up*98., Low-Out*Off+Up*98., Upright, ECC_Visibility, FCollisionShape::MakeCapsule(30.f, 72.f), Query)) { continue; }
		FYard Yard;
		Yard.Kind = Kind; Yard.Cart = Slot; Yard.Pad = -1000-Slot; Yard.bShop = bShop;
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Set = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
		USceneComponent* Root = NewObject<USceneComponent>(Set);
		Root->SetMobility(EComponentMobility::Movable);
		Set->SetRootComponent(Root);
		Root->RegisterComponent();
		Root->SetWorldTransform(FTransform(Upright, StandBed));
		Root->AttachToComponent(Site.GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform);
		Yard.Set = Set;
		if (bOwn)
		{
			SpaceDailySets::Under(*Set, Root, FTransform(FVector((Bed-StandBed).Dot(Ahead), 0., 0.)), Load.Deep+10., Load.Wide+16., CaseHigh, static_cast<uint32>(Slot));
			// (Nobody on the pavement walks through it.)
			for (USceneComponent* Part : Root->GetAttachChildren()) { if (auto* Solid = Cast<UPrimitiveComponent>(Part)) { Solid->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block); } }
		}
		for (const FTransform& At : {FTransform(Lies, Low), FTransform(Upright, Bed)})
		{
			FPlace Place;
			Place.At = At.GetRelativeTransform(Root->GetComponentTransform());
			Yard.Places.Add(Place);
		}
		const int32 First = bShop ? 0 : Dice.RandRange(0, 1);
		Yard.Toward = 1-First;
		Yard.Places[First].Load = SpaceDailyProps::MakeLoad(Kind, *Set, Root, static_cast<uint32>(Dice.RandRange(1, 1<<24)));
		if (Yard.Places[First].Load.IsValid()) { Yard.Places[First].Load->SetRelativeTransform(Yard.Places[First].At); }
		UE_LOG(LogTemp, Display, TEXT("[carry] %s in the street: %s, top at %.0f cm"), bShop ? TEXT("stock for a counter") : bOwn ? TEXT("a case beside a cart") : TEXT("a cart"), ANSI_TO_TCHAR(Load.Words), (Bed-Floor).Dot(Up));
		Yards.Add(MoveTemp(Yard));
		return true;
	}
	UE_LOG(LogTemp, Display, TEXT("[carry] no cart at %d: nowhere to set a load down"), Slot);
	return false;
}

bool FSpaceCarryYards::BuildHold(ASpaceSite& Site, ASpaceShip& Ship)
{
	UWorld* World = Site.GetWorld();
	const FTransform Frame(Ship.GetActorQuat(), Ship.FromShipM(FVector::ZeroVector));
	const FVector Up = Frame.GetUnitAxis(EAxis::Z), Toe = Ship.Class().BoardM*100., Door = Ship.Class().DoorM*100.;
	FRandomStream Dice(static_cast<int32>(GetTypeHash(Site.SiteName())*2654435761u)+World->GetTimeSeconds()*7.);
	static const ELoad Kinds[] = {ELoad::Tote, ELoad::Carton, ELoad::Tote, ELoad::Crate};
	const ELoad Kind = Kinds[Dice.RandRange(0, UE_ARRAY_COUNT(Kinds)-1)];
	const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(Kind);
	const double Step = Load.Wide+9., Off = SpaceCarry::StandOff(Load);
	FCollisionQueryParams Query(FName(TEXT("CarryHold")), true);
	const auto Top = [&](const FVector& Local, const double From, FVector& Out)
	{
		FHitResult Hit;
		const FVector At = Frame.TransformPosition(Local);
		if (!World->LineTraceSingleByChannel(Hit, At+Up*From, At-Up*70., ECC_Visibility, Query, NoPeople()) || Hit.bStartPenetrating || Hit.ImpactNormal.Dot(Up) < .97) { return false; }
		Out = Frame.InverseTransformPosition(Hit.ImpactPoint);
		return true;
	};
	// Along the starboard wall, clear of the freight in its rack: as near the wall as it lets them stand.
	const FQuat Starboard = FRotator(0., 90., 0.).Quaternion();
	TArray<FVector> Deck;
	for (double Y = 98.; Y > 74. && Deck.Num() < 2; Y -= 4.)
	{
		Deck.Reset();
		for (double X = Door.X+245.; X < -110. && Deck.Num() < Across; X += Step)
		{
			FVector Floor, Stand;
			if (!Top(FVector(X, Y, Door.Z), 60., Floor) || FMath::Abs(Floor.Z-Door.Z) > 9. || !Top(FVector(X, Y-Off, Door.Z), 90., Stand) || FMath::Abs(Stand.Z-Floor.Z) > 3.) { continue; }
			const FVector Half(.5*Load.Deep+1., .5*Load.Wide+1.5, Load.High-3.);
			if (World->OverlapAnyTestByChannel(Frame.TransformPosition(FVector(X, Y, Floor.Z+Half.Z+5.)), Frame.GetRotation()*Starboard, ECC_Visibility, FCollisionShape::MakeBox(Half), Query)) { continue; }
			Deck.Add(FVector(X, Y, Floor.Z));
		}
	}
	// The pallet, astern of the ramp and to one side of the way off it.
	FVector Middle(Toe.X-285., 172., Toe.Z);
	TArray<FVector> Low;
	FString Why;
	int32 Bare = 0, Steps = 0;
	constexpr int32 Rows = 9, Tries = Rows*6*2;
	for (int32 Try = 0; Try < Tries && Deck.Num() > 1 && Low.Num() < Deck.Num(); ++Try)
	{
		// (The first place is the best one: near the ramp. Then further astern, then further out. If three abreast fit nowhere, two will do.)
		if (Try == Tries/2) { if (Deck.Num() < 3) { break; } Deck.SetNum(2); }
		const int32 T = Try%(Tries/2);
		Middle = FVector(Toe.X-250.-45.*(T%Rows), 150.+42.*(T/Rows), Toe.Z);
		Low.Reset();
		for (int32 I = 0; I < Deck.Num(); ++I)
		{
			FVector Floor, Stand;
			const double Along = (I-.5*(Deck.Num()-1))*(Load.Wide+13.);
			if (!Top(Middle+FVector(Along, 0., 0.), 85., Floor) || !Top(Middle+FVector(Along, -Off, 0.), 85., Stand)) { Why = TEXT("no level ground"); ++Bare; break; }
			if (FMath::Abs(Floor.Z-Toe.Z) > 45. || FMath::Abs(Stand.Z-Floor.Z) > 6. || (I && FMath::Abs(Floor.Z-Low[0].Z) > 3.)) { Why = FString::Printf(TEXT("box %d: ground at %.1f, standing at %.1f, the first at %.1f, the ramp's foot at %.1f"), I, Floor.Z, Stand.Z, I ? Low[0].Z : 0., Toe.Z); ++Steps; break; }
			Low.Add(Floor);
		}
	}
	if (Deck.Num() < 2 || Low.Num() < Deck.Num())
	{
		UE_LOG(LogTemp, Display, TEXT("[carry] nothing for her hold: %d places on her deck, %d on the ground, %d spots bare and %d uneven (the last: %s)"), Deck.Num(), Low.Num(), Bare, Steps, *Why);
		return false;
	}
	FYard Yard;
	Yard.Kind = Kind; Yard.Pad = -500; Yard.Ship = &Ship; Yard.bHold = true; Yard.Class = Ship.Class().Id;
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Set = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	USceneComponent* Root = NewObject<USceneComponent>(Set);
	Root->SetMobility(EComponentMobility::Movable);
	Set->SetRootComponent(Root);
	Root->RegisterComponent();
	Root->SetWorldTransform(Frame);
	// (To the ground, not to her: another ship was put in her place, and the pallet went up with the hull and hung in the air. What is in her hold is hers: Work.)
	Root->AttachToComponent(Site.GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform);
	Yard.Set = Set;
	double Ground = 0.;
	for (const FVector& Each : Low) { Ground += Each.Z/Low.Num(); }
	MakePallet(*Set, Root, FVector(Middle.X, Middle.Y, Ground), 90., Load.Deep+16., Low.Num()*(Load.Wide+13.)+8.);
	for (int32 End = 0; End < 2; ++End)
	{
		const TArray<FVector>& Row = End ? Deck : Low;
		for (int32 I = 0; I < 2*Row.Num(); ++I)
		{
			FPlace Place;
			const FVector& Foot = Row[I%Row.Num()];
			Place.At = FTransform(Starboard, FVector(Foot.X, Foot.Y, (End ? Foot.Z : Ground+PalletHigh)+(I/Row.Num())*Load.High));
			if (I >= Row.Num()) { Place.Under = Yard.Places.Num()-Row.Num(); }
			Yard.Places.Add(Place);
		}
	}
	const int32 Count = Low.Num()+1;
	for (int32 I = 0; I < Count; ++I)
	{
		FPlace& Place = Yard.Places[I];
		Place.Load = SpaceDailyProps::MakeLoad(Kind, *Set, Root, static_cast<uint32>(Dice.RandRange(1, 1<<24)));
		if (Place.Load.IsValid()) { Place.Load->SetRelativeTransform(Place.At); }
	}
	UE_LOG(LogTemp, Display, TEXT("[carry] stores for her hold: %d of %s, %d places on her deck"), Count, ANSI_TO_TCHAR(Load.Words), Deck.Num());
	Yards.Add(MoveTemp(Yard));
	return true;
}

bool FSpaceCarryYards::Holds(ASpaceSite& Site, FYard& Yard)
{
	ASpaceShip* Ship = Yard.Ship.Get();
	if (!Ship) { return false; }
	// (She may be somewhere else from one moment to the next: that is gone too.)
	const FVector Lies = Site.GetActorTransform().InverseTransformPosition(Ship->GetActorLocation());
	if (Yard.Berth.IsZero()) { Yard.Berth = Lies; }
	const FVector Gone = Ship->GetActorLocation()-Site.GetActorTransform().TransformPosition(Yard.Berth);
	if (Ship->IsLanded() && Gone.SizeSquared() < 200.*200.) { return true; }
	// She goes, with what is in her. Whoever is still in her hold rides along (SpaceDailyAshore.cpp).
	const int32 Half = Yard.Places.Num()/2;
	for (int32 I = Half; I < Yard.Places.Num(); ++I)
	{
		if (USceneComponent* Load = Yard.Places[I].Load.Get()) { Load->AttachToComponent(Ship->GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform); }
	}
	for (FHand& Hand : Yard.Hands)
	{
		ASpaceNpc* Who = Hand.Who.Get();
		if (!Who) { continue; }
		if (Who->Daily) { Who->Daily->Errand.Reset(); }
	}
	Yard.Ship = nullptr;
	return false;
}

void FSpaceCarryYards::Staff(ASpaceSite& Site, FYard& Yard)
{
	const FTransform At = Yard.Set->GetActorTransform();
	const int32 Want = Yard.Cart != INDEX_NONE ? 1 : Yard.Kind == ELoad::Case || Yard.Kind == ELoad::Crate ? 1 : 2;
	for (int32 I = Yard.Hands.Num(); I < Want; ++I)
	{
		static const TCHAR* Roles[] = {TEXT("dockhand"), TEXT("worker"), TEXT("cargo_loader"), TEXT("mechanic")};
		const uint32 Looks = (GetTypeHash(Yard.Pad)+static_cast<uint32>(I)*7919u+GetTypeHash(Site.SiteName())+5u)*2654435761u;
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { return; }
		FVector Spot = At.TransformPosition(Yard.bHold ? Yard.Places[I ? Yard.Places.Num()/2-1 : 0].At.GetLocation()*FVector(1., 0., 1.)+FVector(I ? -60. : 30., 40., 5.) : Yard.Cart != INDEX_NONE ? FVector(-60., 0., 0.) : FVector(-75., (I ? 1. : -1.)*150., 0.));
		if (FHitResult Hit; Yard.bHold && Site.GetWorld()->LineTraceSingleByChannel(Hit, Spot+At.GetUnitAxis(EAxis::Z)*60., Spot-At.GetUnitAxis(EAxis::Z)*90., ECC_Visibility)) { Spot = Hit.ImpactPoint; }
		Person->Stand(Roles[Looks%UE_ARRAY_COUNT(Roles)], Looks, Spot, At.GetUnitAxis(EAxis::X), At.GetUnitAxis(EAxis::Z), -1, true);
		Person->Settle(&Site, -1, true);
		Site.People.Add(Person);
		FHand& Hand = Yard.Hands.AddDefaulted_GetRef();
		Hand.Who = Person;
		Hand.Rest = 1.5+I*4.+Person->Chance()*3.;
	}
}

void FSpaceCarryYards::Work(FYard& Yard, const double Dt)
{
	USceneComponent* Base = Yard.Set->GetRootComponent();
	const int32 Half = Yard.Places.Num()/2;
	if (Yard.Kind == ELoad::Trunk)
	{
		if (Yard.Hands.Num() < 2) { return; }
		ASpaceNpc* Two[2] = {Yard.Hands[0].Who.Get(), Yard.Hands[1].Who.Get()};
		if (!Two[0] || !Two[1]) { return; }
		for (ASpaceNpc* Who : Two) { if (const auto Job = FSpaceCarryErrand::Of(*Who); Job && !Job->Over()) { return; } }
		FHand& First = Yard.Hands[0];
		if (First.From != INDEX_NONE)
		{
			// (Only what has got there is there. Set down on the way, it is taken on from where it stands.)
			const USceneComponent* Thing = Yard.Places[First.From].Load.Get();
			const bool bThere = !Thing || FVector::Dist2D(Base->GetComponentTransform().InverseTransformPosition(Thing->GetComponentLocation()), Yard.Places[First.To].At.GetLocation()) < 60.;
			if (bThere) { Yard.Places[First.To].Load = Yard.Places[First.From].Load; Yard.Places[First.From].Load = nullptr; ++Shifted; Yard.Toward = 1-Yard.Toward; }
			First.From = First.To = INDEX_NONE;
			First.Rest = 16.+Two[0]->Chance()*22.;
		}
		First.Rest -= Dt;
		const auto Free = [](const ASpaceNpc& Who) { return Who.Mood == ASpaceNpc::EMood::Calm && !Who.InFocus() && !Who.InStreetTalk() && !Who.ChatWith.IsValid() && !Who.bHasSmartClaim && Who.HasAppearance(); };
		const int32 From = 1-Yard.Toward, To = Yard.Toward;
		if (First.Rest > 0. || !Free(*Two[0]) || !Free(*Two[1]) || !Yard.Places[From].Load.IsValid()) { return; }
		const FQuat Way = FRotator(0., To ? 90. : -90., 0.).Quaternion();
		FTransform Lies(Way, Yard.Places[From].At.GetLocation());
		if (const FTransform Now = Yard.Places[From].Load->GetComponentTransform().GetRelativeTransform(Base->GetComponentTransform()); FVector::Dist2D(Now.GetLocation(), Lies.GetLocation()) > 12.)
		{
			const FVector Long = Now.GetUnitAxis(EAxis::X);
			Lies = FTransform(FRotationMatrix::MakeFromXZ(Long.Dot(Way.GetForwardVector()) < 0. ? -Long : Long, FVector::UpVector).ToQuat(), Now.GetLocation());
		}
		// Whoever is nearer to a side takes that one.
		const FTransform At = Base->GetComponentTransform();
		const FVector Side = Way.RotateVector(FVector::RightVector);
		const bool bSwap = At.InverseTransformPosition(Two[0]->Feet()).Dot(Side) > At.InverseTransformPosition(Two[1]->Feet()).Dot(Side);
		if (FSpaceCarryErrand::GiveTwo(*Two[bSwap], *Two[!bSwap], Yard.Places[From].Load.Get(), Base, Lies, FTransform(Way, Yard.Places[To].At.GetLocation()), {})) { First.From = From; First.To = To; }
		return;
	}
	const ASpaceShip* Ship = Yard.Ship.Get();
	bool bClear = true;
	if (Yard.bHold)
	{
		// They keep out of the player's way: nobody starts up a ramp somebody else is on, or into a hold being used.
		if (!Ship) { return; }
		const APlayerController* PC = Ship->GetWorld()->GetFirstPlayerController();
		const FVector Eye = Ship->ToShipM(PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector);
		const bool bAboard = Ship->IsInCabin(Ship->FromShipM(Eye-FVector(0., 0., 1.))) || (FMath::Abs(Eye.Y) < 1.4 && Eye.X > Ship->Class().BoardM.X-.6 && Eye.X < 0. && Eye.Z < 2.4);
		bClear = Ship->IsRampOpen() && (bAtOnce || !bAboard);
	}
	const auto Inside = [&](const ASpaceNpc& Who) { return Ship && Ship->ToShipM(Who.Feet()).X > Ship->Class().BoardM.X-.2; };
	// Where it really is: somebody may have had to put it down on the way.
	const auto Lies = [&](const int32 I)
	{
		const FPlace& P = Yard.Places[I];
		const USceneComponent* Thing = P.Load.Get();
		const FTransform Is = Thing ? Thing->GetComponentTransform().GetRelativeTransform(Base->GetComponentTransform()) : P.At;
		return FVector::Dist(Is.GetLocation(), P.At.GetLocation()) > 12. ? FTransform(Is.GetRotation(), Is.GetLocation()) : P.At;
	};
	const auto Top = [&](const int32 I) { return !Yard.Places.ContainsByPredicate([&](const FPlace& P) { return P.Under == I && (P.Load.IsValid() || P.bSpoken); }); };
	for (FHand& Hand : Yard.Hands)
	{
		ASpaceNpc* Who = Hand.Who.Get();
		if (!Who) { continue; }
		const TSharedPtr<FSpaceCarryErrand> Job = FSpaceCarryErrand::Of(*Who);
		if (Job && !Job->Over()) { continue; }
		if (Hand.From != INDEX_NONE)
		{
			// (One that was dropped lies where it fell, and is put to rights when nobody is about.)
			FPlace& From = Yard.Places[Hand.From]; FPlace& To = Yard.Places[Hand.To];
			// (And one that was never fetched, for want of a way to it, is still where it was.)
			const USceneComponent* Thing = From.Load.Get();
			const bool bMoved = !Thing || FVector::Dist(Thing->GetComponentTransform().GetRelativeTransform(Base->GetComponentTransform()).GetLocation(), From.At.GetLocation()) > 12.;
			if (bMoved) { To.Load = From.Load; From.Load = nullptr; ++Shifted; }
			if (bMoved && Yard.bHold && Hand.To >= Half && To.Load.IsValid()) { To.Load->AttachToComponent(Ship->GetRootComponent(), FAttachmentTransformRules::KeepWorldTransform); }
			From.bSpoken = To.bSpoken = false;
			Hand.From = Hand.To = INDEX_NONE;
			Hand.Rest = !bMoved ? 20.+Who->Chance()*20. : Yard.bHold ? .2 : Who->Chance() < .25 ? 9.+Who->Chance()*12. : 1.+Who->Chance()*3.;
		}
		int32 Left = 0;
		for (int32 I = 0; I < Half; ++I) { const FPlace& P = Yard.Places[(1-Yard.Toward)*Half+I]; Left += P.Load.IsValid() && !P.bSpoken; }
		if (Yard.bHold && Inside(*Who) && Ship->IsRampOpen() && (!bClear || Left == 0))
		{
			// Nothing more to do up there: out, and rest beside the pallet.
			TArray<FVector> Away;
			RampWay(*Ship, false, Away);
			const FVector Foot = Yard.Places[&Hand == Yard.Hands.GetData() ? 0 : Half/2-1].At.GetLocation();
			Away.Add(FVector(Foot.X-(&Hand == Yard.Hands.GetData() ? -25. : 45.), 25., Foot.Z-PalletHigh));
			FSpaceCarryErrand::Go(*Who, Base, Away);
			continue;
		}
		if (!bClear) { continue; }
		Hand.Rest -= Dt;
		if (Hand.Rest > 0. || Who->Mood != ASpaceNpc::EMood::Calm || Who->InFocus() || Who->InStreetTalk() || Who->ChatWith.IsValid() || Who->bHasSmartClaim || !Who->HasAppearance()) { continue; }
		int32 Loaded[2] = {0, 0};
		for (int32 I = 0; I < Yard.Places.Num(); ++I) { Loaded[I/Half] += Yard.Places[I].Load.IsValid(); }
		if (Loaded[1-Yard.Toward] == 0) { Yard.Toward = 1-Yard.Toward; Hand.Rest = Yard.bShop ? 50.+Who->Chance()*60. : 14.+Who->Chance()*20.; continue; }
		int32 From = INDEX_NONE, To = INDEX_NONE;
		for (int32 I = Half-1; I >= 0; --I) { const int32 P = (1-Yard.Toward)*Half+I; if (Yard.Places[P].Load.IsValid() && !Yard.Places[P].bSpoken && Top(P)) { From = P; break; } }
		for (int32 I = 0; I < Half; ++I)
		{
			const int32 P = Yard.Toward*Half+I;
			const FPlace& Place = Yard.Places[P];
			if (!Place.Load.IsValid() && !Place.bSpoken && (Place.Under == INDEX_NONE || (Yard.Places[Place.Under].Load.IsValid() && !Yard.Places[Place.Under].bSpoken))) { To = P; break; }
		}
		if (From == INDEX_NONE || To == INDEX_NONE) { Hand.Rest = 2.; continue; }
		if (Yard.bHold)
		{
			// (One at a time bends to anything up there: the aisle is narrow. The other is on the way back meanwhile.)
			if (Yard.Hands.ContainsByPredicate([&](const FHand& H) { const TSharedPtr<FSpaceCarryErrand> Other = &H != &Hand && H.Who.IsValid() ? FSpaceCarryErrand::Of(*H.Who) : nullptr; return Other && Other->Bearing(); })) { Hand.Rest = .5; continue; }
			const bool bIn = Inside(*Who), bUp = Yard.Toward == 1;
			const FVector A = Yard.Places[From].At.GetLocation(), B = Yard.Places[To].At.GetLocation();
			TArray<FVector> There, Over;
			if (bIn && bUp) { There.Add(FVector(A.X > B.X ? A.X : FMath::Min(B.X, Ship->ToShipM(Who->Feet()).X*100.)-20., DownLane+16., Ship->Class().DoorM.Z*100.)); RampWay(*Ship, false, There); }
			else if (!bIn && !bUp) { RampWay(*Ship, true, There); }
			RampWay(*Ship, bUp, Over);
			if (TSharedPtr<FSpaceCarryErrand> Next = FSpaceCarryErrand::Give(*Who, Yard.Kind, Yard.Places[From].Load.Get(), Base, Lies(From), Yard.Places[To].At, There, Over))
			{
				Next->BackCm = 30.;
				Yard.Places[From].bSpoken = Yard.Places[To].bSpoken = true;
				Hand.From = From; Hand.To = To;
			}
			continue;
		}
		// Those who come and those who go keep to their own side of the lane.
		const SpaceCarry::FLoad& Load = SpaceCarry::LoadOf(Yard.Kind);
		const double Off = SpaceCarry::StandOff(Load), Lane = Yard.Toward ? -30. : 0.;
		const FVector A = Yard.Places[From].At.GetLocation(), B = Yard.Places[To].At.GetLocation();
		const FVector Way(A.X-Off-62.+Lane, 0., 0.), Up(0., 0., 1.);
		TArray<FVector> There, Over;
		if (Yard.Cart != INDEX_NONE)
		{
			// (Straight across: that was tried when it was set up.)
			if (TSharedPtr<FSpaceCarryErrand> Next = FSpaceCarryErrand::Give(*Who, Yard.Kind, Yard.Places[From].Load.Get(), Base, Lies(From), Yard.Places[To].At, There, Over))
			{
				Next->BackCm = To == 0 ? 26. : 0.;
				Yard.Places[From].bSpoken = Yard.Places[To].bSpoken = true;
				Hand.From = From; Hand.To = To;
			}
			continue;
		}
		const FVector Now = Base->GetComponentTransform().InverseTransformPosition(Who->Feet());
		if (FMath::Abs(Now.Y-A.Y) > 90. || Now.X > A.X-Off+6.) { There.Add(FVector(Way.X-46., A.Y, A.Z)*(FVector(1., 1., 0.))+Up*2.); }
		Over.Add(FVector(Way.X, FMath::Lerp(A.Y, B.Y, .2), 2.)); Over.Add(FVector(Way.X, FMath::Lerp(A.Y, B.Y, .8), 2.));
		if (TSharedPtr<FSpaceCarryErrand> Next = FSpaceCarryErrand::Give(*Who, Yard.Kind, Yard.Places[From].Load.Get(), Base, Lies(From), Yard.Places[To].At, There, Over))
		{
			Next->BackCm = 42.;
			Yard.Places[From].bSpoken = Yard.Places[To].bSpoken = true;
			Hand.From = From; Hand.To = To;
		}
	}
}

void FSpaceCarryYards::Update(ASpaceSite& Site)
{
	static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("PriorCarry")) || FParse::Param(FCommandLine::Get(), TEXT("PriorDaily"));
	UWorld* World = Site.GetWorld();
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (bOff || !PC || !PC->PlayerCameraManager || ASpaceNpc::AreNpcsDisabled()) { return; }
	const double Now = World->GetTimeSeconds(), Dt = FMath::Clamp(Now-Last, 0., 1.);
	Last = Now;
	if (Site.IsHidden()) { Close(); return; }
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation(), Ahead = PC->PlayerCameraManager->GetCameraRotation().Vector();
	// Which ship stands here now. One that has only just been put there finds nothing of the last one's, and nothing under her.
	const ASpaceGameMode* Berths = World->GetAuthGameMode<ASpaceGameMode>();
	const ASpaceShip* Craft = Berths ? Berths->PlayerShip() : nullptr;
	const FString Stands = Craft ? Craft->Class().Id : FString();
	const bool bSwapped = !Stood.IsEmpty() && Stands != Stood;
	Stood = Stands;
	static const bool bPriorSwap = FParse::Param(FCommandLine::Get(), TEXT("PriorShipRoom"));
	for (int32 I = Yards.Num()-1; I >= 0; --I)
	{
		FYard& Yard = Yards[I];
		bool bInHerWay = !bPriorSwap && bSwapped && Yard.bHold && Yard.Class != Stands;
		if (!bPriorSwap && !bInHerWay && Yard.Set.IsValid() && (!Yard.bHold || !Yard.Ship.IsValid()) && Yard.Cart == INDEX_NONE)
		{
			// (Come down on it while somebody looks: it stays until they look away.)
			const FTransform At = Yard.Set->GetActorTransform();
			const FVector To = At.GetLocation()-Eye;
			const bool bSeen = !bSwapped && To.Size() < 5200. && To.GetSafeNormal().Dot(Ahead) > .2;
			bInHerWay = !bSeen && Yard.Places.ContainsByPredicate([&](const FPlace& P) { return FSpaceDailyStreet::UnderShip(Craft, At.TransformPosition(P.At.GetLocation()*FVector(1., 1., Yard.bHold ? 1. : 0.))); });
		}
		if (bInHerWay) { UE_LOG(LogTemp, Display, TEXT("[carry] cleared away for the %s: %s"), *Stands, Yard.bHold ? TEXT("the last ship's stores") : TEXT("a yard beside the pad")); Never.Remove(Yard.Pad); }
		// (The people of the place were sent home, and theirs with them: it is set up afresh when it fills again.)
		const bool bEmptied = !Yard.Hands.IsEmpty() && !Yard.Hands.ContainsByPredicate([](const FHand& H) { return H.Who.IsValid(); });
		if (bInHerWay || bEmptied || !Yard.Set.IsValid() || FVector::Dist(Eye, Yard.Set->GetActorLocation()) > GoneCm)
		{
			for (FHand& Hand : Yard.Hands) { if (ASpaceNpc* Who = Hand.Who.Get()) { if (Who->Daily) { Who->Daily->Errand.Reset(); } Site.People.RemoveSingle(Who); Who->Destroy(); } }
			if (AActor* Set = Yard.Set.Get()) { Set->Destroy(); }
			Yards.RemoveAt(I);
			continue;
		}
		// Hurt, hired or gone: no longer ours.
		for (int32 H = Yard.Hands.Num()-1; H >= 0; --H)
		{
			ASpaceNpc* Who = Yard.Hands[H].Who.Get();
			if (Who && !Who->bCrew && !Who->bDismissed && !Who->IsOutOfIt()) { continue; }
			for (const int32 P : {Yard.Hands[H].From, Yard.Hands[H].To}) { if (P != INDEX_NONE) { Yard.Places[P].bSpoken = false; } }
			Yard.Hands.RemoveAt(H);
			if (Yard.Hands.IsEmpty()) { Never.Add(Yard.Pad, Now+900.); }
		}
		if (Yard.bHold && !Holds(Site, Yard)) { continue; }
		if (Yard.Cart != INDEX_NONE && Site.Patrons()) { Site.Patrons()->Keep(Yard.Cart, Now+60.); }
		// (Nobody is sent into a ship that is about to go.)
		if (const ASpaceShip* Hers = Yard.Ship.Get(); Yard.bHold && Hers && FSpaceDailyLife::Going(*Hers)) { continue; }
		Work(Yard, Dt);
	}
	// Her own hold. (Set up while the ramp is still shut, so that they stand there when it comes down.)
	const ASpaceGameMode* Game = World->GetAuthGameMode<ASpaceGameMode>();
	ASpaceShip* Ship = Game ? Game->PlayerShip() : nullptr;
	if (Ship && Ship->IsLanded() && Ship->HasWyvernRefit() && !Yards.ContainsByPredicate([](const FYard& Y) { return Y.bHold && Y.Ship.IsValid(); }))
	{
		const double* When = Never.Find(-500);
		const FVector Astern = Ship->FromShipM(Ship->Class().BoardM-FVector(3., 0., 0.)), Ray = Astern-Eye;
		const bool bSealed = Ship->IsRampShut() && Ship->IsInCabin(Eye-Ship->GetActorUpVector()*100.);
		const bool bHere = Site.Pads().ContainsByPredicate([&](const auto& Pad) { return FVector::Dist(Pad.CentreCm, Ship->GetActorLocation()) < Pad.SizeM*50.+900.; });
		// (A film does not wait two minutes for the next try.)
		if (bHere && (!When || Now > (bAtOnce ? FMath::Min(*When, HoldTried+3.) : *When)) && Ray.Size() < SeenCm && (bAtOnce || bSealed || Ray.Size() > 5200. || Ray.GetSafeNormal().Dot(Ahead) < .2))
		{
			Never.Add(-500, Now+120.); HoldTried = Now;
			if (BuildHold(Site, *Ship)) { Staff(Site, Yards.Last()); }
		}
	}
	// The carts of the street, one or two at a time.
	for (const TCHAR* Kind : {TEXT("haul"), TEXT("counter"), TEXT("produce")})
	{
		FSpaceQuarterPatrons* Patrons = Site.Patrons();
		const bool bShop = Kind[0] != TEXT('h');
		if (!Patrons || Algo::CountIf(Yards, [bShop](const FYard& Y) { return Y.Cart != INDEX_NONE && Y.bShop == bShop; }) >= (bShop ? 1 : 2)) { continue; }
		TArray<TPair<int32, FTransform>> Stands;
		Patrons->Standing(Site, Kind, Eye, bShop ? 45. : 60., Stands);
		int32 Tried = 0;
		for (const auto& Each : Stands)
		{
			const FVector Ray = Each.Value.GetLocation()-Eye;
			const double Off = Ray.Size();
			if (Off < 500. || (!bAtOnce && Off < 3800. && Ray.GetSafeNormal().Dot(Ahead) > .25)) { continue; }
			if (++Tried > 2) { break; }
			const bool bMade = BuildCart(Site, Each.Key, Each.Value, bShop);
			Patrons->Keep(Each.Key, Now+(bMade ? 600. : 1800.));
			if (bMade) { Staff(Site, Yards.Last()); break; }
		}
	}
	if (Algo::CountIf(Yards, [](const FYard& Y) { return Y.Cart == INDEX_NONE && !Y.bHold; }) >= 2) { return; }
	int32 Best = INDEX_NONE;
	double Near = SeenCm;
	for (int32 I = 0; I < Site.Pads().Num(); ++I)
	{
		if (Yards.ContainsByPredicate([I](const FYard& Y) { return Y.Pad == I; })) { continue; }
		if (const double* When = Never.Find(I); When && Now < *When) { continue; }
		const FVector Ray = Site.Pads()[I].CentreCm-Eye;
		const double Off = Ray.Size();
		// (Nothing appears beside somebody who is looking that way.)
		if (Off < Near && (bAtOnce || Off > 5200. || Ray.GetSafeNormal().Dot(Ahead) < .2)) { Near = Off; Best = I; }
	}
	if (Best == INDEX_NONE) { return; }
	Never.Add(Best, Now+240.);
	if (Build(Site, Best)) { Never.Remove(Best); Staff(Site, Yards.Last()); }
}

bool FSpaceCarryYards::Nearest(const FVector& To, FTransform& Where, TArray<ASpaceNpc*>& People, const bool bHold) const
{
	const FYard* Best = nullptr;
	for (const FYard& Yard : Yards) { if (Yard.Set.IsValid() && Yard.bHold == bHold && (!Best || FVector::Dist(To, Yard.Set->GetActorLocation()) < FVector::Dist(To, Best->Set->GetActorLocation()))) { Best = &Yard; } }
	if (!Best) { return false; }
	Where = Best->Set->GetActorTransform();
	for (const FHand& Hand : Best->Hands) { if (Hand.Who.IsValid()) { People.Add(Hand.Who.Get()); } }
	return true;
}

int32 FSpaceCarryYards::Hangs(const ASpaceSite& Site, const double Cm) const
{
	int32 Out = 0;
	for (const FYard& Yard : Yards)
	{
		if (!Yard.Set.IsValid() || Yard.Places.IsEmpty() || Yard.Cart != INDEX_NONE) { continue; }
		const FVector Up = Site.GetActorUpVector(), At = Yard.Set->GetActorTransform().TransformPosition(Yard.Places[0].At.GetLocation());
		FCollisionQueryParams Query(FName(TEXT("CarryHangs")), true, Yard.Set.Get());
		FHitResult Hit;
		Out += !Site.GetWorld()->LineTraceSingleByChannel(Hit, At+Up*20., At-Up*(PalletHigh+Cm), ECC_Visibility, Query, NoPeople()) || (Hit.GetActor() && Hit.GetActor()->IsA<ASpaceShip>());
	}
	return Out;
}
