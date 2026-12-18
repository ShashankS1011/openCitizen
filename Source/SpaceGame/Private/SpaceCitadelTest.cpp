// The Citadel, run by `python3 Tools/ue.py citadel`: the player's ship is made one, eighty kilometres over Fallow;
// she is looked at from outside; her hangar's doors are shut and opened; the player is stood in a lift's car on
// the hangar deck and rides it to the deck above, and takes the tower's lift to the bridge; pictures are taken of
// each, with how long each frame took.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceCitadel, Display, All);

void ASpaceGameMode::TickCitadelTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("citadel"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	static planet::Vec3d ParkHeading{1.0, 0.0, 0.0};
	static double FrameSum = 0.0;
	static int32 Frames = 0;
	FrameSum += FApp::GetDeltaTime();
	++Frames;
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		FrameSum = 0.0;
		Frames = 0;
	};
	const auto Picture = [this](const TCHAR* Name)
	{
		const FString File = ShotDir / FString::Printf(TEXT("citadel_%s.png"), Name);
		IFileManager::Get().Delete(*File, false, true, true);
		FScreenshotRequest::RequestScreenshot(File, false, false);
		UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] picture %s: %.1f ms a frame"), Name, Frames > 0 ? FrameSum / Frames * 1000.0 : 0.0);
	};
	// The camera at a place of the ship's own (metres), looking at another.
	const auto Look = [this, Player](const FVector& FromM, const FVector& AtM, const float Fov)
	{
		const FVector From = Ship->FromShipM(FromM);
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Ship->FromShipM(AtM) - From, Ship->GetActorUpVector()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		if (Player->GetViewTarget() != Camera)
		{
			Player->SetViewTarget(Camera);
		}
	};
	const auto Hud = [Player](const bool bShown)
	{
		if (Player && Player->GetHUD())
		{
			Player->GetHUD()->bShowHUD = bShown;
		}
	};
	const auto Lift = [this](const TCHAR* Name)
	{
		const TArray<FSpaceLiftSpec>& Lifts = Ship->Class().Lifts;
		return Lifts.IndexOfByPredicate([Name](const FSpaceLiftSpec& Each) { return Each.Name == Name; });
	};
	// The walker stood in a lift's car, where it now is.
	const auto StandIn = [this](const int32 Index)
	{
		const FSpaceLiftSpec& Spec = Ship->Class().Lifts[Index];
		const FVector Middle = Spec.CarM.GetCenter();
		Walker->StandAt(Ship->FromShipM(FVector(Middle.X, Middle.Y, Spec.CarM.Min.Z + Ship->LiftOffsetM(Index) + 1.0)));
		Walker->bGroundFound = true;
	};
	const auto WalkerUp = [this]() { return Ship->ToShipM(Walker->GetActorLocation()).Z - 0.9; };

	if (TestPhase == 0)
	{
		if (!SpaceShips::Has(TEXT("citadel")))
		{
			Check(false, TEXT("the Citadel has been built"));
			TestPhase = 10;
			return;
		}
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(FSpaceSystem::Outpost, Up);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector Ahead = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		Ship->SetClass(TEXT("citadel"));
		Ship->PlaceInFlight(Planet, PlanetUnreal::Position(SkyM), Ahead, UpCm);
		const FSpaceShipClass& Kind = Ship->Class();
		Check(Kind.Id == TEXT("citadel") && Kind.Lifts.Num() == 3 && Kind.MouthDrives.Num() == 2 && Kind.Parts.Num() >= 15 && Kind.DeckBays.Num() >= 8,
			FString::Printf(TEXT("the ship is a Citadel: %.0f m long, %d lifts, %d hangar doors' drives, %d moving parts, %d fighter bays, %d turrets, %d engine nozzles"), Kind.HullHalfM.X * 2.0,
				Kind.Lifts.Num(), Kind.MouthDrives.Num(), Kind.Parts.Num(), Kind.DeckBays.Num(), Kind.Turrets.Num(), Kind.NozzlesM.Num()));
		const int32 Fwd = Lift(TEXT("lift_fwd"));
		if (Fwd >= 0)
		{
			StandIn(Fwd);
		}
		Hud(false);
		Next();
	}
	else if (TestPhase == 1)
	{
		// From off her port bow, and from astern.
		if (TestNote == 0)
		{
			Look(FVector(150.0, -95.0, 45.0), FVector(10.0, 0.0, 6.0), 50.f);
			if (T > 5.0)
			{
				Picture(TEXT("1_bow"));
				TestNote = 1;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 1)
		{
			Look(FVector(-150.0, 70.0, 40.0), FVector(-20.0, 0.0, 8.0), 50.f);
			if (T > 3.0)
			{
				Picture(TEXT("2_stern"));
				Ship->SetDrive(TEXT("hangar_bow"), 0.0);
				Ship->SetDrive(TEXT("hangar_stern"), 0.0);
				TestNote = 2;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 2)
		{
			// Her hangar's doors shut, seen from ahead; then opened again.
			Look(FVector(120.0, -30.0, 14.0), FVector(60.0, 0.0, 4.0), 45.f);
			if (T > 9.5)
			{
				Check(Ship->Drive(TEXT("hangar_bow")) < 0.02 && Ship->Drive(TEXT("hangar_stern")) < 0.02, FString::Printf(TEXT("her hangar's doors shut in %.0f s (bow %.2f, stern %.2f)"), T,
					Ship->Drive(TEXT("hangar_bow")), Ship->Drive(TEXT("hangar_stern"))));
				Picture(TEXT("3_bow_shut"));
				Ship->SetDrive(TEXT("hangar_bow"), 1.0);
				Ship->SetDrive(TEXT("hangar_stern"), 1.0);
				Next();
			}
		}
	}
	else if (TestPhase == 2)
	{
		// The hangar, from inside its stern mouth looking forward.
		Look(FVector(-50.0, 3.0, 2.2), FVector(40.0, -1.0, 3.0), 75.f);
		if (T > 9.0)
		{
			Check(Ship->Drive(TEXT("hangar_bow")) > 0.98, TEXT("and open again"));
			Picture(TEXT("4_hangar"));
			Next();
		}
	}
	else if (TestPhase == 3)
	{
		// The forward lift: from the hangar deck to deck B, the player in its car.
		const int32 Fwd = Lift(TEXT("lift_fwd"));
		if (Fwd < 0)
		{
			Check(false, TEXT("she has a forward lift"));
			Next();
			return;
		}
		const FSpaceLiftSpec& Spec = Ship->Class().Lifts[Fwd];
		if (TestNote == 0)
		{
			StandIn(Fwd);
			TestLow = WalkerUp();
			int32 Stop = -1;
			bool bInside = false;
			const int32 Found = Ship->LiftAt(Walker->GetActorLocation(), Stop, bInside);
			Check(Found == Fwd && bInside && Stop == 0 && Ship->Drive(Spec.Stops[0].DoorDrive) > 0.98 && Ship->Drive(Spec.Stops.Last().DoorDrive) < 0.02,
				FString::Printf(TEXT("stood in the forward lift's car at deck %s, %.2f m up; its door there open, the door at deck %s shut"), *Spec.Stops[0].Deck, TestLow, *Spec.Stops.Last().Deck));
			Ship->CallLift(Fwd, Spec.Stops.Num() - 1);
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1)
		{
			// (Seen from along the corridor on deck B as it comes up: its door there on the left.)
			const FSpaceLiftStop& Top = Spec.Stops.Last();
			const double Side = Spec.CarM.GetCenter().Y < Top.CallM.Y ? -1.0 : 1.0;
			Look(Top.CallM + FVector(-4.2, -Side * 0.5, 1.6), Top.CallM + FVector(0.6, Side * 1.2, 1.35), 80.f);
			if ((Ship->LiftStop(Fwd) == Spec.Stops.Num() - 1 && Ship->Drive(Top.DoorDrive) > 0.98) || T > 25.0)
			{
				const double Rose = WalkerUp() - TestLow;
				Check(Ship->LiftStop(Fwd) == Spec.Stops.Num() - 1 && FMath::Abs(Rose - Top.OffsetM) < 0.4 && Ship->Drive(Spec.Stops[0].DoorDrive) < 0.02,
					FString::Printf(TEXT("the lift took her up %.2f m to deck %s in %.0f s (it is %.1f m), its door there open and the one below shut"), Rose, *Top.Deck, T, Top.OffsetM));
				Picture(TEXT("5_lift_at_b"));
				Next();
			}
		}
	}
	else if (TestPhase == 4)
	{
		// The tower's lift, to the bridge; and the bridge from the helm.
		const int32 Tower = Lift(TEXT("lift_bridge"));
		if (Tower < 0)
		{
			Check(false, TEXT("she has a lift up her tower"));
			Next();
			return;
		}
		const FSpaceLiftSpec& Spec = Ship->Class().Lifts[Tower];
		if (TestNote == 0)
		{
			StandIn(Tower);
			TestLow = WalkerUp();
			Ship->CallLift(Tower, Spec.Stops.Num() - 1);
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1 && ((Ship->LiftStop(Tower) == Spec.Stops.Num() - 1 && Ship->Drive(Spec.Stops.Last().DoorDrive) > 0.98) || T > 25.0))
		{
			const double Rose = WalkerUp() - TestLow;
			Check(Ship->LiftStop(Tower) == Spec.Stops.Num() - 1 && FMath::Abs(Rose - Spec.RiseM) < 0.4, FString::Printf(TEXT("the tower's lift took her up %.2f m to the bridge deck in %.0f s"), Rose, T));
			TestNote = 2;
			TestClock = 0.0;
		}
		else if (TestNote == 2)
		{
			const FVector Seat = Ship->Class().SeatM;
			Look(Seat + FVector(-3.7, 3.3, 1.75), Seat + FVector(1.5, -1.2, 1.0), 85.f);
			if (T > 3.0)
			{
				Picture(TEXT("6_bridge"));
				Next();
			}
		}
	}
	else if (TestPhase == 5)
	{
		// A hallway on the hangar deck, by the forward lift's landing.
		const int32 Fwd = Lift(TEXT("lift_fwd"));
		if (Fwd >= 0)
		{
			const FVector Call = Ship->Class().Lifts[Fwd].Stops[0].CallM;
			Look(Call + FVector(-6.0, 0.6, 1.7), Call + FVector(3.0, -1.0, 1.4), 80.f);
		}
		if (T > 3.0)
		{
			Picture(TEXT("7_landing"));
			Next();
		}
	}
	else if (TestPhase == 6)
	{
		// Down on open ground six hundred metres from the outpost: on her gear, her ramp let down from her starboard side.
		const FSpaceShipClass& Kind = Ship->Class();
		if (TestNote == 0)
		{
			planet::Vec3d Up;
			PortSkyM(FSpaceSystem::Outpost, Up);
			const planet::Vec3d East = planet::normalized(planet::cross(planet::Vec3d{0.0, 0.0, 1.0}, Up));
			const planet::Vec3d North = planet::cross(Up, East);
			// (The driest, most level ground of a ring of places about the outpost: not a pond, not a hillside.)
			const planet::TerrainModel& Terrain = Planet->Terrain();
			planet::Vec3d Spot = planet::normalized(Up + East * (600.0 / Terrain.radiusM()));
			double Best = 1.0e9;
			for (int32 Ring = 0; Ring < 3; ++Ring)
			{
				for (int32 Step = 0; Step < 12; ++Step)
				{
					const double Angle = Step * UE_DOUBLE_PI / 6.0;
					const planet::Vec3d Way = East * FMath::Cos(Angle) + North * FMath::Sin(Angle);
					const planet::Vec3d Across = planet::cross(Up, Way);
					const planet::Vec3d Here = planet::normalized(Up + Way * ((500.0 + 250.0 * Ring) / Terrain.radiusM()));
					double Low = 1.0e9, High = -1.0e9;
					for (const FVector2D& Off : {FVector2D(0.0, 0.0), FVector2D(80.0, 0.0), FVector2D(-80.0, 0.0), FVector2D(40.0, 45.0), FVector2D(-40.0, 45.0), FVector2D(40.0, -25.0), FVector2D(-40.0, -25.0)})
					{
						const double H = Terrain.heightAt(planet::normalized(Here + (Way * Off.X + Across * Off.Y) * (1.0 / Terrain.radiusM())));
						Low = FMath::Min(Low, H);
						High = FMath::Max(High, H);
					}
					const double Score = (High - Low) + (Low < 2.0 ? 1000.0 : 0.0);
					if (Score < Best)
					{
						Best = Score;
						Spot = Here;
						ParkHeading = Way;
					}
				}
			}
			UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] set down where the ground differs %.1f m from end to end of her"), Best);
			Ship->Park(Planet, Spot, ParkHeading);
			Ship->SnapParts(1.0, 1.0);
			Check(Kind.GearM > 5.0 && Kind.bSideRamp && Ship->HasRampDoor() && Ship->IsLanded() && Ship->IsGearDown() && Ship->IsRampOpen(),
				FString::Printf(TEXT("she is landed on her gear, her deck %.1f m off the ground, her ramp down: %.0f m wide, hinged %.1f m out from her middle and %.1f m under the hangar deck, its foot %.1f m further out"),
					Kind.GearM, Kind.RampHalfM * 2.0, FVector::DotProduct(Kind.DoorM, Kind.RampOut), -Kind.DoorM.Z, -Kind.ByRamp(Kind.BoardM).X));
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (TestNote == 1)
		{
			Look(FVector(88.0, 92.0, 30.0), FVector(12.0, 10.0, -3.0), 50.f); // (from over the treetops, if she stands in a wood)
			if (T > 5.0)
			{
				Picture(TEXT("8_landed"));
				TestNote = 2;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 2)
		{
			const FVector Foot = Kind.BoardM + Kind.RampOut * 9.0;
			Look(FVector(Foot.X + 17.0, Foot.Y, -Kind.GearM + 1.8), Kind.DoorM + Kind.RampOut * 6.0 + FVector(0.0, 0.0, 0.5), 55.f);
			if (T > 3.0)
			{
				Picture(TEXT("9_ramp"));
				// The player on the ground a little beyond the ramp's foot, facing up it.
				Walker->PlaceOnFloor(Ship->Body(), Planet->GroundUnder(Ship->FromShipM(Kind.BoardM + Kind.RampOut * 1.5)), Ship->GetActorTransform().TransformVectorNoScale(-Kind.RampOut));
				UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] she stands %.1f degrees off the level; her ramp is let down %.1f degrees past its drawn slope to meet the ground"),
					FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(Ship->GetActorUpVector(), Planet->UpAt(Ship->GetActorLocation())))), Ship->RampSagDeg);
				Next();
			}
		}
	}
	else if (TestPhase == 7)
	{
		// Up the ramp on foot and through the hall into the hangar.
		const FSpaceShipClass& Kind = Ship->Class();
		ASpaceCharacter::FCommands Walk;
		Walk.Forward = 1.0;
		Walk.bRun = true;
		const FVector At = Ship->ToShipM(Walker->GetActorLocation()) - FVector(0.0, 0.0, 0.9);
		const FVector By = Kind.ByRamp(At);
		const double InPastHinge = FVector::DotProduct(Kind.DoorM, Kind.RampOut) - 9.0; // (the nave's wall is ten metres from her middle)
		const bool bThere = By.X > InPastHinge && FMath::Abs(At.Z) < 0.5;
		if (TestNote == 0 && By.X > Kind.ByRamp(Kind.BoardM).X * 0.5)
		{
			// (Half way up: from beside the ramp.)
			const FVector Mid = Kind.DoorM + Kind.RampOut * (-Kind.ByRamp(Kind.BoardM).X * 0.5);
			Look(FVector(Mid.X + 13.0, Mid.Y + Kind.RampOut.Y * 5.0, Mid.Z - 2.0), FVector(At.X, At.Y, At.Z + 1.0), 60.f);
			TestNote = 1;
			TestClock = FMath::Max(TestClock, 0.01);
			Picture(TEXT("10_on_the_ramp"));
		}
		if (bThere || T > 60.0)
		{
			Check(bThere, FString::Printf(TEXT("the player walked up the ramp and through the hall into the hangar in %.0f s (now %.1f m in past the hinge, %.2f m above the hangar deck)"), T, By.X, At.Z));
			Check(Ship->IsByRampControl(Ship->FromShipM(Kind.DoorM - Kind.RampOut * 0.8 + FVector(0.0, 0.0, 1.0))), TEXT("the ramp is worked from just inside its hinge"));
			Next();
			Walker->Script = ASpaceCharacter::FCommands();
			return;
		}
		Ship->Script = ASpaceShip::FCommands();
		Walker->Script = Walk;
		return;
	}
	else if (TestPhase == 8)
	{
		// The hall, from the hangar's runway looking out by the mouth; then the ramp folded up to shut it.
		const FSpaceShipClass& Kind = Ship->Class();
		if (TestNote == 0)
		{
			Look(FVector(Kind.DoorM.X - 2.5, 1.5 * Kind.RampOut.Y, 1.8), Kind.DoorM + FVector(1.0, 0.0, 1.2), 75.f);
			if (T > 3.0)
			{
				Picture(TEXT("11_hall"));
				Check(Ship->SetRamp(false, false), TEXT("the ramp is told to fold up (nobody on it)"));
				TestNote = 1;
				TestClock = 0.0;
			}
		}
		else if (TestNote == 1)
		{
			Look(FVector(88.0, 92.0, 30.0), FVector(12.0, 10.0, -3.0), 50.f); // (from over the treetops, if she stands in a wood)
			if (Ship->IsRampShut() || T > 40.0)
			{
				Check(Ship->IsRampShut(), FString::Printf(TEXT("the ramp is folded up and shut after %.0f s"), T));
				TestNote = 2;
				TestClock = 0.0;
			}
		}
		else if (T > 2.0)
		{
			Picture(TEXT("12_ramp_shut"));
			Next();
		}
	}
	else if (TestPhase == 9)
	{
		if (T > 1.0)
		{
			Next();
		}
	}
	else
	{
		Hud(true);
		UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceCitadel, Display, TEXT("[citadel] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = ASpaceCharacter::FCommands();
}
