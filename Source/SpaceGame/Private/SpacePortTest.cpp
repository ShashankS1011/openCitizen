// A stand-in port on the ground of another system, run by `python3 Tools/ue.py port`: the ship set down on its pad, the
// pilot walks up its ramp from the open ground onto the pad; then a pirate clan of that system raids it on foot, its
// watch turns out at the pad's corners, the raiders are shot down, and the raid is beaten off.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceFactions.h"
#include "SpaceGreybox.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpacePort, Display, All);

void ASpaceGameMode::TickPortTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("port"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpacePort, Display, TEXT("[port] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
	};
	const auto Picture = [this](const TCHAR* Name, const FVector& From, const FVector& At)
	{
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(At - From, Walker->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(70.f);
		GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
		const FString File = ShotDir / FString::Printf(TEXT("port_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	const ASpaceGreybox* Box = nullptr;
	for (const ASpaceGreybox* Each : Greyboxes)
	{
		Box = Each && Each->Place() == static_cast<int32>(TestLow) ? Each : Box;
	}
	ASpaceCharacter::FCommands Walk;

	if (TestPhase == 0)
	{
		if (!Sim.IsBuilt() || !bHelionKept)
		{
			if (T > 20.0)
			{
				Check(false, TEXT("the world is running (-LivingWorld)"));
				TestPhase = 9;
			}
			return;
		}
		// A system with a pirate clan about and a port on the ground that is not theirs; failing that, any port on the
		// ground, with the Kites sent.
		ESpaceFaction Clan = ESpaceFaction::None;
		for (int32 Pass = 0; Pass < 2 && !Box; ++Pass)
		{
			for (int32 Star = 0; Star < Sim.Stars().Num() && !Box; ++Star)
			{
				const ESpaceFaction There = Sim.PirateClanIn(Star);
				if (Star == Sim.HomeStar() || (Pass == 0 && There >= ESpaceFaction::Count))
				{
					continue;
				}
				EnterStar(Star, -1);
				for (const ASpaceGreybox* Each : Greyboxes)
				{
					const ESpaceFaction Clan_ = There < ESpaceFaction::Count ? There : ESpaceFaction::Kites;
					if (!Box && Each && !Each->IsStation() && Factions.Owner(Each->Place()) != Clan_ && Each->Pads().Num() > 0)
					{
						Box = Each;
						Clan = Clan_;
					}
				}
			}
		}
		if (!Box)
		{
			Check(false, TEXT("a port on the ground in another system"));
			TestPhase = 9;
			return;
		}
		TestLow = Box->Place();
		TestCredits = static_cast<int32>(Clan);
		APlanetActor* Body = Box->Body() ? Box->Body() : Planet.Get();
		Ship->ParkOnPad(Body, Box->Pads()[0]);
		// The pilot out on the open ground beyond the front ramp, facing the pad.
		const FVector Up = Box->UpVector();
		const FVector Out = (Box->Gate() - Box->GetActorLocation()).GetSafeNormal();
		Walker->Place(Body, planet::normalized(Body->ToPlanetM(Box->Gate())), planet::normalized(PlanetUnreal::ToPlanetPosition(-Out * 100.0)));
		Check(true, FString::Printf(TEXT("at %s in the %s system (%s, raided by the %s); the pilot on the ground %.0f m out"), *Sim.PlaceName(Box->Place()), *Sim.Stars()[StarHere()].Name,
			FSpaceFactions::Info(Factions.Owner(Box->Place())).Short, FSpaceFactions::Info(Clan).Short, FVector::Dist(Box->Gate(), Box->GetActorLocation()) / 100.0));
		(void)Up;
		Next();
	}
	else if (TestPhase == 1)
	{
		// Up the ramp and onto the pad, steering for its middle.
		if (!Box)
		{
			TestPhase = 9;
			return;
		}
		const FVector Pad = Box->GetActorLocation();
		const FVector Up = Box->UpVector();
		const FVector To = Pad - Walker->GetActorLocation();
		const FVector Flat = (To - Up * FVector::DotProduct(To, Up)).GetSafeNormal();
		const FVector Ahead = Walker->GetActorForwardVector();
		const double Turn = FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(Ahead, Flat), Up), FVector::DotProduct(Ahead, Flat));
		Walk.YawRad = FMath::Clamp(Turn, -0.1, 0.1);
		const double Across = FVector::Dist(Walker->GetActorLocation() - Up * FVector::DotProduct(Walker->GetActorLocation() - Pad, Up), Pad) / 100.0;
		// (Onto the pad and a few metres in: its middle is where the ship stands.)
		const double Over = FVector::DotProduct(Walker->GetActorLocation() - Pad, Up) / 100.0;
		const bool bOn = Across < 14.0 && Over > -0.3 && Over < 2.5;
		Walk.Forward = bOn ? 0.0 : 1.0;
		if (T > 3.0 && TestNote == 0)
		{
			TestNote = 1;
			Picture(TEXT("1_ramp"), Box->Gate() + Up * 900.0 + FVector::CrossProduct(Up, (Box->Gate() - Pad).GetSafeNormal()) * 1800.0, Pad + Up * 300.0);
		}
		if (T > 5.0 && TestNote == 1)
		{
			TestNote = 2;
			GetWorld()->GetFirstPlayerController()->SetViewTarget(Walker);
		}
		if (bOn || T > 30.0)
		{
			Check(bOn, FString::Printf(TEXT("up the ramp onto the pad in %.0f s: %.1f m from its middle, %.2f m over its top"), T, Across, Over));
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// The raid.
		if (TestNote == 0)
		{
			TestNote = 1;
			const int32 Came = StartGreyboxRaid(Box, 3, static_cast<ESpaceFaction>(TestCredits));
			Check(Came == 3 && RaidWatch.Num() >= 2, FString::Printf(TEXT("%d raiders come in on foot, and %d of the watch turn out on the pad"), Came, RaidWatch.Num()));
		}
		if (T > 7.0 && TestNote == 1 && Box)
		{
			TestNote = 2;
			const FVector Up = Box->UpVector();
			const FVector Pad = Box->GetActorLocation();
			const FVector Out = (Box->Gate() - Pad).GetSafeNormal();
			Picture(TEXT("2_raid"), Pad + Out * 1500.0 + FVector::CrossProduct(Up, Out) * 1500.0 + Up * 350.0, Box->Gate() + Out * 2000.0 + Up * 150.0);
		}
		if (T > 9.0 && TestNote == 2)
		{
			GetWorld()->GetFirstPlayerController()->SetViewTarget(Walker);
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// Shot down, one every two seconds, as by the pilot.
		if (T > TestLogAt + 2.0)
		{
			TestLogAt = T;
			for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
			{
				if (IsValid(Each) && !Each->IsDead())
				{
					Each->TakeHit(1000.0, Each->GetActorLocation(), Walker);
					break;
				}
			}
		}
		if (RaidPlace < 0 || T > 60.0)
		{
			Check(RaidPlace < 0, FString::Printf(TEXT("the raid is beaten off in %.0f s, %d of them by the pilot"), T, RaidKills));
			TestPhase = 9;
		}
	}
	Walker->Script = Walk;
	if (TestPhase == 9)
	{
		Walker->Script = ASpaceCharacter::FCommands();
		UE_LOG(LogSpacePort, Display, TEXT("[port] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpacePort, Display, TEXT("[port] done"));
		TestPhase = 10;
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
}
