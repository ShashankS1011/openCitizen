#include "SpaceWyvernTake.h"

#include "Camera/CameraComponent.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "SpaceCharacter.h"
#include "SpaceReviewCamera.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

namespace
{
	constexpr double HoldX = -2.6, SeatX = 5.45, WalkFor = 24.; // where the aisle ends, metres; seconds allowed for it
	constexpr double StillEach = 2.;
}

void FSpaceWyvernTake::Start(const int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker)
{
	*this = FSpaceWyvernTake();
	Csv = Id != 913 ? TEXT("time,x,y,z\n") : TEXT("time,speed_mps,brake\n");
	if (Id != 913)
	{
		Ship.SnapParts(1., 1.);
		Walker.FaceAlong(Ship.GetActorForwardVector());
	}
	else { Ship.SnapParts(0., 0.); }
}

void FSpaceWyvernTake::Step(const int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
	const double Time, const double Dt, const double Duration)
{
	// Eye and target in the ship's own metres: X forward, Y starboard, Z above the deck.
	FVector EyeM, AtM;
	float Fov = 62.f;
	double Due = (Stills+.75)*StillEach;
	if (Id != 913)
	{
		const FVector Feet = Ship.ToShipM(Walker.GetActorLocation());
		bThere |= Feet.X > (Id == 901 ? HoldX : SeatX);
		ASpaceCharacter::FCommands Walk;
		Walk.bWalk = true;
		if (Time > 2. && !bThere && Time < WalkFor)
		{
			Walk.Forward = 1.;
			Walk.Right = FMath::Clamp(-1.4*Feet.Y, -.5, .5);
			if (Feet.X > Furthest+.05) { Furthest = Feet.X; Since = Time; }
			else if (Time-Since > Stuck) { Stuck = Time-Since; StuckAt = Feet.X; }
		}
		else if (Time <= 2.) { Furthest = Feet.X; Since = Time; }
		Walker.Script = Walk;
		if (Time > 0.) { Csv += FString::Printf(TEXT("%.3f,%.3f,%.3f,%.3f\n"), Time, Feet.X, Feet.Y, Feet.Z); }
		// The last pictures are of the rooms with the plant off: no lamp may stay lit.
		static const bool bPlantOff = FParse::Param(FCommandLine::Get(), TEXT("FilmPlantOff"));
		if (Id == 912 && bPlantOff && !bDark && Time > Duration-6.) { bDark = true; Ship.SetPowerPlantOnline(false); }
		if (bDark) { EyeM = Time > Duration-3. ? FVector(-4.4, -.5, 1.75) : FVector(4.2, -.5, 1.72); AtM = Time > Duration-3. ? FVector(4., .1, 1.1) : FVector(-2., .2, 1.1); Fov = 82.f; }
		else if (Id == 901 && Time >= RoomsAt)
		{
			// The same places as in the previews of the hold; the one who came aboard stands in them for the scale.
			static const FVector From[] = {{-4.55, .35, 1.65}, {-2.95, .75, 1.6}, {-1.35, -.1, 1.65}, {-6.55, -.15, 1.65}, {-4.35, .52, 1.634}, {-.1, 0., 1.65}, {7.3, 0., 1.75}, {1.3, .7, 1.6}, {1.9, -.55, 1.6}}, To[] = {{-1.6, -.25, 1.15}, {-3.35, -1.2, 1.}, {-5., .05, 1.15}, {-2.5, .05, 1.25}, {-4.04, -.945, 1.634}, {3., 0., 1.25}, {4.9, 0., 1.25}, {1.3, -1.3, 1.05}, {2.7, 1.4, 1.1}};
			static const float Wide[] = {87.f, 84.f, 87.f, 87.f, 62.f, 87.f, 84.f, 87.f, 87.f}; // (The fifth: the rack's screen from a metre and a half.)
			const int32 Now = FMath::FloorToInt32((Time-RoomsAt)/RoomEach);
			EyeM = From[Now%Rooms]; AtM = To[Now%Rooms]; Fov = Wide[Now%Rooms];
			Due = RoomsAt+(FMath::Max(Stills-FMath::FloorToInt32(RoomsAt/StillEach), 0)+.85)*RoomEach;
		}
		else if (Id == 912 && bThere && Time > WalkFor-6.)
		{
			// Nine pictures of a back in a doorway told nothing: from the cockpit door aft through the cabin, from the hold's door aft, and from the ramp head forward.
			static const FVector From[] = {{4.2, -.35, 1.68}, {-1.35, -.1, 1.65}, {-6.55, -.15, 1.65}}, To[] = {{-1.5, .1, 1.15}, {-5., .05, 1.15}, {-2.5, .05, 1.25}};
			const int32 Now = FMath::Clamp(FMath::FloorToInt32((Time-(WalkFor-6.))/(Duration-(WalkFor-6.))*3.), 0, 2);
			EyeM = From[Now]; AtM = To[Now]; Fov = 87.f;
		}
		else if (Feet.X < -8.6) { EyeM = FVector(-16.4, 2.6, 1.3); AtM = FVector(-6.8, 0., .7); Fov = 56.f; }
		else { EyeM = FVector(FMath::Max(Feet.X-2.3, -10.2), .18, FMath::Max(1.72, Feet.Z+.72)); AtM = FVector(Feet.X+1.5, 0., Feet.Z+.05); Fov = 80.f; }
	}
	else
	{
		// Burners from behind, brakes from above, a roll from the side, then the seat with the brakes on again.
		const double Part = Time/Duration;
		ASpaceShip::FCommands Fly;
		Fly.Forward = Part < .36 || (Part > .54 && Part < .82) ? 1. : 0.;
		Fly.bBurn = Part > .12 && Part < .36;
		Fly.bBrake = (Part >= .36 && Part <= .54) || Part >= .86;
		Fly.RollRad = Part > .60 && Part < .72 ? .55*Dt : 0.;
		Ship.Script = Fly;
		Fastest = FMath::Max(Fastest, Ship.SpeedMps());
		if (Time > 0.) { Csv += FString::Printf(TEXT("%.3f,%.1f,%d\n"), Time, Ship.SpeedMps(), Fly.bBrake); }
		Ship.SetThirdPersonCamera(Part < .74);
		if (Part < .20) { EyeM = FVector(-22., -7., 3.6); AtM = FVector(-3., 0., 1.4); Fov = 48.f; }
		else if (Part < .36) { EyeM = FVector(-16.5, 4.6, 2.2); AtM = FVector(-9., 1., 1.5); Fov = 56.f; }
		else if (Part < .56) { EyeM = FVector(-13.5, -8.5, 7.); AtM = FVector(-2.2, 0., 1.6); Fov = 52.f; }
		else if (Part < .74) { EyeM = FVector(6., -22., 5.); AtM = FVector(0., 0., 1.2); Fov = 50.f; }
		else { EyeM = Ship.Class().EyeM; AtM = EyeM+FVector(3., 0., Part < .87 ? -.12 : -.72); Fov = 82.f; }
	}
	SpaceReviewCamera::Track(Camera, Ship, [EyeM, AtM, Fov](ACameraActor& Lens, ASpaceShip& Hull)
	{
		const FVector Eye = Hull.FromShipM(EyeM), At = Hull.FromShipM(AtM);
		Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(At-Eye, Hull.GetActorUpVector()).Rotator());
		Lens.GetCameraComponent()->SetFieldOfView(Fov);
	});
	if (Time > 0. && Time >= Due)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("wyvern_%d_%02d.png"), Id, Stills++), false, false);
	}
}

bool FSpaceWyvernTake::Finish(const int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, const FString& ShotDir, FString& Note)
{
	Ship.SetPowerPlantOnline(true);
	Ship.SetThirdPersonCamera(false);
	Ship.Script = ASpaceShip::FCommands();
	Walker.Script = ASpaceCharacter::FCommands();
	FFileHelper::SaveStringToFile(Csv, *(ShotDir/FString::Printf(TEXT("wyvern_%d.csv"), Id)));
	if (Id != 913)
	{
		Note += FString::Printf(TEXT(" came to %.2f m along the ship (asked for %.2f), longest stop %.1f s at %.2f m"), Furthest, Id == 901 ? HoldX : SeatX, Stuck, StuckAt);
		return bThere && Stuck < 1.5;
	}
	Note += FString::Printf(TEXT(" fastest %.0f m/s, %d pictures"), Fastest, Stills);
	return Fastest > 60. && Stills > 8;
}
