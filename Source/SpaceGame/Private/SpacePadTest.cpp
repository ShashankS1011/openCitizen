#include "SpacePadTest.h"

#include "Camera/CameraActor.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpacePad, Log, All);

namespace SpacePadTest
{
	enum class EStep : uint8 { Start, Board, Hop, HandLand, Out, Back, Leave, Off, Return, Away, Done };

	struct FState
	{
		EStep Step = EStep::Start;
		double Clock = 0.;
		double LogAt = 0.;
		double Hull = 1.;
		double WorstFloorM = 0.;
		double LastHighM = 0.;
		bool bPressed = false;
		bool bTold = false;
		TSet<FString> Taken;
	};
	static FState State;

	bool Asked() { return FParse::Param(FCommandLine::Get(), TEXT("CityLanding")); }

	static void Go(const EStep To)
	{
		State.Step = To;
		State.Clock = State.LogAt = State.WorstFloorM = 0.;
		State.bPressed = State.bTold = false;
	}

	static const ASpaceShip::FPad& Nearest(const FStage& S)
	{
		const auto& Pads = S.City->Pads();
		int32 Best = 0;
		for (int32 I = 1; I < Pads.Num(); ++I)
		{
			if (FVector::DistSquared(Pads[I].CentreCm, S.Ship->GetActorLocation()) < FVector::DistSquared(Pads[Best].CentreCm, S.Ship->GetActorLocation())) { Best = I; }
		}
		return Pads[Best];
	}

	bool Tick(const FStage& S, const double Dt)
	{
		State.Clock += Dt;
		const double T = State.Clock;
		ASpaceShip& Ship = *S.Ship;
		ASpaceCharacter& Walker = *S.Walker;
		ASpaceCharacter::FCommands Walk;
		ASpaceShip::FCommands Fly;
		const auto& Pad = Nearest(S);
		const FVector From = Ship.GetActorLocation() - Pad.CentreCm;
		const double HighM = From.Dot(Pad.Up) * .01 - Ship.Class().GearM;
		const double SinkMps = Dt > 0. ? (State.LastHighM - HighM) / Dt : 0.;
		State.LastHighM = HighM;
		const double AsideM = FVector::VectorPlaneProject(From, Pad.Up).Size() * .01;
		const double HalfM = Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * .01;
		const FVector InShip = Ship.ToShipM(Walker.GetActorLocation());
		const double SeatM = Ship.StandBySeatM().X - .15;

		const auto Picture = [&S](const TCHAR* Name)
		{
			bool bHad = false;
			State.Taken.Add(Name, &bHad);
			if (bHad) { return; }
			const FString File = S.Pictures / FString::Printf(TEXT("pad_%s.png"), Name);
			IFileManager::Get().Delete(*File, false, true, true);
			FScreenshotRequest::RequestScreenshot(File, false, false);
		};
		// Seen from the town's side of the pad, where a bystander would stand; or through the player's own eyes.
		const auto Watch = [&](const bool bOutside)
		{
			APlayerController* Player = Ship.GetWorld()->GetFirstPlayerController();
			if (!Player) { return; }
			if (!bOutside)
			{
				if (Player->GetViewTarget() == S.Camera) { Player->SetViewTarget(Ship.HasPilot() ? static_cast<AActor*>(&Ship) : &Walker); }
				return;
			}
			const FVector Eye = Pad.CentreCm - Pad.Nose * 3400. + Pad.Up.Cross(Pad.Nose) * 1900. + Pad.Up * 420.;
			S.Camera->SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Ship.GetActorLocation() - Eye, Pad.Up).Rotator());
			Player->SetViewTarget(S.Camera);
		};
		const auto Say = [&](const TCHAR* What, const double Every)
		{
			if (T < State.LogAt) { return; }
			State.LogAt += Every;
			UE_LOG(LogSpacePad, Display, TEXT("[pad] %s: %.1f s, %.2f m over %s, %.1f m from its middle, %.1f m/s, pilot %d, player %.1f/%.1f/%.1f in the ship"), What, T, HighM,
				*Pad.Name, AsideM, Ship.SpeedMps(), Ship.HasPilot() ? 1 : 0, InShip.X, InShip.Y, InShip.Z - HalfM);
		};
		// Along the ship's length, keeping to the middle of the way through her.
		const auto Along = [&](const double Way)
		{
			const FVector Want = Ship.GetActorForwardVector() * Way + Ship.GetActorRightVector() * FMath::Clamp(-1.5 * InShip.Y, -.6, .6);
			Walk.Forward = FMath::Clamp(Want.Dot(Walker.GetActorForwardVector()), -1., 1.);
			Walk.Right = FMath::Clamp(Want.Dot(Walker.GetActorRightVector()), -1., 1.);
		};
		// What stands in the way when the way in should long be over: said once, with a picture.
		const auto HeldUp = [&]()
		{
			if (State.bTold) { return; }
			State.bTold = true;
			const FVector At = Walker.GetActorLocation(), Way = Ship.GetActorForwardVector();
			FCollisionQueryParams Not(FName(TEXT("PadTest")), false, &Walker);
			TArray<FHitResult> Hits;
			Ship.GetWorld()->SweepMultiByChannel(Hits, At, At + Way * 150., Walker.GetActorQuat(), ECC_Pawn, FCollisionShape::MakeCapsule(32., 86.), Not);
			UE_LOG(LogSpacePad, Display, TEXT("[pad] held up at %.2f/%.2f, feet %.3f m, in the ship; she stands %+.3f m, gear in by %.3f m; ramp %s, doors %s, %d things ahead"), InShip.X, InShip.Y, InShip.Z - HalfM, HighM, Ship.GearStrokeM(), Ship.IsRampOpen() ? TEXT("down") : TEXT("NOT DOWN"), Ship.AreDoorsLocked() ? TEXT("locked") : TEXT("not locked"), Hits.Num());
			for (const FHitResult& Hit : Hits)
			{
				const UPrimitiveComponent* What = Hit.GetComponent();
				const FVector Where = Ship.ToShipM(Hit.ImpactPoint);
				UE_LOG(LogSpacePad, Display, TEXT("[pad]   %s %s of %s, %.0f cm ahead at %.2f/%.2f/%.3f, its face looks %.2f forward and %.2f up"), Hit.bBlockingHit ? TEXT("STOPPED BY") : TEXT("touches"),
					*GetNameSafe(What), *GetNameSafe(Hit.GetActor()), Hit.Distance, Where.X, Where.Y, Where.Z, Hit.ImpactNormal.Dot(Way), Hit.ImpactNormal.Dot(Ship.GetActorUpVector()));
			}
			Picture(TEXT("7_held_up"));
		};
		const auto SetDown = [&](const TCHAR* How)
		{
			S.Check(FMath::Abs(HighM) < .35 && AsideM < .5 * Pad.SizeM - 6. && Ship.GetActorUpVector().Dot(Pad.Up) > .998,
				FString::Printf(TEXT("set down %s on %s after %.0f s: feet %+.2f m from the deck, %.1f m from its middle"), How, *Pad.Name, T, HighM, AsideM));
			S.Check(Ship.HullLevel() > State.Hull - .001, FString::Printf(TEXT("the hull took no harm (%.0f %%)"), 100. * Ship.HullLevel()));
		};

		// The seat turns by itself: nobody walks or steers meanwhile.
		if (State.Step > EStep::Board && Ship.PilotChairMoving())
		{
			State.Clock -= Dt;
			Walker.Script = Walk;
			Ship.Script = Fly;
			return true;
		}

		switch (State.Step)
		{
		case EStep::Start:
		{
			Ship.SetRamp(true, true);
			State.Hull = Ship.HullLevel();
			const FVector Foot = Ship.FromShipM(Ship.RampFootM() + Ship.Class().RampOut * 5.);
			Walker.PlaceOnFloor(S.Planet, Pad.CentreCm + FVector::VectorPlaneProject(Foot - Pad.CentreCm, Pad.Up), Ship.GetActorForwardVector());
			Go(EStep::Board);
			break;
		}
		case EStep::Board:
		case EStep::Return:
			Watch(false);
			// (-CityLandingCrate: on the way back a box as high as a chest stands in the hatch. The ramp's help has to take them over it.)
			if (static const bool bCrate = FParse::Param(FCommandLine::Get(), TEXT("CityLandingCrate")); bCrate && State.Step == EStep::Return && T < 3. && !State.bTold)
			{
				State.bTold = true;
				UStaticMeshComponent* Box = NewObject<UStaticMeshComponent>(&Ship);
				Box->SetMobility(EComponentMobility::Movable);
				Box->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
				Box->SetCollisionProfileName(TEXT("BlockAll"));
				Box->SetupAttachment(Ship.GetRootComponent());
				Box->SetRelativeLocation((Ship.Class().DoorM + FVector(.18, 0., .5)) * 100.);
				Box->SetRelativeScale3D(FVector(.7, .7, 1.));
				Box->RegisterComponent();
				UE_LOG(LogSpacePad, Display, TEXT("[pad] a box stands in the hatch"));
			}
			if (T < 3.) { Walker.FaceAlong(Ship.GetActorForwardVector()); break; }
			Say(TEXT("going aboard"), 2.);
			if (!State.bPressed)
			{
				Along(1.);
				if (T > 14. && InShip.X < SeatM - 1.) { HeldUp(); }
				if (InShip.X >= SeatM || T > 40.) { Walk = {}; Walk.bUse = State.bPressed = true; }
				break;
			}
			if (!Ship.HasPilot() && T < 48.) { break; }
			S.Check(Ship.HasPilot(), State.Step == EStep::Board ? TEXT("walked over the pad and up the ramp, and sat down in the pilot's seat") : TEXT("came back over the pad and sat down in the seat again"));
			if (!Ship.HasPilot()) { return false; }
			Go(State.Step == EStep::Board ? EStep::Hop : EStep::Away);
			break;
		case EStep::Hop:
			Watch(true);
			Say(TEXT("lifting"), 2.);
			Fly.Up = HighM < 38. ? 1. : 0.;
			if (HighM > 20.) { Picture(TEXT("1_up")); }
			if ((HighM >= 38. && Ship.SpeedMps() < 3.) || T > 40.)
			{
				S.Check(HighM > 30., FString::Printf(TEXT("took off from %s and stood %.0f m above it"), *Pad.Name, HighM));
				if (HighM < 30.) { return false; }
				Go(EStep::HandLand);
			}
			break;
		case EStep::HandLand:
			Watch(true);
			Say(TEXT("down by hand"), 2.);
			// As fast as the height allows, slowly over the last metres.
			Fly.Up = SinkMps > FMath::Clamp(HighM * .25, 1.2, 7.) ? .15 : HighM > 8. ? -.6 : -.3;
			if (Ship.IsLanded() || T > 90.)
			{
				S.Check(Ship.IsLanded(), TEXT("landed by hand on the pad she left"));
				SetDown(TEXT("by hand"));
				Picture(TEXT("2_landed_by_hand"));
				Go(EStep::Out);
			}
			break;
		case EStep::Out:
			Watch(true);
			Say(TEXT("flying out"), 3.);
			if (T < 3.) { break; }
			Fly.Up = HighM < 120. ? 1. : 0.;
			Fly.Forward = HighM > 40. ? .8 : 0.;
			if (AsideM > 700. || T > 60.)
			{
				S.Check(AsideM > 400., FString::Printf(TEXT("flew out %.0f m from the nearest pad, %.0f m up"), AsideM, HighM));
				Go(EStep::Back);
			}
			break;
		case EStep::Back:
			Watch(true);
			Say(TEXT("back by the landing computer"), 4.);
			if (T < 3.) { Fly.bBrake = true; break; }
			if (!State.bPressed) { Fly.bAutoLand = State.bPressed = true; break; }
			if (AsideM < 25. && HighM < 30.) { Picture(TEXT("3_coming_down")); }
			if ((Ship.IsLanded() && T > 6.) || T > 240.)
			{
				S.Check(Ship.IsLanded(), TEXT("the landing computer brought her down"));
				SetDown(TEXT("by the computer"));
				Picture(TEXT("4_landed_by_computer"));
				if (!Ship.IsLanded()) { return false; }
				Go(EStep::Leave);
			}
			break;
		case EStep::Leave:
			Watch(true);
			if (T > 2. && !State.bPressed) { State.bPressed = true; Fly.bRamp = !Ship.IsRampOpen(); }
			// The ramp takes seven and a half seconds.
			if ((Ship.IsRampOpen() || T > 14.) && T > 3. && !State.bTold)
			{
				State.bTold = true;
				State.LogAt = T;
				S.Check(Ship.IsRampOpen(), TEXT("the ramp came down on the deck"));
				Fly.bLeave = true;
			}
			if (State.bTold && T > State.LogAt + 2.)
			{
				S.Check(!Ship.HasPilot(), TEXT("got out of the seat"));
				if (Ship.HasPilot()) { return false; }
				Go(EStep::Off);
			}
			break;
		case EStep::Off:
		{
			Watch(false);
			Say(TEXT("walking off"), 2.);
			const FVector Feet = Walker.GetActorLocation() - Pad.Up * (HalfM * 100.);
			const double OverM = (Feet - Pad.CentreCm).Dot(Pad.Up) * .01;
			Along(-1.);
			const bool bAway = InShip.X < Ship.RampFootM().X - 9.;
			if (InShip.X < Ship.RampFootM().X - 1.5) { State.WorstFloorM = FMath::Max(State.WorstFloorM, FMath::Abs(OverM)); }
			if (bAway || T > 45.)
			{
				Walk = {};
				S.Check(bAway && !Walker.IsAboard() && !Walker.IsDown() && State.WorstFloorM < .2,
					FString::Printf(TEXT("walked down the ramp and %.1f m away from the ship; feet never more than %.2f m from the deck"), Ship.RampFootM().X - InShip.X, State.WorstFloorM));
				Walker.FaceAlong(Ship.GetActorForwardVector());
				if (!bAway) { return false; }
				Go(EStep::Return);
			}
			break;
		}
		case EStep::Away:
			Watch(true);
			Say(TEXT("away again"), 2.);
			Fly.Up = 1.;
			if (HighM > 20.) { Picture(TEXT("5_away")); }
			if (HighM > 45. || T > 40.)
			{
				S.Check(HighM > 45., FString::Printf(TEXT("and took off again, %.0f m up"), HighM));
				Go(EStep::Done);
			}
			break;
		case EStep::Done:
			if (T > 2.) { return false; }
			break;
		}
		if (State.Step == EStep::Return && T > 1.5) { Picture(TEXT("6_from_the_deck")); }
		Walker.Script = Walk;
		Ship.Script = Fly;
		return true;
	}
}
