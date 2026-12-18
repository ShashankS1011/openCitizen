// The ship's company against boarders, run by `python3 Tools/ue.py boarders`: the player's Halcyon, with two of
// security, a gunner, an engineer and a navigator aboard and cargo in her hold, is boarded by four Red Kites out for the
// cargo. The company goes to action stations and holds the doorway between the boarders and the bridge; told to hold
// the bridge, they fall back to it; one of them is shot down and a mate patches them up; told to repel boarders, they go
// after them, and the fight is settled (what was taken from the hold comes back if none get away). A second party is
// boarded, one of whom gives up and is taken to the brig; the prisoners are handed over at a port for a bounty. Last,
// with only the engineer aboard, two boarders out for her bridge make their way through her and drag the pilot from
// the seat.

#include "SpaceGameMode.h"

#include "HAL/FileManager.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSystem.h"
#include "SpaceWarship.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceBoarders, Display, All);

void ASpaceGameMode::TickBoardersTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("boarders"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		TestLogAt = 0.0;
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("boarders_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	const FSpaceShipClass& Kind = Ship->Class();
	const auto Fighting = [this]()
	{
		int32 Count = 0;
		for (const ASpaceNpc* Each : Boarders)
		{
			Count += IsValid(Each) && !Each->IsOutOfIt() ? 1 : 0;
		}
		return Count;
	};
	const auto Log = [&]()
	{
		if (T < TestLogAt)
		{
			return;
		}
		TestLogAt = T + 5.0;
		for (const ASpaceNpc* Each : CompanyAboard())
		{
			UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders]   %.0f s: %s (%s) in %s, %.0f%%: %s (%.1f m off it%s)"), T, *Each->Name(), *Each->Job(),
				Kind.Compartments.IsValidIndex(Kind.RoomOf(Each->ShipPoint())) ? *Kind.Compartments[Kind.RoomOf(Each->ShipPoint())].Name : TEXT("?"), Each->HealthShare() * 100.0,
				Each->IsDown() ? TEXT("DOWN") : *Each->Duty().Words, Each->DutyOffM(), Each->IsWalkingAboard() ? TEXT(", walking") : TEXT(""));
		}
		for (const ASpaceNpc* Each : Boarders)
		{
			if (IsValid(Each))
			{
				UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders]   %.0f s: boarder %s in %s, %.0f%%: %s"), T, *Each->Name(),
					Kind.Compartments.IsValidIndex(Kind.RoomOf(Each->ShipPoint())) ? *Kind.Compartments[Kind.RoomOf(Each->ShipPoint())].Name : TEXT("?"), Each->HealthShare() * 100.0,
					Each->IsDead() ? TEXT("dead") : Each->IsDown() ? TEXT("DOWN") : Each->HasGivenUp() ? TEXT("given up") : *Each->Duty().Words);
			}
		}
	};
	// (The check is of the crew and the boarders, not of the captain: kept on their feet.)
	if (TestPhase > 0)
	{
		Walker->Heal(100.0);
	}
	static int32 Downed = -1;
	static FString DownedName;
	static int32 Cargo0 = 0;
	static int32 Credits0 = 0;
	static int32 Prisoners0 = 0;
	static bool bSawShelter = false;
	const auto Cargo = [this]()
	{
		int32 Count = 0;
		for (const FSpaceStack& Stack : Economy.Hold().Stacks())
		{
			Count += SpaceItems::Type(Stack.Type).Kind == ESpaceItemKind::Commodity ? Stack.Count : 0;
		}
		return Count;
	};
	const auto StandAboard = [this](const FVector& AtM, const FVector& FacingM)
	{
		if (Ship->HasPilot())
		{
			Ship->UnseatPilot();
		}
		Walker->StandAt(Ship->FromShipM(AtM + FVector(0.0, 0.0, 0.95)));
		Walker->bGroundFound = true;
		Walker->StandUpAboard(Ship->GetActorQuat().RotateVector(FacingM));
	};

	if (TestPhase == 0)
	{
		if (!SpaceShips::Has(TEXT("halcyon")))
		{
			Check(false, TEXT("the Halcyon has been built"));
			TestPhase = 14;
			return;
		}
		// Her own company: two of security, a gunner, an engineer and a navigator; cargo in her hold, kits in the captain's pack.
		BuyShip(FSpaceSystem::Outpost, TEXT("halcyon"), false);
		while (Economy.Crew().Num() > 0)
		{
			Economy.Dismiss(Economy.Crew()[0].Name);
		}
		static const TCHAR* Names[] = {TEXT("Ines Varga"), TEXT("Tomas Rell"), TEXT("Odile Marsh"), TEXT("Pell Okafor"), TEXT("Juno Seth")};
		static const FSpaceCrew::ERole Roles[] = {FSpaceCrew::ERole::Security, FSpaceCrew::ERole::Security, FSpaceCrew::ERole::Gunner, FSpaceCrew::ERole::Engineer,
			FSpaceCrew::ERole::Navigator};
		static const TCHAR* Models[] = {TEXT("guard"), TEXT("guard"), TEXT("worker"), TEXT("worker"), TEXT("traveller")};
		for (int32 Index = 0; Index < 5; ++Index)
		{
			FSpaceCrew Hand;
			Hand.Name = Names[Index];
			Hand.Role = Roles[Index];
			Hand.Skill = Index == 0 ? 3 : 2;
			Hand.Wage = 40;
			Hand.Model = Models[Index];
			Economy.SignOn(Hand);
		}
		Economy.Pay(60000);
		Economy.Hold().Add(TEXT("ferrite"), 10);
		Economy.Hold().Add(TEXT("medkit"), 2);
		PlayerPack.Add(TEXT("medkit"), 2);
		Cargo0 = Cargo();
		if (!Ship->HasPilot())
		{
			Ship->SeatPilot(Walker);
		}
		Check(Ship->Class().Id == TEXT("halcyon") && Economy.Crew().Num() == 5, FString::Printf(TEXT("aboard the Halcyon with %d crew and %d t in the hold"), Economy.Crew().Num(), Cargo0));
		Next();
	}
	else if (TestPhase == 1)
	{
		if (T < 5.0)
		{
			return;
		}
		// --- life aboard, before anything happens: two watches; those off it eating or asleep.
		if (TestNote == 0)
		{
			int32 Asleep = 0;
			int32 Eating = 0;
			int32 OnWatch = 0;
			for (const ASpaceNpc* Each : CompanyAboard())
			{
				Asleep += Each->IsInBunk() ? 1 : 0;
				Eating += Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Mess || Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Galley ? 1 : 0;
				OnWatch += Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Post ? 1 : 0;
			}
			if ((Asleep + Eating > 0 && T > 20.0) || T > 70.0)
			{
				Log();
				Check(Asleep + Eating > 0 && OnWatch > 0, FString::Printf(TEXT("life aboard: %d on watch, %d at the galley or the mess, %d asleep in their berths"), OnWatch, Eating, Asleep));
				StandAboard(FVector(2.2, 0.3, 0.0), FVector(1.0, -0.2, 0.0).GetSafeNormal());
				TestNote = 1;
				TestClock = 0.0;
			}
			return;
		}
		if (TestNote == 1)
		{
			if (T > 2.0)
			{
				Picture(TEXT("0_off_watch"));
				TestNote = 2;
				TestClock = 0.0;
			}
			return;
		}
		if (T < 1.0)
		{
			return;
		}
		if (Ship->HasPilot())
		{
			Ship->UnseatPilot();
		}
		Check(CompanyAboard().Num() == 5, FString::Printf(TEXT("%d of the crew at their posts aboard"), CompanyAboard().Num()));
		const int32 Bridge = Kind.RoomNamed(TEXT("bridge"));
		const int32 Hold = Kind.RoomNamed(TEXT("cargo"));
		const int32 Entry = Kind.Passes.IsValidIndex(Kind.EntryPass) ? Kind.Passes[Kind.EntryPass].Room[1] : -1;
		FString Rooms;
		for (const FSpaceRoomSpec& Room : Kind.Compartments)
		{
			Rooms += Room.Name + TEXT(" ");
		}
		FString Ways;
		for (const FSpacePassSpec& Pass : Kind.Passes)
		{
			Ways += FString::Printf(TEXT("%s (%s|%s) "), *Pass.Name, Kind.Compartments.IsValidIndex(Pass.Room[0]) ? *Kind.Compartments[Pass.Room[0]].Name : TEXT("outside"),
				Kind.Compartments.IsValidIndex(Pass.Room[1]) ? *Kind.Compartments[Pass.Room[1]].Name : TEXT("outside"));
		}
		UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders] her compartments: %s; the ways between: %s"), *Rooms, *Ways);
		Check(Kind.Compartments.Num() >= 7 && Bridge >= 0 && Hold >= 0 && Entry == Hold && Kind.Hops(Hold, Bridge) >= 3 && Kind.Hops(Hold, Bridge) < 10,
			FString::Printf(TEXT("%d compartments, %d ways between them; boarders come in to the %s, %d doors from the bridge"), Kind.Compartments.Num(), Kind.Passes.Num(),
				Kind.Compartments.IsValidIndex(Entry) ? *Kind.Compartments[Entry].Name : TEXT("nowhere"), Kind.Hops(Hold, Bridge)));
		BoardersAimGiven = TEXT("loot");
		StartBoarding(4);
		Check(Boarders.Num() == 4 && Party.Goal == Hold && Party.Leader.IsValid(), FString::Printf(TEXT("four Red Kites aboard, led by %s, %s"),
			Party.Leader.IsValid() ? *Party.Leader->Name() : TEXT("nobody"), *BoardersAim()));
		// The captain on foot in the crew's quarters, looking aft, to see it.
		StandAboard(FVector(6.5, 0.0, 0.0), -FVector::ForwardVector);
		Next();
	}
	else if (TestPhase == 2)
	{
		// --- action stations: the doorway between them and the bridge held, the unarmed out of it or at their work.
		Log();
		if (TestNote == 0 && T > 9.0)
		{
			int32 Holding = 0;
			int32 Armed = 0;
			FString Engineer;
			for (const ASpaceNpc* Each : CompanyAboard())
			{
				Armed += Each->IsArmed() ? 1 : 0;
				Holding += Each->IsArmed() && (Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Hold || Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Hunt) ? 1 : 0;
				Engineer = Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Engineer) ? Each->Duty().Words + (Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Post ? TEXT(" (at post)") : TEXT("")) : Engineer;
			}
			int32 Abed = 0;
			for (const ASpaceNpc* Each : CompanyAboard())
			{
				Abed += Each->IsInBunk() ? 1 : 0;
			}
			Check(bActionStations && Holding >= 3 && Abed == 0, FString::Printf(TEXT("action stations: %d of the %d armed holding a doorway or after them, none left in their berths; the engineer %s"), Holding, Armed,
				*Engineer));
			Picture(TEXT("1_action_stations"));
			TestNote = 1;
		}
		else if (TestNote == 1 && T > 10.0)
		{
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// --- told to hold the bridge: everyone falls back to it.
		Log();
		const int32 Bridge = Kind.RoomNamed(TEXT("bridge"));
		if (TestNote == 0)
		{
			OrderCompany(ECompanyOrder::HoldBridge);
			StandAboard(FVector(17.0, 0.0, 0.0), -FVector::ForwardVector);
			TestNote = 1;
		}
		int32 There = 0;
		int32 Wanted = 0;
		for (const ASpaceNpc* Each : CompanyAboard())
		{
			if (Each->IsOutOfIt())
			{
				continue;
			}
			++Wanted;
			There += Kind.RoomOf(Each->ShipPoint()) == Bridge && !Each->IsWalkingAboard() ? 1 : 0;
		}
		// (If the boarders give up and go before the crew are settled, more come aboard: the order stands.)
		if (TestNote == 1 && !bActionStations && Boarders.IsEmpty() && There < Wanted && T < 60.0)
		{
			BoardersAimGiven = TEXT("loot");
			StartBoarding(3);
			OrderCompany(ECompanyOrder::HoldBridge); // (the all-clear stood them down: the order given again)
			Cargo0 = Cargo(); // (what the hold has now is what this lot is after)
			UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders]   %.0f s: the first lot gone before the crew settled: three more aboard, and the order given again"), T);
		}
		if (TestNote == 1 && ((There == Wanted && bActionStations) || T > 70.0))
		{
			Check(There == Wanted && Wanted > 0, FString::Printf(TEXT("told to hold the bridge: %d of %d on their feet are in it and settled, after %.0f s"), There, Wanted, T));
			Picture(TEXT("2_holding_the_bridge"));
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2 && T > 1.5)
		{
			Next();
		}
	}
	else if (TestPhase == 4)
	{
		// --- one of them shot down: a mate patches them up.
		Log();
		if (TestNote == 0)
		{
			for (ASpaceNpc* Each : CompanyAboard())
			{
				if (Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security) && !Each->IsOutOfIt() && DownedName.IsEmpty())
				{
					DownedName = Each->Name();
					Each->GoDown(nullptr);
				}
			}
			ASpaceNpc* Hurt = CrewAboard.FindRef(DownedName);
			Check(Hurt && Hurt->IsDown(), FString::Printf(TEXT("%s is shot down"), *DownedName));
			TestNote = 1;
		}
		else if (TestNote == 1)
		{
			ASpaceNpc* Hurt = CrewAboard.FindRef(DownedName);
			FString Tender;
			for (const ASpaceNpc* Each : CompanyAboard())
			{
				Tender = Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Tend && Each->Duty().Who.Get() == Hurt ? Each->Name() : Tender;
			}
			if (!Tender.IsEmpty() && Downed < 0)
			{
				Downed = 1;
				UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders] %s goes to %s"), *Tender, *DownedName);
			}
			if (!Hurt || !Hurt->IsDown() || T > 45.0)
			{
				Check(Hurt && !Hurt->IsDown() && !Hurt->IsDead() && Downed == 1, FString::Printf(TEXT("%s patched up and on their feet again after %.0f s (%.0f%%)"), *DownedName, T,
					Hurt ? Hurt->HealthShare() * 100.0 : 0.0));
				if (Hurt && Hurt->IsDown())
				{
					Hurt->Revive(0.5); // (so the rest of the check has them)
				}
				Next();
			}
		}
	}
	else if (TestPhase == 5)
	{
		// --- told to repel boarders: they go after them, and it is settled.
		Log();
		if (TestNote == 0)
		{
			OrderCompany(ECompanyOrder::Repel);
			StandAboard(FVector(-3.0, 0.0, 0.0), FVector::ForwardVector);
			TestNote = 1;
		}
		else if (TestNote == 1 && T > 6.0 && T < 7.0)
		{
			Picture(TEXT("3_repel"));
			TestNote = 2;
		}
		if (TestNote >= 1 && ((Fighting() == 0 && (Boarders.IsEmpty() || Party.bOver)) || T > 180.0))
		{
			int32 GivenUp = 0;
			for (const ASpaceNpc* Each : Boarders)
			{
				GivenUp += IsValid(Each) && Each->HasGivenUp() ? 1 : 0;
			}
			// (If they were all done with already, how it went is kept.)
			const FBoardingPartyState& Went = Boarders.IsEmpty() ? LastParty : Party;
			Check(Fighting() == 0 && Went.bOver, FString::Printf(TEXT("the boarding settled (%.0f s into the order to repel): %d given up, %d taken, %d got away; %d t taken"), T, GivenUp, Went.Taken,
				Went.GotAway, Went.Tonnes));
			Check(Went.GotAway > 0 || Cargo() >= Went.CargoAtStart, FString::Printf(TEXT("the hold: %d t, %d when they came aboard (%s)"), Cargo(), Went.CargoAtStart,
				Went.GotAway > 0 ? TEXT("some got away with theirs") : TEXT("all back")));
			Prisoners0 = Prisoners().Num();
			Next();
		}
	}
	else if (TestPhase == 6)
	{
		// --- whoever gave up is taken to the brig; then a second party, one of whom gives up at once.
		Log();
		int32 Waiting = 0;
		for (const ASpaceNpc* Each : Boarders)
		{
			Waiting += IsValid(Each) && Each->HasGivenUp() && !Each->IsDead() ? 1 : 0;
		}
		if (TestNote == 0 && (Waiting == 0 || T > 30.0))
		{
			Check(Waiting == 0, FString::Printf(TEXT("those who gave up are in the brig: %d prisoners"), Prisoners().Num()));
			// (Anyone left down, gone; a fresh party.)
			for (ASpaceNpc* Each : Boarders)
			{
				if (IsValid(Each) && Each->IsDown())
				{
					Each->TakeHit(1000.0, Each->GetActorLocation(), nullptr);
				}
			}
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 3.0 && Boarders.IsEmpty())
		{
			OrderCompany(ECompanyOrder::OwnJudgement);
			Prisoners0 = Prisoners().Num();
			BoardersAimGiven = TEXT("wreck");
			StartBoarding(2);
			Check(Boarders.Num() == 2, FString::Printf(TEXT("a second party aboard, %s"), *BoardersAim()));
			if (Boarders.Num() == 2)
			{
				Boarders[1]->Surrender();
			}
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 60.0)
		{
			Check(false, TEXT("the first party done with"));
			Next();
		}
		else if (TestNote == 2 && ((Fighting() == 0 && Prisoners().Num() > Prisoners0) || T > 150.0))
		{
			Check(Fighting() == 0 && Prisoners().Num() > Prisoners0, FString::Printf(TEXT("the one who gave up taken by the crew, the other dealt with, after %.0f s: %d prisoners in the brig"), T,
				Prisoners().Num()));
			Next();
		}
	}
	else if (TestPhase == 7)
	{
		// --- one of the prisoners questioned in the brig; then they are handed over at a port, for a bounty.
		if (Prisoners().Num() > 0)
		{
			const int32 Asked = Prisoners()[0];
			FSpaceMenuPage Cell;
			BrigPage(Cell, Asked);
			for (const FSpaceMenuRow& Row : Cell.Rows)
			{
				if (Row.Left == TEXT("Question them") && Row.Act)
				{
					Row.Act();
					break;
				}
			}
			Check(Questioned.Contains(Asked), FString::Printf(TEXT("a prisoner questioned in the brig: %s"), *Banner()));
		}
		const int32 Held = Prisoners().Num();
		Credits0 = Economy.Credits();
		FSpaceMenuPage Page;
		PrisonerRows(Page, FSpaceSystem::Station);
		bool bHanded = false;
		for (const FSpaceMenuRow& Row : Page.Rows)
		{
			if (Row.Left == TEXT("Hand over your prisoners") && Row.Act)
			{
				Row.Act();
				bHanded = true;
				break;
			}
		}
		Check(Held > 0 && bHanded && Prisoners().IsEmpty() && Economy.Credits() > Credits0, FString::Printf(TEXT("%d prisoners handed over at %s for %d cr"), Held,
			*System.Place(FSpaceSystem::Station).Name, Economy.Credits() - Credits0));
		MenuStack.Close();
		Next();
	}
	else if (TestPhase == 8)
	{
		// --- only the engineer aboard: two out for her bridge make their way through her and drag the pilot from the seat.
		Log();
		if (TestNote == 0)
		{
			TArray<FString> Gone;
			for (const FSpaceCrew& Each : Economy.Crew())
			{
				if (Each.Role != FSpaceCrew::ERole::Engineer)
				{
					Gone.Add(Each.Name);
				}
			}
			for (const FString& Name : Gone)
			{
				Economy.Dismiss(Name);
			}
			if (Ship->HasPilot())
			{
				Ship->UnseatPilot();
			}
			Ship->SeatPilot(Walker);
			// (Whoever is left of the last party, down or given up: done with.)
			for (ASpaceNpc* Each : TArray<TObjectPtr<ASpaceNpc>>(Boarders))
			{
				if (IsValid(Each) && Each->HasGivenUp())
				{
					TakePrisoner(Each);
				}
				else if (IsValid(Each) && !Each->IsDead())
				{
					Each->TakeHit(1000.0, Each->GetActorLocation(), nullptr);
				}
			}
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 3.0 && Boarders.IsEmpty())
		{
			BoardersAimGiven = TEXT("seize");
			Credits0 = Economy.Credits();
			StartBoarding(2);
			Check(Boarders.Num() == 2 && Party.Goal == Kind.RoomNamed(TEXT("bridge")), FString::Printf(TEXT("two boarders aboard, %s; %d of the crew aboard"), *BoardersAim(), CompanyAboard().Num()));
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2)
		{
			for (const ASpaceNpc* Each : CompanyAboard())
			{
				bSawShelter = bSawShelter || Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Shelter;
			}
			if (!Ship->HasPilot() || T > 150.0)
			{
				Check(!Ship->HasPilot() && Party.HeldBridgeFor > 0.0, FString::Printf(TEXT("the boarders reached the bridge and dragged the pilot from the seat after %.0f s"), T));
				Check(bSawShelter, TEXT("the engineer, unarmed, kept out of it"));
				Picture(TEXT("4_bridge_taken"));
				TestNote = 3;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 3 && T > 2.0)
		{
			// The captain deals with them.
			for (ASpaceNpc* Each : Boarders)
			{
				if (IsValid(Each) && !Each->IsDead())
				{
					Each->TakeHit(1000.0, Each->GetActorLocation(), Walker);
				}
			}
			Next();
		}
	}
	else if (TestPhase == 9)
	{
		// --- her own boarding party: five of security sent across in the boat to a beaten enemy corvette alongside.
		static int32 Mine = -1;
		static int32 PrizeGroup = -1;
		static int32 Sent = 0;
		if (TestNote == 0)
		{
			static const TCHAR* Names[] = {TEXT("Ash Corrin"), TEXT("Brannoc Vey"), TEXT("Cass Delmar"), TEXT("Dov Harrow"), TEXT("Esk Marlowe")};
			for (int32 Index = 0; Index < 5; ++Index)
			{
				FSpaceCrew Hand;
				Hand.Name = Names[Index];
				Hand.Role = FSpaceCrew::ERole::Security;
				Hand.Skill = 2;
				Hand.Wage = 40;
				Hand.Model = TEXT("guard");
				Economy.SignOn(Hand);
			}
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 4.0)
		{
			// Up over Fallow; a Guild corvette three kilometres ahead, her stern shot away.
			planet::Vec3d UpM;
			const planet::Vec3d SkyM = PortSkyM(FSpaceSystem::Outpost, UpM);
			const FVector UpCm = PlanetUnreal::Direction(UpM);
			const FVector Ahead = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector Here = PlanetUnreal::Position(SkyM);
			if (!Ship->HasPilot())
			{
				Ship->SeatPilot(Walker);
			}
			Ship->PlaceInFlight(Planet, Here, Ahead, UpCm);
			FSpaceFleetBattle& Set = StartFleetBattle(Here + Ahead * 150000.0, UpCm);
			const int32 Ours = Set.AddSide(ESpaceFaction::Combine, TEXT("Combine"), true);
			const int32 Theirs = Set.AddSide(ESpaceFaction::Guild, TEXT("Guild"), false);
			Mine = Set.AddTaskGroup(Ours, TEXT("Your ship"), {}, Here, Ahead);
			PrizeGroup = Set.AddTaskGroup(Theirs, TEXT("Prize"), {ESpaceWarshipClass::Corvette}, Here + Ahead * 300000.0, -Ahead);
			Set.SetPlayer(Ours, EFleetPost::FleetCaptain, Mine);
			ASpaceWarship* Prize = Set.Group(PrizeGroup) && Set.Group(PrizeGroup)->Members.Num() > 0 ? Cast<ASpaceWarship>(Set.Group(PrizeGroup)->Members[0].Get()) : nullptr;
			for (int32 Hit = 0; Prize && Hit < 400 && !Prize->IsDisabled(); ++Hit)
			{
				Prize->TakeHit(60.0, Prize->GetActorLocation() - Prize->GetActorForwardVector() * Prize->LengthM() * 45.0, nullptr);
			}
			if (Prize)
			{
				Prize->SendSecurity(4); // (most of her security lost already)
				Prize->SetPart(ASpaceWarship::EPart::Guns, 0.0); // (and her guns silent: the boat gets across)
			}
			FFleetOrders Board = Set.Group(Mine)->Ordered;
			Board.Move = EFleetMove::Hold;
			Board.TargetGroup = PrizeGroup;
			Board.BoardGroup = PrizeGroup;
			Set.Give(Mine, Board, GetWorld()->GetTimeSeconds());
			Check(Prize && Prize->IsDisabled() && PartyAvailable() >= 5, FString::Printf(TEXT("a beaten Guild corvette alongside (%s); %d of security ready to go across"),
				Prize ? *Prize->BoardingState() : TEXT("none"), PartyAvailable()));
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2 && (!AwayParty.IsEmpty() || T > 30.0))
		{
			Sent = AwayParty.Num();
			Check(Sent >= 5 && CompanyAboard().Num() == Economy.Crew().Num() - Sent, FString::Printf(TEXT("the boarding party is away after %.0f s: %d across, %d left aboard"), T, Sent,
				CompanyAboard().Num()));
			TestNote = 3;
			TestClock = 0.0;
		}
		else if (TestNote == 3)
		{
			if (AwayParty.IsEmpty() || T > 200.0)
			{
				int32 AtPosts = 0;
				int32 Away = 0;
				for (const FSpaceCrew& Each : Economy.Crew())
				{
					Away += Each.bAway ? 1 : 0;
				}
				AtPosts = CompanyAboard().Num();
				Check(AwayParty.IsEmpty() && Away == 0, FString::Printf(TEXT("the boarding party's affair settled after %.0f s: %d of the %d sent are back in the books, %d prisoners in the brig"), T,
					Economy.Crew().Num() - 1, Sent, Prisoners().Num()));
				TestNote = 4;
				TestClock = 0.0;
				TestNumber = AtPosts;
			}
		}
		else if (TestNote == 4 && T > 4.0)
		{
			Check(CompanyAboard().Num() == Economy.Crew().Num(), FString::Printf(TEXT("those back are at their posts aboard: %d of %d"), CompanyAboard().Num(), Economy.Crew().Num()));
			Next();
		}
	}
	else if (TestPhase == 10)
	{
		// --- the helm: a pilot signs on; the captain leaves the seat in flight and orders her flown evasively.
		static FVector Heading0 = FVector::ZeroVector;
		static double Turned = 0.0;
		if (TestNote == 0)
		{
			FSpaceCrew Hand;
			Hand.Name = TEXT("Rook Salander");
			Hand.Role = FSpaceCrew::ERole::Pilot;
			Hand.Skill = 2;
			Hand.Wage = 50;
			Hand.Model = TEXT("traveller");
			Economy.SignOn(Hand);
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 4.0)
		{
			HelmOrders = EHelmOrder::Evade;
			StandAboard(Kind.StandBySeatM - FVector(2.5, 0.0, 0.0), FVector::ForwardVector);
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2)
		{
			const ASpaceNpc* At = AtTheHelm();
			if (At && At->IsAtHelm() && Ship->Helm.IsSet())
			{
				Check(true, FString::Printf(TEXT("the captain out of the seat in flight: %s has the helm after %.0f s"), *At->Name(), T));
				Heading0 = Ship->GetActorForwardVector();
				Turned = 0.0;
				TestNote = 3;
				TestClock = 0.0;
			}
			else if (T > 30.0)
			{
				Check(false, FString::Printf(TEXT("someone takes the helm (%s)"), At ? *At->Duty().Words : TEXT("nobody")));
				TestNote = 4;
			}
		}
		else if (TestNote == 3)
		{
			Turned = FMath::Max(Turned, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Heading0, Ship->GetActorForwardVector()), -1.0, 1.0))));
			if (T > 12.0)
			{
				Check(Turned > 10.0, FString::Printf(TEXT("told to evade, the helmsman throws her about: up to %.0f degrees off her heading in 12 s"), Turned));
				Picture(TEXT("5_helmsman"));
				// The captain to the dorsal turret herself, while he flies her.
				Ship->TakeTurret(Walker, 0);
				Check(Ship->IsGunning() && Ship->Helm.IsSet(), FString::Printf(TEXT("the captain takes the %s turret herself; the helmsman flies on"),
					Kind.Turrets.Num() > 0 ? *Kind.Turrets[0].Name : TEXT("first")));
				TestNote = 6;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 6 && T > 3.0)
		{
			Picture(TEXT("5b_at_the_turret"));
			TestNote = 7;
			TestClock = 0.0;
		}
		else if (TestNote == 7 && T > 1.5)
		{
			Ship->LeaveTurret();
			Check(!Ship->IsGunning() && Walker->IsAboard(), TEXT("and leaves it again, on her feet by its post"));
			Ship->SeatPilot(Walker);
			TestNote = 4;
			TestClock = 0.0;
		}
		else if (TestNote == 4 && T > 4.0)
		{
			const ASpaceNpc* Was = CrewAboard.FindRef(TEXT("Rook Salander"));
			Check(Ship->HasPilot() && !Ship->Helm.IsSet() && Was && !Was->IsAtHelm(), TEXT("the captain back in the seat: the helmsman gives her up"));
			Next();
		}
	}
	else if (TestPhase == 11)
	{
		// --- damage aboard: a fire in engineering and a breach in the hold; the crew put out the one and patch the other.
		const int32 Engines = Kind.RoomNamed(TEXT("engineering"));
		const int32 Hold = Kind.RoomNamed(TEXT("cargo"));
		if (TestNote == 0)
		{
			Economy.Hold().Add(TEXT("hull_patch"), 2);
			SetAlight(Engines, 0.5);
			Breach(Hold, Kind.Compartments[Hold].Box.GetCenter() - FVector(3.0, 0.0, 0.0));
			Check(FireIn(Engines) > 0.0 && IsBreached(Hold), FString::Printf(TEXT("a fire in engineering (%.0f%%) and a breach in the hold"), FireIn(Engines) * 100.0));
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1)
		{
			Log();
			if (T > 8.0 && T < 9.0 && TestPictures == 0)
			{
				// (Down among it, looking aft into engineering.)
				StandAboard(FVector(-6.0, 0.0, 0.0), -FVector::ForwardVector);
				TestPictures = 1;
			}
			if (T > 10.5 && TestPictures == 1)
			{
				Picture(TEXT("6_fire"));
				TestPictures = 2;
			}
			if ((FireIn(Engines) <= 0.0 && !IsBreached(Hold)) || T > 120.0)
			{
				Check(FireIn(Engines) <= 0.0, FString::Printf(TEXT("the fire in engineering put out (%.0f s)"), T));
				Check(!IsBreached(Hold), FString::Printf(TEXT("the breach in the hold patched (%.0f s)"), T));
				Next();
			}
		}
	}
	else if (TestPhase == 12)
	{
		// --- the captain leads a boarding herself: on foot through a beaten corvette's decks, her security with her.
		static int32 Mine = -1;
		static int32 PrizeGroup = -1;
		static TWeakObjectPtr<ASpaceWarship> Prize;
		static int32 Brig0 = 0;
		if (TestNote == 0)
		{
			static const TCHAR* Names[] = {TEXT("Fenn Abara"), TEXT("Galia Strand"), TEXT("Hob Tennant"), TEXT("Iver Quell")};
			for (int32 Index = 0; Index < 4; ++Index)
			{
				FSpaceCrew Hand;
				Hand.Name = Names[Index];
				Hand.Role = FSpaceCrew::ERole::Security;
				Hand.Skill = 3;
				Hand.Wage = 40;
				Hand.Model = TEXT("guard");
				Economy.SignOn(Hand);
			}
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && T > 4.0)
		{
			FSpaceFleetBattle& Set = StartFleetBattle(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 150000.0, Ship->GetActorUpVector());
			const int32 Ours = Set.AddSide(ESpaceFaction::Combine, TEXT("Combine"), true);
			const int32 Theirs = Set.AddSide(ESpaceFaction::Guild, TEXT("Guild"), false);
			Mine = Set.AddTaskGroup(Ours, TEXT("Your ship"), {}, Ship->GetActorLocation(), Ship->GetActorForwardVector());
			PrizeGroup = Set.AddTaskGroup(Theirs, TEXT("Prize"), {ESpaceWarshipClass::Corvette}, Ship->GetActorLocation() + Ship->GetActorForwardVector() * 300000.0, -Ship->GetActorForwardVector());
			Set.SetPlayer(Ours, EFleetPost::FleetCaptain, Mine);
			Prize = Set.Group(PrizeGroup) && Set.Group(PrizeGroup)->Members.Num() > 0 ? Cast<ASpaceWarship>(Set.Group(PrizeGroup)->Members[0].Get()) : nullptr;
			for (int32 Hit = 0; Prize.IsValid() && Hit < 400 && !Prize->IsDisabled(); ++Hit)
			{
				Prize->TakeHit(60.0, Prize->GetActorLocation() - Prize->GetActorForwardVector() * Prize->LengthM() * 45.0, nullptr);
			}
			if (Prize.IsValid())
			{
				Prize->SendSecurity(4);
				Prize->SetPart(ASpaceWarship::EPart::Guns, 0.0);
			}
			// The captain on her feet aboard, and going with them.
			bLeadBoarding = true;
			StandAboard(Kind.StandBySeatM - FVector(3.0, 0.0, 0.0), -FVector::ForwardVector);
			Brig0 = Prisoners().Num();
			FFleetOrders Board = Set.Group(Mine)->Ordered;
			Board.Move = EFleetMove::Hold;
			Board.TargetGroup = PrizeGroup;
			Board.BoardGroup = PrizeGroup;
			Set.Give(Mine, Board, GetWorld()->GetTimeSeconds());
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2 && (IsLeadingBoarding() || T > 25.0))
		{
			Check(IsLeadingBoarding() && Walker->ShipOf() == BoardingShell && Walker->IsAboard(),
				FString::Printf(TEXT("the captain is aboard the %s on foot with %d of hers; %d of the prize's hold her doorways"), Prize.IsValid() ? *Prize->Title() : TEXT("prize"),
					Action.Party.Num(), Action.DefendersStart));
			TestNote = 3;
			TestClock = 0.0;
		}
		else if (TestNote == 3)
		{
			if (T > TestLogAt && IsLeadingBoarding())
			{
				TestLogAt = T + 5.0;
				for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Defenders)
				{
					if (Each.IsValid())
					{
						UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders]   %.0f s: hers, %s, %.0f%%: %s"), T, *Each->Name(), Each->HealthShare() * 100.0,
							Each->IsDead() ? TEXT("dead") : Each->IsDown() ? TEXT("DOWN") : Each->HasGivenUp() ? TEXT("given up") : *Each->Duty().Words);
					}
				}
				for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Party)
				{
					if (Each.IsValid())
					{
						UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders]   %.0f s: ours, %s, %.0f%%: %s"), T, *Each->Name(), Each->HealthShare() * 100.0,
							Each->IsDead() ? TEXT("dead") : Each->IsDown() ? TEXT("DOWN") : *Each->Duty().Words);
					}
				}
			}
			if (T > 6.0 && TestPictures == 2)
			{
				Picture(TEXT("7_boarding_on_foot"));
				TestPictures = 3;
			}
			// (The captain is kept on her feet; after a while, the captain's own guns finish it.)
			if (T > 45.0 && IsLeadingBoarding())
			{
				for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Defenders)
				{
					if (Each.IsValid() && !Each->IsOutOfIt())
					{
						Each->TakeHit(1000.0, Each->GetActorLocation(), Walker);
					}
				}
			}
			if (!IsLeadingBoarding() || T > 70.0)
			{
				Check(!IsLeadingBoarding() && Walker->ShipOf() == Ship && Walker->IsAboard(), TEXT("the boarding over: the captain is back aboard her own ship"));
				TestNote = 4;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 4 && T > 2.0)
		{
			// (Looked at a moment later: the battle moves a taken ship to her new side as it next goes round.)
			Check(Prize.IsValid() && Prize->Command.Team == FleetWar->PlayerSide && !Prize->IsHidden(), FString::Printf(TEXT("the %s is taken, on the captain's side now (team %d of %d); %d of her people to the brig"),
				Prize.IsValid() ? *Prize->Title() : TEXT("prize"), Prize.IsValid() ? Prize->Command.Team : -9, FleetWar.IsValid() ? FleetWar->PlayerSide : -9, Prisoners().Num() - Brig0));
			// The crew's share of her, shared out from the ship's company page.
			const int32 Owed = PrizeOwed;
			const int32 Purse = Economy.Credits();
			double Spirits0 = 0.0;
			for (const FSpaceCrew& Each : Economy.Crew())
			{
				Spirits0 += Each.Morale / FMath::Max(1, Economy.Crew().Num());
			}
			FSpaceMenuPage Company;
			ShipsCompanyPage(Company);
			for (const FSpaceMenuRow& Row : Company.Rows)
			{
				if (Row.Left == TEXT("Share out the prize money") && Row.Act)
				{
					Row.Act();
					break;
				}
			}
			double Spirits1 = 0.0;
			for (const FSpaceCrew& Each : Economy.Crew())
			{
				Spirits1 += Each.Morale / FMath::Max(1, Economy.Crew().Num());
			}
			Check(Owed > 0 && PrizeOwed == 0 && Economy.Credits() == Purse - Owed && (Spirits1 > Spirits0 || Spirits0 >= 99.0), FString::Printf(TEXT("the crew's prize money (%d cr) shared out: their spirits from %.0f to %.0f"), Owed,
				Spirits0, Spirits1));
			Next();
		}
	}
	else if (TestPhase == 13)
	{
		// --- her own ship helpless in a battle (shields down, not moving): an enemy frigate alongside puts marines aboard.
		static int32 Mine = -1;
		static int32 Theirs = -1;
		if (TestNote == 0)
		{
			if (!Ship->HasPilot())
			{
				if (Ship->IsGunning())
				{
					Ship->LeaveTurret();
				}
				Ship->SeatPilot(Walker);
			}
			HelmOrders = EHelmOrder::Steady;
			FSpaceFleetBattle& Set = StartFleetBattle(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 150000.0, Ship->GetActorUpVector());
			const int32 Ours = Set.AddSide(ESpaceFaction::Combine, TEXT("Combine"), true);
			const int32 Enemy = Set.AddSide(ESpaceFaction::Guild, TEXT("Guild"), false);
			Mine = Set.AddTaskGroup(Ours, TEXT("Your ship"), {}, Ship->GetActorLocation(), Ship->GetActorForwardVector());
			Theirs = Set.AddTaskGroup(Enemy, TEXT("Raiding frigate"), {ESpaceWarshipClass::Frigate}, Ship->GetActorLocation() + Ship->GetActorRightVector() * 400000.0, Ship->GetActorForwardVector());
			Set.SetPlayer(Ours, EFleetPost::FleetCaptain, Mine);
			// Her shields knocked out, and she lies still.
			Ship->TakeHit(Ship->ShieldPoints() * Ship->Shield(), Ship->GetActorLocation() + Ship->GetActorUpVector() * 400.0, nullptr);
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1)
		{
			FSpaceFleetBattle* War = FleetWar.Get();
			if (War && War->Group(Theirs) && T > 1.0)
			{
				// (Their captain's order, the moment she is helpless: board her.)
				War->Group(Theirs)->Ordered.BoardGroup = Mine;
				War->Group(Theirs)->Acting.BoardGroup = Mine;
			}
			int32 Marines = 0;
			for (const ASpaceNpc* Each : Boarders)
			{
				Marines += IsValid(Each) && Each->Side() == static_cast<int32>(ESpaceFaction::Guild) ? 1 : 0;
			}
			if (Marines > 0 || T > 30.0)
			{
				Check(Marines > 0, FString::Printf(TEXT("helpless (shields %.0f%%, %.0f m/s), she is boarded by %d Guild marines from the frigate alongside"), Ship->Shield() * 100.0,
					Ship->SpeedMps(), Marines));
				// (Seen to by the captain's guns: done with.)
				for (ASpaceNpc* Each : Boarders)
				{
					if (IsValid(Each) && !Each->IsDead())
					{
						Each->TakeHit(1000.0, Each->GetActorLocation(), Walker);
					}
				}
				Next();
			}
		}
	}
	else if (TestPhase == 14)
	{
		UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders] %d failures"), TestFailures);
		UE_LOG(LogSpaceBoarders, Display, TEXT("[boarders] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		TestPhase = 15;
	}
}
