// A siege fought in, run by `python3 Tools/ue.py siege`: the player, a lord of the Combine at war with the Freeholders,
// raises a host and has it lay siege to Fallow. Out over Fallow, the garrison comes up as ships against the host's;
// each one shot down (as by the player's guns) is one the fewer in the world's garrison, and with none left, the place
// falls to the Combine.

#include "SpaceGameMode.h"

#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceSiege, Display, All);

void ASpaceGameMode::TickSiegeTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("siege"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceSiege, Display, TEXT("[siege] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("siege_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, true, false);
	};
	const auto Garrison = [this]()
	{
		const FSpaceSettlement* Town = Sim.Settlements().FindByPredicate([](const FSpaceSettlement& Each) { return Each.Place == FSpaceSystem::Outpost; });
		return Town ? Town->Garrison : -1.0;
	};
	const int32 Place = FSpaceSystem::Outpost;

	if (TestPhase == 0)
	{
		if (!Sim.IsBuilt())
		{
			Check(false, TEXT("the world is running (-LivingWorld)"));
			TestPhase = 9;
			return;
		}
		// Sworn to the Combine, talked of, at war with the Freeholders: a host raised and sent to Fallow.
		Factions.Adjust(ESpaceFaction::Combine, 60.0, TEXT("work done for them"));
		Check(Factions.Join(ESpaceFaction::Combine), TEXT("sworn to the Combine"));
		Factions.SetRank(4);
		Sim.SetPlayer(ESpaceFaction::Combine, 4, Factions);
		Sim.AddRenown(200);
		Sim.ForceWar(ESpaceFaction::Combine, ESpaceFaction::Freeholders, Factions);
		const FString Raised = Sim.RaisePlayerHost(Factions);
		const FSpaceFleet* Host = Sim.PlayerHost();
		Check(Raised.IsEmpty() && Host, FString::Printf(TEXT("a host is raised (%s)"), Raised.IsEmpty() ? *FString::Printf(TEXT("%d ships"), Host ? Host->Ships : 0) : *Raised));
		if (!Host)
		{
			TestPhase = 9;
			return;
		}
		Sim.SendPlayerHost(Place, Factions);
		Sim.SetBesieging(Host->Id, Place);
		TestLow = Host->Id;
		TestCredits = FMath::RoundToInt32(Garrison() * 10.0);
		Check(Sim.UnderSiege(Place), FString::Printf(TEXT("it lays siege to Fallow, whose garrison is %.1f"), Garrison()));
		Check(Factions.AttacksOnSight(ESpaceFaction::Freeholders), TEXT("at war with the Combine, the Freeholders treat her as an enemy"));
		// The ship out over Fallow, forty kilometres off the point its traffic comes and goes by, facing it.
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(Place, Up);
		const planet::Vec3d Side = planet::normalized(planet::cross(Up, planet::Vec3d(0.0, 0.0, 1.0)));
		const FVector AtCm = PlanetUnreal::Position(SkyM + Side * 40000.0);
		Ship->SeatPilot(Walker);
		Ship->PlaceInFlight(Planet, AtCm, (PlanetUnreal::Position(SkyM) - AtCm).GetSafeNormal(), PlanetUnreal::Direction(Up));
		Next();
	}
	else if (TestPhase == 1)
	{
		// Out there with her host laying siege: the garrison comes up against it, as an engagement she commands.
		const FSpaceFleetBattle* War = FleetBattle();
		const FFleetGroup* Garrison_ = War ? War->Groups.FindByPredicate([Place](const FFleetGroup& Each) { return Each.GarrisonPlace == Place; }) : nullptr;
		const FFleetGroup* HostGroup = War ? War->Groups.FindByPredicate([this](const FFleetGroup& Each) { return Each.WorldFleet == static_cast<int32>(TestLow) && !Each.bSquadron; }) : nullptr;
		if (Garrison_ && HostGroup && TestNote == 0)
		{
			TestNote = 1;
			TestLogAt = T;
			const ASpaceRaider* Theirs = Garrison_->Members.Num() > 0 ? Garrison_->Members[0].Get() : nullptr;
			const bool bFoes = Theirs && Theirs->IsHostile();
			Check(bFoes && HostGroup->Side == War->PlayerSide && War->PlayerPost == EFleetPost::FleetCaptain,
				FString::Printf(TEXT("%.0f s out: Fallow's garrison comes up as %d warships (her enemies) against her host's %d, and she commands"), T, War->Alive(*Garrison_), War->Alive(*HostGroup)));
		}
		if (TestNote == 1 && T > TestLogAt + 6.0)
		{
			Ship->bTacticalMap = true;
		}
		if (TestNote == 1 && T > TestLogAt + 8.0 && CommandView.bOpen)
		{
			Picture(TEXT("1_over_fallow"));
			TestNote = 2;
		}
		if (TestNote == 2 && T > TestLogAt + 9.5)
		{
			Ship->bTacticalMap = false;
			// Told to form on her: they do.
			FSpaceFleetBattle* Going = FleetBattle();
			FFleetOrders Form = HostGroup->Ordered;
			Form.Move = EFleetMove::Follow;
			Going->Give(HostGroup->Id, Form, GetWorld()->GetTimeSeconds());
			Check(Going->Group(HostGroup->Id)->Acting.Move == EFleetMove::Follow, TEXT("told to form on her, her host does (at once: her own orders)"));
			Next();
		}
		else if (T > 40.0 && TestNote == 0)
		{
			Check(false, FString::Printf(TEXT("the garrison (%s) and the host (%s) are set out over Fallow"), Garrison_ ? TEXT("up") : TEXT("not up"), HostGroup ? TEXT("up") : TEXT("not up")));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 2)
	{
		// First, over the ground: with the better of it overhead, her host puts troops down by dropship, and Fallow's
		// watch turns out against them (if Fallow has ground of its own to fight on, here).
		if (TestNote == 0)
		{
			// (She commands the besiegers: the troops go down on her order.)
			bTroopsOrdered = T > 3.0 ? true : bTroopsOrdered;
			static bool bLanderSeen = false;
			for (const ASpaceRaider* Each : Battle->Craft())
			{
				bLanderSeen = bLanderSeen || (Each && Each->Part() == ESpaceCraftRole::Lander);
			}
			if (!SiteOf(Place))
			{
				UE_LOG(LogSpaceSiege, Display, TEXT("[siege] Fallow has no ground of its own loaded here: no assault on foot"));
				TestNote = 2;
			}
			else if (AssaultPlace >= 0 && RaidPlace == Place && T > TestLogAt + 15.0)
			{
				int32 Troops = 0;
				int32 Watch = 0;
				for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
				{
					Troops += IsValid(Each) && !Each->IsDead() ? 1 : 0;
				}
				for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
				{
					Watch += IsValid(Each) && !Each->IsDead() ? 1 : 0;
				}
				Check(RaidPlace == Place && Troops + Watch > 0 && bLanderSeen, FString::Printf(TEXT("troops down at Fallow by dropship, %d of them still on their feet against %d of the watch turned out"),
					Troops, Watch));
				TestNote = 2;
			}
			else if (AssaultPlace >= 0 && RaidPlace == Place && TestLogAt < 1.0)
			{
				TestLogAt = T; // (out of the dropship: give them a while)
			}
			else if (T > 120.0)
			{
				Check(false, FString::Printf(TEXT("troops put down at Fallow (the air %.0f against %.0f)"), FleetBattle() ? FleetBattle()->Power(0) : 0.0, FleetBattle() ? FleetBattle()->Power(1) : 0.0));
				TestNote = 2;
			}
			return;
		}
		if (TestNote == 2)
		{
			TestNote = 3;
			TestClock = 0.0;
			TestLogAt = 0.0;
			// (And a second wave after them, on her order: F10 again.)
			bSecondWaveOrdered = AssaultWaves == 1;
			TestNumber = RaidFolk.Num();
			return;
		}
		if (TestNote == 3 && AssaultWaves == 2 && TroopsAboard == 0 && SiteOf(Place))
		{
			TestNote = 4;
			Check(RaidPlace == Place && RaidFolk.Num() > 0, FString::Printf(TEXT("a second wave down at Fallow, %.0f s on: %d troops put down in all (%d before)"), T, RaidFolk.Num(), TestNumber));
			// The watch cut down to its last (as by the troops' fire): it breaks, and the troops have the place.
			int32 Spared = 0;
			for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
			{
				if (IsValid(Each) && !Each->IsDead())
				{
					Each->TakeHit(1.0e4, Each->GetActorLocation(), nullptr);
				}
			}
			for (AActor* Each : SiteOf(Place)->Folk())
			{
				ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
				// (Two of those at their posts spared, so it is their nerve that settles it.)
				if (Npc && Npc->IsFighter() && !Npc->IsHostile() && !Npc->IsDead() && (Npc->IsAway() || Spared++ >= 2))
				{
					Npc->TakeHit(1.0e4, Npc->GetActorLocation(), nullptr);
				}
			}
			TestLow = T;
		}
		if (TestNote == 4 && (AssaultWaves == 3 || T > TestLow + 8.0))
		{
			TestNote = 5;
			Check(bWatchBroken && AssaultWaves == 3, FString::Printf(TEXT("%.0f s after it was cut down to two, Fallow's watch %s, and the troops %s"), T - TestLow,
				bWatchBroken ? TEXT("breaks") : TEXT("holds"), AssaultWaves == 3 ? TEXT("have the place") : TEXT("do not")));
		}
		// The garrison's ships shot down, one every two seconds, as by her guns: each is a share of the garrison gone. (Once
		// the second wave is down: the place falling first would leave it nothing to come down to.)
		if (T > TestLogAt + 2.0 && (AssaultWaves != 2 || TroopsAboard == 0 || T > 45.0))
		{
			TestLogAt = T;
			if (const FSpaceFleetBattle* War = FleetBattle())
			{
				for (const FFleetGroup& Each : War->Groups)
				{
					bool bShot = false;
					for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.GarrisonPlace == Place ? Each.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
					{
						if (Craft.IsValid() && Craft->IsAlive() && !bShot)
						{
							Craft->TakeHit(1.0e6, Craft->GetActorLocation(), Ship);
							bShot = true;
						}
					}
					if (bShot)
					{
						break;
					}
				}
			}
			UE_LOG(LogSpaceSiege, Display, TEXT("[siege]   %.0f s: the garrison is %.1f"), T, Garrison());
		}
		if (Garrison() <= 0.3)
		{
			if (SiteOf(Place))
			{
				Check(AssaultWaves >= 2, FString::Printf(TEXT("the second wave %s"), AssaultWaves == 3 ? (TestNote >= 4 ? TEXT("is down, and the place taken") : TEXT("not wanted: Fallow already held on the ground"))
					: AssaultWaves == 2 ? (TestNote >= 4 ? TEXT("is down") : TEXT("is sent")) : TestNote >= 4 ? TEXT("is down, and the place taken") : TEXT("is sent")));
			}
			Check(Garrison() < TestCredits / 10.0, FString::Printf(TEXT("the garrison shot down over it, from %.1f to %.1f, in %.0f s"), TestCredits / 10.0, Garrison(), T));
			Next();
		}
		else if (T > 120.0)
		{
			Check(false, FString::Printf(TEXT("the garrison is shot down (%.1f left)"), Garrison()));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 3)
	{
		// The world looks at its sieges: Fallow cannot hold out.
		Sim.Tick(DeltaSeconds * 30.0, System, Economy, Factions);
		if (Factions.Owner(Place) == ESpaceFaction::Combine || T > 30.0)
		{
			Check(Factions.Owner(Place) == ESpaceFaction::Combine, FString::Printf(TEXT("Fallow falls to the Combine: it is now held by %s"),
				Factions.Owner(Place) < ESpaceFaction::Count ? FSpaceFactions::Info(Factions.Owner(Place)).Name : TEXT("nobody")));
			Next();
		}
	}
	else if (TestPhase == 4)
	{
		// And with the siege over, what was put up over it is gone.
		if (T > 3.0 && TestNote == 0)
		{
			TestNote = 1;
			const FSpaceFleetBattle* War = FleetBattle();
			Check(!War || War->bOver || !War->Groups.ContainsByPredicate([this, Place](const FFleetGroup& Each) { return Each.GarrisonPlace == Place && FleetBattle()->Alive(Each) > 0; }),
				TEXT("with Fallow taken, nothing of its garrison is left fighting"));
			Picture(TEXT("2_after"));
		}
		if (T > 5.0)
		{
			TestPhase = 9;
		}
	}
	if (TestPhase == 9)
	{
		UE_LOG(LogSpaceSiege, Display, TEXT("[siege] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceSiege, Display, TEXT("[siege] done"));
		TestPhase = 10;
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
}
