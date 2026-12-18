// A look round the Anchorage, run by `python3 Tools/ue.py anchorage`: the Ringers' Guild refinery
// out at Brannoch is there, is the Guild's, has its pads, its people and its market; then
// pictures of it from outside, from its landing deck, in its hall and out toward its smelter,
// with the ship stood on its big pad.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceAnchorage, Display, All);

void ASpaceGameMode::TickAnchorageTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("anchorage"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceAnchorage, Display, TEXT("[anchorage] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	if (TestPhase == 0)
	{
		if (!Anchorage || !ASpaceSite::Exists(TEXT("anchorage")))
		{
			Check(false, TEXT("the Anchorage has been built as a place of its own"));
			TestPhase = 3;
			return;
		}
		Check(Anchorage->Pads().Num() == 2, FString::Printf(TEXT("it has %d pads"), Anchorage->Pads().Num()));
		Check(Anchorage->Folk().Num() >= 25, FString::Printf(TEXT("%d people are about it"), Anchorage->Folk().Num()));
		Check(Anchorage->NavNodes().Num() > 40, FString::Printf(TEXT("its walks make a net of %d points"), Anchorage->NavNodes().Num()));
		Check(Factions.Owner(FSpaceSystem::Anchorage) == ESpaceFaction::Guild && Economy.MarketAt(FSpaceSystem::Anchorage) != nullptr, TEXT("it is the Guild's, and has a market"));
		const FSpacePerson* Head = Factions.Leader(FSpaceSystem::Anchorage);
		Check(Head != nullptr, FString::Printf(TEXT("%s leads it"), Head ? *Head->Name : TEXT("nobody")));
		Ship->SeatPilot(Walker);
		if (Anchorage->Pads().Num() > 0)
		{
			Ship->ParkOnPad(Planet, Anchorage->Pads()[0]);
		}
		++TestPhase;
		TestClock = 0.0;
		TestPictures = 0;
		TestNote = 0;
		TestLow = 0.0;
	}
	else if (TestPhase == 1)
	{
		if (T > 8.0)
		{
			Check(Ship->IsLanded(), TEXT("the ship stands on its big pad"));
			++TestPhase;
			TestClock = 0.0;
		}
	}
	else if (TestPhase == 2)
	{
		struct FView
		{
			const TCHAR* Name;
			FVector From;
			FVector At;
			float Fov;
		};
		// (The Anchorage's own metres: forward is the side ships come in from; the rock and the smelter are behind.)
		static const FView Views[] = {
			{TEXT("1_approach"), FVector(520.0, 260.0, 190.0), FVector(-60.0, 60.0, 0.0), 55.f},
			{TEXT("2_from_the_arm"), FVector(170.0, 420.0, 60.0), FVector(-40.0, 0.0, 20.0), 62.f},
			{TEXT("3_deck"), FVector(128.0, 60.0, 5.0), FVector(0.0, 0.0, 12.0), 75.f},
			{TEXT("4_hall"), FVector(19.0, 4.0, 1.75), FVector(-20.0, -6.0, 2.6), 85.f},
			{TEXT("5_hall_across"), FVector(-14.0, 14.0, 1.75), FVector(6.0, -22.0, 2.4), 85.f},
			{TEXT("6_smelter"), FVector(-30.0, 60.0, 14.0), FVector(-150.0, 10.0, 30.0), 70.f},
			{TEXT("7_rock"), FVector(-420.0, -260.0, 160.0), FVector(-60.0, 40.0, 0.0), 55.f},
		};
		const int32 Index = FMath::FloorToInt32(T / 3.2);
		TestLow += DeltaSeconds;
		++TestNote;
		if (Index >= UE_ARRAY_COUNT(Views))
		{
			Check(TestNote > 0, FString::Printf(TEXT("the look round drew at %.0f frames a second on average"), TestNote / FMath::Max(TestLow, 0.001)));
			Player->SetViewTarget(Ship);
			++TestPhase;
		}
		else
		{
			const FView& View = Views[Index];
			const FVector From = Anchorage->ToWorld(View.From);
			Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Anchorage->ToWorld(View.At) - From, Anchorage->GetActorUpVector()).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
			Player->SetViewTarget(Camera);
			if (TestPictures == Index && T >= Index * 3.2 + 2.4)
			{
				const FString File = ShotDir / FString::Printf(TEXT("anchorage_%s.png"), View.Name);
				IFileManager::Get().Delete(*File, false, true, true);
				FScreenshotRequest::RequestScreenshot(File, false, false);
				++TestPictures;
			}
		}
	}
	else
	{
		UE_LOG(LogSpaceAnchorage, Display, TEXT("[anchorage] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceAnchorage, Display, TEXT("[anchorage] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = ASpaceCharacter::FCommands();
}
