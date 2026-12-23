#include "SpaceStreetTalk.h"
#include "SpaceFootHud.h"
#include "SpaceHudArt.h"

#include "SpaceStreetStories.h"
#include "SpaceCrewRoutine.h"
#include "SpaceGameMode.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "SpaceVoice.h"
#include "SpacePaint.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	using SpaceStreet::EPlace;

	EPlace StreetPlace(const ASpaceNpc& Person)
	{
		switch (Person.HomePlace())
		{
		case FSpaceSystem::Meridian: return EPlace::Harbour;
		case FSpaceSystem::Kharis: return EPlace::Market;
		case FSpaceSystem::Station:
		case FSpaceSystem::Anchorage: return EPlace::Orbit;
		case FSpaceSystem::Outpost:
		case FSpaceSystem::Home: return EPlace::Valley;
		default: return EPlace::Commons;
		}
	}

	bool ShareRoom(const ASpaceNpc& A, const ASpaceNpc& B, const ASpaceCharacter& Guest)
	{
		// Test both directions out to the visitor. An open doorway is
		// fine, a neighbour on the other side of a thin wall is not.
		FCollisionQueryParams Query(TEXT("StreetTalk"), true, &A);
		Query.AddIgnoredActor(&B);
		Query.AddIgnoredActor(&Guest);
		const FVector Eye = Guest.InteractionHeadCm();
		const FVector Left = A.TalkPoint();
		const FVector Right = B.TalkPoint();
		const UWorld* World = Guest.GetWorld();
		return !World->LineTraceTestByChannel(Left, Right, ECC_Visibility, Query)
			&& !World->LineTraceTestByChannel(Eye, Left, ECC_Visibility, Query)
			&& !World->LineTraceTestByChannel(Eye, Right, ECC_Visibility, Query);
	}

	uint32 StreetSeed(const ASpaceNpc& A, const ASpaceNpc& B, int32 Day)
	{
		// Independent of overlap enumeration order and streaming order.
		const uint32 First = GetTypeHash(A.Name());
		const uint32 Second = GetTypeHash(B.Name());
		return HashCombineFast(HashCombineFast(FMath::Min(First, Second), FMath::Max(First, Second)), GetTypeHash(Day));
	}

	int32 ChooseTopic(EPlace Place, uint32 Heard, uint32 Seed)
	{
		static_assert(SpaceStreet::TopicCount < 32);
		for (int32 Preference = 0; Preference < 2; ++Preference)
		{
			const EPlace Desired = Preference ? EPlace::Commons : Place;
			for (int32 Offset = 0; Offset < SpaceStreet::TopicCount; ++Offset)
			{
				const int32 Index = static_cast<int32>((Seed + Offset) % SpaceStreet::TopicCount);
				if (!(Heard & (1u << Index)) && SpaceStreet::Stories[Index].Place == Desired) { return Index; }
			}
		}
		return INDEX_NONE;
	}
}

bool ASpaceNpc::CanPauseForTalk() const
{
	if (!CanConverse() || bInDialogue || OnNeighbourWalk() || OnDayTrip() || bCrew || !Site || !HasAppearance() || bFighter ||
		Mood != EMood::Calm || CounterMotion.Active || IsOutWithPlayer()) { return false; }
	// Staff with their hands full and patrons between two seats are
	// in the middle of an action. Let them finish before soliciting them.
	if (bHasSmartClaim)
	{
		return IsArrivedAtSmartSlot() && (IsSeated() ||
			(!ActiveSmartClaim.bHasHandIK && !ActiveSmartClaim.bHasSeatHip));
	}
	return IsCalmAndStationary() || (ChatWith.IsValid() && Errand == EErrand::Chat && bThere);
}

bool ASpaceNpc::WatchNeighbour(ASpaceNpc* Other)
{
	if (!Other || Other == this || !CanPauseForTalk() || InStreetTalk()) { return false; }
	StreetPeer = Other;
	ReplyMood = ESpaceConversationMood::Neutral;
	ReplyLength = ReplyElapsed = ListenerResponse = 0.f;
	return true;
}

float ASpaceNpc::PlayStreetLine(const FString& Line, const bool bQuestion)
{
	if (!InStreetTalk() || bInDialogue) { return 0.f; }
	ReplyGesture = bQuestion ? ESpaceConversationGesture::ExplainHands : ESpaceConversationGesture::NodAgree;
	ReplyMood = bQuestion ? ESpaceConversationMood::Neutral : ESpaceConversationMood::Cheerful;
	PrepareSpeech(Line, true);
	return ReplyLength;
}

void ASpaceNpc::EndStreetTalk()
{
	if (!StreetPeer.IsValid() && !StreetPeer.IsStale()) { return; }
	StreetPeer.Reset();
	ListenerResponse = 0.f;
	if (bInDialogue) { return; }
	SpaceVoice::Silence(ReplyVoice);
	Delivery.Reset();
	ReplyLength = ReplyElapsed = 0.f;
	SpeechBeats.Reset();
	SpeechForm.Reset();
}

void FSpaceStreetTalk::End(bool bRemember)
{
	if (!Active()) { return; }
	if (bRemember && Turn.KnowsBoth() && Pair[0].IsValid() && Pair[1].IsValid())
	{
		Recent[0] = Pair[0];
		Recent[1] = Pair[1];
		RecentTopic = Topic;
		Recall = 52.;
	}
	for (auto& Weak : Pair)
	{
		if (auto* Person = Weak.Get()) { Person->EndStreetTalk(); }
		Weak.Reset();
	}
	if (Turn.KnowsBoth()) { HeardMask |= (1u << Topic); }
	FindIn = Turn.KnowsBoth() ? 28. + (Serial*17u)%21u : 4.;
	CheckIn = 0.;
	Topic = INDEX_NONE;
	Turn = {};
}

bool FSpaceStreetTalk::Find(ASpaceCharacter& Guest, const FSpaceFactions& Politics, int32 Day)
{
	const auto Eye = Guest.InteractionHeadCm();
	TArray<FOverlapResult> Nearby;
	Guest.GetWorld()->OverlapMultiByObjectType(Nearby, Eye, FQuat::Identity,
		FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(795.f));
	TArray<ASpaceNpc*, TInlineAllocator<16>> Residents;
	for (const auto& Hit : Nearby)
	{
		auto* Person = Cast<ASpaceNpc>(Hit.GetActor());
		if (!Person || !Person->CanPauseForTalk() || Person->InStreetTalk()) { continue; }
		const auto* Card = Politics.Person(Person->Person());
		if (Card && (Card->StreetDay == Day || !Card->bAlive || Card->bPrisoner)) { continue; }
		Residents.AddUnique(Person);
	}
	double Best = 1.e6;
	ASpaceNpc* A = nullptr;
	ASpaceNpc* B = nullptr;
	for (int32 I = 0; I < Residents.Num(); ++I)
	{
		auto& Left = *Residents[I];
		const auto* Site = Left.BelongsTo();
		const auto* Table = Site->Conversations().FindGroupForNpc(Left.GetSmartClaimantId());
		for (int32 J = I+1; J < Residents.Num(); ++J)
		{
			auto& Right = *Residents[J];
			if (Right.BelongsTo() != Site || (Left.Person() >= 0 && Left.Person() == Right.Person())) { continue; }
			const FVector Way = Right.GetActorLocation()-Left.GetActorLocation();
			if (Way.SizeSquared() > 336.*336.) { continue; }
			const double D1 = FVector::Dist(Eye, Left.GetActorLocation());
			const double D2 = FVector::Dist(Eye, Right.GetActorLocation());
			const FVector Direction = FVector::VectorPlaneProject(Way, Left.GetActorUpVector()).GetSafeNormal();
			const bool bTogether = Table && Table == Site->Conversations().FindGroupForNpc(Right.GetSmartClaimantId());
			const double Cost = SpaceStreet::PairCost(FMath::Min(D1,D2), FMath::Max(D1,D2), Way.Size(),
				Way.Dot(Left.GetActorUpVector()), Direction.Dot(Left.GetActorForwardVector()),
				-Direction.Dot(Right.GetActorForwardVector()), Left.HasActiveSmartClaim() || Left.IsSeated(),
				Right.HasActiveSmartClaim() || Right.IsSeated(), bTogether);
			if (Cost < 0. || Cost >= Best || !ShareRoom(Left, Right, Guest)) { continue; }
			Best = Cost;
			A = &Left;
			B = &Right;
		}
	}
	if (!A || !B) { return false; }
	if (GetTypeHash(A->Name()) > GetTypeHash(B->Name())) { Swap(A, B); }
	const uint32 Seed = StreetSeed(*A,*B,Day);
	const int32 Story = ChooseTopic(StreetPlace(*A), HeardMask, Seed);
	if (Story == INDEX_NONE || !A->WatchNeighbour(B)) { return false; }
	if (!B->WatchNeighbour(A)) { A->EndStreetTalk(); return false; }
	Pair[0] = A;
	Pair[1] = B;
	Topic = Story;
	Turn = {};
	bClear = true;
	++Serial;
	UE_LOG(LogTemp, Display, TEXT("[street] subject=%d pair=%s and %s distance=%.0f cm"),
		Topic, *A->Name(), *B->Name(), FVector::Distance(A->GetActorLocation(), B->GetActorLocation()));
	return true;
}

void FSpaceStreetTalk::Step(ASpaceCharacter& Guest, const FSpaceFactions& Politics, int32 Day, float Dt)
{
	if (!Active())
	{
		FindIn -= Dt;
		QuietTime += Dt;
		if (FindIn > 0. || Guest.GetVelocity().SizeSquared() > 360.*360.) { return; }
		FindIn = .66;
		if (QuietTime > 270.) { HeardMask = 0; QuietTime = 0.; }
		if (!Find(Guest, Politics, Day)) { return; }
	}
	ASpaceNpc* A = Pair[0].Get();
	ASpaceNpc* B = Pair[1].Get();
	if (!A || !B || !A->CanPauseForTalk() || !B->CanPauseForTalk() || !A->InStreetTalk() || !B->InStreetTalk() ||
		FVector::DistSquared(A->GetActorLocation(), B->GetActorLocation()) > 380.*380.)
	{
		End(false);
		return;
	}
	CheckIn -= Dt;
	if (CheckIn <= 0.)
	{
		CheckIn = .145;
		bClear = ShareRoom(*A, *B, Guest);
		Distance = FVector::Distance(Guest.InteractionHeadCm(), (A->TalkPoint()+B->TalkPoint())*.5);
	}
	if (Distance > 854. || !Turn.Visible(bClear,Dt)) { End(false); return; }
	if (Turn.Advance(Dt))
	{
		const FString Line(SpaceStreet::Stories[Topic].Lines[Turn.Line]);
		ASpaceNpc* Speaker = Pair[Turn.Speaker()].Get();
		Turn.Length = Speaker->PlayStreetLine(Line, Line.EndsWith(TEXT("?")));
		UE_LOG(LogTemp, Display, TEXT("[street] subject=%d turn=%d voice=%d duration=%.2f"),
			Topic, Turn.Line, Speaker->HasTimedVoice() ? 1 : 0, Turn.Length);
	}
	A->RespondToNeighbour(Turn.Speaker() == 1 ? Turn.Response() : 0.);
	B->RespondToNeighbour(Turn.Speaker() == 0 ? Turn.Response() : 0.);
	if (Turn.Finished) { End(true); }
}


void ASpaceGameMode::TickStreetTalk(const float Dt)
{
	static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("NoStreetTalk"));
	if (CrewWatch && Ship && Dt > 0.f)
	{
		CrewWatch->Talk.Step(*Ship, Dt);
		// The fight outside, called by whoever's business it is, when nothing aboard is being called.
		if (CallClock <= 0. && Walker && Walker->HeardFresh() <= 0. && CrewWatch->Calls.Step(*Ship, CompanyAboard(), Dt))
		{
			CrewCalls(CrewWatch->Calls.From, CrewWatch->Calls.Words, 1.5);
		}
	}
	if (bOff || Dt <= 0.f) { return; }
	if (!StreetTalk) { StreetTalk = MakeShared<FSpaceStreetTalk>(); }
	auto& Talk = *StreetTalk;
	Talk.Recall = FMath::Max(0., Talk.Recall - Dt);
	if (!Walker || Walker->IsDown() || Walker->IsAboard() || Walker->IsRiding() ||
		Walker->IsSeatedInShip() || Walker->IsAiming() || MenuStack.IsOpen() || Dialogue.Speaker.IsValid())
	{
		Talk.End(false);
		return;
	}
	Talk.Step(*Walker, Factions, Economy.Day(), Dt);
}

void ASpaceGameMode::JoinStreetTalk(ASpaceNpc* Speaker)
{
	if (!StreetTalk) { return; }
	auto& Talk = *StreetTalk;
	Talk.End(true);
	if (Talk.Recall <= 0. || Talk.RecentTopic == INDEX_NONE) { return; }
	for (int32 I = 0; I < 2; ++I)
	{
		if (Talk.Recent[I].Get() == Speaker && Talk.Recent[1-I].IsValid())
		{
			Dialogue.StreetTopic = Talk.RecentTopic;
			Dialogue.StreetSide = I;
			Dialogue.Neighbour = Talk.Recent[1-I];
			break;
		}
	}
}

void ASpaceGameMode::AskAboutStreetTalk(FSpaceMenuPage& Page)
{
	const int32 Case = Dialogue.StreetTopic;
	if (Case < 0 || Case >= SpaceStreet::TopicCount || !Dialogue.Neighbour.IsValid()) { return; }
	Page.Add(SpaceStreet::Stories[Case].Question, FString(), TEXT("JOIN IN")).Act = [this, Case]()
	{
		if (Dialogue.StreetTopic != Case) { return; }
		Dialogue.bChoosingSide = true;
		Respond(SpaceStreet::Stories[Case].Invitation, true, true);
	};
}

bool ASpaceGameMode::StreetVotePage(FSpaceMenuPage& Page)
{
	const int32 Case = Dialogue.StreetTopic;
	if (!Dialogue.bChoosingSide || Case < 0 || Case >= SpaceStreet::TopicCount) { return false; }
	const int32 Side = Dialogue.StreetSide;
	const auto& Story = SpaceStreet::Stories[Case];
	for (int32 Choice = 0; Choice < 2; ++Choice)
	{
		Page.Add(Story.Votes[Choice].Choice).Act = [this, Side, Case, Choice]()
		{
			auto* Local = Dialogue.Speaker.Get();
			auto* Other = Dialogue.Neighbour.Get();
			if (!Local || Dialogue.StreetTopic != Case || Side < 0 || Side > 1) { return; }
			Dialogue.StreetTopic = INDEX_NONE;
			Dialogue.bChoosingSide = false;
			Dialogue.Neighbour.Reset();
			if (StreetTalk) { StreetTalk->Recall = 0.; }
			ASpaceNpc* Chosen = Side == Choice ? Local : Other;
			ASpaceNpc* Heard = Side == Choice ? Other : Local;
			const bool bResolved = Other && Other->CanConverse() &&
				Factions.JoinDebate(Chosen->Person(), Heard->Person(), Case, Choice, Economy.Day());
			if (bResolved && Factions.Person(Chosen->Person()))
			{
				Announce(Chosen->Name() + TEXT("   /   Personal regard  +2"));
			}
			Respond(SpaceStreet::Stories[Case].Votes[Choice].Replies[Side], true, Side != Choice);
			UE_LOG(LogTemp, Display, TEXT("[street] subject=%d speaking_to=%d choice=%d remembered=%d"),
				Case, Side, Choice, bResolved?1:0);
		};
	}
	Page.Add(TEXT("I'll leave you to it.")).Act = [this]()
	{
		Dialogue.bChoosingSide = false;
		Respond(TEXT("Fair enough. Anything else?"));
	};
	return true;
}

void SpaceStreetCaption(const FSpacePaint& Paint, const float Width, const FString& Who, const FString& Words, const double Opacity, const float Top)
{
	if (Opacity <= .01) { return; }
	const float Alpha = static_cast<float>(Opacity);
	if (!SpaceFootHud::Prior())
	{
		// (Top is where the helm wants it, over the glass; on foot everything said stands at the foot of the view.)
		SpaceHudArt::Speech(Paint, Width*.5f, Top < 500.f ? Top+63.f : 948.f, Who, Words, Alpha);
		return;
	}
	const float Natural = Paint.Measure(Who, 23.f, FSpacePaint::Bold)+Paint.Measure(Words, 23.f)+30.f;
	const float Scale = FMath::Min(1.f, Width*.86f/Natural);
	const float TextWidth = Natural*Scale;
	const float Left = (Width-TextWidth)*.5f;
	Paint.Rect(Left-18.f,Top-10.f,TextWidth+36.f,23.f*Scale+22.f,FLinearColor(.006f,.012f,.019f,.82f*Alpha));
	const float Occupied = Paint.Measure(Who, 23.f*Scale, FSpacePaint::Bold);
	Paint.Text(Who, Left, Top, 23.f*Scale,
		FLinearColor(.58f,.88f,.89f,Alpha),FSpacePaint::Left,FSpacePaint::Bold);
	Paint.Text(Words, Left+Occupied+30.f*Scale, Top, 23.f*Scale,FLinearColor(.96f,.94f,.87f,Alpha));
}

void ASpaceGameMode::DrawHeardAtHelm(const FSpacePaint& Paint, const float Width) const
{
	// In the seat: above the glass that is being flown by, clear of the sight and of every display under it.
	// From behind the ship nothing stands at the foot of the view, and up there the words lay over the pitch marks.
	if (!Walker || !Ship || !Ship->HasPilot() || MenuStack.IsOpen() || Walker->HeardFresh() <= 0.) { return; }
	SpaceStreetCaption(Paint, Width, Walker->HeardFrom(), Walker->HeardWords(), Walker->HeardFresh(), Ship->IsThirdPersonCamera() && !FParse::Param(FCommandLine::Get(), TEXT("PriorFlightHud")) ? 826.f : 184.f);
}

void ASpaceGameMode::DrawStreetTalk(const FSpacePaint& Paint, float Width) const
{
	if (CrewWatch && Walker) { CrewWatch->Talk.Draw(Paint, Width, Walker->InteractionHeadCm()); }
	if (!StreetTalk || !StreetTalk->Active() || !Walker) { return; }
	const auto& Scene = *StreetTalk;
	const auto& Time = Scene.Turn;
	if (Time.Line < 0 || !Scene.bClear || Scene.Distance > 735.) { return; }
	const ASpaceNpc* Speaker = Scene.Pair[Time.Speaker()].Get();
	if (!Speaker) { return; }
	const double Opacity = FMath::SmoothStep(0., .10, Time.Elapsed) *
		(1.-FMath::SmoothStep(Time.Length, Time.Length+.18, Time.Elapsed)) *
		(1.-FMath::SmoothStep(545., 735., Scene.Distance));
	SpaceStreetCaption(Paint, Width, Speaker->Name(), SpaceStreet::Stories[Scene.Topic].Lines[Time.Line], Opacity);
}

