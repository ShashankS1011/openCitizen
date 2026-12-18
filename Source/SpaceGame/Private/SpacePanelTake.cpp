#include "SpacePanelTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

bool FSpacePanelTake::Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& At, FVector& Heading)
{
	*this = {};
	Stage = Id;
	Walker.StowReceiver();
	Walker.StowDrink();
	Walker.Hold(ESpaceItem::Hands);
	const auto& Cars = Site.Elevators();
	const int32 Lift = Cars.IndexOfByPredicate([](const auto& E) { return E.ShaftId==TEXT("bldg_00272_elev_0"); });
	if (!Cars.IsValidIndex(Lift) || Cars[Lift].Stops.Num()<2) { return false; }
	const bool Cabin=Id==287;
	using EMount=ASpaceSite::FSiteTerminalMount::EKind;
	const auto* Mount = Site.TerminalMounts().FindByPredicate([=](const auto& Item)
	{
		return Item.TargetIndex==Lift && (Cabin ? Item.Kind==EMount::ElevatorCab
			: Item.Kind==EMount::ElevatorCall && Item.StopIndex==0);
	});
	if (!Mount) { return false; }
	const FTransform Frame=Mount->LocalTransformCm * Site.GetActorTransform();
	for (USpaceDiegeticScreenComponent* Display : Site.GetDiegeticTerminals())
	{
		if (!IsValid(Display)) { continue; }
		// The cab may have moved since the last visitor called it.
		if (Cabin ? Display->ScreenKind()==ESpaceDiegeticScreenKind::ElevatorCab &&
				Display->GetAttachParent()==Cars[Lift].CabMesh.Get()
			: Display->ScreenKind()==ESpaceDiegeticScreenKind::ElevatorCall &&
				FVector::DistSquared(Display->GetComponentLocation(),Frame.GetLocation())<4.)
		{
			Screen=Display;
			break;
		}
	}
	if (!Screen.IsValid()) { return false; }
	// The outside plate sits next to a wall. Use the clear side of the
	// landing, then reach across to the street key inside the actual car.
	const FTransform Face=Screen->GetComponentTransform();
	Aim=Cabin ? FVector2D(.26,.304) : FVector2D(.57,.614);
	const double Across=Cabin ? -8. : 25.;
	At=Face.TransformPosition(FVector(53.,Across,-138.));
	Heading=Face.TransformVectorNoScale(FVector(-53.,Cabin ? 17.6 : -27.24,0.)).GetSafeNormal();
	Site.UpdateCityInteriorStreaming(At);
	return true;
}

void FSpacePanelTake::Step(ASpaceCharacter& Walker, ACameraActor& Camera, bool& External,
	const FString& Folder, double Dt, bool Record)
{
	ASpaceCharacter::FCommands Input;
	Walker.Script=Input;
	if (Done()) { return; }
	auto* Plate = Screen.Get();
	if (!Plate || !Plate->IsRegistered()) { Failure=TEXT("missing call plate"); return; }
	const FTransform& Glass = Plate->GetComponentTransform();
	const FVector2D Size = Plate->PhysicalSizeCm();
	const auto Point = [&](FVector2D UV)
	{
		return Glass.TransformPosition(FVector(0.,(.5-UV.X)*Size.X,(.5-UV.Y)*Size.Y));
	};
	const FVector Target = Point(Aim);
	const FVector Up = Walker.GetActorUpVector();
	const FVector Look = FVector::VectorPlaneProject(Walker.LookDirection(),Up).GetSafeNormal();
	const FVector Ray = (Target-Walker.InteractionHeadCm()).GetSafeNormal();
	const double Yaw = FMath::Atan2(Up.Cross(Look).Dot(Ray),Look.Dot(Ray));
	const double Pitch = FMath::Asin(FMath::Clamp(Up.Dot(Ray),-1.,1.))-Walker.LookPitchRad();
	Input.YawRad = FMath::Clamp(Yaw,-Dt*2.5,Dt*2.5);
	Input.PitchRad = FMath::Clamp(Pitch,-Dt*2.5,Dt*2.5);
	if (Stage==287)
	{
		const FVector Lens = Glass.TransformPosition(FVector(55.,76.,17.));
		const FVector Focal = Target + Glass.GetUnitAxis(EAxis::X)*23. - Up*5.;
		Camera.SetActorLocationAndRotation(Lens,FRotationMatrix::MakeFromXZ(Focal-Lens,Up).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(60.f);
		if (auto* PC = Cast<APlayerController>(Walker.GetController()); PC && !External)
		{
			PC->SetViewTarget(&Camera);
			Walker.SetPilotHeadHidden(false);
			External = true;
		}
	}
	if (!Record) { Walker.Script=Input; return; }
	Time+=Dt;
	if (ClickedAt<0.)
	{
		const bool Focused = Walker.FocusedScreen.Get()==Plate &&
			Plate->HoveredButtonId()==(Stage==287 ? TEXT("elev_floor_0") : TEXT("elev_call_cab"));
		if (Time>.49 && Focused && FMath::Abs(Pitch)<.013 && FMath::Abs(Yaw)<.013)
		{
			Hit = Walker.FocusedScreenUV;
			Input.bUse=true;
			ClickedAt=Time;
		}
		else if (Time>2.6) { Failure=TEXT("no call under reticle"); }
		Walker.Script=Input;
		return;
	}
	Walker.Script=Input;
	const auto* Mesh = Walker.GetMesh();
	const auto* Pose = Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
	if (Pose && Walker.TouchedPanel.Get()==Plate && Walker.PanelStroke.Active())
	{
		const auto& Cue = Pose->Panel.Touch;
		Active = true;
		Right = Walker.PanelStroke.Start.Right;
		PeakReach = FMath::Max(PeakReach,Cue.Reach);
		const auto Joint = [&](const TCHAR* Name) { return Mesh->GetSocketLocation(FName(Name)); };
		const FVector End = Joint(Right ? TEXT("index_03_r") : TEXT("index_03_l"));
		const FVector Bend = Joint(Right ? TEXT("index_02_r") : TEXT("index_02_l"));
		const FVector Wrist = Joint(Right ? TEXT("hand_r") : TEXT("hand_l"));
		const FVector Middle = Joint(Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		const double Radius = 2.60 * FVector::Dist(Middle,Wrist)/8.64;
		const FVector Tip = End+(End-Bend).GetSafeNormal()*Radius;
		const FVector Delta = Tip-Point(Hit);
		Deepest = FMath::Min(Deepest,Delta.Dot(Glass.GetUnitAxis(EAxis::X)));
		if (!Last.IsZero() && Dt>.001) { PeakSpeed=FMath::Max(PeakSpeed,FVector::Distance(Last,Wrist)/Dt); }
		Last = Wrist;
		if (Cue.Press>.85 && Cue.Weight>.99)
		{
			++Frames;
			Closest = FMath::Min(Closest,Delta.Size());
			if (!Captured && Delta.Size()<.8 && !FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(Folder / FString::Printf(TEXT("touch_%d.png"),Stage),true,false);
				Captured=true;
			}
		}
	}
	if (Time-ClickedAt>1.45)
	{
		Finished = Active && !Walker.PanelStroke.Active() && Pose && Pose->Panel.Touch.Weight<.001;
		if (!Finished) { Failure=TEXT("no complete arm cycle"); }
		Walker.Script = ASpaceCharacter::FCommands();
	}
}

bool FSpacePanelTake::Report(FString& Note) const
{
	const bool Pass = Finished && Failure.IsEmpty() && Right==(Stage==286) && Frames>0 && Closest<.85 && Deepest>-.75;
	Note = FString::Printf(TEXT("touch=%d hand=%s hit=%.2f/%.2f contact=%.2fcm depth=%.2fcm samples=%d arm=%.2f peak=%.0fcm/s %s"),
		Pass, Right ? TEXT("right") : TEXT("left"), Hit.X, Hit.Y, Closest, Deepest, Frames, PeakReach, PeakSpeed,*Failure);
	return Pass;
}
