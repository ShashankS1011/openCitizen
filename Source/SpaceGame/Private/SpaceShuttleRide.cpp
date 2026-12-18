#include "SpaceShuttle.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SpaceCharacter.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceGameMode.h"
#include "SpaceSite.h"

namespace StarlingSeat
{
	// Reserved outside the streetcar's per-vehicle chair range.
	constexpr int32 Index=9101;
	static FVector Hip() { return FVector(0.,932.1,47.9); }
	static FVector Stand() { return FVector(0.,829.2,0.); }

	static bool Watching(const ASpaceCharacter& By,const FTransform& Frame,const FVector& At,double Range,double Alignment)
	{
		const FVector Delta=Frame.TransformPositionNoScale(At)-By.InteractionHeadCm();
		return Delta.SizeSquared()<=FMath::Square(Range) && Delta.GetSafeNormal().Dot(By.InteractionAim())>=Alignment;
	}
}

FSpaceShuttle* FSpaceShuttle::For(const ASpaceCharacter& By)
{
	auto* Game=By.GetWorld() ? By.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Game ? Game->StarlingPost() : nullptr;
}

double FSpaceShuttle::ForwardAlignment(const ASpaceCharacter* Passenger,const FVector& View) const
{
	return bSeated && Passenger && Guest.Get()==Passenger && Car.IsValid()
		? Vessel().GetUnitAxis(EAxis::Y).Dot(View) : -1.;
}

bool FSpaceShuttle::Owns(const FSpaceSmartObjectClaim& Seat)
{
	return Seat.MovingSeatIndex==StarlingSeat::Index;
}

bool FSpaceShuttle::Refresh(FSpaceSmartObjectClaim& Seat)
{
	const auto* Hull=Seat.MovingSeatFrame.Get();
	if (!Owns(Seat) || !Hull || !Hull->IsRegistered() || !IsValid(Hull->GetOwner()) || Hull->GetOwner()->IsHidden())
	{
		return false;
	}
	const FTransform& Frame=Hull->GetComponentTransform();
	Seat.SeatHipWorldCm=Frame.TransformPositionNoScale(StarlingSeat::Hip());
	Seat.EntryStandWorldCm=Frame.TransformPositionNoScale(StarlingSeat::Stand());
	Seat.FacingWorld=Frame.GetUnitAxis(EAxis::Y);
	return true;
}

FVector FSpaceShuttle::SeatUp(const ASpaceCharacter& By)
{
	const auto& Seat=By.ActiveSmartObjectClaim();
	return Owns(Seat) && By.IsInSmartObjectSlot() && Seat.MovingSeatFrame.IsValid()
		? Seat.MovingSeatFrame->GetUpVector() : FVector::ZeroVector;
}

bool FSpaceShuttle::CanStand(const ASpaceCharacter& By)
{
	const auto* Line=For(By);
	return !Line || !Line->Run.Locked();
}

bool FSpaceShuttle::FindAisle(const ASpaceCharacter& By,FSpaceSmartObjectClaim& Seat)
{
	auto* World=By.GetWorld();
	const auto* Hull=Seat.MovingSeatFrame.Get();
	const auto* BodyCapsule=By.GetCapsuleComponent();
	if (!World || !Hull || !BodyCapsule) { return false; }
	const FTransform& Frame=Hull->GetComponentTransform();
	const float Half=BodyCapsule->GetScaledCapsuleHalfHeight();
	const auto Shape=FCollisionShape::MakeCapsule(BodyCapsule->GetScaledCapsuleRadius(),Half);
	FCollisionQueryParams Filter(TEXT("SkylarkExit"),true,&By);
	// The back of seat 01 is solid. Returning to the centreline behind
	// that shell with a seated eye height briefly obscures the whole view.
	// Prefer the open step beside the armrest, keeping all alternatives
	// collision-tested in case another passenger occupies the aisle.
	static const bool bRear=FParse::Param(FCommandLine::Get(),TEXT("PriorShuttleExit"));
	const FVector Side(104.7,922.1,0.);
	for (const FVector& Local : {bRear ? StarlingSeat::Stand() : Side,bRear ? Side : StarlingSeat::Stand(),
		FVector(-104.7,922.1,0.),FVector(.0,768.1,0.)})
	{
		const FVector Foot=Frame.TransformPositionNoScale(Local);
		const FVector Centre=Foot+Frame.GetUnitAxis(EAxis::Z)*(Half+2.);
		if (!World->OverlapBlockingTestByChannel(Centre,Frame.GetRotation(),ECC_Pawn,Shape,Filter))
		{
			Seat.EntryStandWorldCm=Foot;
			return true;
		}
	}
	return false;
}

FString FSpaceShuttle::SeatPrompt(const ASpaceCharacter& By)
{
	const auto* Line=For(By);
	if (!Line || Line->Run.Waiting()) { return TEXT("Step into the aisle"); }
	if (!Line->Run.Locked()) { return TEXT("Cancel boarding"); }
	if (Line->AtDial(By)) { return TEXT("Read the Skylark flight card"); }
	return FString();
}

int32 FSpaceShuttle::Near(const ASpaceCharacter& By,double RadiusM) const
{
	for (int I=0; I<2; ++I)
	{
		const auto* Port=Ports[I].Site.Get();
		if (Port && !Port->IsHidden() && FVector::DistSquared(By.GetActorLocation(),Room(I).GetLocation())<FMath::Square(RadiusM*100.))
		{
			return I;
		}
	}
	return INDEX_NONE;
}

FSpaceShuttle::EFocus FSpaceShuttle::Pick(const ASpaceCharacter& By,int32& Port) const
{
	Port=INDEX_NONE;
	if (bAway || !InService() || !Run.Waiting() || bSeated || By.IsInSmartObjectSlot()
		|| By.IsDown() || By.IsHidden() || By.IsRiding() || By.IsAboard() || By.IsCarrying()
		|| By.IsInTacticalCover() || By.IsTraversing() || !By.bGroundFound) { return EFocus::None; }
	Port=Run.Port;
	const FTransform Frame=Room(Port);
	const FVector At=Frame.InverseTransformPositionNoScale(By.GetActorLocation());
	if (FMath::Abs(At.Z-85.)>35. || FMath::Abs(At.X)>780. || At.Y<439. || At.Y>3700.) { return EFocus::None; }
	if (At.Y>3280.)
	{
		const FTransform Cabin=Vessel();
		const FVector Here=Cabin.InverseTransformPositionNoScale(By.GetActorLocation());
		if (FMath::Abs(Here.X)<154. && Here.Y>703. && Here.Y<992.
			&& (StarlingSeat::Watching(By,Cabin,FVector(0.,874.,109.),225.,.753)
				|| StarlingSeat::Watching(By,Cabin,StarlingSeat::Hip(),238.,.848)))
		{
			return EFocus::Board;
		}
	}
	if (At.Y<801. && StarlingSeat::Watching(By,Frame,FVector(-362.2,779.,148.8),219.,.867))
	{
		return EFocus::Stamp;
	}
	if (At.Y<2507. && (StarlingSeat::Watching(By,Frame,FVector(-306.2,2512.7,133.4),236.,.844)
		|| StarlingSeat::Watching(By,Frame,FVector(-767.8,2512.7,133.4),236.,.844)))
	{
		return EFocus::Timetable;
	}
	return EFocus::None;
}

ASpaceSite* FSpaceShuttle::Focus(const ASpaceCharacter& By,FString& Prompt) const
{
	int32 Port=INDEX_NONE;
	switch (Pick(By,Port))
	{
	case EFocus::Board:
		Prompt=Port ? TEXT("Fly to Highport   /   90 s   /   Free") : TEXT("Fly to Meridian   /   90 s   /   Free");
		break;
	case EFocus::Stamp: Prompt=TEXT("Inspect the first flight cover"); break;
	case EFocus::Timetable: Prompt=TEXT("Read the Skylark timetable"); break;
	default: return nullptr;
	}
	return Ports[Port].Site.Get();
}

bool FSpaceShuttle::Use(ASpaceSite& At,ASpaceCharacter& By)
{
	int32 Port=INDEX_NONE;
	const auto Which=Pick(By,Port);
	if (Which==EFocus::None || Ports[Port].Site.Get()!=&At) { return false; }
	auto* Game=By.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game) { return false; }
	if (Which==EFocus::Board)
	{
		if (!Sit(By,Port)) { Game->Announce(TEXT("Please keep the cabin aisle clear.")); }
	}
	else
	{
		Game->MenuOpenedFrame=GFrameCounter;
		Game->MenuStack.Open([this,Game,Port,Which](FSpaceMenuPage& Page)
		{
			Leaflet(*Game,Page,Port,Which==EFocus::Stamp);
		});
	}
	return true;
}

bool FSpaceShuttle::Sit(ASpaceCharacter& By,int32 Port)
{
	if (bSeated || !Run.Waiting() || Port!=Run.Port || !By.GetCharacterMovement() || By.GetCharacterMovement()->IsFalling())
	{
		return false;
	}
	FSpaceSmartObjectClaim Slot;
	Slot.MovingSeatFrame=Body.Get();
	Slot.MovingSeatIndex=StarlingSeat::Index;
	Slot.PartId=TEXT("sp01_skylark");
	Slot.Family=TEXT("skylark");
	Slot.SlotName=TEXT("observation_01");
	Slot.SlotKindMask=ESpaceSmartSlotKind::SitDinerBooth;
	Slot.bHasSeatHip=true;
	Slot.bAllowNpc=false;
	if (!Refresh(Slot) || !FindAisle(By,Slot) || !Run.Enter(Port)) { return false; }
	By.StowDrink();
	By.StowReceiver();
	if (!By.EnterPlayerSmartObject(Ports[Port].Site.Get(),Slot))
	{
		Run.Rest(Port);
		return false;
	}
	StopSound();
	Guest=&By;
	LastSeatCm=Slot.SeatHipWorldCm;
	bSeated=true;
	Notice=INDEX_NONE;
	bFirstPerson=!By.bThirdPerson;
	By.SetFirstPerson(true);
	By.Prompt=SeatPrompt(By);
	return true;
}

bool FSpaceShuttle::Clear() const
{
	if (!InService()) { return false; }
	const auto* Traveller=Guest.Get();
	if (!Traveller || !Traveller->GetWorld()) { return false; }
	FCollisionQueryParams Filter(TEXT("SkylarkClear"),false,Traveller);
	Filter.AddIgnoredActor(Car.Get());
	Filter.AddIgnoredActor(Ports[Run.Port].Site.Get());
	const FTransform Frame=Vessel();
	// An unseated passenger on either side of the gate, or a guest who
	// wanders down the aisle, must never be displaced by a departure.
	FCollisionObjectQueryParams Traffic(ECC_Pawn);
	auto Occupied=[&](const FVector& Point,const FVector& Half)
	{
		return Traveller->GetWorld()->OverlapAnyTestByObjectType(Frame.TransformPositionNoScale(Point),
			Frame.GetRotation(),Traffic,FCollisionShape::MakeBox(Half),Filter);
	};
	return !Occupied(FVector(0.,-43.,118.),FVector(271.,95.,118.))
		&& !Occupied(FVector(0.,574.,118.),FVector(221.,574.,118.));
}

void FSpaceShuttle::Report(ASpaceGameMode& Realm)
{
	using namespace Starling;
	int32 Current=0;
	if (Run.Stage==ERun::Seating) { Current=bWaitingForClearance ? 1 : 0; }
	else if (Run.Stage==ERun::Seal) { Current=Run.Reopening ? 1 : 2; }
	else if (Run.Travelling()) { Current=Run.Time<6. ? 3 : Run.Time<25. ? 8 : Run.Time<62. ? 4 : 5; }
	else if (Run.Stage==ERun::Open) { Current=6; }
	else { Current=7; }
	if (Current==Notice) { return; }
	Notice=Current;
	const bool Up=Run.Destination()==0;
	const TCHAR* Place=Up ? TEXT("Highport") : TEXT("Meridian");
	switch (Current)
	{
	case 0:
		Realm.Announce(FString::Printf(TEXT("Skylark   /   %s     Your ship will stay here."),Place));
		break;
	case 1: Realm.Announce(TEXT("Holding for passengers in the doorway.")); break;
	case 3:
		Realm.Announce(FString::Printf(TEXT("Skylark   /   %s     Arrival in 85 seconds"),Place));
		break;
	case 8: Realm.Announce(TEXT("Look down at either brass dial for your flight card.")); break;
	case 4:
		Realm.Announce(Up ? TEXT("Climbing through the upper atmosphere") : TEXT("Leaving Highport orbit"));
		break;
	case 5:
		Realm.Announce(Up ? TEXT("Approaching Highport   /   Rim Transfer") : TEXT("Approaching Meridian   /   Capital Quay"));
		break;
	case 7:
		Realm.Announce(FString::Printf(TEXT("%s     %s"),Place,
			Mail.Pending() && Mail.Brought && Mail.Destination()==Run.Port
				? TEXT("Bring the envelope to the postal counter.") : TEXT("Free return from this gate.")));
		break;
	default: break;
	}
}

void FSpaceShuttle::Reset(ASpaceGameMode& Realm)
{
	StopSound();
	TrackCard(Realm,true);
	auto* Rider=Guest.Get();
	const int32 Stop=Run.RecoveryGate(Ports[0].Site.IsValid(),Ports[1].Site.IsValid());
	const bool Alternate=Stop!=Run.Port;
	const bool Disrupted=Run.Locked() || !InService();
	const FVector Anchor=Body.IsValid() ? Vessel().TransformPositionNoScale(StarlingSeat::Hip()) : LastSeatCm;
	// An explicit move or a respawn owns its new position. Only a rider
	// still physically stranded in this cabin needs an emergency return.
	const bool Return=Disrupted && Rider && !Rider->IsDown() && !Rider->IsHidden()
		&& !Rider->IsRiding() && !Rider->IsAboard() && Rider==Realm.Walker && Stop!=INDEX_NONE
		&& FVector::DistSquared(Rider->GetActorLocation(),Anchor)<FMath::Square(255.);
	if (Rider && Owns(Rider->ActiveSmartObjectClaim())) { Rider->ReleasePlayerSmartObjectClaim(false); }
	if (Rider && !Rider->IsHidden() && !Rider->IsAboard() && !Rider->IsRiding() && !Rider->IsDown())
	{
		Rider->SetFirstPerson(bFirstPerson);
	}
	Guest.Reset();
	bSeated=false;
	bWaitingForClearance=false;
	Notice=INDEX_NONE;
	Run.Rest(Stop);
	if (Return && Realm.Planet)
	{
		Ports[Stop].Site->SetShown(true);
		const FTransform Frame=Room(Stop);
		Rider->PlaceOnFloor(Realm.Planet.Get(),Frame.TransformPositionNoScale(FVector(-537.,2358.,0.)),
			-Frame.GetUnitAxis(EAxis::Y));
		Realm.Announce(Alternate ? TEXT("Flight interrupted. Diverted to the other gate.")
			: TEXT("Flight interrupted. Returned to the departure gate."));
	}
	if (Disrupted && InService()) { Moor(Stop); }
	if (!InService())
	{
		bAway=true;
		if (auto* Craft=Car.Get())
		{
			Craft->SetActorHiddenInGame(true);
			Craft->SetActorEnableCollision(false);
		}
	}
	SetDoors();
}

void FSpaceShuttle::Tick(ASpaceGameMode& Realm,double DeltaSeconds)
{
	using namespace Starling;
	auto* Walker=Realm.Walker.Get();
	if (Mail.Pending() && IsValid(Walker) && Walker->IsDown())
	{
		Mail.Lost();
		SetStamps();
	}
	if (bSeated)
	{
		// Compare in last frame's cabin space before advancing. A death,
		// load, possession change or external relocation releases the claim
		// without pulling a player back from their new location.
		const bool Same=InService() && IsValid(Walker) && Guest.Get()==Walker && !Walker->IsDown()
			&& !Walker->IsAboard() && !Walker->IsRiding() && !Walker->IsHidden()
			&& Walker->IsInSmartObjectSlot() && Owns(Walker->ActiveSmartObjectClaim())
			&& Walker->ActiveSmartObjectClaim().MovingSeatFrame.Get()==Body.Get()
			&& FVector::DistSquared(Walker->GetActorLocation(),
				Vessel().TransformPositionNoScale(StarlingSeat::Hip()))<FMath::Square(303.);
		if (!Same)
		{
			Reset(Realm);
			return;
		}
		const auto Before=Run.Stage;
		const bool Test=Before==ERun::Seating || Before==ERun::Seal;
		bWaitingForClearance=Test && !Clear();
		Run.Advance(DeltaSeconds,true,!bWaitingForClearance);
		if (Run.Stage==ERun::Open && Before==ERun::Crossing)
		{
			// Sample the final frame explicitly also on a slow or uneven tick.
			// Run.Port is already the destination after Advance.
			Walker->ActivePlayerSmartSite=Ports[Run.Port].Site.Get();
			Car->SetActorTransform(Berth(Run.Port),false,nullptr,ETeleportType::TeleportPhysics);
			Refresh(Walker->ActivePlayerSmartClaim);
			const auto Up=Vessel().GetUnitAxis(EAxis::Z);
			const double Half=Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			Walker->SetActorLocation(Walker->ActivePlayerSmartClaim.SeatHipWorldCm+Up*(Half-47.9),
				false,nullptr,ETeleportType::TeleportPhysics);
		}
		if (Run.Travelling())
		{
			Move(Realm,*Walker);
		}
		else { UpdateClock(Run.Port); }
		if (Run.Waiting() && Before==ERun::Open)
		{
			Mail.Land(Run.Port);
			SetStamps();
			UE_LOG(LogTemp,Display,TEXT("[starling] landed at %d trips=%u cover=%u"),Run.Port,Run.Trips,Mail.Revision);
		}
		LastSeatCm=Walker->ActivePlayerSmartClaim.SeatHipWorldCm;
		SetDoors();
		Report(Realm);
		Sound(Realm,Before,DeltaSeconds);
		TrackCard(Realm);
		return;
	}
	if (!InService())
	{
		// A missing craft must seal the platform. Losing the remote
		// terminal alone leaves a locally docked cabin open to exit.
		if (!bAway && (!Car.IsValid() || !Body.IsValid()))
		{
			bAway=true;
			SetDoors();
		}
		StopSound();
		return;
	}

	const int32 Here=IsValid(Walker) && !Walker->IsHidden() && !Walker->IsDown()
		? Near(*Walker,bAway ? 2600. : 2800.) : INDEX_NONE;
	if (Here==INDEX_NONE)
	{
		if (!bAway)
		{
			StopSound();
			bAway=true;
			Car->SetActorHiddenInGame(true);
			Car->SetActorEnableCollision(false);
			SetDoors();
		}
		return;
	}
	// A player who returns by their own ship finds this service waiting
	// at the new departure gate. Never move an occupied vehicle to do so.
	if (bAway || Here!=Run.Port) { Moor(Here); }
	UpdateClock(Here);
	WorkshopSound(Realm,*Walker,DeltaSeconds);
}
