// The look of the game, run by `python3 Tools/ue.py look`: a small fleet action set out close about a free camera,
// eighty kilometres over Fallow, and pictures taken of it without the HUD: ships in sunlight over the planet, guns
// firing, ships under fire, fighters, a ship blowing up, the sun past a hull, the pilot's seat, the planet's limb.
// It checks nothing but that the pictures were asked for; it is for looking at, before and after work on the graphics.
// How long each frame took is logged for each scene.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/DirectionalLight.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceLook, Display, All);

void ASpaceGameMode::TickLookTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("look"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	static double FrameSum = 0.0;
	static int32 Frames = 0;
	static double FrameWorst = 0.0;
	FrameSum += FApp::GetDeltaTime();
	FrameWorst = FMath::Max(FrameWorst, FApp::GetDeltaTime());
	++Frames;
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("look_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
		UE_LOG(LogSpaceLook, Display, TEXT("[look] picture %s: %.1f ms a frame over the scene (worst %.0f ms)"), Name, Frames > 0 ? FrameSum / Frames * 1000.0 : 0.0, FrameWorst * 1000.0);
		FrameSum = 0.0;
		Frames = 0;
		FrameWorst = 0.0;
	};
	const auto Hud = [Player](const bool bShown)
	{
		if (Player && Player->GetHUD())
		{
			Player->GetHUD()->bShowHUD = bShown;
		}
	};
	// The camera at a place, looking at another, the planet under it.
	const auto Look = [this, Player](const FVector& From, const FVector& At, const float Fov)
	{
		const FVector Up = PlanetUnreal::Direction(planet::normalized(ViewPlanetM));
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ((At - From).GetSafeNormal(), Up).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		if (Player->GetViewTarget() != Camera)
		{
			Player->SetViewTarget(Camera);
		}
	};
	FSpaceFleetBattle* War = FleetWar.Get();
	static int32 Hammer = -1, Lantern = -1, Red = -1, Iron = -1, Keep = -1, Hawk = -1;
	static FVector TestTarget = FVector::ZeroVector, TestHeading = FVector::ForwardVector;
	const auto ShipOf = [War](const int32 Id, const int32 Index) -> ASpaceRaider*
	{
		const FFleetGroup* Of = War ? War->Group(Id) : nullptr;
		int32 Seen = 0;
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Of ? Of->Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
		{
			if (Each.IsValid() && Each->IsAlive() && Seen++ == Index)
			{
				return Each.Get();
			}
		}
		return nullptr;
	};
	const FVector SunWay = Sun ? -Sun->GetActorForwardVector() : FVector::UpVector;

	if (TestPhase == 0)
	{
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(FSpaceSystem::Outpost, Up);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector Ahead = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector Here = PlanetUnreal::Position(SkyM);
		Ship->SeatPilot(Walker);
		Ship->PlaceInFlight(Planet, Here, Ahead, UpCm);
		FSpaceFleetBattle& Set = StartFleetBattle(Here + Ahead * 400000.0, UpCm);
		const FVector Right = FVector::CrossProduct(UpCm, Ahead);
		const int32 Ours = Set.AddSide(ESpaceFaction::Combine, TEXT("Combine"), true);
		const int32 Theirs = Set.AddSide(ESpaceFaction::Guild, TEXT("Guild"), false);
		Hammer = Set.AddTaskGroup(Ours, TEXT("Hammer"), {ESpaceWarshipClass::Frigate, ESpaceWarshipClass::Destroyer}, Here + Ahead * 90000.0 + Right * 30000.0, Ahead);
		Lantern = Set.AddTaskGroup(Ours, TEXT("Lantern"), {ESpaceWarshipClass::Carrier}, Here - Ahead * 150000.0 - Right * 60000.0, Ahead);
		Red = Set.AddSquadron(Ours, TEXT("Red"), Lantern, 4);
		const FVector There = Here + Ahead * 650000.0;
		Iron = Set.AddTaskGroup(Theirs, TEXT("Iron"), {ESpaceWarshipClass::Cruiser, ESpaceWarshipClass::Corvette}, There, -Ahead);
		Keep = Set.AddTaskGroup(Theirs, TEXT("Keep"), {ESpaceWarshipClass::Carrier}, There + Ahead * 250000.0 + Right * 100000.0, -Ahead);
		Hawk = Set.AddSquadron(Theirs, TEXT("Hawk"), Keep, 4);
		Set.SetPlayer(Ours, EFleetPost::FleetCaptain, Hammer);
		UE_LOG(LogSpaceLook, Display, TEXT("[look] a small action set out over Fallow: ok"));
		Hud(false);
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		FrameSum = 0.0;
		Frames = 0;
		FrameWorst = 0.0;
	}
	else if (TestPhase == 1)
	{
		ASpaceRaider* Frigate = ShipOf(Hammer, 0);
		ASpaceRaider* Destroyer = ShipOf(Hammer, 1);
		ASpaceRaider* Cruiser = ShipOf(Iron, 0);
		ASpaceRaider* Corvette = ShipOf(Iron, 1);
		ASpaceRaider* Fighter = ShipOf(Red, 0);
		const FVector Up = PlanetUnreal::Direction(planet::normalized(ViewPlanetM));
		// Each scene: the camera is put where it is wanted every frame for a while (the ships move), then the picture.
		struct FScene { double From; double At; const TCHAR* Name; };
		static const FScene Scenes[] = {{1.0, 5.0, TEXT("1_ships")}, {5.5, 16.0, TEXT("2_firing")}, {16.5, 24.0, TEXT("3_under_fire")}, {24.5, 30.0, TEXT("4_fighters")},
			{30.5, 34.3, TEXT("5_blast")}, {34.3, 35.6, TEXT("5b_blast_later")}, {36.0, 40.0, TEXT("6_sun")}, {40.5, 44.0, TEXT("7_seat")}, {44.5, 48.0, TEXT("8_limb")}};
		const int32 Count = UE_ARRAY_COUNT(Scenes);
		if (TestNote >= Count)
		{
			if (T > Scenes[Count - 1].At + 1.0)
			{
				++TestPhase;
			}
		}
		else
		{
			const FScene& Scene = Scenes[TestNote];
			if (T >= Scene.From)
			{
				switch (TestNote)
				{
				case 0:
					if (Destroyer && Frigate)
					{
						// Off the destroyer's bow, looking back along her and the frigate, sunlit, the planet under them.
						const FVector At = Destroyer->GetActorLocation();
						const FVector Side = FVector::CrossProduct(SunWay, Destroyer->GetActorForwardVector()).GetSafeNormal();
						Look(At + Destroyer->GetActorForwardVector() * 26000.0 + SunWay * 9000.0 + Side * 14000.0 + Up * 4000.0, At + Destroyer->GetActorForwardVector() * 3000.0, 50.f);
					}
					break;
				case 1:
					if (Frigate && Cruiser)
					{
						// Behind and above the frigate, looking past her at the enemy she is firing on.
						const FVector At = Frigate->GetActorLocation();
						const FVector Way = (Cruiser->GetActorLocation() - At).GetSafeNormal();
						Look(At - Way * 14000.0 + Up * 4500.0 + FVector::CrossProduct(Up, Way) * 5000.0, At + Way * 30000.0, 55.f);
					}
					break;
				case 2:
					if (Cruiser)
					{
						// Close off the cruiser as the shot comes in.
						const FVector At = Cruiser->GetActorLocation();
						const FVector Side = FVector::CrossProduct(Up, Cruiser->GetActorForwardVector()).GetSafeNormal();
						Look(At + Side * 16000.0 + Cruiser->GetActorForwardVector() * 12000.0 + Up * 3000.0, At, 55.f);
					}
					break;
				case 3:
					if (Fighter)
					{
						// On a fighter's tail.
						const FVector At = Fighter->GetActorLocation();
						Look(At - Fighter->GetActorForwardVector() * 2600.0 + Fighter->GetActorUpVector() * 700.0 + Fighter->GetActorRightVector() * 900.0, At + Fighter->GetActorForwardVector() * 3000.0, 65.f);
					}
					break;
				case 4:
				case 5:
					{
						// The corvette goes up, seen from near: followed as she drifts, burning, to the blast that ends her.
						static TWeakObjectPtr<ASpaceRaider> Doomed;
						if (Corvette && !Doomed.IsValid())
						{
							Doomed = Corvette;
						}
						if (ASpaceRaider* Her = Doomed.Get())
						{
							TestTarget = Her->GetActorLocation();
							if (Her->IsAlive())
							{
								TestHeading = FVector::CrossProduct(Up, Her->GetActorForwardVector()).GetSafeNormal();
							}
							if (TestNote == 4 && T >= Scene.At - 2.9 && Her->IsAlive())
							{
								Her->TakeHit(1.0e7, Her->GetActorLocation(), nullptr);
								UE_LOG(LogSpaceLook, Display, TEXT("[look] the corvette is destroyed, to see her go"));
							}
						}
						if (!TestTarget.IsZero())
						{
							Look(TestTarget + TestHeading * 13000.0 + Up * 3000.0, TestTarget, 55.f);
						}
					}
					break;
				case 6:
					if (Destroyer)
					{
						// The sun, half hidden by the destroyer's hull.
						// (From her shaded side, far enough to one side of the line to the sun that it stands just clear of her.)
						const FVector At = Destroyer->GetActorLocation();
						const FVector Side = FVector::CrossProduct(SunWay, Up).GetSafeNormal();
						const FVector From = At - SunWay * 26000.0 + Side * 5200.0;
						Look(From, From + SunWay * 100000.0 - Side * 12000.0, 60.f);
					}
					break;
				case 7:
					// The pilot's seat, as it is flown, HUD and all.
					if (Player->GetViewTarget() != Ship)
					{
						Player->SetViewTarget(Ship);
						Hud(true);
					}
					break;
				default:
					{
						// The planet's limb: low over the horizon, toward the sun's side.
						Hud(false);
						const FVector At = Ship->GetActorLocation();
						const FVector Flat = (SunWay - Up * FVector::DotProduct(SunWay, Up)).GetSafeNormal();
						Look(At + Up * 20000.0, At + Flat * 1000000.0 - Up * 200000.0, 60.f);
					}
					break;
				}
			}
			if (T >= Scene.At)
			{
				Picture(Scene.Name);
				++TestNote;
			}
		}
	}
	else
	{
		Hud(true);
		UE_LOG(LogSpaceLook, Display, TEXT("[look] %s"), TestFailures == 0 ? TEXT("all pictures taken") : TEXT("some pictures FAILED"));
		UE_LOG(LogSpaceLook, Display, TEXT("[look] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = ASpaceCharacter::FCommands();
}
