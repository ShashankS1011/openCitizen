// An escort, run by `python3 Tools/ue.py escort`: with the world running, a convoy of real haulers docked in a port of
// Helion's is taken under escort; when the ship is up and near, they leave port for their cruise point with raiders
// waiting on the way; the raiders are brought down, the convoy gets there, and the escort is paid.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceEscort, Display, All);

void ASpaceGameMode::TickEscortTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("escort"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceEscort, Display, TEXT("[escort] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
	};
	ASpaceShip::FCommands Fly;

	if (TestPhase == 0)
	{
		// A convoy of the world's own, docked at Fallow or Meridian (the ship stands at Fallow): its escort is taken.
		if (!Sim.IsBuilt())
		{
			Check(false, TEXT("the world is running (-LivingWorld)"));
			TestPhase = 9;
			return;
		}
		const FSpaceFleet* Convoy = nullptr;
		for (const FSpaceFleet& Each : Sim.Fleets())
		{
			if (Each.Kind == FSpaceFleet::EKind::Hauler && !Each.bPlayers && Each.State == FSpaceFleet::EState::Docked && Each.Ships > 0
				&& (Each.At == FSpaceSystem::Outpost || Each.At == FSpaceSystem::Meridian))
			{
				Convoy = &Each;
				break;
			}
		}
		if (!Convoy)
		{
			// (Wait for one to come in: the world is moving.)
			Sim.Tick(DeltaSeconds * 20.0, System, Economy, Factions);
			if (T > 60.0)
			{
				Check(false, TEXT("a convoy comes into Fallow or Meridian"));
				TestPhase = 9;
			}
			return;
		}
		FSpaceJob Job;
		Job.Kind = FSpaceJob::EKind::Escort;
		Job.From = Convoy->At;
		Job.To = -1;
		Job.Fleet = Convoy->Id;
		Job.Reward = 1600 + 700 * Convoy->Ships;
		Job.Deadline = Economy.Now() + 3000.0;
		Job.Giver = Convoy->Faction < ESpaceFaction::Count ? static_cast<int32>(Convoy->Faction) : -1;
		Job.WorldKey = 300000 + Convoy->Id;
		Job.Title = FString::Printf(TEXT("Escort: %s out of %s"), *Convoy->Name, *System.Place(Convoy->At).Name);
		Economy.Post(Job);
		for (const FSpaceJob* Each : Economy.Board(Convoy->At))
		{
			if (Each->WorldKey == Job.WorldKey)
			{
				TestNote = Each->Id;
			}
		}
		Check(TestNote > 0 && Economy.Take(TestNote), FString::Printf(TEXT("took the escort of %s (%d ships) out of %s"), *Convoy->Name, Convoy->Ships, *System.Place(Convoy->At).Name));
		TestCredits = Economy.Credits();
		Ship->SeatPilot(Walker);
		TestLow = static_cast<double>(TestNote);
		Next();
	}
	else if (TestPhase == 1)
	{
		// Up out of the air: the convoy leaves port once the escort is out there with it.
		Fly.Up = Ship->AltitudeM() < 14000.0 ? 1.0 : 0.0;
		Fly.Forward = Ship->AltitudeM() > 3000.0 && Ship->AltitudeM() < 14000.0 ? 0.3 : 0.0;
		const int32 JobId = static_cast<int32>(TestLow);
		const FEscortRun* Run = Escorts.Find(JobId);
		if (Run && Run->bStarted)
		{
			Check(Run->Convoy.Num() > 0 && Battle->Raiders().Num() > 0, FString::Printf(TEXT("%.0f s up: the convoy has left port (%d ships) and %d raiders are waiting on the way"), T,
				Run->Convoy.Num(), Battle->Raiders().Num()));
			Next();
		}
		else if (T > 150.0)
		{
			Check(false, FString::Printf(TEXT("the convoy leaves port when the escort is up (%.0f m up)"), Ship->AltitudeM()));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 2)
	{
		Fly.Up = 0.0;
		// A look at them, and then the raiders are brought down (as by the escort's guns).
		if (TestNote == 0 && T > 3.0)
		{
			// (From the ship, toward the convoy.)
			if (const FEscortRun* Run = Escorts.Find(static_cast<int32>(TestLow)); Run && Run->Convoy.Num() > 0 && Run->Convoy[0].IsValid())
			{
				const FVector From = Ship->GetActorLocation() + (Run->Convoy[0]->GetActorLocation() - Ship->GetActorLocation()).GetSafeNormal() * 1500.0;
				Camera->SetActorLocationAndRotation(From, (Run->Convoy[0]->GetActorLocation() - From).Rotation());
				Camera->GetCameraComponent()->SetFieldOfView(25.f);
				GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
			}
			const FString File = ShotDir / TEXT("escort_1_convoy.png");
			IFileManager::Get().Delete(*File, false, true, true);
			FScreenshotRequest::RequestScreenshot(File, false, false);
			TestNote = 1;
		}
		if (TestNote == 1 && T > 5.0)
		{
			for (ASpaceRaider* Each : Battle->Raiders())
			{
				Each->TakeHit(1.0e6, Each->GetActorLocation(), Ship);
			}
			TestNote = 2;
		}
		const int32 JobId = static_cast<int32>(TestLow);
		const FSpaceJob* Job = Economy.Job(JobId);
		if (Job && Job->State == FSpaceJob::EState::Done)
		{
			Check(Economy.Credits() > TestCredits && T > 20.0, FString::Printf(TEXT("%.0f s on: the convoy reached its cruise point and the escort was paid %d cr"), T, Economy.Credits() - TestCredits));
			Next();
		}
		else if ((Job && Job->State == FSpaceJob::EState::Failed) || T > 240.0)
		{
			Check(false, FString::Printf(TEXT("the convoy gets to its cruise point (%s)"), Job && Job->State == FSpaceJob::EState::Failed ? TEXT("the job failed") : TEXT("out of time")));
			TestPhase = 9;
		}
	}
	else
	{
		UE_LOG(LogSpaceEscort, Display, TEXT("[escort] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceEscort, Display, TEXT("[escort] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}
	Ship->Script = Fly;
	Walker->Script = ASpaceCharacter::FCommands();
}
