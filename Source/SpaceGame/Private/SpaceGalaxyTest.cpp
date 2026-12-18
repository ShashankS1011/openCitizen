// Between the stars, run by `python3 Tools/ue.py galaxy`: from Fallow, a route is plotted on the galaxy map to a
// neighbouring star with a station; the ship climbs out, jumps to the gate, goes down the lane, and comes out in that
// star's greybox system; she jumps to the station there, lands herself on its pad, trades at its market; and comes home
// the same way, to find Helion as she left it.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceGreybox.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceGalaxy, Display, All);

void ASpaceGameMode::TickGalaxyTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("galaxy"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceGalaxy, Display, TEXT("[galaxy] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		TestShots = 0;
	};
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("galaxy_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	const auto Climb = [this](ASpaceShip::FCommands& Fly, const double At)
	{
		// Up off the ground and out, as the places check does: up, then forward at full burn.
		if (At < 4.0)
		{
			Fly.Up = 1.0;
		}
		else if (At < 7.5)
		{
			Fly.Up = 0.6;
			Fly.Forward = 0.5;
			Fly.PitchRad = 0.2 * GetWorld()->GetDeltaSeconds();
		}
		else
		{
			Fly.Forward = 1.0;
			Fly.bBurn = true;
		}
	};
	ASpaceShip::FCommands Fly;

	if (TestPhase == 0)
	{
		// A neighbour of Helion's with a station of its own: the route there.
		const int32 Home = Sim.HomeStar();
		Check(StarHere() == Home && System.GateFor(Sim.Stars()[Home].Lanes.Num() > 0 ? Sim.Stars()[Home].Lanes[0] : -1) >= 0,
			FString::Printf(TEXT("Helion has %d lane gates"), Sim.Stars()[Home].Lanes.Num()));
		TestHigh = -1.0;
		for (const int32 Lane : Sim.Stars()[Home].Lanes)
		{
			for (const FSpaceSettlement& Town : Sim.Settlements())
			{
				if (Town.Star == Lane && TestHigh < 0.0 && (Town.Kind == ESpaceTownKind::Trade || Town.Kind == ESpaceTownKind::Yard || Town.Kind == ESpaceTownKind::GasWorks))
				{
					TestHigh = Lane;
					TestLow = Town.Place;
				}
			}
		}
		const int32 Goal = static_cast<int32>(TestHigh);
		Check(Goal >= 0, FString::Printf(TEXT("a neighbour with a station: %s, its %s"), Goal >= 0 ? *Sim.Stars()[Goal].Name : TEXT("none"), *Sim.PlaceName(static_cast<int32>(TestLow))));
		if (Goal < 0)
		{
			TestPhase = 9;
			return;
		}
		Ship->SeatPilot(Walker);
		SetRoute(Goal);
		Check(Ship->HasDestination() && System.Place(Ship->Destination()).Kind == FSpacePlace::EKind::Gate,
			FString::Printf(TEXT("the route is plotted, the gate is the destination (%s)"), *Ship->DestinationName()));
		Next();
	}
	else if (TestPhase == 1)
	{
		// The galaxy map, with the route on it.
		if (TestNote == 0 && T > 1.0)
		{
			Fly.bMap = true;
			TestNote = 1;
		}
		else if (TestNote == 1 && T > 1.5)
		{
			Fly.MapView = 4;
			TestNote = 2;
		}
		else if (TestNote == 2 && T > 2.5)
		{
			Picture(TEXT("1_galaxy_map"));
			TestNote = 3;
		}
		else if (TestNote == 3 && T > 3.5)
		{
			Fly.bMap = true;
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// Out to the gate.
		Climb(Fly, T);
		if (T > 8.0 && (Ship->JumpBlocked().IsEmpty() || T > 150.0))
		{
			Check(Ship->JumpBlocked().IsEmpty(), FString::Printf(TEXT("clear to jump to %s (%s)"), *Ship->DestinationName(), *Ship->JumpBlocked()));
			Fly.bJump = true;
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// At the gate, and down the lane.
		if (TestNote == 0 && T > 2.0 && Ship->JumpState() == ASpaceShip::EJump::None)
		{
			Check(Ship->IsAtGate(), FString::Printf(TEXT("at the gate: %s"), *Ship->DestinationName()));
			TestNote = 1;
			TestClock = 0.0;
		}
		if (TestNote == 1 && T > 1.0)
		{
			// (Once the drive has charged again after the jump out here.)
			if (Ship->JumpBlocked().IsEmpty())
			{
				Fly.bJump = true;
				TestNote = 2;
			}
			else if (FMath::FloorToInt32(T / 5.0) != FMath::FloorToInt32((T - DeltaSeconds) / 5.0))
			{
				UE_LOG(LogSpaceGalaxy, Display, TEXT("[galaxy]   at the gate, waiting: %s"), *Ship->JumpBlocked());
			}
		}
		if (TestNote == 2 && StarHere() == static_cast<int32>(TestHigh) && Ship->JumpState() == ASpaceShip::EJump::None)
		{
			Check(!IsHomeSystem() && StandIns().Num() > 0, FString::Printf(TEXT("down the lane: in the %s system, %d places stand in, %d places on its map"),
				*Sim.Stars()[StarHere()].Name, StandIns().Num(), System.Num() - FSpaceSystem::Count));
			Check(Outpost && Outpost->IsHidden(), TEXT("Helion's own places are put away"));
			Picture(TEXT("2_arrived"));
			Next();
		}
		if (T > 150.0)
		{
			Check(false, FString::Printf(TEXT("down the lane within two and a half minutes (at %s: %s)"), *Sim.Stars()[StarHere()].Name, *Ship->JumpBlocked()));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 4)
	{
		// To the station there.
		if (TestNote == 0)
		{
			const int32 Index = System.IndexOfWorld(static_cast<int32>(TestLow));
			Ship->SetDestination(Index);
			Check(Index >= 0, FString::Printf(TEXT("its station %s is on the map"), *Sim.PlaceName(static_cast<int32>(TestLow))));
			TestNote = 1;
		}
		if (TestNote == 1 && T > 2.0 && (Ship->JumpBlocked().IsEmpty() || T > 60.0))
		{
			Check(Ship->JumpBlocked().IsEmpty(), FString::Printf(TEXT("clear to jump to it (%s)"), *Ship->JumpBlocked()));
			Fly.bJump = true;
			Next();
		}
	}
	else if (TestPhase == 5)
	{
		// Out by the station: she lands herself.
		Fly.bAutoLand = T > 12.0 && !Ship->IsAutoLanding() && !Ship->IsLanded() && TestNote == 0;
		TestNote = Fly.bAutoLand ? 1 : TestNote;
		if (TestShots == 0 && T > 11.0)
		{
			const ASpaceShip::FPad* Pad = Ship->PadInReach();
			if (Pad)
			{
				const FVector From = Pad->CentreCm + Pad->Up * 9000.0 + Pad->Nose * 14000.0;
				Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Pad->CentreCm - From, Pad->Up).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(60.f);
				Player->SetViewTarget(Camera);
				Picture(TEXT("3_station"));
			}
			TestShots = 1;
		}
		if (TestShots == 1 && T > 12.0)
		{
			Player->SetViewTarget(Ship);
			TestShots = 2;
		}
		if (Ship->IsLanded() && DockedPlace() == static_cast<int32>(TestLow))
		{
			Check(true, FString::Printf(TEXT("landed on its pad after %.0f s: in port at %s"), T, *Sim.PlaceName(DockedPlace())));
			Next();
		}
		if (T > 200.0)
		{
			const ASpaceShip::FPad* Pad = Ship->PadInReach();
			Check(false, FString::Printf(TEXT("landed there within 200 s (%s, %.0f m off, landed %d)"), Pad ? *Pad->Name : TEXT("no pad"),
				Pad ? FVector::Dist(Pad->CentreCm, Ship->GetActorLocation()) * 0.01 : -1.0, Ship->IsLanded() ? 1 : 0));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 6)
	{
		// Its market: buy something it has to spare, and look at its services.
		const int32 Port = static_cast<int32>(TestLow);
		if (TestNote == 0)
		{
			ESpaceGood Cheapest = ESpaceGood::Produce;
			double Best = 1.0e9;
			for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
			{
				const FSpaceStock* Held = Economy.StockAt(Port, static_cast<ESpaceGood>(Good));
				const int32 Price = Economy.BuyPrice(Port, static_cast<ESpaceGood>(Good));
				if (Held && Held->Stock > 10.0 && Price > 0 && Price < Best)
				{
					Best = Price;
					Cheapest = static_cast<ESpaceGood>(Good);
				}
			}
			const int32 Before = Economy.Credits();
			const int32 Bought = Economy.Buy(Port, Cheapest, 2);
			Check(Bought > 0 && Economy.Credits() < Before, FString::Printf(TEXT("bought %d t of %s at %s for %d cr"), Bought, FSpaceEconomy::Good(Cheapest).Name,
				*Sim.PlaceName(Port), Before - Economy.Credits()));
			Check(Economy.Board(Port).Num() > 0, FString::Printf(TEXT("its board has %d jobs"), Economy.Board(Port).Num()));
			OpenServices(Port, FString());
			TestNote = 1;
		}
		if (TestNote == 1 && T > 1.5)
		{
			Picture(TEXT("4_market"));
			TestNote = 2;
		}
		if (TestNote == 2 && T > 2.5)
		{
			MenuStack.Close();
			SetRoute(Sim.HomeStar());
			Check(Ship->HasDestination() && System.Place(Ship->Destination()).Kind == FSpacePlace::EKind::Gate, FString::Printf(TEXT("the way home: %s"), *Ship->DestinationName()));
			Next();
		}
	}
	else if (TestPhase == 7)
	{
		// Home: out, to the gate, down the lane.
		if (TestNote == 0)
		{
			Climb(Fly, T);
			if (T > 8.0 && (Ship->JumpBlocked().IsEmpty() || T > 150.0))
			{
				Fly.bJump = true;
				TestNote = 1;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 1 && T > 3.0 && Ship->JumpState() == ASpaceShip::EJump::None && Ship->JumpBlocked().IsEmpty())
		{
			Fly.bJump = Ship->IsAtGate();
			TestNote = 2;
		}
		if (TestNote == 2 && IsHomeSystem() && Ship->JumpState() == ASpaceShip::EJump::None)
		{
			Check(Outpost && !Outpost->IsHidden() && StandIns().Num() == 0, TEXT("home in Helion, its places as they were, the stand-ins gone"));
			Next();
			TestPhase = 9;
		}
		if (T > 300.0)
		{
			Check(false, TEXT("home within 300 s"));
			TestPhase = 9;
		}
	}
	else
	{
		UE_LOG(LogSpaceGalaxy, Display, TEXT("[galaxy] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceGalaxy, Display, TEXT("[galaxy] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}
	if (Ship->HasPilot())
	{
		Ship->Script = Fly;
	}
}
