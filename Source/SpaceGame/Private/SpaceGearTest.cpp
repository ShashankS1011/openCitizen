// The ship's gear and ramp, run by `python3 Tools/ue.py gear`: pictures of her landed (gear down, ramp open), of the
// ramp going up and shut, and of her in the air with the gear stowed, from where Tools/blender/make_ship_v3.py takes
// its previews (to set beside them); and the rules: no gear up on the ground, a shut ramp keeps people in, the
// assist raises the gear once she is clear, no ramp in flight, no cruise with the ramp open or the gear down, a
// landing on her belly hurts her and leaves her lower, and the gear lowered under her lifts her back up.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceGear, Display, All);

void ASpaceGameMode::TickGearTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("gear"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceGear, Display, TEXT("[gear] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		TestShots = 0;
	};
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	// A picture from a point of the ship's own space toward another, with a lens as Blender's previews have it
	// (on its 36 mm film), her up kept up.
	const auto Shoot = [this, Player](const TCHAR* Name, const FVector& EyeM, const FVector& AtM, const double LensMm)
	{
		const FVector From = Ship->FromShipM(EyeM);
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->FromShipM(AtM) - From, Ship->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2.0 * FMath::Atan(18.0 / LensMm)));
		Player->SetViewTarget(Camera);
		const FString File = ShotDir / FString::Printf(TEXT("gear_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	// The views, as the model's previews name them.
	struct FView
	{
		const TCHAR* Name;
		FVector EyeM;
		FVector AtM;
		double Lens;
	};
	static const FView Rear{TEXT("rear"), FVector(-20.5, 4.6, 2.5), FVector(-2.0, -0.3, 1.5), 36.0};
	static const FView FrontLow{TEXT("front_low"), FVector(16.5, -8.0, -0.5), FVector(0.5, 0.0, 1.3), 38.0};
	static const FView Chin{TEXT("chin"), FVector(9.6, 3.4, -1.15), FVector(5.6, 0.0, -0.45), 34.0};
	static const FView Side{TEXT("gear"), FVector(1.8, 7.2, -0.3), FVector(-2.0, 2.2, -0.3), 40.0};
	static const FView Inside{TEXT("cabin_back"), FVector(2.6, 0.25, 1.65), FVector(-4.0, -0.2, 0.7), 15.0};
	const auto ShootSet = [&](const TCHAR* Stage, const TArray<const FView*>& Views, const double From)
	{
		// One view a second from From on; true once all are taken.
		const int32 Index = FMath::FloorToInt32(T - From);
		if (Index >= 0 && Index < Views.Num() && TestShots <= Index)
		{
			Shoot(*FString::Printf(TEXT("%s_%s"), Stage, Views[Index]->Name), Views[Index]->EyeM, Views[Index]->AtM, Views[Index]->Lens);
			TestShots = Index + 1;
		}
		return Index >= Views.Num();
	};
	ASpaceShip::FCommands Fly;

	if (TestPhase == 0)
	{
		if (TestNote == 0)
		{
			TestNote = 1;
			TestClock = 0.0;
			Check(Ship->HasMovingGear() && Ship->HasRampDoor(), FString::Printf(TEXT("she has %d moving parts, gear and ramp among them"), Ship->Class().Parts.Num()));
			Check(Ship->IsGearDown() && Ship->IsRampOpen(), TEXT("landed, her gear is down and her ramp open"));
			Check(!Ship->SetGear(false) && Ship->IsGearGoingDown(), TEXT("the gear will not go up while it carries her"));
			Check(Ship->LightsMode() == 1 && Ship->GlowingSurfaces() > 0, FString::Printf(TEXT("her navigation lights are on (%d glowing surfaces switched)"), Ship->GlowingSurfaces()));
			Ship->SetLights(2);
			Check(Ship->LandingLampsOn(), TEXT("with the gear down, her landing lamps can be lit"));
			Ship->SetLights(0);
			Check(!Ship->LandingLampsOn() && Ship->LightsMode() == 0, TEXT("and she can run dark"));
			Ship->SetLights(1);
			TestLow = Ship->AltitudeM();
			// Out of the way of the pictures: inside, at the back of the cabin.
			Walker->PlaceOnFloor(Ship->Body(), Ship->FromShipM(FVector(-1.6, 0.0, 0.0)), -Ship->GetActorForwardVector());
		}
		if (ShootSet(TEXT("0_down"), {&Rear, &FrontLow, &Chin, &Side}, 1.0))
		{
			Player->SetViewTarget(Walker);
			Next();
		}
	}
	else if (TestPhase == 1)
	{
		// The ramp up, with the player at the back of the cabin: shut, it is a wall.
		if (TestNote == 0)
		{
			Check(!Ship->IsAnyoneOnRamp(), TEXT("nobody is on the ramp"));
			Check(Ship->SetRamp(false), TEXT("the ramp is told to go up"));
			TestNote = 1;
		}
		if (TestNote == 1 && T > 3.6)
		{
			Shoot(TEXT("1_ramp_going_up_rear"), Rear.EyeM, Rear.AtM, Rear.Lens);
			TestNote = 2;
		}
		if (TestNote == 2 && T > 9.0)
		{
			Check(Ship->IsRampShut(), FString::Printf(TEXT("the ramp is shut after 9 s (%.2f)"), Ship->RampState()));
			TestNote = 3;
		}
		if (TestNote >= 3 && ShootSet(TEXT("2_shut"), {&Rear, &Inside}, 9.5))
		{
			Player->SetViewTarget(Walker);
			Walker->PlaceOnFloor(Ship->Body(), Ship->FromShipM(FVector(-1.6, 0.0, 0.0)), -Ship->GetActorForwardVector());
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// The player walks aft into the shut door for five seconds.
		ASpaceCharacter::FCommands Walk;
		Walk.Forward = 1.0;
		Walker->Script = Walk;
		if (T > 5.0)
		{
			const FVector At = Ship->ToShipM(Walker->GetActorLocation() - Walker->GetActorUpVector() * 90.0);
			Check(At.X > Ship->Class().DoorM.X - 0.35 && At.Z > -0.3, FString::Printf(TEXT("walking aft into the shut ramp, the player is still aboard (%.2f m along, %.2f m up)"), At.X, At.Z));
			Walker->Script = ASpaceCharacter::FCommands();
			Ship->SeatPilot(Walker);
			Next();
		}
		return;
	}
	else if (TestPhase == 3)
	{
		// Up: the assist takes the gear up once she is well clear.
		const double Up = Ship->AltitudeM() - TestLow;
		Fly.Up = Up < 90.0 ? 1.0 : 0.0;
		if (TestNote == 0 && Up > 20.0)
		{
			Check(!Ship->SetRamp(true) && !Ship->IsRampGoingOpen(), FString::Printf(TEXT("the ramp will not come down %.0f m up (\"%s\")"), Up, *Ship->RampBlocked(true)));
			TestNote = 1;
		}
		if (TestNote == 1 && Up > 60.0)
		{
			Check(!Ship->IsGearGoingDown(), FString::Printf(TEXT("the assist has the gear going up %.0f m up"), Up));
			TestNote = 2;
		}
		if (TestNote == 2 && Ship->IsGearUp() && Ship->SpeedMps() < 3.0)
		{
			Check(Ship->CruiseBlocked() != TEXT("RAMP OPEN") && Ship->CruiseBlocked() != TEXT("GEAR DOWN"), FString::Printf(TEXT("gear up and ramp shut, neither stops the cruise drive (\"%s\")"), *Ship->CruiseBlocked()));
			Ship->SnapParts(0.0, 1.0);
			Check(Ship->CruiseBlocked() == TEXT("RAMP OPEN"), TEXT("with the ramp open the cruise drive will not engage"));
			Ship->SnapParts(1.0, 0.0);
			Check(Ship->CruiseBlocked() == TEXT("GEAR DOWN") && Ship->JumpBlocked() != FString(), TEXT("nor with the gear down"));
			Ship->SnapParts(0.0, 0.0);
			TestNote = 3;
			TestHigh = T;
		}
		if (TestNote >= 3 && ShootSet(TEXT("3_up"), {&FrontLow, &Chin, &Rear, &Side}, TestHigh + 1.0))
		{
			Player->SetViewTarget(Ship);
			Next();
		}
		if (T > 60.0)
		{
			Check(false, FString::Printf(TEXT("up with the gear stowed within a minute (%.0f m up, gear %.2f)"), Up, Ship->GearState()));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 4)
	{
		// Down on her belly, the assist off: it costs her.
		Ship->bAutoGear = false;
		const double Up = Ship->AltitudeM() - TestLow;
		Fly.Up = Up > 15.0 ? -1.0 : -0.25;
		if (FMath::FloorToInt32(T / 5.0) != FMath::FloorToInt32((T - DeltaSeconds) / 5.0))
		{
			UE_LOG(LogSpaceGear, Display, TEXT("[gear]   %.0f s: %.1f m over where she stood, %.1f m/s, %s, gear %.2f"), T, Up, Ship->SpeedMps(), Ship->IsLanded() ? TEXT("landed") : TEXT("flying"), Ship->GearState());
		}
		if (TestNote == 0)
		{
			TestHigh = Ship->HullLevel();
			TestNote = 1;
		}
		if (TestNote == 1 && Ship->IsLanded())
		{
			TestNote = 2;
			TestClock = 0.0;
		}
		if (TestNote == 2 && T > 1.5)
		{
			const double Sank = TestLow - Ship->AltitudeM();
			const double Expect = Ship->Class().GearM - Ship->Class().BellyM;
			Check(Ship->BellyLandings() == 1 && Ship->HullLevel() < TestHigh - 0.03, FString::Printf(TEXT("down on her belly: hull %.0f%% to %.0f%%"), TestHigh * 100.0, Ship->HullLevel() * 100.0));
			Check(FMath::Abs(Sank - Expect) < 0.3, FString::Printf(TEXT("she sits %.2f m lower than on her gear (her belly is %.2f m lower)"), Sank, Expect));
			TestNote = 3;
		}
		if (TestNote >= 3 && ShootSet(TEXT("4_belly"), {&FrontLow}, 2.0))
		{
			Player->SetViewTarget(Ship);
			Check(Ship->SetGear(true), TEXT("the gear is lowered under her"));
			Next();
		}
		if (T > 90.0)
		{
			Check(false, TEXT("down within a minute and a half"));
			TestPhase = 9;
		}
	}
	else if (TestPhase == 5)
	{
		// The gear comes down under her and lifts her; getting up, the pilot has the ramp lowered.
		if (T > 7.5 && TestNote == 0)
		{
			Check(Ship->IsGearDown() && FMath::Abs(Ship->AltitudeM() - TestLow) < 0.25, FString::Printf(TEXT("the gear down lifts her back to %.2f m (%.2f on her gear before)"), Ship->AltitudeM(), TestLow));
			Ship->bAutoGear = true;
			Player->SetViewTarget(Walker);
			Ship->UnseatPilot();
			Check(Ship->IsRampGoingOpen(), TEXT("the pilot gets up and the ramp comes down"));
			TestNote = 1;
		}
		if (TestNote == 1 && T > 17.0)
		{
			Check(Ship->IsRampOpen(), TEXT("the ramp is open again"));
			TestPhase = 9;
		}
	}
	else
	{
		UE_LOG(LogSpaceGear, Display, TEXT("[gear] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceGear, Display, TEXT("[gear] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}
	if (Ship->HasPilot())
	{
		Ship->Script = Fly;
	}
}
