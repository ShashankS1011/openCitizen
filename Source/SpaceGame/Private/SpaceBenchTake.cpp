#include "SpaceBenchTake.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "SpaceAnimInstance.h"
#include "SpaceBenchWorld.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

bool FSpaceBenchTake::Begin(int32 Id,ASpaceSite& Site,ASpaceCharacter& Walker,FVector& Floor,FVector& Face)
{
	*this = FSpaceBenchTake{};
	Stage = Id;
	const auto& Seats = Site.SmartObjects();
	const UWorld* World = Site.GetWorld();
	const FVector Up = Site.GetActorUpVector();
	const FCollisionQueryParams Query(TEXT("BenchTake"),false,&Walker);
	double Best = TNumericLimits<double>::Max();
	Seats.VisitOpenSlots(Site.ToWorld({-41.43,36.8,0.}),180.f,ESpaceSmartSlotKind::SitPlazaBench,true,
		[&](int32 Index,double DistSq)
	{
		FSpaceSmartObjectClaim Seat;
		if (DistSq>=Best || !Seats.GetSlotInfo(Index,Seat) || !Seat.bHasSeatHip) { return; }
		const FVector Outward = FVector::VectorPlaneProject(Seat.FacingWorld,Up).GetSafeNormal();
		const FVector Origin = SpaceBench::FloorAt(Seat,Up,{});
		const FVector Stand = Seat.EntryStandWorldCm;
		const double Range = (Stand-Origin).Dot(Outward);
		const double Rise = (Seat.SeatHipWorldCm-Stand).Dot(Up);
		if (Range<54. || Range>130. || Rise<36. || Rise>56.) { return; }
		const FVector Approach = Stand + (Id==250 ? (Up^Outward)*56. : Outward*39.);
		FHitResult Ground;
		if (!World->LineTraceSingleByChannel(Ground,Approach+Up*37.,Approach-Up*38.,ECC_Visibility,Query)
			|| Ground.ImpactNormal.Dot(Up)<.94 || FMath::Abs((Approach-Ground.ImpactPoint).Dot(Up))>10.) { return; }
		if (World->SweepTestByChannel(Ground.ImpactPoint+Up*92.,Stand+Up*92.,
			FQuat::FindBetweenNormals(FVector::UpVector,Up),ECC_Pawn,FCollisionShape::MakeCapsule(32.f,80.f),Query)) { return; }
		if (World->LineTraceTestByChannel(Approach+Up*153.,Seat.SeatHipWorldCm+Up*20.,ECC_Visibility,Query)) { return; }
		const FTransform Frame(FRotationMatrix::MakeFromXZ(Outward,Up).ToQuat(),Origin);
		// Prefer the open side of the walkway. A bollard can clear the
		// head and boots while hiding the hand that braces on the bench.
		for (double Side : {314.,-314.})
		{
			const FVector Eye = Frame.TransformPosition({195.,Side,122.});
			bool Clear = true;
			for (FVector P : {FVector(8.,0.,94.),FVector(46.,0.,13.),FVector(51.,0.,153.),
				FVector(9.,-22.,53.),FVector(9.,22.,53.),FVector(31.,0.,61.),
				FVector(Range+32.,0.,10.),FVector(Range+32.,0.,151.)})
			{
				if (World->LineTraceTestByChannel(Eye,Frame.TransformPosition(P),ECC_Visibility,Query)) { Clear=false; break; }
			}
			if (!Clear) { continue; }
			Base=Frame;
			Tripod=Eye;
			Floor=Ground.ImpactPoint;
			Face=(Origin-Approach).GetSafeNormal();
			Entry=Stand;
			Slot=Index;
			Best=DistSq;
			break;
		}
	});
	Csv=TEXT("time,dt,claimed,clip,weight,contact,root_x,root_y,root_z,hip_x,hip_y,hip_z,")
		TEXT("toe_l_x,toe_l_y,toe_l_z,toe_r_x,toe_r_y,toe_r_z,eye_x,eye_y,eye_z,look_pitch,feet,rising\n");
	return Slot!=INDEX_NONE;
}

void FSpaceBenchTake::Step(ASpaceCharacter& Walker,ACameraActor& Camera,const FString& Folder,double Time,double Dt)
{
	if (Stage==250)
	{
		const FVector Aim = Base.TransformPosition({54.,0.,89.});
		Camera.SetActorLocationAndRotation(Tripod,FRotationMatrix::MakeFromXZ(Aim-Tripod,Base.GetUnitAxis(EAxis::Z)).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(66.f);
	}
	ASpaceCharacter::FCommands Cmd;
	const bool Claimed = Walker.IsInSmartObjectSlot();
	if (Time<=0.)
	{
		Cmd.Select = 0;
		Cmd.PitchRad = -.68-Walker.LookPitchRad();
		Walker.Script = Cmd;
		return;
	}
	const double T = Time-Dt;
	if (Arrival<0.)
	{
		if (Claimed) { Arrival=T; }
		else if (T>.36 && Walker.FocusPrompt().StartsWith(TEXT("Sit on Bench"))) { Cmd.bUse=true; }
	}
	if (Claimed)
	{
		Correct &= Walker.ActiveSmartObjectClaim().SlotId==Slot;
		if (Stage==250 && !Captured && Walker.BenchPose().Active && T-Arrival>3.05
			&& !RequestedLeave && !FScreenshotRequest::IsScreenshotRequested())
		{
			FScreenshotRequest::RequestScreenshot(Folder / TEXT("bench_seated.png"),false,false);
			Captured=true;
		}
		if (Stage==251 && Walker.BenchPose().Active)
		{
			const double Age=T-Arrival;
			const double Target=-1.10*SpaceBench::Ease(2.05,2.93,Age)*(1.-SpaceBench::Ease(3.53,4.26,Age));
			Cmd.PitchRad=FMath::Clamp(Target-Walker.SeatedFreelookPitchRadians(),-2.1*Dt,2.1*Dt);
			if (!Captured && Age>3.05 && Walker.LookPitchRad()< -1.04 && !FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(Folder / TEXT("bench_lap.png"),true,false);
				Captured=true;
			}
		}
		if (T-Arrival>3.92 && !RequestedLeave) { Cmd.bUse=true; RequestedLeave=true; }
	}
	Walker.Script = Cmd;
	const USkeletalMeshComponent* Body = Walker.GetMesh();
	const USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const APlayerController* PC = Walker.GetWorld()->GetFirstPlayerController();
	if (!Pose || !PC || !PC->PlayerCameraManager) { Correct=false; return; }
	const auto Sample = Walker.BenchPose();
	FString Clip = TEXT("-");
	float Weight = 0.f;
	for (const auto& Track : Pose->BaseSamples)
	{
		if (Track.Clip && Track.Weight>Weight)
		{
			Clip = Track.Clip->GetName();
			Weight = Track.Weight;
		}
	}
	if (Clip.Contains(TEXT("_sit_into_"))) { ++Into; }
	if (Clip.EndsWith(TEXT("_sit_out_stand"))) { ++Out; }
	const FVector Root = Base.InverseTransformPosition(Walker.GetActorLocation());
	const FVector Eye = Base.InverseTransformPosition(PC->PlayerCameraManager->GetCameraLocation());
	const FVector Hips = Body->GetSocketLocation(TEXT("pelvis"));
	if (Claimed && T-Arrival>2.95 && T-Arrival<3.84)
	{
		HipError = FMath::Max(HipError,FVector::Distance(Hips,Walker.ActiveSmartObjectClaim().SeatHipWorldCm));
		++Sat;
	}
	if (Stage==251 && PC->GetViewTarget()==&Walker && FVector::Dist(Eye,Root)<139.) { ++Eyes; }
	if (Frames && T-LastTime<.105)
	{
		HighStep = FMath::Max(HighStep,FVector::Distance(Previous,Root));
		HighEye = FMath::Max(HighEye,FVector::Distance(PreviousEye,Eye));
	}
	Previous=Root;
	PreviousEye=Eye;
	LastTime=T;
	Csv += FString::Printf(TEXT("%.6f,%.6f,%d,%s,%.3f,%.3f"),T,Dt,Claimed,*Clip,Weight,Sample.Contact);
	for (const FVector& P : {Root,Base.InverseTransformPosition(Hips),
		Base.InverseTransformPosition(Body->GetSocketLocation(TEXT("ball_l"))),
		Base.InverseTransformPosition(Body->GetSocketLocation(TEXT("ball_r"))),Eye})
	{
		Correct &= !P.ContainsNaN();
		Csv += FString::Printf(TEXT(",%.3f,%.3f,%.3f"),P.X,P.Y,P.Z);
	}
	Csv += FString::Printf(TEXT(",%.4f,%d,%d\n"),Walker.LookPitchRad(),Pose->Bench.Feet.Active,Sample.Rising);
	++Frames;
}

bool FSpaceBenchTake::Finish(const ASpaceCharacter& Walker,const ASpaceSite& Site,const FString& Folder,FString& Note) const
{
	IFileManager::Get().MakeDirectory(*Folder,true);
	const FString Path = Folder / FString::Printf(TEXT("bench_%d.csv"),Stage);
	const bool Saved = FFileHelper::SaveStringToFile(Csv,*Path,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FSpaceSmartObjectClaim End;
	const bool Released = !Walker.IsInSmartObjectSlot() && Site.SmartObjects().GetSlotInfo(Slot,End) && End.ClaimHandle==INDEX_NONE;
	const FVector Feet = Walker.GetActorLocation()-Base.GetUnitAxis(EAxis::Z)*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const double Error = FVector::Distance(Feet,Entry);
	const bool Motion = Into>=5 && Out>=5 && HighStep<22. && (Stage!=251 || HighEye<37.);
	const bool Passed = Saved && Frames>=48 && Correct && RequestedLeave && Released && Error<22.
		&& Sat>3 && HipError<17. && (Stage!=251 || Eyes>.9*Frames) && (Motion || !SpaceBench::Enabled());
	Note += FString::Printf(TEXT(" bench=%d slot=%d into=%d rise=%d hip=%.1f rootStep=%.1f eyeStep=%.1f first=%d released=%d drift=%.1f"),
		Passed,Slot,Into,Out,HipError,HighStep,HighEye,Eyes,Released,Error);
	UE_LOG(LogTemp,Display,TEXT("[bench] #%d %s"),Stage,*Note);
	return Passed;
}
