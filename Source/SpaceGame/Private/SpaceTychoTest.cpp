// Tycho Deep, run by `python3 Tools/ue.py tycho`: the Concord's base on the moon is there, on
// ground made level for it, with its pads, people and market; the ship stands on its pad and is
// in port; the pilot walks in its hall in the moon's light gravity; and pictures of it from
// outside and in.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceTycho, Display, All);

void ASpaceGameMode::TickTychoTest(const float DeltaSeconds)
{
	// (The same check serves for the Kiln, the Guild's claim on Cinder: `python3 Tools/ue.py kiln`.)
	const bool bAtKiln = FParse::Param(FCommandLine::Get(), TEXT("AtKiln"));
	ASpaceSite* Place = bAtKiln ? Claim.Get() : Base.Get();
	APlanetActor* Body = bAtKiln ? CinderPlanet.Get() : MoonPlanet.Get();
	const TCHAR* Tag = bAtKiln ? TEXT("kiln") : TEXT("tycho");
	const int32 Index0 = bAtKiln ? static_cast<int32>(FSpaceSystem::Kiln) : static_cast<int32>(FSpaceSystem::Tycho);
	const int32 On = bAtKiln ? static_cast<int32>(FSpaceSystem::Cinder) : static_cast<int32>(FSpaceSystem::Moon);
	const ESpaceFaction Whose = bAtKiln ? ESpaceFaction::Guild : ESpaceFaction::Concord;
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, Tag)))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Check = [this, Tag](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceTycho, Display, TEXT("[%s] %s: %s"), Tag, *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestPictures = 0;
		TestNote = 0;
	};
	ASpaceCharacter::FCommands Walk;
	if (TestPhase == 0)
	{
		if (!Place || !Body)
		{
			Check(false, TEXT("the place has been built on its world"));
			TestPhase = 4;
			return;
		}
		Check(Place->Pads().Num() >= 2, FString::Printf(TEXT("it has %d pads"), Place->Pads().Num()));
		Check(Place->Folk().Num() >= (bAtKiln ? 12 : 18), FString::Printf(TEXT("%d people are about it"), Place->Folk().Num()));
		Check(Place->NavNodes().Num() > 30, FString::Printf(TEXT("its walks make a net of %d points"), Place->NavNodes().Num()));
		Check(Factions.Owner(Index0) == Whose && Economy.MarketAt(Index0) != nullptr, FString::Printf(TEXT("it is the %s', and has a market"), FSpaceFactions::Info(Whose).Short));
		Check(System.Place(Index0).bExists && planet::length(System.Place(Index0).CentreM - System.Place(On).CentreM) < System.Place(On).RadiusM + 30000.0,
			FString::Printf(TEXT("the map has it, on %s"), *System.Place(On).Name));
		Ship->SeatPilot(Walker);
		if (Place->Pads().Num() > 0)
		{
			Ship->ParkOnPad(Body, Place->Pads()[0]);
		}
		Next();
	}
	else if (TestPhase == 1)
	{
		if (T > 25.0 || (T > 8.0 && Body->IsSettled()))
		{
			Check(Ship->IsLanded() && Ship->Body() == Body && DockedPlace() == Index0,
				FString::Printf(TEXT("the ship stands on its pad there and is in port (%d patches of that world's ground drawn)"), Body->NumChunks()));
			Next();
		}
	}
	else if (TestPhase == 2)
	{
		// A look round: from the air on four sides, from beside the pad, and in the hall where people come in.
		FVector InCm = Place->GetActorLocation();
		FVector InFace = Place->GetActorForwardVector();
		Place->PlayerSpot(TEXT("arrivals"), InCm, InFace);
		const FVector In = Place->GetActorTransform().InverseTransformPositionNoScale(InCm) / 100.0;
		const FVector Face = Place->GetActorTransform().InverseTransformVectorNoScale(InFace).GetSafeNormal();
		const FVector Pad = Place->Pads().Num() > 0 ? Place->GetActorTransform().InverseTransformPositionNoScale(Place->Pads()[0].CentreCm) / 100.0 : FVector::ZeroVector;
		struct FView
		{
			const TCHAR* Name;
			FVector From;
			FVector At;
			float Fov;
		};
		const FView Views[] = {
			{TEXT("1_approach"), FVector(-330.0, -160.0, 120.0), FVector(0.0, 0.0, 6.0), 58.f},
			{TEXT("2_other_side"), FVector(260.0, 220.0, 90.0), FVector(0.0, 0.0, 6.0), 58.f},
			{TEXT("3_low"), FVector(-150.0, 190.0, 14.0), FVector(0.0, 0.0, 8.0), 66.f},
			{TEXT("4_pad"), Pad + FVector(46.0, 38.0, 7.0), Pad + FVector(0.0, 0.0, 4.0), 70.f},
			{TEXT("5_hall"), In + FVector(0.0, 0.0, 1.7), In + Face * 20.0 + FVector(0.0, 0.0, 2.6), 88.f},
			{TEXT("6_hall_back"), In + Face * 22.0 + FVector(-Face.Y, Face.X, 0.0) * 3.5 + FVector(0.0, 0.0, 1.9), In + FVector(0.0, 0.0, 2.0), 88.f},
			{TEXT("7_hall_across"), In + Face * 8.0 + FVector(-Face.Y, Face.X, 0.0) * 7.0 + FVector(0.0, 0.0, 1.7), In + Face * 10.0 - FVector(-Face.Y, Face.X, 0.0) * 12.0 + FVector(0.0, 0.0, 2.2), 88.f},
		};
		const int32 Index = FMath::FloorToInt32(T / 3.4);
		if (Index >= UE_ARRAY_COUNT(Views))
		{
			// Out of the seat and into the hall, where people come in.
			Player->SetViewTarget(Walker);
			Ship->UnseatPilot();
			Walker->PlaceOnFloor(Body, InCm, InFace);
			PeopleWere.Reset();
			PeopleWere.Add(InCm);
			Next();
		}
		else
		{
			const FView& View = Views[Index];
			const FVector From = Place->ToWorld(View.From);
			Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Place->ToWorld(View.At) - From, Place->GetActorUpVector()).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
			Player->SetViewTarget(Camera);
			if (TestPictures == Index && T >= Index * 3.4 + 2.6)
			{
				const FString File = ShotDir / FString::Printf(TEXT("%s_%s.png"), Tag, View.Name);
				IFileManager::Get().Delete(*File, false, true, true);
				FScreenshotRequest::RequestScreenshot(File, false, false);
				++TestPictures;
			}
		}
	}
	else if (TestPhase == 3)
	{
		// On foot inside: a floor underfoot, the moon's pull, and room to walk.
		if (TestNote == 0 && (Walker->bGroundFound || T > 30.0) && T > 3.0)
		{
			Check(Walker->bGroundFound && Walker->GetCharacterMovement()->GravityScale < 0.7f,
				FString::Printf(TEXT("the pilot stands in its hall after %.0f s, and things fall at %.0f%% of what they do at home"), T, Walker->GetCharacterMovement()->GravityScale * 100.f));
			TestNote = 1;
			TestLogAt = T;
		}
		else if (TestNote == 1)
		{
			Walk.Forward = 1.0;
			// (A few paces toward the planter in the middle, and not into it.)
			if (T > TestLogAt + 1.8)
			{
				const double Walked = FVector::Dist(Walker->GetActorLocation(), PeopleWere[0]) / 100.0;
				const double Up = FVector::DotProduct(Walker->GetActorLocation() - PeopleWere[0], Place->GetActorUpVector()) / 100.0;
				Check(Walked > 2.0 && Up > -0.5 && Up < 3.0, FString::Printf(TEXT("walked %.0f m into the hall, %.1f m above its floor"), Walked, Up - 0.9));
				const FString File = ShotDir / FString::Printf(TEXT("%s_8_on_foot.png"), Tag);
				IFileManager::Get().Delete(*File, false, true, true);
				FScreenshotRequest::RequestScreenshot(File, false, false);
				TestNote = 2;
				TestLogAt = T;
			}
		}
		else if (TestNote == 2 && T > TestLogAt + 1.5)
		{
			Next();
		}
	}
	else
	{
		UE_LOG(LogSpaceTycho, Display, TEXT("[%s] %s"), Tag, TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceTycho, Display, TEXT("[%s] done"), Tag);
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = Walk;
}
