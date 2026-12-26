#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceHoldTake.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

/** AutoQA 905: somebody sits in the Shrike and in the Kestrel. First what the player sees, through the player's own camera; then the lap, the hands
	and the whole seat from outside; then the same by night. The joints of the seated body are written down for each ship. */
struct FSpaceNestTake
{
	struct FShot { const TCHAR* Name; double SunDeg; FVector FromM, AtM; float Lens; };      // (both points from the pilot's eye; no lens: the player's camera)
	static constexpr int32 Each = 7, Count = Each * 2;

	static const TCHAR* Ship(const int32 Index) { return Index < Each ? TEXT("shrike_v7") : TEXT("kestrel_v7"); }

	static const FShot& Shot(const int32 Index)
	{
		static const FShot Shots[Each] = {
			{TEXT("eyes_noon"), 55., FVector::ZeroVector, FVector::ZeroVector, 0.f}, {TEXT("lap_noon"), 55., FVector(0., 0., .02), FVector(.42, 0., -.80), 80.f},
			{TEXT("throttle"), 55., FVector(.46, -.02, -.20), FVector(.22, -.43, -.60), 46.f}, {TEXT("stick"), 55., FVector(.46, .02, -.20), FVector(.27, .43, -.58), 46.f},
			{TEXT("whole"), 55., FVector(.78, -.50, .42), FVector(-.05, .10, -.48), 72.f},
			{TEXT("eyes_night"), -30., FVector::ZeroVector, FVector::ZeroVector, 0.f}, {TEXT("lap_night"), -30., FVector(0., 0., .02), FVector(.42, 0., -.80), 80.f}};
		return Shots[FMath::Clamp(Index % Each, 0, Each - 1)];
	}

	void Start() { Stills = 0; Made = Reports = -1; Said.Reset(); }

	/** Returns how high the sun has to stand, in degrees. `Seat` sets the pilot down again after the ship was changed. */
	double Step(ASpaceShip& Craft, ASpaceCharacter& Pilot, ACameraActor& Camera, APlayerController* Player, const FString& ShotDir, const double Time, const double Duration,
		const TFunctionRef<void()> Seat)
	{
		const double Span = Duration / Count;
		const int32 Now = Time <= 0. || Stills >= Count ? 0 : FMath::Clamp(static_cast<int32>(Time / Span), 0, Count - 1);
		if (Now / Each != Made && Stills < Count)
		{
			Made = Now / Each;
			Craft.SetClass(Ship(Now));
			Seat();
		}
		const FShot& Want = Shot(Now);
		const FVector EyeM = Craft.Class().EyeM;
		const FVector From = Craft.FromShipM(EyeM + Want.FromM), At = Craft.FromShipM(EyeM + Want.AtM);
		if (Want.Lens > 0.f)
		{
			Camera.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(At - From, Craft.GetActorUpVector()).Rotator());
			Camera.GetCameraComponent()->SetFieldOfView(Want.Lens);
		}
		AActor* Through = Want.Lens > 0.f ? static_cast<AActor*>(&Camera) : &Craft;
		if (Player && Player->GetViewTarget() != Through) { Player->SetViewTarget(Through); }
		if (Time > 0. && Stills < Count && Time >= (Stills + .85) * Span)
		{
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("look_905_%02d_%s_%s.png"), Stills, Ship(Stills), Shot(Stills).Name), false, false);
			if (Reports < Stills / Each)
			{
				Reports = Stills / Each;
				FSpaceHoldTake::ReportCockpit(Craft, Pilot, ShotDir, 9050 + Reports, Said);
			}
			++Stills;
		}
		return Want.SunDeg;
	}

	bool Finish(FString& Note) const
	{
		Note = FString::Printf(TEXT("%d of %d pictures;%s"), Stills, Count, *Said);
		return Stills == Count;
	}

private:
	int32 Stills = 0, Made = -1, Reports = -1;
	FString Said;
};
