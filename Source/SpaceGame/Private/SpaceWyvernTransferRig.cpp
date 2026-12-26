#include "SpaceWyvernTransferRig.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"
#include "SpaceWyvernSecond.h"

namespace
{
	namespace Boarding = wyvern::transfer;

	FVector ToUE(const planet::Vec3d& P) { return FVector(P.x,P.y,P.z); }
	planet::Vec3d ToSeat(const FVector& P) { return {P.X,P.Y,P.Z}; }

	FVector ReleaseCm(const bool bRight, const double Depth)
	{
		return FVector(Boarding::SwitchForwardCm, Boarding::SwitchAcrossCm*(bRight ? 1. : -1.),
			Boarding::SwitchUpCm-Boarding::SwitchTravelCm*Depth);
	}

	void OrientPedal(UStaticMeshComponent& Part, bool bRight, double Demand)
	{
		const auto Boot = Boarding::Rudder(bRight,Demand);
		Part.SetRelativeLocationAndRotation(ToUE(Boot.AnkleCm),FRotator(Boot.Pitch,0.,0.));
	}
}

TSharedPtr<FSpaceWyvernTransfer> FSpaceWyvernTransfer::Build(UStaticMeshComponent& Hull, UStaticMeshComponent& Chair,
	TFunctionRef<UStaticMesh*(const TCHAR*)> Load)
{
	static const bool bOmit = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernTransfer"));
	if (bOmit || !Hull.GetOwner()) { return {}; }

	UStaticMesh* Cap = Load(TEXT("paddle"));
	UStaticMesh* Board = Load(TEXT("pedal"));
	UStaticMesh* Models[] = {Load(TEXT("braces")),Load(TEXT("footwell")),Cap,Cap,Board,Board};
	static_assert(UE_ARRAY_COUNT(Models) == Parts);
	for (auto* Model : Models)
	{
		if (!Model) { return {}; }
	}

	const auto Rig = MakeShared<FSpaceWyvernTransfer>();
	for (int32 I=0; I<Parts; ++I)
	{
		const bool bSwitch = I==PortRelease || I==StarboardRelease;
		auto* Part = NewObject<UStaticMeshComponent>(Hull.GetOwner());
		Part->SetupAttachment(I==PadPair || bSwitch ? &Chair : &Hull);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->bAffectDynamicIndirectLighting = false;
		Part->bAffectDistanceFieldLighting = false;
		Part->SetStaticMesh(Models[I]);
		wyvern2::Inside(Part);
		if (bSwitch)
		{
			Part->SetRelativeLocation(ReleaseCm(I==StarboardRelease,0.));
			for (int32 K=0; K<Part->GetNumMaterials(); ++K)
			{
				const UMaterialInterface* Paint=Part->GetMaterial(K);
				if (Paint && Paint->GetFName()==TEXT("MI_Wyv_Lock"))
				{
					Rig->Lens[I-PortRelease]=Part->CreateDynamicMaterialInstance(K);
					break;
				}
			}
		}
		if (I>=PortPedal) { OrientPedal(*Part,I==StarboardPedal,0.); }
		Part->RegisterComponent();
		Rig->Meshes[I]=Part;
	}
	for (const auto& Lens : Rig->Lens) { wyvern2::Bound(Lens.IsValid(), TEXT("chair release"), TEXT("tag"), TEXT("MI_Wyv_Lock")); }
	static const bool bLights=!FParse::Param(FCommandLine::Get(),TEXT("NoWyvernFootlight"));
	if (bLights)
	{
		// Aim the hooded lamp down and aft. Its falloff covers both
		// pedals at opposite stops without spilling onto the screens.
		Rig->Crossbar.Focus(Hull,{750.,0.,56.},{735.,0.,9.},5.f,89.f,26.f,43.f,.17f,1540.f);
		// The cone from the seat arch covers the bright release tags,
		// runner and the pilot's first step to starboard when leaving.
		Rig->ChairTask.Focus(Hull,{653.,-20.,159.},{643.,56.,63.},11.f,211.f,32.f,56.f,.22f,1170.f);
	}
	Rig->Reset();
	return Rig;
}

void FSpaceWyvernTransfer::Remove()
{
	Crossbar.Remove();
	ChairTask.Remove();
	for (auto& Part : Meshes)
	{
		if (Part.IsValid()) { Part->DestroyComponent(); }
		Part.Reset();
	}
}

void FSpaceWyvernTransfer::Illuminate(const ASpaceShip& Ship,double Dt)
{
	const bool bOn=Ship.IsPowerPlantOnline() && !Ship.IsWrecked() && !Ship.IsHidden();
	const bool bDim=Ship.CabinLightMode()==0;
	const bool bRed=Ship.CabinLightMode()==2 || (Ship.IsAlarmed() && !wyvern2::Calm());
	const bool bBoarding=Ship.PilotChairMoving() || (!Ship.HasPilot() && !Ship.IsRampShut());
	const bool bActive=bOn && (Ship.HasPilot() || bBoarding);
	const FLinearColor Alert(1.f,.216f,.071f);
	Crossbar.Set(bRed ? Alert : FLinearColor(.545f,.823f,1.f),
		!bActive ? 0.f : bRed ? 3190.f : bDim ? 1830.f : 7130.f);
	const double Rise=bBoarding ? 1. : 0.;
	BoardingGain=FMath::FInterpConstantTo(BoardingGain,Rise,Dt,bBoarding ? 3.8 : 1.89);
	const float BoardingFlux=bRed ? 3860.f : bDim ? 1710.f : 9560.f;
	ChairTask.Set(bRed ? Alert : FLinearColor(1.f,.792f,.566f),
		bOn ? BoardingFlux*static_cast<float>(Boarding::Ease(.01,1.,BoardingGain)) : 0.f);
}

const UStaticMeshComponent* FSpaceWyvernTransfer::Paddle(int32 Side) const
{
	return Meshes[PortRelease+Side].Get();
}

const UStaticMeshComponent* FSpaceWyvernTransfer::Pedal(int32 Side) const
{
	return Meshes[PortPedal+Side].Get();
}

void FSpaceWyvernTransfer::Begin(const ASpaceShip& Ship, const ASpaceCharacter& Character, const FVector& EyeM)
{
	const FVector Standing=Ship.ToShipM(Character.GetActorLocation());
	const FQuat Root=Ship.GetActorQuat().Inverse()*Character.GetActorQuat();
	Entry.PivotM=ToSeat(Standing);
	Entry.Facing=Root.Rotator().Yaw;
	Entry.AheadM=FMath::Clamp(FVector::DotProduct(EyeM-Standing,Root.GetForwardVector()),.02,.19);
	Entry.CameraM=FMath::Clamp(EyeM.Z-Standing.Z,.63,.83);
	const auto* Mesh=Character.GetMesh();
	for (int32 I=0; I<2; ++I)
	{
		const bool bRight=I==Boarding::Right;
		const FName Socket=bRight ? TEXT("foot_r") : TEXT("foot_l");
		FVector Heel=Standing+Root.GetRightVector()*(bRight ? .138 : -.138);
		Heel.Z=Boarding::DeckCm*.01;
		if (Mesh && Mesh->DoesSocketExist(Socket))
		{
			const FVector Found=Ship.ToShipM(Mesh->GetSocketLocation(Socket));
			if (FVector::DistSquared(Heel,Found)<.36*.36)
			{
				Heel=Found;
				Heel.Z=FMath::Clamp(Found.Z,Boarding::DeckCm*.01,.218);
			}
		}
		Entry.HeelsM[I]=ToSeat(Heel);
	}
}

void FSpaceWyvernTransfer::CaptureHands(const ASpaceShip& Ship,const ASpaceCharacter& Character)
{
	// Leaving in the middle of a screen reach cancels the action.
	// Preserve the visible wrist pose for the short return movement.
	const auto* Anim=Character.Animation();
	if (!Anim || !Anim->IsShipErgonomicPoseActive()) { return; }
	const auto& Pose=Anim->GetShipErgonomicPose();
	const FTransform& Mount=Ship.GetActorTransform();
	for (int32 I=0; I<2; ++I)
	{
		const auto& Hand=I==0 ? Pose.LeftHandTarget : Pose.RightHandTarget;
		FinishReach[I]=I==0 ? Pose.LeftMfdReachAlpha : Pose.RightMfdReachAlpha;
		if (FinishReach[I]>.001f)
		{
			Releasing[I]=FTransform(Mount.InverseTransformRotation(Hand.Rotation.Quaternion()),
				Mount.InverseTransformPosition(Hand.LocationCm));
		}
	}
}

bool FSpaceWyvernTransfer::Centre(double& Yaw,double& Pitch,double Dt)
{
	if (RecoveryS<=0.)
	{
		if (Pitch>-.26 && Pitch<.975 && FMath::Abs(Yaw)<1.02) { return false; }
		DownAngle=FVector2D(Yaw,Pitch);
	}
	RecoveryS+=Dt;
	const double Back=1.-Boarding::Ease(0.,Boarding::ReturnSeconds(DownAngle.X,DownAngle.Y),RecoveryS);
	Yaw=DownAngle.X*Back;
	Pitch=DownAngle.Y*Back;
	if (Back<=0.) { RecoveryS=0.; }
	return true;
}

void FSpaceWyvernTransfer::Reset()
{
	RecoveryS=0.;
	FinishReach[0]=FinishReach[1]=0.f;
	for (auto& Hand : Hands) { Hand.Cancel(); }
	Cooling={};
	Turning={};
	Governor={};
	Motion={};
	OperatorPose={};
	Position(false);
}

double FSpaceWyvernTransfer::AlignView(const FQuat& From,bool bRising)
{
	const auto Face=From.Rotator();
	Timing.Begin(Face.Yaw,Face.Pitch,Face.Roll,bRising);
	if (!bRising)
	{
		// Unwind on the same side as the eyes, including at the
		// discontinuity in the signed yaw returned by the engine.
		Entry.Facing=Timing.Yaw+FMath::UnwindDegrees(Entry.Facing-Timing.Yaw);
	}
	return Timing.Duration();
}

void FSpaceWyvernTransfer::Advance(double T, double HeightM)
{
	Motion=Timing.At(T);
	OperatorPose=Boarding::Operator(Motion,Entry,HeightM);
}

void FSpaceWyvernTransfer::Position(bool bMoving)
{
	const double Demand=Inputs.Yaw.Position;
	for (int32 I=0; I<2; ++I)
	{
		const bool bRight=I==Boarding::Right;
		if (FMath::Abs(Demand-LastYaw)>.00065 || (Demand==0. && LastYaw!=0.))
		{
			if (auto* Board=Meshes[PortPedal+I].Get()) { OrientPedal(*Board,bRight,Demand); }
		}
		auto* Key=Meshes[PortRelease+I].Get();
		if (!Key) { continue; }
		const double Pressure=bMoving ? Motion.Arm[I].Touch : 0.;
		const int32 Next=FMath::RoundToInt(Pressure*48.);
		if (Next==Setting[I]) { continue; }
		Setting[I]=Next;
		Key->SetRelativeLocation(ReleaseCm(bRight,Pressure));
		if (auto* Stripe=Lens[I].Get())
		{
			const FLinearColor Colour=FMath::Lerp(FLinearColor(.061f,.63f,.91f),FLinearColor(.11f,1.f,.42f),
				static_cast<float>(Pressure));
			Stripe->SetVectorParameterValue(TEXT("EmissiveColor"),Colour);
			Stripe->SetScalarParameterValue(TEXT("EmissiveStrength"),312.f+981.f*static_cast<float>(Pressure));
		}
		const bool bCatch=Pressure>.76;
		if (bCatch && !bHeld[I])
		{
			++Contacts[I];
			SpaceMechAudio::PlayOneShot(Key->GetWorld(),ESpaceMechSound::ElevatorLatch,
				Key->GetComponentLocation(),.124f,bRight ? 1.79f : 1.68f);
		}
		bHeld[I]=bCatch;
	}
	if (FMath::Abs(Demand-LastYaw)>.00065 || Demand==0.) { LastYaw=Demand; }
}

void FSpaceWyvernTransfer::Fit(const ASpaceShip& Ship, USpaceAnimInstance& Anim,
	FSpaceShipErgonomicPoseTarget& Pose, bool bMoving) const
{
	const auto* Chair=Ship.PilotChairMesh();
	if (!Chair) { return; }
	auto& Clip=Anim.PilotChair;
	Clip.bTransfer=true;
	Pose.bPalmFrames=true;
	if (bMoving)
	{
		Pose.LeftMfdReachAlpha=Pose.RightMfdReachAlpha=0.f;
		Clip.Seconds=static_cast<float>(Motion.Seat.ClipSeconds);
		Clip.Weight=static_cast<float>(Motion.Seat.ClipWeight);
		Clip.Sitting=static_cast<float>(Motion.Seat.Sitting);
		Clip.bRising=Motion.Rising;
	}
	const auto& Spindle=Chair->GetComponentTransform();
	for (int32 I=0; I<2; ++I)
	{
		const bool bRight=I==Boarding::Right;
		auto& Foot=bRight ? Pose.RightFootTarget : Pose.LeftFootTarget;
		if (bMoving)
		{
			const auto& Hold=Motion.Arm[I];
			const auto Palm=Boarding::Support(Hold,bRight);
			auto& Hand=bRight ? Pose.RightHandTarget : Pose.LeftHandTarget;
			const FQuat Support=Spindle.GetRotation()*FRotationMatrix::MakeFromXY(
				ToUE(Palm.Along),ToUE(Palm.Across)).ToQuat();
			Hand.LocationCm=FMath::Lerp(Spindle.TransformPosition(ToUE(Palm.WristCm)),Hand.LocationCm,Hold.Grip)
				+Spindle.TransformVectorNoScale(ToUE(Palm.ReachCm));
			Hand.Rotation=FQuat::Slerp(Support,Hand.Rotation.Quaternion(),Hold.Grip).GetNormalized().Rotator();
			Hand.Weight=static_cast<float>(Hold.Brace);
			Clip.Grasp[I]=static_cast<float>(Hold.Close);
			Clip.Armrest[I]=static_cast<float>(Boarding::Armrest(Hold));
			if (Motion.Rising && FinishReach[I]>.001f && Motion.Time<.284)
			{
				const double Alpha=Boarding::Ease(0.,.284,Motion.Time);
				const FTransform Previous=Releasing[I]*Ship.GetActorTransform();
				const auto Offset=Boarding::OpenGripCm(bRight,0.);
				Hand.LocationCm=FMath::Lerp(Previous.GetLocation(),Hand.LocationCm,Alpha)
					+Ship.GetActorQuat().RotateVector(ToUE(Offset))*(4.*Alpha*(1.-Alpha)*FinishReach[I]);
				Hand.Rotation=FQuat::Slerp(Previous.GetRotation(),Hand.Rotation.Quaternion(),Alpha).Rotator();
				(bRight ? Pose.RightMfdReachAlpha : Pose.LeftMfdReachAlpha)=FinishReach[I]*static_cast<float>(1.-Alpha);
			}

			const auto Boot=Boarding::Foot(Motion,Entry,bRight,Inputs.Yaw.Position);
			Foot.LocationCm=Ship.FromShipM(ToUE(Boot.AnkleCm)*.01);
			Foot.Rotation=(Ship.GetActorQuat()*FRotator(Boot.Pitch,Boot.Facing,0.).Quaternion()).Rotator();
			Foot.Weight=Motion.Rising ? 1.f : static_cast<float>(Boarding::Ease(.0,.068,Motion.Time));
		}
		else if (const auto* Board=Pedal(I))
		{
			// Both the foot frame and the board pivot are at the ankle.
			// Read the final transforms, including any origin rebasing.
			Foot.LocationCm=Board->GetComponentLocation();
			Foot.Rotation=Board->GetComponentRotation();
			Foot.Weight=1.f;
		}
	}
}

void FSpaceWyvernTransfer::FHand::Release()
{
	Active={};
	ReturnS=Boarding::Stroke::Retract;
	bApplied=false;
}

void FSpaceWyvernTransfer::FHand::Cancel()
{
	if (Active.Key!=INDEX_NONE && !bApplied) { ++Aborted; }
	if (Waiting.Key!=INDEX_NONE) { ++Aborted; }
	Release();
	Waiting={};
	ReturnS=0.;
}

void ASpaceShip::BeginWyvernContact(int32 Slot,bool bHeld)
{
	auto& Hand=WyvernTransfer->Hands[Slot];
	Hand.Active=Hand.Waiting;
	Hand.Waiting={};
	Hand.ReturnS=0.;
	Hand.bApplied=false;
	const int32 Key=Hand.Active.Key;
	if (wyvern::helm::WindowControl(Key))
	{
		BeginWindowSwitch(Key,bHeld);
		return;
	}
	WindowQueued[Slot]=false;
	TouchedSwitch[Slot]=Key;
	MfdPressSec[Slot]=Boarding::Stroke::Duration-(bHeld ? Boarding::Stroke::Retap : 0.);
}

void ASpaceShip::TapWyvernControl(int32 Key)
{
	if (!WyvernTransfer || !IsValid(Pilot) || !WyvernSwitches.IsValidIndex(Key)
		|| !IsValid(WyvernSwitches[Key]) || !WyvernSwitches[Key]->IsRegistered()) { return; }
	const int32 Slot=wyvern::helm::Display(Key);
	auto* Panel=CockpitMfd(Slot);
	if (!IsValid(Panel) || !Panel->IsRegistered()) { return; }
	auto& Hand=WyvernTransfer->Hands[Slot];
	if (Slot==0 && WyvernTransfer->Governor.Active)
	{
		// A press on the dial uses the same centre. Give the pilot
		// time to clear the selector before reaching for another key.
		WyvernTransfer->Governor.Stop();
		WyvernTransfer->Turning={};
		if (Key!=wyvern::helm::Limit) { Hand.ReturnS=Boarding::Stroke::Retract; }
	}
	// One queued touch per hand. Further clicks cannot pile up
	// a long sequence of commands after the pilot changes focus.
	if (Hand.Waiting.Key!=INDEX_NONE) { return; }
	Hand.Waiting.Key=Key;
	Hand.Waiting.Operator=Pilot.Get();
	Hand.Waiting.Panel=Panel;
	Hand.Waiting.Cap=WyvernSwitches[Key].Get();
	if (Hand.Active.Key==INDEX_NONE && Hand.ReturnS<=0. && MfdPressSec[Slot]<=0.)
	{
		BeginWyvernContact(Slot,false);
	}
}

bool ASpaceShip::CanTouchWyvernPanel(const FCommands& Commands) const
{
	return Planet && IsValid(Pilot) && !Gunner && !IsWrecked() && !bMovingChair && !IsSeatTransitioning()
		&& !bThirdPersonCamera && !bMapOpen && !bTacticalMap && !bHoldDisplays && !IsHidden()
		&& !Commands.bLeave && !Commands.bMap && !Commands.bJump && !Commands.bSwapView && Jump==EJump::None;
}

void ASpaceShip::InspectWyvernDial(const FCommands& Commands)
{
	if (!WyvernTransfer) { return; }
	constexpr int32 Key=wyvern::helm::Limit;
	auto& Wheel=WyvernTransfer->Governor;
	auto& TargetDial=WyvernTransfer->Turning;
	auto& Hand=WyvernTransfer->Hands[0];
	auto* Display=CockpitMfd(0);
	auto* Cap=WyvernSwitches.IsValidIndex(Key) ? WyvernSwitches[Key].Get() : nullptr;
	const bool bFocus=FocusedSwitch==Key && CanTouchWyvernPanel(Commands)
		&& Commands.bLook && !Commands.bPanelClick && IsValid(WyvernFaceplate)
		&& IsValid(Display) && Display->IsRegistered() && IsValid(Cap) && Cap->IsRegistered()
		&& !Hand.Busy() && MfdPressSec[0]<=0.;
	if (!bFocus)
	{
		if (Wheel.Active)
		{
			Hand.ReturnS=Boarding::Stroke::Retract;
			Wheel.Stop();
		}
		TargetDial={};
		return;
	}
	if (!Commands.GovernorStep || (Hand.ReturnS>0. && TouchedSwitch[0]!=Key)) { return; }
	Hand.ReturnS=0.;
	TouchedSwitch[0]=Key;
	TargetDial.Key=Key;
	TargetDial.Operator=Pilot.Get();
	TargetDial.Panel=Display;
	TargetDial.Cap=Cap;
	Wheel.Step(Commands.GovernorStep,LimitDialDeg);
}

void ASpaceShip::StepWyvernControl(FCommands& Commands,double Dt)
{
	if (!WyvernTransfer) { return; }
	const bool bCanAct=CanTouchWyvernPanel(Commands);
	if (WyvernTransfer->Governor.Active)
	{
		auto& Dial=WyvernTransfer->Turning;
		if (!bCanAct || !Commands.bLook || !Dial.Operator.IsValid() || Dial.Operator.Get()!=Pilot.Get()
			|| !Dial.Panel.IsValid() || !Dial.Panel->IsRegistered() || Dial.Panel.Get()!=CockpitMfd(0)
			|| !Dial.Cap.IsValid() || !Dial.Cap->IsRegistered()
			|| !WyvernSwitches.IsValidIndex(Dial.Key) || Dial.Cap.Get()!=WyvernSwitches[Dial.Key].Get())
		{
			WyvernTransfer->Governor.Stop();
			WyvernTransfer->Hands[0].ReturnS=Boarding::Stroke::Retract;
			Dial={};
		}
	}
	if (CoolingTouchSlot!=INDEX_NONE)
	{
		auto& Pending=WyvernTransfer->Cooling;
		const auto* Display=Pending.Panel.Get();
		if (!bCanAct || !Display || !Display->IsRegistered() || !Display->IsPowered()
			|| !Pending.Operator.IsValid() || Pending.Operator.Get()!=Pilot.Get()
			|| Display!=CockpitMfd(CoolingTouchSlot) || !IsPowerPlantOnline() || !IsEnginesOnline()
			|| Display->GetActiveMfdPage()!=ESpaceMfdPage::Heat)
		{
			MfdPressSec[CoolingTouchSlot]=0.;
			Pending={};
			CoolingTouchSlot=INDEX_NONE;
		}
	}
	for (int32 Slot=0; Slot<2; ++Slot)
	{
		auto& Hand=WyvernTransfer->Hands[Slot];
		Hand.ReturnS=FMath::Max(0.,Hand.ReturnS-Dt);
		if (!Hand.Busy()) { continue; }
		const auto Valid=[this,Slot,&Commands](const FSpaceWyvernTransfer::FTap& Tap)
		{
			if (Tap.Key==INDEX_NONE) { return true; }
			const auto* Cap=Tap.Cap.Get();
			const auto* Panel=Tap.Panel.Get();
			if (!Tap.Operator.IsValid() || Tap.Operator.Get()!=Pilot.Get()
				|| !Panel || Panel!=CockpitMfd(Slot) || !Panel->IsRegistered()
				|| !Cap || !Cap->IsRegistered() || !WyvernSwitches.IsValidIndex(Tap.Key)
				|| Cap!=WyvernSwitches[Tap.Key].Get()) { return false; }
			// A direct command on the same function takes priority.
			switch (Tap.Key)
			{
			case wyvern::helm::Start: return !Commands.bRestartPower;
			case wyvern::helm::Ramp: return !Commands.bRamp;
			case wyvern::helm::Gear: return !Commands.bGear;
			case wyvern::helm::Limit: return !Commands.bToggleHold;
			case wyvern::helm::Assist: return !Commands.bDecouple;
			default: return true;
			}
		};
		if (!bCanAct || !Valid(Hand.Active) || !Valid(Hand.Waiting)
			|| (Hand.Active.Key!=INDEX_NONE && TouchedSwitch[Slot]!=Hand.Active.Key))
		{
			if (Hand.Active.Key!=INDEX_NONE)
			{
				// Keep the old reach target while the blend unwinds.
				// Dropping its index now would pull the glove sideways
				// to the last touch UV (or the corner) for one frame.
				MfdPressSec[Slot]=0.;
				WindowQueued[Slot]=false;
			}
			Hand.Cancel();
			continue;
		}
		if (MfdPressSec[Slot]<=0.)
		{
			const bool bRepeat=Hand.Active.Key!=INDEX_NONE && Hand.Waiting.Key==Hand.Active.Key;
			if (Hand.Active.Key!=INDEX_NONE) { Hand.Release(); }
			if (Hand.Waiting.Key!=INDEX_NONE && (bRepeat || Hand.ReturnS<=0.))
			{
				BeginWyvernContact(Slot,bRepeat);
			}
		}
		const int32 Key=Hand.Active.Key;
		if (Key==INDEX_NONE || Hand.bApplied) { continue; }
		const double Before=MfdPressSec[Slot];
		const bool bWindow=wyvern::helm::WindowControl(Key);
		if (bWindow ? !wyvern::helm::WindowStroke::Closes(Key,Before,FMath::Max(0.,Before-Dt))
			: !Boarding::Stroke::Closes(Before,Dt)) { continue; }
		Hand.bApplied=true;
		++Hand.Applied;
		// The filter and heater drive their own moving dial and latch.
		if (bWindow) { continue; }
		PendingSwitch=Key;
		ConsumeWyvernSwitch(Commands);
		SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorLatch,
			Hand.Active.Cap->GetComponentLocation(),.22f,wyvern::helm::Rotary(Key) ? 1.18f : 1.48f);
	}
}
