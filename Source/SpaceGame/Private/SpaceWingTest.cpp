// A wingman, run by `python3 Tools/ue.py wing`: a pilot of the crew is given a laid-up fighter to
// fly; when the player takes off she comes up after them and keeps station; raiders turn up, and
// she fights them while the player only flies on.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceWing, Display, All);

void ASpaceGameMode::TickWingTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("wing"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceWing, Display, TEXT("[wing] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("wing_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	ASpaceShip::FCommands Fly;

	if (TestPhase == 0)
	{
		if (!SpaceShips::Has(TEXT("shrike")))
		{
			Check(false, TEXT("the Shrike has been built"));
			TestPhase = 3;
			return;
		}
		// A Shrike of the player's own laid up at Fallow, and a pilot hired to fly her.
		Economy.Pay(200000);
		FKeptShip Kept;
		Kept.Class = TEXT("shrike");
		Kept.Place = FSpaceSystem::Outpost;
		LaidUp.Add(Kept);
		FString Flier;
		for (const int32 Place : {FSpaceSystem::Outpost, FSpaceSystem::Station, FSpaceSystem::Anchorage, FSpaceSystem::Meridian})
		{
			for (const FSpaceCrew* Each : Economy.ForHire(Place))
			{
				if (Each->Role == FSpaceCrew::ERole::Pilot && Flier.IsEmpty())
				{
					Flier = Each->Name;
				}
			}
			if (!Flier.IsEmpty() && FreePilot().IsEmpty())
			{
				Economy.Hire(Place, Flier);
			}
		}
		Check(!FreePilot().IsEmpty(), FString::Printf(TEXT("hired %s, a pilot with nothing to fly"), *FreePilot()));
		Check(SetWingPilot(LaidUp.Num() - 1, FreePilot()) && FreePilot().IsEmpty(), FString::Printf(TEXT("%s is given the laid-up Shrike, to fly on the wing"), *LaidUp.Last().Pilot));
		Ship->SeatPilot(Walker);
		++TestPhase;
		TestClock = 0.0;
	}
	else if (TestPhase == 1)
	{
		// Up, and she comes up after.
		Fly.Up = T < 12.0 ? 1.0 : 0.2;
		Fly.Forward = T > 8.0 ? 0.5 : 0.0;
		if (TestNote == 0 && T > 16.0)
		{
			const TArray<ASpaceRaider*> Out = Battle->Escorts();
			const double Far = Out.Num() > 0 ? FVector::Dist(Out[0]->GetActorLocation(), Ship->GetActorLocation()) / 100.0 : -1.0;
			Check(Out.Num() == 1 && Far < 600.0, FString::Printf(TEXT("%.0f m up, %d wingman is with the ship, %.0f m off her quarter"), Ship->AltitudeM(), Out.Num(), Far));
			// (From ahead and above, looking back at the two of them.)
			const FVector From = Ship->FromShipM(FVector(70.0, 40.0, 25.0));
			Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->FromShipM(FVector(-40.0, -30.0, 0.0)) - From, Ship->GetActorUpVector()).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(60.f);
			Player->SetViewTarget(Camera);
			TestNote = 1;
		}
		else if (TestNote == 1 && T > 17.2)
		{
			Picture(TEXT("1_on_the_wing"));
			TestNote = 2;
		}
		else if (TestNote == 2 && T > 18.5)
		{
			Player->SetViewTarget(Ship);
			// Trouble: a raider, a kilometre and more off, coming for the ship.
			Battle->SpawnRaiders(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 60000.0, 1, 0);
			Check(Battle->Raiders().Num() == 1, TEXT("a raider turns up"));
			++TestPhase;
			TestClock = 0.0;
			TestNote = 0;
			TestLow = 0.0;
			TestCredits = 0;
		}
	}
	else if (TestPhase == 2)
	{
		// The player flies on and does not fire; the wingman does the fighting.
		Fly.Up = 0.15;
		Fly.Forward = 0.6;
		double Hurt = 0.0;
		for (const ASpaceRaider* Each : Battle->Raiders())
		{
			Hurt += (1.0 - Each->HullShare()) + (1.0 - Each->ShieldShare());
		}
		const int32 Left = Battle->Raiders().Num();
		TestLow = FMath::Max(TestLow, Hurt + 2.0 * (1 - Left));
		for (const ASpaceRaider* Each : Battle->Escorts())
		{
			TestCredits = FMath::Max(TestCredits, Each->ShotsLanded);
		}
		if (T >= TestLogAt)
		{
			TestLogAt = T + 6.0;
			const TArray<ASpaceRaider*> Mine = Battle->Escorts();
			UE_LOG(LogSpaceWing, Display, TEXT("[wing] %.0f s: %d raiders left (harm done them %.2f of 4, most %.2f), %d wingmen (shield %.0f%%, hull %.0f%%, %.0f m off); the ship's shield %.0f%%, hull %.0f%%, %.0f m/s"), T, Left,
				Hurt, TestLow, Mine.Num(), Mine.Num() > 0 ? Mine[0]->ShieldShare() * 100.0 : 0.0, Mine.Num() > 0 ? Mine[0]->HullShare() * 100.0 : 0.0,
				Mine.Num() > 0 ? FVector::Dist(Mine[0]->GetActorLocation(), Ship->GetActorLocation()) / 100.0 : 0.0, Ship->Shield() * 100.0, Ship->HullLevel() * 100.0, Ship->SpeedMps());
			if (Mine.Num() > 0)
			{
				UE_LOG(LogSpaceWing, Display, TEXT("[wing]   she is %s"), *Mine[0]->Doing());
			}
			for (const ASpaceRaider* Each : Battle->Raiders())
			{
				UE_LOG(LogSpaceWing, Display, TEXT("[wing]   a raider is %s"), *Each->Doing());
			}
		}
		if (TestNote == 0 && T > 14.0)
		{
			Picture(TEXT("2_fight"));
			TestNote = 1;
		}
		if (Left == 0 || T > 120.0 || Ship->HullLevel() < 0.25)
		{
			// (She may win or lose it, as their skill goes; what is asked is that she fights it and it is kept off the ship.)
			Check((Left == 0 || TestCredits >= 3) && Ship->HullLevel() >= 0.9, FString::Printf(TEXT("the wingman took on the raider for %.0f s without a shot from the player: %d of her shots landed, most harm done it %.2f of 2, raiders left %d, the ship's hull %.0f%%, %d wingmen still flying"),
				T, TestCredits, TestLow, Left, Ship->HullLevel() * 100.0, Battle->Escorts().Num()));
			// Next: the pilot's own side. The Concord comes to trust her; a Combine fighter she has crossed comes for her,
			// with a Concord patrol near enough to see it.
			Factions.Adjust(ESpaceFaction::Concord, 200.0, TEXT("the check"));
			const FVector Ahead = Ship->GetActorLocation() + Ship->GetActorForwardVector() * 150000.0;
			Battle->SpawnCraft(Ahead, 1, ESpaceFaction::Combine, ESpaceCraftRole::Fighter, Ahead);
			Battle->SpawnCraft(Ahead + Ship->GetActorRightVector() * 120000.0, 2, ESpaceFaction::Concord, ESpaceCraftRole::Fighter, Ahead);
			for (ASpaceRaider* Each : Battle->Craft())
			{
				if (Each->Faction() == ESpaceFaction::Combine)
				{
					Each->TakeHit(1.0, Each->GetActorLocation(), Ship); // (crossed)
				}
			}
			++TestPhase;
			TestClock = 0.0;
			TestNote = 0;
		}
	}
	else if (TestPhase == 3)
	{
		Fly.Forward = 0.4;
		const ASpaceRaider* Theirs = nullptr;
		int32 OnIt = 0;
		int32 Patrol = 0;
		for (const ASpaceRaider* Each : Battle->Craft())
		{
			Theirs = Each->Faction() == ESpaceFaction::Combine ? Each : Theirs;
		}
		for (const ASpaceRaider* Each : Battle->Craft())
		{
			Patrol += Each->Faction() == ESpaceFaction::Concord ? 1 : 0;
			OnIt += Each->Faction() == ESpaceFaction::Concord && Theirs && Each->After() == Theirs ? 1 : 0;
			TestNote = FMath::Max(TestNote, Each->Faction() == ESpaceFaction::Concord && Each->StandsByPlayer() ? 1 : 0);
		}
		if (OnIt > 0 || !Theirs || T > 40.0)
		{
			Check(TestNote == 1 && (OnIt > 0 || (!Theirs && T > 2.0)), FString::Printf(TEXT("a Concord patrol that trusts the pilot went for the Combine fighter on her tail after %.0f s (%d of %d ships on it; that fighter %s)"), T, OnIt, Patrol,
				Theirs ? (Theirs->After() == Ship.Get() ? TEXT("is after the pilot") : TEXT("is after something else")) : TEXT("is already destroyed")));
			++TestPhase;
		}
	}
	else
	{
		UE_LOG(LogSpaceWing, Display, TEXT("[wing] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceWing, Display, TEXT("[wing] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = Fly;
	Walker->Script = ASpaceCharacter::FCommands();
}
