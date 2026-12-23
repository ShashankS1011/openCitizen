#include "SpacePilotChair.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceMechAudio.h"
#include "SpaceOptions.h"
#include "SpaceShip.h"
#include "SpaceWyvernTransferRig.h"

namespace
{
	bool PilotChairEnabled()
	{
		static const bool bUse = !FParse::Param(FCommandLine::Get(), TEXT("NoWyvernSeatMotion"));
		return bUse;
	}
}

bool ASpaceShip::CanMovePilotChair() const
{
	if (!bWyvernRefit || !WyvernChair || !Pilot || bShell || !PilotChairEnabled()) { return false; }
	const USpaceAnimInstance* Animation = Pilot->Animation();
	return Animation && Animation->HasPilotChairClips();
}

void ASpaceShip::PositionPilotChair()
{
	if (!WyvernChair) { return; }
	const FVector SpindleCm(ChairMotion.X*100., ChairMotion.Y*100., 0.);
	WyvernChair->SetRelativeLocationAndRotation(SpindleCm, FRotator(0., ChairMotion.Yaw, 0.));
	const int32 Light = bMovingChair && ChairMotion.Drive > .003 ? 1 : 0;
	if (Light != ChairLight && ChairIndicator)
	{
		ChairIndicator->SetVectorParameterValue(TEXT("EmissiveColor"),
			Light ? FLinearColor(1.f,.25f,.018f) : FLinearColor(.08f,.91f,.54f));
		ChairIndicator->SetScalarParameterValue(TEXT("EmissiveStrength"), Light ? 1450.f : 780.f);
		ChairLight = Light;
	}
}

void ASpaceShip::ResetPilotChair()
{
	bMovingChair = false;
	if (WyvernTransfer) { WyvernTransfer->Reset(); }
	if (Pilot)
	{
		if (USpaceAnimInstance* Animation = Pilot->Animation()) { Animation->PilotChair = {}; }
	}
	ChairMotion = !Pilot && !bShell && WyvernChair && PilotChairEnabled()
		? wyvern::chair::Sample(0., false) : wyvern::chair::Pose();
	PositionPilotChair();
}

void ASpaceShip::BeginPilotWalkUp(const ASpaceCharacter& Character)
{
	SeatStartBodyM = ToShipM(Character.GetActorLocation());
	SeatStartBodyQuat = GetActorQuat().Inverse()*Character.GetActorQuat();
	FVector BeginEye = Character.InteractionHeadCm();
	FVector Forward = GetActorQuat().UnrotateVector(Character.LookDirection());
	SeatStartFovDeg = FSpaceOptions::Get().View;
	const UCameraComponent* OnFoot = Character.FindComponentByClass<UCameraComponent>();
	if (OnFoot && !Character.bThirdPerson && FVector::DistSquared(OnFoot->GetComponentLocation(),BeginEye)<40.*40.)
	{
		BeginEye = OnFoot->GetComponentLocation();
		Forward = GetActorQuat().UnrotateVector(OnFoot->GetForwardVector());
		SeatStartFovDeg = OnFoot->FieldOfView;
	}
	if (WyvernTransfer) { WyvernTransfer->Begin(*this,Character,ToShipM(BeginEye)); }
	const FQuat ViewInShip = FRotationMatrix::MakeFromXZ(Forward, FVector::UpVector).ToQuat();
	const double Duration=WyvernTransfer ? WyvernTransfer->AlignView(ViewInShip,false) : wyvern::chair::SitSeconds;
	BeginSeatTransition(EShipSeatPhase::EnteringSit, ToShipM(BeginEye), CockpitEyeLocalM(),
		ViewInShip, CockpitViewLocal().GetRotation(), Duration, false);
	Eye->SetFieldOfView(static_cast<float>(SeatStartFovDeg));
	bMovingChair = true;
}

bool ASpaceShip::BeginPilotRise()
{
	if (!CanMovePilotChair() || bThirdPersonCamera || ThirdPersonCameraBlend01 > .12f) { return false; }
	if (WyvernTransfer) { WyvernTransfer->CaptureHands(*this,*Pilot); }
	ResetCockpitInput();
	const FTransform Start = Eye->GetRelativeTransform();
	SeatStartFovDeg = Eye->FieldOfView;
	const auto End = wyvern::chair::Sample(wyvern::chair::RiseSeconds, true);
	const FQuat Turn = FRotator(0.,End.EyeYaw,0.).Quaternion();
	const FVector Stand = FVector(End.X,End.Y,1.60)+FRotator(0.,End.Yaw,0.).Vector()*End.BodyForward+Turn.GetForwardVector()*.09;
	const double Duration=WyvernTransfer ? WyvernTransfer->AlignView(Start.GetRotation(),true) : wyvern::chair::RiseSeconds;
	BeginSeatTransition(EShipSeatPhase::ExitingStand, Start.GetLocation()*.01, Stand, Start.GetRotation(), Turn,
		Duration, false);
	bMovingChair = true;
	return true;
}

void ASpaceShip::StepPilotChair()
{
	if (!Pilot || !WyvernChair) { ResetPilotChair(); return; }
	const bool bRising = SeatPhase == EShipSeatPhase::ExitingStand;
	const double PreviousDrive = ChairMotion.Drive;
	const double Height = Pilot->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*.01;
	if (WyvernTransfer)
	{
		WyvernTransfer->Advance(SeatPhaseClock,Height);
		ChairMotion = WyvernTransfer->Motion.Seat;
	}
	else { ChairMotion = wyvern::chair::Sample(SeatPhaseClock, bRising); }
	PositionPilotChair();
	const wyvern::chair::Pose& P = ChairMotion;
	if (PreviousDrive < .001 && P.Drive >= .001)
	{
		SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ElevatorLatch, WyvernChair->GetComponentLocation(), .32f, 1.22f);
	}
	else if (PreviousDrive >= .001 && P.Drive < .001)
	{
		SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ShipGearLock, WyvernChair->GetComponentLocation(), .28f, 1.42f);
	}

	if (WyvernTransfer)
	{
		const auto& Body=WyvernTransfer->OperatorPose;
		const auto& Action=WyvernTransfer->Motion;
		const auto& Pivot=Body.PivotM;
		const FRotator Facing(0.,Body.Facing,0.);
		Pilot->GetRootComponent()->SetRelativeLocationAndRotation(FVector(Pivot.x,Pivot.y,Pivot.z)*100.,Facing);

		// Carry forward the actual offset from the on-foot view. The
		// root is already moving so blend only that small discrepancy.
		const auto Point=wyvern::transfer::EyeM(Action,Body,WyvernTransfer->Entry,CockpitEyeLocalM().Z);
		const FVector Goal(Point.x,Point.y,Point.z);
		const auto Start=WyvernTransfer->Timing.At(0.);
		const auto At=wyvern::transfer::Operator(Start,WyvernTransfer->Entry,Height);
		const auto Origin=wyvern::transfer::EyeM(Start,At,WyvernTransfer->Entry,CockpitEyeLocalM().Z);
		const FVector Error=SeatStartEyeM-FVector(Origin.x,Origin.y,Origin.z);
		const double Settle=wyvern::chair::Ease(0.,(bRising ? .38 : .49)+.43*WyvernTransfer->Timing.Extra,SeatPhaseClock);
		const FQuat Look=FRotator(P.EyePitch,P.EyeYaw,Action.Look.Roll).Quaternion();
		Eye->SetRelativeLocationAndRotation((Goal+Error*(1.-Settle))*100.,Look);
	}
	else
	{
		const FVector LocalSeat(P.X,P.Y,Height);
		const FVector Body = LocalSeat + FRotator(0.,P.Yaw,0.).Vector()*P.BodyForward;
		const FQuat BodyRotation = FRotator(0.,P.BodyYaw,0.).Quaternion();
		const FVector Pivot = FMath::Lerp(SeatStartBodyM,Body,P.BodyAlign);
		const FQuat Facing = FQuat::Slerp(SeatStartBodyQuat,BodyRotation,P.BodyAlign).GetNormalized();
		Pilot->GetRootComponent()->SetRelativeLocationAndRotation(Pivot*100., Facing);

		// Follow the head in ship space without transferring retargeting noise
		// to the view. Look a little ahead of the chair while it swings.
		const double Settle = wyvern::chair::Ease(0., bRising ? .34 : .425, SeatPhaseClock);
		const FQuat Look = FRotator(P.EyePitch, P.EyeYaw, 0.).Quaternion();
		const double StandingZ = Height + .684;
		const double EyeZ = FMath::Lerp(StandingZ, CockpitEyeLocalM().Z, P.Sitting)-P.EyeDip;
		const FVector EyeM = FVector(Pivot.X, Pivot.Y, EyeZ)
			+ FRotator(0.,P.EyeYaw,0.).Vector()*FMath::Lerp(.09,wyvern::chair::EyeAhead,P.Sitting);
		Eye->SetRelativeLocationAndRotation(FMath::Lerp(SeatStartEyeM,EyeM,Settle)*100.,
			FQuat::Slerp(SeatStartQuat,Look,Settle).GetNormalized());
	}
	if (SeatPhaseClock >= SeatPhaseDuration)
	{
		if (bRising)
		{
			UnseatPilot();
		}
		else
		{
			SeatPhase = EShipSeatPhase::Seated;
			ResetPilotChair();
		}
	}
}

void ASpaceShip::SupportPilotHands(USpaceAnimInstance& Anim, FSpaceShipErgonomicPoseTarget& Pose) const
{
	if (!WyvernChair) { return; }
	const wyvern::chair::Pose& P = ChairMotion;
	auto& Clip = Anim.PilotChair;
	Clip.Seconds = static_cast<float>(P.ClipSeconds);
	Clip.Weight = static_cast<float>(P.ClipWeight);
	Clip.Sitting = static_cast<float>(P.Sitting);
	Clip.bRising = SeatPhase == EShipSeatPhase::ExitingStand;
	const FTransform& Spindle = WyvernChair->GetComponentTransform();
	Pose.bPalmFrames = true;
	Pose.LeftMfdReachAlpha = Pose.RightMfdReachAlpha = 0.f;
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const double Sign = Side == 0 ? -1. : 1.;
		const double OnGrip = P.Grasp[Side];
		const double Arc = 4.*OnGrip*(1.-OnGrip);
		Clip.Grasp[Side] = static_cast<float>(wyvern::chair::Ease(.48,1.,OnGrip));
		auto& Hand = Side == 0 ? Pose.LeftHandTarget : Pose.RightHandTarget;
		// Rest a palm on each upholstered pad before taking hold of the
		// stick and throttle, left hand slightly later than the right.
		const FVector PadCm(-5.4, Sign*33.6, 74.85);
		const FQuat Flat = Spindle.GetRotation() * FRotationMatrix::MakeFromXY(
			FVector(1., -.11*Sign, -.11), FVector::RightVector).ToQuat();
		const FVector ReachCm = Spindle.TransformVectorNoScale(FVector(0.,-Sign*3.,8.5))*Arc;
		Hand.LocationCm = FMath::Lerp(Spindle.TransformPosition(PadCm),Hand.LocationCm,OnGrip) + ReachCm;
		Hand.Rotation = FQuat::Slerp(Flat, Hand.Rotation.Quaternion(), OnGrip).GetNormalized().Rotator();
		Hand.Weight = static_cast<float>(P.Hands);

		// Lift heels off the pedals before translating. Both soles clear
		// the front edge of the carriage and neither boot sweeps the dash.
		auto& Foot = Side == 0 ? Pose.LeftFootTarget : Pose.RightFootTarget;
		const FVector TuckCm(34.2,Sign*12.5,17.5);
		Foot.LocationCm = FMath::Lerp(Spindle.TransformPosition(TuckCm),Foot.LocationCm,P.Pedals);
		Foot.Weight = static_cast<float>(P.Tucked);
	}
}
