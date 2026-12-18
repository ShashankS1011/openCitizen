#include "SpaceGameMode.h"

#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SpaceCharacter.h"
#include "SpaceArcades.h"
#include "SpaceGuestStorage.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceTernHouse.h"
#include "SpaceStreetLife.h"

namespace TernRoom
{
	using ETask = FSpaceTernHouse::ETask;
	using EAction = FSpaceGuestPause::EAction;
	using EResult = FSpaceGuestPause::EResult;
	constexpr double LimitKg = 32.;

	static FString Time(const ASpaceSite& Site, double AfterSeconds=0.)
	{
		const double Hour = Site.GetSiteTimeOfDayHours() + AfterSeconds * 24./FSpaceEconomy::DaySeconds;
		const int32 Minutes = FMath::FloorToInt(Hour*60.)%1440;
		return FString::Printf(TEXT("%02d:%02d"),Minutes/60,Minutes%60);
	}

	static bool Quiet(const ASpaceCharacter& By)
	{
		return !By.IsDown() && By.SinceHurt() > FSpaceGuestPause::ClearSeconds
			&& By.GetCharacterMovement() && By.GetCharacterMovement()->IsMovingOnGround();
	}

	static void Fit(FSpaceInventory& Bag)
	{
		Bag.Title = TEXT("Luggage chest");
		Bag.Credits = 0;
		Bag.CapacityKg = LimitKg;
	}
}

void ASpaceGameMode::SaveReception(const TSharedRef<FJsonObject>& Root) const
{
	SpaceGuestStorage::Write(Stay,GuestBags,Root);
	StreetBook.WriteJson(*Root,TEXT("meridian_keepsakes_v1"));
	Root->RemoveField(TEXT("arcade_card"));
	if (GalleryCard.Any())
	{
		const TSharedRef<FJsonObject> Card=MakeShared<FJsonObject>();
		GalleryCard.Save([&](const char* Key,int Value) { Card->SetNumberField(UTF8_TO_TCHAR(Key),Value); });
		Root->SetObjectField(TEXT("arcade_card"),Card);
	}
}

void ASpaceGameMode::LoadReception(const TSharedPtr<FJsonObject>& Root)
{
	GuestPause = FSpaceGuestPause();
	GuestPlace.Reset();
	ClearGuestRoute();
	GuestAlarm = 0.;
	SpaceGuestStorage::Read(Stay,GuestBags,Root);
	StreetBook.ReadJson(Root.Get(),TEXT("meridian_keepsakes_v1"));
	if (IsValid(City) && City->StreetLife()) { City->StreetLife()->Leave(); }
	const TSharedPtr<FJsonObject>* Card=nullptr;
	if (Root) { Root->TryGetObjectField(TEXT("arcade_card"),Card); }
	GalleryCard.Restore([Card](const char* Key,int& Value)
	{
		double Number=.0;
		if (!Card || !Card->IsValid() || !(*Card)->TryGetNumberField(UTF8_TO_TCHAR(Key),Number)
			|| !FMath::IsFinite(Number) || Number<.0 || Number>100000. || Number!=FMath::FloorToDouble(Number))
		{
			return false;
		}
		Value=static_cast<int>(Number);
		return true;
	});
}

void SpaceGuestStorage::Write(const FSpaceGuestStay& Stay, const FLockers& GuestBags,
	const TSharedRef<FJsonObject>& Root)
{
	// A UI quicksave can reuse an existing JSON object. Clear surrendered
	// keys and empty chests before serialising the current state.
	Root->RemoveField(TEXT("tern_house"));
	Root->RemoveField(TEXT("tern_luggage"));
	if (Stay.Host() || Stay.Returned() || Stay.StampCount())
	{
		const TSharedRef<FJsonObject> Receipt = MakeShared<FJsonObject>();
		Stay.Save([&](const char* Key, int Value) { Receipt->SetNumberField(UTF8_TO_TCHAR(Key), Value); });
		Root->SetObjectField(TEXT("tern_house"),Receipt);
	}

	// A branch holds the guest's things even after the key has been
	// surrendered. The presence of bags never withholds the deposit.
	TArray<TSharedPtr<FJsonValue>> Tags;
	for (const auto& Pair : GuestBags)
	{
		if (Pair.Value.IsEmpty() || !FSpaceGuestStay::ValidHost(Pair.Key)) { continue; }
		const TSharedRef<FJsonObject> Ticket = MakeShared<FJsonObject>();
		Ticket->SetNumberField(TEXT("plot"),Pair.Key);
		Ticket->SetObjectField(TEXT("bag"),Pair.Value.Save());
		Tags.Add(MakeShared<FJsonValueObject>(Ticket));
	}
	if (!Tags.IsEmpty()) { Root->SetArrayField(TEXT("tern_luggage"),MoveTemp(Tags)); }
}

void SpaceGuestStorage::Read(FSpaceGuestStay& Stay, FLockers& GuestBags, const TSharedPtr<FJsonObject>& Root)
{
	const TSharedPtr<FJsonObject>* Receipt = nullptr;
	if (Root) { Root->TryGetObjectField(TEXT("tern_house"),Receipt); }
	Stay.Restore([&](const char* Key, int& Value)
	{
		double Number = 0.;
		if (!Receipt || !(*Receipt).IsValid() || !(*Receipt)->TryGetNumberField(UTF8_TO_TCHAR(Key),Number)
			|| !FMath::IsFinite(Number) || Number < 0. || Number > 100000. || FMath::FloorToDouble(Number)!=Number)
		{
			return false;
		}
		Value = static_cast<int>(Number);
		return true;
	});

	GuestBags.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Tags = nullptr;
	if (!Root || !Root->TryGetArrayField(TEXT("tern_luggage"),Tags)) { return; }
	for (const auto& Tag : *Tags)
	{
		const TSharedPtr<FJsonObject> *Ticket = nullptr, *Parcel = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Stacks = nullptr;
		double Number = 0.;
		if (!Tag || !Tag->TryGetObject(Ticket) || !(*Ticket).IsValid() || !(*Ticket)->TryGetNumberField(TEXT("plot"),Number)
			|| !FMath::IsFinite(Number) || Number<1. || Number>100000. || Number!=FMath::FloorToDouble(Number)
			|| !(*Ticket)->TryGetObjectField(TEXT("bag"),Parcel) || !(*Parcel).IsValid()
			|| !(*Parcel)->TryGetArrayField(TEXT("items"),Stacks)) { continue; }
		const int32 Plot = static_cast<int32>(Number);
		if (!FSpaceGuestStay::ValidHost(Plot) || GuestBags.Contains(Plot)) { continue; }
		auto& Bag = GuestBags.Add(Plot);
		TernRoom::Fit(Bag);
		for (const auto& Each : *Stacks)
		{
			const TSharedPtr<FJsonObject>* Row = nullptr;
			FString Name;
			double Count = 0., Condition = 0.;
			if (!Each || !Each->TryGetObject(Row) || !(*Row).IsValid() || !(*Row)->TryGetStringField(TEXT("id"),Name)
				|| !(*Row)->TryGetNumberField(TEXT("n"),Count) || !FMath::IsFinite(Count) || Count<=0. || Count>100000. || Count!=FMath::FloorToDouble(Count)
				|| !(*Row)->TryGetNumberField(TEXT("c"),Condition) || !FMath::IsFinite(Condition)
				|| Condition<0. || Condition>1.) { continue; }
			const int32 Type = SpaceItems::Find(Name);
			if (Type>=0) { Bag.Add(Type,static_cast<int32>(Count),static_cast<float>(Condition)); }
		}
	}
}

void ASpaceGameMode::OpenGuestLuggage(const ASpaceSite& Place, int32 Address, ELuggage Access)
{
	if (!IsValid(Walker) || !Place.TernHouse() || !FSpaceGuestStay::ValidHost(Address)) { return; }
	TWeakObjectPtr<const ASpaceSite> Weak(&Place);
	const unsigned Version = Stay.Revision();
	const unsigned Ticket = GalleryCard.Revision();
	const bool bOffice = Access==ELuggage::Office;
	const bool bCollection = Access==ELuggage::Desk || (bOffice && !GalleryCard.IsMember());
	auto Allowed = [this,Weak,Address,Access,Version,Ticket]()
	{
		const auto* Port = Weak.Get();
		if (!Port || !IsValid(Walker) || !Port->TernHouse() || Version!=Stay.Revision()) { return false; }
		if (Access==ELuggage::Office)
		{
			const auto* Bag = LeftLuggage(Address);
			return Port->Arcades() && Port->Arcades()->AtLocker(*Port,*Walker)
				&& GalleryCard.Luggage(Address,Ticket,Bag && !Bag->IsEmpty())!=FSpaceArcadeCard::EBag::Locked;
		}
		if (Access==ELuggage::Desk) { return Port->TernHouse()->AtDesk(*Port,*Walker)==Address; }
		const auto Here = Port->TernHouse()->Target(*Port,*Walker);
		return Stay.Host()==Address && Here.Address==Address && Here.Task==TernRoom::ETask::Luggage;
	};
	if (!Allowed()) { return; }
	auto& Cabinet = GuestBags.FindOrAdd(Address);
	TernRoom::Fit(Cabinet);
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this,Address,bOffice,bCollection,Allowed](FSpaceMenuPage& Page)
	{
		auto* Bag = GuestBags.Find(Address);
		if (!Bag || !Allowed())
		{
			Page.Add(TEXT("Leave luggage service")).Act = [this]() { MenuStack.Close(); };
			return;
		}
		const TCHAR* Label = bOffice ? TEXT("UPTOWN    /    EAST SORTING OFFICE") :
			bCollection ? TEXT("LEFT LUGGAGE") : TEXT("PRIVATE LUGGAGE");
		const TCHAR* Detail = bOffice ? (bCollection
			? TEXT("Collect your bags here. Ask the clerk about a Tern House stamp for storage.")
			: TEXT("Store up to 32 kg. Collect here or at Tern House, Uptown. Free with your stamp.")) :
			bCollection ? TEXT("Collect your things here. Storage is in the guest room.") :
			TEXT("After check-out, collect any remaining items at this branch.");
		TransferPage(Page,&PlayerPack,Bag,Label,Detail,-1,false);
		// The normal two-pane inventory keeps weight, stack condition and
		// item cards. A desk is collection-only, even with a valid key.
		for (int32 I=0; I<Page.Rows.Num()-1; ++I)
		{
			auto& Row = Page.Rows[I];
			if (!Row.Act) { continue; }
			const bool bGiving = Row.Column==0;
			if (bGiving && bCollection)
			{
				Row.Act = nullptr;
				Row.Hint = bOffice ? TEXT("The Tern House stamp unlocks storage. Ask the clerk at the next window.") :
					TEXT("Use the chest by your bedroom window to store things.");
				continue;
			}
			const FSpaceInventory& From = bGiving ? PlayerPack : *Bag;
			const int32 Index = bGiving ? I : I-PlayerPack.Num();
			if (!From.Stacks().IsValidIndex(Index)) { Row.Act = nullptr; continue; }
			const auto Item = From.Stacks()[Index];
			Row.Act = [this,Allowed,Address,Index,Item,bGiving]()
			{
				auto* Live = GuestBags.Find(Address);
				if (!Live || !Allowed()) { MenuStack.Close(); return; }
				FSpaceInventory& Source = bGiving ? PlayerPack : *Live;
				FSpaceInventory& Destination = bGiving ? *Live : PlayerPack;
				const auto& Stacks = Source.Stacks();
				if (!Stacks.IsValidIndex(Index) || Stacks[Index].Type!=Item.Type
					|| Stacks[Index].Count!=Item.Count || Stacks[Index].Condition!=Item.Condition)
				{
					return;
				}
				if (!FSpaceInventory::Move(Source,Destination,Index,1))
				{
					Announce(bGiving ? TEXT("The luggage chest is full") : TEXT("Make room in your pack first"));
				}
			};
		}
	});
}


void ASpaceGameMode::OpenGuestPlanner(ASpaceSite& Place, int32 Address)
{
	using namespace TernRoom;
	const unsigned Version = Stay.Revision();
	TWeakObjectPtr<ASpaceSite> Weak(&Place);
	auto Present = [this,Address,Weak,Version]()
	{
		const auto* Here = Weak.Get();
		if (!Here || !IsValid(Walker) || !Here->TernHouse() || Stay.Revision()!=Version || Stay.Host()!=Address) { return false; }
		const auto Aim = Here->TernHouse()->Target(*Here,*Walker);
		return Aim.Task==ETask::Room && Aim.Address==Address;
	};
	if (!Present()) { return; }
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this,Weak,Address,Present](FSpaceMenuPage& Page)
	{
		if (!Present())
		{
			Page.Add(TEXT("Leave room controls")).Act = [this]() { MenuStack.Close(); };
			return;
		}
		const auto& Here = *Weak.Get();
		Page.Title = FString::Printf(TEXT("Room %d"),Stay.Room());
		Page.Subtitle = TEXT("TERN HOUSE    /    GUEST SERVICES");
		Page.Status = FString::Printf(TEXT("Day %d    Meridian %s"),Economy.Day(),*Time(Here));
		constexpr double Length = FSpaceGuestPause::RestMinutes*FSpaceEconomy::DaySeconds/1440.;
		const FString Until = Time(Here,Length);
		auto& Rest = Page.Add(TEXT("Rest for 15 minutes"),FString(),Until);
		Rest.Detail.Title = TEXT("A short rest");
		Rest.Detail.Kind = TEXT("PRIVATE ROOM");
		Rest.Detail.Body = TEXT("Rest beside the bed to recover up to 20 health. The next 15 local minutes take 12.5 seconds of play. Walking away or answering a call ends your rest.");
		Rest.Detail.Stat(TEXT("Health"),FString::Printf(TEXT("%.0f%%"),Walker->HealthShare()*100.),Walker->HealthShare());
		Rest.Detail.Stat(TEXT("Wake up"),Until);
		if (Quiet(*Walker) && !GuestPause.Active())
		{
			Rest.Act = [this,Weak,Address,Present]()
			{
				if (!Present()) { MenuStack.Close(); return; }
				MenuStack.Push([this,Weak,Address,Present](FSpaceMenuPage& Check)
				{
					Check.Title = TEXT("Rest here?");
					Check.Subtitle = TEXT("The harbour clock and your delivery deadlines will keep running.");
					Check.Add(TEXT("Keep planning")).Act = [this]() { MenuStack.Back(); };
					Check.Add(TEXT("Begin rest")).Act = [this,Weak,Address,Present]()
					{
						if (!Present()) { MenuStack.Close(); return; }
						BeginGuestPause(*Weak.Get(),Address,EAction::Rest);
					};
				});
			};
		}
		else { Rest.Hint = TEXT("Wait for a quiet moment first."); }

		auto& Depart = Page.Add(TEXT("Plan your departure"));
		Depart.Detail.Title = TEXT("Departure board");
		Depart.Detail.Kind = TEXT("MERIDIAN    /    YOUR SHIP");
		if (IsValid(Ship))
		{
			const double Distance = FVector::Distance(Walker->GetActorLocation(),Ship->GetActorLocation())*.01;
			const double Jump = FMath::Clamp(Ship->JumpFuel(),0.,1.);
			Depart.Detail.Body = Ship->IsLanded() ? TEXT("Your ship is on the ground. Leave by the main stairs, return your key to reception and collect your luggage.") :
				TEXT("Your ship is away from the pad. Check its position before setting out.");
			Depart.Detail.Stat(TEXT("Direct distance"),Distance < 999. ? FString::Printf(TEXT("%.0f m"),Distance) :
				FString::Printf(TEXT("%.2f km"),Distance*.001));
			Depart.Detail.Stat(TEXT("Jump fuel"),FString::Printf(TEXT("%.0f%%"),Jump*100.),Jump);
			Depart.Detail.Stat(TEXT("Cargo"),FString::Printf(TEXT("%d / %d t"),Economy.HoldUsed(),Economy.HoldSize()));
		}
		else { Depart.Detail.Body = TEXT("No ship currently within the network."); }
		const auto* Bag = LeftLuggage(Address);
		Depart.Detail.Stat(TEXT("Luggage here"),SpaceItems::MassText(Bag ? Bag->MassKg() : 0.));
		for (const auto* Job : Economy.Taken())
		{
			if (!Job || Job->Deadline<=Economy.Now()) { continue; }
			const double ToGo = Job->Deadline-Economy.Now();
			auto& Deadline = Page.Add(Job->Title,FString(),Time(Here,ToGo));
			Deadline.Detail.Title = Job->Title;
			Deadline.Detail.Kind = TEXT("ACTIVE JOB    /    DEADLINE");
			Deadline.Detail.Body = Job->Text;
			Deadline.Detail.Stat(TEXT("Time left"),FString::Printf(TEXT("%d local min"),FMath::CeilToInt(ToGo*1440./FSpaceEconomy::DaySeconds)));
			Deadline.Detail.Stat(TEXT("Due at Meridian time"),Time(Here,ToGo));
		}
		auto& Album = Page.Add(TEXT("Sitting room collection"),FString(),FString::Printf(TEXT("%d / 4"),Stay.StampCount()));
		Album.Detail.Title = TEXT("The four brass wings");
		Album.Detail.Kind = TEXT("GUEST ALBUM");
		Album.Detail.Body = TEXT("Each sitting room tells a story. Look at the object beside its window to collect the brass stamp. Your album follows you to every branch.");
		Album.Hint = TEXT("See your collection and choose another study to visit.");
		Album.Act = [this,Weak,Address,Present]()
		{
			if (!Present()) { MenuStack.Close(); return; }
			MenuStack.Push([this,Weak,Address,Present](FSpaceMenuPage& Book)
			{
				Book.Title = TEXT("The four brass wings");
				Book.Subtitle = TEXT("TERN HOUSE    /    GUEST ALBUM");
				if (Present()) { GuestAlbumRows(Book,*Weak.Get(),Address,false); }
				Book.Add(TEXT("Return to room controls")).Act = [this]() { MenuStack.Back(); };
			});
		};
		const bool bCancel = GuestAlarm > 0.;
		const double Wait = bCancel ? FMath::Max(.0,GuestAlarm-Economy.Now()) : FSpaceEconomy::DaySeconds/48.;
		auto& Alarm = Page.Add(bCancel ? TEXT("Cancel reminder") : TEXT("Remind me in 30 minutes"),FString(),Time(Here,Wait));
		Alarm.Detail.Title = TEXT("Departure reminder");
		Alarm.Detail.Kind = TEXT("GUEST SERVICES");
		Alarm.Detail.Body = TEXT("A quiet reminder to leave in half a local hour. It works anywhere on foot this visit. Checking out clears it.");
		Alarm.Act = [this,bCancel,Present]()
		{
			if (!Present()) { MenuStack.Close(); return; }
			GuestAlarm = bCancel ? .0 : Economy.Now()+FSpaceEconomy::DaySeconds/48.;
			Announce(bCancel ? TEXT("Departure reminder cancelled") : TEXT("Departure reminder set for half a local hour from now"));
		};
		Page.Add(TEXT("Close")).Act = [this]() { MenuStack.Close(); };
	});
}

bool ASpaceGameMode::BeginGuestPause(ASpaceSite& Place, int32 Address, FSpaceGuestPause::EAction Activity)
{
	using namespace TernRoom;
	if (!IsValid(Walker) || !Place.TernHouse() || Dialogue.Speaker.IsValid()) { return false; }
	const auto At = Place.TernHouse()->Target(Place,*Walker);
	const bool bWash = Activity==EAction::Wash;
	if (At.Address!=Address || At.Task!=(bWash ? ETask::Basin : ETask::Room)) { return false; }
	if (!GuestPause.Begin(Activity,Stay,Address,FSpaceEconomy::DaySeconds,Quiet(*Walker)))
	{
		Announce(TEXT("Wait for a quiet moment first"));
		return false;
	}
	GuestOrigin = Walker->GetActorLocation();
	GuestPlace = &Place;
	GuestReminder = 5.;
	if (MenuStack.IsOpen()) { MenuStack.Close(); }
	Announce(bWash ? TEXT("Washing up at the basin") :
		FString::Printf(TEXT("Resting until %s    Move to get up"),*Time(Place,GuestPause.Remaining())));
	return true;
}

void ASpaceGameMode::TickGuestPause(float Seconds)
{
	using namespace TernRoom;
	const bool bOnFoot = IsValid(Walker) && !Walker->IsDown() && !Walker->IsRiding() && !Walker->IsSeatedInShip() && !Walker->IsAboard();
	const bool bFree = !MenuStack.IsOpen() && !Dialogue.Speaker.IsValid();
	if (GuestAlarm>0.)
	{
		if (!Stay.Host() || !bOnFoot) { GuestAlarm = 0.; }
		else if (bFree && !GuestPause.Active() && Economy.Now()>=GuestAlarm)
		{
			GuestAlarm = 0.;
			SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorChimeUp,Walker->InteractionHeadCm(),.224f,1.222f);
			Announce(TEXT("Tern House    Departure reminder    Remember your key and luggage"));
		}
	}
	if (!GuestPause.Active()) { return; }
	const auto* Port = GuestPlace.Get();
	const bool bNear = bOnFoot && Port && Port->TernHouse() && (Walker->GetActorLocation()-GuestOrigin).SizeSquared()<47.*47.
		&& Port->TernHouse()->Inside(*Port,*Walker,Stay.Host(),Stay.Room());
	const auto Step = GuestPause.Advance(Seconds,Stay,bOnFoot && bFree && Quiet(*Walker),bNear);
	if (Step==EResult::None)
	{
		GuestReminder -= Seconds;
		if (GuestReminder<=0. && Port)
		{
			GuestReminder = 5.;
			Announce(FString::Printf(TEXT("Resting    Meridian %s    Move to get up"),*Time(*Port)));
		}
		return;
	}
	GuestPlace.Reset();
	if (Step==EResult::Cancelled || !Port || !IsValid(Walker))
	{
		if (bFree && bOnFoot) { Announce(TEXT("Room service interrupted")); }
		return;
	}
	if (Step==EResult::Rested)
	{
		Walker->Heal(20.);
		SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorChimeUp,Walker->InteractionHeadCm(),.191f,1.337f);
		Announce(FString::Printf(TEXT("Rested    Meridian %s    Health %.0f%%"),*Time(*Port),Walker->HealthShare()*100.));
	}
	else { Announce(TEXT("Washed up    Fresh towels are by the shower")); }
}

