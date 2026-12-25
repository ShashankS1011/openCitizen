#include "SpaceCrewTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "SpaceAnimInstance.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

void FSpaceCrewTake::SignOn(ASpaceGameMode& Game)
{
	FSpaceEconomy& Books = Game.Books();
	while (Books.Crew().Num() > 0) { Books.Dismiss(FString(Books.Crew()[0].Name)); }
	struct FHand { const TCHAR* Name; FSpaceCrew::ERole Role; const TCHAR* Model; };
	const FHand Hands[] = {
		{TEXT("Juno Seth"), FSpaceCrew::ERole::Navigator, TEXT("traveller")},
		{TEXT("Pell Okafor"), FSpaceCrew::ERole::Engineer, TEXT("worker")},
		{TEXT("Odile Marsh"), FSpaceCrew::ERole::Quartermaster, TEXT("worker")},
	};
	for (const FHand& Each : Hands)
	{
		FSpaceCrew Hand;
		Hand.Name = Each.Name;
		Hand.Role = Each.Role;
		Hand.Skill = 2;
		Hand.Wage = 40;
		Hand.Model = Each.Model;
		Books.SignOn(Hand);
	}
}

void FSpaceCrewTake::Still(const int32 Id, const FString& ShotDir, const double Time, const double Every)
{
	if (Time < (Stills+.5)*Every) { return; }
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("crew_%d_%02d.png"), Id, Stills++), false, false);
}

void FSpaceCrewTake::StepClip(const int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	if (IsFall(Id)) { StepFall(Id, Who, Camera, ShotDir, Time, Duration); return; }
	if (IsFace(Id)) { StepFace(Id, Who, Camera, ShotDir, Time, Duration); return; }
	if (IsHabit(Id))
	{
		// (738 and 739 only watch: whatever they do at a bench or behind a counter, they do of themselves.)
		if (Id < 738) { Who.HoldForTake(Id == 736); }
		const USkeletalMeshComponent* Body = Who.BodyMesh();
		if (Body && Time > 0.)
		{
			const FVector Floor = Who.FloorPoint(), Above = Who.GetActorUpVector();
			const auto Height = [&](const TCHAR* Bone) { return FVector::DotProduct(Body->GetSocketLocation(Bone) - Floor, Above); };
			const double Left = Height(TEXT("ball_l")), Right = Height(TEXT("ball_r"));
			if (Csv.IsEmpty()) { Csv = TEXT("time,ball_l,ball_r,foot_l,foot_r,calf_l,calf_r,pelvis,head,hand_l,hand_r,slot\n"); }
			Csv += FString::Printf(TEXT("%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%s\n"), Time, Left, Right, Height(TEXT("foot_l")), Height(TEXT("foot_r")),
				Height(TEXT("calf_l")), Height(TEXT("calf_r")), Height(TEXT("pelvis")), Height(TEXT("head")), Height(TEXT("hand_l")), Height(TEXT("hand_r")),
				*ASpaceSite::SlotKindMaskToFName(Who.HasActiveSmartClaim() ? Who.GetActiveSmartClaim().SlotKindMask : 0u).ToString());
			LowHand = FMath::Min(LowHand, Height(TEXT("hand_r")));
			HighHand = FMath::Max(HighHand, Height(TEXT("hand_r")));
			LowFoot = FMath::Min(LowFoot, FMath::Min(Left, Right));
			HighFoot = FMath::Max(HighFoot, FMath::Min(Left, Right));
		}
	}
	else if (USpaceAnimInstance* Pose = Who.BodyMesh() ? Cast<USpaceAnimInstance>(Who.BodyMesh()->GetAnimInstance()) : nullptr)
	{
		Pose->bYielding = Time > .7 && Time < Duration-1.8;
	}
	if (Id == 738 || Id == 739)
	{
		// Whoever is at such a place now. (Nobody was at the bench when it began, and the film followed a mechanic across the yard.)
		const uint32 Place = Id == 738 ? ESpaceSmartSlotKind::StandWorkbenchRepair : ESpaceSmartSlotKind::StandVendorCounter;
		const auto At = [Place](const ASpaceNpc* One) { return One && !One->IsDead() && !One->IsHidden() && One->IsArrivedAtSmartSlot() && (One->GetActiveSmartClaim().SlotKindMask & Place); };
		if (!At(AtWork.Get()))
		{
			AtWork = At(&Who) ? &Who : nullptr;
			for (TActorIterator<ASpaceNpc> It(Who.GetWorld()); It && !AtWork.IsValid(); ++It) { if (At(*It)) { AtWork = *It; } }
		}
		// (From wherever they and their hands can be seen: there may be a planter, or a shelf, in front of them.)
		Shot.bStays = Shot.bHands = true;
		Shot.Step(Camera, AtWork.IsValid() ? *AtWork : Who, 1./30., 250., 380., 54.f);
		Still(Id, ShotDir, Time, Duration/8.);
		return;
	}
	const FVector Up = Who.GetActorUpVector();
	const FVector Pivot = Who.GetActorLocation() - Up*6.;
	const double Turn = Time < Duration*.5 ? 42. : -70.;
	const FVector Eye = Pivot + Who.GetActorForwardVector().RotateAngleAxis(Turn, Up)*430. + Up*40.;
	Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Pivot-Eye, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(50.f);
	Still(Id, ShotDir, Time, Duration/8.);
}

#include "SpaceFallTake.inl"
#include "SpaceFaceTake.inl"

namespace { double RestAskedAt = -100., TalkAskedAt = -100.; }

bool FSpaceCrewTake::WantsTalk() { return FPlatformTime::Seconds()-TalkAskedAt < 1.5; }

bool FSpaceCrewTake::WantsRest() { return FPlatformTime::Seconds()-RestAskedAt < 1.5; }

void FSpaceCrewTake::StepAboard(const int32 Id, ASpaceGameMode& Game, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir,
	const double Time, const double Duration)
{
	// Eye and target in the ship's own metres: X forward, Y starboard, Z above the deck.
	struct FShot { FVector Eye, At; float Fov; };
	static const FShot Shots[] = {
		{FVector(4.15, -.55, 1.72), FVector(.6, .55, .95), 78.f},    // the living deck from the flight door
		{FVector(6.35, .05, 1.48), FVector(5.5, -.78, 1.02), 74.f},  // the navigator
		{FVector(1.85, -.62, 1.55), FVector(.52, .85, 1.02), 70.f},  // the bench
		{FVector(3.75, -.70, 1.62), FVector(2.45, 1.35, .62), 72.f}, // the berth
		{FVector(-.95, -.72, 1.75), FVector(-4.2, .35, .75), 80.f},  // the hold from the living deck
		{FVector(5.12, .16, 1.58), FVector(6.9, -.30, 1.02), 88.f},   // the flight deck from its door
	};
	FShot Shot = Shots[FMath::Clamp(Id-740, 0, 5)];
	if (Id == 746)
	{
		TalkAskedAt = FPlatformTime::Seconds();
		// From the middle of the ship, square to the two of them.
		TArray<const ASpaceNpc*> Two;
		for (const ASpaceNpc* Hand : Game.CompanyAboard()) { if (Hand->InStreetTalk()) { Two.Add(Hand); } }
		if (Two.Num() == 2)
		{
			const FVector A = Two[0]->ShipPoint(), B = Two[1]->ShipPoint(), Middle = .5*(A+B);
			const FVector Way = (B-A).GetSafeNormal2D(), Square = FVector::CrossProduct(Way, FVector::UpVector);
			// Wherever there is a clear view of both faces from inside: square to them if the ship is wide enough, else past a shoulder.
			double Best = -1.e9;
			FCollisionQueryParams Query(TEXT("TalkShot"), true, Two[0]);
			Query.AddIgnoredActor(Two[1]);
			for (int32 Step = 0; Step < 24; ++Step)
			{
				const double Angle = Step*UE_DOUBLE_TWO_PI/24.;
				for (const double Far : {1.2, 1.6, 2.1})
				{
					const FVector Eye = Middle + (Square*FMath::Cos(Angle) + Way*FMath::Sin(Angle))*Far + FVector(0., 0., 1.55);
					if (!Ship.IsInCabin(Ship.FromShipM(Eye))) { continue; }
					double Score = 1.5*FMath::Abs(FMath::Cos(Angle)) - .6*FMath::Abs(Far-1.6);
					for (const FVector& Face : {A + FVector(0., 0., 1.55), B + FVector(0., 0., 1.55)})
					{
						if (Ship.GetWorld()->LineTraceTestByChannel(Ship.FromShipM(Eye), Ship.FromShipM(Face), ECC_Visibility, Query)) { Score -= 3.; }
						if (FVector::Dist2D(Eye, Face) < .7) { Score -= 1.; }
					}
					if (Score > Best) { Best = Score; TalkShot[0] = Eye; }
				}
			}
			TalkShot[1] = Middle + FVector(0., 0., 1.25);
		}
		if (!TalkShot[0].IsZero()) { Shot = {TalkShot[0], TalkShot[1], 62.f}; }
	}
	if (Id == 748)
	{
		// Struck from one side, then the other, then astern, with the engines opened up between.
		Shot = Shots[0];
		static const FVector From[] = {FVector(1., 9., 1.), FVector(1., -9., 1.), FVector(-10., 0., 2.)};
		if (Struck < 3 && Time > 2. + 4.*Struck) { Ship.TakeHit(18., Ship.FromShipM(From[Struck++]), nullptr); }
		ASpaceShip::FCommands Fly;
		Fly.Forward = Time > 13.5 && Time < 15.5 ? 1. : 0.;
		Ship.Script = Fly;
	}
	if (Id == 747)
	{
		// One of them is shot down where they stand, lies there, and is patched up.
		Shot = Shots[0];
		if (!Hurt.IsValid())
		{
			double Best = 1.e9;
			for (ASpaceNpc* Hand : Game.CompanyAboard())
			{
				const double Far = FVector::Dist2D(Hand->ShipPoint(), FVector(1.4, 0., 0.));
				if (Far < Best) { Best = Far; Hurt = Hand; }
			}
		}
		if (ASpaceNpc* Who = Hurt.Get())
		{
			if (Time > 1. && !bShot) { bShot = true; Who->GoDown(nullptr); }
			if (Time > 9. && !bPatched) { bPatched = true; Who->Revive(.7); }
			const FVector There = Who->ShipPoint();
			if (!bShot) { TalkShot[1] = There; }
			// (From whichever end of the ship has the longer view of them.)
			Shot = {FVector(TalkShot[1].X + (TalkShot[1].X > 1.5 ? -2.7 : 2.7), -.35*FMath::Sign(TalkShot[1].Y), 1.75), FVector(TalkShot[1].X, TalkShot[1].Y*.8, .65), 74.f};
		}
	}
	const FVector Eye = Ship.FromShipM(Shot.Eye), At = Ship.FromShipM(Shot.At);
	Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(At-Eye, Ship.GetActorUpVector()).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(Shot.Fov);
	if (Id == 743) { RestAskedAt = FPlatformTime::Seconds(); }
	if (Time <= 0.) { return; }
	if (Csv.IsEmpty()) { Csv = TEXT("time,name,x,y,z,pelvis_x,pelvis_y,pelvis_z,head_z,walking,step,duty\n"); }
	// (A frame held up by a picture being written says nothing about how anyone moves.)
	// (Nor the one after it, in which they make up the time lost.)
	const bool bSlow = Time-LastTime > .06, bHitch = bSlow || bWasSlow;
	bWasSlow = bSlow;
	Hitches += bHitch;
	const double Step = Ship.GetWorld()->GetDeltaSeconds();
	for (const ASpaceNpc* Hand : Game.CompanyAboard())
	{
		const USkeletalMeshComponent* Body = Hand->BodyMesh();
		if (!Body) { continue; }
		const FVector AtM = Hand->ShipPoint(), Pelvis = Ship.ToShipM(Body->GetSocketLocation(TEXT("pelvis"))), Head = Ship.ToShipM(Body->GetSocketLocation(TEXT("head")));
		// (By the world's own clock, and the longer of the last two steps of it: the body is posed a step behind.)
		if (const FVector* Was = Last.Find(Hand->Name())) { Jump = FMath::Max(Jump, FVector::Dist(*Was, Pelvis)/FMath::Max3(Step, LastStep, .008)); }
		if (Hand == Hurt.Get() && Id == 747)
		{
			if (Time > 3.5 && Time < 8.8) { HighHand = FMath::Max(HighHand, Pelvis.Z); }
			if (Time > 14.5) { LowHand = FMath::Min(LowHand, Pelvis.Z); }
		}
		Last.Add(Hand->Name(), Pelvis);
		Seen.Add(Hand->Duty().Words);
		Csv += FString::Printf(TEXT("%.3f,%s,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%.4f,%s\n"), Time, *Hand->Name(), AtM.X, AtM.Y, AtM.Z, Pelvis.X, Pelvis.Y, Pelvis.Z, Head.Z,
			Hand->IsWalkingAboard(), Step, *Hand->Duty().Words.Replace(TEXT(","), TEXT(";")));
	}
	LastTime = Time;
	LastStep = Step;
	Still(Id, ShotDir, Time, Duration/8.);
}

bool FSpaceCrewTake::Finish(const int32 Id, const FString& ShotDir, FString& Note)
{
	if (IsFace(Id))
	{
		if (Lamp.IsValid()) { Lamp->DestroyComponent(); }
		Note += FString::Printf(TEXT(" %d pictures of a face at night, one suspect off in each"), Stills);
		return Stills >= 8;
	}
	if (IsFall(Id))
	{
		FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("fall_%d.csv"), Id)));
		Note += FString::Printf(TEXT(" shot down: hips end %.0f cm up, lowest joint %.1f cm, fastest joint %.0f cm/s"), HighHand, LowFoot, Jump);
		return bShot && HighHand < 60. && LowFoot > -12. && Jump < 1500.;
	}
	if (IsHabit(Id))
	{
		FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("crew_%d.csv"), Id)), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		if (Id >= 738)
		{
			Note += FString::Printf(TEXT(" right hand worked between %.1f and %.1f cm, lower foot %.1f to %.1f cm off the floor"), LowHand, HighHand, LowFoot, HighFoot);
			return Stills > 0 && HighHand - LowHand > 3.;
		}
		Note += FString::Printf(TEXT(" %s, lower foot %.1f to %.1f cm off the floor"), Id == 736 ? TEXT("bent to work") : TEXT("ducking"), LowFoot, HighFoot);
		return Stills > 0 && HighFoot < 8.;
	}
	if (IsClip(Id))
	{
		Note += FString::Printf(TEXT(" %d stills"), Stills);
		return Stills > 0;
	}
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("crew_%d.csv"), Id)), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	Note += FString::Printf(TEXT(" %d aboard, fastest hip %.2f m/s, %d slow frames left out, duties: %s"), Last.Num(), Jump, Hitches, *FString::Join(Seen.Array(), TEXT(" / ")));
	if (Id == 747)
	{
		Note += FString::Printf(TEXT(", the one shot lay with hips %.2f m up and stood again at %.2f m"), HighHand, LowHand);
		if (HighHand > .35 || LowHand < .8 || LowHand > 2.) { return false; }
	}
	// (Nobody's hips go faster than a sprint about a ship: more is a body put somewhere else between two frames.)
	return Last.Num() > 0 && Jump < 7.;
}
