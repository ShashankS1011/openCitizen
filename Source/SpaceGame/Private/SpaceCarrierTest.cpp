// The carrier, run by `python3 Tools/ue.py carrier`: the Bastion bought at Meridian (the one port
// whose pad takes her), three Shrikes stowed on her flight deck and three pilots hired; a look at
// her from outside, on her deck and from her bridge; then up, the fighters sent out through the
// deck's opening, and called home again.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceCarrier, Display, All);

void ASpaceGameMode::TickCarrierTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("carrier"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestLogAt = 0.0;
		TestPictures = 0;
		TestNote = 0;
	};
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceCarrier, Display, TEXT("[carrier] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("carrier_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	// The loose camera, somewhere about the ship and looking at a point of her (both in her own metres).
	const auto LookFrom = [this, Player](const FVector& FromM, const FVector& AtM, const float Fov)
	{
		const FVector From = Ship->FromShipM(FromM);
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->FromShipM(AtM) - From, Ship->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		Player->SetViewTarget(Camera);
	};
	ASpaceShip::FCommands Fly;

	if (TestPhase == 0)
	{
		if (!City || !SpaceShips::Has(TEXT("bastion")))
		{
			Check(false, TEXT("the Bastion and the port that takes her have been built"));
			TestPhase = 4;
			return;
		}
		Ship->ParkOnPad(Planet, City->Pads()[0]);
		Economy.Pay(3000000);
		// (A ship of the line is sold only to those her builders trust.)
		const FString Refused = CannotBuyShip(FSpaceSystem::Meridian, TEXT("bastion"));
		Check(!Refused.IsEmpty(), FString::Printf(TEXT("a stranger is refused her: \"%s\""), *Refused));
		Factions.Adjust(ESpaceFaction::Combine, 80.0 - Factions.Standing(ESpaceFaction::Combine));
		Factions.TakeNews();
		const FString Why = CannotBuyShip(FSpaceSystem::Meridian, TEXT("bastion"));
		const int32 Had = Economy.Credits();
		Check(Why.IsEmpty() && BuyShip(FSpaceSystem::Meridian, TEXT("bastion")) && Ship->Class().Id == TEXT("bastion"),
			FString::Printf(TEXT("bought the Bastion at Meridian for %d cr%s"), Had - Economy.Credits(), Why.IsEmpty() ? TEXT("") : *(TEXT(" (") + Why + TEXT(")"))));
		const FSpaceShipClass& Kind = Ship->Class();
		Check(Kind.DeckBays.Num() == 3 && Kind.Turrets.Num() == 2 && Kind.WalkNodes.Num() > 60,
			FString::Printf(TEXT("her plans give %d bays on the flight deck, %d turrets, %d berths, %d machinery bays and %d points to walk by"), Kind.DeckBays.Num(), Kind.Turrets.Num(), Kind.Berths,
				Ship->Machinery().Bays().Num(), Kind.WalkNodes.Num()));
		Next();
	}
	else if (TestPhase == 1)
	{
		// Fighters for her deck and people to fly them (once her berths are counted), then a look at her.
		if (TestNote == 0 && T > 1.5)
		{
			int32 Stowed = 0;
			for (int32 Index = 0; Index < 3; ++Index)
			{
				Stowed += BuyDeckFighter(FSpaceSystem::Meridian) ? 1 : 0;
			}
			int32 Pilots = 0;
			for (const int32 Place : {FSpaceSystem::Meridian, FSpaceSystem::Station, FSpaceSystem::Outpost, FSpaceSystem::Anchorage})
			{
				TArray<FString> Wanted;
				for (const FSpaceCrew* Each : Economy.ForHire(Place))
				{
					if (Each->Role == FSpaceCrew::ERole::Pilot && Pilots + Wanted.Num() < 3)
					{
						Wanted.Add(Each->Name);
					}
				}
				for (const FString& Name : Wanted)
				{
					Pilots += Economy.Hire(Place, Name) ? 1 : 0;
				}
			}
			Check(Stowed == 3 && FightersOwned() == 3, FString::Printf(TEXT("%d Shrikes stowed on her flight deck"), Stowed));
			Check(Pilots >= 2, FString::Printf(TEXT("%d pilots hired to fly them"), Pilots));
			TestCredits = Pilots;
			TestNote = 1;
		}
		struct FView
		{
			const TCHAR* Name;
			FVector From;
			FVector At;
			float Fov;
		};
		const FVector Eye = Ship->Class().EyeM;
		const FView Views[] = {
			{TEXT("1_starboard"), FVector(38.0, 62.0, 9.0), FVector(0.0, 6.0, 2.0), 62.f},
			{TEXT("2_bow"), FVector(72.0, -34.0, 12.0), FVector(0.0, 0.0, 4.0), 55.f},
			{TEXT("3_deck"), FVector(-16.5, -2.6, 2.1), FVector(6.0, 6.0, 1.6), 82.f},
			{TEXT("4_deck_out"), FVector(-3.0, -3.2, 3.6), FVector(2.0, 30.0, 0.5), 80.f},
			{TEXT("5_bridge"), Eye - FVector(2.6, 0.0, -0.25), Eye + FVector(12.0, 1.5, -0.6), 85.f},
			{TEXT("6_stern"), FVector(-70.0, 30.0, 14.0), FVector(0.0, 0.0, 5.0), 55.f},
		};
		const int32 Index = FMath::FloorToInt32((T - 6.0) / 3.2);
		if (T > 6.0 && Index >= UE_ARRAY_COUNT(Views))
		{
			int32 Shown = 0;
			for (const UStaticMeshComponent* Each : ParkedFighters)
			{
				Shown += Each && Each->IsVisible() ? 1 : 0;
			}
			Check(Shown == 3, FString::Printf(TEXT("%d fighters stand in her bays"), Shown));
			Player->SetViewTarget(Walker);
			Ship->SeatPilot(Walker);
			Next();
		}
		else if (T > 6.0)
		{
			const FView& View = Views[Index];
			LookFrom(View.From, View.At, View.Fov);
			if (TestPictures == Index && T >= 6.0 + Index * 3.2 + 2.4)
			{
				Picture(View.Name);
				++TestPictures;
			}
		}
	}
	else if (TestPhase == 2)
	{
		// Up off the pad and away, then the fighters out through the deck's opening.
		Fly.Up = T < 14.0 ? 1.0 : 0.25;
		Fly.Forward = T > 9.0 ? 0.6 : 0.0;
		if (TestNote == 0 && (Ship->AltitudeM() > 900.0 || T > 45.0))
		{
			const int32 Sent = LaunchFighters();
			Check(Sent == FMath::Min(TestCredits, 3) && Sent >= 2, FString::Printf(TEXT("%.0f m up: %d fighters sent out"), Ship->AltitudeM(), Sent));
			TestNote = 1;
			TestLogAt = T;
		}
		if (TestNote >= 1 && TestNote < 4)
		{
			// From off her starboard quarter, to watch them come out.
			LookFrom(FVector(-34.0, 78.0, 16.0), FVector(2.0, 22.0, 0.0), 65.f);
			if (TestNote == 1 && T > TestLogAt + 2.2)
			{
				Picture(TEXT("7_launch"));
				TestNote = 2;
			}
			else if (TestNote == 2 && T > TestLogAt + 5.0)
			{
				Picture(TEXT("8_away"));
				TestNote = 3;
			}
			else if (TestNote == 3 && T > TestLogAt + 14.0)
			{
				int32 Clear = 0;
				for (const ASpaceRaider* Each : Battle->Escorts())
				{
					Clear += FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation()) > 5000.0 ? 1 : 0;
				}
				Check(Battle->Escorts().Num() >= 2 && Clear == Battle->Escorts().Num(), FString::Printf(TEXT("%d fighters are out and clear of her, in formation"), Clear));
				Picture(TEXT("9_formation"));
				RecallFighters();
				TestNote = 4;
				TestLogAt = T;
			}
		}
		else if (TestNote == 4)
		{
			LookFrom(FVector(-34.0, 78.0, 16.0), FVector(2.0, 22.0, 0.0), 65.f);
			if (Battle->Escorts().Num() == 0 || T > TestLogAt + 120.0)
			{
				Check(Battle->Escorts().Num() == 0 && FightersOwned() == 3, FString::Printf(TEXT("called home, they were all aboard again in %.0f s (%d still out, %d fighters owned)"), T - TestLogAt,
					Battle->Escorts().Num(), FightersOwned()));
				Player->SetViewTarget(Walker);
				Next();
			}
		}
	}
	else
	{
		UE_LOG(LogSpaceCarrier, Display, TEXT("[carrier] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceCarrier, Display, TEXT("[carrier] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = Fly;
	Walker->Script = ASpaceCharacter::FCommands();
}
