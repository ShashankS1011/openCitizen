// Conversations take place in the running world. Only information the speaker
// actually has is offered, and only real local residents can receive messages.
#include "SpaceGameMode.h"
#include "SpaceFootHud.h"
#include "SpaceDailyLife.h"
#include "SpaceDayTripLines.h"
#include "SpaceShuttle.h"

#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "SpaceCharacter.h"
#include "SpaceAnimInstance.h"
#include "SpaceOptions.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceLocalStories.h"
#include "SpaceSaffronStories.h"
#include "SpaceTernHouse.h"
#include "SpaceTernStories.h"
#include "SpaceRainHouse.h"
#include "SpaceRainStories.h"
#include "SpaceArcades.h"
#include "SpaceArcadeStories.h"
#include "SpaceStreetLife.h"
#include "SpaceStreetLifeStories.h"
#include "SpaceTernSpeech.h"
#include "SpaceStreetStories.h"
#include "SpaceWalkPhrases.h"
#include "SpaceTalkRows.h"
#include "SpaceHandSpeech.h"
#include "SpaceCallPhrases.h"
#include "SpaceMetaHuman.h"
#include "SpaceVoice.h"
#include "SpacePaint.h"
#include "SpaceSite.h"
#include "SpaceUi.h"
#include "SpaceShip.h"
#include "SpaceWyvernFitter.h"

namespace
{
	bool ResponsiveConversation()
	{
		static const bool Enabled = !FParse::Param(FCommandLine::Get(), TEXT("LegacyDelivery"))
			&& !FParse::Param(FCommandLine::Get(), TEXT("LegacyConversationMotion"));
		return Enabled;
	}

	FString ServiceChoice(const FString& Role)
	{
		if (Role == TEXT("mechanic")) { return TEXT("Let's look at the ship."); }
		if (Role == TEXT("dock_master")) { return TEXT("Show me the job board."); }
		if (Role == TEXT("bartender")) { return TEXT("Anyone looking for a berth?"); }
		return TEXT("Trade goods");
	}

	const SpaceStories::FStory& LocalStory(const ASpaceNpc& Speaker)
	{
		const FString& Role = Speaker.Trade();
		const ASpaceSite* Here = Speaker.BelongsTo();
		if (Here && Here->SiteName() == TEXT("meridian_next_v2"))
		{
			if (Speaker.IsStreetcarDriver()) { return SpaceStories::FirstCar; }
			const FVector Post = Speaker.WorkPost();
			if (const auto* Guest = Here->TernHouse())
			{
				using EPost = FSpaceTernHouse::EPost;
				switch (Guest->Job(*Here,Post))
				{
				case EPost::Clerk: return SpaceStories::TernClerk;
				case EPost::Kitchen: return SpaceStories::TernCook;
				case EPost::Photographer: return SpaceStories::TernPhotographer;
				case EPost::Librarian: return SpaceStories::TernLibrary;
				default: break;
				}
			}
			const auto Near = [&](FVector Point) { return FVector::DistSquared(Post, Here->ToWorld(Point)) < 125.*125.; };
			if (Role == TEXT("bartender"))
			{
				if (Near({161.012,211.18,6.48})) { return SpaceStories::QuayBaker; }
				if (Near({219.425,349.98,59.82})) { return SpaceStories::GlassRoof; }
				if (Near({-350.824,784.412,23.67})) { return SpaceStories::SaffronKitchen; }
			}
			if (Role == TEXT("merchant") && Near({222.854,340.043,4.179})) { return SpaceStories::NightBloom; }
			if (Role == TEXT("trader") && Near({223.159,346.069,11.54})) { return SpaceStories::GraftRoom; }
			if (Role == TEXT("worker") && Near({199.722,337.499,4.52})) { return SpaceStories::SeedLedger; }
			if (Role == TEXT("worker") && Near({12.924,444.61,7.51})) { return SpaceStories::CoastLine; }
			if (Role == TEXT("merchant") && Near({-369.7,730.8,17.64})) { return SpaceStories::LampMarket; }
			if (Role == TEXT("merchant") && Near({-350.158,738.219,23.56})) { return SpaceStories::RedVinyl; }
			if (Role == TEXT("worker") && Near({-739.905,-130.704,10.752})) { return SpaceStories::LostParcels; }
		}
		if (Here && Here->StreetLife())
		{
			switch (Here->StreetLife()->Desk(Speaker,false))
			{
			case StreetVisit::EDesk::Library: return SpaceStories::FolioArchive;
			case StreetVisit::EDesk::Tea: return SpaceStories::TeaExchange;
			case StreetVisit::EDesk::Dispatch: return SpaceStories::CivicMail;
			default: break;
			}
		}
		if (Here && Here->Arcades())
		{
			if (Here->Arcades()->FreightClerk(Speaker,false)) { return SpaceStories::ArcadePost; }
			switch (Here->Arcades()->Clerk(Speaker,false).Shop)
			{
			case 0: return SpaceStories::ArcadeTempo;
			case 1: return SpaceStories::ArcadeSelvedge;
			case 2: return SpaceStories::ArcadeClement;
			case 3: return SpaceStories::ArcadeOrchid;
			case 4: return SpaceStories::ArcadeLucent;
			case 5: return SpaceStories::ArcadeTrundle;
			default: break;
			}
		}
		if (Here && Here->RainHouse())
		{
			switch (Here->RainHouse()->Worker(Speaker,false))
			{
			case Rain::EPost::Clerk: return SpaceStories::RainClerk;
			case Rain::EPost::Weaver: return SpaceStories::RainWeaver;
			case Rain::EPost::Potter: return SpaceStories::RainPotter;
			case Rain::EPost::Server: return SpaceStories::RainServer;
			default: break;
			}
		}
		if (Here && Here->RimShuttle())
		{
			if (Speaker.HomePlace() == FSpaceSystem::Anchorage)
			{
				if (Role == TEXT("scientist")) { return SpaceStories::Assay; }
				if (Role == TEXT("barkeep")) { return SpaceStories::Noodles; }
			}
			else if (Role == TEXT("bartender"))
			{
				const FVector Point = Here->GetActorTransform().InverseTransformPositionNoScale(Speaker.WorkPost()) * .01;
				if (FVector::Dist2D(Point, FVector(-178., 8.79, 0.)) < 6.) { return SpaceStories::Galleria; }
				if (FVector::Dist2D(Point, FVector(-44.56, 57.4, 0.)) < 6.) { return SpaceStories::Sundial; }
			}
		}
		if (Role == TEXT("mechanic") || Role == TEXT("engineer")) { return SpaceStories::Workshop; }
		if (Role == TEXT("dock_master")) { return SpaceStories::Dispatch; }
		if (Role == TEXT("guard") || Role == TEXT("gate_guard")) { return SpaceStories::Watch; }
		if (Role == TEXT("bartender") || Role == TEXT("barkeep")) { return SpaceStories::Bar; }
		if (Role == TEXT("trader") || Role == TEXT("merchant")) { return SpaceStories::Market; }
		if (Role == TEXT("medbay_medic")) { return SpaceStories::Clinic; }
		if (Role == TEXT("pilot")) { return SpaceStories::Pilot; }
		if (Role == TEXT("farmer")) { return SpaceStories::Grower; }
		if (Speaker.HomePlace() == FSpaceSystem::Kharis) { return SpaceStories::Court; }
		if (Speaker.HomePlace() == FSpaceSystem::Meridian) { return SpaceStories::Harbour; }
		const FString Place = Here ? Here->GetSiteTitle() : FString();
		if (Place.Contains(TEXT("PORT")) || Place.Contains(TEXT("ANCHORAGE"))) { return SpaceStories::Station; }
		return SpaceStories::Lodger;
	}

	struct FDispatch
	{
		const TCHAR* Offer;
		const TCHAR* HandOver;
		const TCHAR* Receipt;
	};

	const FDispatch& DispatchFor(const FSpacePerson& Sender)
	{
		static const FDispatch Reports[] = {
			{TEXT("Can you take a corrected manifest over for me? There's a second crate on the way and the count's already signed off."),
			 TEXT("There's a correction to the manifest."),
			 TEXT("Two crates? Good catch. I'll change the count before they seal the hold.")},
			{TEXT("I picked up an extra shift. My relief needs to know before the changeover. Could you pass that on?"),
			 TEXT("I've got word about the shift change."),
			 TEXT("That gives me the evening off. I can make the last shuttle home. Thanks, pilot.")},
			{TEXT("This is a copy of the old flight log. I found it in the archives. Can you take it over to the family for me?"),
			 TEXT("Someone found the flight log you wanted."),
			 TEXT("There's my father's name. Look, right there, third from the top. I was starting to think I'd never see this.")}
		};
		return Reports[Sender.Seed % UE_ARRAY_COUNT(Reports)];
	}
}

const SpaceStories::FStory& SpaceStories::ForResident(const ASpaceNpc& Speaker)
{
	return LocalStory(Speaker);
}

bool ASpaceNpc::CanConverse() const
{
	return !IsDead() && !bAway && !bDowned && !bSurrendered && !bHostile && !IsFighting() && !IsFleeing() && !IsHidden();
}

FVector ASpaceNpc::TalkPoint() const
{
	const FVector Normal = GetActorUpVector();
	const FVector Centre = GetActorLocation();
	if (Body && Body->GetSkeletalMeshAsset() && !bDistantBody)
	{
		static const FName Skull(TEXT("head"));
		if (Body->GetBoneIndex(Skull) >= 0)
		{
			const FVector Head = Body->GetSocketLocation(Skull);
			const double Height = (Head - Centre).Dot(Normal);
			if (!Head.ContainsNaN() && Height > -44. && Height < 124. &&
				FVector::DistSquared(Head,Centre) < 146.*146.)
			{
				// Aim below the nose. Ignore an uninitialised component's
				// root transform while the first animation frame streams in.
				return Head - 3.*Normal;
			}
		}
	}
	return Centre + Normal*(IsSeated() ? 21. : 57.);
}

bool ASpaceNpc::ClearToSpeak(const ASpaceCharacter& Visitor, const FVector& From) const
{
	if (!HasVisibleAppearance()) { return false; }
	FCollisionQueryParams Sight(TEXT("TalkSight"), true, this);
	Sight.AddIgnoredActor(&Visitor);
	return !GetWorld()->LineTraceTestByChannel(From,TalkPoint(),ECC_Visibility,Sight);
}

bool ASpaceNpc::FindTalkApproach(const ASpaceCharacter* Visitor, FVector& OutFloor) const
{
	// A merchant may be facing a till or an advert. The front of the *person*
	// is not always the public side of the stall. Look for a walkable point
	// with enough clearance to stand and see them through the service window.
	const UWorld* World = GetWorld();
	const UCapsuleComponent* VisitorShape = Visitor ? Visitor->GetCapsuleComponent() : nullptr;
	if (!VisitorShape || !World) { return false; }
	const FVector UpAxis = GetActorUpVector();
	const FQuat Orientation = GetActorQuat();
	const FCollisionShape Space = FCollisionShape::MakeCapsule(VisitorShape->GetScaledCapsuleRadius(), VisitorShape->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Check(TEXT("TalkApproach"), true, this);
	Check.AddIgnoredActor(Visitor);
	const FVector To = TalkPoint();
	const FVector Nearby = FVector::VectorPlaneProject(Visitor->GetActorLocation()-FloorAt, UpAxis);
	// Once within a few strides, route to the visitor's side of the
	// person first. Otherwise every turn of a walking resident moves the
	// goal to the opposite side, sometimes back through a shop wall.
	const FVector Primary = Nearby.SizeSquared() < 940.*940. && Nearby.SizeSquared() > 30.*30.
		? Nearby.GetSafeNormal() : GetActorForwardVector();
	for (const double Radius : {165.0, 224.0, 112.0})
	{
		for (const double Yaw : {0.0, -45.0, 45.0, 90.0, -90.0, 135.0, -135.0, 180.0})
		{
			const FVector Sample = FloorAt + Primary.RotateAngleAxis(Yaw, UpAxis) * Radius;
			FHitResult Floor;
			if (!World->LineTraceSingleByChannel(Floor, Sample + UpAxis * 40.0, Sample - UpAxis * 60.0, ECC_Visibility, Check)
				|| FVector::DotProduct(Floor.ImpactNormal, UpAxis) < 0.78) { continue; }
			const FVector StandAt = Floor.ImpactPoint + UpAxis * (VisitorShape->GetScaledCapsuleHalfHeight() + 5.0);
			if (World->OverlapBlockingTestByChannel(StandAt, Orientation, ECC_Pawn, Space, Check)) { continue; }
			const FVector From = Floor.ImpactPoint + UpAxis * 158.0;
			if (World->SweepTestByChannel(From, To, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(14.f), Check)) { continue; }
			OutFloor = Floor.ImpactPoint;
			return true;
		}
	}
	return false;
}

void ASpaceNpc::HearIntroduction()
{
	EndStreetTalk();
	EndDialogue();
	bInDialogue = true;
	ReplyMood = ESpaceConversationMood::Cheerful;
	ReplyGesture = ESpaceConversationGesture::NodAgree;
}

void ASpaceNpc::RespondToPlayer(const FString& Words, const ESpaceConversationMood Tone, const bool bExplain)
{
	EndStreetTalk();
	bInDialogue = true;
	ReplyMood = Tone;
	ReplyGesture = bExplain ? ESpaceConversationGesture::ExplainHands : ESpaceConversationGesture::NodAgree;
	// Only a player turn triggers a reaction. Playback may reuse PrepareSpeech.
	const auto Response = ResponsiveConversation() && !OnDayTrip() && !Leading()
		? SpaceSpeech::FReply::Next(Delivery ? &Delivery->Reply : nullptr, SpeakerSeed(), ReplyElapsed - ReplyLength,
			Tone == ESpaceConversationMood::Cheerful,
			Tone == ESpaceConversationMood::Defensive || Tone == ESpaceConversationMood::Angry)
		: SpaceSpeech::FReply{};
	PrepareSpeech(Words, false);
	if (Delivery) { Delivery->Reply = Response; }
}

bool ASpaceNpc::RepeatReply(const FString& Words)
{
	if (!CanRepeatReply() || Words.IsEmpty()) { return false; }
	// Retain the delivery and gesture, without activating a dialogue choice.
	auto ReplayStyle = Delivery ? Delivery->Reply : SpaceSpeech::FReply{};
	ReplayStyle.Cut = ReplayStyle.Wait = 0.f;
	PrepareSpeech(Words, false);
	if (Delivery) { Delivery->Reply = ReplayStyle; }
	return bVoicedReply;
}

uint32 ASpaceNpc::SpeakerSeed() const
{
	if (LocalVoiceSeed) { return LocalVoiceSeed; }
	return AppearanceSeed ? AppearanceSeed : GetTypeHash(Called);
}

bool ASpaceNpc::UpperVoice() const
{
	return SpaceMetaHuman::UseUpperVoiceSet(RawRole, static_cast<int32>(PortraitSeed));
}

void ASpaceNpc::PrepareSpeech(const FString& Words, const bool bIncidental)
{
	ReplyElapsed = 0.f;
	const uint32 VoiceSeed = SpeakerSeed();
	const auto PrepareDelivery = [this, VoiceSeed, &Words]()
	{
		Delivery = MakeUnique<SpaceSpeech::FTrack>();
		Delivery->Build(SpeechBeats.Num(), ReplyStep, VoiceSeed ^ GetTypeHash(Words),
			[this](const int32 Frame)
			{
				const float Jaw = SpeechBeats[Frame].X;
				return SpeechForm.IsValidIndex(Frame) ? SpeechForm[Frame].Salience(Jaw) : Jaw;
			});
	};
	bVoicedReply = false;
	if (SpaceVoice::Speak(GetRootComponent(), Words, VoiceSeed,
		UpperVoice(), SpeechBeats, SpeechForm, ReplyLength, ReplyVoice, bIncidental))
	{
		bVoicedReply = true;
		ReplyStep = ReplyLength / (SpeechBeats.Num() - 1);
		PrepareDelivery();
		return;
	}
	// Live news may have names and amounts that cannot be prerecorded.
	ReplyStep = .061f;
	// Co-articulate neighbours in the written line. Bilabial closures and
	// punctuation stay closed, and the lips anticipate a following vowel.
	SpeechBeats.Reset();
	SpeechBeats.Add(FVector3f::ZeroVector);
	for (const TCHAR C : Words.ToLower())
	{
		if (C == '.' || C == '?' || C == '!' || C == ',' || C == '-')
		{
			SpeechBeats.Add(FVector3f(0.06f, 0.f, 0.f));
			SpeechBeats.Add(FVector3f::ZeroVector);
			SpeechBeats.Add(FVector3f::ZeroVector);
			if (C != ',') { SpeechBeats.Add(FVector3f::ZeroVector); }
		}
		else if (C == 'm' || C == 'b' || C == 'p') { SpeechBeats.Add(FVector3f(0.f, 0.f, 0.66f)); }
		else if (C == 'o' || C == 'u' || C == 'w') { SpeechBeats.Add(FVector3f(C == 'o' ? 0.76f : 0.44f, 0.95f, 0.f)); }
		else if (C == 'a') { SpeechBeats.Add(FVector3f(0.92f, 0.26f, 0.f)); }
		else if (C == 'e' || C == 'i' || C == 'y') { SpeechBeats.Add(FVector3f(0.52f, 0.f, 0.f)); }
		else if (C == 'f' || C == 'v') { SpeechBeats.Add(FVector3f(0.14f, 0.f, 0.25f)); }
		else if (FChar::IsWhitespace(C)) { SpeechBeats.Add(FVector3f(0.03f, 0.f, 0.f)); }
		else { SpeechBeats.Add(FVector3f(0.27f, 0.15f, 0.f)); }
	}
	SpeechBeats.Add(FVector3f::ZeroVector);
	ReplyLength = (SpeechBeats.Num() - 1) * ReplyStep;
	PrepareDelivery();
}

FVector3f ASpaceNpc::SpeechShape() const
{
	const float Position = ReplyElapsed / ReplyStep;
	const int32 Beat = FMath::FloorToInt(Position);
	if ((!InFocus() && !InStreetTalk()) || !SpeechBeats.IsValidIndex(Beat + 1)) { return FVector3f::ZeroVector; }
	auto Shape = [this](const int32 Index)
	{
		const FVector3f ShapeAt = SpeechBeats[Index];
		if (HasTimedVoice() || ShapeAt.X < 0.10f) { return ShapeAt; }
		// There is a closed beat at either end, so both neighbours are valid.
		return ShapeAt * 0.64f + SpeechBeats[Index - 1] * 0.15f + SpeechBeats[Index + 1] * 0.21f;
	};
	return FMath::Lerp(Shape(Beat), Shape(Beat + 1), FMath::SmoothStep(0.f, 1.f, Position - Beat));
}

SpaceSpeech::FViseme ASpaceNpc::SpeechDetail() const
{
	if (!HasTimedVoice() || SpeechForm.Num() < 2 || ReplyStep <= 0.f) { return {}; }
	const float Frame = ReplyElapsed / ReplyStep;
	const int32 Left = FMath::FloorToInt(Frame);
	return Left >= 0 && SpeechForm.IsValidIndex(Left+1)
		? SpaceSpeech::FViseme::Between(SpeechForm[Left], SpeechForm[Left+1], Frame-Left)
		: SpaceSpeech::FViseme{};
}

void ASpaceNpc::EndDialogue()
{
	SpaceVoice::Silence(ReplyVoice);
	bInDialogue = false;
	bVoicedReply = false;
	Delivery.Reset();
	ReplyLength = ReplyElapsed = 0.f;
	SpeechBeats.Reset();
	SpeechForm.Reset();
	Pause = 0.55;
}

ASpaceNpc* ASpaceGameMode::FindContact(const ASpaceNpc* From, const FString& Role, bool bCheckRoute) const
{
	if (!From || !From->BelongsTo() || !Walker || !Walker->GetCapsuleComponent()) { return nullptr; }
	struct FChoice { ASpaceNpc* Local; double Score; };
	TArray<FChoice,TInlineAllocator<24>> Choices;
	const bool bDelivery = Role.IsEmpty();
	for (AActor* Actor : From->BelongsTo()->Folk())
	{
		ASpaceNpc* Other = Cast<ASpaceNpc>(Actor);
		if (!IsValid(Other) || Other == From || Other->IsStreetcarDriver() || !Other->CanConverse()) { continue; }
		const FSpacePerson* Who = Factions.Person(Other->Person());
		if (!Who || Who->Spot < 0 || Who->Place != From->HomePlace() || !Who->bAlive || Who->bPrisoner
			|| Factions.AttitudeTier(*Who) < ESpaceStanding::Wary || (!Role.IsEmpty() && Other->Trade() != Role))
		{
			continue;
		}
		const FVector Gap = Other->GetActorLocation() - From->GetActorLocation();
		const double Distance = Gap.Size();
		const double Rise = FMath::Abs(FVector::DotProduct(Gap, From->GetActorUpVector()));
		if (bDelivery && (Distance < 600. || Distance > 18000. || Rise > 1200. || Other->OnNeighbourWalk())) { continue; }
		double Score = (bDelivery ? FMath::Abs(Distance - 3500.) : Distance) + Rise * 4.;
		if (bDelivery)
		{
			// Prefer a neighbour who is still expected to be there after
			// the walk. A passing commuter may already be on another deck.
			const double DeliverySeconds = 6. + Distance / 255.;
			Score += Other->IsCalmAndStationary() ? 0. : 6200.;
			Score += 1400. * (1. - FMath::Min(1., Other->StopTimeLeft() / DeliverySeconds));
		}
		Choices.Add(FChoice{Other, Score});
	}
	Choices.StableSort([](const FChoice& A, const FChoice& B) { return A.Score < B.Score; });
	const ASpaceSite* Here = From->BelongsTo();
	const FVector Feet = Walker->GetActorLocation() - Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*Here->GetActorUpVector();
	int32 Checks = 0;
	for (const FChoice& Pick : Choices)
	{
		FVector Approach;
		if (!Pick.Local->FindTalkApproach(Walker, Approach)) { continue; }
		// The menu only previews availability. Probe the floor on the
		// visitor's request before promising a delivery and naming them.
		if (!bCheckRoute || !Here->Directions(Feet, Approach, Walker, Pick.Local).IsEmpty()) { return Pick.Local; }
		if (++Checks >= 4) { break; }
	}
	return nullptr;
}

void ASpaceGameMode::BeginDialogue(ASpaceNpc* Speaker, const FString& Opening, const bool bCounter, const bool bCrew)
{
	if (!IsValid(Speaker) || !Speaker->CanConverse() || !Walker || Walker->IsDown() || MenuStack.IsOpen()) { return; }
	Dialogue = FDialogue();
	Dialogue.Speaker = Speaker;
	JoinStreetTalk(Speaker);
	Dialogue.bRestoreThirdPerson = Walker->bThirdPerson;
	Dialogue.bCrew = bCrew;
	Dialogue.bService = bCounter;
	DialogueBlend = 0.f;
	DialogueAimCm = FVector::ZeroVector;
	DialogueHandFrame = 0.;
	if (Walker->bThirdPerson) { Walker->SetFirstPerson(true); }
	// At a low bench, meet a seated neighbour at eye level. The real
	// stance moves the camera, head target and body together. A table,
	// ledge or opaque partition between us rules out the lower view.
	if (Speaker->IsSeated() && !bCounter && Walker->bGroundFound && !Walker->IsManualCrouching()
		&& !Walker->IsTraversing() && !Walker->IsInSmartObjectSlot() && !Walker->IsCarrying()
		&& !Walker->IsInTacticalCover() && !Walker->IsAboard() && !Walker->IsRiding())
	{
		const FVector Up = Walker->GetActorUpVector();
		const FVector Eye = Walker->InteractionHeadCm();
		const FVector Target = Speaker->TalkPoint() + Up * 6.;
		const double Flat = FVector::VectorPlaneProject(Eye-Target, Up).Size();
		const double Drop = FVector::DotProduct(Eye-Target, Up);
		if (SpaceTalkFocus::AtSeat(Flat, Drop))
		{
			FCollisionQueryParams Clear(TEXT("TalkAtSeat"), true, Walker);
			Clear.AddIgnoredActor(Speaker);
			const FVector Low = Eye - Up*52.;
			const auto Radius = FCollisionShape::MakeSphere(10.f);
			if (!GetWorld()->SweepTestByChannel(Eye, Low, FQuat::Identity, ECC_Visibility, Radius, Clear)
				&& !GetWorld()->SweepTestByChannel(Low, Target, FQuat::Identity, ECC_Visibility, Radius, Clear))
			{
				Walker->SetManualCrouch(true);
				Dialogue.bCrouchedForSeat = Walker->IsManualCrouching();
			}
		}
	}
	FSpacePerson* Person = Factions.Person(Speaker->Person());
	const FSpacePerson* Recipient = Factions.LetterRecipient();
	FString Greeting = Opening;
	bool bContinuingGreeting = false;
	if (Reception(*Speaker)) { Greeting = SpaceTernSpeech::Welcome; }
	const FString PostalGreeting=StarlingRoute ? StarlingRoute->Greeting(*Speaker) : FString();
	if (!PostalGreeting.IsEmpty()) { Greeting=PostalGreeting; }
	const auto* Guild=Speaker->BelongsTo() ? Speaker->BelongsTo()->RainHouse() : nullptr;
	const FString RainGreeting=Guild ? Guild->Greeting(*Speaker) : FString();
	if (!RainGreeting.IsEmpty()) { Greeting=RainGreeting; }
	const auto* Arcade=Speaker->BelongsTo() ? Speaker->BelongsTo()->Arcades() : nullptr;
	const FString ArcadeGreeting=Arcade ? Arcade->Greeting(*Speaker) : FString();
	if (!ArcadeGreeting.IsEmpty()) { Greeting=ArcadeGreeting; }
	const auto* StreetWork=Speaker->BelongsTo() ? Speaker->BelongsTo()->StreetLife() : nullptr;
	const FString CounterGreeting=StreetWork ? StreetWork->Greeting(*Speaker) : FString();
	if (!CounterGreeting.IsEmpty()) { Greeting=CounterGreeting; }
	if (Person)
	{
		if (Recipient == Person)
		{
			Greeting = TEXT("You have a message for me? What did they say?");
			Dialogue.About = FString(TEXT("FROM  ")) + Factions.LetterSender()->Name;
		}
		else if (Person->LastFavourDay == Economy.Day() && Factions.AttitudeTier(*Person) >= ESpaceStanding::Neutral)
		{
			Greeting = TEXT("There's my courier. Thanks again for taking care of that for me.");
		}
		else if (Person->StreetDay >= 0 && Person->StreetDay < Economy.Day() &&
			Person->StreetResult >= 0 && Person->StreetResult < SpaceStreet::TopicCount*2 &&
			Factions.AttitudeTier(*Person) >= ESpaceStanding::Neutral)
		{
			Greeting = SpaceStreet::Stories[Person->StreetResult/2].Votes[Person->StreetResult%2].Later;
			Person->StreetResult = Person->StreetDay = INDEX_NONE;
		}
		else if (Person->Questions.Valid() && !Person->Questions.Told && Person->Questions.Day < Economy.Day()
			&& PostalGreeting.IsEmpty() && RainGreeting.IsEmpty() && ArcadeGreeting.IsEmpty() && CounterGreeting.IsEmpty()
			&& !Speaker->OnDayTrip() && !Speaker->ComingOver() && !Speaker->Leading() && !Reception(*Speaker)
			&& Factions.AttitudeTier(*Person) >= ESpaceStanding::Neutral)
		{
			Greeting = SpaceHandSpeech::Recall[Person->Questions.Topic];
			Person->Questions.Told = true;
		}
		else if (Person->StoryAnswer >= 0 && Person->StoryAnswer < 2 && Person->Visits % 3 == 1
			&& Factions.AttitudeTier(*Person) >= ESpaceStanding::Neutral)
		{
			Greeting = LocalStory(*Speaker).Follow[Person->StoryAnswer].Reunion;
		}
		else if (PostalGreeting.IsEmpty() && RainGreeting.IsEmpty() && ArcadeGreeting.IsEmpty() && CounterGreeting.IsEmpty() && Person->Visits > 0 && Factions.AttitudeTier(*Person) == ESpaceStanding::Neutral)
		{
			Greeting = Person->Visits % 2 == 1 ? TEXT("You're back. How did things go?") : TEXT("Good to see you again. What do you need?");
		}
		Person->Visits = FMath::Min(1000000, Person->Visits + 1);
		if (Person->LastFavourDay < Economy.Day() && Person->Spot >= 0 && !Recipient
			&& Factions.AttitudeTier(*Person) >= ESpaceStanding::Wary)
		{
			Dialogue.OfferTarget = FindContact(Speaker, FString());
		}
	}
	// A delivery takes priority over the introduction. A returning
	// neighbour greets you only once, even if you reopen the menu.
	if (Speaker->OnDayTrip())
	{
		namespace Line = SpaceDayTrip::Lines;
		Greeting = Speaker->WaitingByRamp() ? Line::Welcome : Speaker->WalkingHome() ? Line::End :
			Speaker->InOtherSeat() ? Line::Seated : Line::UnderWay;
		Dialogue.About = Speaker->TripStatus();
	}
	else if (Speaker->ComingOver())
	{
		if (!Recipient || Person != Recipient) { Greeting = SpaceCalls::Arrived[Speaker->SpeakerSeed() % 2u]; }
		if (Speaker->WaitingForVisitor() && Speaker->FinishingReply(1.4f)
			&& Walker->HeardFrom() == Speaker->Name() && Walker->HeardWords() == Greeting)
		{
			// The greeting is already in flight. Retain the same audio
			// component and speech phase while we step into close-up.
			Dialogue.Line = Greeting;
			Speaker->ContinueGreeting();
			bContinuingGreeting = true;
		}
		Speaker->StopShowingWay();
	}
	else if (Speaker->Leading())
	{
		Greeting = SpaceWalk::Check;
	}
	else if (Speaker == JustIntroduced.Get() && IntroductionTime > 0.)
	{
		if (!Recipient || Person != Recipient) { Greeting = SpaceWalk::Welcome; }
		Dialogue.bIntroduced = true;
		IntroductionTime = 0.;
		JustIntroduced.Reset();
		if (auto* Guide = WalkingGuide.Get(); Guide && Guide->Introducing() == Speaker)
		{
			Dialogue.Presenter = Guide;
			if (Guide->FinishingReply(.16f) && Walker->HeardFrom() == Guide->Name() && !Walker->HeardWords().IsEmpty())
			{
				// Let the visitor pick an answer immediately. The contact holds
				// eye contact but waits their turn if we listen to the guide.
				Dialogue.Greeting = Greeting.IsEmpty() ? TEXT("Do you need a hand?") : Greeting;
				Dialogue.bFriendlyGreeting = Person && Person->Visits > 1;
				Dialogue.Line = Guide->Name() + TEXT(" — ") + Walker->HeardWords();
				Speaker->HearIntroduction();
			}
		}
	}
	if (!bContinuingGreeting && Dialogue.Greeting.IsEmpty())
	{
		Respond(Greeting.IsEmpty() ? TEXT("Do you need a hand?") : Greeting, Person && Person->Visits > 1);
	}
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this](FSpaceMenuPage& Page) { DialoguePage(Page); });
}

void ASpaceGameMode::FinishIntroduction()
{
	if (auto* Guide = Dialogue.Presenter.Get(); Guide && Guide == WalkingGuide.Get())
	{
		if (Guide->Introducing() == Dialogue.Speaker.Get())
		{
			Guide->StopShowingWay();
			WalkingGuide.Reset();
		}
	}
	Dialogue.Presenter.Reset();
	Dialogue.Greeting.Reset();
}

void ASpaceGameMode::Respond(const FString& Line, const bool bFriendly, const bool bExplain)
{
	FinishIntroduction();
	Dialogue.Line = Line;
	if (ASpaceNpc* Speaker = Dialogue.Speaker.Get())
	{
		const FSpacePerson* Who = Factions.Person(Speaker->Person());
		const bool bCold = Who && Factions.AttitudeTier(*Who) <= ESpaceStanding::Wary;
		const auto Tone = bCold ? ESpaceConversationMood::Defensive
			: bFriendly ? ESpaceConversationMood::Cheerful : ESpaceConversationMood::Neutral;
		Speaker->RespondToPlayer(Line, Tone, bExplain);
	}
}

void ASpaceGameMode::DialoguePage(FSpaceMenuPage& Page)
{
	ASpaceNpc* Speaker = Dialogue.Speaker.Get();
	if (!Speaker) { return; }
	const int32 Id = Speaker->Person();
	const FSpacePerson* Person = Factions.Person(Id);
	const FSpacePerson* Recipient = Factions.LetterRecipient();
	const FSpacePerson* Sender = Recipient ? Factions.LetterSender() : nullptr;
	Page.Title = Speaker->Name();
	Page.Subtitle = Speaker->Job();
	if (Person && Person->Faction < ESpaceFaction::Count)
	{
		Page.Subtitle += FString(TEXT("   /   ")) + FSpaceFactions::Info(Person->Faction).Short;
	}
	if (!Dialogue.About.IsEmpty()) { Page.Subtitle += FString(TEXT("   /   ")) + Dialogue.About; }
	Page.SpokenLine = Dialogue.Line;
	Page.bIntroducing = !Dialogue.Greeting.IsEmpty();
	// The cup is already paid for. Keep the line and the ability to
	// leave, but don't map the order keys to other actions mid-reach.
	if (Walker && Walker->ReceivingDrinkFrom(Speaker))
	{
		Page.bHandingOver = true;
		return;
	}
	if (!Page.bIntroducing && Speaker->CanRepeatReply())
	{
		Page.Replay = [this, PersonSpeaking = Dialogue.Speaker]()
		{
			auto* Local = PersonSpeaking.Get();
			return Local && Local == Dialogue.Speaker.Get() && Dialogue.Greeting.IsEmpty() &&
				Walker && !Walker->ReceivingDrinkFrom(Local) && Local->RepeatReply(Dialogue.Line);
		};
	}
	if (Dialogue.Hands.Active()) { HandsPage(Page); return; }
	if (Dialogue.bShowPrint && CanSeePicture(Id))
	{
		ShowPicture(Page,Id);
		Page.Add(TEXT("Thanks for keeping it.")).Act = [this]()
		{
			Dialogue.bShowPrint = false;
			Respond(SpaceDayTrip::Lines::OnFile,true);
		};
		Page.Add(SpaceTalkRows::Leave).Act = [this]() { MenuStack.Close(); };
		return;
	}
	if (Speaker->OnDayTrip())
	{
		namespace Line = SpaceDayTrip::Lines;
		if (!Speaker->WalkingHome() && !PhotoRequested())
		{
			Page.Add(TEXT("What should we bring back?")).Act = [this]()
			{
				if (auto* Guest = Dialogue.Speaker.Get(); Guest && AskForPicture(*Guest))
				{
					Respond(Line::Picture,true);
				}
			};
		}
		if (Speaker->InOtherSeat() && Ship)
		{
			Page.Add(TEXT("What part do you like best?")).Act = [this]()
			{
				if (!Ship) { return; }
				Respond(Ship->IsLanded() ? Line::AskStart : Ship->AltitudeM() >= 45000. ? Line::AskStars : Line::AskAir, true);
			};
		}
		else if (!Speaker->OnFlightDeck() && !Speaker->WalkingHome())
		{
			Page.Add(TEXT("Go ahead. Make yourself comfortable.")).Act = [this]()
			{
				if (auto* Friend = Dialogue.Speaker.Get()) { Friend->ComeAboard(); }
				MenuStack.Close();
			};
		}
		if (!Speaker->WalkingHome())
		{
			Page.Add(Speaker->InOtherSeat() ? TEXT("Ready to head back?") : TEXT("Sorry, let's go another time.")).Act = [this]()
			{
				if (auto* Friend = Dialogue.Speaker.Get())
				{
					Friend->BackToWork();
					Respond(!Friend->InOtherSeat() ? Line::Cancel : Ship && Ship->IsRampOpen() && DockedPlace()==Friend->HomePlace()
						? Line::CancelDeck : Line::ReturnPad, true);
				}
			};
		}
		Page.Add(TEXT("See you in a bit.")).Act = [this]() { MenuStack.Close(); };
		return;
	}
	if (Speaker->Leading())
	{
		Page.Add(TEXT("Let's keep walking.")).Act = [this]() { MenuStack.Close(); };
		Page.Add(TEXT("Thanks, I can find it from here.")).Act = [this]()
		{
			if (ASpaceNpc* Local = Dialogue.Speaker.Get()) { Local->StopShowingWay(); }
			WalkingGuide.Reset();
			MenuStack.Close();
		};
		return;
	}
	if (StreetVotePage(Page)) { return; }
	if (Dialogue.bGuestLedger)
	{
		GuestLedger(Page,Speaker->BelongsTo(),Reception(*Speaker),true);
		return;
	}
	if (Dialogue.bSurveyHelp && Walker)
	{
		const int32 ScannerType = SpaceItems::Find(TEXT("scanner"));
		if (ScannerType >= 0 && Pack().Count(ScannerType) == 0 && Dialogue.bService)
		{
			const int32 Price = ComponentPrice(Speaker->HomePlace(), ScannerType);
			Page.Add(TEXT("I'll buy a replacement scanner."),FString(),FString::Printf(TEXT("%d cr"),Price)).Act = [this, ScannerType, Price]()
			{
				const ASpaceNpc* Clerk = Dialogue.Speaker.Get();
				if (!Clerk || !Walker || !Clerk->CanConverse() || Pack().Count(ScannerType) != 0 ||
					FVector::DistSquared(Walker->GetActorLocation(),Clerk->GetActorLocation()) > FMath::Square(520.) ||
					Price != ComponentPrice(Clerk->HomePlace(),ScannerType)) { return; }
				if (Pack().Fits(ScannerType) < 1)
				{
					Respond(TEXT("You'll have to make a little room in your pack first."));
					return;
				}
				if (!Economy.Spend(Price))
				{
					Respond(TEXT("You're a little short. Come back after your next run."));
					return;
				}
				if (Pack().Add(ScannerType) != 1) { Economy.Pay(Price); return; }
				Respond(TEXT("There you go. The office keeps a copy of your field notes. They've synced to this unit."), true);
				Announce(TEXT("Hand scanner in pack     5   Draw"));
			};
		}
		Page.Add(TEXT("How do I get a reading?")).Act = [this]()
		{
			Dialogue.About = TEXT("5   SCANNER     /     HOLD PRIMARY");
			Respond(TEXT("Find a patch of open ground. Aim the scanner at your feet and hold the switch until the ring closes."), true, true);
		};
		Page.Add(TEXT("Why take two readings?")).Act = [this]()
		{
			Dialogue.About = TEXT("A   110 cr     /     B   185 cr");
			Respond(TEXT("We need a comparison. Go at least eighty metres from your first spot, but stay in the same habitat."), true, true);
		};
		Page.Add(TEXT("Where do I turn them in?")).Act = [this]()
		{
			Dialogue.About = TEXT("R   FIELD NOTES");
			Respond(TEXT("Bring the log to me, a trader or a dock master. You can file the first reading now and the second one later."), true, true);
		};
		if (StationUpAt(Walker->GetActorLocation()).IsZero() && !Walker->IsAboard())
		{
			Page.Add(SurveyBook.Lead() ? TEXT("Could you check for a closer spot?") : TEXT("Where should I start?"),
				FString(),TEXT("BEARING")).Act = [this]()
			{
				if (!Walker) { return; }
				const FVector Here = Walker->GetActorLocation();
				const APlanetActor* Body = BodyAt(Here);
				if (Body && SurveyBook.Suggest(*Body, Here, Economy.Day()))
				{
					const auto& Mark = SurveyBook.Lead().GetValue();
					Dialogue.About = Mark.Habitat();
					Respond(TEXT("I've marked a spot on your scanner. Follow the gold tick. Any clear ground in that habitat will do."), true, true);
				}
				else
				{
					Respond(TEXT("I can't see a good patch from here. Try a different stretch of country."), false, true);
				}
			};
		}
		if (SurveyBook.Lead())
		{
			Page.Add(TEXT("Clear the bearing, please.")).Act = [this]()
			{
				SurveyBook.Unpin();
				Dialogue.About.Reset();
				Respond(TEXT("Done. Your readings are still in the log."), true);
			};
		}
		Page.Add(TEXT("Got it. Back to business.")).Act = [this]()
		{
			Dialogue.bSurveyHelp = false;
			Dialogue.About.Reset();
			Respond(TEXT("What else do you need?"), true);
		};
		return;
	}
	const bool bServer = Speaker->Trade() == TEXT("bartender") || Speaker->Trade() == TEXT("barkeep")
		|| Speaker->Trade() == TEXT("barista");
	if (Dialogue.bOrder && bServer && Walker)
	{
		using SpaceRefreshment::EDrink;
		const auto Offer = [this, &Page](EDrink Type, const TCHAR* Words)
		{
			const int32 Price = SpaceRefreshment::Cost(Type);
			Page.Add(Words, FString(), FString::Printf(TEXT("%d cr"), Price)).Act = [this, Type, Price]()
			{
				ASpaceNpc* Server = Dialogue.Speaker.Get();
				if (!IsValid(Server) || !Walker || !Server->CanConverse() ||
					FVector::DistSquared(Walker->GetActorLocation(), Server->GetActorLocation()) > FMath::Square(520.))
				{
					MenuStack.Close();
					return;
				}
				if (!Economy.Spend(Price))
				{
					Respond(TEXT("You're a little short. Come back after your next run."));
					return;
				}
				if (!Walker->AcceptDrink(Type, Server))
				{
					Economy.Pay(Price);
					Respond(TEXT("You'll need a free hand for that."));
					return;
				}
				Dialogue.bOrder = false;
				Dialogue.About = Walker->DrinkName();
				if (Type == EDrink::Spice)
				{
					Respond(TEXT("I left the cardamom in. Give it a minute to settle."), true);
				}
				else if (Type == EDrink::Roast)
				{
					Respond(TEXT("Fresh pot. Mind the lid, it sticks a little."), true);
				}
				else
				{
					Respond(TEXT("From the orchard up the coast. Smells like cut pears."), true);
				}
			};
		};
		Offer(EDrink::Roast, TEXT("A dockside roast, please."));
		Offer(EDrink::Spice, TEXT("Kharis spice tea for me."));
		Offer(EDrink::Tea, TEXT("I'll have the orchard tea."));
		Page.Add(TEXT("Maybe later.")).Act = [this]()
		{
			Dialogue.bOrder = false;
			Respond(TEXT("Fair enough. Anything else?"));
		};
		return;
	}
	if (Dialogue.bStory)
	{
		const SpaceStories::FStory& Story = LocalStory(*Speaker);
		for (int32 Index = 0; Index < 2; ++Index)
		{
			Page.Add(Story.Follow[Index].Question).Act = [this, Id, Index]()
			{
				Dialogue.bStory = false;
				if (const ASpaceNpc* Local = Dialogue.Speaker.Get())
				{
					if (Factions.ShareStory(Id, Index))
					{
						Announce(Local->Name() + TEXT("   /   Personal regard  +3"));
					}
					Respond(LocalStory(*Local).Follow[Index].Reply, true, true);
				}
			};
		}
		OfferHands(Page);
		Page.Add(TEXT("Thanks for telling me.")).Act = [this]()
		{
			Dialogue.bStory = false;
			Respond(TEXT("Thanks for listening."), true);
		};
		return;
	}
	if (Dialogue.bOffer)
	{
		Page.Add(TEXT("I'll take it."), FString(), FString::Printf(TEXT("+%d cr"), FSpaceFactions::LetterPay)).Act = [this, Id]()
		{
			Dialogue.bOffer = false;
			ASpaceNpc* To = Dialogue.OfferTarget.Get();
			if (!To || !To->CanConverse() || !Factions.BeginLetter(Id, To->Person(), Economy.Day()))
			{
				Respond(TEXT("Looks like we missed them. Another time, maybe."));
				Dialogue.OfferTarget.Reset();
				Dialogue.About.Reset();
				return;
			}
			LocalGuide = To;
			GuideSeconds = 0.0;
			Respond(TEXT("I've put their location on your display. They'll pay you when you get there."), true);
		};
		Page.Add(TEXT("I can't promise that today.")).Act = [this]()
		{
			Dialogue.bOffer = false;
			Dialogue.About.Reset();
			Respond(TEXT("Fair enough. Anything else?"));
		};
		return;
	}
	if (Dialogue.WalkOffer)
	{
		Page.Add(TEXT("Would you walk me there?")).Act = [this]()
		{
			auto Offer = MoveTemp(Dialogue.WalkOffer);
			ASpaceNpc* Local = Dialogue.Speaker.Get();
			if (Local && Local->ShowWay(LocalGuide.Get(), Walker, MoveTemp(Offer)))
			{
				WalkingGuide = Local;
				GuideSeconds = 180.;
				MenuStack.Close();
			}
			else
			{
				Respond(TEXT("I can't get through there right now. Let me know how you get on."));
			}
		};
		OfferDirectLine(Page);
		Page.Add(TEXT("I'll follow the directions, thanks.")).Act = [this]()
		{
			Dialogue.WalkOffer.Reset();
			MenuStack.Close();
		};
		Page.Add(TEXT("I had another question.")).Act = [this]()
		{
			Dialogue.WalkOffer.Reset();
			Dialogue.About.Reset();
			Respond(TEXT("What else did you want to know?"), true);
		};
		return;
	}
	if (Dialogue.bDirections)
	{
		const TCHAR* Roles[] = {TEXT("dock_master"), TEXT("trader"), TEXT("mechanic"), TEXT("bartender"), TEXT("guard")};
		for (const TCHAR* Role : Roles)
		{
			if (ASpaceNpc* Contact = FindContact(Speaker, Role))
			{
				const TWeakObjectPtr<ASpaceNpc> Target(Contact);
				Page.Add(Contact->Job(), FString(), FString::Printf(TEXT("%.0f m"), FVector::Distance(Contact->GetActorLocation(), Speaker->GetActorLocation()) * 0.01)).Act = [this, Target]()
				{
					Dialogue.bDirections = false;
					ASpaceNpc* Other = Target.Get();
					if (!Other || !Other->CanConverse())
					{
						Respond(TEXT("They've stepped out. I can check again in a bit."));
						return;
					}
					if (ASpaceNpc* Guide = WalkingGuide.Get()) { Guide->StopShowingWay(); }
					WalkingGuide.Reset();
					LocalGuide = Other;
					GuideSeconds = 180.0;
					const auto* From = Dialogue.Speaker.Get();
					Dialogue.WalkOffer = From ? From->PlanWalk(Other,Walker) : nullptr;
					if (From) { FSpaceDailyLife::PointOut(*From, Other->GetActorLocation()); }
					Dialogue.About = FString(TEXT("FIND  ")) + Other->Name();
					Respond(TEXT("I've marked the spot on your display. You should catch them there."), true, true);
				};
			}
		}
		Page.Add(TEXT("I've got my bearings.")).Act = [this]()
		{
			Dialogue.bDirections = false;
			Respond(TEXT("All set, then?"));
		};
		return;
	}
	if (Recipient && Person == Recipient)
	{
		Page.Add(DispatchFor(*Sender).HandOver, FString(), TEXT("DELIVER")).Act = [this, Id]()
		{
			const FSpacePerson* From = Factions.LetterSender();
			if (!From || !Factions.DeliverLetter(Id, Economy.Day()))
			{
				Respond(TEXT("We've already settled that."));
				return;
			}
			Economy.Pay(FSpaceFactions::LetterPay);
			LocalGuide.Reset();
			GuideSeconds = 0.0;
			Respond(DispatchFor(*From).Receipt, true, true);
			Announce(FString::Printf(TEXT("Message delivered   +%d cr"), FSpaceFactions::LetterPay));
		};
	}
	GuestChoice(Page,*Speaker);
	if (const ASpaceSite* Here=Speaker->BelongsTo(); Here && Here->StreetLife())
	{
		Here->StreetLife()->Options(*this,Page,*Speaker);
	}
	if (const ASpaceSite* Here=Speaker->BelongsTo(); Here && Here->Arcades())
	{
		Here->Arcades()->Options(*this,Page,*Speaker);
	}
	if (const ASpaceSite* Here=Speaker->BelongsTo(); Here && Here->RainHouse())
	{
		Here->RainHouse()->Options(*this,Page,*Speaker);
	}
	if (StarlingRoute) { StarlingRoute->Options(*this,Page,*Speaker); }
	if (bServer && Walker && Walker->Drink().CanReceive() && !Walker->IsCarrying())
	{
		Page.Add(TEXT("What's brewing?"), FString(), TEXT("DRINKS")).Act = [this]()
		{
			Dialogue.bOrder = true;
			Respond(TEXT("Coffee's on. I've got two teas, too. One's sweet and one's got a kick."), true, true);
		};
	}
	if (Speaker->Trade() == TEXT("medbay_medic") && !Dialogue.bCrew && Walker && !Walker->IsDown())
	{
		// Triage is free. Publish the full price of a visit up front,
		// then re-check the patient and the attendant when it is chosen.
		const bool bNeedsCare = Walker->HealthShare() < .9999;
		const int32 Fee = bNeedsCare ? FMath::CeilToInt(42. * (1.-Walker->HealthShare())) : 0;
		const FString Price = bNeedsCare ? FString::Printf(TEXT("%d cr"), Fee) : TEXT("FREE");
		FSpaceMenuRow& Visit = Page.Add(bNeedsCare ? TEXT("Can you patch me up?") : TEXT("Could you check my vitals?"),
			Price, TEXT("CLINIC"));
		Visit.Hint = bNeedsCare ? FString::Printf(TEXT("Restore full health for %s"), *Price)
			: TEXT("Routine check, no charge");
		Visit.Act = [this, Fee]()
		{
			const auto* Attendant = Dialogue.Speaker.Get();
			if (!Walker || Walker->IsDown() || !IsValid(Attendant) || !Attendant->CanConverse()
				|| Attendant->Trade() != TEXT("medbay_medic")
				|| FVector::DistSquared(Walker->GetActorLocation(), Attendant->GetActorLocation()) > FMath::Square(520.))
			{
				MenuStack.Close();
				return;
			}
			if (Walker->HealthShare() >= .9999)
			{
				Respond(TEXT("Good pulse. Clear lungs. You're fit to fly."), true);
				return;
			}
			if (Fee <= 0 || !Economy.Spend(Fee))
			{
				Respond(TEXT("I'll keep a slot open. Come back when you've got the fare."), false);
				return;
			}
			Walker->Heal(100.);
			Dialogue.About = TEXT("Clinic visit complete");
			Respond(TEXT("There you go. Give that shoulder a roll. Better?"), true, true);
			Announce(FString::Printf(TEXT("Health restored   −%d cr"), Fee));
		};
	}
	const auto AcceptsSurvey = [](const ASpaceNpc& PersonAtCounter)
	{
		const FString& Work = PersonAtCounter.Trade();
		return Work == TEXT("trader") || Work == TEXT("merchant") || Work == TEXT("dock_master")
			|| Work == TEXT("scientist");
	};
	if (SurveyBook.Due() > 0 && AcceptsSurvey(*Speaker))
	{
		Page.Add(TEXT("Can you file my field readings?"), FString(), FString::Printf(TEXT("+%d cr"),SurveyBook.Due())).Act = [this,AcceptsSurvey]()
		{
			ASpaceNpc* Clerk = Dialogue.Speaker.Get();
			if (!Walker || !Clerk || !Clerk->CanConverse() || !AcceptsSurvey(*Clerk)
				|| FVector::DistSquared(Walker->GetActorLocation(), Clerk->GetActorLocation()) > FMath::Square(520.))
			{
				MenuStack.Close();
				return;
			}
			const int32 Pay = SurveyBook.File();
			if (Pay <= 0) { return; }
			Economy.Pay(Pay);
			Dialogue.About = FString::Printf(TEXT("Survey filed   +%d cr"),Pay);
			Respond(TEXT("I've sent the readings to the survey office. Your share's in your account."), true, true);
			Announce(Dialogue.About);
		};
	}
	if (FSpaceWyvernFitter::CanAsk(Ship,*Speaker))
	{
		Page.Add(FSpaceWyvernFitter::Question(*Ship),FString(),TEXT("PREFLIGHT")).Act = [this]()
		{
			if (ASpaceNpc* Fitter = Dialogue.Speaker.Get(); Ship && Fitter && Fitter->CanConverse())
			{
				Respond(FSpaceWyvernFitter::Answer(*Ship,*Fitter),true,true);
			}
		};
	}
	if (Dialogue.bService)
	{
		Page.Add(ServiceChoice(Speaker->Trade()), FString(), TEXT("PORT")).Act = [this]()
		{
			if (ASpaceNpc* Merchant = Dialogue.Speaker.Get())
			{
				if (!Merchant->CanConverse()) { return; }
				MenuStack.Close();
				OpenServices(Merchant->HomePlace(), Merchant->Trade());
			}
		};
	}
	if (Person && Dialogue.bCrew)
	{
		Page.Add(TEXT("Let's go over your orders.")).Act = [this, Id]() { OpenTalk(Id); };
	}
	if (Person && Sender == Person)
	{
		Page.Add(TEXT("I can't deliver the message.")).Act = [this]()
		{
			Factions.CancelLetter();
			LocalGuide.Reset();
			GuideSeconds = 0.0;
			Respond(TEXT("Thanks for letting me know. I'll find another way."));
		};
	}
	else if (Person && !Recipient && Dialogue.OfferTarget.IsValid() && Person->LastFavourDay < Economy.Day())
	{
		Page.Add(TEXT("Need a hand with anything?")).Act = [this]()
		{
			const ASpaceNpc* From = Dialogue.Speaker.Get();
			Dialogue.OfferTarget = FindContact(From, FString(), true);
			const ASpaceNpc* To = Dialogue.OfferTarget.Get();
			const FSpacePerson* Who = From ? Factions.Person(From->Person()) : nullptr;
			if (!To || !Who || !To->CanConverse())
			{
				Dialogue.OfferTarget.Reset();
				Respond(TEXT("Looks like I'm sorted for now."));
				return;
			}
			Dialogue.bOffer = true;
			Dialogue.About = FString(TEXT("TO  ")) + To->Name();
			Respond(DispatchFor(*Who).Offer, false, true);
		};
	}
	if (AcceptsSurvey(*Speaker) && Walker)
	{
		Page.Add(TEXT("Does the survey office need fieldwork?"),FString(),TEXT("SURVEYS")).Act = [this]()
		{
			Dialogue.bSurveyHelp = true;
			Dialogue.About = TEXT("FIELD SURVEYS");
			if (Pack().Count(TEXT("scanner")) < 1)
			{
				if (Dialogue.bService)
				{
					Respond(TEXT("I keep a spare hand scanner here if you need one."), true, true);
				}
				else
				{
					Respond(TEXT("You'll need a hand scanner first. Ask a trader about field gear."), true, true);
				}
			}
			else if (SurveyBook.Count() == 0)
			{
				Respond(TEXT("Always. The office pays a hundred and ten for a new habitat. Another hundred and eighty-five for a second reading."), true, true);
			}
			else if (SurveyBook.Due() > 0)
			{
				Respond(TEXT("Looks like you've already got readings to file. You can turn those in with me."), true, true);
			}
			else
			{
				Respond(TEXT("Still out in the field? A change of elevation can take you into a whole new habitat."), true, true);
			}
		};
	}
	AskAboutStreetTalk(Page);
	OfferDirectLine(Page);
	if (CanSeePicture(Id))
	{
		Page.Add(TEXT("Still got that picture we took?"),{},TEXT("ALBUM")).Act = [this,Id]()
		{
			if (!CanSeePicture(Id)) { return; }
			Dialogue.bShowPrint = true;
			Respond(PictureReply(Id),true,true);
		};
	}
	if (Person && Person->CallDay>=0 && Person->CallSeed==Speaker->SpeakerSeed() &&
		CanInviteForFlight(*Speaker) && Speaker->DayTripReady(true))
	{
		Page.Add(TEXT("Fancy a flight in the Wyvern?"),{},TEXT("FLIGHT")).Act = [this]()
		{
			if (auto* Local = Dialogue.Speaker.Get())
			{
				const TCHAR* Reply = InviteForFlight(*Local,true);
				if (Local->OnDayTrip()) { Dialogue.About = Local->TripStatus(); }
				Respond(Reply,Local->OnDayTrip());
			}
		};
	}
	if (Person && (Person->StoryAnswer >= 0 || Person->Questions.Valid())) { OfferHands(Page); }
	Page.Add(TEXT("What keeps you here?")).Act = [this]()
	{
		if (const ASpaceNpc* Local = Dialogue.Speaker.Get())
		{
			Dialogue.About.Reset();
			Dialogue.bStory = true;
			Respond(LocalStory(*Local).Opening, true, true);
		}
	};
	if (Speaker->BelongsTo() && (FindContact(Speaker, TEXT("trader")) || FindContact(Speaker, TEXT("dock_master"))
		|| FindContact(Speaker, TEXT("mechanic")) || FindContact(Speaker, TEXT("bartender")) || FindContact(Speaker, TEXT("guard"))))
	{
		Page.Add(TEXT("Can you point me in the right direction?")).Act = [this]()
		{
			Dialogue.bDirections = true;
			Respond(TEXT("Who are you looking for?"));
		};
	}
	if (!Factions.Heard().IsEmpty())
	{
		Page.Add(TEXT("What's the latest?")).Act = [this]()
		{
			if (!Factions.Heard().IsEmpty()) { Respond(Factions.Heard().Last().Line, false, true); }
		};
	}
	if (Person && !Dialogue.bCrew)
	{
		Page.Add(TEXT("Let's talk business."), FString(), TEXT("CONTACT")).Act = [this, Id]() { OpenTalk(Id); };
	}
	Page.Add(SpaceTalkRows::Leave).Act = [this]() { MenuStack.Close(); };
}

void ASpaceGameMode::TickDialogue(const float DeltaSeconds)
{
	TickCalls();
	TickFlightCamera(DeltaSeconds);
	ASpaceNpc* Speaker = Dialogue.Speaker.Get();
	if (Speaker || Dialogue.Speaker.IsStale() || !Dialogue.Line.IsEmpty())
	{
		const bool bLocal = !MenuStack.Page().SpokenLine.IsEmpty();
		const bool bLost = !Speaker || !Speaker->CanConverse() || !Walker || Walker->IsDown()
			|| Walker->IsSeatedInShip() || Walker->IsRiding()
			|| FVector::DistSquared(Speaker->GetActorLocation(), Walker->GetActorLocation()) > FMath::Square(520.0);
		if (bLost || !bLocal)
		{
			FinishIntroduction();
			if (Speaker) { Speaker->EndDialogue(); }
			if (bLocal) { MenuStack.Close(); }
			if (Dialogue.bCrouchedForSeat && Walker && Walker->IsManualCrouching())
			{
				Walker->SetManualCrouch(false);
			}
			if (Dialogue.bRestoreThirdPerson && Walker && !Walker->IsSeatedInShip() && !Walker->IsRiding())
			{
				Walker->SetFirstPerson(false);
			}
			Dialogue = FDialogue();
		}
		else if (!Dialogue.Greeting.IsEmpty())
		{
			auto* Guide = Dialogue.Presenter.Get();
			if (!Guide || Guide->Introducing() != Speaker || !Guide->FinishingReply(.16f))
			{
				const FString Greeting = MoveTemp(Dialogue.Greeting);
				Respond(Greeting, Dialogue.bFriendlyGreeting);
				MenuStack.Refresh();
			}
		}
		else if (Dialogue.Hands.Active()) { HandsTick(DeltaSeconds); }
		else if (MenuStack.Page().bHandingOver && !Walker->ReceivingDrinkFrom(Speaker))
		{
			MenuStack.Refresh();
		}
	}

	IntroductionTime = FMath::Max(0., IntroductionTime - DeltaSeconds);
	if (auto* Guide = WalkingGuide.Get())
	{
		if (!Guide->Leading() || !Guide->CanConverse() || !LocalGuide.IsValid() || GuideSeconds <= 0.)
		{
			Guide->StopShowingWay();
			WalkingGuide.Reset();
		}
		else if (auto* Met = Guide->Introducing(); Met && Dialogue.Speaker.Get() != Met)
		{
			JustIntroduced = Met;
			IntroductionTime = 24.;
		}
	}
	TickStreetTalk(DeltaSeconds);

	// Resolve the recipient again when the site streams back or a save is
	// loaded. The temporary directions pin takes precedence for three minutes.
	GuideSeconds = FMath::Max(0.0, GuideSeconds - DeltaSeconds);
	if (GuideSeconds > 0.0 && LocalGuide.IsValid()) { return; }
	const FSpacePerson* Recipient = Factions.LetterRecipient();
	if (!Recipient)
	{
		LocalGuide.Reset();
		return;
	}
	if (LocalGuide.IsValid() && LocalGuide->Person() == Recipient->Id && !LocalGuide->IsHidden()) { return; }
	LocalGuide.Reset();
	GuideRefresh -= DeltaSeconds;
	if (GuideRefresh > 0.0) { return; }
	GuideRefresh = 1.0;
	for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
	{
		if (It->Person() == Recipient->Id && !It->IsHidden() && !It->IsDead())
		{
			LocalGuide = *It;
			break;
		}
	}
}

void ASpaceGameMode::FrameDialogue(const float DeltaSeconds, FMinimalViewInfo& View)
{
	ASpaceNpc* Speaker = Dialogue.Speaker.Get();
	const bool bEngaged = Speaker && !MenuStack.Page().SpokenLine.IsEmpty();
	if (!bEngaged && DialogueBlend <= 0.f) { return; }
	DialogueBlend = FMath::FInterpConstantTo(DialogueBlend, bEngaged ? 1.f : 0.f, DeltaSeconds, 3.6f);
	if (!Walker || DialogueBlend <= 0.f) { return; }
	const FVector Up = Walker->GetActorUpVector();
	double Pass = 0.;
	FVector Eyes = FVector::ZeroVector;
	FVector CupFocus = FVector::ZeroVector;
	static const bool bReplyArms = !FParse::Param(FCommandLine::Get(), TEXT("LegacyReplyArms"));
	static const bool bPriorFrame = !bReplyArms || FParse::Param(FCommandLine::Get(), TEXT("PriorReplyFraming"));
	if (bEngaged)
	{
		const USkeletalMeshComponent* Mesh = Speaker->BodyMesh();
		FVector Target = Speaker->GetActorLocation() + Up * 70.0;
		if (Mesh && Mesh->GetBoneIndex(TEXT("head")) != INDEX_NONE)
		{
			const FVector Head = Mesh->GetSocketLocation(TEXT("head"));
			if (!Head.ContainsNaN() && FVector::DistSquared(Head, Speaker->GetActorLocation()) < 160.0 * 160.0)
			{
				Target = Head + Up * 3.0;
				if (!Dialogue.FaceRig.IsValid()) { Dialogue.FaceRig = SpaceMetaHuman::FindFaceComponent(Speaker); }
				const auto* Face = Dialogue.FaceRig.Get();
				static const FName Left(TEXT("FACIAL_L_Eye"));
				static const FName Right(TEXT("FACIAL_R_Eye"));
				if (Face && Face->GetBoneIndex(Left) >= 0 && Face->GetBoneIndex(Right) >= 0)
				{
					const auto L = Face->GetSocketLocation(Left);
					const auto R = Face->GetSocketLocation(Right);
					const double Spacing = FVector::Distance(L,R);
					const FVector Middle = (L+R)*.5;
					if (Spacing > 4. && Spacing < 8.5 && FVector::DistSquared(Head,Middle) < 16.*16.)
					{
						Eyes = Middle;
						Target = Middle - Up*3.2;
					}
				}
			}
		}
		const auto& Work = Speaker->CounterPose();
		// A grower can offer trade out in the field. The service menu says
		// nothing about where the hands are. Keep the close composition for
		// real counters, deliveries and occupied hands.
		if (ResponsiveConversation() && DialogueHandFrame < 1.)
		{
			const auto* Pose = Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
			const bool bFree = Pose && Pose->Bridge.SpeechCue.bHandsFree && !Work.Active &&
				!Speaker->OnDayTrip() && !Speaker->Leading() &&
				(!Dialogue.bService || (!bPriorFrame && !Speaker->IsArrivedAtSmartSlot()));
			const double Before = DialogueHandFrame;
			if (bPriorFrame)
			{
				DialogueHandFrame = bFree && (DialogueAimCm.IsZero() || DialogueBlend < .42f) ? 1. : 0.;
			}
			else
			{
				DialogueHandFrame = SpaceTalkFocus::FLens::AdvanceHands(Before,bFree,DialogueBlend,DeltaSeconds);
			}
			static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("TraceReplyHands"));
			if (bTrace && (DialogueAimCm.IsZero() || (Before <= 0. && DialogueHandFrame > 0.)))
			{
				UE_LOG(LogTemp,Display,TEXT("[talk-lens] %s role=%s service=%d slot=%d hands=%d opening=%.2f frame=%.2f"),
					*Speaker->GetName(), *Speaker->Trade(), Dialogue.bService, Speaker->IsArrivedAtSmartSlot(),
					bFree, DialogueBlend, DialogueHandFrame);
			}
		}
		if (Work.Active && Work.Pass >= 0.)
		{
			// Track the physical slide until the guest has the cup. A fixed
			// pitch leaves the handoff entirely below the captions when
			// the camera is close to the bar or the barista is taller.
			Pass = SpaceCounterService::Pulse(Work.Pass,.09,.78,2.12,2.86);
			const auto* Cup = Speaker->CounterItem(Work.Choice);
			if (Cup && !Cup->IsVisible()) { Cup = Walker->HandItem(); }
			if (Cup && Cup->IsVisible())
			{
				const FVector Centre = Cup->Bounds.Origin;
				CupFocus = Centre;
				const double Height = FVector::Distance(Target,View.Location);
				const FVector Sight = (Centre-View.Location).GetSafeNormal();
				Target = FMath::Lerp(Target,View.Location + Sight*Height,.86*Pass);
			}
		}
		DialogueAimCm = DialogueAimCm.IsZero() ? Target
			: FMath::Lerp(DialogueAimCm, Target, 1.0 - FMath::Exp(-6.0 * FMath::Min<double>(DeltaSeconds, 0.1)));
	}
	// Frame the interaction from the actual unobstructed player eye. Only the
	// lens and direction change, so a conversation never crosses a counter.
	const FVector ToFace = DialogueAimCm - View.Location;
	const double Distance = ToFace.Size();
	if (Distance < 15.0 || Distance > 610.0) { return; }
	const FVector Side = FVector::CrossProduct(Up, ToFace).GetSafeNormal();
	using FLens = SpaceTalkFocus::FLens;
	const double Hands = FLens::HandShare(DialogueHandFrame) * (1. - Pass);
	const auto Frame = FLens::SpeakingFrame(Distance, bReplyArms && Hands > 0. && Pass == 0. &&
		(!Speaker || !Speaker->IsSeated()));
	const double Span = FMath::Lerp(FLens::SpanCm(Distance, Pass), Frame.SpanCm, Hands);
	const double Drop = FMath::Lerp(.060, Frame.Drop, Hands);
	const FVector Direction = ToFace + Side * Span * (FMath::Lerp(.147,Frame.Side,Hands) - .080*Pass) - Up * Span * Drop;
	const double ThrowFrame=Dialogue.Hands.Action(true).Frame();
	const FQuat Portrait = FRotationMatrix::MakeFromXZ(Direction, Up).ToQuat();
	// Pivot around the pilot's actual eyes to include the nearer glove.
	// Hold one framing through the three beats, without following the
	// wrist up and down or pitching the capsule into a seated person.
	const FVector Level = FVector::VectorPlaneProject(ToFace,Up).GetSafeNormal();
	const double Slope = FMath::Clamp(ToFace.Dot(Up) / Distance, -.43, .32);
	const FQuat Wide = FRotationMatrix::MakeFromXZ(Level+Up*(Slope*.56-.228),Up).ToQuat();
	const FQuat Aim = FQuat::Slerp(Portrait,Wide,ThrowFrame);
	const float Blend = FMath::SmoothStep(0.f, 1.f, DialogueBlend);
	View.Rotation = FQuat::Slerp(View.Rotation.Quaternion(), Aim, Blend).Rotator();
	const float Limit = FMath::Lerp(78.f, Frame.LimitDeg, static_cast<float>(Hands));
	const float Lens = FMath::Clamp(static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan2(Span * 0.5, Distance))), 26.f, Limit);
	View.FOV = FMath::Lerp(View.FOV, FMath::Lerp(Lens,77.f,static_cast<float>(ThrowFrame)), Blend);

	static const bool bSharp = FParse::Param(FCommandLine::Get(), TEXT("DeepConversationFocus"));
	if (bSharp || FSpaceOptions::Get().Detail < 1 || Blend < .03f) { return; }
	// Project the animated eye centres and visible prop along the
	// final camera axis. Move the focal plane to the front of the iris.
	const FVector Axis = View.Rotation.Vector();
	const double IrisCm = Eyes.IsZero() ? ToFace.Dot(Axis) - 7.4 : (Eyes - View.Location).Dot(Axis) - 1.1;
	const double DrinkCm = CupFocus.IsZero() ? 0. : (CupFocus - View.Location).Dot(Axis);
	const double FocusCm = FMath::Lerp(FLens::Pull(IrisCm, DrinkCm, Pass),FMath::Clamp(IrisCm*.57,58.,93.),ThrowFrame);
	const double TanHalf = FMath::Tan(FMath::DegreesToRadians(.5 * View.FOV));
	View.PostProcessBlendWeight = 1.f;
	FPostProcessSettings& Look = View.PostProcessSettings;
	Look.bOverride_DepthOfFieldEnabled = true;
	Look.DepthOfFieldEnabled = true;
	Look.bOverride_DepthOfFieldFocalDistance = true;
	Look.DepthOfFieldFocalDistance = static_cast<float>(FocusCm);
	Look.bOverride_DepthOfFieldSensorWidth = true;
	Look.DepthOfFieldSensorWidth = static_cast<float>(FLens::SensorMm);
	Look.bOverride_DepthOfFieldFstop = true;
	Look.DepthOfFieldFstop = static_cast<float>(FMath::Lerp(FLens::FStop(FocusCm, TanHalf, Blend, Pass),14.,ThrowFrame));
	Look.bOverride_DepthOfFieldMinFstop = true;
	Look.DepthOfFieldMinFstop = 2.8f;
	Look.bOverride_DepthOfFieldBladeCount = true;
	Look.DepthOfFieldBladeCount = 9;
}

void ASpaceGameMode::UpdateLocalGuide(const double Dt)
{
	const ASpaceNpc* Target = LocalGuide.Get();
	const ASpaceSite* Here = Target ? Target->BelongsTo() : nullptr;
	if (!Walker || !Here || Walker->IsDown() || Walker->IsRiding() || Walker->IsAboard() ||
		!Target->CanConverse() || !Walker->GetCapsuleComponent())
	{
		GuidePath = FGuidePath{};
		return;
	}
	GuidePath.Age += Dt;
	if (MenuStack.IsOpen()) { return; }
	const auto Up = Here->GetActorUpVector();
	const FVector Feet = Walker->GetActorLocation() - Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * Up;
	const FVector Goal = Target->FloorPoint();
	const double Distance = FVector::Dist(Feet, Goal);
	if (Distance > 250000. || (Distance < 210. && Target->ClearToSpeak(*Walker,Walker->InteractionHeadCm())))
	{
		GuidePath = FGuidePath{};
		return;
	}
	// Retire a waypoint before evaluating the next leg. Distance along a
	// valid street is progress, not a reason to run a new search. In
	// particular an uphill step can briefly isolate the nearest node.
	while (GuidePath.Steps.Num() > 1 && FVector::DistSquared(GuidePath.Steps[0], Feet) < 63.*63.)
	{
		GuidePath.LastStart = GuidePath.Steps[0];
		GuidePath.Steps.RemoveAt(0);
	}
	const bool bChanged = GuidePath.Destination.Get() != Target;
	const double GoalMotion = FVector::Distance(GuidePath.LastGoal,Goal);
	const double Deviation = GuidePath.Steps.IsEmpty() ? 1.e12 :
		FMath::PointDistToSegment(Feet,GuidePath.LastStart,GuidePath.Steps[0]);
	const bool bRouteChanged = Deviation > 132. || GoalMotion > 125.;
	const double Retry = GuidePath.Steps.IsEmpty() ? 1.35 : .46;
	if (bChanged || GuidePath.Age > 3.5 || (GuidePath.Age > Retry && bRouteChanged))
	{
		FVector Approach;
		const bool bStand = Target->FindTalkApproach(Walker, Approach);
		auto Route = Here->Directions(Feet, bStand ? Approach : Goal, Walker, Target);
		if (Route.IsEmpty() && bStand && (bChanged || GoalMotion > 180. || Deviation > 175.))
		{
			Route = Here->Directions(Feet, Goal, Walker, Target);
		}
		GuidePath.Age = 0.;
		// A failed probe may keep the *same* reachable leg. Never retain
		// directions after a contact changes or the visitor leaves it.
		if (!Route.IsEmpty() || bChanged || GoalMotion > 180. || Deviation > 175.)
		{
			GuidePath.Destination = LocalGuide;
			GuidePath.LastStart = Feet;
			GuidePath.LastGoal = Goal;
			GuidePath.Steps = MoveTemp(Route);
		}
	}
	GuidePath.RemainingM = 0.;
	FVector Last = Feet;
	for (const FVector& Step : GuidePath.Steps)
	{
		GuidePath.RemainingM += FVector::Dist(Last, Step)*.01;
		Last = Step;
	}
	GuidePath.RemainingM += FVector::Dist(Last, Goal)*.01;
}

void ASpaceGameMode::DrawLocalGuide(const FSpacePaint& Paint, const float Width) const
{
	const ASpaceNpc* Target = LocalGuide.Get();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!Walker || !PC || !PC->PlayerCameraManager || Walker->IsDown() || !Target || !Target->CanConverse() ||
		Walker->IsAboard() || Walker->IsRiding()) { return; }
	const auto& Lens = *PC->PlayerCameraManager;
	const auto Eye = Lens.GetCameraLocation();
	const FVector Up = Walker->GetActorUpVector();
	const auto* Guide = WalkingGuide.Get();
	const bool bFollow = Guide && Guide->Leading() && !Guide->Introducing();
	const FVector Goal = bFollow ? Guide->TalkPoint() + Up*39. : Target->GetActorLocation();
	const double Direct = FVector::Dist(Eye, Goal)*.01;
	const bool bPath = !bFollow && GuidePath.Destination.Get() == Target && !GuidePath.Steps.IsEmpty();
	if (Direct > 2500. || (bFollow ? (Direct < 2.1 && !Guide->WaitingForVisitor()) : (Direct < 2.8 && (!bPath || Target->ClearToSpeak(*Walker,Eye))))) { return; }
	const bool bTurn = bPath && GuidePath.Steps.Num() > 1;
	const FVector Point = bTurn ? GuidePath.Steps[0] + Up*60. : Goal;
	const FVector Local = Lens.GetCameraRotation().UnrotateVector(Point - Eye);
	const double Proj = Width * .5 / FMath::Tan(FMath::DegreesToRadians(FMath::Max(Lens.GetFOVAngle(), 10.f))*.5);
	const double ScreenX = Local.X > 0. ? Width*.5 + Proj*Local.Y/Local.X : (Local.Y < 0. ? -1. : Width+1.);
	const double ScreenY = Local.X > 0. ? 540. - Proj*Local.Z/Local.X : 540.;
	const float X = FMath::Clamp(static_cast<float>(ScreenX), 183.f, Width-183.f);
	const int32 Edge = ScreenX < 183. ? -1 : (ScreenX > Width-183. ? 1 : 0);

	using namespace SpaceUi;
	const FString Name = bFollow ? Guide->Name() : Target->Name();
	const FString Distance = FString::Printf(TEXT("%.0f m"), bPath ? GuidePath.RemainingM : Direct);
	const double FloorChange = bTurn ? Up.Dot(Point - Walker->GetActorLocation()) : 0.;
	const TCHAR* Direction = FloorChange > 98. ? TEXT("UP") : FloorChange < -155. ? TEXT("DOWN") : TEXT("NEXT TURN");
	const FString Route = bFollow ? (Guide->WaitingForVisitor() ? TEXT("WAITING FOR YOU") : TEXT("FOLLOW")) :
		bTurn ? FString::Printf(TEXT("%s   %.0f m"), Direction, FVector::Dist(Point, Eye)*.01) :
		(bPath ? TEXT("DESTINATION") : TEXT("BEARING"));
	const float Span = FMath::Max(Paint.Measure(Name, 21.f, FSpacePaint::Bold), Paint.Measure(Route, 15.f, FSpacePaint::Mono))
		+ Paint.Measure(Distance, 18.f, FSpacePaint::Mono) + 58.f;
	if (!SpaceFootHud::Prior())
	{
		// A small mark where they are, or where to turn; its name only when it is looked at.
		SpaceFootHud::Waypoint(Paint, Width, static_cast<float>(ScreenX), static_cast<float>(ScreenY), Name, Distance,
			bFollow && Guide->WaitingForVisitor() ? TEXT("Waiting for you") : bTurn ? (FloorChange > 98. ? TEXT("Up") : FloorChange < -155. ? TEXT("Down") : TEXT("")) : TEXT(""), bTurn);
		return;
	}
	const float Left = X - .5f*Span;
	const float Top = 141.f;
	Paint.Rect(Left, Top, Span, 61.f, FLinearColor(.005f,.014f,.021f,.82f));
	Paint.Rect(Left, Top, 2.f, 61.f, Amber);
	Paint.Text(Name, Left+14.f, Top+6.f, 21.f, Ink, FSpacePaint::Left, FSpacePaint::Bold);
	Paint.Text(Route, Left+14.f, Top+34.f, 15.f, Glass, FSpacePaint::Left, FSpacePaint::Mono);
	Paint.Text(Distance, Left+Span-13.f, Top+8.f, 18.f, Amber, FSpacePaint::Right, FSpacePaint::Mono);
	if (Edge)
	{
		const float Tip = X + static_cast<float>(Edge)*(.5f*Span + 19.f);
		const float Back = Tip - static_cast<float>(Edge)*9.f;
		Paint.Line(Back, Top+19.f, Tip, Top+30.f, Amber, 3.f);
		Paint.Line(Back, Top+41.f, Tip, Top+30.f, Amber, 3.f);
	}
	else if (bPath)
	{
		const float Y = FMath::Clamp(static_cast<float>(ScreenY), Top+102.f, 876.f);
		Paint.Arc(X, Y, 12.f, Deeper, 5.f);
		Paint.Arc(X, Y, 12.f, Amber, 2.f, 30.f, 330.f);
		Paint.Disc(X, Y, 2.8f, Ink);
	}
	else
	{
		Paint.Line(X-6.f, Top+67.f, X, Top+75.f, Amber, 2.f);
		Paint.Line(X+6.f, Top+67.f, X, Top+75.f, Amber, 2.f);
	}
}
