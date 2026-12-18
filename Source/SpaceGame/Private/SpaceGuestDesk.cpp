#include "SpaceGameMode.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceSite.h"
#include "SpaceTernHouse.h"
#include "SpaceTernSpeech.h"
#include "SpaceArcadeSpeech.h"

namespace TernLedger
{
	using EPlate = FSpaceGuestStay::EPlate;
	using ETask = FSpaceTernHouse::ETask;
	using namespace SpaceTernSpeech;

	static const TCHAR* RoomDirections(int32 Number)
	{
		return Number == 201 ? West : East;
	}

	static const TCHAR* Hint(const FSpaceGuestStay& Key, int32 Desk)
	{
		if (!Key.Host()) { return Offer; }
		if (Key.Host()!=Desk) { return Key.Plate()==EPlate::None ? Existing : OtherDesk; }
		switch (Key.Plate())
		{
		case EPlate::Looking: return Looking;
		case EPlate::Found: return Found;
		case EPlate::Developed: return Developed;
		default: return RoomDirections(Key.Room());
		}
	}

	static void Chime(const ASpaceSite& Site, const ASpaceCharacter& By)
	{
		SpaceMechAudio::PlayOneShot(Site.GetWorld(),ESpaceMechSound::ElevatorChimeUp,
			By.InteractionHeadCm()+By.InteractionAim()*97.,.218f,1.418f);
	}

	// These small documents belong to physical objects in the building.
	// A clue is optional. The player can return the key at any time.
	static void Read(FSpaceMenuPage& Page, ETask Task)
	{
		Page.Title = TEXT("TERN HOUSE");
		switch (Task)
		{
		case ETask::Album:
			Page.Subtitle = TEXT("PHOTO LAB     /     RESTORED PRINT");
			Page.Add(TEXT("First Light")).Detail.Body = TEXT("Across a bay still dark, the first mail boat slips under the unfinished bridge. A single lamp burns in the wheelhouse. The deck below it is full of bicycles.");
			Page.Add(TEXT("On the back")).Detail.Body = TEXT("For my daughter. You asked me to bring the sun home. I got as far as the bridge before it caught me.");
			break;
		case ETask::TideTables:
			Page.Subtitle = TEXT("READING ROOM     /     HARBOUR ALMANAC");
			Page.Add(TEXT("Spring tide")).Detail.Body = TEXT("High water before dawn. Leave the lower pier clear until both bells have sounded. The night watch takes breakfast with the first crew.");
			Page.Add(TEXT("A note in the margin")).Detail.Body = TEXT("Check the lost-property ledger at reception. A silver plate from the first crossing is missing. The restoration bench in the third-floor lab can still read it.");
			break;
		case ETask::Lookout:
			Page.Subtitle = TEXT("ROOF GARDEN     /     TELESCOPE LOG");
			Page.Add(TEXT("An early watch")).Detail.Body = TEXT("The first vessel under the bridge was a mail boat. Nobody waved from the deck. All hands were below, trying to get a stiff door open in time to hand over the first sack.");
			Page.Add(TEXT("Dusk")).Detail.Body = TEXT("A pair of terns has nested on the west span. We have lent the table nearest the telescope to a school group for the week.");
			break;
		default:
			Page.Subtitle = TEXT("PILOTS CLUB     /     CHART NOTES");
			Page.Add(TEXT("A brass model of Helion")).Detail.Body = TEXT("The scarred outer ring came from a survey ship. Run a finger along it and you can feel a series of small notches. The plaque says each one marks a port that sent a pilot to help build the quay.");
			Page.Add(TEXT("The large chart")).Detail.Body = TEXT("The brass sky on Atlas Walk is the work of the same hands. Take the train to Capitol Station and follow the stairs over the road.");
			break;
		}
		for (FSpaceMenuRow& Entry : Page.Rows)
		{
			Entry.Detail.Kind = TEXT("MERIDIAN    /    TERN HOUSE");
			Entry.Detail.Title = Entry.Left;
		}
	}
}

int32 ASpaceGameMode::Reception(const ASpaceNpc& Speaker) const
{
	const ASpaceSite* Site = Speaker.BelongsTo();
	const FSpaceTernHouse* Hotels = Site ? Site->TernHouse() : nullptr;
	if (!Hotels || !IsValid(Walker) || Speaker.IsOutOfIt() || Speaker.Trade()!=TEXT("merchant")) { return 0; }
	int32 Desk = 0;
	if (Hotels->Job(*Site,Speaker.WorkPost(),&Desk) != FSpaceTernHouse::EPost::Clerk
		|| Hotels->AtDesk(*Site,*Walker)!=Desk || FVector::DistSquared(Speaker.WorkPost(),Speaker.FloorPoint())>110.*110.)
	{
		return 0;
	}
	return Desk;
}

void ASpaceGameMode::GuestChoice(FSpaceMenuPage& Page, ASpaceNpc& Speaker)
{
	const int32 Desk = Reception(Speaker);
	if (!Desk) { return; }
	const bool bReturning = Stay.Host() == Desk && Stay.Plate() == FSpaceGuestStay::EPlate::Developed;
	const FString Words = bReturning ? TEXT("I have the restored print.") :
		Stay.Host() ? TEXT("About my room.") : TEXT("Do you have a room?");
	Page.Add(Words,FString(),TEXT("TERN HOUSE")).Act = [this,Desk]()
	{
		const auto* Clerk = Dialogue.Speaker.Get();
		if (!Clerk || Reception(*Clerk)!=Desk) { MenuStack.Close(); return; }
		Dialogue.bGuestLedger = true;
		bGuestReceipt = false;
		Respond(TernLedger::Hint(Stay,Desk),true,true);
	};
}

void ASpaceGameMode::GuestLedger(FSpaceMenuPage& Page, const ASpaceSite* Site, int32 Desk, bool bTalking)
{
	using namespace TernLedger;
	if (!IsValid(Site) || !IsValid(Walker) || !Desk || !Site->TernHouse()
		|| Site->TernHouse()->AtDesk(*Site,*Walker)!=Desk)
	{
		Page.Add(TEXT("Leave reception")).Act = [this]() { MenuStack.Close(); };
		return;
	}
	if (!bTalking)
	{
		Page.Title = TEXT("TERN HOUSE");
		Page.Subtitle = GuestNotice.IsEmpty() ? TEXT("GUEST LEDGER     /     RECEPTION") : GuestNotice;
		Page.Status = FString::Printf(TEXT("%d cr"),Economy.Credits());
	}
	else
	{
		Page.Subtitle = TEXT("TERN HOUSE    /    RECEPTION");
	}
	TWeakObjectPtr<const ASpaceSite> Weak(Site);
	const unsigned Serial = Stay.Revision();
	auto Ready = [this,Weak,Desk,bTalking,Serial]()
	{
		const auto* Port = Weak.Get();
		if (!Port || !IsValid(Walker) || !Port->TernHouse() || Port->TernHouse()->AtDesk(*Port,*Walker)!=Desk
			|| (bTalking && (!Dialogue.Speaker.IsValid() || Reception(*Dialogue.Speaker)!=Desk)))
		{
			MenuStack.Close();
			return false;
		}
		if (Stay.Revision()!=Serial)
		{
			if (bTalking) { Respond(Changed); }
			return false;
		}
		return true;
	};
	auto Reply = [this,bTalking](const TCHAR* Line, const FString& Short)
	{
		if (bTalking) { Respond(Line,true,true); }
		else { GuestNotice = Short; }
	};
	auto Row = [&](FString Label, const TCHAR* Tag, const TCHAR* Description) -> FSpaceMenuRow&
	{
		auto& Option = Page.Add(Label,FString(),Tag);
		if (!bTalking)
		{
			Option.Detail.Title = Label;
			Option.Detail.Kind = TEXT("GUEST SERVICES");
			Option.Detail.Body = Description;
		}
		return Option;
	};

	// This slip belongs to the Uptown clock, independent of any current
	// lease or left luggage. The desk bell works even without a clerk.
	if (Site->Arcades() && GalleryCard.Step()==FSpaceArcadeCard::EStep::Signed)
	{
		const unsigned Ticket=GalleryCard.Revision();
		const bool bLocal=Desk==FSpaceArcadeCard::Hotel;
		Row(bLocal ? TEXT("Here's your time slip from Tempo.") : TEXT("Is this the desk for the time slip?"),
			bLocal ? TEXT("HOUSE TIME") : TEXT("UPTOWN EAST"),
			bLocal ? TEXT("Turn in the time slip for 15% off and free luggage transfers across from Tempo.") : SpaceArcadeSpeech::WrongDesk).Act =
			[this,Ready,Reply,Desk,Ticket,bLocal]()
		{
			if (!Ready() || Ticket!=GalleryCard.Revision()) { return; }
			if (!bLocal)
			{
				Reply(SpaceArcadeSpeech::WrongDesk,TEXT("Tern House, Uptown East    Follow the arcade signs"));
				return;
			}
			if (!GalleryCard.Deliver(Desk,Ticket)) { return; }
			Reply(SpaceArcadeSpeech::Receipt,TEXT("Time slip returned    15% off arcade purchases"));
			Announce(TEXT("Tern House    15% off arcade purchases and free storage at East Sorting Office"));
		};
	}

	if (!bGuestReceipt && !Stay.Host())
	{
		for (int32 Number : {201,302})
		{
			const bool bWest = Number==201;
			const TCHAR* Label = bWest ? TEXT("Room 201    West suite") : TEXT("Room 302    East suite");
			const TCHAR* Description = bWest
				? TEXT("One flight up. Follow the blue runner to the far door. A private sitting room, bedroom and shower. The full 120 cr key deposit is returned at check-out.")
				: TEXT("Two flights up. The first door along the red runner. A private sitting room, bedroom and shower. The full 120 cr key deposit is returned at check-out.");
			Row(Label,TEXT("120 cr deposit"),Description).Act = [this,Ready,Reply,Desk,Number,Serial]()
			{
				if (!Ready()) { return; }
				switch (Stay.Book(Economy,Serial,Desk,Number))
				{
				case FSpaceGuestStay::EBooking::Accepted:
					Reply(RoomDirections(Number),FString::Printf(TEXT("Room %d    Key issued    120 cr held"),Number));
					Announce(FString::Printf(TEXT("Tern House    Room %d    %s    120 cr deposit"),Number,
						Number==201 ? TEXT("Level 2, blue runner") : TEXT("Level 3, red runner")));
					break;
				case FSpaceGuestStay::EBooking::Insufficient:
					Reply(Balance,TEXT("Insufficient credits for the deposit")); break;
				case FSpaceGuestStay::EBooking::Busy:
					Reply(Existing,TEXT("One room is already open")); break;
				default:
					Reply(Changed,TEXT("No charge    Please check the ledger")); break;
				}
			};
		}
	}
	if (!bGuestReceipt && Stay.Host())
	{
		if (Stay.Host()==Desk)
		{
			const FString Room = FString::Printf(TEXT("Directions to room %d"),Stay.Room());
			Row(Room,TEXT("KEY"),RoomDirections(Stay.Room())).Act = [this,Ready,Reply]()
			{
				if (Ready()) { Reply(RoomDirections(Stay.Room()),TEXT("Your key opens the door automatically")); }
			};
			const int32 Number = Stay.Room();
			if (Stay.Returned())
			{
				Row(TEXT("What happened to First Light?"),TEXT("PHOTO"),Reunion).Act = [Ready,Reply]()
				{
					if (Ready()) { Reply(Reunion,TEXT("The restored picture remains in the photo lab")); }
				};
			}
			else if (Stay.Plate()==EPlate::None)
			{
				Row(TEXT("Any lost property in my room?"),TEXT("SEARCH"),Ask).Act = [this,Ready,Reply,Serial,Desk,Number]()
				{
					if (!Ready() || !Stay.Ask(Serial,Desk)) { return; }
					Reply(Ask,FString::Printf(TEXT("Room %d    Check the case by the window"),Number));
					Announce(FString::Printf(TEXT("First Light    Look on the leather case by the window in %d"),Number));
				};
			}
			else if (Stay.Plate()==EPlate::Developed)
			{
				Row(TEXT("Give the print to the family."),TEXT("RETURN"),Developed).Act = [this,Ready,Reply,Serial,Desk]()
				{
					if (!Ready() || !Stay.ReturnPrint(Serial,Desk)) { return; }
					Reply(Returned,TEXT("First Light    Print sent to the family"));
					Announce(TEXT("First Light returned    A copy is on display in the photo lab"));
				};
			}
			else
			{
				Row(TEXT("What do I do with the plate?"),TEXT("FIRST LIGHT"),Hint(Stay,Desk)).Act = [this,Ready,Reply,Desk]()
				{
					if (Ready()) { Reply(Hint(Stay,Desk),TEXT("First Light    Lost property")); }
				};
			}
		}
		const bool bSearching = Stay.Plate()!=EPlate::None;
		const FString Label = bSearching ? TEXT("Check out and leave the search.") : TEXT("Check out and return my key.");
		Row(Label,TEXT("+120 cr"),bSearching
			? TEXT("Leave any unfinished work with reception. Recover the entire key deposit. You can try again on another visit.")
			: TEXT("Hand back the key at any Tern House branch to recover the full deposit.")).Act =
			[this,Ready,Reply,Serial,Desk,bSearching]()
		{
			if (!Ready()) { return; }
			const int32 Here = Stay.Host();
			const auto* Bag = LeftLuggage(Here);
			if (!Stay.CheckOut(Economy,Serial,Desk)) { Reply(Changed,TEXT("Check-out pending")); return; }
			GuestAlarm = 0.;
			// Keep the receipt open. A second key press cannot take another
			// deposit in the slot where the checkout command used to be.
			bGuestReceipt = true;
			Reply(bSearching ? Cancel : Receipt,TEXT("Key returned    120 cr refunded"));
			if (Bag && !Bag->IsEmpty())
			{
				Announce(Here == Desk ? TEXT("+120 cr    Collect your luggage here at reception") :
					FString::Printf(TEXT("+120 cr    Your luggage is safe at branch %d"),Here));
			}
			else { Announce(TEXT("Checked out of Tern House    +120 cr")); }
		};
	}
	if (const auto* Bag = LeftLuggage(Desk); Bag && !Bag->IsEmpty())
	{
		Row(TEXT("Collect my luggage."),TEXT("LOCKER"),
			Desk==FSpaceArcadeCard::Hotel && Site->Arcades()
				? TEXT("Collect bags from this room or the East Sorting Office, including after check-out.")
				: TEXT("Collect any items you left in your room here, including after check-out.")).Act = [this,Weak,Ready,Desk]()
		{
			if (Ready() && Weak.IsValid()) { OpenGuestLuggage(*Weak,Desk,ELuggage::Desk); }
		};
	}
	if (!bGuestReceipt)
	{
		Row(TEXT("What else is open?"),TEXT("VISIT"),Facilities).Act = [Ready,Reply]()
		{
			if (Ready()) { Reply(Facilities,TEXT("Library 02    Photo lab 03    Roof garden 04")); }
		};
	}
	Page.Add(bGuestReceipt ? TEXT("Thanks. Safe travels.") : TEXT("Leave reception")).Act = [this]() { MenuStack.Close(); };
}

bool ASpaceGameMode::VisitGuestHouse(ASpaceSite& Where, int32 Address, int32 Task)
{
	using namespace TernLedger;
	const auto* Hotels = Where.TernHouse();
	if (!Hotels || !IsValid(Walker) || MenuStack.IsOpen() || !Address) { return false; }
	const auto Mark = Hotels->Target(Where,*Walker);
	if (Mark.Address!=Address || static_cast<int32>(Mark.Task)!=Task) { return false; }
	switch (Mark.Task)
	{
	case ETask::Desk:
	{
		GuestNotice.Reset();
		bGuestReceipt = false;
		Chime(Where,*Walker);
		MenuOpenedFrame = GFrameCounter;
		TWeakObjectPtr<ASpaceSite> Weak(&Where);
		MenuStack.Open([this,Weak,Address](FSpaceMenuPage& Page) { GuestLedger(Page,Weak.Get(),Address,false); });
		break;
	}
	case ETask::Folio:
		OpenGuestFolio(Where,Address);
		break;
	case ETask::Luggage:
		OpenGuestLuggage(Where,Address,ELuggage::Room);
		break;
	case ETask::Room:
		OpenGuestPlanner(Where,Address);
		break;
	case ETask::Basin:
		return BeginGuestPause(Where,Address,FSpaceGuestPause::EAction::Wash);
	case ETask::Case:
		if (!Stay.Collect(Stay.Revision(),Address,Stay.Room())) { return false; }
		Chime(Where,*Walker);
		Announce(TEXT("First Light    Plate recovered    Use the restoration bench in the photo lab on 03"));
		break;
	case ETask::Lab:
		if (!Stay.Develop(Stay.Revision(),Address)) { return false; }
		Chime(Where,*Walker);
		Announce(TEXT("First Light    Print ready    Take it back to reception"));
		break;
	case ETask::Album:
	case ETask::Lookout:
	case ETask::TideTables:
	case ETask::Orrery:
		MenuOpenedFrame = GFrameCounter;
		MenuStack.Open([this,Kind=Mark.Task](FSpaceMenuPage& Page)
		{
			TernLedger::Read(Page,Kind);
			Page.Add(TEXT("Close")).Act = [this]() { MenuStack.Close(); };
		});
		break;
	default: return false;
	}
	return true;
}

