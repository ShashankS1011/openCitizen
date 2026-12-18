// The moon, run by `python3 Tools/ue.py moon`: the ship stood down on Pale's ground at a level
// place under the home world, the pilot out and walking on it in its own light gravity, and the
// ship up and away again. Pale is a world of its own, 38,400 km from the home world at the
// middle of everything, so this is also the check that "up", "down" and height are taken from
// whichever world is near.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceProps.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceMoon, Display, All);

void ASpaceGameMode::TickMoonTest(const float DeltaSeconds)
{
	// (The same check serves for Cinder, Hale, Kharis, Vesper and Pelagos via -On<World>.)
	const bool bOnCinder = FParse::Param(FCommandLine::Get(), TEXT("OnCinder"));
	const bool bOnHale = FParse::Param(FCommandLine::Get(), TEXT("OnHale"));
	const bool bOnKharis = FParse::Param(FCommandLine::Get(), TEXT("OnKharis"));
	const bool bOnVesper = FParse::Param(FCommandLine::Get(), TEXT("OnVesper"));
	const bool bOnPelagos = FParse::Param(FCommandLine::Get(), TEXT("OnPelagos"));
	APlanetActor* Body = bOnCinder ? CinderPlanet.Get()
		: bOnHale ? HalePlanet.Get()
		: bOnKharis ? LandableWorlds.FindRef(FSpaceSystem::Kharis).Get()
		: bOnVesper ? LandableWorlds.FindRef(FSpaceSystem::Vesper).Get()
		: bOnPelagos ? LandableWorlds.FindRef(FSpaceSystem::Pelagos).Get()
		: MoonPlanet.Get();
	const TCHAR* Tag = bOnCinder ? TEXT("cinder")
		: bOnHale ? TEXT("hale")
		: bOnKharis ? TEXT("kharis")
		: bOnVesper ? TEXT("vesper")
		: bOnPelagos ? TEXT("pelagos")
		: TEXT("moon");
	const TCHAR* Called = bOnCinder ? TEXT("Cinder")
		: bOnHale ? TEXT("Hale")
		: bOnKharis ? TEXT("Kharis")
		: bOnVesper ? TEXT("Vesper")
		: bOnPelagos ? TEXT("Pelagos")
		: TEXT("Pale");
	const bool bHasOcean = bOnVesper || bOnPelagos;
	const float MaxExpectedGravityScale = (bOnKharis || bOnPelagos) ? 1.05f : 0.72f;
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, Tag)))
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
	const auto Check = [this, Tag, Called](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceMoon, Display, TEXT("[%s] %s: %s"), Tag, *What.Replace(TEXT("Pale"), Called, ESearchCase::CaseSensitive), bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Picture = [this, Tag](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("%s_%s.png"), Tag, Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
	};
	const auto LookFrom = [this, Player](const FVector& FromM, const FVector& AtM, const float Fov)
	{
		const FVector From = Ship->FromShipM(FromM);
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->FromShipM(AtM) - From, Ship->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		Player->SetViewTarget(Camera);
	};
	ASpaceShip::FCommands Fly;
	ASpaceCharacter::FCommands Walk;

	if (TestPhase == 0)
	{
		if (!Body)
		{
			Check(false, TEXT("Pale has been made a world of its own"));
			TestPhase = 5;
			return;
		}
		// A level place in the morning of Pale's day: half a right angle round from right under the sun.
		const planet::TerrainModel& Terrain = Body->Terrain();
		const planet::Vec3d Home = planet::normalized(Body->ToPlanetM(PlanetUnreal::Position(SunPlanetM)));
		const planet::Vec3d Across = planet::normalized(planet::cross(Home, planet::Vec3d(0.0, 0.0, 1.0)));
		double Best = 1.0e9;
		const int32 Tries = bHasOcean ? 1600 : 400;
		for (int32 Try = 0; Try < Tries; ++Try)
		{
			const double Angle = 0.55 + 0.008 * (Try % 40);
			const double Round = 0.16 * (Try / 40);
			const planet::Vec3d Side = Across * FMath::Cos(Round) + planet::cross(Home, Across) * FMath::Sin(Round);
			const planet::Vec3d Dir = planet::normalized(Home * FMath::Cos(Angle) + Side * FMath::Sin(Angle));
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			if (bHasOcean)
			{
				const double H = Terrain.heightAt(Dir);
				if (H < 12.0)
				{
					continue;
				}
			}
			const double Slope = Terrain.slopeDegAt(Dir, 30.0) + Terrain.slopeDegAt(Dir, 4.0);
			if (Slope < Best)
			{
				Best = Slope;
				MoonSpot = Dir;
			}
		}
		const double HeightM = Terrain.heightAt(MoonSpot);
		Check(Best < (bHasOcean ? 16.0 : 8.0), FString::Printf(TEXT("a level place on Pale: %.1f degrees of slope, %.0f m above its datum, %.0f km from the home world, the sun %.0f degrees up"), Best * 0.5, HeightM,
			Body->GetActorLocation().Size() * 1.0e-5, 90.0 - FMath::RadiansToDegrees(FMath::Acos(planet::dot(Home, MoonSpot)))));
		Ship->SeatPilot(Walker);
		// (Her nose away from the sun, so that what is ahead of her is lit.)
		Ship->Park(Body, MoonSpot, (Home - MoonSpot * planet::dot(Home, MoonSpot)) * -1.0);
		Next();
	}
	else if (TestPhase == 1)
	{
		// Her ground is made while she stands there; then a look from her helm and from outside.
		if (TestNote == 0 && (T > 25.0 || (T > 6.0 && Body->IsSettled())))
		{
			Check(Body->NumChunks() > 20 && !Body->IsHidden(), FString::Printf(TEXT("Pale's own ground is drawn: %d patches after %.0f s"), Body->NumChunks(), T));
			Check(Ship->Body() == Body && Ship->IsLanded() && Ship->AltitudeM() < 6.0,
				FString::Printf(TEXT("the ship stands on it: %.1f m above its ground, landed %d"), Ship->AltitudeM(), Ship->IsLanded() ? 1 : 0));
			const FVector Up = Body->UpAt(Ship->GetActorLocation());
			Check(FVector::DotProduct(Ship->GetActorUpVector(), Up) > 0.97, FString::Printf(TEXT("she stands upright on it (%.2f)"), FVector::DotProduct(Ship->GetActorUpVector(), Up)));
			Picture(TEXT("1_helm"));
			TestNote = 1;
			TestLogAt = T;
		}
		else if (TestNote == 1 && T > TestLogAt + 1.5)
		{
			LookFrom(FVector(42.0, -34.0, 9.0), FVector(0.0, 0.0, 2.0), 62.f);
			TestNote = 2;
		}
		else if (TestNote == 2 && T > TestLogAt + 4.5)
		{
			Picture(TEXT("2_landed"));
			TestNote = 3;
		}
		else if (TestNote == 3 && T > TestLogAt + 6.0)
		{
			LookFrom(FVector(-150.0, 90.0, 260.0), FVector(60.0, 0.0, -30.0), 70.f);
			TestNote = 4;
		}
		else if (TestNote == 4 && T > TestLogAt + 10.0)
		{
			Picture(TEXT("3_from_above"));
			TestNote = 40;
		}
		else if (TestNote == 40 && T > TestLogAt + 11.0)
		{
			// (A close look at the ground where patches of different fineness meet, a hundred-odd metres off her bow.)
			LookFrom(FVector(104.0, -34.0, 5.0), FVector(126.0, -17.0, -2.5), 55.f);
			TestNote = 41;
		}
		else if (TestNote == 41 && T > TestLogAt + 14.0)
		{
			Picture(TEXT("3b_ground"));
			TestNote = 5;
		}
		else if (TestNote == 5 && T > TestLogAt + 15.5)
		{
			// Out on to the ground, thirty paces off her bow.
			Player->SetViewTarget(Walker);
			Ship->UnseatPilot();
			const planet::Vec3d Off = planet::normalized(Body->ToPlanetM(Ship->GetActorLocation() + Ship->GetActorForwardVector() * 1500.0 + Ship->GetActorRightVector() * 4500.0));
			Walker->Place(Body, Off, planet::normalized(PlanetUnreal::ToPlanetPosition(Ship->GetActorForwardVector() * 100.0)));
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// On foot: found the ground, light on their feet, and able to walk about.
		if (TestNote == 0 && (Walker->bGroundFound || T > 40.0) && T > 3.0)
		{
			const FVector Up = Body->UpAt(Walker->GetActorLocation());
			Check(Walker->bGroundFound && FMath::Abs(Walker->FeetAboveGroundM()) < 1.5,
				FString::Printf(TEXT("the pilot stands on Pale: feet %.2f m off its ground after %.0f s"), Walker->FeetAboveGroundM(), T));
			Check(FVector::DotProduct(Walker->GetActorUpVector(), Up) > 0.98 && Walker->GetCharacterMovement()->GravityScale < MaxExpectedGravityScale,
				FString::Printf(TEXT("up is away from Pale's middle (%.2f), and things fall at %.0f%% of what they do at home"), FVector::DotProduct(Walker->GetActorUpVector(), Up),
					Walker->GetCharacterMovement()->GravityScale * 100.f));
			TestLow = 0.0;
			PeopleWere.Reset();
			PeopleWere.Add(Walker->GetActorLocation());
			TestNote = 1;
			TestLogAt = T;
		}
		else if (TestNote == 1)
		{
			Walk.Forward = 1.0;
			Walk.bJump = T > TestLogAt + 3.0 && T < TestLogAt + 3.1;
			TestLow = FMath::Max(TestLow, Walker->FeetAboveGroundM());
			if (TestPictures == 0 && T > TestLogAt + 1.5)
			{
				Picture(TEXT("4_on_foot"));
				TestPictures = 1;
			}
			if (T > TestLogAt + 9.0)
			{
				const double Walked = FVector::Dist(Walker->GetActorLocation(), PeopleWere[0]) / 100.0;
				Check(Walked > 8.0 && FMath::Abs(Walker->FeetAboveGroundM()) < 1.5, FString::Printf(TEXT("walked %.0f m over its ground, and jumped %.1f m clear of it"), Walked, TestLow));
				// Round to look back at the ship, with the home world in the sky behind her.
				const FVector Up = Body->UpAt(Walker->GetActorLocation());
				const FVector From = Walker->GetActorLocation() + Up * 70.0 + Ship->GetActorRightVector() * 600.0 + Ship->GetActorForwardVector() * 500.0;
				Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->GetActorLocation() + Up * 500.0 - From, Up).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(62.f);
				Player->SetViewTarget(Camera);
				TestNote = 2;
				TestLogAt = T;
			}
		}
		else if (TestNote == 2 && T > TestLogAt + 2.5)
		{
			Picture(TEXT("5_ship_and_home"));
			TestNote = 3;
		}
		else if (TestNote == 3 && T > TestLogAt + 4.0)
		{
			if (bOnCinder)
			{
				// Lumenite stands out of Cinder's ground here and there: to the nearest clump, and cut it.
				ASpaceOutcrop* Clump = OutcropNear(Walker->GetActorLocation(), 400000.0);
				Check(OutcropsStanding() >= 3 && Clump != nullptr, FString::Printf(TEXT("%d clumps of lumenite stand within reach of the landing, the nearest %.0f m off"), OutcropsStanding(),
					Clump ? FVector::Dist(Clump->GetActorLocation(), Walker->GetActorLocation()) / 100.0 : -1.0));
				if (Clump)
				{
					const FVector Up = Body->UpAt(Clump->GetActorLocation());
					const FVector Side = FVector::CrossProduct(Up, Ship->GetActorForwardVector()).GetSafeNormal();
					Walker->Place(Body, planet::normalized(Body->ToPlanetM(Clump->GetActorLocation() + Side * 260.0)), planet::normalized(PlanetUnreal::ToPlanetPosition(-Side * 100.0)));
					const int32 Had = PlayerPack.Count(TEXT("shard"));
					const int32 Tools = PlayerPack.Count(TEXT("multitool"));
					Clump->Interact(*Walker);
					const int32 Bare = PlayerPack.Count(TEXT("shard")) - Had;
					PlayerPack.Add(TEXT("multitool"), Tools > 0 ? 0 : 1);
					const int32 Stood = Clump->ShardsLeft();
					Clump->Interact(*Walker);
					Check((Tools > 0 || Bare == 0) && PlayerPack.Count(TEXT("shard")) > Had && Clump->ShardsLeft() < Stood,
						FString::Printf(TEXT("it will not be cut by hand (%d), and with a multi-tool gives up shards: %d in the pack, %d left in the clump"), Bare, PlayerPack.Count(TEXT("shard")), Clump->ShardsLeft()));
					const FVector From = Clump->GetActorLocation() + Up * 150.0 + Side * 520.0 + Ship->GetActorForwardVector() * 260.0;
					Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Clump->GetActorLocation() + Up * 70.0 - From, Up).Rotator());
					Camera->GetCameraComponent()->SetFieldOfView(60.f);
					Player->SetViewTarget(Camera);
				}
				TestNote = 4;
				TestLogAt = T;
			}
			else
			{
				Player->SetViewTarget(Walker);
				Ship->SeatPilot(Walker);
				Next();
			}
		}
		else if (TestNote == 4 && T > TestLogAt + 2.5)
		{
			Picture(TEXT("5b_lumenite"));
			TestNote = 5;
		}
		else if (TestNote == 5 && T > TestLogAt + 4.0)
		{
			Player->SetViewTarget(Walker);
			Ship->SeatPilot(Walker);
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// Up and away.
		Fly.Up = 1.0;
		Fly.Forward = T > 5.0 ? 0.7 : 0.0;
		if (T > 14.0)
		{
			Check(!Ship->IsLanded() && Ship->AltitudeM() > 150.0 && Ship->Body() == Body, FString::Printf(TEXT("up off Pale: %.0f m above its ground at %.0f m/s"), Ship->AltitudeM(), Ship->SpeedMps()));
			Picture(TEXT("6_climbing"));
			TestPhase = 4;
			TestClock = 0.0;
		}
	}
	else if (TestPhase == 4)
	{
		Fly.Up = 1.0;
		Fly.Forward = 0.7;
		if (T > 1.5)
		{
			TestPhase = 5;
		}
	}
	else
	{
		UE_LOG(LogSpaceMoon, Display, TEXT("[%s] %s"), Tag, TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceMoon, Display, TEXT("[%s] done"), Tag);
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = Fly;
	Walker->Script = Walk;
}
