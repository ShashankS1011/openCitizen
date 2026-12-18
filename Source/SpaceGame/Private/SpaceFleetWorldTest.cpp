// A fleet battle from the world, run by `python3 Tools/ue.py fleetworld`: the player, a lord of the Combine at war with
// the Freeholders, has their host out over Fallow when a Freeholder lord's host comes there. The game sets the battle
// out from the two hosts (the player commanding theirs), the world leaves them be while it is fought, every ship lost
// in it is lost to the world, and when it is over the beaten host makes for home. Then the player's host lays siege to
// Fallow, and its garrison comes up against it as a fleet of its own.

#include "SpaceGameMode.h"

#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceFleetWorld, Display, All);

void ASpaceGameMode::TickFleetWorldTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("fleetworld"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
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
		const FString File = ShotDir / FString::Printf(TEXT("fleetworld_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	static int32 Ours = -1;
	static int32 Theirs = -1;
	const int32 Place = FSpaceSystem::Outpost;
	FSpaceFleetBattle* War = FleetWar.Get();
	const auto Ships = [this](const int32 Id) { const FSpaceFleet* Of = Sim.Fleet(Id); return Of ? Of->Ships : -1; };
	const auto Shown = [this](const int32 Id) { const FSpaceFleet* Of = Sim.Fleet(Id); return Of ? Of->Shown : -1; };
	// Ending a battle that drags on: the retreat sounded and the player's ship away, as if jumping out.
	const auto WindUp = [this, Now]()
	{
		if (FSpaceFleetBattle* Going = FleetWar.Get(); Going && !Going->bOver)
		{
			Going->SoundRetreat(Going->PlayerSide, Now);
			const FVector Away = (Going->CentreOf(Going->PlayerSide) - Going->CentreOf(Going->PlayerSide == 0 ? 1 : 0)).GetSafeNormal(UE_SMALL_NUMBER, -Ship->GetActorForwardVector());
			Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Away * 4000000.0, Away, Going->Up);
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
		// Sworn to the Combine, of rank and talked of, at war with the Freeholders; a host of theirs and one of the
		// Freeholders' both out over Fallow, and the player there.
		Factions.Adjust(ESpaceFaction::Combine, 60.0, TEXT("work done for them"));
		Factions.Join(ESpaceFaction::Combine);
		Factions.SetRank(4);
		Sim.SetPlayer(ESpaceFaction::Combine, 4, Factions);
		Sim.AddRenown(200);
		Sim.ForceWar(ESpaceFaction::Combine, ESpaceFaction::Freeholders, Factions);
		const FString Raised = Sim.RaisePlayerHost(Factions);
		const FSpaceFleet* Host = Sim.PlayerHost();
		if (!Host)
		{
			Check(false, FString::Printf(TEXT("a host is raised (%s)"), *Raised));
			TestPhase = 9;
			return;
		}
		Ours = Host->Id;
		Theirs = Sim.SpawnHost(ESpaceFaction::Freeholders, Place, 5, Factions);
		// (And another Combine host elsewhere in Helion, in port at Highport: to be called to the battle.)
		TestShots = Sim.SpawnHost(ESpaceFaction::Combine, FSpaceSystem::Station, 3, Factions);
		Sim.PlaceFleet(TestShots, FSpaceSystem::Station, true);
		Sim.PlaceFleet(Ours, Place);
		Sim.PlaceFleet(Theirs, Place);
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(Place, Up);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector Side = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		Ship->SeatPilot(Walker);
		Ship->PlaceInFlight(Planet, PlanetUnreal::Position(SkyM) + Side * 2000000.0, -Side, UpCm);
		Check(true, FString::Printf(TEXT("your host (%d ships) and %s (%d ships) are out over Fallow, and you with them"), Ships(Ours), *Sim.Fleet(Theirs)->Name, Ships(Theirs)));
		GetWorld()->GetWorldSettings()->SetTimeDilation(2.0f);
		WorldBattleClock = 0.0;
		WorldBattleCalm = 0.0;
		Next();
	}
	else if (TestPhase == 1)
	{
		// The game sees them meet, and sets out the battle.
		if (War && TestNote == 0)
		{
			TestNote = 1;
			int32 Warships[2] = {0, 0};
			int32 Fighters[2] = {0, 0};
			bool bFromWorld = false;
			for (const FFleetGroup& Each : War->Groups)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
				{
					(Craft.IsValid() && Craft->IsCapital() ? Warships : Fighters)[FMath::Clamp(Each.Side, 0, 1)] += Craft.IsValid() ? 1 : 0;
				}
				bFromWorld |= Each.WorldFleet == Ours || Each.WorldFleet == Theirs;
			}
			Check(bFromWorld && War->PlayerPost == EFleetPost::FleetCaptain && Warships[0] > 0 && Warships[1] > 0,
				FString::Printf(TEXT("%.0f s on, a battle is set out from the two hosts: yours as %d warships and %d fighters, theirs as %d and %d; you command it"), T, Warships[0], Fighters[0],
					Warships[1], Fighters[1]));
			Check(Shown(Ours) > 0 && Shown(Theirs) > 0, TEXT("while it is fought, the world leaves both hosts be"));
			TestNumber = Ships(Ours) + Ships(Theirs);
			// Help called: the Combine's other host, in port at Meridian, comes by jump.
			CallReinforcements(true);
			const bool bCalled = WorldInbound.ContainsByPredicate([this](const FWorldInbound& Each) { return Each.Fleet == TestShots; });
			Check(bCalled, FString::Printf(TEXT("help is called: %d fleets of the system's on their way by jump, %s among them"), WorldInbound.Num(), *Sim.Fleet(TestShots)->Name));
			// The fleet captain's orders: their host ahead on the enemy, aggressive; the rest as their leaders see fit.
			for (const FFleetGroup& Each : War->Groups)
			{
				if (Each.Side != War->PlayerSide)
				{
					continue;
				}
				if (Each.WorldFleet == Ours && !Each.bSquadron)
				{
					FFleetOrders Ahead = Each.Ordered;
					Ahead.Move = EFleetMove::Advance;
					Ahead.Stance = ASpaceRaider::EStance::Aggressive;
					Ahead.Formation = EFleetFormation::Line;
					War->Give(Each.Id, Ahead, Now);
				}
				else if (!Each.bPlayers)
				{
					War->Delegate(Each.Id, true);
				}
			}
			Ship->bTacticalMap = true;
		}
		if (TestNote == 1 && T > 3.0 && CommandView.bOpen)
		{
			TestNote = 2;
			Picture(TEXT("1_command"));
		}
		if (TestNote == 2 && T > 4.5)
		{
			Ship->bTacticalMap = false;
			Next();
		}
		if (!War && T > 20.0)
		{
			Check(false, TEXT("a battle is set out when the two hosts meet"));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 2)
	{
		// Fought; what is lost in it is lost to the world as it goes.
		if (T >= TestLogAt && War)
		{
			TestLogAt = T + 20.0;
			int32 Fired[2] = {0, 0};
			double Apart = 0.0;
			for (const FFleetGroup& Each : War->Groups)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
				{
					Fired[FMath::Clamp(Each.Side, 0, 1)] += Craft.IsValid() ? Craft->ShotsFired : 0;
				}
			}
			Apart = FVector::Dist(War->CentreOf(0), War->CentreOf(1)) / 100000.0;
			UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld]   %.0f s: your host %d ships, theirs %d; in the battle, strength %.0f against %.0f, %.1f km apart, %d and %d shots fired"), T, Ships(Ours),
				Ships(Theirs), War->Power(0), War->Power(1), Apart, Fired[0], Fired[1]);
			// Each group: where it is against the nearest enemy, what it is doing.
			for (const FFleetGroup& Each : War->Groups)
			{
				double Nearest = 1.0e12;
				FVector Mid = FVector::ZeroVector;
				int32 Count = 0;
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
				{
					if (!Craft.IsValid() || !Craft->IsAlive())
					{
						continue;
					}
					Mid += Craft->GetActorLocation();
					++Count;
					for (const FFleetGroup& Other : War->Groups)
					{
						for (const TWeakObjectPtr<ASpaceRaider>& Foe : Other.Side != Each.Side ? Other.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
						{
							if (Foe.IsValid() && Foe->IsAlive())
							{
								Nearest = FMath::Min(Nearest, FVector::Dist(Foe->GetActorLocation(), Craft->GetActorLocation()));
							}
						}
					}
				}
				UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld]     side %d %-28s %d up, nearest enemy %.1f km, %.1f km off its place%s: %s"), Each.Side, *Each.Name, Count, Nearest / 100000.0,
					Count > 0 ? FVector::Dist(Mid / Count, Each.Anchor) / 100000.0 : 0.0, Each.bDelegated ? TEXT(" (their call)") : TEXT(""), *Each.Doing);
			}
		}
		if (War && TestNote == 0 && War->Groups.ContainsByPredicate([this](const FFleetGroup& Each) { return Each.WorldFleet == TestShots; }))
		{
			TestNote = 1;
			Check(true, FString::Printf(TEXT("%.0f s on, %s arrives by jump and joins the battle"), T, *Sim.Fleet(TestShots)->Name));
		}
		if (T > 200.0 && War && !War->bOver && TestNote <= 1)
		{
			if (TestNote == 0)
			{
				Check(false, TEXT("the help called arrives by jump"));
			}
			TestNote = 2;
			WindUp();
		}
		if (!War || War->bOver)
		{
			const int32 Now_ = Ships(Ours) + Ships(Theirs);
			Check(Now_ < TestNumber, FString::Printf(TEXT("the ships lost in it are lost to the world: the two hosts had %d ships between them, now %d"), TestNumber, Now_));
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// Over: the world has its fleets back, the beaten making for home.
		if (T > 2.0)
		{
			const FSpaceFleet* A = Sim.Fleet(Ours);
			const FSpaceFleet* B = Sim.Fleet(Theirs);
			Check(Shown(Ours) <= 0 && Shown(Theirs) <= 0, TEXT("the battle over, the world has both hosts back"));
			const bool bRouted = War && War->Winner == War->PlayerSide ? (!B || B->State != FSpaceFleet::EState::Working) : (!A || A->State != FSpaceFleet::EState::Working);
			Check(bRouted, FString::Printf(TEXT("the %s won; the beaten host makes for home"), War && War->Winner == War->PlayerSide ? TEXT("Combine") : TEXT("Freeholders")));
			Next();
		}
	}
	else if (TestPhase == 4)
	{
		// The siege: what is left of the player's host lays siege to Fallow, and the garrison comes up.
		if (TestNote == 0 && T > 22.0)
		{
			TestNote = 1;
			if (Ships(Ours) <= 0)
			{
				Check(true, TEXT("(your host is gone: no siege to lay)"));
				TestPhase = 9;
				return;
			}
			Sim.SetBesieging(Ours, Place);
			WorldBattleCalm = 0.0;
			WorldBattleClock = 0.0;
			TestNumber = 0;
			if (const FSpaceSettlement* Town = Sim.Settlement(Place))
			{
				TestHigh = Town->Garrison;
			}
			planet::Vec3d Up;
			const planet::Vec3d SkyM = PortSkyM(Place, Up);
			const FVector UpCm = PlanetUnreal::Direction(Up);
			const FVector Side = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			Ship->PlaceInFlight(Planet, PlanetUnreal::Position(SkyM) + Side * 2000000.0, -Side, UpCm);
		}
		if (TestNote == 1 && War && !War->bOver)
		{
			TestNote = 2;
			bool bGarrison = false;
			for (const FFleetGroup& Each : War->Groups)
			{
				bGarrison |= Each.GarrisonPlace == Place && War->Alive(Each) > 0;
			}
			Check(bGarrison, FString::Printf(TEXT("laying siege, your host is met by Fallow's garrison (%.1f strong) as a fleet: %d groups in the battle"), TestHigh, War->Groups.Num()));
			for (const FFleetGroup& Each : War->Groups)
			{
				if (Each.Side != War->PlayerSide)
				{
					continue;
				}
				if (Each.WorldFleet == Ours && !Each.bSquadron)
				{
					FFleetOrders Ahead = Each.Ordered;
					Ahead.Move = EFleetMove::Advance;
					Ahead.Stance = ASpaceRaider::EStance::Aggressive;
					War->Give(Each.Id, Ahead, Now);
				}
				else if (!Each.bPlayers)
				{
					War->Delegate(Each.Id, true);
				}
			}
		}
		if (TestNote == 2 && T > 120.0)
		{
			TestNote = 3;
			WindUp();
		}
		if (TestNote >= 2 && (!War || War->bOver))
		{
			const FSpaceSettlement* Town = Sim.Settlement(Place);
			UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld]   the siege battle is over: Fallow's garrison %.1f, from %.1f"), Town ? Town->Garrison : -1.0, TestHigh);
			TestPhase = 9;
		}
		if (TestNote == 1 && T > 60.0)
		{
			Check(false, TEXT("laying siege, your host is met by the garrison"));
			TestPhase = 9;
		}
	}
	if (TestPhase == 9)
	{
		GetWorld()->GetWorldSettings()->SetTimeDilation(1.0f);
		UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceFleetWorld, Display, TEXT("[fleetworld] done"));
		TestPhase = 10;
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
}
