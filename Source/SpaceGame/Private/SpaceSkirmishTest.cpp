// A small fight become an engagement, run by `python3 Tools/ue.py skirmish`: with the world running, the player (sworn to
// the Combine) is out over Fallow with a bounty taken on two Red Kite raiders. The raiders come for her, and the game
// takes them in as they are: an engagement, the player in command of her side, the raiders a group of their own still
// wanted for the bounty. A Combine host in port at Highport is called and comes by jump; a third raider happening by
// joins the fight. The raiders are brought down and the bounty paid; when it is over the field is cleared, the host that
// came by jump going on its way and the world having it back.

#include "SpaceGameMode.h"

#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceEconomy.h"
#include "SpaceFleet.h"
#include "SpaceItems.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceSkirmish, Display, All);

void ASpaceGameMode::TickSkirmishTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || !Battle || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("skirmish"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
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
		const FString File = ShotDir / FString::Printf(TEXT("skirmish_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	static TArray<TWeakObjectPtr<ASpaceRaider>> Wanted;
	static TWeakObjectPtr<ASpaceRaider> Passing;
	static int32 HostId = -1;
	static int32 JobId = -1;
	FSpaceFleetBattle* War = FleetWar.Get();
	// (The check is of the engagement, not of the pilot: her ship is kept in one piece while help comes.)
	if (TestPhase > 0 && TestPhase < 4 && Ship->HullLevel() < 0.6)
	{
		Ship->MendHull(0.4);
	}
	const auto Log = [&]()
	{
		if (!War || T < TestLogAt)
		{
			return;
		}
		TestLogAt = T + 8.0;
		for (const FFleetGroup& Each : War->Groups)
		{
			UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish]   %.0f s: %s (side %d%s): %d of %d, %s"), T, *Each.Name, Each.Side, Each.bAdopted ? TEXT(", taken in") : TEXT(""), War->Present(Each),
				Each.Size, *Each.Doing);
		}
	};

	if (TestPhase == 0)
	{
		if (!Sim.IsBuilt())
		{
			Check(false, TEXT("the world is running (-LivingWorld)"));
			TestPhase = 9;
			return;
		}
		// Sworn to the Combine; a host of theirs in port at Highport; a bounty taken on two Red Kites.
		Factions.Adjust(ESpaceFaction::Combine, 60.0, TEXT("work done for them"));
		Factions.Join(ESpaceFaction::Combine);
		Factions.SetRank(2);
		Sim.SetPlayer(ESpaceFaction::Combine, 2, Factions);
		HostId = Sim.SpawnHost(ESpaceFaction::Combine, FSpaceSystem::Station, 3, Factions);
		Sim.PlaceFleet(HostId, FSpaceSystem::Station, true);
		FSpaceJob Job;
		Job.Kind = FSpaceJob::EKind::Bounty;
		Job.From = FSpaceSystem::Outpost;
		Job.To = -1; // (found by the check, not where the board says)
		Job.Targets = 2;
		Job.Reward = 2400;
		Job.Deadline = Economy.Now() + 3000.0;
		Job.Giver = static_cast<int32>(ESpaceFaction::Combine);
		Job.WorldKey = 777001;
		Job.Title = TEXT("Bounty: two Red Kites working the Fallow lane");
		Economy.Post(Job);
		for (const FSpaceJob* Each : Economy.Board(FSpaceSystem::Outpost))
		{
			JobId = Each->WorldKey == Job.WorldKey ? Each->Id : JobId;
		}
		Check(JobId > 0 && Economy.Take(JobId) && HostId > 0, FString::Printf(TEXT("sworn to the Combine, with %s in port at Highport and a bounty on two raiders taken"),
			Sim.Fleet(HostId) ? *Sim.Fleet(HostId)->Name : TEXT("no host")));
		TestCredits = Economy.Credits();
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(FSpaceSystem::Outpost, Up);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector Side = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		Ship->SeatPilot(Walker);
		Ship->PlaceInFlight(Planet, PlanetUnreal::Position(SkyM) + UpCm * 2000000.0 + Side * 2000000.0, -Side, UpCm);
		Ship->SetLights(1);
		GetWorld()->GetWorldSettings()->SetTimeDilation(2.0f);
		Next();
	}
	else if (TestPhase == 1)
	{
		// The raiders, nine kilometres ahead: they come for her, and the fight is set out as an engagement from them as they are.
		if (TestNote == 0 && T > 3.0)
		{
			TestNote = 1;
			TSet<ASpaceRaider*> Before;
			for (ASpaceRaider* Each : Battle->Craft())
			{
				Before.Add(Each);
			}
			Battle->SpawnRaiders(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 900000.0 + Ship->GetActorRightVector() * 200000.0, 2, JobId);
			Wanted.Reset();
			for (ASpaceRaider* Each : Battle->Craft())
			{
				if (!Before.Contains(Each))
				{
					Wanted.Add(Each);
				}
			}
		}
		if (TestNote == 1 && War)
		{
			TestNote = 2;
			int32 Taken = 0;
			FString Named;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
			{
				Taken += Each.IsValid() && War->InBattle(Each.Get()) && Each->Job() == JobId && Each->Command.Team == 1 ? 1 : 0;
			}
			for (const FFleetGroup& Each : War->Groups)
			{
				Named += Each.bAdopted && Each.Side == 1 ? Each.Name : FString();
			}
			Check(Wanted.Num() == 2 && Taken == 2, FString::Printf(TEXT("%.0f s on, the raiders coming for her are an engagement: both taken in as they were (not put up afresh), still wanted for the bounty, as %s"),
				T, *Named));
			Check(War->PlayerPost == EFleetPost::FleetCaptain && War->Sides.Num() == 2 && War->Sides[1].Faction == ESpaceFaction::Kites && War->Sides[0].Faction == ESpaceFaction::Combine,
				FString::Printf(TEXT("the %s against the %s, and she commands her side"), *War->Sides[0].Name, *War->Sides[1].Name));
			// Word of it gets to Highport: the Combine's host there comes (her own realm's fleets hear first).
			CallReinforcements(true, 1, 1.0);
			FString Coming;
			for (const FWorldInbound& Each : WorldInbound)
			{
				const FSpaceFleet* Of = Each.Side == War->PlayerSide ? Sim.Fleet(Each.Fleet) : nullptr;
				Coming += Of ? FString::Printf(TEXT("%s%s (%s)"), Coming.IsEmpty() ? TEXT("") : TEXT(", "), *Of->Name, Of->Faction == ESpaceFaction::Combine ? TEXT("her realm's") : TEXT("an ally's")) : FString();
			}
			const bool bOwn = WorldInbound.ContainsByPredicate([this](const FWorldInbound& Each) { const FSpaceFleet* Of = Sim.Fleet(Each.Fleet); return Of && Of->Faction == ESpaceFaction::Combine; });
			Check(bOwn, FString::Printf(TEXT("help is called, her own realm's first: on its way by jump, %s"), *Coming));
			Next();
		}
		else if (TestNote == 1 && T > 60.0)
		{
			Check(false, TEXT("the raiders coming for her become an engagement"));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 2)
	{
		Log();
		// A third raider, happening by twelve kilometres off: it joins the fight against her.
		if (TestNote == 0 && T > 4.0)
		{
			TestNote = 1;
			TSet<ASpaceRaider*> Before;
			for (ASpaceRaider* Each : Battle->Craft())
			{
				Before.Add(Each);
			}
			Battle->SpawnRaiders(Ship->GetActorLocation() - Ship->GetActorRightVector() * 1200000.0 + Ship->GetActorUpVector() * 200000.0, 1, 0);
			for (ASpaceRaider* Each : Battle->Craft())
			{
				Passing = Before.Contains(Each) ? Passing : Each;
			}
		}
		// The battle from above, a moment.
		if (TestNote == 1 && T > 6.0)
		{
			TestNote = 2;
			Ship->bTacticalMap = true;
		}
		if (TestNote == 2 && T > 9.0)
		{
			TestNote = 3;
			Picture(TEXT("1_command"));
		}
		if (TestNote == 3 && T > 10.0)
		{
			TestNote = 4;
			Ship->bTacticalMap = false;
		}
		if (TestNote >= 4 && War && Passing.IsValid() && War->InBattle(Passing.Get()))
		{
			Check(Passing->Command.Team == 1, FString::Printf(TEXT("%.0f s on, a third raider happening by has joined the fight against her"), T));
			// The two wanted brought down by her (as by her guns): the bounty is paid, as for any fight.
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
			{
				if (Each.IsValid() && Each->IsAlive())
				{
					Each->TakeHit(1.0e6, Each->GetActorLocation(), Ship);
				}
			}
			Next();
		}
		else if (T > 60.0 || !War)
		{
			Check(false, TEXT("a raider happening by joins the fight"));
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		Log();
		// The first help, by jump, behind her.
		const FFleetGroup* Help = War ? War->Groups.FindByPredicate([War](const FFleetGroup& Each) { return Each.WorldFleet > 0 && !Each.bAdopted && Each.Side == War->PlayerSide; }) : nullptr;
		if (Help && TestNote == 0)
		{
			TestNote = 1;
			HostId = Help->WorldFleet;
			int32 Warships = 0;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Help->Members)
			{
				Warships += Each.IsValid() && Each->IsCapital() ? 1 : 0;
			}
			Check(Help->Side == War->PlayerSide && Help->bDelegated && War->Present(*Help) > 0, FString::Printf(TEXT("%.0f s on, %s has come by jump: %d ships (%d warships) on her side, fighting as its leader sees fit"), T,
				*Help->Name, War->Present(*Help), Warships));
			Ship->bTacticalMap = true;
		}
		if (TestNote == 1 && TestClock > 0.0 && Help)
		{
			static double SeenAt = 0.0;
			SeenAt = SeenAt <= 0.0 ? T : SeenAt;
			if (T > SeenAt + 3.0)
			{
				SeenAt = 0.0;
				TestNote = 2;
				Picture(TEXT("2_help"));
			}
		}
		if (TestNote == 2)
		{
			static double ShotAt = 0.0;
			ShotAt = ShotAt <= 0.0 ? T : ShotAt;
			if (T > ShotAt + 1.0)
			{
				ShotAt = 0.0;
				Ship->bTacticalMap = false;
				Next();
			}
		}
		if (!War || (T > 220.0 && TestNote == 0))
		{
			Check(false, FString::Printf(TEXT("help called comes by jump (%s)"), War ? TEXT("not in time") : TEXT("the engagement ended first")));
			Next();
		}
	}
	else if (TestPhase == 4)
	{
		Log();
		// The raiders brought down (as by her guns), and anything that has come for them: the engagement is won, the bounty paid.
		if (War && !War->bOver)
		{
			for (const FFleetGroup& Each : War->Groups)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Side != War->PlayerSide ? Each.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
				{
					if (Craft.IsValid() && Craft->IsAlive() && T > 1.0)
					{
						Craft->TakeHit(1.0e6, Craft->GetActorLocation(), Ship);
					}
				}
			}
		}
		if (War && War->bOver && TestNote == 0)
		{
			TestNote = 1;
			const FSpaceJob* Job = Economy.Job(JobId);
			Check(War->Winner == War->PlayerSide && !War->bPlayerLost, FString::Printf(TEXT("%.0f s on, the engagement is won: %d of theirs destroyed, %d of hers"), T, War->Destroyed[1], War->Destroyed[0]));
			Check(Job && Job->State == FSpaceJob::EState::Done && Economy.Credits() >= TestCredits + Job->Reward, FString::Printf(TEXT("the bounty on the two she brought down is paid (%d cr of it; +%d cr in all, with salvage)"),
				Job ? Job->Reward : 0, Economy.Credits() - TestCredits));
			Next();
		}
		else if (!War || T > 60.0)
		{
			Check(false, TEXT("the engagement is won"));
			Next();
		}
	}
	else if (TestPhase == 5)
	{
		// The field cleared: the host that came by jump goes on its way, and the world has it back.
		if (!War)
		{
			int32 Commanded = 0;
			for (const ASpaceRaider* Each : Battle->Craft())
			{
				Commanded += Each->Command.bActive ? 1 : 0;
			}
			const FSpaceFleet* Host = Sim.Fleet(HostId);
			Check(Commanded == 0 && Host && Host->Shown == 0 && Battle->PlayerTeam < 0, FString::Printf(TEXT("%.0f s on, the field is cleared: nothing left under orders, %s that came by jump back to the world (%d ships)"), T,
				Host ? *Host->Name : TEXT("the help"), Host ? Host->Ships : 0));
			Next();
		}
		else if (T > 40.0)
		{
			Check(false, TEXT("the field is cleared after the engagement"));
			Next();
		}
	}
	else if (TestPhase == 6)
	{
		// A fight she has no part in: a patrol of a power she is at peace with, and Red Kites, at it twenty kilometres off.
		static TArray<TWeakObjectPtr<ASpaceRaider>> Kites;
		static int32 PatrolSide = -1;
		if (TestNote == 0 && T > 3.0)
		{
			ESpaceFaction Neutral = ESpaceFaction::None;
			for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
			{
				const ESpaceFaction Each = static_cast<ESpaceFaction>(Index);
				if (Neutral == ESpaceFaction::None && Each != ESpaceFaction::Kites && Each != Factions.Member() && !Factions.AtWar(Each, Factions.Member()) && !Factions.AttacksOnSight(Each))
				{
					Neutral = Each;
				}
			}
			const FVector There = Ship->GetActorLocation() + Ship->GetActorRightVector() * 2000000.0;
			Battle->SpawnCraft(There, 3, Neutral, ESpaceCraftRole::Fighter, There);
			Kites.Reset();
			for (ASpaceRaider* Each : Battle->SpawnCraft(There + Ship->GetActorForwardVector() * 200000.0, 3, ESpaceFaction::Kites, ESpaceCraftRole::Fighter, There))
			{
				Kites.Add(Each);
			}
			UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish] three of the %s and three Red Kites put up twenty kilometres off"), FSpaceFactions::Info(Neutral).Name);
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && ((War && War->PlayerSide < 0) || T > 30.0))
		{
			Check(War && War->PlayerSide < 0 && War->Sides.Num() == 2, War ? FString::Printf(TEXT("%.0f s on, a fight she has no part in is set out as an engagement: the %s against the %s; she has no side"), T,
				*War->Sides[0].Name, *War->Sides[1].Name) : FString(TEXT("a fight she has no part in becomes an engagement")));
			PatrolSide = War && War->Sides.Num() == 2 ? (War->Sides[0].Faction == ESpaceFaction::Kites ? 1 : 0) : -1;
			// She fires on the raiders.
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Kites)
			{
				if (Each.IsValid() && Each->IsAlive())
				{
					Each->TakeHit(4.0, Each->GetActorLocation(), Ship);
					break;
				}
			}
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2 && ((War && War->PlayerSide >= 0) || T > 10.0))
		{
			Check(War && War->PlayerSide == PatrolSide && Battle->PlayerTeam == PatrolSide, FString::Printf(TEXT("firing on the raiders, she takes the other side: on side %d (%s)"), War ? War->PlayerSide : -1,
				War && War->PlayerSide >= 0 ? *War->Sides[War->PlayerSide].Name : TEXT("none")));
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Kites)
			{
				if (Each.IsValid() && Each->IsAlive())
				{
					Each->TakeHit(100000.0, Each->GetActorLocation(), Ship);
				}
			}
			TestNote = 3;
			TestClock = 0.0;
		}
		else if (TestNote == 3 && ((War && War->bOver) || T > 40.0))
		{
			Check(War && War->bOver && War->Winner == War->PlayerSide, FString::Printf(TEXT("%.0f s on, the fight she took a side in is won"), T));
			Next();
		}
	}
	else if (TestPhase == 7)
	{
		if (!War || T > 40.0)
		{
			Check(!War, FString::Printf(TEXT("%.0f s on, that field is cleared too"), T));
			Next();
		}
	}
	else if (TestPhase == 8 || TestPhase == 9)
	{
		// Raiders after her goods: two come up on her with electronics in her hold, and hail her rather than fight. The
		// first time she puts the goods out the lock (they take them and go); the second, she refuses (they come on).
		const bool bPays = TestPhase == 8;
		if (TestNote == 0 && T > 2.0)
		{
			TestNote = 1;
			bShakedowns = true;
			if (bPays)
			{
				Economy.Load(ESpaceGood::Electronics, 20);
			}
			TestNumber = Economy.Hold().Count(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Electronics)));
			Battle->SpawnRaiders(Ship->GetActorLocation() - Ship->GetActorForwardVector() * 700000.0 + Ship->GetActorUpVector() * 150000.0, 2, 0);
		}
		if (TestNote == 1 && Shakedown.bOpen && T > TestLogAt + 3.0)
		{
			if (TestLogAt == 0.0)
			{
				TestLogAt = T; // (a moment for them to come round onto her quarter)
				return;
			}
			bool bQuiet = true;
			double Nearest = 1.0e9;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Shakedown.Raiders)
			{
				bQuiet = bQuiet && Each.IsValid() && Each->Command.bActive && Each->Command.Stance == ASpaceRaider::EStance::HoldFire;
				Nearest = Each.IsValid() ? FMath::Min(Nearest, FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation()) / 100.0) : Nearest;
			}
			Check(bQuiet && !War && MenuStack.IsOpen() && Shakedown.Tonnes > 0, FString::Printf(TEXT("%.0f s on, %d raiders hold off %.1f km from her, hailing: %d t of her %d t wanted (no fight yet; warned off, about %.0f%% would go)"),
				T, Shakedown.Raiders.Num(), Nearest / 1000.0, Shakedown.Tonnes, TestNumber, WarnOffChance() * 100.0));
			Wanted = Shakedown.Raiders;
			TestCredits = Shakedown.Tonnes;
			AnswerShakedown(bPays ? EShakedownAnswer::Pay : EShakedownAnswer::Refuse);
			TestNote = 2;
			TestLogAt = T;
		}
		if (TestNote == 2 && T > TestLogAt + 8.0)
		{
			const int32 Left = Economy.Hold().Count(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Electronics)));
			bool bGone = true;
			bool bInIt = false;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
			{
				bGone = bGone && (!Each.IsValid() || Each->HasFled());
				bInIt = bInIt || (Each.IsValid() && War && War->InBattle(Each.Get()));
			}
			if (bPays)
			{
				Check(Left == TestNumber - static_cast<int32>(TestCredits) && bGone && !War, FString::Printf(TEXT("she puts %d t out the lock (%d t left): they take it and go, no fight"), TestNumber - Left, Left));
			}
			else
			{
				Check(Left == TestNumber && !bGone && bInIt, FString::Printf(TEXT("she refuses: they come on, and it is a fight (%s)"), War ? TEXT("an engagement") : TEXT("none")));
			}
			Next();
		}
		else if (TestNote < 2 && T > 90.0)
		{
			Check(false, FString::Printf(TEXT("raiders after her goods hail her (%s)"), Shakedown.bOpen ? TEXT("hailing") : TEXT("no hail")));
			Next();
		}
	}
	else if (TestPhase == 10)
	{
		// The fight going badly for her (as if her shields had gone and her hull were holed): the raiders offer terms, the
		// whole hold for her life; she takes them, and they break off.
		if (TestNote == 0)
		{
			TestNote = 1;
			TestNumber = Economy.Hold().Count(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Electronics)));
			for (int32 Hit = 0; Hit < 2000 && (Ship->Shield() >= 0.05 || Ship->HullLevel() >= 0.3) && Ship->HullLevel() > 0.2; ++Hit)
			{
				Ship->TakeHit(15.0, Ship->GetActorLocation() + Ship->GetActorForwardVector() * 1500.0, nullptr);
			}
			UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish]   beaten: shields %.0f%%, hull %.0f%%, %d t of electronics aboard, %s"), Ship->Shield() * 100.0, Ship->HullLevel() * 100.0, TestNumber,
				War ? TEXT("the fight on") : TEXT("no fight on"));
		}
		if (TestNote == 1 && bTermsOpen && T > 1.0)
		{
			Check(War && MenuStack.IsOpen(), FString::Printf(TEXT("%.1f s on, the raiders offer terms: the whole hold for her life"), T));
			AnswerTerms(true);
			TestNote = 2;
			TestLogAt = T;
		}
		if (TestNote == 2 && T > TestLogAt + 8.0)
		{
			const int32 Left = Economy.Hold().Count(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Electronics)));
			bool bGone = true;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
			{
				bGone = bGone && (!Each.IsValid() || !Each->IsAlive() || Each->HasFled());
			}
			Check(Left == 0 && bGone, FString::Printf(TEXT("she takes them: %d t out the lock, and they break off (%s)"), TestNumber - Left, War && !War->bOver ? TEXT("the fight still on") : TEXT("the fight over")));
			Ship->Repair();
			Next();
		}
		else if (TestNote < 2 && T > 10.0)
		{
			Check(false, FString::Printf(TEXT("beaten (shields %.0f%%, hull %.0f%%), the raiders offer terms"), Ship->Shield() * 100.0, Ship->HullLevel() * 100.0));
			Next();
		}
	}
	else if (TestPhase == 11)
	{
		// Hailing a hauler: a Guild hauler alone, four kilometres off. She hails it (its news), then demands its cargo.
		static TWeakObjectPtr<ASpaceRaider> Hauler;
		if (TestNote == 0 && T > 2.0)
		{
			TestNote = 1;
			const TArray<ASpaceRaider*> Made = Battle->SpawnCraft(Ship->GetActorLocation() + Ship->GetActorRightVector() * 400000.0, 1, ESpaceFaction::Guild, ESpaceCraftRole::Hauler,
				Ship->GetActorLocation() + Ship->GetActorForwardVector() * 50000000.0);
			Hauler = Made.Num() > 0 ? Made[0] : nullptr;
		}
		if (TestNote == 1 && T > 4.0 && Hauler.IsValid())
		{
			TestNote = 2;
			OpenHail(Hauler.Get());
			Check(MenuStack.IsOpen(), FString::Printf(TEXT("hailed, %s answers (%d lines of news)"), *Hauler->Title(), NewsToTell(3).Num()));
			MenuStack.Close();
			const int32 Before = Factions.Standing(ESpaceFaction::Guild);
			const double Suspected = Sim.SuspicionOf(ESpaceFaction::Guild);
			const int32 HeldBefore = Economy.HoldUsed();
			const double Chance = CargoDemandChance(Hauler.Get());
			int32 Tonnes = 0;
			const EHailDemand Came = DemandCargo(Hauler.Get(), Tonnes);
			int32 Again = 0;
			const EHailDemand Twice = DemandCargo(Hauler.Get(), Again);
			Check(Chance > 0.4, FString::Printf(TEXT("a lone hauler against her ship would hand over its cargo %.0f%% of the time"), Chance * 100.0));
			Check(Came == EHailDemand::Paid ? Tonnes > 0 && Economy.HoldUsed() == HeldBefore + Tonnes : Came == EHailDemand::Refused && Hauler->HasFled(),
				Came == EHailDemand::Paid ? FString::Printf(TEXT("told to, it hands over its cargo: %d t aboard"), Tonnes) : FString(TEXT("told to, it refuses and runs")));
			Check(Factions.Standing(ESpaceFaction::Guild) < Before && Sim.SuspicionOf(ESpaceFaction::Guild) > Suspected, FString::Printf(TEXT("the Guild think the worse of her for it: %d, from %d; and suspect her the more: %.0f, from %.0f"),
				Factions.Standing(ESpaceFaction::Guild), Before, Sim.SuspicionOf(ESpaceFaction::Guild), Suspected));
			Check(Twice == EHailDemand::TooSoon || Twice == EHailDemand::NoOne, TEXT("told again at once: no new answer"));
			Next();
		}
		else if (TestNote < 2 && T > 15.0)
		{
			Check(false, TEXT("a hauler to hail"));
			Next();
		}
	}
	else if (TestPhase == 12 || TestPhase == 13)
	{
		// A lawful power's patrol stops her with arms in her hold: the first time she lets them search (arms they mind
		// are taken, a fine); the second, she refuses (they open fire, and it is a fight).
		const bool bLets = TestPhase == 12;
		static ESpaceFaction Law = ESpaceFaction::None;
		if (TestNote == 0 && T > 2.0)
		{
			TestNote = 1;
			Law = ESpaceFaction::None;
			for (const ESpaceFaction Each : {ESpaceFaction::Concord, ESpaceFaction::Commonwealth, ESpaceFaction::Freeholders, ESpaceFaction::Guild})
			{
				const bool bFits = !Factions.AttacksOnSight(Each) && !Sim.IsPirate(Each) && Each != Factions.Member();
				if (bFits && (Law == ESpaceFaction::None || (!Sim.IsContrabandFor(Law, ESpaceGood::Ordnance, Factions) && Sim.IsContrabandFor(Each, ESpaceGood::Ordnance, Factions))))
				{
					Law = Each;
				}
			}
			if (Law == ESpaceFaction::None)
			{
				Check(false, TEXT("a lawful power at peace with her, to stop her"));
				Next();
				return;
			}
			if (bLets)
			{
				Economy.Load(ESpaceGood::Ordnance, 3);
			}
			bInspections = true;
			InspectionOdds = 1.0;
			TestNumber = Economy.Held(ESpaceGood::Ordnance);
			TestCredits = Economy.Credits();
			TestLogAt = Factions.Standing(Law);
			Battle->SpawnCraft(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 600000.0, 2, Law, ESpaceCraftRole::Fighter, Ship->GetActorLocation() + Ship->GetActorForwardVector() * 600000.0);
		}
		if (TestNote == 1 && Inspection.bOpen)
		{
			bool bQuiet = true;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Inspection.Patrol)
			{
				bQuiet = bQuiet && Each.IsValid() && Each->Command.Stance == ASpaceRaider::EStance::HoldFire;
			}
			Check(bQuiet && MenuStack.IsOpen() && (!War || War->bOver), FString::Printf(TEXT("%.0f s on, a %s patrol of %d stops her and hails her (a bribe of %d cr, taken about %.0f%% of the time)"), T,
				FSpaceFactions::Info(Law).Short, Inspection.Patrol.Num(), InspectionBribe(), BribeTaken() * 100.0));
			Wanted = Inspection.Patrol;
			AnswerInspection(bLets ? EInspectionAnswer::Submit : EInspectionAnswer::Refuse);
			TestNote = 2;
			TestClock = 0.0;
		}
		if (TestNote == 2 && T > (bLets ? 1.0 : 8.0))
		{
			if (bLets)
			{
				const bool bMinds = Sim.IsContrabandFor(Law, ESpaceGood::Ordnance, Factions) || Inspection.Result == TEXT("arms found");
				Check(bMinds ? Economy.Held(ESpaceGood::Ordnance) == 0 && Economy.Credits() < TestCredits && Factions.Standing(Law) < static_cast<int32>(TestLogAt)
					: Inspection.Result == TEXT("clean") && Economy.Held(ESpaceGood::Ordnance) == TestNumber,
					FString::Printf(TEXT("searched (%s): %d t of arms left of %d, %d cr fine, standing %d from %.0f"), *Inspection.Result, Economy.Held(ESpaceGood::Ordnance), TestNumber,
						TestCredits - Economy.Credits(), Factions.Standing(Law), TestLogAt));
			}
			else
			{
				bool bOut = false;
				bool bInIt = false;
				for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
				{
					bOut = bOut || (Each.IsValid() && Each->IsHostile());
					bInIt = bInIt || (Each.IsValid() && War && War->InBattle(Each.Get()));
				}
				Check(bOut && bInIt && Inspection.Result == TEXT("refused"), FString::Printf(TEXT("she refuses: the patrol opens fire, and it is a fight (%s)"), War ? TEXT("an engagement") : TEXT("none")));
			}
			Next();
		}
		else if (TestNote < 2 && T > 30.0)
		{
			Check(false, TEXT("a patrol stops her"));
			Next();
		}
	}
	else if (TestPhase == 14)
	{
		// A mayday: haulers set on by raiders near her call for help; she takes their part, the raiders are seen off, and
		// the haulers pay her for it.
		static ESpaceFaction Hauling = ESpaceFaction::None;
		if (TestNote == 0)
		{
			// (The patrol she refused, seen off first, and her ship made good.)
			for (ASpaceRaider* Each : Battle->Craft())
			{
				if (Each && Each->IsAlive() && Each->IsHostile())
				{
					Each->TakeHit(1.0e6, Each->GetActorLocation(), Ship);
				}
			}
			Ship->Repair();
			TestNote = 1;
		}
		if (TestNote == 1 && !War && T > 3.0)
		{
			Hauling = ESpaceFaction::None;
			for (const ESpaceFaction Each : {ESpaceFaction::Freeholders, ESpaceFaction::Commonwealth, ESpaceFaction::Concord, ESpaceFaction::Combine})
			{
				Hauling = Hauling == ESpaceFaction::None && !Factions.AttacksOnSight(Each) && !Sim.IsPirate(Each) ? Each : Hauling;
			}
			const FVector At = Ship->GetActorLocation() + Ship->GetActorForwardVector() * 600000.0 + Ship->GetActorRightVector() * 200000.0;
			Battle->SpawnCraft(At, 2, Hauling, ESpaceCraftRole::Hauler, At + Ship->GetActorForwardVector() * 50000000.0);
			Battle->SpawnCraft(At + Ship->GetActorForwardVector() * 250000.0, 2, ESpaceFaction::Kites, ESpaceCraftRole::Fighter, At);
			TestNote = 2;
			TestClock = 0.0;
		}
		if (TestNote == 2 && War && War->PlayerSide < 0 && MaydaySide >= 0)
		{
			Check(MaydayFaction == Hauling, FString::Printf(TEXT("%.0f s on, %d %s haulers set on by raiders call for help (on the %s' side)"), T, MaydayCraft.Num(),
				FSpaceFactions::Info(Hauling).Short, *War->Sides[MaydaySide].Name));
			TestCredits = Economy.Credits();
			TestLogAt = Factions.Standing(Hauling);
			TestNumber = MaydaysAnswered;
			TakeSide(MaydaySide);
			// (As if her guns had seen the raiders off.)
			for (ASpaceRaider* Each : Battle->Craft())
			{
				if (Each && Each->IsAlive() && Each->Faction() == ESpaceFaction::Kites)
				{
					Each->TakeHit(1.0e6, Each->GetActorLocation(), Ship);
				}
			}
			TestNote = 3;
			TestClock = 0.0;
		}
		if (TestNote == 3 && (!War || War->bOver) && T > 2.0)
		{
			Check(MaydaysAnswered > TestNumber && Economy.Credits() >= TestCredits + 250 && Factions.Standing(Hauling) > static_cast<int32>(TestLogAt),
				FString::Printf(TEXT("the raiders seen off, the haulers thank her: +%d cr, their people's standing of her %d from %.0f"), Economy.Credits() - TestCredits,
					Factions.Standing(Hauling), TestLogAt));
			Next();
		}
		else if ((TestNote < 3 && T > 60.0) || (TestNote == 3 && T > 30.0))
		{
			Check(false, FString::Printf(TEXT("haulers set on by raiders call for help, and are seen through it (%s)"), TestNote < 3 ? TEXT("no call") : TEXT("not settled")));
			Next();
		}
	}
	else if (TestPhase == 15)
	{
		// Hunted: wanted by the Freeholders, she has their marshals sent after her; they come up quiet and hail her, and
		// she pays the fine: no longer wanted, and they go home.
		const ESpaceFaction Law = ESpaceFaction::Freeholders;
		if (TestNote == 0)
		{
			// (Anything of the earlier steps still out for her seen off first.)
			for (ASpaceRaider* Each : Battle->Craft())
			{
				if (Each && Each->IsAlive() && Each->IsHostile())
				{
					Each->TakeHit(1.0e6, Each->GetActorLocation(), Ship);
				}
			}
			TestNote = 10;
		}
		if (TestNote == 10 && T > 3.0 && !War)
		{
			Sim.SuspectPlayer(Law, 80.0, TEXT("a check's say-so"), Factions);
			Economy.Pay(10000);
			bHunters = true;
			const bool bSent = Sim.IsWantedBy(Law) && SendHunters(Law);
			Check(bSent, FString::Printf(TEXT("wanted by the Freeholders (suspicion %.0f), she has their marshals sent after her"), Sim.SuspicionOf(Law)));
			TestNote = bSent ? 1 : 3;
			TestCredits = Economy.Credits();
			TestNumber = FineOwed(Law);
			TestClock = 0.0;
		}
		if (TestNote == 1 && Hunt.bHailed)
		{
			bool bQuiet = true;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Hunt.Marshals)
			{
				bQuiet = bQuiet && Each.IsValid() && Each->Command.Stance == ASpaceRaider::EStance::HoldFire;
			}
			Check(bQuiet && MenuStack.IsOpen() && (!War || War->bOver), FString::Printf(TEXT("%.0f s on, %d marshals come up quiet and hail her: come quietly for %d cr"), T, Hunt.Marshals.Num(), TestNumber));
			Wanted = Hunt.Marshals;
			AnswerHunters(EHuntedAnswer::PayFine);
			TestNote = 2;
			TestClock = 0.0;
		}
		if (TestNote == 2 && T > 3.0)
		{
			bool bGone = true;
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Wanted)
			{
				bGone = bGone && (!Each.IsValid() || Each->HasFled());
			}
			Check(!Sim.IsWantedBy(Law) && Economy.Credits() == TestCredits - TestNumber && bGone && Hunt.Result == TEXT("paid"),
				FString::Printf(TEXT("she pays %d cr: no longer wanted by them (suspicion %.0f), and the marshals go home"), TestCredits - Economy.Credits(), Sim.SuspicionOf(Law)));
			TestNote = 3;
		}
		if (TestNote == 3)
		{
			Next();
		}
		else if ((TestNote == 1 || TestNote == 10) && T > 90.0)
		{
			Check(false, TestNote == 1 ? TEXT("the marshals come up and hail her") : TEXT("the field clear, for the marshals"));
			Next();
		}
	}
	else
	{
		GetWorld()->GetWorldSettings()->SetTimeDilation(1.0f);
		UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceSkirmish, Display, TEXT("[skirmish] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = ASpaceCharacter::FCommands();
}
