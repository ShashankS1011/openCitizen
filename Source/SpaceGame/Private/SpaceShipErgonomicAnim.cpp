#include "SpaceShipErgonomicAnim.h"

namespace
{
	constexpr float TwoPiRad = 2.0f * PI;

	float SanitizeFinite(const float Value, const float Fallback = 0.0f)
	{
		return FMath::IsFinite(Value) ? Value : Fallback;
	}

	FVector SanitizeFiniteVector(const FVector& Vec)
	{
		return FVector(
			FMath::IsFinite(Vec.X) ? Vec.X : 0.0,
			FMath::IsFinite(Vec.Y) ? Vec.Y : 0.0,
			FMath::IsFinite(Vec.Z) ? Vec.Z : 0.0);
	}

	float SoftSaturate(const float Value, const float MaxAbs, const float Knee)
	{
		const float SafeVal = SanitizeFinite(Value, 0.0f);
		const float SafeKnee = FMath::Max(Knee, KINDA_SMALL_NUMBER);
		return MaxAbs * (SafeVal / (FMath::Abs(SafeVal) + SafeKnee));
	}

	float ComputeBreathPitchDeg(const float TimeSec, const float PeriodSec, const float AmplitudeDeg)
	{
		const float SafeTime = SanitizeFinite(TimeSec, 0.0f);
		const float SafePeriod = FMath::Max(PeriodSec, 0.5f);
		const float PhaseRad = FMath::Fmod(SafeTime, SafePeriod) * (TwoPiRad / SafePeriod);
		return AmplitudeDeg * FMath::Sin(PhaseRad);
	}

	float WrapPhaseTwoPi(const float RawPhaseRad)
	{
		const float SafePhase = SanitizeFinite(RawPhaseRad, 0.0f);
		float Wrapped = FMath::Fmod(SafePhase, TwoPiRad);
		if (Wrapped < 0.0f)
		{
			Wrapped += TwoPiRad;
		}
		return Wrapped;
	}

	FSpaceErgonomicEffectorTarget TransformEffectorToWorld(
		const FSpaceErgonomicEffectorTarget& LocalEff,
		const FTransform& StationWorldTransform)
	{
		FSpaceErgonomicEffectorTarget WorldEff;
		WorldEff.LocationCm = StationWorldTransform.TransformPosition(LocalEff.LocationCm);
		WorldEff.Rotation = StationWorldTransform.TransformRotation(LocalEff.Rotation.Quaternion()).Rotator();
		WorldEff.Weight = LocalEff.Weight;
		return WorldEff;
	}
}

void FSpaceShipErgonomicSolver::ResetBlendState()
{
	LeftMfdProgress = 0.0f;
	RightMfdProgress = 0.0f;
	OverheadProgress = 0.0f;
}

float FSpaceShipErgonomicSolver::AdvanceReachProgress(
	const float CurrentProgress,
	const bool bTargetActive,
	const float DeltaTimeSec)
{
	const float Target = bTargetActive ? 1.0f : 0.0f;
	if (!FMath::IsFinite(DeltaTimeSec) || DeltaTimeSec <= 0.0f)
	{
		return Target;
	}

	const float MaxStep = SpaceShipErgonomicConstants::MfdReachBlendSpeedPerSec * DeltaTimeSec;
	const float Delta = Target - CurrentProgress;
	if (FMath::Abs(Delta) <= MaxStep)
	{
		return Target;
	}
	return FMath::Clamp(CurrentProgress + FMath::Sign(Delta) * MaxStep, 0.0f, 1.0f);
}

float FSpaceShipErgonomicSolver::SmoothStep01(const float Value)
{
	const float T = FMath::Clamp(SanitizeFinite(Value, 0.0f), 0.0f, 1.0f);
	return T * T * (3.0f - 2.0f * T);
}

FSpaceErgonomicEffectorTarget FSpaceShipErgonomicSolver::BlendReachEffector(
	const FSpaceErgonomicEffectorTarget& BaseTarget,
	const FVector& ReachLocationCm,
	const FRotator& ReachRotation,
	const float SmoothAlpha,
	const float ArcLiftZCm)
{
	const float Alpha = FMath::Clamp(SmoothAlpha, 0.0f, 1.0f);
	if (Alpha <= KINDA_SMALL_NUMBER)
	{
		return BaseTarget;
	}

	FSpaceErgonomicEffectorTarget OutTarget;
	const FVector LinearPos = FMath::Lerp(BaseTarget.LocationCm, ReachLocationCm, static_cast<double>(Alpha));
	const double ArcLift = static_cast<double>(ArcLiftZCm * FMath::Sin(PI * Alpha));
	OutTarget.LocationCm = LinearPos + FVector(0.0, 0.0, ArcLift);
	OutTarget.Rotation = FQuat::Slerp(BaseTarget.Rotation.Quaternion(), ReachRotation.Quaternion(), Alpha).Rotator();
	OutTarget.Weight = FMath::Lerp(BaseTarget.Weight, 1.0f, Alpha);
	return OutTarget;
}

FVector FSpaceShipErgonomicSolver::GetHotasStickPivotLocalCm()
{
	return FVector(
		static_cast<double>(SpaceShipErgonomicConstants::RightStickNeutralXCm),
		static_cast<double>(SpaceShipErgonomicConstants::RightStickNeutralYCm),
		static_cast<double>(SpaceShipErgonomicConstants::RightStickNeutralZCm - SpaceShipErgonomicConstants::HotasStickArmLengthCm));
}

FVector FSpaceShipErgonomicSolver::GetCockpitMfdTouchLocalCm(const bool bRightMfd)
{
	if (bRightMfd)
	{
		return FVector(
			static_cast<double>(SpaceShipErgonomicConstants::MfdRightTouchXCm),
			static_cast<double>(SpaceShipErgonomicConstants::MfdRightTouchYCm),
			static_cast<double>(SpaceShipErgonomicConstants::MfdRightTouchZCm));
	}
	return FVector(
		static_cast<double>(SpaceShipErgonomicConstants::MfdLeftTouchXCm),
		static_cast<double>(SpaceShipErgonomicConstants::MfdLeftTouchYCm),
		static_cast<double>(SpaceShipErgonomicConstants::MfdLeftTouchZCm));
}

FVector FSpaceShipErgonomicSolver::GetOverheadToggleLocalCm()
{
	return FVector(
		static_cast<double>(SpaceShipErgonomicConstants::OverheadToggleXCm),
		static_cast<double>(SpaceShipErgonomicConstants::OverheadToggleYCm),
		static_cast<double>(SpaceShipErgonomicConstants::OverheadToggleZCm));
}

FSpaceErgonomicEffectorTarget FSpaceShipErgonomicSolver::ComputeHotasStickTargetLocal(
	const float Pitch,
	const float Roll)
{
	const float ClampedPitch = FMath::Clamp(SanitizeFinite(Pitch, 0.0f), -1.0f, 1.0f);
	const float ClampedRoll = FMath::Clamp(SanitizeFinite(Roll, 0.0f), -1.0f, 1.0f);

	const float StickPitchDeg = ClampedPitch * SpaceShipErgonomicConstants::HotasStickMaxPitchDeg;
	const float StickRollDeg = ClampedRoll * SpaceShipErgonomicConstants::HotasStickMaxRollDeg;
	const float PitchRad = FMath::DegreesToRadians(StickPitchDeg);
	const float RollRad = FMath::DegreesToRadians(StickRollDeg);

	// Exact unit spherical shaft direction around gimbal pivot:
	//   Pitch > 0 (pull back / nose up) tilts grip aft (-X).
	//   Roll  > 0 (bank right / starboard) tilts grip right (+Y).
	const float SinP = FMath::Sin(PitchRad);
	const float CosP = FMath::Cos(PitchRad);
	const float SinR = FMath::Sin(RollRad);
	const float CosR = FMath::Cos(RollRad);

	const FVector ShaftDir(
		static_cast<double>(-SinP),
		static_cast<double>(CosP * SinR),
		static_cast<double>(CosP * CosR));

	const FVector PivotCm = GetHotasStickPivotLocalCm();
	const double ArmLenCm = static_cast<double>(SpaceShipErgonomicConstants::HotasStickArmLengthCm);

	FSpaceErgonomicEffectorTarget Target;
	Target.LocationCm = PivotCm + ShaftDir * ArmLenCm;
	Target.Rotation = FRotator(StickPitchDeg, 0.0f, StickRollDeg);
	Target.Weight = 1.0f;
	return Target;
}

FSpaceErgonomicEffectorTarget FSpaceShipErgonomicSolver::ComputeHotasThrottleTargetLocal(const float Throttle)
{
	const float ClampedThrottle = FMath::Clamp(SanitizeFinite(Throttle, 0.5f), 0.0f, 1.0f);
	const float CenteredThrottle = ClampedThrottle - 0.5f; // [-0.5 .. +0.5]
	const float TravelOffsetXCm = CenteredThrottle * SpaceShipErgonomicConstants::HotasThrottleTravelCm;

	// Subtle quadrant arc lift (peak at neutral 0.5 detent, gentle drop at extreme aft/forward stops).
	const float ArcDropZCm = -1.2f * (CenteredThrottle * CenteredThrottle * 4.0f);
	const float WristPitchDeg = -CenteredThrottle * 24.0f;

	FSpaceErgonomicEffectorTarget Target;
	Target.LocationCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::LeftThrottleNeutralXCm + TravelOffsetXCm),
		static_cast<double>(SpaceShipErgonomicConstants::LeftThrottleNeutralYCm),
		static_cast<double>(SpaceShipErgonomicConstants::LeftThrottleNeutralZCm + ArcDropZCm));
	Target.Rotation = FRotator(WristPitchDeg, 0.0f, 0.0f);
	Target.Weight = 1.0f;
	return Target;
}

void FSpaceShipErgonomicSolver::ComputeRudderPedalTargetsLocal(
	const float Yaw,
	FSpaceErgonomicEffectorTarget& OutLeftFoot,
	FSpaceErgonomicEffectorTarget& OutRightFoot)
{
	const float ClampedYaw = FMath::Clamp(SanitizeFinite(Yaw, 0.0f), -1.0f, 1.0f);
	const float YawOffsetCm = ClampedYaw * SpaceShipErgonomicConstants::FootPedalMaxYawTravelCm;

	// Positive yaw pushes starboard (right) rudder pedal forward (+X) and pulls port (left) pedal aft (-X).
	OutLeftFoot.LocationCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterXCm - YawOffsetCm),
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterYCm - SpaceShipErgonomicConstants::FootPedalHalfStanceYCm),
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterZCm));
	OutLeftFoot.Rotation = FRotator(-12.0f + ClampedYaw * 8.0f, 0.0f, 0.0f);
	OutLeftFoot.Weight = 1.0f;

	OutRightFoot.LocationCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterXCm + YawOffsetCm),
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterYCm + SpaceShipErgonomicConstants::FootPedalHalfStanceYCm),
		static_cast<double>(SpaceShipErgonomicConstants::FootPedalCenterZCm));
	OutRightFoot.Rotation = FRotator(-12.0f - ClampedYaw * 8.0f, 0.0f, 0.0f);
	OutRightFoot.Weight = 1.0f;
}

void FSpaceShipErgonomicSolver::EvaluatePilotHotas(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	const float ClampedPitch = FMath::Clamp(SanitizeFinite(Inputs.Pitch, 0.0f), -1.0f, 1.0f);
	const float ClampedRoll = FMath::Clamp(SanitizeFinite(Inputs.Roll, 0.0f), -1.0f, 1.0f);
	const float ClampedYaw = FMath::Clamp(SanitizeFinite(Inputs.Yaw, 0.0f), -1.0f, 1.0f);

	OutPose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::SeatPanZCm));
	OutPose.PelvisRotationLocal = FRotator(SpaceShipErgonomicConstants::SeatRakeDeg, 0.0f, 0.0f);
	OutPose.HeadAnchorCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeXCm),
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeYCm),
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeZCm));

	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(
		Inputs.TimeSec,
		SpaceShipErgonomicConstants::SeatedBreathPeriodSec,
		0.85f);
	OutPose.SpineCounterLeanRollDeg = -ClampedRoll * SpaceShipErgonomicConstants::BankTorsoCounterLeanDeg;

	const float LeftMfdAlpha = SmoothStep01(LeftMfdProgress);
	const float RightMfdAlpha = SmoothStep01(RightMfdProgress);
	const float OverheadAlpha = SmoothStep01(OverheadProgress);
	OutPose.LeftMfdReachAlpha = LeftMfdAlpha;
	OutPose.RightMfdReachAlpha = RightMfdAlpha;
	OutPose.OverheadReachAlpha = OverheadAlpha;

	// Left hand: HOTAS throttle slider blending smoothly to port MFD0 touchscreen.
	const FSpaceErgonomicEffectorTarget ThrottleTarget = ComputeHotasThrottleTargetLocal(Inputs.Throttle);
	const FVector Mfd0PosCm = GetCockpitMfdTouchLocalCm(false);
	const FRotator Mfd0HandRot(18.0f, -18.0f, 0.0f);
	OutPose.LeftHandTarget = BlendReachEffector(ThrottleTarget, Mfd0PosCm, Mfd0HandRot, LeftMfdAlpha, 4.5f);

	// Right hand: HOTAS flight stick arc blending smoothly to starboard MFD1 or overhead breaker panel.
	const FSpaceErgonomicEffectorTarget StickTarget = ComputeHotasStickTargetLocal(ClampedPitch, ClampedRoll);
	const FVector Mfd1PosCm = GetCockpitMfdTouchLocalCm(true);
	const FRotator Mfd1HandRot(18.0f, 18.0f, 0.0f);
	FSpaceErgonomicEffectorTarget RightBlended = BlendReachEffector(StickTarget, Mfd1PosCm, Mfd1HandRot, RightMfdAlpha, 4.5f);

	const FVector OverheadPosCm = GetOverheadToggleLocalCm();
	const FRotator OverheadHandRot(55.0f, 10.0f, 0.0f);
	OutPose.RightHandTarget = BlendReachEffector(RightBlended, OverheadPosCm, OverheadHandRot, OverheadAlpha, 6.0f);

	// Feet: oppositional rudder pedals.
	ComputeRudderPedalTargetsLocal(ClampedYaw, OutPose.LeftFootTarget, OutPose.RightFootTarget);

	// Head look target: forward canopy sightline anticipating bank/pitch turns, glancing smoothly at active MFD/overhead.
	const FVector CanopyLookCm = OutPose.HeadAnchorCm + FVector(
		1200.0,
		static_cast<double>(ClampedRoll * 260.0f + ClampedYaw * 160.0f),
		static_cast<double>(ClampedPitch * 220.0f));

	FVector ActiveLookCm = CanopyLookCm;
	const float LeftLookWeight = LeftMfdAlpha * 0.85f;
	const float RightLookWeight = RightMfdAlpha * 0.85f;
	const float OverheadLookWeight = OverheadAlpha * 0.90f;
	if (OverheadLookWeight >= RightLookWeight && OverheadLookWeight >= LeftLookWeight && OverheadLookWeight > KINDA_SMALL_NUMBER)
	{
		ActiveLookCm = FMath::Lerp(CanopyLookCm, OverheadPosCm, static_cast<double>(OverheadLookWeight));
	}
	else if (RightLookWeight >= LeftLookWeight && RightLookWeight > KINDA_SMALL_NUMBER)
	{
		ActiveLookCm = FMath::Lerp(CanopyLookCm, Mfd1PosCm, static_cast<double>(RightLookWeight));
	}
	else if (LeftLookWeight > KINDA_SMALL_NUMBER)
	{
		ActiveLookCm = FMath::Lerp(CanopyLookCm, Mfd0PosCm, static_cast<double>(LeftLookWeight));
	}
	OutPose.HeadLookTarget = ActiveLookCm;

	// Subtle G-force head tilt: leans slightly into turn roll & resists pitch acceleration.
	OutPose.HeadTiltOffset = FRotator(-ClampedPitch * 4.5f, ClampedYaw * 4.0f, ClampedRoll * 6.5f);

	// Finger grip presets.
	OutPose.LeftHandGripPreset = (LeftMfdAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::ThrottlePalmGrip;
	OutPose.RightHandGripPreset = (RightMfdAlpha > 0.5f || OverheadAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::HotasTriggerGrip;

	if (OverheadAlpha > 0.5f || RightMfdAlpha > 0.5f || LeftMfdAlpha > 0.5f)
	{
		OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::MfdIndexPoint;
	}
	else
	{
		OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::HotasTriggerGrip;
	}
}

void FSpaceShipErgonomicSolver::EvaluateCopilotMfdOps(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	OutPose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::SeatPanZCm));
	OutPose.PelvisRotationLocal = FRotator(SpaceShipErgonomicConstants::SeatRakeDeg, 0.0f, 0.0f);
	OutPose.HeadAnchorCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeXCm),
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeYCm),
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeZCm));

	const float SafeTime = SanitizeFinite(Inputs.TimeSec, 0.0f);
	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(SafeTime, SpaceShipErgonomicConstants::SeatedBreathPeriodSec, 0.8f);

	const float LeftMfdAlpha = SmoothStep01(LeftMfdProgress);
	const float RightMfdAlpha = SmoothStep01(RightMfdProgress);
	const float OverheadAlpha = SmoothStep01(OverheadProgress);
	OutPose.LeftMfdReachAlpha = LeftMfdAlpha;
	OutPose.RightMfdReachAlpha = RightMfdAlpha;
	OutPose.OverheadReachAlpha = OverheadAlpha;

	// Resting hands on ops console deck with subtle living micro-motion.
	const double TypeBobL = static_cast<double>(0.8f * FMath::Sin(SafeTime * 3.1f));
	const double TypeBobR = static_cast<double>(0.8f * FMath::Sin(SafeTime * 3.1f + 1.4f));

	FSpaceErgonomicEffectorTarget BaseLeft;
	BaseLeft.LocationCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedHandXCm),
		static_cast<double>(-SpaceShipErgonomicConstants::EngineeringSeatedHandYCm),
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedHandZCm) + TypeBobL);
	BaseLeft.Rotation = FRotator(-15.0f, -6.0f, 0.0f);
	BaseLeft.Weight = 1.0f;

	FSpaceErgonomicEffectorTarget BaseRight;
	BaseRight.LocationCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedHandXCm),
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedHandYCm),
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedHandZCm) + TypeBobR);
	BaseRight.Rotation = FRotator(-15.0f, 6.0f, 0.0f);
	BaseRight.Weight = 1.0f;

	const FVector Mfd0PosCm = GetCockpitMfdTouchLocalCm(false);
	const FVector Mfd1PosCm = GetCockpitMfdTouchLocalCm(true);
	const FVector OverheadPosCm = GetOverheadToggleLocalCm();

	OutPose.LeftHandTarget = BlendReachEffector(BaseLeft, Mfd0PosCm, FRotator(18.0f, -18.0f, 0.0f), LeftMfdAlpha, 4.0f);
	FSpaceErgonomicEffectorTarget RightBlended = BlendReachEffector(BaseRight, Mfd1PosCm, FRotator(18.0f, 18.0f, 0.0f), RightMfdAlpha, 4.0f);
	OutPose.RightHandTarget = BlendReachEffector(RightBlended, OverheadPosCm, FRotator(55.0f, 10.0f, 0.0f), OverheadAlpha, 6.0f);

	ComputeRudderPedalTargetsLocal(0.0f, OutPose.LeftFootTarget, OutPose.RightFootTarget);

	const FVector ConsoleLookCm(
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedLookXCm),
		0.0,
		static_cast<double>(SpaceShipErgonomicConstants::EngineeringSeatedLookZCm));
	if (OverheadAlpha > 0.1f)
	{
		OutPose.HeadLookTarget = FMath::Lerp(ConsoleLookCm, OverheadPosCm, static_cast<double>(OverheadAlpha));
	}
	else if (RightMfdAlpha >= LeftMfdAlpha && RightMfdAlpha > 0.1f)
	{
		OutPose.HeadLookTarget = FMath::Lerp(ConsoleLookCm, Mfd1PosCm, static_cast<double>(RightMfdAlpha));
	}
	else if (LeftMfdAlpha > 0.1f)
	{
		OutPose.HeadLookTarget = FMath::Lerp(ConsoleLookCm, Mfd0PosCm, static_cast<double>(LeftMfdAlpha));
	}
	else
	{
		OutPose.HeadLookTarget = ConsoleLookCm;
	}

	OutPose.LeftHandGripPreset = (LeftMfdAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::ConsoleTypeHover;
	OutPose.RightHandGripPreset = (RightMfdAlpha > 0.5f || OverheadAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::ConsoleTypeHover;
	OutPose.FingerGripPreset = (LeftMfdAlpha > 0.5f || RightMfdAlpha > 0.5f || OverheadAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::ConsoleTypeHover;
}

void FSpaceShipErgonomicSolver::EvaluateTurretGunner(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	const float ClampedYawDeg = FMath::Clamp(
		SanitizeFinite(Inputs.TurretAimYawDeg, 0.0f),
		-SpaceShipErgonomicConstants::TurretGimbalAzimuthMaxDeg,
		SpaceShipErgonomicConstants::TurretGimbalAzimuthMaxDeg);
	const float ClampedPitchDeg = FMath::Clamp(
		SanitizeFinite(Inputs.TurretAimPitchDeg, 0.0f),
		SpaceShipErgonomicConstants::TurretGimbalElevationMinDeg,
		SpaceShipErgonomicConstants::TurretGimbalElevationMaxDeg);

	OutPose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::SeatPanZCm));
	OutPose.PelvisRotationLocal = FRotator(SpaceShipErgonomicConstants::SeatRakeDeg, 0.0f, 0.0f);
	OutPose.HeadAnchorCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::PilotEyeXCm),
		0.0,
		static_cast<double>(SpaceShipErgonomicConstants::TurretLookEyeZCm));

	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(Inputs.TimeSec, SpaceShipErgonomicConstants::SeatedBreathPeriodSec, 0.75f);

	// Twin-coupled turret control yoke rotates within comfortable ergonomic forearm deflection while
	// the turret ring carries full +/-180 deg azimuth.
	const float YokeYawDeg = FMath::Clamp(ClampedYawDeg * 0.25f, -26.0f, 26.0f);
	const float YokePitchDeg = FMath::Clamp(ClampedPitchDeg * 0.45f, -15.0f, 34.0f);
	const float YokeYawRad = FMath::DegreesToRadians(YokeYawDeg);
	const float YokePitchRad = FMath::DegreesToRadians(YokePitchDeg);

	const FVector YokePivotCm(
		static_cast<double>(SpaceShipErgonomicConstants::TurretLeftGripXCm),
		0.0,
		static_cast<double>(SpaceShipErgonomicConstants::TurretLeftGripZCm));
	const double HalfSpanCm = static_cast<double>(SpaceShipErgonomicConstants::TurretYokeRadiusCm);
	const double ElevationLiftCm = 8.0 * static_cast<double>(FMath::Sin(YokePitchRad));
	const double ElevationPullXCm = -5.0 * static_cast<double>(FMath::Sin(YokePitchRad));

	const double DeltaXFromYaw = HalfSpanCm * static_cast<double>(FMath::Sin(YokeYawRad));
	const double SpanY = HalfSpanCm * static_cast<double>(FMath::Cos(YokeYawRad));

	// Right yaw pushes left grip forward (+X) and pulls right grip aft (-X) cleanly around the yoke pivot.
	OutPose.LeftHandTarget.LocationCm = YokePivotCm + FVector(DeltaXFromYaw + ElevationPullXCm, -SpanY, ElevationLiftCm);
	OutPose.LeftHandTarget.Rotation = FRotator(YokePitchDeg, YokeYawDeg, 0.0f);
	OutPose.LeftHandTarget.Weight = 1.0f;

	OutPose.RightHandTarget.LocationCm = YokePivotCm + FVector(-DeltaXFromYaw + ElevationPullXCm, SpanY, ElevationLiftCm);
	OutPose.RightHandTarget.Rotation = FRotator(YokePitchDeg, YokeYawDeg, 0.0f);
	OutPose.RightHandTarget.Weight = 1.0f;

	// Feet pinned firmly to gunner footrest bar.
	ComputeRudderPedalTargetsLocal(0.0f, OutPose.LeftFootTarget, OutPose.RightFootTarget);

	// Sightline projects along live turret aim vector from 134 cm gunner eye height.
	const float AimYawRad = FMath::DegreesToRadians(ClampedYawDeg);
	const float AimPitchRad = FMath::DegreesToRadians(ClampedPitchDeg);
	const FVector AimDir(
		static_cast<double>(FMath::Cos(AimPitchRad) * FMath::Cos(AimYawRad)),
		static_cast<double>(FMath::Cos(AimPitchRad) * FMath::Sin(AimYawRad)),
		static_cast<double>(FMath::Sin(AimPitchRad)));
	OutPose.HeadLookTarget = OutPose.HeadAnchorCm + AimDir * 1000.0;
	OutPose.HeadTiltOffset = FRotator(ClampedPitchDeg * 0.15f, FMath::Clamp(ClampedYawDeg * 0.15f, -15.0f, 15.0f), 0.0f);

	OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::HotasTriggerGrip;
	OutPose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::HotasTriggerGrip;
	OutPose.RightHandGripPreset = ESpaceErgonomicFingerGripPreset::HotasTriggerGrip;
}

void FSpaceShipErgonomicSolver::EvaluateEngineeringStand(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	OutPose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::StandingPelvisZCm));
	OutPose.PelvisRotationLocal = FRotator::ZeroRotator;
	OutPose.HeadAnchorCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::StandingEyeHeightCm));

	const float SafeTime = SanitizeFinite(Inputs.TimeSec, 0.0f);
	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(SafeTime, SpaceShipErgonomicConstants::SeatedBreathPeriodSec, 0.7f);

	const float OverheadAlpha = SmoothStep01(OverheadProgress);
	OutPose.OverheadReachAlpha = OverheadAlpha;

	// Standing operator faces sloped 35-deg engineering deck at 96 cm height, standing 58 cm from front edge.
	const double ConsoleReachXCm = 44.0;
	const double ConsoleDeckZCm = static_cast<double>(SpaceShipErgonomicConstants::StandingConsoleControlDeckZCm);
	const float ConsolePitchDeg = -SpaceShipErgonomicConstants::StandingConsoleSlopeDeg;

	OutPose.LeftHandTarget.LocationCm = FVector(ConsoleReachXCm, -20.0, ConsoleDeckZCm + static_cast<double>(0.6f * FMath::Sin(SafeTime * 2.8f)));
	OutPose.LeftHandTarget.Rotation = FRotator(ConsolePitchDeg, -8.0f, 0.0f);
	OutPose.LeftHandTarget.Weight = 1.0f;

	FSpaceErgonomicEffectorTarget BaseRight;
	BaseRight.LocationCm = FVector(ConsoleReachXCm, 20.0, ConsoleDeckZCm + static_cast<double>(0.6f * FMath::Sin(SafeTime * 2.8f + 1.7f)));
	BaseRight.Rotation = FRotator(ConsolePitchDeg, 8.0f, 0.0f);
	BaseRight.Weight = 1.0f;

	const FVector OverheadPosCm = GetOverheadToggleLocalCm() + FVector(12.0, 0.0, 38.0);
	OutPose.RightHandTarget = BlendReachEffector(BaseRight, OverheadPosCm, FRotator(48.0f, 8.0f, 0.0f), OverheadAlpha, 6.0f);

	// Feet planted flat on ship engineering deck (Z = 0).
	OutPose.LeftFootTarget.LocationCm = FVector(0.0, -14.0, 0.0);
	OutPose.LeftFootTarget.Rotation = FRotator::ZeroRotator;
	OutPose.LeftFootTarget.Weight = 1.0f;

	OutPose.RightFootTarget.LocationCm = FVector(0.0, 14.0, 0.0);
	OutPose.RightFootTarget.Rotation = FRotator::ZeroRotator;
	OutPose.RightFootTarget.Weight = 1.0f;

	const FVector ScreenLookCm(
		static_cast<double>(SpaceShipErgonomicConstants::StandingConsoleStandoffCm + 24.0f),
		0.0,
		static_cast<double>(SpaceShipErgonomicConstants::StandingConsoleScreenZCm));
	OutPose.HeadLookTarget = (OverheadAlpha > 0.1f)
		? FMath::Lerp(ScreenLookCm, OverheadPosCm, static_cast<double>(OverheadAlpha))
		: ScreenLookCm;

	OutPose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::ConsoleTypeHover;
	OutPose.RightHandGripPreset = (OverheadAlpha > 0.5f)
		? ESpaceErgonomicFingerGripPreset::MfdIndexPoint
		: ESpaceErgonomicFingerGripPreset::ConsoleTypeHover;
	OutPose.FingerGripPreset = OutPose.RightHandGripPreset;
}

void FSpaceShipErgonomicSolver::EvaluateBunkSleep(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	// Exact bed_and_crew_bunk grounding:
	//   - Supine hip center grounded at mattress_surface_z_m = 0.52 m (52.0 cm).
	//   - Head rests on pillow at +0.72 m along bed (+X) and pillow_top_z_m = 0.62 m (62.0 cm).
	//   - Supine orientation (Pitch = 90 deg, Yaw = 180 deg) places torso spine along +X facing ceiling (+Z).
	OutPose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::BunkMattressTopZCm));
	OutPose.PelvisRotationLocal = FRotator(90.0f, 180.0f, 0.0f);
	OutPose.HeadAnchorCm = FVector(
		static_cast<double>(SpaceShipErgonomicConstants::BunkPillowHeadOffsetCm),
		0.0,
		static_cast<double>(SpaceShipErgonomicConstants::BunkPillowTopZCm));

	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(
		Inputs.TimeSec,
		SpaceShipErgonomicConstants::BunkSleepBreathPeriodSec,
		1.25f);

	const double MattressZCm = static_cast<double>(SpaceShipErgonomicConstants::BunkMattressTopZCm);
	const double BreathLiftCm = static_cast<double>(0.4f * FMath::Max(0.0f, OutPose.SpineBreathPitchDeg));

	// Relaxed hands resting lightly at sides / abdomen on the 52 cm mattress.
	OutPose.LeftHandTarget.LocationCm = FVector(16.0, -24.0, MattressZCm + 2.0 + BreathLiftCm);
	OutPose.LeftHandTarget.Rotation = FRotator(0.0f, 165.0f, 12.0f);
	OutPose.LeftHandTarget.Weight = 0.85f;

	OutPose.RightHandTarget.LocationCm = FVector(14.0, 24.0, MattressZCm + 2.0 + BreathLiftCm);
	OutPose.RightHandTarget.Rotation = FRotator(0.0f, -165.0f, -12.0f);
	OutPose.RightHandTarget.Weight = 0.85f;

	// Heels resting relaxed on the 52 cm mattress toward the foot of the bunk (-X).
	OutPose.LeftFootTarget.LocationCm = FVector(-78.0, -12.0, MattressZCm + 2.0);
	OutPose.LeftFootTarget.Rotation = FRotator(0.0f, 180.0f, -15.0f);
	OutPose.LeftFootTarget.Weight = 0.90f;

	OutPose.RightFootTarget.LocationCm = FVector(-78.0, 12.0, MattressZCm + 2.0);
	OutPose.RightFootTarget.Rotation = FRotator(0.0f, 180.0f, 15.0f);
	OutPose.RightFootTarget.Weight = 0.90f;

	// Gaze relaxed straight upward from pillow datum toward bunk ceiling.
	OutPose.HeadLookTarget = OutPose.HeadAnchorCm + FVector(0.0, 0.0, 80.0);

	OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::RelaxedSleep;
	OutPose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::RelaxedSleep;
	OutPose.RightHandGripPreset = ESpaceErgonomicFingerGripPreset::RelaxedSleep;
}

void FSpaceShipErgonomicSolver::EvaluateZeroGEva(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	const float SafeTime = SanitizeFinite(Inputs.TimeSec, 0.0f);
	const float FloatPhase = WrapPhaseTwoPi(SafeTime * 0.9f);
	OutPose.ZeroGLimbFloatPhase = FloatPhase;

	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(SafeTime, SpaceShipErgonomicConstants::EvaBreathPeriodSec, 1.0f);

	const FVector SafeLinVel = SanitizeFiniteVector(Inputs.EvaLinearVelCmS);
	const FVector SafeAngVel = SanitizeFiniteVector(Inputs.EvaAngularVelDegS);

	// Smoothly saturated inertial limb drag opposite EVA translation (strictly bounded for stability!).
	const FVector LimbInertialLagCm(
		static_cast<double>(-SoftSaturate(static_cast<float>(SafeLinVel.X), SpaceShipErgonomicConstants::EvaMaxInertialLagCm, 250.0f)),
		static_cast<double>(-SoftSaturate(static_cast<float>(SafeLinVel.Y), SpaceShipErgonomicConstants::EvaMaxInertialLagCm, 250.0f)),
		static_cast<double>(-SoftSaturate(static_cast<float>(SafeLinVel.Z), SpaceShipErgonomicConstants::EvaMaxInertialLagCm, 250.0f)));

	const float LeanRollDeg = -SoftSaturate(static_cast<float>(SafeAngVel.X), SpaceShipErgonomicConstants::EvaMaxAngularLeanDeg, 90.0f);
	const float LeanPitchDeg = -SoftSaturate(static_cast<float>(SafeAngVel.Y), SpaceShipErgonomicConstants::EvaMaxAngularLeanDeg, 90.0f);
	const float LeanYawDeg = -SoftSaturate(static_cast<float>(SafeAngVel.Z), SpaceShipErgonomicConstants::EvaMaxAngularLeanDeg, 90.0f);

	// Buoyant microgravity pelvis heave + NASA neutral body posture slight forward curl.
	const double PelvisHeaveZCm = static_cast<double>(2.2f * FMath::Sin(FloatPhase));
	const double PelvisSwayYCm = static_cast<double>(1.2f * FMath::Cos(FloatPhase * 0.5f));
	OutPose.PelvisLocationLocalCm = FVector(
		0.0,
		PelvisSwayYCm,
		static_cast<double>(SpaceShipErgonomicConstants::EvaNeutralPelvisZCm) + PelvisHeaveZCm);
	OutPose.PelvisRotationLocal = FRotator(
		-6.0f + LeanPitchDeg * 0.5f,
		LeanYawDeg * 0.35f,
		LeanRollDeg * 0.5f);

	OutPose.HeadAnchorCm = OutPose.PelvisLocationLocalCm + FVector(4.0, 0.0, 68.0);

	// Phase-staggered buoyant zero-G arm drift + bounded inertial trail.
	const FVector LeftFloatOffset(
		static_cast<double>(2.5f * FMath::Sin(FloatPhase + 0.4f)),
		static_cast<double>(2.0f * FMath::Cos(FloatPhase * 0.7f)),
		static_cast<double>(3.5f * FMath::Sin(FloatPhase + 1.1f)));
	const FVector RightFloatOffset(
		static_cast<double>(2.5f * FMath::Sin(FloatPhase + 2.3f)),
		static_cast<double>(-2.0f * FMath::Cos(FloatPhase * 0.7f + 0.8f)),
		static_cast<double>(3.5f * FMath::Sin(FloatPhase + 3.0f)));

	OutPose.LeftHandTarget.LocationCm = OutPose.PelvisLocationLocalCm + FVector(28.0, -28.0, 22.0) + LeftFloatOffset + LimbInertialLagCm * 0.75;
	OutPose.LeftHandTarget.Rotation = FRotator(10.0f + LeanPitchDeg * 0.3f, -15.0f, -12.0f + LeanRollDeg * 0.3f);
	OutPose.LeftHandTarget.Weight = 0.75f;

	OutPose.RightHandTarget.LocationCm = OutPose.PelvisLocationLocalCm + FVector(28.0, 28.0, 22.0) + RightFloatOffset + LimbInertialLagCm * 0.75;
	OutPose.RightHandTarget.Rotation = FRotator(10.0f + LeanPitchDeg * 0.3f, 15.0f, 12.0f + LeanRollDeg * 0.3f);
	OutPose.RightHandTarget.Weight = 0.75f;

	// NASA microgravity neutral leg bend with slow opposite-phase drift.
	const FVector LeftFootDrift(
		static_cast<double>(3.0f * FMath::Sin(FloatPhase + 1.8f)),
		static_cast<double>(1.5f * FMath::Cos(FloatPhase)),
		static_cast<double>(3.0f * FMath::Cos(FloatPhase + 0.6f)));
	const FVector RightFootDrift(
		static_cast<double>(3.0f * FMath::Sin(FloatPhase + 4.9f)),
		static_cast<double>(-1.5f * FMath::Cos(FloatPhase)),
		static_cast<double>(3.0f * FMath::Cos(FloatPhase + 3.7f)));

	OutPose.LeftFootTarget.LocationCm = OutPose.PelvisLocationLocalCm + FVector(-10.0, -15.0, -72.0) + LeftFootDrift + LimbInertialLagCm;
	OutPose.LeftFootTarget.Rotation = FRotator(-24.0f, -6.0f, 0.0f);
	OutPose.LeftFootTarget.Weight = 0.70f;

	OutPose.RightFootTarget.LocationCm = OutPose.PelvisLocationLocalCm + FVector(-6.0, 15.0, -68.0) + RightFootDrift + LimbInertialLagCm;
	OutPose.RightFootTarget.Rotation = FRotator(-22.0f, 6.0f, 0.0f);
	OutPose.RightFootTarget.Weight = 0.70f;

	OutPose.HeadLookTarget = OutPose.HeadAnchorCm + FVector(
		400.0,
		static_cast<double>(SoftSaturate(static_cast<float>(SafeAngVel.Z), 120.0f, 60.0f)),
		static_cast<double>(SoftSaturate(static_cast<float>(SafeAngVel.Y), 90.0f, 60.0f)));
	OutPose.HeadTiltOffset = FRotator(LeanPitchDeg * 0.4f, LeanYawDeg * 0.4f, LeanRollDeg * 0.4f);

	OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::EvaZeroGFloat;
	OutPose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::EvaZeroGFloat;
	OutPose.RightHandGripPreset = ESpaceErgonomicFingerGripPreset::EvaZeroGFloat;
}

void FSpaceShipErgonomicSolver::EvaluateBoardingLadder(
	const FSpacePilotFlightInputs& Inputs,
	FSpaceShipErgonomicPoseTarget& OutPose) const
{
	const float SafeTime = SanitizeFinite(Inputs.TimeSec, 0.0f);
	const float CycleRad = WrapPhaseTwoPi(SafeTime * 2.4f);
	const float RungHalfSpanCm = SpaceShipErgonomicConstants::LadderRungSpacingCm * 0.5f;

	const double HipSwayYCm = static_cast<double>(3.0f * FMath::Sin(CycleRad));
	const double HipBobZCm = static_cast<double>(2.5f * FMath::Cos(CycleRad * 2.0f));
	OutPose.PelvisLocationLocalCm = FVector(
		static_cast<double>(-SpaceShipErgonomicConstants::LadderStandoffXCm),
		HipSwayYCm,
		92.0 + HipBobZCm);
	OutPose.PelvisRotationLocal = FRotator(-4.0f, 0.0f, 3.0f * FMath::Sin(CycleRad));
	OutPose.HeadAnchorCm = OutPose.PelvisLocationLocalCm + FVector(6.0, 0.0, 70.0);
	OutPose.SpineBreathPitchDeg = ComputeBreathPitchDeg(SafeTime, SpaceShipErgonomicConstants::SeatedBreathPeriodSec, 0.9f);

	// Diagonal alternating climb gait: left hand + right foot advance together; right hand + left foot opposite.
	const float LeftPhaseSin = FMath::Sin(CycleRad);
	const float LeftPhaseCos = FMath::Cos(CycleRad);
	const double LeftHandClearX = static_cast<double>(-5.0f * FMath::Max(0.0f, LeftPhaseCos));
	const double RightHandClearX = static_cast<double>(-5.0f * FMath::Max(0.0f, -LeftPhaseCos));

	const double RailYCm = static_cast<double>(SpaceShipErgonomicConstants::LadderRailHalfWidthYCm);
	OutPose.LeftHandTarget.LocationCm = FVector(LeftHandClearX, -RailYCm, 147.0 + static_cast<double>(RungHalfSpanCm * LeftPhaseSin));
	OutPose.LeftHandTarget.Rotation = FRotator(15.0f, 0.0f, 0.0f);
	OutPose.LeftHandTarget.Weight = 1.0f;

	OutPose.RightHandTarget.LocationCm = FVector(RightHandClearX, RailYCm, 147.0 - static_cast<double>(RungHalfSpanCm * LeftPhaseSin));
	OutPose.RightHandTarget.Rotation = FRotator(15.0f, 0.0f, 0.0f);
	OutPose.RightHandTarget.Weight = 1.0f;

	const double LeftFootClearX = static_cast<double>(-6.0f * FMath::Max(0.0f, -LeftPhaseCos));
	const double RightFootClearX = static_cast<double>(-6.0f * FMath::Max(0.0f, LeftPhaseCos));

	OutPose.LeftFootTarget.LocationCm = FVector(LeftFootClearX, -15.0, 30.0 - static_cast<double>(RungHalfSpanCm * LeftPhaseSin));
	OutPose.LeftFootTarget.Rotation = FRotator::ZeroRotator;
	OutPose.LeftFootTarget.Weight = 1.0f;

	OutPose.RightFootTarget.LocationCm = FVector(RightFootClearX, 15.0, 30.0 + static_cast<double>(RungHalfSpanCm * LeftPhaseSin));
	OutPose.RightFootTarget.Rotation = FRotator::ZeroRotator;
	OutPose.RightFootTarget.Weight = 1.0f;

	OutPose.HeadLookTarget = FVector(12.0, 0.0, 185.0);
	OutPose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::LadderRungGrip;
	OutPose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::LadderRungGrip;
	OutPose.RightHandGripPreset = ESpaceErgonomicFingerGripPreset::LadderRungGrip;
}

FSpaceShipErgonomicPoseTarget FSpaceShipErgonomicSolver::EvaluateLocalPose(
	const ESpaceShipStationAnimMode Mode,
	const FSpacePilotFlightInputs& Inputs,
	const float DeltaTimeSec)
{
	// Advance persistent reach progress smoothly (zero popping) for modes supporting MFD / overhead reach.
	const bool bSupportsMfd = (Mode == ESpaceShipStationAnimMode::PilotHotas || Mode == ESpaceShipStationAnimMode::CopilotMfdOps);
	const bool bSupportsOverhead = (bSupportsMfd || Mode == ESpaceShipStationAnimMode::EngineeringStandConsole);

	LeftMfdProgress = AdvanceReachProgress(LeftMfdProgress, bSupportsMfd && Inputs.bReachingMfdLeft, DeltaTimeSec);
	RightMfdProgress = AdvanceReachProgress(RightMfdProgress, bSupportsMfd && Inputs.bReachingMfdRight, DeltaTimeSec);
	OverheadProgress = AdvanceReachProgress(OverheadProgress, bSupportsOverhead && Inputs.bReachingOverhead, DeltaTimeSec);

	FSpaceShipErgonomicPoseTarget Pose;
	Pose.Mode = Mode;
	Pose.bIsWorldSpace = false;

	switch (Mode)
	{
	case ESpaceShipStationAnimMode::None:
		Pose.PelvisLocationLocalCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::StandingPelvisZCm));
		Pose.HeadAnchorCm = FVector(0.0, 0.0, static_cast<double>(SpaceShipErgonomicConstants::StandingEyeHeightCm));
		Pose.HeadLookTarget = Pose.HeadAnchorCm + FVector(300.0, 0.0, 0.0);
		Pose.FingerGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		Pose.LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		Pose.RightHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		break;

	case ESpaceShipStationAnimMode::PilotHotas:
		EvaluatePilotHotas(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::CopilotMfdOps:
		EvaluateCopilotMfdOps(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::TurretGunnerConsole:
		EvaluateTurretGunner(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::EngineeringStandConsole:
		EvaluateEngineeringStand(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::BunkSleep:
		EvaluateBunkSleep(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::ZeroGEvaFloat:
		EvaluateZeroGEva(Inputs, Pose);
		break;

	case ESpaceShipStationAnimMode::BoardingLadderClimb:
		EvaluateBoardingLadder(Inputs, Pose);
		break;
	}

	Pose.PelvisLocationWorldCm = Pose.PelvisLocationLocalCm;
	Pose.PelvisRotationWorld = Pose.PelvisRotationLocal;
	return Pose;
}

FSpaceShipErgonomicPoseTarget FSpaceShipErgonomicSolver::ComputeStationWorldTargets(
	const FSpaceShipErgonomicPoseTarget& LocalTarget,
	const FTransform& StationWorldTransform)
{
	FSpaceShipErgonomicPoseTarget WorldTarget = LocalTarget;
	WorldTarget.bIsWorldSpace = true;

	WorldTarget.PelvisLocationWorldCm = StationWorldTransform.TransformPosition(LocalTarget.PelvisLocationLocalCm);
	WorldTarget.PelvisRotationWorld = StationWorldTransform.TransformRotation(LocalTarget.PelvisRotationLocal.Quaternion()).Rotator();
	WorldTarget.HeadAnchorCm = StationWorldTransform.TransformPosition(LocalTarget.HeadAnchorCm);
	WorldTarget.RightHandTarget = TransformEffectorToWorld(LocalTarget.RightHandTarget, StationWorldTransform);
	WorldTarget.LeftHandTarget = TransformEffectorToWorld(LocalTarget.LeftHandTarget, StationWorldTransform);
	WorldTarget.LeftFootTarget = TransformEffectorToWorld(LocalTarget.LeftFootTarget, StationWorldTransform);
	WorldTarget.RightFootTarget = TransformEffectorToWorld(LocalTarget.RightFootTarget, StationWorldTransform);
	WorldTarget.HeadLookTarget = StationWorldTransform.TransformPosition(LocalTarget.HeadLookTarget);

	return WorldTarget;
}

FTransform FSpaceShipErgonomicSolver::ComposeStationWorldTransform(
	const FTransform& ShipWorldTransform,
	const FTransform& StationInShipTransform)
{
	return StationInShipTransform * ShipWorldTransform;
}

FSpaceShipErgonomicPoseTarget FSpaceShipErgonomicSolver::EvaluateWorldPose(
	const ESpaceShipStationAnimMode Mode,
	const FSpacePilotFlightInputs& Inputs,
	const FTransform& StationWorldTransform,
	const float DeltaTimeSec)
{
	const FSpaceShipErgonomicPoseTarget LocalPose = EvaluateLocalPose(Mode, Inputs, DeltaTimeSec);
	return ComputeStationWorldTargets(LocalPose, StationWorldTransform);
}
