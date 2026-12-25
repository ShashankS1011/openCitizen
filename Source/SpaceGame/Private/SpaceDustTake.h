#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

/** AutoQA stage 911 with -DustTour (and -QAStageMeasure=72): the Wyvern comes down and goes up again, first on her pad and then on the grass behind it, seen by
 *  somebody standing beside. Five pictures of each: on the way down at 5 m and 1.5 m, at the touch, a second later, and leaving. */
struct FSpaceDustTake
{
	static bool Wanted() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("DustTour")); return b; }
	static constexpr int32 Each = 5, Views = 2*Each;
	int32 Stills = 0;

	void Start(const ASpaceShip& Ship)
	{
		*this = FSpaceDustTake();
		Pad = FTransform(Ship.GetActorQuat(), Ship.GetActorLocation()-Ship.GetActorUpVector()*Ship.StandM()*100.);
	}

	void Step(ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
	{
		const int32 Now = Time > Duration*.5 ? 1 : 0;
		const FVector Up = Pad.GetUnitAxis(EAxis::Z);
		if (Now != Place)
		{
			Place = Now;
			Stills = Now*Each;
			TouchS = -1.;
			Spot = Now ? OnGround(Ship, Pad.TransformPositionNoScale(FVector(-9000., 2500., 0.))) : Pad.GetLocation();
			Ship.PlaceInFlight(Ship.Body(), Spot+Up*(1200.+Ship.StandM()*100.), Pad.GetUnitAxis(EAxis::X), Up);
			Ship.SnapParts(1., 0.);
			Ship.SetEnginesOnline(true);
		}
		// (On the pad from ahead: at the side stand the blast walls.)
		const FVector Beside = Spot+Pad.TransformVectorNoScale(Now ? FVector(1500., -2300., 0.) : FVector(2900., -1000., 0.));
		const FVector Eye = (Now ? OnGround(Ship, Beside) : Beside)+Up*175., Look = Spot+Up*230.;
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Up).Rotator());
		Camera.GetCameraComponent()->SetFieldOfView(62.f);
		const double HighM = (Ship.GetActorLocation()-Spot | Up)*.01-Ship.StandM();
		if (Ship.IsLanded() && TouchS < 0.) { TouchS = Time; }
		const bool bLeaves = TouchS >= 0. && Time > TouchS+4.;
		ASpaceShip::FCommands Fly;
		Fly.Up = Time <= 0. ? 0. : bLeaves ? .7 : TouchS >= 0. ? 0. : HighM > 2. ? -.4 : -.2;
		Ship.Script = Fly;
		const bool bDue[Each] = {HighM < 5., HighM < 1.5, TouchS >= 0., TouchS >= 0. && Time > TouchS+1., bLeaves && HighM > 2.};
		if (const int32 Next = Stills-Now*Each; Time > 0. && Next < Each && bDue[Next])
		{
			static const TCHAR* const Names[] = {TEXT("at_5m"), TEXT("at_1m5"), TEXT("touch"), TEXT("second_after"), TEXT("leaving")};
			UE_LOG(LogTemp, Display, TEXT("[dust tour] %s, %s: %.2f m above the ground, %.1f m/s"), Now ? TEXT("grass") : TEXT("pad"), Names[Next], HighM, Ship.SpeedMps());
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_911_%02d_%s_%s.png"), 40+Stills, Now ? TEXT("grass") : TEXT("pad"), Names[Next]), false, false);
			++Stills;
		}
	}

private:
	static FVector OnGround(const ASpaceShip& Ship, const FVector& AtCm)
	{
		const APlanetActor* World = Ship.Body();
		if (!World) { return AtCm; }
		const planet::Vec3d Way = planet::normalized(World->ToPlanetM(AtCm));
		return World->FromPlanetM(Way*(World->Terrain().radiusM()+World->Terrain().sampleAt(Way).heightM));
	}

	FTransform Pad;            // the middle of it, on its surface
	FVector Spot = FVector::ZeroVector;
	double TouchS = -1.;
	int32 Place = INDEX_NONE;
};
