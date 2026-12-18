#include "SpaceMotionTake.h"
#include "SpaceReviewCamera.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpacePlayerStride.h"
#include "SpaceSaffronStairs.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace
{
	// Surveyed along the timber strip at the side of the Saffron Market
	// staircase. Each mark is on a flat landing, in site metres.
	using SpaceSaffron::BottomY;
	using SpaceSaffron::LandingY;
	using SpaceSaffron::UpperY;
	using SpaceSaffron::Elevation;
	double StartY(int32 Id) { return Id==237 ? LandingY : Id==239 ? UpperY : BottomY; }
	double EndY(int32 Id) { return Id==236 ? LandingY : Id==238 ? UpperY : BottomY; }
}

void FSpaceMotionTake::BeginSteps(int32 Scenario, ASpaceSite& City, FVector& Floor, FVector& Facing)
{
	const double Y = StartY(Scenario);
	Floor = City.ToWorld({SpaceSaffron::StripX,Y,Elevation(Y)});
	Facing = (City.ToWorld({SpaceSaffron::StripX,EndY(Scenario),Elevation(Y)})-Floor).GetSafeNormal();
	Start(Scenario,Floor,Facing,City.GetActorUpVector());
}

void FSpaceMotionTake::Start(int32 Scenario, const FVector& Floor, const FVector& Forward, const FVector& Up)
{
	*this = FSpaceMotionTake();
	Base = FTransform(FRotationMatrix::MakeFromXZ(Forward, Up).ToQuat(), Floor);
	FParse::Value(FCommandLine::Get(), TEXT("PoseFrames="), MaxStills);
	bGlance = FirstPerson(Scenario) && FParse::Param(FCommandLine::Get(), TEXT("PilotGlances"));
	MaxStills = FMath::Clamp(MaxStills, 0, 24);
	// Readback of the preceding still can take 400ms. Never feed that
	// hitch back to movement. Throughput and slip tests leave this off.
	if (MaxStills)
	{
		bWasFixed = FApp::UseFixedTimeStep();
		PreviousStep = FApp::GetFixedDeltaTime();
		FApp::SetFixedDeltaTime(1. / 40.);
		FApp::SetUseFixedTimeStep(true);
		// Some packaged clients compile out WITH_FIXED_TIME_STEP_SUPPORT.
		// Use the engine's fixed-rate clock as well for readback takes only.
		if (GEngine)
		{
			bUseFixedRate = GEngine->bUseFixedFrameRate;
			PreviousRate = GEngine->FixedFrameRate;
			GEngine->FixedFrameRate = 40.f;
			GEngine->bUseFixedFrameRate = true;
		}
	}
	Csv = TEXT("frame,time,dt,root_x,root_y,root_z,grounded,matched,sequence,clip_time,overlay,overlay_weight");
	for (const TCHAR* Joint : {TEXT("hips"), TEXT("head"), TEXT("left"), TEXT("right"),
		TEXT("toe_l"), TEXT("toe_r"), TEXT("hand_l"), TEXT("hand_r"), TEXT("knee_l"), TEXT("knee_r")})
	{
		Csv += FString::Printf(TEXT(",%s_x,%s_y,%s_z"), Joint, Joint, Joint);
	}
	Csv += TEXT(",floor_l,floor_r");
	if (IsStride(Scenario))
	{
		Csv += TEXT(",heel_floor_l,heel_floor_r,pose_time,speed,body_yaw,look_pitch,profile,footing_z,rise_rate");
		Csv += TEXT(",eye_x,eye_y,eye_z,first_person,crouched,cmd_forward,cmd_walk,cmd_sprint");
		Csv += TEXT(",finger_joints,extended_joints,min_flex_deg");
	}
	else { Csv += TEXT(",eye_x,eye_y,eye_z"); }
	Csv += TEXT("\n");
}

void FSpaceMotionTake::Step(int32 Scenario, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
	double Time, double Dt, double Duration)
{
	const FVector Up = Base.GetUnitAxis(EAxis::Z);
	const FVector Root = Base.InverseTransformPosition(Walker.GetActorLocation());
	if (!FirstPerson(Scenario))
	{
		SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, Scenario, Up](ACameraActor& Lens, ASpaceCharacter& Pilot)
		{
			const FVector Right = Frame.GetUnitAxis(EAxis::Y);
			const FVector Forward = Frame.GetUnitAxis(EAxis::X);
			const FVector Position = Pilot.GetActorLocation();
			FVector Pivot = Position + Up * (Scenario == 71 ? 15. : 4.);
			const double Angle = Scenario == 70 ? .70 : Scenario == 73 ? .79 : Scenario == 234 ? 1.16 : .24;
			FVector Eye = Pivot + (Right * FMath::Cos(Angle) + Forward * FMath::Sin(Angle)) * 356. + Up*12.;
			if (FlightOfSteps(Scenario))
			{
				// Dolly parallel to the staircase. Do not copy vertical motion
				// from the capsule, skeleton or the camera system under test.
				const FVector Now = Frame.InverseTransformPosition(Position);
				const double Dir = Scenario == 237 ? -1. : 1.;
				const double Start = StartY(Scenario);
				const double Rail = Elevation(Start+Dir*Now.X*.01)-Elevation(Start);
				Pivot = Frame.TransformPosition(FVector(Now.X,Now.Y,92.+Rail*100.));
				const double Across = Scenario == 238 ? 113. : 181.;
				const double Along = Scenario == 238 ? 302. : 249.;
				Eye = Pivot - Dir*(Right*Across + Forward*Along) + Up*(Scenario == 238 ? 21. : 44.);
			}
			// A stationary, broadside reference shows the full crossing and both
			// contacts against the painted deck, completely independent of tick order.
			static const bool bFixed = FParse::Param(FCommandLine::Get(), TEXT("FixedSideCamera"));
			if (bFixed && (Scenario == 86 || Scenario == 232 || Scenario == 233 || Scenario == 68 || Scenario == 69))
			{
				const double RunCm = Scenario == 86 ? 470. : Scenario == 232 ? 820. : Scenario == 68 ? 1010. : 1390.;
				Pivot = Frame.TransformPosition(FVector(.5 * RunCm, 0., 88.));
				Eye = Pivot + Right * ((RunCm + 186.) / (2. * FMath::Tan(FMath::DegreesToRadians(31.5)))) + Up * 27.;
			}
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Pivot-Eye, Up).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(FlightOfSteps(Scenario) ? 70.f : 63.f);
		});
	}
	ASpaceCharacter::FCommands Cmd;
	if (Time <= 0.)
	{
		Cmd.Select = 0;
		if (Scenario == 239) { Cmd.PitchRad = -.49-Walker.LookPitchRad(); }
		Walker.Script = Cmd;
		return;
	}
	switch (Scenario)
	{
	case 232:
		Cmd.bWalk = Time < 2.08;
		Cmd.Forward = Time >= .41 && Time < 3.82 ? 1. : 0.;
		break;
	case 233:
		Cmd.bRun = Time >= .36 && Time < 2.62;
		Cmd.Forward = Cmd.bRun ? 1. : 0.;
		break;
	case 234:
	{
		// Opposite, separate quarter and half turns. Integrate by elapsed
		// angle so a slow frame cannot change the total rotation.
		const auto Yaw = [](double T)
		{
			return UE_HALF_PI * (SpacePlayerStride::Ease(.36,1.24,T)-2.*SpacePlayerStride::Ease(2.36,3.87,T));
		};
		Cmd.YawRad = Yaw(Time)-Yaw(Time-Dt);
		break;
	}
	case 235:
		Cmd.Forward = Time >= .3 && Time < 1.75 ? 1. : 0.;
		Cmd.PitchRad = -1.19*(SpacePlayerStride::Ease(1.71,2.62,Time)-SpacePlayerStride::Ease(3.84,4.93,Time))
			-Walker.LookPitchRad();
		if ((ActionIndex == 0 && Time > 2.15) || (ActionIndex == 1 && Time > 3.7))
		{
			Cmd.bToggleCrouch = true;
			++ActionIndex;
		}
		break;
	case 236: case 237: case 238: case 239:
	{
		Cmd.bWalk = Scenario==236 || Scenario==237;
		const double Goal = FMath::Abs(EndY(Scenario)-StartY(Scenario))*100.;
		if (Root.X >= Goal - (Cmd.bWalk ? 9. : 22.)) { ActionIndex = 1; }
		Cmd.Forward = Time >= .33 && !ActionIndex ? 1. : 0.;
		if (bGlance && Scenario==239)
		{
			// Follow the pilot's leading boot on the upper flight.
			// Look back up before reaching the first landing.
			const double Down=SpacePlayerStride::Ease(92.,295.,Root.X)-SpacePlayerStride::Ease(535.,725.,Root.X);
			Cmd.PitchRad=-.49-.80*Down-Walker.LookPitchRad();
		}
		break;
	}
	case 86:
		Cmd.bWalk = true;
		Cmd.Forward = Time < 3.04 ? 1. : 0.;
		break;
	case 87:
		Cmd.bWalk = true;
		Cmd.Forward = Time < 2.92 ? 1. : 0.;
		Cmd.YawRad = Time > .8 && Time < 2.1 ? FMath::Min(Dt, .05)*1.21 : 0.;
		break;
	case 88:
		Cmd.YawRad = Time > .48 && Time < 2.36 ? FMath::Min(Dt, .05)*1.66 : 0.;
		break;
	case 68:
		Cmd.Forward = 1.;
		break;
	case 69:
		Cmd.bRun = Time < 2.25;
		Cmd.Forward = Time < 2.25 ? 1. : 0.;
		break;
	case 70:
		Cmd.Forward = Time < 1.8 ? .23 : -.90;
		Cmd.Right = Time < 1.8 ? .90 : .0;
		Cmd.YawRad = FMath::Min(Dt, .05) * .78;
		break;
	case 71:
		if ((ActionIndex == 0 && Time > .24) || (ActionIndex == 1 && Time > 2.34))
		{
			Cmd.bToggleCrouch = true;
			++ActionIndex;
		}
		Cmd.Forward = Time > .71 && Time < 2.16 ? .85 : .0;
		break;
	case 72:
		Cmd.Forward = Time < 2.13 ? 1. : 0.;
		Cmd.bJump = Time > .53 && Time < .79;
		break;
	case 73:
		if (ActionIndex == 0 && Time > .14)
		{
			Cmd.Select = 2;
			ActionIndex = 1;
		}
		Cmd.bAim = Time > .81;
		Cmd.Right = Time > 1.44 && Time < 2.82 ? .62 : 0.;
		break;
	default:
		break;
	}
	Walker.Script = Cmd;
	const bool bAir = Walker.GetCharacterMovement()->IsFalling();
	RootDistanceCm = FMath::Max(RootDistanceCm, Root.Size2D());
	PeakJumpCm = FMath::Max(PeakJumpCm, Root.Z);
	if (bAir) { ElapsedAir += Dt; }
	else if (ElapsedAir > .16) { bSawLanding = true; }
	bRaised |= Walker.IsAiming() && Walker.Held() == ESpaceItem::Rifle;
	bSawCrouch |= Walker.IsManualCrouching();

	USkeletalMeshComponent* Mesh = Walker.GetMesh();
	USpaceAnimInstance* Animation = Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
	if (!Animation)
	{
		bFinite = false;
		return;
	}
	const USpaceAnimInstance::FSample* Strongest = nullptr;
	for (const auto& BaseClip : Animation->BaseSamples)
	{
		if (BaseClip.Clip && (!Strongest || BaseClip.Weight > Strongest->Weight)) { Strongest = &BaseClip; }
	}
	const bool bMatched = Animation->bBpMotionMatchingActive;
	if (bMatched) { ++MatchingFrames; }
	if (Strongest || bMatched) { ++RealBaseFrames; }
	const FString Sequence = bMatched ? Animation->BpMotionMatchedClipName.ToString()
		: Strongest ? Strongest->Clip->GetName() : TEXT("-");
	const auto& Layer = Animation->UpperBodySample;
	const FString LayerName = Layer.Clip ? Layer.Clip->GetName() : TEXT("-");
	Csv += FString::Printf(TEXT("%d,%.6f,%.6f,%.3f,%.3f,%.3f,%d,%d,%s,%.5f,%s,%.4f"),
		Frames, Time, Dt, Root.X, Root.Y, Root.Z, !bAir, bMatched, *Sequence, Strongest ? Strongest->Time : 0.f, *LayerName, Layer.Weight);

	auto Point = [this, Mesh](const FName Bone)
	{
		const FVector P = Base.InverseTransformPosition(Mesh->GetSocketLocation(Bone));
		if (P.ContainsNaN() || Mesh->GetBoneIndex(Bone) == INDEX_NONE) { bFinite = false; }
		Csv += FString::Printf(TEXT(",%.3f,%.3f,%.3f"), P.X, P.Y, P.Z);
		return P;
	};
	const FVector Hips = Point(TEXT("pelvis"));
	Point(TEXT("head"));
	const FVector Left = Point(TEXT("foot_l"));
	const FVector RightFoot = Point(TEXT("foot_r"));
	const FVector ToeL = Point(TEXT("ball_l"));
	const FVector ToeR = Point(TEXT("ball_r"));
	Point(TEXT("hand_l"));
	Point(TEXT("hand_r"));
	Point(TEXT("calf_l"));
	Point(TEXT("calf_r"));
	// In the sidestep take one boot passes over the edge of an inset
	// panel. Report the actual contact surface independently of the IK
	// and the capsule height. A missing sample is an empty CSV field.
	const FCollisionQueryParams Query(TEXT("MotionGround"), false, &Walker);
	const auto GroundAt = [&](const FVector& Joint)
	{
		const FVector At = Base.TransformPosition(FVector(Joint.X, Joint.Y, IsStride(Scenario) ? Joint.Z : 0.));
		FHitResult Hit;
		if (Walker.GetWorld()->LineTraceSingleByChannel(Hit, At+Up*32., At-Up*(IsStride(Scenario) ? 120. : 54.), ECC_Visibility, Query)
			&& FVector::DotProduct(Hit.ImpactNormal, Up) > .60)
		{
			Csv += FString::Printf(TEXT(",%.3f"), Base.InverseTransformPosition(Hit.ImpactPoint).Z);
			++FloorHits;
		}
		else { Csv += TEXT(","); }
	};
	GroundAt(ToeL);
	GroundAt(ToeR);
	if (IsStride(Scenario))
	{
		GroundAt(Left);
		GroundAt(RightFoot);
		if (!Frames) { FirstRoot = Root; }
		Delta = Root-FirstRoot;
		const FVector Heading = Base.InverseTransformVectorNoScale(Walker.GetActorForwardVector());
		const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(Heading.Y,Heading.X));
		PeakYaw = FMath::Max(PeakYaw,FMath::Abs(Yaw));
		LastSpeed = Base.InverseTransformVectorNoScale(Walker.GetVelocity()).Size2D();
		PeakSpeed = FMath::Max(PeakSpeed,LastSpeed);
		const bool bProfile = Animation->FootingFrame > 0 && Animation->FootingFrame+1 >= GFrameCounter;
		if (bProfile) { ++FootingFrames; }
		// AutoQA sends the next command before CharacterMovement. The
		// currently visible pose has only integrated the preceding dt.
		Csv += FString::Printf(TEXT(",%.6f,%.3f,%.3f,%.4f,%d,%.3f,%.3f"), Time-Dt,LastSpeed,Yaw,
			Walker.LookPitchRad(),bProfile,bProfile ? Animation->FootingCenterCm : 0.,
			bProfile ? Animation->FootingRiseCmPerSec : 0.);
		const APlayerController* PC = Walker.GetWorld()->GetFirstPlayerController();
		const bool bFirst = !Walker.bThirdPerson && PC && PC->GetViewTarget()==&Walker;
		if (PC && PC->PlayerCameraManager)
		{
			const FVector Eye = Base.InverseTransformPosition(PC->PlayerCameraManager->GetCameraLocation());
			Csv += FString::Printf(TEXT(",%.3f,%.3f,%.3f"),Eye.X,Eye.Y,Eye.Z);
			if (bFirst && !Eye.ContainsNaN() && FVector::Dist(Eye,Root)<137.) { ++EyeFrames; }
		}
		else { Csv += TEXT(",,,"); }
		Csv += FString::Printf(TEXT(",%d,%d,%.1f,%d,%d"),bFirst,Walker.IsManualCrouching(),Cmd.Forward,Cmd.bWalk,Cmd.bRun);
		// Sample the visible joints, including any late blending or IK.
		// Reading the animation worker's local buffer would force a wait.
		int32 Joints=0, Extended=0;
		double Least=180.;
		if (!bAir && LastSpeed>=78. && Walker.Held()==ESpaceItem::Hands)
		{
			static const FName Hinges[] = {
				TEXT("index_02_l"), TEXT("index_03_l"), TEXT("middle_02_l"), TEXT("middle_03_l"),
				TEXT("ring_02_l"), TEXT("ring_03_l"), TEXT("pinky_02_l"), TEXT("pinky_03_l"),
				TEXT("index_02_r"), TEXT("index_03_r"), TEXT("middle_02_r"), TEXT("middle_03_r"),
				TEXT("ring_02_r"), TEXT("ring_03_r"), TEXT("pinky_02_r"), TEXT("pinky_03_r")
			};
			for (FName Joint : Hinges)
			{
				if (Mesh->GetBoneIndex(Joint)==INDEX_NONE) { continue; }
				const FVector Axis = Mesh->GetSocketTransform(Joint,RTS_ParentBoneSpace).GetRotation().GetAxisX();
				if (Axis.ContainsNaN()) { bFinite=false; continue; }
				const double Flex = -FMath::RadiansToDegrees(FMath::Atan2(Axis.Y,Axis.X));
				Least=FMath::Min(Least,Flex);
				if (Flex< -3.) { ++Extended; }
				++Joints;
			}
		}
		if (Joints>0) { Csv += FString::Printf(TEXT(",%d,%d,%.3f"),Joints,Extended,Least); }
		else { Csv += TEXT(",,,"); }
	}
	else
	{
		// Like the root and visible joints above, this is the last completed view.
		const APlayerController* PC = Walker.GetWorld()->GetFirstPlayerController();
		if (PC && PC->PlayerCameraManager)
		{
			const FVector Eye = Base.InverseTransformPosition(PC->PlayerCameraManager->GetCameraLocation());
			Csv += FString::Printf(TEXT(",%.3f,%.3f,%.3f"),Eye.X,Eye.Y,Eye.Z);
		}
		else { Csv += TEXT(",,,"); }
	}
	Csv += TEXT("\n");
	LowHipCm = FMath::Min(LowHipCm, Hips.Z);
	HighHipCm = FMath::Max(HighHipCm, Hips.Z);
	MinSpan = FMath::Min(MinSpan, Left.X - RightFoot.X);
	MaxSpan = FMath::Max(MaxSpan, Left.X - RightFoot.X);
	if (FVector::Distance(Left, Hips) > 155. || FVector::Distance(RightFoot, Hips) > 155.) { bFinite = false; }
	++Frames;

	// Optional visual samples interfere with timing, so throughput runs leave them off.
	if (bGlance && !bGlanceRequested && !FScreenshotRequest::IsScreenshotRequested() && Walker.LookPitchRad()< -1.12)
	{
		const bool Low=Scenario==235 && Time>3.15 && Walker.IsManualCrouching();
		const bool Leading=Scenario==239 && Root.X>327. && Root.X<572.
			&& (FMath::Max(ToeL.X,ToeR.X)-Root.X>22. || Root.X>483.);
		if (Low || Leading)
		{
			IFileManager::Get().MakeDirectory(*ShotDir,true);
			const FString Path=ShotDir / FString::Printf(TEXT("glance_%d.png"),Scenario);
			FScreenshotRequest::RequestScreenshot(Path,false,false);
			bGlanceRequested=true;
		}
	}
	if (StillNumber < MaxStills && Time >= (static_cast<double>(StillNumber)+.52)*Duration/MaxStills
		&& Time < Duration-.045 && !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		const FString Path = ShotDir / FString::Printf(TEXT("pose_%d_%02d_%05d.png"),
			Scenario, StillNumber, FMath::RoundToInt(Time*1000.));
		FScreenshotRequest::RequestScreenshot(Path, false, false);
		++StillNumber;
	}
}

bool FSpaceMotionTake::Finish(int32 Scenario, const FString& ShotDir, FString& Note) const
{
	if (MaxStills)
	{
		FApp::SetFixedDeltaTime(PreviousStep);
		FApp::SetUseFixedTimeStep(bWasFixed);
		if (GEngine)
		{
			GEngine->FixedFrameRate = PreviousRate;
			GEngine->bUseFixedFrameRate = bUseFixedRate;
		}
	}
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	const FString Out = ShotDir / FString::Printf(TEXT("motion_%d.csv"), Scenario);
	const bool bSaved = FFileHelper::SaveStringToFile(Csv, *Out, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Display, TEXT("[motion] #%d frames=%d valid=%d matched=%d distance=%.1f cm span=%.1f cm hip=%.1f..%.1f cm air=%.3fs"),
		Scenario, Frames, RealBaseFrames, MatchingFrames, RootDistanceCm, MaxSpan-MinSpan, LowHipCm, HighHipCm, ElapsedAir);
	if (IsStride(Scenario))
	{
		bool bPassed = bSaved && bFinite && Frames >= 24 && RealBaseFrames >= Frames*.8 && LastSpeed < 12.
			&& FloorHits >= Frames*3.2 && (!FirstPerson(Scenario) || EyeFrames >= Frames*.9);
		if (FlightOfSteps(Scenario))
		{
			const double Height = 100.*(Elevation(EndY(Scenario))-Elevation(StartY(Scenario)));
			const double Target = 100.*FMath::Abs(EndY(Scenario)-StartY(Scenario));
			bPassed &= FMath::Abs(Delta.X-Target)<54. && FMath::Abs(Delta.Y)<58. && FMath::Abs(Delta.Z-Height)<27.
				&& (!SpacePlayerStride::Enabled() || FootingFrames>=Frames*.27);
		}
		else if (Scenario==234) { bPassed &= PeakYaw>76. && RootDistanceCm<12. && ElapsedAir<.08; }
		else if (Scenario==235) { bPassed &= bSawCrouch && ActionIndex==2 && HighHipCm-LowHipCm>9. && Delta.X>262.; }
		else { bPassed &= Delta.X>(Scenario==233 ? 970. : 594.) && PeakSpeed>(Scenario==233 ? 590. : 300.); }
		Note += FString::Printf(TEXT(" stride=%d travel=%.1f/%.1f/%.1fcm speed=%.1f..%.1f yaw=%.1f profile=%d/%d floor=%d eyes=%d"),
			bPassed,Delta.X,Delta.Y,Delta.Z,PeakSpeed,LastSpeed,PeakYaw,FootingFrames,Frames,FloorHits,EyeFrames);
		if (bGlance) { Note+=FString::Printf(TEXT(" glance=%d"),bGlanceRequested); }
		UE_LOG(LogTemp,Display,TEXT("[motion] #%d %s"),Scenario,*Note);
		return bPassed;
	}
	if (!bSaved || !bFinite || Frames < 8 || RealBaseFrames < Frames*.80) { return false; }
	switch (Scenario)
	{
	case 68: case 69: return MaxSpan-MinSpan >= 32. && RootDistanceCm > 180.;
	case 70: return RootDistanceCm > 95.;
	case 71: return bSawCrouch && HighHipCm-LowHipCm > 9.;
	case 72: return bSawLanding && PeakJumpCm > 126.;
	case 73: return bRaised;
	case 86: return RootDistanceCm > 390. && RootDistanceCm < 525. && MaxSpan-MinSpan > 23.;
	case 87: return RootDistanceCm > 215. && RootDistanceCm < 470.;
	case 88: return RootDistanceCm < 12. && ElapsedAir < .08;
	default: return false;
	}
}
