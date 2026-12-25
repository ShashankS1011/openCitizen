#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceDustTake.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

/** AutoQA 911: the pilot's own view at noon, at dusk and at night, then one main nozzle cold, idling on the pad and at full power by day and at night.
 *  -FlameTour: instead the engines of the Wyvern, the Shrike and the Kestrel at full power from behind and from the side, by day and then by night (with -QAStageMeasure=108).
 *  -SeatBeforeShip: the same seat 90 km up, a pale ship across the window in full sun, far and then near (what the eye does with it).
 *  -SeatAtStation: instead the same seat in front of Highport under the game's own sun, then her chase camera there. */
struct FSpaceDashTake
{
	struct FShot { const TCHAR* Name; double SunDeg; bool bSeat, bEngines, bAloft; };
	static constexpr int32 Count = 7;

	static const FShot& Shot(const int32 Index)
	{
		static const FShot Shots[Count] = {
			{TEXT("seat_noon"), 55., true, true, false}, {TEXT("seat_dusk"), 1.5, true, true, false}, {TEXT("seat_night"), -30., true, true, false},
			{TEXT("nozzle_cold"), 55., false, false, false}, {TEXT("nozzle_idle"), 55., false, true, false}, {TEXT("nozzle_full"), 55., false, true, true}, {TEXT("nozzle_full_night"), -30., false, true, true}};
		return Shots[FMath::Clamp(Index, 0, Count-1)];
	}

	static bool AtStation() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("SeatAtStation")); return b; }

	static bool BeforeShip() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("SeatBeforeShip")); return b; }

	static bool Tour() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("FlameTour")); return b; }
	static constexpr int32 Views = 12;

	double StepTour(ASpaceShip& Ship, ACameraActor& Camera, APlayerController* Player, const FString& ShotDir, const double Time, const double Duration)
	{
		static const TCHAR* const Makes[] = {TEXT("wyvern_v7"), TEXT("shrike_v7"), TEXT("kestrel_v7")};
		const double Each = Duration/Views;
		const int32 Now = Time <= 0. || Stills >= Views ? 0 : FMath::Clamp(static_cast<int32>(Time/Each), 0, Views-1), Want = Now/2%3;
		const bool bNight = Now >= Views/2, bSide = Now%2 != 0;
		if (Want != Make) { Make = Want; Swap(Ship, Makes[Make]); }
		Ship.SetEnginesOnline(true);
		ASpaceShip::FCommands Hands;
		Hands.Forward = 1.;
		Hands.bBurn = true;
		Ship.Script = Hands;
		Ship.SetActorLocationAndRotation(Berth.GetLocation()+Berth.GetUnitAxis(EAxis::Z)*30000., Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
		// Framed by the ship's own size, on the middle of her nozzles.
		FVector Mid = FVector::ZeroVector;
		const auto& Mouths = Ship.Class().NozzlesM;
		for (const FVector4& Mouth : Mouths) { Mid += FVector(Mouth.X, Mouth.Y, Mouth.Z)/Mouths.Num(); }
		const FVector Half = Ship.Class().HullHalfM;
		const FVector EyeM = Mid+(bSide ? FVector(-.4*Half.X, -(Half.Y+.9*Half.X), .12*Half.X) : FVector(-1.7*Half.X, -.6*Half.X, .45*Half.X));
		const FVector Eye = Ship.FromShipM(EyeM), Look = Ship.FromShipM(Mid-FVector(bSide ? .35*Half.X : 0., 0., 0.));
		// (Hung on her: she flies on for a frame after this, eighteen metres at full power, and the fighters were out of the picture.)
		if (Camera.GetAttachParentActor() != &Ship) { Camera.AttachToActor(&Ship, FAttachmentTransformRules::KeepWorldTransform); Hung = &Camera; }
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Ship.GetActorUpVector()).Rotator());
		Camera.GetCameraComponent()->SetFieldOfView(50.f);
		if (Player && Player->GetViewTarget() != &Camera) { Player->SetViewTarget(&Camera); }
		if (Time > 0. && Stills < Views && Time >= (Stills+.88)*Each)
		{
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_911_%02d_%s_%s_%s.png"), 20+Stills, Makes[Stills/2%3], Stills%2 ? TEXT("side") : TEXT("behind"), Stills >= Views/2 ? TEXT("night") : TEXT("day")), false, false);
			++Stills;
		}
		return bNight ? -30. : 55.;
	}

	/** Another hull under the pilot, who goes along to its seat (they are only sat down once, on boarding). */
	static void Swap(ASpaceShip& Ship, const TCHAR* Id)
	{
		const FVector Was = Ship.Class().SeatM;
		Ship.SetClass(Id);
		TArray<AActor*> Aboard;
		Ship.GetAttachedActors(Aboard);
		for (AActor* Each : Aboard)
		{
			if (Each->IsA<ASpaceCharacter>()) { Each->SetActorRelativeLocation(Each->GetRootComponent()->GetRelativeLocation()+(Ship.Class().SeatM-Was)*100.); }
		}
	}

	/** The pilot sits already. */
	void Start(const ASpaceShip& Ship)
	{
		Stills = Make = 0;
		Berth = Ship.GetActorTransform();
		Dust.Start(Ship);
	}

	/** Returns how high the sun has to stand, in degrees. */
	double Step(ASpaceShip& Ship, ACameraActor& Camera, APlayerController* Player, const FString& ShotDir, const double Time, const double Duration)
	{
		if (FSpaceDustTake::Wanted())
		{
			Dust.Step(Ship, Camera, ShotDir, Time, Duration);
			if (Player && Player->GetViewTarget() != &Camera) { Player->SetViewTarget(&Camera); }
			return 40.;
		}
		if (BeforeShip())
		{
			// (The sun behind the pilot's shoulder and high: the side one looks at is the bright one.)
			const int32 Near = Time > Duration*.5 ? 1 : 0;
			const FVector Up = Berth.GetUnitAxis(EAxis::Z), Ahead = Berth.GetUnitAxis(EAxis::X), At = Berth.GetLocation()+Up*9.e6;
			if (!Pale.IsValid())
			{
				Pale = Ship.GetWorld()->SpawnActor<ASpaceShip>();
				if (!Pale.IsValid()) { return 135.; }
				Pale->bShell = true;
				Pale->SetClass(TEXT("halcyon_v7"));
				Pale->SetActorTickEnabled(false);
			}
			Ship.Script = ASpaceShip::FCommands();
			Ship.SetEnginesOnline(true);
			Ship.SetActorLocationAndRotation(At, Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
			Pale->SetActorLocationAndRotation(At+Ahead*Pale->Class().HullHalfM.X*(Near ? 190. : 480.)+Up*150., FQuat(Up, 1.2)*Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
			Ship.SetThirdPersonCamera(false);
			if (Player && Player->GetViewTarget() != &Ship) { Player->SetViewTarget(&Ship); }
			if (Time > 0. && Stills < 2 && Time >= (Stills+.88)*.5*Duration)
			{
				IFileManager::Get().MakeDirectory(*ShotDir, true);
				FScreenshotRequest::RequestScreenshot(ShotDir/(Stills ? TEXT("look_911_33_pale_ship_near.png") : TEXT("look_911_32_pale_ship.png")), false, false);
				++Stills;
			}
			return 135.;
		}
		if (Tour()) { return StepTour(Ship, Camera, Player, ShotDir, Time, Duration); }
		if (AtStation())
		{
			const bool bOut = Time > Duration*.5;
			Ship.Script = ASpaceShip::FCommands();
			Ship.SetEnginesOnline(true);
			Ship.SetActorLocationAndRotation(Berth.GetLocation(), Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
			Ship.SetThirdPersonCamera(bOut);
			if (Player && Player->GetViewTarget() != &Ship) { Player->SetViewTarget(&Ship); }
			if (Time > 0. && Stills < 2 && Time >= (Stills+.85)*.5*Duration)
			{
				IFileManager::Get().MakeDirectory(*ShotDir, true);
				FScreenshotRequest::RequestScreenshot(ShotDir/(Stills ? TEXT("look_911_08_station_outside.png") : TEXT("look_911_07_station_seat.png")), false, false);
				++Stills;
			}
			return 0.;
		}
		const double Each = Duration/Count;
		const int32 Now = Time <= 0. || Stills >= Count ? 0 : FMath::Clamp(static_cast<int32>(Time/Each), 0, Count-1);
		const FShot& Want = Shot(Now);
		Ship.SetEnginesOnline(Want.bEngines);
		ASpaceShip::FCommands Hands;
		Hands.Forward = Want.bAloft ? 1. : 0.;
		Hands.bBurn = Want.bAloft;
		Ship.Script = Hands;
		// (At full power she is held where the lens is: only the engine is looked at.)
		if (Want.bAloft) { Ship.SetActorLocationAndRotation(Berth.GetLocation()+Berth.GetUnitAxis(EAxis::Z)*30000., Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics); }
		else if (bAloft) { Ship.SetActorLocationAndRotation(Berth.GetLocation(), Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics); }
		bAloft = Want.bAloft;
		const FVector Eye = Ship.FromShipM(FVector(-14.6, -5.5, 1.75)), Look = Ship.FromShipM(FVector(-8.6, -4.0, 1.35));
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Ship.GetActorUpVector()).Rotator());
		Camera.GetCameraComponent()->SetFieldOfView(34.f);
		AActor* From = Want.bSeat ? static_cast<AActor*>(&Ship) : &Camera;
		if (Player && Player->GetViewTarget() != From) { Player->SetViewTarget(From); }
		if (Time > 0. && Stills < Count && Time >= (Stills+.85)*Each)
		{
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_911_%02d_%s.png"), Stills, Shot(Stills).Name), false, false);
			++Stills;
		}
		return Want.SunDeg;
	}

	bool Finish(ASpaceShip& Ship, FString& Note)
	{
		Ship.Script = ASpaceShip::FCommands();
		Ship.SetEnginesOnline(true);
		if (Make > 0) { Swap(Ship, TEXT("wyvern_v7")); }
		if (AActor* Eye = Hung.Get()) { Eye->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); }
		if (Pale.IsValid()) { Pale->Destroy(); }
		Make = 0;
		Ship.SetActorLocationAndRotation(Berth.GetLocation(), Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
		if (FSpaceDustTake::Wanted()) { Stills = Dust.Stills; }
		const int32 Asked = FSpaceDustTake::Wanted() ? FSpaceDustTake::Views : Tour() ? Views : AtStation() || BeforeShip() ? 2 : Count;
		Ship.SetThirdPersonCamera(false);
		Note = FString::Printf(TEXT("%d of %d pictures"), Stills, Asked);
		return Stills == Asked;
	}

private:
	FTransform Berth;
	FSpaceDustTake Dust;
	int32 Stills = 0, Make = 0;
	TWeakObjectPtr<ACameraActor> Hung;
	TWeakObjectPtr<ASpaceShip> Pale;
	bool bAloft = false;
};
