#include "SpaceDogfightTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "SpaceBattle.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "UnrealClient.h"

void FSpaceDogfightTake::Begin(const int32 Id, ASpaceGameMode& Game, ASpaceShip& Ship)
{
	*this = FSpaceDogfightTake();
	ASpaceBattle* Battle = Ship.Fight();
	if (!Battle) { return; }
	for (ASpaceRaider* Each : Battle->Craft()) { Each->BreakOff(); Each->SetActorLocation(Each->GetActorLocation() + Ship.GetActorUpVector()*2.e7); }
	const FVector Nose = Ship.GetActorForwardVector(), Up = Ship.GetActorUpVector();
	const TArray<ASpaceRaider*> Before = Battle->Craft();
	Battle->SpawnRaiders(Ship.GetActorLocation() + Nose*(IsWing(Id) ? 260000. : 90000.) + Up*20000., IsWing(Id) ? 4 : 1, 0);
	int32 Index = 0;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Before.Contains(Each)) { continue; }
		Each->SetGrade(IsWing(Id) ? 1 + Index % 2 : 3);
		if (!IsWing(Id))
		{
			// Ahead and going the same way: she begins on their tail.
			Each->SetActorLocationAndRotation(Ship.GetActorLocation() + Nose*70000. + Up*2500., Ship.GetActorQuat());
			Each->SetVelocity(Ship.Velocity() + Nose*24000.);
		}
		++Index;
	}
	CameraUp = Up;
	CameraBack = -Nose;
	(void)Game;
}

void FSpaceDogfightTake::Step(const int32 Id, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Dt, const double Duration)
{
	ASpaceBattle* Battle = Ship.Fight();
	ASpaceRaider* Mark = Battle ? Battle->Nearest(Ship.GetActorLocation()) : nullptr;
	ASpaceShip::FCommands Fly;
	if (Mark)
	{
		// Flown as a decent player would: nose to where the shot has to go, speed by the range.
		const FVector Aim = Ship.LeadOn(*Mark);
		const FVector Local = Ship.GetActorQuat().UnrotateVector((Aim - Ship.GetActorLocation()).GetSafeNormal());
		Fly.YawRad = FMath::Clamp(FMath::Atan2(Local.Y, Local.X), -.9, .9)*4.*Dt;
		Fly.PitchRad = FMath::Clamp(FMath::Atan2(Local.Z, FMath::Max(Local.X, .05)), -.9, .9)*4.*Dt;
		const double Far = FVector::Dist(Mark->GetActorLocation(), Ship.GetActorLocation());
		Fly.Forward = Far > 80000. ? 1. : Far < 25000. ? -.2 : .5;
		Fly.bBurn = Far > 110000.;
		Fly.bNextHostile = IsWing(Id) && !Ship.LockedRaider();
		if (Time > 0.)
		{
			Watched += Dt;
			OnTarget += Local.X > .9985 && Far < 160000. ? Dt : 0.;
		}
	}
	Ship.Script = Fly;
	if (Mark && !IsWing(Id))
	{
		// From behind and to one side of the fighter, the horizon the camera's own: the ship rolls, the picture does not.
		const FVector Way = Mark->Velocity().GetSafeNormal(UE_SMALL_NUMBER, Mark->GetActorForwardVector());
		CameraBack = FMath::VInterpTo(CameraBack, -Way, Dt, 2.2).GetSafeNormal(UE_SMALL_NUMBER, -Way);
		const FVector Side = FVector::CrossProduct(CameraUp, -CameraBack).GetSafeNormal(UE_SMALL_NUMBER, Mark->GetActorRightVector());
		const FVector Eye = Mark->GetActorLocation() + CameraBack*3300. + Side*1500. + CameraUp*900.;
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Mark->GetActorLocation() - Eye, CameraUp).Rotator());
		Camera.GetCameraComponent()->SetFieldOfView(62.f);
	}
	if (Time <= 0. || !Battle) { return; }
	if (Csv.IsEmpty()) { Csv = TEXT("time,who,doing,range_m,speed_mps,off_nose_deg,roll_deg_s,up_x,up_y,up_z,fwd_x,fwd_y,fwd_z,x_m,y_m,z_m\n"); }
	// (The longer of the last two steps of the world: a frame spent writing a picture is made up in the one after.)
	const double Step = Ship.GetWorld()->GetDeltaSeconds(), Turned = FMath::Max(Step, LastStep);
	LastStep = Step;
	int32 Pressing = 0;
	for (const ASpaceRaider* Each : Battle->Raiders())
	{
		const FString Doing = Each->FlightCue() && *Each->FlightCue() ? Each->FlightCue() : TEXT("on the attack");
		const FVector To = Each->GetActorLocation() - Ship.GetActorLocation(), Fwd = Each->GetActorForwardVector(), Up = Each->GetActorUpVector();
		double Roll = 0.;
		if (const FQuat* Before = Was.Find(Each->GetUniqueID()))
		{
			const FVector Old = Before->GetUpVector();
			Roll = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Fwd, FVector::CrossProduct(Old, Up)), FVector::DotProduct(Old, Up)))/FMath::Max(Turned, .004);
			PeakRoll = FMath::Max(PeakRoll, FMath::Abs(Roll));
		}
		Was.Add(Each->GetUniqueID(), Each->GetActorQuat());
		Spent.FindOrAdd(Doing) += Dt;
		Pressing += !Each->HangingBack() && To.Size() < 180000.;
		Lowest = FMath::Min(Lowest, Each->GroundClearanceM());
		const FVector Rel = To*.01;
		Csv += FString::Printf(TEXT("%.3f,%u,%s,%.0f,%.0f,%.1f,%.0f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f,%.1f,%.1f\n"), Time, Each->GetUniqueID(), *Doing, To.Size()*.01, Each->Velocity().Size()*.01,
			FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Ship.GetActorForwardVector(), To.GetSafeNormal()), -1., 1.))), Roll,
			Up.X, Up.Y, Up.Z, Fwd.X, Fwd.Y, Fwd.Z, Rel.X, Rel.Y, Rel.Z);
	}
	MostPressing = FMath::Max(MostPressing, Pressing);
	if (Time > (Stills + .5)*Duration/16.)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("dogfight_%d_%02d.png"), Id, Stills++), IsWing(Id), false);
	}
}

bool FSpaceDogfightTake::Finish(const int32 Id, ASpaceShip& Ship, const FString& ShotDir, FString& Note)
{
	Ship.Script = ASpaceShip::FCommands();
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("dogfight_%d.csv"), Id)));
	FString Did;
	int32 Moves = 0;
	for (const TPair<FString, double>& Each : Spent)
	{
		Did += FString::Printf(TEXT(" %s %.1f s;"), *Each.Key.ToLower(), Each.Value);
		Moves += Each.Key != TEXT("on the attack") && Each.Key != TEXT("HANGING BACK");
	}
	Note += FString::Printf(TEXT(" shot on them %.0f%% of %.0f s, peak roll %.0f deg/s, lowest %.0f m, most pressing at once %d, hull %.0f%%;%s"),
		100.*OnTarget/FMath::Max(Watched, .01), Watched, PeakRoll, Lowest, MostPressing, Ship.HullLevel()*100., *Did);
	return Watched > 1. && (IsWing(Id) ? MostPressing <= 3 && Spent.Contains(TEXT("HANGING BACK")) : Moves >= 2);
}
