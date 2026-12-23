#include "SpaceDailyLife.h"
#include "SpaceSite.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDayTrip.h"
#include "SpaceDayTripLines.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceRampApproach.h"
#include "SpaceWyvernNavigator.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

bool SpaceDayTrip::UsePassengerPose()
{
	static const bool bEnabled = !FParse::Param(FCommandLine::Get(),TEXT("LegacyPassengerPose"));
	return bEnabled;
}

// The same resident walks both legs. The home site retains its place
// reservation, but the character supplies its own visibility and ticking
// while out of the district. No second actor in a borrowed uniform.
struct FSpacePassenger
{
	TWeakObjectPtr<ASpaceShip> Craft;
	TWeakObjectPtr<ASpaceCharacter> Host;
	SpaceDayTrip::FTrip Trip;
	TArray<FVector> Path;
	TArray<FVector> DeckTrail;
	TArray<FVector> ReturnDeck;
	FVector HomeCm = FVector::ZeroVector;
	FVector WaveCm = FVector::ZeroVector;
	ECollisionResponse PawnResponse = ECR_Block;
	double Best = 1.e9;
	double Stall = 0.;
	int32 Repairs = 0;
	bool bAtSeat = false;

	// The street graph reaches a landing pad but omits individual parked
	// hulls. Save the supported path the pedestrian actually took around
	// those obstacles, including turns, while the route is still fresh.
	// The leg can last at most 145s at 147 cm/s, hence < 1200 samples.
	TArray<FVector> Approach;
	bool bRetracing = false;
	void RecordStep(const FVector& Point)
	{
		if (Approach.IsEmpty() || FVector::DistSquared(Point,Approach.Last()) >= 20.*20.)
		{
			Approach.Add(Point);
		}
	}

	bool RetraceGround(const FVector& Here)
	{
		// A call from a previous address or a different berth needs fresh
		// routing. In particular, never head straight through the terminal
		// to join the middle of a path from the other end of the port.
		if (Approach.Num()<2 || FVector::DistSquared(Approach.Last(),Here)>97.*97.
			|| FVector::DistSquared(Approach[0],HomeCm)>42.*42.) { return false; }
		Path.Reset(Approach.Num()+1);
		for (int32 I=Approach.Num()-1; I>=0; --I) { Path.Add(Approach[I]); }
		if (FVector::DistSquared(Path.Last(),HomeCm)>9.) { Path.Add(HomeCm); }
		bRetracing = true;
		return true;
	}

	void FreshPath()
	{
		Best = 1.e9;
		Stall = 0.;
		Repairs = 0;
	}

	void Retrace(const TArray<FVector>& Points, const FVector& Wave)
	{
		Path.Reset(Points.Num()+1);
		for (int32 I = Points.Num()-1; I >= 0; --I) { Path.Add(Points[I]); }
		Path.Add(Wave);
		FreshPath();
	}

	// A low ramp passes under the street graph's waist-height clearance
	// capsule. Do not mistake the side of the deployed ramp for a step
	// on the way to the meeting point. Only substitute the final leg
	// when every segment can be walked directly on the pad.
	void ClearRamp(ASpaceNpc& Local, ASpaceShip& Vessel, ASpaceCharacter* Visitor)
	{
		using namespace SpaceRampApproach;
		static const bool bLegacy = FParse::Param(FCommandLine::Get(),TEXT("LegacyPadApproach"));
		auto* Site = Local.BelongsTo();
		if (!Site || Path.IsEmpty() || bLegacy) { return; }
		const FVector Toe = Vessel.ToShipM(Vessel.NavigatorWaveCm()) + FVector(1.05,1.72,0.);
		const auto Relative = [&](const FVector& World)
		{
			const FVector P = Vessel.ToShipM(World)-Toe;
			return FPoint{P.X,P.Y};
		};
		auto Previous = Relative(Local.FloorPoint());
		int32 First = INDEX_NONE;
		for (int32 I=0; I<Path.Num(); ++I)
		{
			const auto Next = Relative(Path[I]);
			if (Crosses(Previous,Next)) { First=I; break; }
			Previous=Next;
		}
		if (First==INDEX_NONE) { return; }
		const auto Side = Previous.Y<0. ? -1. : 1.;
		const FVector Up = Vessel.GetActorUpVector();
		FCollisionQueryParams GroundQuery(TEXT("ArrivalPad"),true,&Local);
		GroundQuery.AddIgnoredActor(&Vessel);
		for (double Width : {ClearSide,ClearSide+1.25,ClearSide+3.5})
		{
			const FVector Aim = Vessel.FromShipM(Toe + FVector(Behind,Side*Width,0.));
			FHitResult Ground;
			if (!Local.GetWorld()->LineTraceSingleByChannel(Ground,Aim+Up*68.,Aim-Up*68.,ECC_Pawn,GroundQuery) ||
				Ground.ImpactNormal.Dot(Up)<.8) { continue; }
			const FVector At = Ground.ImpactPoint;
			if (Crosses(Relative(At),Relative(WaveCm)) ||
				Site->Directions(At,WaveCm,Visitor,&Local,false).Num()!=1) { continue; }
			for (int32 I=First; I>=0 && I>=First-3; --I)
			{
				const auto From = I ? Path[I-1] : Local.FloorPoint();
				if (FVector::DistSquared(From,At)>3500.*3500.) { break; }
				if (Crosses(Relative(From),Relative(At)) ||
					Site->Directions(From,At,Visitor,&Local,false).Num()!=1) { continue; }
				Path.SetNum(I);
				Path.Add(At);
				Path.Add(WaveCm);
				UE_LOG(LogTemp,Display,TEXT("[window-seat] turn behind ramp from %.2f/%.2f side %.2fm"),
					Relative(From).X,Relative(From).Y,Side*Width);
				return;
			}
		}
	}

	static bool FindSide(ASpaceNpc& Local, ASpaceShip& Vessel, FVector& Side)
	{
		const FVector Vertical = Vessel.GetActorUpVector();
		const FVector Waiting = Vessel.NavigatorWaveCm();
		FCollisionQueryParams Check(TEXT("FlightMeeting"),true,&Local);
		Check.AddIgnoredActor(&Vessel);
		FHitResult Ground;
		if (!Local.GetWorld()->LineTraceSingleByChannel(Ground, Waiting+Vertical*68.,Waiting-Vertical*68.,ECC_Pawn,Check)
			|| Ground.ImpactNormal.Dot(Vertical) < .8) { return false; }
		Side = Ground.ImpactPoint;
		return true;
	}
};

bool ASpaceNpc::OnFlightDeck() const { return (DayTrip && DayTrip->Trip.OnDeck()) || (Daily && Daily->Riding()); }
bool ASpaceNpc::WaitingByRamp() const { return DayTrip && DayTrip->Trip.Leg == SpaceDayTrip::ELeg::Waiting; }
bool ASpaceNpc::WalkingHome() const { return DayTrip && DayTrip->Trip.Leg == SpaceDayTrip::ELeg::Home; }
bool ASpaceNpc::InOtherSeat() const { return DayTrip && DayTrip->Trip.Leg == SpaceDayTrip::ELeg::InSeat; }
float ASpaceNpc::RampGreeting() const { return WaitingByRamp() ? static_cast<float>(DayTrip->Trip.WaveTime) : 0.f; }

bool ASpaceNpc::DayTripReady(const bool bInPerson) const
{
	return Site && PersonId >= 0 && (bInPerson || !bInDialogue) && !DayTrip && !bHasSmartClaim && !bStreetcarDriver
		&& CanConverse() && (FreeForWalk() || (ComingOver() && WaitingForVisitor() && CanLeavePost()));
}

FString ASpaceNpc::TripStatus() const
{
	using namespace SpaceDayTrip;
	if (!DayTrip) { return {}; }
	switch (DayTrip->Trip.Leg)
	{
	case ELeg::ToPad: return TEXT("WALKING TO PAD");
	case ELeg::Waiting: return TEXT("AT RAMP");
	case ELeg::Boarding: case ELeg::Sitting: return TEXT("BOARDING");
	case ELeg::InSeat: return TEXT("WINDOW SEAT");
	case ELeg::Rising: case ELeg::Alighting: return TEXT("LEAVING SHIP");
	case ELeg::Home: return TEXT("WALKING HOME");
	}
	return {};
}

bool ASpaceNpc::TakeFlightWith(ASpaceShip& Craft, ASpaceCharacter& Guest, const bool bInPerson)
{
	if (!DayTripReady(bInPerson) || !Craft.IsLanded() || !Craft.IsRampOpen() || Guest.IsDown() ||
		Guest.IsRiding() || !Site->Folk().Contains(this) || GetActorUpVector().Dot(Craft.GetActorUpVector()) < .995) { return false; }
	auto Flight = MakeShared<FSpacePassenger>();
	TArray<FVector> Deck;
	if (!Craft.NavigatorRouteCm(Deck) || !Flight->FindSide(*this,Craft,Flight->WaveCm)) { return false; }
	Flight->Path = Site->Directions(FloorAt,Flight->WaveCm,&Guest,this);
	if (Flight->Path.IsEmpty()) { return false; }
	Flight->ClearRamp(*this,Craft,&Guest);
	if (!Craft.ReserveNavigator(PersonId, Called, true)) { return false; }
	Flight->Craft = &Craft;
	Flight->Host = &Guest;
	Flight->PawnResponse = Capsule->GetCollisionResponseToChannel(ECC_Pawn);
	Flight->HomeCm = StartFromVisit();
	Flight->RecordStep(FloorAt);
	DayTrip = MoveTemp(Flight);
	NearCm = FVector::Dist(Guest.GetActorLocation(),GetActorLocation());
	SetActorTickInterval(0.f);
	SetActorTickEnabled(true);
	AddTickPrerequisiteActor(&Craft);
	UE_LOG(LogTemp,Display,TEXT("[window-seat] %d accepted, %d turns, %.2f m to pad"),PersonId,DayTrip->Path.Num(),
		FVector::Dist(FloorAt,DayTrip->WaveCm)*.01);
	return true;
}

void ASpaceNpc::ComeAboard()
{
	if (DayTrip && DayTrip->Trip.Leg <= SpaceDayTrip::ELeg::Waiting) { DayTrip->Trip.Agreed = true; }
}

void ASpaceNpc::BackToWork()
{
	if (DayTrip && DayTrip->Trip.CanRecall()) { DayTrip->Trip.Leave = true; }
}

void ASpaceNpc::FinishDayTrip()
{
	if (!DayTrip) { return; }
	if (ASpaceShip* Craft = DayTrip->Craft.Get())
	{
		if (Craft->NavigatorPerson() == PersonId) { Craft->ForceReleaseNavigator(PersonId); }
		RemoveTickPrerequisiteActor(Craft);
	}
	if (Capsule && !IsDead()) { Capsule->SetCollisionResponseToChannel(ECC_Pawn,DayTrip->PawnResponse); }
	if (auto* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
	{
		Pose->PilotChair = {};
		Pose->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
	}
	SetNearFaceSlotIndex(INDEX_NONE);
	Sitting = 0.;
	if (!bInDialogue) { EndDialogue(); }
	if (IsValid(Site))
	{
		Up = Site->GetActorUpVector();
		if (!IsDead() && FVector::DistSquared(DayTrip->HomeCm,FloorAt)>62.*62.)
		{
			Way.Reset();
			if (UsedSpot >= 0) { Site->LeaveSpot(UsedSpot,this); UsedSpot = INDEX_NONE; }
			Errand = EErrand::None;
			bThere = false;
		}
		if (Site->IsHidden())
		{
			SetActorHiddenInGame(true);
			SetActorEnableCollision(false);
			SetActorTickEnabled(false);
		}
	}
	UE_LOG(LogTemp,Display,TEXT("[window-seat] %d released at %.2f m from original walk"),PersonId,
		FVector::Dist(FloorAt,DayTrip->HomeCm)*.01);
	DayTrip.Reset();
}


bool ASpaceNpc::TickDayTrip(const double Dt)
{
	using namespace SpaceDayTrip;
	auto& P = *DayTrip;
	auto& T = P.Trip;
	auto* Craft = P.Craft.Get();
	auto* Guest = P.Host.Get();
	auto* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!IsValid(Site) || !Game || !Guest || !Craft || Craft->IsWrecked() || Game->PlayerShip()!=Craft ||
		(!WalkingHome() && Craft->NavigatorPerson()!=PersonId)) { return false; }

	const auto Previous = T.Leg;
	NearCm = FVector::Distance(Guest->GetActorLocation(),GetActorLocation());
	if (!WalkingHome() && (Guest->IsDown() || Guest->IsRiding() || (!T.OnDeck() && NearCm > 22600.))) { T.Leave = true; }
	if (!T.OnDeck() && (!CanConverse() || Mood != EMood::Calm || bDismissed)) { return false; }

	const double Delta = FMath::Clamp(Dt,.0001,.09);
	Up = T.OnDeck() ? Craft->GetActorUpVector() : Site->GetActorUpVector();
	UpdateRemotePose(Guest->GetActorLocation());
	if ((!HasAppearance() || HasDistantBody()) && ReadyForCloseup(true))
	{
		if (HasAppearance()) { ReleaseAppearance(true); }
		BuildAppearance(false);
	}
	if (HasAppearance()) { SetAppearanceDetail(NearCm); }
	SetNearFaceSlotIndex(0);

	FTransform Chair;
	bool bChair = Craft->NavigatorRoot(PersonId,Chair);
	const bool bDocked = Craft->IsLanded();
	const bool bAccess = bDocked && Craft->IsRampOpen() && Craft->IsRampGoingOpen() && !Craft->AreDoorsLocked();
	const bool bHere = bDocked && Game->DockedPlace() == Home;
	const bool bPilot = Craft->HasPilot() || (Guest->IsAboard() && Guest->ShipOf() == Craft);
	// Menus stop the pedestrian, but the chair must follow its mount on
	// every frame, even when the hull is rolling behind the conversation.
	const bool bBusy = bInDialogue || ASpaceGameMode::IsMenuOpen(this);
	auto& Steps = P.Path;
	const auto Offset = [this,&Steps,&T]()
	{
		if (Steps.IsEmpty()) { return FVector::ZeroVector; }
		const FVector D = Steps[0]-FloorAt;
		return T.OnDeck() ? D : FVector::VectorPlaneProject(D,Up);
	};
	const auto Rejoin = [this,&P,&T,Guest,Craft]()
	{
		P.bRetracing = false;
		P.Path = Site->Directions(FloorAt,T.Leg == ELeg::Home ? P.HomeCm : P.WaveCm,Guest,this);
		if (T.Leg==ELeg::ToPad) { P.ClearRamp(*this,*Craft,Guest); }
		P.Stall = 0.;
		P.Best = 1.e9;
		return !P.Path.IsEmpty();
	};
	const auto HeadHome = [this,Game,Craft,&P,&T,&Rejoin]() -> bool
	{
		if (!Craft->ReleaseNavigator(PersonId)) { return false; }
		if (T.RoundTrip()) { Game->ReturnedFromFlight(*this, T.HighestM); }
		Capsule->SetCollisionResponseToChannel(ECC_Pawn,P.PawnResponse);
		T.Enter(ELeg::Home);
		P.FreshPath();
		if (P.RetraceGround(FloorAt))
		{
			UE_LOG(LogTemp,Display,TEXT("[window-seat] %d returns along %d supported steps"),PersonId,P.Path.Num());
			return true;
		}
		return Rejoin();
	};
	// Stop at each turn before discarding a waypoint, especially at
	// the articulated ramp hinge. Retain the actual outbound footsteps
	// in case the player cancels during the walk up the aisle.
	while (Steps.Num()>1 && Offset().Size() < (T.OnDeck() ? 2.2 : P.bRetracing ? 4. : 21.))
	{
		if (T.Leg == ELeg::Boarding) { P.DeckTrail.Add(Steps[0]); }
		Steps.RemoveAt(0);
		P.Best = 1.e9;
		P.Stall = 0.;
	}
	if (!T.OnDeck() && T.Leg != ELeg::Waiting && P.Stall > 1.6)
	{
		UE_LOG(LogTemp,Display,TEXT("[window-seat] %d reroute %d retracing=%d gap=%.1fcm home=%.2fm at %.2f/%.2f/%.2f"),PersonId,P.Repairs+1,P.bRetracing ? 1 : 0,
			Offset().Size(),FVector::Dist(P.HomeCm,FloorAt)*.01,Craft->ToShipM(FloorAt).X,Craft->ToShipM(FloorAt).Y,Craft->ToShipM(FloorAt).Z);
		if (++P.Repairs > 2 || !Rejoin())
		{
			if (WalkingHome() || !HeadHome()) { return false; }
		}
	}
	const double Gap = Offset().Size();
	if (WalkingHome() && (Steps.IsEmpty() || (Steps.Num()==1 && Gap < 18.))) { return false; }
	FWindow View;
	View.Landed = bDocked;
	View.HomePad = bHere;
	View.Ramp = bAccess;
	View.AltitudeM = bDocked ? 0. : Craft->AltitudeM();
	View.PilotInside = bPilot;
	View.Seated = Craft->NavigatorSeated(PersonId);
	View.Standing = !bChair && Craft->NavigatorReady(PersonId);
	View.Distance = Gap;
	View.Last = Steps.Num() <= 1;
	View.Speaking = bBusy || ReplyElapsed < ReplyLength;
	const bool bWalkingDeck = T.Leg == ELeg::Boarding || T.Leg == ELeg::Alighting;
	const FVector BodyAt = Craft->ToShipM(FloorAt);
	if (bWalkingDeck)
	{
		bool bHold = false;
		if (T.Leg == ELeg::Boarding && BodyAt.X > .42)
		{
			// Stowing the vacant pilot seat takes its use target out of
			// reach. Let a host ahead of us in the aisle sit down first.
			const FVector PilotAt = Craft->ToShipM(Guest->GetActorLocation());
			const bool bHostLeads = !Craft->HasPilot() && Guest->IsAboard() && Guest->ShipOf() == Craft
				&& PilotAt.X > BodyAt.X && FMath::Abs(PilotAt.Y) < .58;
			if (!bHostLeads) { Craft->ApproachNavigator(PersonId); }
			bHold = BodyAt.X > 4.59 && !Craft->NavigatorReady(PersonId);
		}
		// Yield to the player in the aisle. Do not resolve a conflict by
		// stepping sideways through the hull or jumping to the seat.
		const FVector ToPilot = Guest->GetActorLocation() - (FloorAt + Up*90.);
		const bool bObstructed = !Craft->HasPilot() && FMath::Abs(ToPilot.Dot(Up)) < 136.
			&& FVector::VectorPlaneProject(ToPilot,Up).Size() < 88.
			&& ToPilot.Dot(Offset().GetSafeNormal()) > 8.;
		View.Blocked = bHold || !bAccess || bObstructed;
		View.InAisle = BodyAt.X > 3.9;
	}
	if (bBusy) { T.WaveTime = FMath::Max(0.,T.WaveTime-Dt); }
	const EBeat Action = bBusy && !T.OnDeck() ? EBeat::None : T.Tick(View,bBusy ? 0. : Dt);
	const uint32 Variant = SpeakerSeed()%3u;
	const TCHAR* Words = nullptr;
	switch (Action)
	{
	case EBeat::Hello: Words = Lines::Waiting; break;
	case EBeat::ClearPath: Words = Lines::Reminder; break;
	case EBeat::GiveWay: Words = Lines::Passing; break;
	case EBeat::Ready: Words = Lines::Fastened; break;
	case EBeat::Airborne: Words = Lines::First[Variant]; break;
	case EBeat::HighUp: Words = Lines::High[Variant]; break;
	case EBeat::Stars: Words = Lines::Space[Variant]; break;
	case EBeat::OtherPort: Words = Lines::Stopover; break;
	case EBeat::Return: Words = Lines::Thanks; break;
	case EBeat::ComeIn:
		if (!Craft->NavigatorRouteCm(Steps)) { T.Enter(ELeg::Waiting); break; }
		P.FreshPath();
		P.DeckTrail.Reset();
		Capsule->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
		break;
	case EBeat::TurnBack:
		if (Previous == ELeg::Boarding)
		{
			P.Retrace(P.DeckTrail,P.WaveCm);
			T.Enter(ELeg::Alighting);
		}
		else if (!HeadHome()) { return false; }
		break;
	case EBeat::Goodbye:
	{
		FVector HomeSide;
		if (Craft->NavigatorRouteCm(P.ReturnDeck) && P.FindSide(*this,*Craft,HomeSide) &&
			Craft->StandNavigator(PersonId))
		{
			P.WaveCm = HomeSide;
			T.Enter(ELeg::Rising);
		}
		break;
	}
	default: break;
	}
	if (Previous == ELeg::Rising && T.Leg == ELeg::Alighting)
	{
		P.Retrace(P.ReturnDeck,P.WaveCm);
	}
	if (T.Leg == ELeg::Alighting && Previous == T.Leg && View.Last && Gap<4.)
	{
		if (!HeadHome()) { return false; }
	}
	if (T.Leg == ELeg::Boarding && Previous == T.Leg && View.Last && Gap<4. && !View.Blocked && !bBusy &&
		Craft->BoardNavigator(PersonId))
	{
		T.Enter(ELeg::Sitting);
		Steps.Reset();
		bChair = Craft->NavigatorRoot(PersonId,Chair);
	}
	if (!Words && T.Leg==ELeg::InSeat && !View.Speaking && T.LastWord>3.6)
	{
		Words = Game->FlightCameraRemark(*this);
		if (Words) { T.LastWord=0.; }
	}
	if (Words && (NearCm < 1820. || T.OnDeck()))
	{
		ReplyMood = ESpaceConversationMood::Cheerful;
		ReplyGesture = WaitingByRamp() ? ESpaceConversationGesture::ExplainHands : ESpaceConversationGesture::NodAgree;
		Guest->Hear(Called,Words);
		PrepareSpeech(Words,true);
	}
	if (Previous != T.Leg)
	{
		UE_LOG(LogTemp,Display,TEXT("[window-seat] %d %s turns=%d near=%.1fm x=%.3f y=%.3f z=%.3f"),
			PersonId,*TripStatus(),Steps.Num(),NearCm*.01,BodyAt.X,BodyAt.Y,BodyAt.Z);
	}
	double Speed = 0.;
	MoveDir = FVector::ZeroVector;
	if (bChair)
	{
		FloorAt = Chair.GetLocation();
		Facing = Chair.GetRotation().GetForwardVector();
	}
	else if (!bBusy && !View.Blocked && !Steps.IsEmpty() && T.Speed > .1 && T.Leg == Previous)
	{
		const FVector Before = FloorAt;
		const FVector Direction = Offset();
		const double Desired = FMath::Min(T.Speed,Direction.Size()/Delta);
		if (bWalkingDeck)
		{
			FloorAt += Direction.GetSafeNormal()*Desired*Delta;
			MoveDir = FVector::VectorPlaneProject(Direction,Up).GetSafeNormal();
		}
		else
		{
			if (Gap < P.Best-5.) { P.Stall = 0.; P.Best = Gap; }
			else { P.Stall += Delta; }
			// Never place the walker at a recorded point. Let the same
			// collision sweep and four floor probes approve each stride.
			Advance(Direction,Desired,Delta,P.bRetracing);
			if (T.Leg == ELeg::ToPad) { P.RecordStep(FloorAt); }
		}
		Speed = FMath::Min(T.Speed,FVector::VectorPlaneProject(FloorAt-Before,Up).Size()/Delta);
	}

	const bool bLookAtPilot = (WaitingByRamp() || bInDialogue || (T.Yielding && !bChair)) && NearCm < 1840.;
	const FVector Look = bLookAtPilot ? Guest->GetActorLocation()-FloorAt :
		Speed > 1. ? MoveDir : WaitingByRamp() ? -Craft->GetActorForwardVector() : Facing;
	Sitting = 0.;
	Present(Dt,Speed,MoveDir,Look,false);
	if (USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
	{
		const float ViewerCm = Pose->Bridge.ViewerDistanceCm;
		if (bChair && Craft->PoseNavigator(PersonId,*Pose))
		{
			Pose->PilotChair.bPassenger = UsePassengerPose();
			if (Pose->PilotChair.bPassenger)
			{
				Pose->Bridge.bStandingAtRest = false;
				Pose->Bridge.ViewerDistanceCm = ViewerCm;
			}
			P.bAtSeat = true;
			Sitting = Pose->PilotChair.Sitting;
			Pose->Bridge.SpeechCue.HandStrength = 0.f;
			if (bInDialogue || (ReplyElapsed < ReplyLength && NearCm < 235. && ReplyElapsed < 1.4f))
			{
				// NativeUpdate copies the ergonomic target back over Bridge.
				// Look away from a sign-off only once the hand has cleared.
				auto Ergonomics=Pose->GetShipErgonomicPose();
				const auto* Desk=Craft->NavigatorEquipment();
				const double Focus = Desk ? Desk->Duty().Focus : double(Ergonomics.RightMfdReachAlpha);
				const double Attend = 1. - FMath::SmoothStep(.009,.135,Focus);
				Ergonomics.HeadLookTarget=FMath::Lerp(Ergonomics.HeadLookTarget,Guest->InteractionHeadCm(),Attend);
				Pose->SetShipErgonomicPose(Ergonomics);
				Pose->Bridge.LookAtWorldCm = Ergonomics.HeadLookTarget;
			}
		}
		else if (P.bAtSeat)
		{
			P.bAtSeat = false;
			Pose->PilotChair = {};
			Pose->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
		}
		if (OnFlightDeck() && UsePassengerPose() && !bRemotePosePaused) { PublishFacePose(Pose); }
	}
	return true;
}
