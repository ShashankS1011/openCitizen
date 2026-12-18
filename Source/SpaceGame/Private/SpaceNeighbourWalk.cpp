#include "SpaceSite.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceVoice.h"
#include "SpaceWalkPace.h"
#include "SpaceWalkPhrases.h"
#include "SpaceCallPhrases.h"
#include "SpaceVisitPace.h"
#include "GameFramework/CharacterMovementComponent.h"

// Neither end of a walk keeps a streamed district alive. A guide owns a
// separate path and retraces the actual turns before resuming the old one.
struct FSpaceNeighbourWalk
{
	TWeakObjectPtr<ASpaceNpc> Contact;
	TWeakObjectPtr<ASpaceCharacter> Visitor;
	TArray<FVector> Steps;
	TArray<FVector> Trail;
	FVector LastKnown;
	FVector Start;
	SpaceWalk::FPace Pace;
	SpaceVisit::FVisit Visit;
	bool bOnCall = false;
	double Best = 1.e9;
	double Stalled = 0.;
	double Recheck = 0.;
	double LookAgain = 0.;
	bool bSight = true;
	bool bLeaving = false;
	int32 Repairs = 0;

	// The caller may be standing with their back to a shop, or on the
	// edge of a ramp. Look for an open patch of floor in view of them.
	bool ToCaller(const ASpaceNpc& Local)
	{
		const ASpaceCharacter* Guest = Visitor.Get();
		const ASpaceSite* Here = Local.BelongsTo();
		if (!Guest || !Here || !Guest->GetCapsuleComponent()) { return false; }
		const UWorld* World = Here->GetWorld();
		const FVector Up = Here->GetActorUpVector();
		const FVector Feet = Guest->GetActorLocation() - Up*Guest->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector Forward = FVector::VectorPlaneProject(Guest->GetActorForwardVector(), Up).GetSafeNormal();
		const FVector Side = Up.Cross(Forward);
		const FVector From = Local.FloorPoint();
		const double Sign = Side.Dot(From - Feet) > 0. ? 1. : -1.;
		FCollisionQueryParams Check(TEXT("MeetingSpace"), true, &Local);
		Check.AddIgnoredActor(Guest);
		TArray<FVector,TInlineAllocator<6>> Open;
		for (const double Angle : {0., Sign*56., -Sign*56., Sign*104., -Sign*104., 180.})
		{
			const FVector Target = Feet + Forward.RotateAngleAxis(Angle, Up)*162.;
			FHitResult Ground;
			if (!World->LineTraceSingleByChannel(Ground, Target + Up*50., Target - Up*52., ECC_Pawn, Check)
				|| Ground.ImpactNormal.Dot(Up) < .78) { continue; }
			const FVector Point = Ground.ImpactPoint;
			if (World->OverlapBlockingTestByChannel(Point+Up*99., Here->GetActorQuat(), ECC_Pawn,
				FCollisionShape::MakeCapsule(35.f, 89.f), Check) ||
				World->LineTraceTestByChannel(Point+Up*155., Guest->InteractionHeadCm(), ECC_Visibility, Check)) { continue; }
			Open.Add(Point);
			Steps = Here->Directions(From, Point, Guest, &Local, false);
			if (!Steps.IsEmpty()) { break; }
		}
		if (Open.IsEmpty()) { return false; }
		if (Steps.IsEmpty()) { Steps = Here->Directions(From, Open[0], Guest, &Local); }
		if (Steps.IsEmpty()) { return false; }
		LastKnown = Steps.Last();
		return true;
	}

	bool Route(const ASpaceNpc& Local)
	{
		const ASpaceNpc* Other = Contact.Get();
		const ASpaceCharacter* Guest = Visitor.Get();
		const ASpaceSite* Here = Local.BelongsTo();
		FVector Public;
		if (!Other || !Here || !Guest || !Other->FindTalkApproach(Guest, Public)) { return false; }
		LastKnown = Other->FloorPoint();
		const FVector Up = Here->GetActorUpVector();
		const FVector From = Local.FloorPoint();
		const FVector Back = FVector::VectorPlaneProject(Public - LastKnown, Up).GetSafeNormal();
		const FVector Side = Up.Cross(Back);
		const double Sign = Side.Dot(From - Public) > 0. ? 1. : -1.;
		const UWorld* World = Here->GetWorld();
		FCollisionQueryParams Check(TEXT("IntroductionSpace"), true, Other);
		Check.AddIgnoredActor(&Local);
		Check.AddIgnoredActor(Guest);
		// Leave the centre of the shop window and a full capsule free
		// for the visitor. A corner behind a wall is not a meeting place.
		TArray<FVector, TInlineAllocator<5>> Candidates;
		for (const double Offset : {Sign*142., -Sign*142., Sign*98., -Sign*98., 0.})
		{
			const FVector Point = Public + Side*Offset + Back*(Offset == 0. ? 142. : 48.);
			FHitResult Surface;
			if (!World->LineTraceSingleByChannel(Surface, Point+Up*42., Point-Up*42., ECC_Pawn, Check)
				|| Surface.ImpactNormal.Dot(Up) < .75) { continue; }
			const FVector Meet = Surface.ImpactPoint;
			if (World->OverlapBlockingTestByChannel(Meet+Up*99., Here->GetActorQuat(), ECC_Pawn,
				FCollisionShape::MakeCapsule(34.f, 88.f), Check)) { continue; }
			if (World->LineTraceTestByChannel(Meet+Up*155., Other->TalkPoint(), ECC_Visibility, Check)) { continue; }
			Candidates.Add(Meet);
			Steps = Here->Directions(From, Meet, Guest, Other, false);
			if (!Steps.IsEmpty()) { break; }
		}
		if (Candidates.IsEmpty()) { return false; }
		// Try every open position against the street graph first. A local
		// search can use hundreds of floor sweeps, so run just one when
		// all five alternatives need help getting through the same door.
		if (Steps.IsEmpty())
		{
			Steps = Here->Directions(From,Candidates[0],Guest,Other);
			if (Steps.IsEmpty()) { return false; }
		}
		Recheck = 1.4;
		Stalled = 0.;
		Best = 1.e9;
		return true;
	}

	void Home()
	{
		Pace.Phase = SpaceWalk::EPhase::Home;
		Pace.Speed = 0.;
		Steps.Reset(Trail.Num());
		for (int32 I = Trail.Num() - 1; I >= 0; --I) { Steps.Add(Trail[I]); }
		Stalled = 0.;
		Repairs = 0;
		Best = 1.e9;
	}
};

bool ASpaceNpc::FreeForWalk() const
{
	if (OnNeighbourWalk() || OnDayTrip() || !CanLeavePost() || !CanConverse() || bCrew || bFighter || Berth || bDismissed ||
		Mood != EMood::Calm || CounterMotion.Active || bHasSmartClaim || Sitting >= .05 ||
		Errand == EErrand::Leave || Errand == EErrand::Chat || ChatWith.IsValid() || InStreetTalk()) { return false; }
	return RawRole == TEXT("traveller") || RawRole == TEXT("citizen") || RawRole == TEXT("meridian_citizen_a")
		|| RawRole == TEXT("patron") || RawRole == TEXT("worker") || RawRole == TEXT("pilot") ||
		RawRole == TEXT("colonist") || RawRole == TEXT("scrapper");
}

bool ASpaceNpc::CanShowWay(const ASpaceNpc* Contact) const
{
	if (!FreeForWalk() || !Contact || Contact == this || !Contact->CanConverse() || Contact->BelongsTo() != Site ||
		Contact->OnNeighbourWalk() || Contact->IsStreetcarDriver() || Contact->IsOutWithPlayer()) { return false; }
	const double Range = FVector::DistSquared(FloorAt, Contact->FloorPoint());
	return Range >= 750.*750. && Range <= 12000.*12000.;
}

bool ASpaceNpc::ComeOver(ASpaceCharacter* Visitor)
{
	if (!IsValid(Visitor) || !Visitor->GetCharacterMovement() || !Visitor->GetCharacterMovement()->IsMovingOnGround()
		|| Visitor->IsAboard() || Visitor->IsDown() || Visitor->IsRiding() || !FreeForWalk() || bInDialogue) { return false; }
	const double Gap = FVector::DistSquared(GetActorLocation(), Visitor->GetActorLocation());
	if (Gap < 350.*350. || Gap > 5500.*5500.) { return false; }
	auto Plan = MakeShared<FSpaceNeighbourWalk>();
	Plan->Visitor = Visitor;
	Plan->Start = FloorAt;
	Plan->Trail.Add(FloorAt);
	Plan->bOnCall = true;
	if (!Plan->ToCaller(*this)) { return false; }
	NeighbourWalk = MoveTemp(Plan);
	return true;
}

FVector ASpaceNpc::StartFromVisit()
{
	const FVector ReturnAt = NeighbourWalk ? NeighbourWalk->Start : FloorAt;
	NeighbourWalk.Reset();
	return ReturnAt;
}

bool ASpaceNpc::ComingOver() const
{
	return Leading() && NeighbourWalk->bOnCall;
}

TSharedPtr<FSpaceNeighbourWalk> ASpaceNpc::PlanWalk(ASpaceNpc* Contact, ASpaceCharacter* Visitor) const
{
	if (!CanShowWay(Contact) || !Visitor || !bInDialogue || Visitor->IsDown()) { return {}; }
	auto Plan = MakeShared<FSpaceNeighbourWalk>();
	Plan->Contact = Contact;
	Plan->Visitor = Visitor;
	Plan->Start = FloorAt;
	Plan->Trail.Add(FloorAt);
	if (!Plan->Route(*this)) { return {}; }
	return Plan;
}

bool ASpaceNpc::ShowWay(ASpaceNpc* Contact, ASpaceCharacter* Visitor, TSharedPtr<FSpaceNeighbourWalk> Plan)
{
	if (!Plan || !CanShowWay(Contact) || !Visitor || !bInDialogue || Visitor->IsDown() ||
		Plan->Visitor.Get()!=Visitor || Plan->Contact.Get()!=Contact ||
		FVector::DistSquared(GetActorLocation(), Visitor->GetActorLocation()) > 520.*520.) { return false; }
	if (FVector::DistSquared(Contact->FloorPoint(),Plan->LastKnown) > 118.*118. ||
		FVector::DistSquared(FloorAt,Plan->Start) > 30.*30.)
	{
		Plan = PlanWalk(Contact,Visitor);
		if (!Plan) { return false; }
	}
	NeighbourWalk = MoveTemp(Plan);
	return true;
}

bool ASpaceNpc::Leading() const
{
	return NeighbourWalk && NeighbourWalk->Pace.Phase != SpaceWalk::EPhase::Home;
}

bool ASpaceNpc::WaitingForVisitor() const
{
	return NeighbourWalk && NeighbourWalk->Pace.Phase == SpaceWalk::EPhase::Waiting;
}

ASpaceNpc* ASpaceNpc::Introducing() const
{
	return NeighbourWalk && NeighbourWalk->Pace.Phase == SpaceWalk::EPhase::AtDoor ? NeighbourWalk->Contact.Get() : nullptr;
}

void ASpaceNpc::StopShowingWay()
{
	if (!Leading()) { return; }
	if (!bInDialogue) { EndDialogue(); }
	NeighbourWalk->Home();
}

FVector ASpaceNpc::GuideAttention(const ASpaceCharacter& Visitor) const
{
	if (const auto* Friend = Introducing(); Friend && NeighbourWalk->Pace.Elapsed < 1.5) { return Friend->TalkPoint(); }
	if (WaitingForVisitor() || NeighbourWalk->Pace.Speed < 12.) { return Visitor.InteractionHeadCm(); }
	const auto UpAxis = GetActorUpVector();
	const auto Eye = TalkPoint() + UpAxis*5.;
	// Look into turns. Keep the spine in the walking direction and avoid
	// tracking a visitor through a full half turn behind a moving head.
	const FVector Next = NeighbourWalk->Steps.IsEmpty() ? Facing :
		FVector::VectorPlaneProject(NeighbourWalk->Steps[0] - FloorAt, UpAxis).GetSafeNormal();
	return Eye + (Next*.64 + Facing*.36)*316. - UpAxis*18.;
}

bool ASpaceNpc::TickNeighbourWalk(const double Dt)
{
	using namespace SpaceWalk;
	auto& Walk = *NeighbourWalk;
	auto& Rhythm = Walk.Pace;
	auto* Guest = Walk.Visitor.Get();
	const auto* Friend = Walk.Contact.Get();
	auto Release = [this]()
	{
		// Danger, a changed duty or a blocked way home can pre-empt a
		// return. Never resume an old waypoint on the far side of a wall.
		if (Leading()) { EndDialogue(); }
		if (FVector::DistSquared(FloorAt, NeighbourWalk->Start) > 62.*62.)
		{
			if (Mood == EMood::Calm && Site)
			{
				Way.Reset();
				if (!bHasSmartClaim)
				{
					if (UsedSpot >= 0) { Site->LeaveSpot(UsedSpot, this); UsedSpot = -1; }
					Errand = EErrand::None;
					bThere = false;
				}
			}
		}
		NeighbourWalk.Reset();
		return false;
	};
	if (!Site || bHasSmartClaim || Mood != EMood::Calm || !CanConverse() || bCrew || bDismissed) { return Release(); }
	if (Leading() && (!Guest || Guest->IsDown() || Guest->IsRiding() || Guest->IsAboard() || NearCm > (Walk.bOnCall ? 6600. : 2600.)))
	{
		StopShowingWay();
	}
	const double Delta = FMath::Min(Dt, .09);
	Crouch = FMath::FInterpConstantTo(Crouch, 0.0, Dt, 3.0);
	if (Leading() && (Walk.bLeaving || ASpaceGameMode::IsMenuOpen(this)))
	{
		if (Walk.bLeaving && ReplyElapsed >= ReplyLength) { StopShowingWay(); }
		else
		{
			Present(Dt, 0., FVector::ZeroVector, Guest->GetActorLocation() - FloorAt, false);
			return true;
		}
	}
	auto& Steps = Walk.Steps;
	if (ComingOver())
	{
		if (Walk.Stalled > 1.55)
		{
			if (++Walk.Repairs <= 2)
			{
				Steps = Site->Directions(FloorAt, Walk.LastKnown, Guest, this);
				Walk.Best = 1.e9;
				Walk.Stalled = 0.;
			}
			else { Steps.Reset(); }
			if (Steps.IsEmpty()) { Walk.Home(); }
		}
		if (Leading())
		{
			const double Remaining = Steps.Num() > 1 ? 1000. : Steps.IsEmpty() ? 0. : FVector::Dist(FloorAt, Steps[0]);
			const bool bInReach = NearCm < 180. && ClearToSpeak(*Guest,Guest->InteractionHeadCm());
			const auto Cue = Walk.Visit.Step(Dt, NearCm, Remaining, bInReach);
			Rhythm.Speed = Walk.Visit.Speed;
			Rhythm.Phase = Walk.Visit.bHere ? EPhase::Waiting : EPhase::TakingLead;
			if (Cue == SpaceVisit::ECue::Leave) { StopShowingWay(); }
			else if (Cue == SpaceVisit::ECue::Here && NearCm < 650. && ClearToSpeak(*Guest,Guest->InteractionHeadCm()))
			{
				ReplyMood = ESpaceConversationMood::Cheerful;
				ReplyGesture = ESpaceConversationGesture::NodAgree;
				// Face-to-face arrivals can greet the caller directly. At
				// a distance, call out where we will wait for them instead.
				const TCHAR* Words = NearCm < 235. ? SpaceCalls::Arrived[SpeakerSeed()%2u] : SpaceCalls::Waiting;
				Guest->Hear(Called, Words);
				PrepareSpeech(Words,true);
			}
		}
	}
	else if (Leading())
	{
		const bool bPresent = Friend && Friend->CanConverse() && Friend->BelongsTo() == Site;
		bool bReady = bPresent;
		Walk.LookAgain -= Dt;
		if (Walk.LookAgain <= 0.)
		{
			Walk.bSight = Sees(Guest, 2700., true);
			Walk.LookAgain = .18;
		}
		Walk.Recheck -= Dt;
		if (bReady && Rhythm.Phase != EPhase::AtDoor &&
			(Walk.Stalled > 1.55 || (Walk.Recheck <= 0. && FVector::DistSquared(Friend->FloorPoint(), Walk.LastKnown) > 166.*166.)))
		{
			if (Walk.Stalled > 1.55) { ++Walk.Repairs; }
			bReady = Walk.Repairs <= 2 && Walk.Route(*this);
		}
		const double Remaining = Steps.Num() > 1 ? 1000. : Steps.IsEmpty() ? 0. : FVector::Dist(FloorAt, Steps[0]);
		const ECue Cue = Rhythm.Step(Dt, NearCm, Remaining, Walk.bSight, bReady, ReplyLength - ReplyElapsed);
		const uint32 Variant = (AppearanceSeed + static_cast<uint32>(PersonId)) % 3u;
		const TCHAR* Words = nullptr;
		switch (Cue)
		{
		case ECue::Depart: Words = ComeAlong[Variant]; break;
		case ECue::Call: Words = CallBack[Variant]; break;
		case ECue::CatchUp: Words = CatchUp[Variant]; break;
		case ECue::Introduce: Words = AtDoor[Variant]; break;
		case ECue::GiveUp:
			Walk.bLeaving = true;
			Rhythm.Phase = EPhase::Waiting;
			Words = bPresent ? Goodbye : Gone;
			break;
		case ECue::Finish:
			EndDialogue();
			Walk.Home();
			break;
		default: break;
		}
		if (Words)
		{
			ReplyMood = Walk.bLeaving ? ESpaceConversationMood::Neutral : ESpaceConversationMood::Cheerful;
			ReplyGesture = Cue == ECue::CatchUp ? ESpaceConversationGesture::NodAgree : ESpaceConversationGesture::ExplainHands;
			Guest->Hear(Called, Words);
			PrepareSpeech(Words, true);
		}
	}
	const bool bOut = Leading();
	// Use the same swept pedestrian steps as a normal errand, with a
	// short turn tolerance and no distance-based relocation of the actor.
	while (!Steps.IsEmpty() && FVector::DistSquared(Steps[0], FloorAt) < 29.*29.)
	{
		if (bOut && FVector::DistSquared(Walk.Trail.Last(), FloorAt) > 40.*40.) { Walk.Trail.Add(FloorAt); }
		Steps.RemoveAt(0);
		Walk.Best = 1.e9;
		Walk.Stalled = 0.;
	}
	if (!bOut)
	{
		if (Steps.IsEmpty()) { return Release(); }
		if (Walk.Stalled > 1.65)
		{
			if (++Walk.Repairs > 1) { return Release(); }
			Steps = Site->Directions(FloorAt, Walk.Start, Guest, this);
			if (Steps.IsEmpty()) { return Release(); }
			Walk.Stalled = 0.;
			Walk.Best = 1.e9;
		}
		Rhythm.Speed = FMath::Min(142., Rhythm.Speed + Delta*225.);
	}
	double Speed = 0.;
	MoveDir = FVector::ZeroVector;
	if (!Steps.IsEmpty() && Rhythm.Speed > 1.)
	{
		const FVector ToNext = Steps[0] - FloorAt;
		const double Distance = ToNext.Size();
		if (Distance < Walk.Best - 8.) { Walk.Best = Distance; Walk.Stalled = 0.; }
		else { Walk.Stalled += Dt; }
		const FVector Before = FloorAt;
		if (Advance(ToNext, Rhythm.Speed, Delta))
		{
			Speed = FMath::Min(Rhythm.Speed, FVector::VectorPlaneProject(FloorAt - Before, Up).Size()/FMath::Max(Dt,.001));
		}
	}
	FVector Look = Speed > 1. ? MoveDir : Facing;
	if (bOut && Speed < 12.)
	{
		const auto* Other = Introducing();
		Look = (Other && Rhythm.Elapsed < 1.5 ? Other->GetActorLocation() : Guest->GetActorLocation()) - FloorAt;
	}
	Present(Dt, Speed, MoveDir, Look, false);
	return true;
}
