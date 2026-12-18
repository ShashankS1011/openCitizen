#include "SpaceGameMode.h"

#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "SpaceCallPhrases.h"
#include "SpaceDayTripLines.h"
#include "SpaceShip.h"
#include "SpaceCharacter.h"
#include "SpacePaint.h"
#include "SpaceSite.h"
#include "SpaceUi.h"
#include "SpaceVoice.h"

// No actor references in the address book. The same person can answer
// from a port we have left, and a visit needs a real, reachable body.
struct FSpacePersonalCall
{
	int32 Id = INDEX_NONE;
	uint32 Seed = 0;
	TWeakObjectPtr<UAudioComponent> Voice;
	TArray<float> Meter;
	float Length = 0.f;
	double Began = 0.;
	double Connected = 0.;
	FString Line;
	FString Label;
	FString Note;
	bool bShowPrint = false;

	void Say(UObject* Context, const FSpacePerson& Who, const TCHAR* Words,
		FString Heading = {}, FString Detail = {})
	{
		Line = Words;
		Label = MoveTemp(Heading);
		Note = MoveTemp(Detail);
		SpaceVoice::Receive(Context,Line,Who.CallSeed,Who.bCallUpper,Meter,Length,Voice);
		Began = FPlatformTime::Seconds();
	}

	void Draw(const FSpacePaint& P, float X, float Y, float W, float H) const
	{
		using namespace SpaceUi;
		using FP = FSpacePaint;
		const double Now = FPlatformTime::Seconds();
		const int32 Age = FMath::FloorToInt(Now - Connected);
		const float At = Length > 0.f ? FMath::Clamp(float(Now-Began)/Length, 0.f, 1.f) : 0.f;
		X += 18.f;
		Y += 20.f;
		W -= 36.f;
		P.Disc(X+5.f,Y+12.f,5.f,Green);
		SpaceUi::Label(P, TEXT("Direct line"), X+22.f,Y,17.f,Glass);
		P.Text(FString::Printf(TEXT("%02d:%02d"),Age/60,Age%60), X+W,Y,18.f,InkDim,FP::Right,FP::Mono);
		Y += 54.f;
		P.Rect(X,Y,W,108.f,Fade(Glass,.045f));
		const int32 Bars = FMath::Max(16,FMath::FloorToInt(W/6.f));
		const float Step = W/float(Bars);
		for (int32 I = 0; I < Bars; ++I)
		{
			float Power = 0.f;
			for (int32 J = I*Meter.Num()/Bars; J < (I+1)*Meter.Num()/Bars; ++J)
			{
				Power = FMath::Max(Power, Meter[J]);
			}
			const float Wave = 1.25f + Power*42.f;
			const float Centre = (I+.5f)/float(Bars);
			P.Rect(X+I*Step+1.f, Y+54.f-Wave, Step-2.f, Wave*2.f,
				Centre < At ? Glass : Fade(Glass,.29f));
		}
		if (At > 0.f && At < 1.f) { P.Rect(X+At*W,Y+3.f,2.f,102.f,Amber); }
		Y += 151.f;
		SpaceUi::Label(P, TEXT("Incoming"), X,Y,16.f,GlassDim);
		Wrapped(P,Line,X,Y+38.f,W,W < 390.f ? 22.f : 26.f,Ink,1.32f,FP::Regular,7);
		if (!Note.IsEmpty())
		{
			Y += FMath::Min(302.f,H-394.f);
			P.Rect(X,Y,W,1.f,GlassFaint);
			SpaceUi::Label(P,Label,X,Y+30.f,17.f,Amber);
			Wrapped(P,Note,X,Y+74.f,W,21.f,Ink,1.34f,FP::Regular,6);
		}
	}
};

bool ASpaceGameMode::CanExchangeLine(const FSpacePerson& Who, const ASpaceNpc& With) const
{
	return Who.CallDay == INDEX_NONE && Who.Spot >= 0 && Who.bAlive && !Who.bPrisoner &&
		With.Person() == Who.Id && With.CanConverse() && With.BelongsTo() && !With.IsStreetcarDriver() &&
		!Dialogue.bCrew && Factions.AttitudeTier(Who) >= ESpaceStanding::Neutral &&
		(Dialogue.bIntroduced || Dialogue.WalkOffer || Who.StoryAnswer >= 0 || Who.StreetDay >= 0 ||
		 Who.LastFavourDay >= 0);
}

void ASpaceGameMode::OfferDirectLine(FSpaceMenuPage& Page)
{
	const auto* Speaker = Dialogue.Speaker.Get();
	const auto* Person = Speaker ? Factions.Person(Speaker->Person()) : nullptr;
	if (!Person || !CanExchangeLine(*Person,*Speaker)) { return; }
	Page.Add(TEXT("Could we exchange call signs?"),FString(),TEXT("CONTACTS")).Act = [this, Id=Person->Id]()
	{
		const auto* Local = Dialogue.Speaker.Get();
		auto* Who = Factions.Person(Id);
		if (!Who || !Local || !CanExchangeLine(*Who,*Local)) { return; }
		Who->CallDay = Economy.Day();
		Who->CallSeed = Local->SpeakerSeed();
		Who->bCallUpper = Local->UpperVoice();
		Who->CallWork = Local->Job();
		Who->CallPort = Local->BelongsTo()->GetSiteTitle();
		if (Who->CallPort.IsEmpty()) { Who->CallPort = Spoken(Who->Place); }
		Dialogue.About = TEXT("SAVED   /   I   CONTACTS");
		Respond(SpaceCalls::Exchange[Who->Seed % UE_ARRAY_COUNT(SpaceCalls::Exchange)], true);
	};
}

ASpaceNpc* ASpaceGameMode::InvitedGuest(const int32 Id) const
{
	auto* Friend = FlightGuest.Get();
	return Friend && Friend->Person()==Id && Friend->OnDayTrip() ? Friend : nullptr;
}

bool ASpaceGameMode::CanInviteForFlight(const ASpaceNpc& Local) const
{
	if (!Ship || !Walker || !Ship->HasWyvernRefit() || !Ship->IsLanded() || Walker->IsDown() ||
		Local.OnDayTrip() || !Local.CanConverse() || !Local.BelongsTo() || !Local.CanLeavePost()) { return false; }
	// Only permanent residents can leave the currently streamed area.
	const ASpaceSite* Port = Local.BelongsTo();
	const bool bHomeSite = Port == Outpost || Port == City || Port == Station || Port == Anchorage ||
		Port == Base || Port == Claim;
	return bHomeSite && DockedPlace() == Local.HomePlace() && Port->Folk().Contains(&Local) &&
		FVector::DistSquared(Local.FloorPoint(), Ship->GetActorLocation()) < 17500.*17500.;
}

void ASpaceGameMode::ReturnedFromFlight(ASpaceNpc& Who, const double MaximumM)
{
	if (FlightGuest.Get() != &Who) { return; }
	auto* Friend = Factions.Person(Who.Person());
	if (!Friend || !Friend->bAlive || Friend->CallDay<0 || Friend->CallSeed!=Who.SpeakerSeed()) { return; }
	const bool bNewDay = Friend->LastFlightDay < Economy.Day();
	Friend->HighestFlightM = FMath::Max(Friend->HighestFlightM,FMath::RoundToInt(FMath::Clamp(MaximumM,0.,1.e9)));
	Friend->LastFlightDay = Economy.Day();
	FileFlightPicture(*Friend);
	if (bNewDay) { Factions.Regard(Friend->Id,3); }
	Announce(FString::Printf(TEXT("%s    /    BACK HOME    /    %s"),*Who.Name().ToUpper(),
		bNewDay ? TEXT("PERSONAL REGARD +3") : TEXT("FLIGHT LOG UPDATED")));
}

bool ASpaceGameMode::TakesCalls(const FSpacePerson& Who) const
{
	if (Who.CallDay >= 0 && Who.bAlive && !Who.bPrisoner && InvitedGuest(Who.Id)) { return true; }
	return Who.CallDay >= 0 && Who.Spot >= 0 && Who.bAlive && !Who.bPrisoner &&
		!IsAlarmed(Who.Place) && Factions.AttitudeTier(Who) >= ESpaceStanding::Neutral;
}

ASpaceNpc* ASpaceGameMode::NearbyContact(const int32 Id) const
{
	if (!Walker || Walker->IsDown() || Walker->IsAboard() || Walker->IsRiding()) { return nullptr; }
	for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
	{
		if (It->Person() == Id && It->BelongsTo() && It->CanConverse() &&
			FVector::DistSquared(It->GetActorLocation(), Walker->GetActorLocation()) < 125000.*125000.) { return *It; }
	}
	return nullptr;
}

void ASpaceGameMode::ContactsPage(FSpaceMenuPage& Page)
{
	using namespace SpaceUi;
	Page.Glyph = TEXT("crew");
	Page.Subtitle = TEXT("Personal lines   /   Select a name to call");
	TSet<int32> Here;
	if (Walker && !Walker->IsAboard() && !Walker->IsRiding())
	{
		for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
		{
			if (It->Person() >= 0 && It->CanConverse() && It->BelongsTo() &&
				FVector::DistSquared(It->GetActorLocation(), Walker->GetActorLocation()) < 125000.*125000.)
			{
				Here.Add(It->Person());
			}
		}
	}
	TArray<const FSpacePerson*> List;
	for (const auto& Who : Factions.People())
	{
		if (Who.CallDay >= 0 && Who.Spot >= 0 && Who.bAlive) { List.Add(&Who); }
	}
	List.Sort([&Here](const FSpacePerson& A, const FSpacePerson& B)
	{
		const bool bA = Here.Contains(A.Id), bB = Here.Contains(B.Id);
		if (bA != bB) { return bA; }
		if (A.CallPort != B.CallPort) { return A.CallPort < B.CallPort; }
		return A.Name < B.Name;
	});
	if (List.IsEmpty())
	{
		Page.Heading(TEXT("No personal lines"));
		auto& Row = Page.Add(TEXT("Meeting people"));
		Row.Detail.Title = TEXT("Exchange call signs");
		Row.Detail.Glyph = TEXT("crew");
		Row.Detail.Kind = TEXT("Contacts");
		Row.Detail.Body = TEXT("Ask a resident what keeps them here. Listen to their story or let them introduce you to a neighbour. After you exchange call signs, you can reach them here.");
		return;
	}
	Page.Heading(TEXT("Name"),TEXT("Port"),TEXT("Line"));
	for (const auto* Who : List)
	{
		const bool bOn = TakesCalls(*Who);
		const bool bHere = Here.Contains(Who->Id);
		const auto* Friend = InvitedGuest(Who->Id);
		auto& Row = Page.Add(Who->Name, Who->CallPort, Friend ? Friend->TripStatus() :
			FString(!bOn ? TEXT("OFFLINE") : bHere ? TEXT("NEARBY") : TEXT("CALL")));
		Row.Colour = !bOn ? InkDim : bHere ? Green : Glass;
		Row.Detail.Title = Who->Name;
		Row.Detail.Kind = Who->CallWork;
		Row.Detail.Glyph = TEXT("crew");
		Row.Detail.Body = !bOn ? TEXT("This contact is unavailable.") :
			bHere ? TEXT("Ask for directions or arrange to meet. A neighbour on duty may need to stay at their post.") :
			TEXT("Ask after them, check the local job board or get a market tip.");
		if (Friend)
		{
			Row.Detail.Body = TEXT("A guest on your Wyvern. Bring them back to their original port and lower the ramp. They will remember the trip.");
		}
		else if (bHere && bOn && Ship && Ship->HasWyvernRefit())
		{
			Row.Detail.Body += TEXT(" Invite an off-duty friend up for a flight when the ramp is down.");
		}
		if (Who->LastFlightDay >= 0)
		{
			Row.Detail.Stat(TEXT("Flight together"),FString::Printf(TEXT("Day %d"),Who->LastFlightDay));
			Row.Detail.Stat(TEXT("Highest point"),FString::Printf(TEXT("%.1f km"),Who->HighestFlightM*.001));
			if (CanSeePicture(Who->Id)) { Row.Detail.Stat(TEXT("Flight album"),TEXT("Call to view")); }
		}
		Row.Detail.Stat(TEXT("Port"),Who->CallPort);
		Row.Detail.Stat(TEXT("Added"),FString::Printf(TEXT("Day %d"),Who->CallDay));
		Row.Detail.Stat(TEXT("Standing"),FSpaceFactions::StandingName(Factions.AttitudeTier(*Who)));
		if (bOn) { Row.Act = [this, Id=Who->Id]() { CallPerson(Id); }; }
	}
}


void ASpaceGameMode::CallPerson(const int32 Id)
{
	const auto* Who = Factions.Person(Id);
	if (!Who || !TakesCalls(*Who)) { return; }
	EndCall();
	PersonalCall = MakeShared<FSpacePersonalCall>();
	PersonalCall->Id = Id;
	PersonalCall->Seed = Who->CallSeed;
	PersonalCall->Connected = FPlatformTime::Seconds();
	AskOnLine(ECallQuestion::Answer);
	MenuStack.Push([this](FSpaceMenuPage& Page) { CallPage(Page); });
}

bool ASpaceGameMode::ListeningToCall(double Pause) const
{
	return PersonalCall && FPlatformTime::Seconds() - PersonalCall->Began < PersonalCall->Length + Pause;
}

bool ASpaceGameMode::ReceivingLine() const
{
	return PersonalCall && PersonalCall->Length > 0.f && PersonalCall->Meter.Num() > 0;
}

void ASpaceGameMode::EndCall()
{
	if (!PersonalCall) { return; }
	SpaceVoice::Silence(PersonalCall->Voice);
	PersonalCall.Reset();
}

void ASpaceGameMode::TickCalls()
{
	if (!PersonalCall) { return; }
	if (!MenuStack.IsOpen() || MenuStack.Page().CallRecipient != PersonalCall->Id)
	{
		EndCall();
		return;
	}
	const auto* Who = Factions.Person(PersonalCall->Id);
	if (!Who || Who->CallSeed != PersonalCall->Seed || !TakesCalls(*Who) || (Walker && Walker->IsDown()))
	{
		EndCall();
		MenuStack.Back();
	}
}

void ASpaceGameMode::CallPage(FSpaceMenuPage& Page)
{
	const auto* Who = PersonalCall ? Factions.Person(PersonalCall->Id) : nullptr;
	if (!Who) { return; }
	Page.CallRecipient = Who->Id;
	Page.Title = Who->Name;
	Page.Subtitle = Who->CallWork + TEXT("    /    ") + Who->CallPort;
	Page.Status = TEXT("CONNECTED");
	Page.Glyph = TEXT("crew");
	Page.Art = [Call=PersonalCall](const FSpacePaint& P, float X, float Y, float W, float H, int32)
	{
		Call->Draw(P,X,Y,W,H);
	};
	auto Ask = [this,&Page](const TCHAR* Question, ECallQuestion Which)
	{
		Page.Add(Question).Act = [this,Which]() { AskOnLine(Which); };
	};
	if (CanSeePicture(Who->Id))
	{
		if (PersonalCall->bShowPrint)
		{
			Page.Subtitle = Who->CallPort + TEXT("    /    FLIGHT ALBUM");
			ShowPicture(Page,Who->Id);
			Page.Add(TEXT("Back to our call")).Act = [this]() { if (PersonalCall) { PersonalCall->bShowPrint = false; } };
			Ask(TEXT("Say that again."),ECallQuestion::SeePrint);
			return;
		}
		Ask(TEXT("Show me the picture from our flight."), ECallQuestion::SeePrint);
	}
	if (auto* Friend = InvitedGuest(Who->Id))
	{
		Page.Status = Friend->TripStatus();
		Page.Heading(TEXT("The other seat"));
		Ask(TEXT("How are you doing?"), ECallQuestion::Flight);
		if (!Friend->WalkingHome() && !PhotoRequested())
		{
			Ask(TEXT("What should we bring back?"), ECallQuestion::Photograph);
		}
		if (!Friend->OnFlightDeck() && !Friend->WalkingHome())
		{
			Ask(TEXT("Come aboard when you get here."),ECallQuestion::ComeAboard);
		}
		if (!Friend->WalkingHome())
		{
			Ask(Friend->InOtherSeat() ? TEXT("Ready to head home?") : TEXT("Let's go another time."),ECallQuestion::Offboard);
		}
		Page.Add(TEXT("Talk to you in a bit."),FString(),TEXT("HANG UP")).Act = [this]() { EndCall(); MenuStack.Back(); };
		return;
	}
	Page.Heading(TEXT("Personal"));
	if (const auto* Local = NearbyContact(Who->Id); Local && CanInviteForFlight(*Local))
	{
		Ask(TEXT("Fancy a flight in the Wyvern?"), ECallQuestion::Fly);
	}
	Ask(TEXT("How's your day going?"),ECallQuestion::Shift);
	Ask(TEXT("Where can I find you?"),ECallQuestion::Where);
	if (const auto* Local = NearbyContact(Who->Id);
		Local && FVector::DistSquared(Local->GetActorLocation(),Walker->GetActorLocation()) <= 5500.*5500.)
	{
		Ask(Local->ComingOver() ? TEXT("Are you on your way?") : TEXT("Can you come over?"),ECallQuestion::Meet);
	}
	Page.Heading(TEXT("Local news"));
	Ask(TEXT("Is there any work going?"),ECallQuestion::Work);
	if (Economy.MarketAt(Who->Place)) { Ask(TEXT("Anything worth hauling?"),ECallQuestion::Market); }
	Page.Add(TEXT("I'll let you go."),FString(),TEXT("HANG UP")).Act = [this]()
	{
		EndCall();
		MenuStack.Back();
	};
}

void ASpaceGameMode::AskOnLine(const ECallQuestion Question)
{
	using namespace SpaceCalls;
	if (!PersonalCall) { return; }
	const auto* Who = Factions.Person(PersonalCall->Id);
	if (!Who || !TakesCalls(*Who) || Who->CallSeed != PersonalCall->Seed) { return; }
	auto Say = [this,Who](const TCHAR* Line, FString Label = {}, FString Note = {})
	{
		PersonalCall->Say(this,*Who,Line,MoveTemp(Label),MoveTemp(Note));
	};
	const int32 Place = Who->Place;
	const uint32 Day = static_cast<uint32>(Economy.Day());
	switch (Question)
	{
	case ECallQuestion::Fly:
	{
		namespace Line = SpaceDayTrip::Lines;
		auto* Local = NearbyContact(Who->Id);
		if (!Local || !CanInviteForFlight(*Local)) { Say(Off); break; }
		const TCHAR* Reply = InviteForFlight(*Local,false);
		if (InvitedGuest(Who->Id)==Local)
		{
			Say(Reply, TEXT("The other seat"),
				TEXT("Meet by the ramp or get in first. Return here and lower the ramp to let your guest off."));
		}
		else if (FCString::Strcmp(Reply,Line::Ramp)==0)
		{
			Say(Reply,TEXT("Getting aboard"),TEXT("Unlock the Wyvern and lower the ramp, then call again."));
		}
		else { Say(Reply); }
		break;
	}
	case ECallQuestion::SeePrint:
	{
		if (CanSeePicture(Who->Id))
		{
			PersonalCall->bShowPrint = true;
			Say(PictureReply(Who->Id));
		}
		break;
	}
	case ECallQuestion::Photograph:
	{
		auto* Guest = InvitedGuest(Who->Id);
		if (Guest && AskForPicture(*Guest))
		{
			Say(SpaceDayTrip::Lines::Picture,TEXT("Flight album"),
				TEXT("Climb above 30 m. Hold the view still and press period to take a picture. Hold comma for a portrait."));
		}
		else { Say(Off); }
		break;
	}
	case ECallQuestion::ComeAboard:
	case ECallQuestion::Offboard:
	case ECallQuestion::Flight:
	case ECallQuestion::Answer:
	{
		namespace Line = SpaceDayTrip::Lines;
		if (auto* Friend = InvitedGuest(Who->Id))
		{
			const TCHAR* Words = Friend->WalkingHome() ? Line::End : Friend->WaitingByRamp() ? Line::Waiting :
				Friend->InOtherSeat() ? Line::Still : Line::UnderWay;
			if (Question == ECallQuestion::ComeAboard && !Friend->OnFlightDeck() && !Friend->WalkingHome())
			{
				Friend->ComeAboard();
				Words = Line::Ascend;
			}
			else if (Question == ECallQuestion::Offboard && !Friend->WalkingHome())
			{
				Friend->BackToWork();
				Words = !Friend->InOtherSeat() ? Line::Cancel : DockedPlace() == Who->Place && Ship->IsRampOpen()
					? Line::CancelDeck : Line::ReturnPad;
			}
			else if (Question == ECallQuestion::Flight && Friend->InOtherSeat())
			{
				Words = Ship->IsLanded() ? Line::AskStart : Ship->AltitudeM() >= 45000. ? Line::AskStars : Line::AskAir;
			}
			Say(Words,Friend->TripStatus(),TEXT("Return port    /    ")+Who->CallPort);
			break;
		}
		if (Question!=ECallQuestion::Answer) { Say(Off); break; }
		Say(Who->LastFlightDay >= 0 && Who->LastFlightDay >= Who->LastFavourDay ? Line::Remember :
			Who->LastFavourDay == Economy.Day() ? Courier :
			Answer[static_cast<uint8>(Who->Temper)%UE_ARRAY_COUNT(Answer)]);
		break;
	}
	case ECallQuestion::Shift:
		Say(Shift[(Who->Seed + 3u*Day)%UE_ARRAY_COUNT(Shift)]);
		break;
	case ECallQuestion::Where:
	{
		auto* Local = NearbyContact(Who->Id);
		const auto* Here = Local ? Local->BelongsTo() : nullptr;
		if (!Here || !Walker || !Walker->GetCapsuleComponent())
		{
			Say(Far, TEXT("Last known address"),Who->CallPort + TEXT("   /   ") + Who->CallWork);
			break;
		}
		const FVector Feet = Walker->GetActorLocation() -
			Here->GetActorUpVector()*Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const double Gap = FVector::Dist(Feet,Local->FloorPoint());
		if (Gap < 280. && Local->ClearToSpeak(*Walker, Walker->InteractionHeadCm()))
		{
			Say(NextDoor);
			break;
		}
		FVector Approach;
		if (!Local->FindTalkApproach(Walker,Approach) || Here->Directions(Feet,Approach,Walker,Local).IsEmpty())
		{
			Say(Missed);
			break;
		}
		if (auto* Guide = WalkingGuide.Get()) { Guide->StopShowingWay(); }
		WalkingGuide.Reset();
		LocalGuide = Local;
		GuideSeconds = 180.;
		GuidePath = FGuidePath{};
		Say(Near, TEXT("Walking directions"),FString::Printf(TEXT("%s    /    %.0f m away"),*Who->CallPort,Gap*.01));
		break;
	}
	case ECallQuestion::Meet:
	{
		auto* Local = NearbyContact(Who->Id);
		if (!Local) { Say(Off); break; }
		if (Local->ComingOver()) { Say(Local->WaitingForVisitor() ? Waiting : Already); break; }
		if (FVector::DistSquared(Local->GetActorLocation(),Walker->GetActorLocation()) < 350.*350.)
		{
			Say(Local->ClearToSpeak(*Walker,Walker->InteractionHeadCm()) ? NextDoor : Missed);
			break;
		}
		if (!Local->FreeForWalk()) { Say(OnDuty); break; }
		if (!Local->ComeOver(Walker)) { Say(Missed); break; }
		if (!WalkingGuide.IsValid())
		{
			LocalGuide = Local;
			GuideSeconds = 130.;
			GuidePath = FGuidePath{};
		}
		Say(Leaving[Who->Seed % UE_ARRAY_COUNT(Leaving)], TEXT("Meeting agreed"),
			TEXT("Close your books and wait here. Your contact will walk over."));
		break;
	}
	case ECallQuestion::Work:
	{
		// A lead is a snapshot. No remote job acceptance, payment or
		// reservation of work that may have gone by the time we land.
		const FSpaceJob* Offer = nullptr;
		for (const FSpaceJob* Job : Economy.Board(Place))
		{
			if (Job && (!Offer || Job->Reward > Offer->Reward)) { Offer = Job; }
		}
		if (Offer)
		{
			Say(Lead, TEXT("Job board"), FString::Printf(TEXT("%s   /   %s   /   %d cr"),
				*Who->CallPort,*Offer->Title,Offer->Reward));
		}
		else { Say(Vacant); }
		break;
	}
	case ECallQuestion::Market:
	{
		const auto* Market = Economy.MarketAt(Place);
		if (!Market) { Say(Flat); break; }
		// Quote the pilot's actual buy or sell price, after standing
		// and local supply, against the usual price per tonne.
		double Gain = .10;
		bool bBring = false;
		ESpaceGood Best = ESpaceGood::Count;
		for (int32 I=0; I<static_cast<int32>(ESpaceGood::Count); ++I)
		{
			const auto Good = static_cast<ESpaceGood>(I);
			auto& Stock = Market->Goods[I];
			const double Usual = FSpaceEconomy::Good(Good).BasePrice;
			if (Stock.Target <= 0. || Usual <= 0.) { continue; }
			const double Sell = double(Economy.SellPrice(Place,Good))/Usual - 1.;
			const double Buy = 1. - double(Economy.BuyPrice(Place,Good))/Usual;
			if (Sell > Gain) { Best = Good; Gain = Sell; bBring = true; }
			if (Stock.Stock >= 1. && Buy > Gain) { Best = Good; Gain = Buy; bBring = false; }
		}
		if (Best == ESpaceGood::Count) { Say(Flat); break; }
		const int32 Price = bBring ? Economy.SellPrice(Place,Best) : Economy.BuyPrice(Place,Best);
		Say(bBring ? Short : Cheap, bBring ? TEXT("Sell here") : TEXT("Buy here"),
			FString::Printf(TEXT("%s   /   %d cr per tonne   /   %.0f%% %s average"),
				FSpaceEconomy::Good(Best).Name,Price,Gain*100., bBring ? TEXT("above") : TEXT("below")));
		break;
	}
	}
}

