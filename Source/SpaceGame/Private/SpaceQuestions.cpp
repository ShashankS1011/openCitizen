#include "SpaceGameMode.h"

#include "SpaceCharacter.h"
#include "SpaceHandSpeech.h"
#include "SpaceShiftVoices.h"
#include "SpaceSite.h"

namespace
{
	using namespace SpaceHandGame;
	const SpaceHandSpeech::FConfession& OffShift(const ASpaceNpc& Speaker)
	{
		namespace Lines=SpaceHandSpeech;
		const auto& Story=SpaceStories::ForResident(Speaker);
		for (const auto& Person:Lines::Personal)
		{
			if (Person.Story==&Story) { return Person.Words; }
		}
		const FString& Role=Speaker.Trade();
		if (Role==TEXT("dock_master")) { return Lines::Dispatch; }
		if (Role==TEXT("mechanic") || Role==TEXT("engineer")) { return Lines::Workshop; }
		if (Role==TEXT("merchant") || Role==TEXT("trader")) { return Lines::Market; }
		if (Role==TEXT("scientist")) { return Lines::Research; }
		if (Role==TEXT("barkeep") || Role==TEXT("bartender") || Role==TEXT("barista")) { return Lines::Service; }
		const int32 Place=Speaker.HomePlace();
		if (Place==FSpaceSystem::Kharis) { return Lines::Desert; }
		if (Place==FSpaceSystem::Station || Place==FSpaceSystem::Anchorage) { return Lines::Station; }
		const uint32 Which=Speaker.SpeakerSeed()%(1u+UE_ARRAY_COUNT(Lines::Local));
		return Which ? Lines::Local[Which-1] : Lines::Neighbours;
	}

	const TCHAR* ResultLine(const FMatch& Play)
	{
		namespace Lines=SpaceHandSpeech;
		if (Play.Decided())
		{
			const auto Lead=Play.Lead();
			if (Lead==EResult::Even) { return Lines::Draw; }
			return Lead==EResult::Pilot ? Lines::Asked[Play.State%2u] : Lines::AskYou;
		}
		const auto Result=Compare(Play.Mine,Play.Theirs);
		const int32 I=(Play.State>>17u)%3u;
		return Result==EResult::Even ? Lines::Tied[I] : Result==EResult::Pilot ? Lines::Lost[I] : Lines::Won[I];
	}
}

bool ASpaceNpc::CanOfferLeftHand() const
{
	// Use only props fitted to the right wrist without a second grip.
	// A hot drink, a load or a tool already in use needs undivided attention.
	static const FName Pad(TEXT("prop_datapad")),Board(TEXT("prop_clipboard"));
	static const FName Spanner(TEXT("prop_wrench_tool")),Spare(TEXT("prop_wrench"));
	static const FName Grip(TEXT("HandGrip_R")),Wrist(TEXT("hand_r"));
	if (ActiveHeldPropAttachSocket!=Grip && ActiveHeldPropAttachSocket!=Wrist) { return false; }
	// A seated reader can keep the tablet in the right hand throughout
	// a reply. Keep both hands reserved while working at a fixture.
	const bool Reading=ActiveHeldPropId==Pad || ActiveHeldPropId==Board;
	if (IsArrivedAtSmartSlot()) { return IsSeated() && Reading; }
	return Reading || ActiveHeldPropId==Spanner || ActiveHeldPropId==Spare;
}

bool ASpaceGameMode::CanPlayHands(const ASpaceNpc& Speaker) const
{
	if (!Walker || !Speaker.CanConverse() || Speaker.IsFighter() || Speaker.IsStreetcarDriver()
		|| Speaker.OnDayTrip() || Speaker.Leading() || (!Speaker.GetActiveHeldPropId().IsNone() && !Speaker.CanOfferLeftHand())
		|| (Dialogue.Hands.Active() && !Dialogue.Hands.Left && !Speaker.GetActiveHeldPropId().IsNone())
		|| (Speaker.IsArrivedAtSmartSlot() && !Speaker.IsSeated() && !Speaker.IsWorkingTill()) || Walker->IsCarrying()
		|| Walker->IsInSmartObjectSlot() || Walker->IsTraversing() || Walker->IsInTacticalCover()
		|| Walker->Held()!=ESpaceItem::Hands || Walker->Drink().bOut || Walker->IsRiding() || Walker->IsSeatedInShip())
	{
		return false;
	}
	const auto* Contact=Factions.Person(Speaker.Person());
	return Contact && Factions.AttitudeTier(*Contact)>=ESpaceStanding::Neutral &&
		FVector::DistSquared(Speaker.GetActorLocation(),Walker->GetActorLocation())<FMath::Square(350.);
}

SpaceHandGame::FThrow ASpaceGameMode::HandThrow(const AActor* Actor, FVector& ToPartnerCm) const
{
	ToPartnerCm=FVector::ZeroVector;
	if (!Actor || !Walker || Dialogue.Hands.Phase!=EPhase::Count || !Dialogue.Speaker.IsValid()) { return {}; }
	const bool Pilot=Actor==Walker;
	if (!Pilot && Actor!=Dialogue.Speaker.Get()) { return {}; }
	ToPartnerCm=(Pilot ? Dialogue.Speaker->GetActorLocation() : Walker->GetActorLocation())-Actor->GetActorLocation();
	static const bool Prior=FParse::Param(FCommandLine::Get(),TEXT("PriorLowGlove"));
	auto Throw=Dialogue.Hands.Action(Pilot);
	Throw.LowGlove=Prior;
	return Throw;
}

void ASpaceGameMode::OfferHands(FSpaceMenuPage& Page)
{
	const ASpaceNpc* Speaker=Dialogue.Speaker.Get();
	if (!Speaker || !CanPlayHands(*Speaker)) { return; }
	const auto* Contact=Factions.Person(Speaker->Person());
	if (!Contact) { return; }
	const bool Rematch=Contact->Questions.Valid();
	// Staff often have to open a conversation with a reservation or
	// delivery. A customer can still return to yesterday's question.
	if (Dialogue.bStory && Rematch && !Contact->Questions.Told && Contact->Questions.Day<Economy.Day())
	{
		Page.Add(TEXT("Been thinking about our last game?")).Act=[this]()
		{
			const auto* Other=Dialogue.Speaker.Get();
			auto* Person=Other ? Factions.Person(Other->Person()) : nullptr;
			if (!Person || !Person->Questions.Valid() || Person->Questions.Told || Person->Questions.Day>=Economy.Day()) { return; }
			Person->Questions.Told=true;
			Dialogue.bStory=false;
			Respond(SpaceHandSpeech::Recall[Person->Questions.Topic],true,true);
		};
	}
	Page.Add(Rematch ? TEXT("Rock, paper, scissors. Rematch?") : TEXT("Rock, paper, scissors for a question?"),
		{},TEXT("PLAY")).Act=[this]()
	{
		const ASpaceNpc* Partner=Dialogue.Speaker.Get();
		if (!Partner || !CanPlayHands(*Partner)) { return; }
		const auto* Other=Factions.Person(Partner->Person());
		if (!Other) { return; }
		Dialogue.bStory=false;
		const uint32 Key=HashCombineFast(Partner->SpeakerSeed(),HashCombineFast(
			uint32(Economy.Day()),uint32(Other->Visits+Other->Questions.Played)));
		Dialogue.Hands.Begin(Key,Partner->CanOfferLeftHand());
		Respond(Other->Questions.Valid() ? SpaceHandSpeech::Again[Key%2u] : SpaceHandSpeech::Invite[Key%3u],true);
	};
}

void ASpaceGameMode::HandsPage(FSpaceMenuPage& Page)
{
	const FMatch& Match=Dialogue.Hands;
	const FString Score=FString::Printf(TEXT("YOU  %d    /    %s  %d"),Match.Pilot,*Page.Title.ToUpper(),Match.Resident);
	Page.Subtitle=Score;
	if (Match.Phase==EPhase::Count)
	{
		// The same hands-clear layout as a drink handover. There are no
		// live menu actions while the two hands are making their signs.
		Page.bHandingOver=true;
		Page.Replay={};
		const TCHAR* Names[]={TEXT("ROCK"),TEXT("PAPER"),TEXT("SCISSORS")};
		Page.Title=Match.Scored ? FString::Printf(TEXT("%s    %s      /      %s    %s"),
			TEXT("YOU"),Names[int(Match.Mine)],*Page.Title.ToUpper(),Names[int(Match.Theirs)]) : Score;
		return;
	}
	if (Match.Phase==EPhase::Choose)
	{
		const TCHAR* Signs[]={TEXT("Rock"),TEXT("Paper"),TEXT("Scissors")};
		for (int32 I=0;I<3;++I)
		{
			Page.Add(Signs[I]).Act=[this,I]()
			{
				if (Dialogue.Hands.Choose(I)) { Respond(SpaceHandSpeech::Beat,true); }
			};
		}
	}
	else if (Match.Phase==EPhase::Ask)
	{
		Page.Add(TEXT("What's the first place you remember?")).Act=[this](){ HandsAnswer(0); };
		Page.Add(TEXT("What would you do over?")).Act=[this](){ HandsAnswer(1); };
	}
	else if (Match.Phase==EPhase::Answer)
	{
		Page.Add(TEXT("I'm trying to get home.")).Act=[this](){ HandsAnswer(0); };
		Page.Add(TEXT("My crew. I like being up there with them.")).Act=[this](){ HandsAnswer(1); };
		Page.Add(TEXT("There's always somewhere I haven't been.")).Act=[this](){ HandsAnswer(2); };
	}
	else
	{
		OfferHands(Page);
	}
	const bool Finished=Match.Phase==EPhase::Finished;
	Page.Add(Finished ? TEXT("Good game. Let's talk about something else.") :
		Match.Phase==EPhase::Choose ? TEXT("Let's call it there.") : TEXT("Can we leave that one?")).Act=[this]()
	{
		const bool Answer=Dialogue.Hands.Phase==EPhase::Answer;
		Dialogue.Hands={};
		Respond(Answer ? SpaceHandSpeech::NeverMind : SpaceHandSpeech::Left,true);
	};
}

void ASpaceGameMode::HandsTick(float DeltaSeconds)
{
	auto* Partner=Dialogue.Speaker.Get();
	if (!Partner || !CanPlayHands(*Partner))
	{
		Dialogue.Hands={};
		if (Partner) { Respond(SpaceHandSpeech::Left,true); }
		MenuStack.Refresh();
		return;
	}
	const auto Event=Dialogue.Hands.Advance(DeltaSeconds);
	if (Event==FMatch::EEvent::Result) { Respond(ResultLine(Dialogue.Hands),true); }
	if (Event!=FMatch::EEvent::None) { MenuStack.Refresh(); }
}

void ASpaceGameMode::HandsAnswer(int32 Choice)
{
	const auto* Partner=Dialogue.Speaker.Get();
	if (!Partner || !CanPlayHands(*Partner)) { return; }
	const int32 Id=Partner->Person();
	auto* Person=Factions.Person(Id);
	if (!Person) { return; }
	auto& Memory=Person->Questions;
	const int32 Today=Economy.Day();
	const bool First=Memory.Day<Today;
	if (!Memory.Remember(Dialogue.Hands,Choice,Today)) { return; }
	const auto& Story=OffShift(*Partner);
	const TCHAR* Line=Memory.Topic==0 ? Story.First : Memory.Topic==1 ? Story.Again :
		SpaceHandSpeech::Answer[Memory.Topic-2];
	Dialogue.Hands.Phase=EPhase::Finished;
	if (First)
	{
		Factions.Regard(Id,2);
		Announce(Person->Name+TEXT("   /   Personal regard  +2"));
	}
	Respond(Line,true,true);
}
