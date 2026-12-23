#include "SpaceHoldTake.h"
#include "SpaceReviewCamera.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"
#include "SpaceShip.h"
#include "SpaceCoverMind.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace
{
	constexpr int32 Views = 6;
	// Degrees round the body from straight ahead, positive to its right,
	// then distance, height above the middle of the body and lens.
	struct FHoldView { double Turn, BackCm, RiseCm, PivotCm; float Fov; };
	const FHoldView Angles[Views] = {
		{ 38., 250.,  18., 12., 50.f},
		{-38., 250.,  18., 12., 50.f},
		{-78., 140.,  34., 38., 46.f},   // support hand
		{ 78., 140.,  34., 38., 46.f},   // trigger hand
		{ 90., 330.,   6.,  0., 52.f},   // whole figure from the side
		{162., 260.,  40., 14., 50.f},
	};

	/** A short reach moves the palm back along the handguard. Only a palm off that stretch has let go. */
	double GripMiss(const FTransform& Gun, const FSpaceHeldPropMountSpec& Spec, const FVector& Palm)
	{
		const FVector Local = Gun.InverseTransformPosition(Palm);
		const FVector Near = Spec.LeftHandForegripLocalCm - FVector(Spec.LeftHandForegripLocalCm.X > 20. ? 10. : 0., 0., 0.);
		return FMath::PointDistToSegment(Local, Near, Spec.LeftHandForegripLocalCm);
	}

	const UStaticMeshComponent* HeldWeapon(const ASpaceCharacter& Walker, FSpaceHeldPropMountSpec& Spec)
	{
		const FName Prop = Walker.Held() == ESpaceItem::Rifle ? FName(TEXT("weapon_rifle"))
			: Walker.Held() == ESpaceItem::Pistol ? FName(TEXT("weapon_pistol")) : NAME_None;
		if (Prop.IsNone() || !Walker.GetMesh() || !SpaceMetaHuman::FindHeldPropMountSpec(Prop, Spec) || !Spec.MeshPath) { return nullptr; }
		const FName MeshName(*FPackageName::ObjectPathToObjectName(FString(Spec.MeshPath)));
		for (const USceneComponent* Child : Walker.GetMesh()->GetAttachChildren())
		{
			const auto* Mesh = Cast<UStaticMeshComponent>(Child);
			if (Mesh && Mesh->GetStaticMesh() && (Mesh->GetStaticMesh()->GetFName() == MeshName || Mesh->GetStaticMesh()->GetName() == MeshName.ToString()+TEXT("_open"))) { return Mesh; }
		}
		return nullptr;
	}
}

void FSpaceHoldTake::HoldClock(const bool bHold)
{
	if (bHold == bClockHeld) { return; }
	bClockHeld = bHold;
	if (bHold)
	{
		bWasFixed = FApp::UseFixedTimeStep();
		PreviousStep = FApp::GetFixedDeltaTime();
		FApp::SetFixedDeltaTime(1. / 40.);
		FApp::SetUseFixedTimeStep(true);
		if (GEngine)
		{
			bWasFixedRate = GEngine->bUseFixedFrameRate;
			PreviousRate = GEngine->FixedFrameRate;
			GEngine->FixedFrameRate = 40.f;
			GEngine->bUseFixedFrameRate = true;
		}
		return;
	}
	FApp::SetFixedDeltaTime(PreviousStep);
	FApp::SetUseFixedTimeStep(bWasFixed);
	if (GEngine)
	{
		GEngine->FixedFrameRate = PreviousRate;
		GEngine->bUseFixedFrameRate = bWasFixedRate;
	}
}

namespace
{
	/** -HoldView=n keeps one of the cameras for a whole take. */
	int32 LockedView()
	{
		static const int32 Wanted = []
		{
			int32 Value = INDEX_NONE;
			FParse::Value(FCommandLine::Get(), TEXT("HoldView="), Value);
			return Value;
		}();
		return Wanted;
	}

	int32 ViewAt(double Time, double Duration)
	{
		return LockedView() != INDEX_NONE ? FMath::Clamp(LockedView(), 0, Views-1)
			: FMath::Clamp(static_cast<int32>(Time / Duration * Views), 0, Views-1);
	}
}

void FSpaceHoldTake::Start(int32 Scenario, const FVector& Floor, const FVector& Forward, const FVector& Up)
{
	HoldClock(false);
	*this = FSpaceHoldTake();
	Base = FTransform(FRotationMatrix::MakeFromXZ(Forward, Up).ToQuat(), Floor);
	Csv = TEXT("frame,time,dt,item,aiming,reloading,crouched,speed,grip_cm,solver_cm,aim_error_deg,elbow_l_deg,elbow_r_deg,neck_deg,wrist_bend_deg,wrist_turn_deg,overlay,clip,upper_clip,travel_deg,head_yaw_deg,spine_yaw_deg\n");
	HoldClock(true);
}

void FSpaceHoldTake::Step(int32 Scenario, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
	double Time, double Dt, double Duration)
{
	const int32 View = ViewAt(Time, Duration);
	if (!FirstPerson(Scenario))
	{
		SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, View](ACameraActor& Lens, ASpaceCharacter& Pilot)
		{
			const FHoldView& Shot = Angles[View];
			const FVector Up = Frame.GetUnitAxis(EAxis::Z);
			const FVector Ahead = FVector::VectorPlaneProject(Pilot.GetActorForwardVector(), Up).GetSafeNormal();
			const FVector Pivot = Pilot.GetActorLocation() + Up*Shot.PivotCm;
			const FVector Eye = Pivot + Ahead.RotateAngleAxis(Shot.Turn, Up)*Shot.BackCm + Up*Shot.RiseCm;
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Pivot-Eye, Up).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(Shot.Fov);
		});
	}

	ASpaceCharacter::FCommands Cmd;
	if (Time <= 0.)
	{
		// (Filmed from outside, so the body is the one seen from outside: some of the stance is left out of a first-person view.)
		Walker.SetFirstPerson(FirstPerson(Scenario));
		Cmd.Select = Scenario == 706 || Scenario == 708 || Scenario == 709 ? 1 : 2;
		Walker.Script = Cmd;
		return;
	}
	switch (Scenario)
	{
	case 700: break;                                                     // low ready
	case 701: case 706: case 707:                                        // aim level, up, down
		Cmd.bAim = true;
		Cmd.PitchRad = .42*FMath::Sin(Time/Duration*UE_DOUBLE_TWO_PI) - Walker.LookPitchRad();
		break;
	case 702: Cmd.Forward = 1.; Cmd.bWalk = true; break;
	case 703: Cmd.Forward = 1.; Cmd.bRun = true; break;
	case 704:
		if (!Action) { Cmd.bToggleCrouch = true; Action = 1; }
		Cmd.bAim = true;
		break;
	case 705: case 708: case 709:
		// A full magazine refuses a reload, so spend a few rounds before each one.
		Cmd.bFire = (Action == 0 && Time < .45) || (Action == 1 && Time > Duration*.5 && Time < Duration*.5+.4);
		if ((Action == 0 && Time > .6) || (Action == 1 && Time > Duration*.5+.55)) { Cmd.bReload = true; ++Action; }
		break;
	default: break;
	}
	Walker.Script = Cmd;

	USkeletalMeshComponent* Body = Walker.GetMesh();
	const auto* Animation = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	FSpaceHeldPropMountSpec Spec;
	const UStaticMeshComponent* Weapon = HeldWeapon(Walker, Spec);
	if (Animation && Weapon)
	{
		++HeldFrames;
		bSawReload |= Walker.IsReloading();
		const FTransform Gun = Weapon->GetComponentTransform();
		const FVector Palm = Body->GetSocketTransform(TEXT("hand_l")).TransformPosition(SpaceMetaHuman::CanonicalHandGripInHandL().GetLocation());
		const double Grip = Spec.bTwoHanded ? GripMiss(Gun, Spec, Palm) : 0.;
		if (!Walker.IsReloading() && !Walker.IsEquipping() && Time > .25)
		{
			PeakGripCm = FMath::Max(PeakGripCm, Grip);
			SumGripCm += Grip;
		}
		const double AimError = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(
			FVector::DotProduct(Gun.GetUnitAxis(EAxis::X), Walker.LookDirection()), -1., 1.)));
		if (Walker.IsAiming() && Time > .8)
		{
			++AimFrames;
			SumAimDeg += AimError;
			PeakAimDeg = FMath::Max(PeakAimDeg, AimError);
		}
		const auto Bend = [Body](const TCHAR* A, const TCHAR* B, const TCHAR* C)
		{
			const FVector Mid = Body->GetSocketLocation(B);
			const double Dot = FVector::DotProduct((Body->GetSocketLocation(A)-Mid).GetSafeNormal(), (Body->GetSocketLocation(C)-Mid).GetSafeNormal());
			return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1., 1.)));
		};
		// The supporting wrist against its forearm: how far it is bent, and how far the hand is turned about the arm.
		const FQuat Fore = Body->GetSocketQuaternion(TEXT("lowerarm_l"));
		// (Against how the skeleton itself rests, where the hand bone is already rolled about the arm.)
		FQuat Rest = FQuat::Identity;
		if (const USkeletalMesh* Asset = Body->GetSkeletalMeshAsset())
		{
			const int32 Bone = Asset->GetRefSkeleton().FindBoneIndex(TEXT("hand_l"));
			if (Bone != INDEX_NONE) { Rest = Asset->GetRefSkeleton().GetRefBonePose()[Bone].GetRotation(); }
		}
		const FQuat Hand = (Fore.Inverse()*Body->GetSocketQuaternion(TEXT("hand_l"))*Rest.Inverse()).GetNormalized();
		const double WristBend = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Hand.GetAxisX().X, -1., 1.)));
		const double WristTurn = FMath::RadiansToDegrees(FMath::UnwindRadians(2.*FMath::Atan2(Hand.X, Hand.W)));
		// (Only while the hand is off the fore-end. The weapon itself rests in the upturned palm over an upright forearm,
		// which takes 60 to 70 degrees at the wrist and is reported by itself.)
		if (!Walker.IsReloading()) { HoldWristBend = FMath::Max(HoldWristBend, WristBend); }
		else if (Animation->ReloadNormalizedTime > .12f && Animation->ReloadNormalizedTime < .88f)
		{
			PeakWristBend = FMath::Max(PeakWristBend, WristBend);
			PeakWristTwist = FMath::Max(PeakWristTwist, FMath::Abs(WristTurn));
		}
		Csv += FString::Printf(TEXT("%d,%.4f,%.4f,%d,%d,%d,%d,%.1f,%.3f,%.3f,%.2f,%.1f,%.1f,%.1f,%.1f,%.1f\n"), Frames, Time, Dt,
			static_cast<int32>(Walker.Held()), Walker.IsAiming(), Walker.IsReloading(), Walker.IsManualCrouching(),
			Walker.GetVelocity().Size(), Walker.IsReloading() ? -1. : Grip, // (the hand is at the pouch then, on purpose)
			Animation->SupportGripErrorCm, AimError,
			Bend(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l")), Bend(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r")),
			Bend(TEXT("spine_05"), TEXT("neck_01"), TEXT("head")), WristBend, WristTurn);
	}
	++Frames;

	if (LockedView() == INDEX_NONE && StillNumber < Views && Time >= (StillNumber+.62)*Duration/Views && Time < Duration-.045
		&& !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("hold_%d_%d.png"), Scenario, StillNumber), false, false);
		++StillNumber;
	}
}

void FSpaceHoldTake::StepGuard(int32 Scenario, ASpaceNpc& Guard, ASpaceCharacter& Walker, ACameraActor& Camera,
	const FString& ShotDir, double Time, double Dt, double Duration)
{
	const int32 View = ViewAt(Time, Duration);
	SpaceReviewCamera::Track(Camera, Guard, [Frame=Base, View](ACameraActor& Lens, ASpaceNpc& Subject)
	{
		const FHoldView& Shot = Angles[View];
		const FVector Up = Frame.GetUnitAxis(EAxis::Z);
		const FVector Ahead = FVector::VectorPlaneProject(Subject.GetActorForwardVector(), Up).GetSafeNormal();
		const FVector Pivot = Subject.FloorPoint() + Up*(88.+Shot.PivotCm);
		const FVector Eye = Pivot + Ahead.RotateAngleAxis(Shot.Turn, Up)*Shot.BackCm + Up*Shot.RiseCm;
		Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Pivot-Eye, Up).Rotator());
		Lens.GetCameraComponent()->SetFieldOfView(Shot.Fov);
	});
	if (Time <= 0.) { return; }
	if (Scenario == 711 && !Action)
	{
		// The player has hit them once. Everything after this is their own mind.
		Guard.TakeHit(1., Guard.GetActorLocation(), &Walker);
		Action = 1;
	}
	const USkeletalMeshComponent* Body = Guard.BodyMesh();
	const auto* Animation = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const UStaticMeshComponent* Weapon = Guard.GetHeldPropMeshComponent();
	FSpaceHeldPropMountSpec Spec;
	if (Animation && Weapon && Weapon->IsVisible() && SpaceMetaHuman::FindHeldPropMountSpec(Guard.GetActiveHeldPropId(), Spec))
	{
		++HeldFrames;
		const FTransform Gun = Weapon->GetComponentTransform();
		const FVector Palm = Body->GetSocketTransform(TEXT("hand_l")).TransformPosition(SpaceMetaHuman::CanonicalHandGripInHandL().GetLocation());
		const double Grip = Spec.bTwoHanded ? GripMiss(Gun, Spec, Palm) : 0.;
		// A magazine change or a draw takes a hand off it, on the run as well; give the hand a moment to come back.
		const bool bBusy = Animation->bPlayingReload || Animation->bPlayingEquip || Animation->bPlayingUnequip;
		const ESpaceLocomotionOverlay Way = Animation->Bridge.LayerSpec.Overlay;
		// At ease the rifle is carried in one hand on purpose: the other has no grip to miss, and measuring it only says how far off it hangs.
		// What matters then is where the barrel points. Once there is a fight it has .7 s to take hold.
		FightFor = Guard.IsFighting() ? FightFor+Dt : 0.;
		const bool bFree = Animation->SupportGripErrorCm < 0.f, bOneHand = bFree && !Guard.IsFighting();
		HandsFor = bBusy || bOneHand || (bFree && FightFor < .7) ? 0. : HandsFor+Dt;
		// (Held in behind cover the rifle is not meant to point at anybody.)
		const FSpaceCoverMind* Mind = Guard.CoverMind();
		const bool bHeldIn = Mind && Mind->Weight > 0. && Mind->Out < 1.;
		SightsFor = bBusy || bHeldIn || Way != ESpaceLocomotionOverlay::ArmedAimRifle ? 0. : SightsFor+Dt;
		if (HandsFor > .4)
		{
			++GripFrames;
			PeakGripCm = FMath::Max(PeakGripCm, Grip);
			SumGripCm += Grip;
		}
		const double AimError = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(
			Gun.GetUnitAxis(EAxis::X), (Walker.GetActorLocation()-Gun.GetLocation()).GetSafeNormal()), -1., 1.)));
		if (bOneHand && !bBusy) { ++OneHanded; LeastOffDeg = FMath::Min(LeastOffDeg, AimError); }
		// How far the chest is turned from the hips.
		const FVector Upright = Guard.GetActorUpVector();
		const FVector Chest = FVector::VectorPlaneProject(Body->GetSocketLocation(TEXT("upperarm_r"))-Body->GetSocketLocation(TEXT("upperarm_l")), Upright);
		const FVector Hips = FVector::VectorPlaneProject(Body->GetSocketLocation(TEXT("thigh_r"))-Body->GetSocketLocation(TEXT("thigh_l")), Upright);
		const double Twist = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Hips^Chest, Upright), Hips|Chest));
		if (Guard.IsFighting() && SightsFor > .5)
		{
			++AimFrames;
			SumAimDeg += AimError;
			PeakAimDeg = FMath::Max(PeakAimDeg, AimError);
		}
		Csv += FString::Printf(TEXT("%d,%.4f,%.4f,%s,%d,%d,%d,%.1f,%.3f,%.3f,%.2f,,,,,,%d,%s,%s,%.0f,%.0f,%.0f\n"), Frames, Time, Dt,
			*Guard.GetActiveHeldPropId().ToString(), Way == ESpaceLocomotionOverlay::ArmedAimRifle, Animation->bPlayingReload ? 1 : bBusy ? 2 : 0,
			Way == ESpaceLocomotionOverlay::CombatCoverLow, Animation->GroundVelocity.Size()*100., Grip,
			Animation->SupportGripErrorCm, AimError, static_cast<int32>(Way), *Animation->BpMotionMatchedClipName.ToString(), *Animation->BpUpperBodyOverlayClipName.ToString(),
			FMath::RadiansToDegrees(FMath::Atan2(Animation->GroundVelocity.Y, Animation->GroundVelocity.X)), FMath::RadiansToDegrees(Animation->HeadYawRad), Twist);
	}
	++Frames;
	if (LockedView() == INDEX_NONE && StillNumber < Views && Time >= (StillNumber+.62)*Duration/Views && Time < Duration-.045
		&& !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("hold_%d_%d.png"), Scenario, StillNumber), false, false);
		++StillNumber;
	}
}

bool FSpaceHoldTake::Finish(int32 Scenario, const FString& ShotDir, FString& Note)
{
	HoldClock(false);
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	const bool bSaved = FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("hold_%d.csv"), Scenario)),
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	const bool bGuard = Scenario == 710 || Scenario == 711;
	const int32 Gripped = bGuard ? GripFrames : HeldFrames;
	const double MeanGrip = Gripped ? SumGripCm/Gripped : 0.;
	const double MeanAim = AimFrames ? SumAimDeg/AimFrames : 0.;
	const bool bNeedsAim = Scenario == 701 || Scenario == 704 || Scenario == 706 || Scenario == 707 || Scenario == 711;
	const bool bPassed = bSaved && Frames >= 24 && HeldFrames >= Frames*.9 && PeakGripCm < 6. && MeanGrip < 3. && (!bGuard || GripFrames+OneHanded >= Frames*.4) && (OneHanded == 0 || LeastOffDeg > 15.)
		&& (!bNeedsAim || (AimFrames > 12 && MeanAim < (Scenario == 711 ? 8. : 3.))) && ((Scenario != 705 && Scenario != 708 && Scenario != 709) || (bSawReload && PeakWristBend < 70. && PeakWristTwist < 95.));
	if (bSawReload) { Note += FString::Printf(TEXT(" wrist while changing the magazine: bent %.0f, turned %.0f deg at most (bent %.0f in the hold),"), PeakWristBend, PeakWristTwist, HoldWristBend); }
	if (OneHanded) { Note += FString::Printf(TEXT(" carried in one hand %d frames, barrel never nearer than %.0f deg to the player,"), OneHanded, LeastOffDeg); }
	Note += FString::Printf(TEXT(" held=%d/%d (hands %d, sights %d) palm to grip mean %.2f peak %.2f cm, barrel to aim mean %.1f peak %.1f deg"),
		HeldFrames, Frames, Gripped, AimFrames, MeanGrip, PeakGripCm, MeanAim, PeakAimDeg);
	UE_LOG(LogTemp, Display, TEXT("[hold] #%d passed=%d%s"), Scenario, bPassed, *Note);
	return bPassed;
}

void FSpaceHoldTake::ReportCockpit(ASpaceShip& Ship, ASpaceCharacter& Pilot, const FString& ShotDir, int32 Id, FString& Note)
{
	const USkeletalMeshComponent* Body = Pilot.GetMesh();
	if (!Body) { return; }
	FString Out = TEXT("joint,x,y,z\n");
	const auto Add = [&](const TCHAR* Name, const FVector& WorldCm)
	{
		const FVector M = Ship.ToShipM(WorldCm);
		Out += FString::Printf(TEXT("%s,%.4f,%.4f,%.4f\n"), Name, M.X, M.Y, M.Z);
		return M;
	};
	Add(TEXT("actor"), Pilot.GetActorLocation());
	Add(TEXT("camera"), Ship.FromShipM(Ship.CockpitEyeLocalM()));
	for (const TCHAR* Joint : {TEXT("pelvis"), TEXT("spine_03"), TEXT("spine_05"), TEXT("neck_01"), TEXT("neck_02"), TEXT("head"),
		TEXT("clavicle_l"), TEXT("clavicle_r"), TEXT("upperarm_l"), TEXT("upperarm_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r"),
		TEXT("hand_l"), TEXT("hand_r"), TEXT("calf_l"), TEXT("calf_r"), TEXT("foot_l"), TEXT("foot_r"), TEXT("ball_l"), TEXT("ball_r")})
	{
		if (Body->GetBoneIndex(Joint) != INDEX_NONE) { Add(Joint, Body->GetSocketLocation(Joint)); }
	}
	const FVector Head = Ship.ToShipM(Body->GetSocketLocation(TEXT("head")));
	const FVector Eye = Ship.CockpitEyeLocalM();
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FFileHelper::SaveStringToFile(Out, *(ShotDir / FString::Printf(TEXT("cockpit_%d.csv"), Id)), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	Note += FString::Printf(TEXT(" head (%.3f, %.3f, %.3f) camera (%.3f, %.3f, %.3f) m"), Head.X, Head.Y, Head.Z, Eye.X, Eye.Y, Eye.Z);
	UE_LOG(LogTemp, Display, TEXT("[hold] cockpit #%d%s\n%s"), Id, *Note, *Out);
}
