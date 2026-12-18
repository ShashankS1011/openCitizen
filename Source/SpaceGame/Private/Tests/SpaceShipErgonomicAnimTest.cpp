// Live UE 5.8 Automation Tests for Unified V7 Ship Cockpit, HOTAS, Turret, Engineering, Bunk & Zero-G EVA
// Ergonomic Pose / IK Solver (`SpaceShipErgonomicAnim`):
//   1. Exact ergonomic_standards.json parity (16 deg seat rake, +30 cm HOTAS pedestal reach, 132 cm eye,
//      48 cm seat pan, 52 cm bunk mattress, 62 cm pillow top, 96 cm standing console deck).
//   2. Live HOTAS stick spherical-arc deflection (pitch/roll), linear throttle slider travel (+X),
//      oppositional rudder pedal yaw, and G-force head tilt / turn-anticipation gaze.
//   3. Smooth C1 MFD0 / MFD1 / Overhead touchscreen reach blending with zero single-frame popping.
//   4. Secondary stations: Copilot MFD ops, Turret Gunner dual yoke, Standing Engineering console,
//      Boarding Ladder alternating 30 cm rung climb.
//   5. Bunk sleep supine posture grounding on 52 cm mattress & 62 cm pillow + slow breathing.
//   6. Zero-G EVA buoyant posture stability under extreme velocities/spin/NaN & full 6-DOF ship
//      transform invariance (banking orbit, inverted roll, and curved-planet non-Z-up landing).
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceShipErgonomicAnim.h"

#include <limits>

namespace
{
	bool IsVectorFinite(const FVector& Vec)
	{
		return FMath::IsFinite(Vec.X) && FMath::IsFinite(Vec.Y) && FMath::IsFinite(Vec.Z);
	}

	bool IsRotatorFinite(const FRotator& Rot)
	{
		return FMath::IsFinite(Rot.Pitch) && FMath::IsFinite(Rot.Yaw) && FMath::IsFinite(Rot.Roll);
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceShipErgonomicAnimTest,
	"SpaceGame.Animation.ShipErgonomicAnim",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceShipErgonomicAnimTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Exact ergonomic_standards.json Canonical Metrics & Neutral Pilot Pose
	// -------------------------------------------------------------------------
	TestEqual(TEXT("Seat rake equals canonical 16.0 deg"),
		SpaceShipErgonomicConstants::SeatRakeDeg, 16.0f);
	TestEqual(TEXT("HOTAS pedestal forward reach equals canonical 30.0 cm (+0.30 m)"),
		SpaceShipErgonomicConstants::HotasStickForwardReachCm, 30.0f);
	TestEqual(TEXT("Pilot eye height above deck equals canonical 132.0 cm (1.32 m)"),
		SpaceShipErgonomicConstants::PilotEyeZCm, 132.0f);
	TestEqual(TEXT("Seat pan height equals canonical 48.0 cm (0.48 m)"),
		SpaceShipErgonomicConstants::SeatPanZCm, 48.0f);
	TestEqual(TEXT("Bunk mattress top equals canonical 52.0 cm (0.52 m)"),
		SpaceShipErgonomicConstants::BunkMattressTopZCm, 52.0f);
	TestEqual(TEXT("Bunk pillow top equals canonical 62.0 cm (0.62 m)"),
		SpaceShipErgonomicConstants::BunkPillowTopZCm, 62.0f);
	TestEqual(TEXT("Bunk pillow head offset equals canonical 72.0 cm (0.72 m)"),
		SpaceShipErgonomicConstants::BunkPillowHeadOffsetCm, 72.0f);

	FSpaceShipErgonomicSolver Solver;
	FSpacePilotFlightInputs NeutralInputs;
	NeutralInputs.Pitch = 0.0f;
	NeutralInputs.Roll = 0.0f;
	NeutralInputs.Yaw = 0.0f;
	NeutralInputs.Throttle = 0.5f;
	NeutralInputs.TimeSec = 0.0f;

	const FSpaceShipErgonomicPoseTarget PilotNeutral = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas,
		NeutralInputs,
		0.0f);

	TestFalse(TEXT("EvaluateLocalPose reports station-local coordinates"), PilotNeutral.bIsWorldSpace);
	TestTrue(TEXT("Neutral pilot pelvis grounded at (0, 0, 48) cm"),
		PilotNeutral.PelvisLocationLocalCm.Equals(FVector(0.0, 0.0, 48.0), 0.01));
	TestTrue(TEXT("Neutral pilot pelvis pitched to exact 16 deg seat rake"),
		FMath::IsNearlyEqual(PilotNeutral.PelvisRotationLocal.Pitch, 16.0, 0.01));
	TestTrue(TEXT("Pilot eye datum at exact (-6, 0, 132) cm"),
		PilotNeutral.HeadAnchorCm.Equals(FVector(-6.0, 0.0, 132.0), 0.01));
	TestTrue(TEXT("Neutral left throttle grip at exact (40, -28, 74) cm"),
		PilotNeutral.LeftHandTarget.LocationCm.Equals(FVector(40.0, -28.0, 74.0), 0.01));
	TestTrue(TEXT("Neutral right HOTAS stick grip at exact (44, 26, 76) cm"),
		PilotNeutral.RightHandTarget.LocationCm.Equals(FVector(44.0, 26.0, 76.0), 0.01));
	TestTrue(TEXT("Neutral left rudder pedal at (62, -16, 14) cm"),
		PilotNeutral.LeftFootTarget.LocationCm.Equals(FVector(62.0, -16.0, 14.0), 0.01));
	TestTrue(TEXT("Neutral right rudder pedal at (62, +16, 14) cm"),
		PilotNeutral.RightFootTarget.LocationCm.Equals(FVector(62.0, 16.0, 14.0), 0.01));
	TestEqual(TEXT("Neutral pilot primary finger grip is HotasTriggerGrip"),
		static_cast<uint8>(PilotNeutral.FingerGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::HotasTriggerGrip));
	TestEqual(TEXT("Neutral pilot left hand grip is ThrottlePalmGrip"),
		static_cast<uint8>(PilotNeutral.LeftHandGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::ThrottlePalmGrip));
	TestEqual(TEXT("Neutral pilot right hand grip is HotasTriggerGrip"),
		static_cast<uint8>(PilotNeutral.RightHandGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::HotasTriggerGrip));

	// -------------------------------------------------------------------------
	// 2. Live HOTAS Stick Arc, Throttle Travel, Oppositional Rudder & G-Force Gaze
	// -------------------------------------------------------------------------
	const FVector StickPivotCm = FSpaceShipErgonomicSolver::GetHotasStickPivotLocalCm();
	const double ExpectedArmCm = static_cast<double>(SpaceShipErgonomicConstants::HotasStickArmLengthCm);

	FSpacePilotFlightInputs PullUpInputs = NeutralInputs;
	PullUpInputs.Pitch = 1.0f;
	const FSpaceShipErgonomicPoseTarget PilotPullUp = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, PullUpInputs, 0.0f);
	TestTrue(TEXT("Pull-up pitch (+1) pulls right hand aft (-X from 44 cm)"),
		PilotPullUp.RightHandTarget.LocationCm.X < 40.0);
	TestTrue(TEXT("Pull-up right hand stays on exact 18 cm spherical stick arc"),
		FMath::IsNearlyEqual(FVector::Dist(PilotPullUp.RightHandTarget.LocationCm, StickPivotCm), ExpectedArmCm, 0.01));
	TestTrue(TEXT("Pull-up pitch elevates canopy HeadLookTarget (+Z)"),
		PilotPullUp.HeadLookTarget.Z > PilotNeutral.HeadLookTarget.Z + 100.0);

	FSpacePilotFlightInputs PushDownInputs = NeutralInputs;
	PushDownInputs.Pitch = -1.0f;
	const FSpaceShipErgonomicPoseTarget PilotPushDown = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, PushDownInputs, 0.0f);
	TestTrue(TEXT("Nose-down pitch (-1) pushes right hand forward (+X from 44 cm)"),
		PilotPushDown.RightHandTarget.LocationCm.X > 48.0);
	TestTrue(TEXT("Nose-down right hand stays on exact 18 cm spherical stick arc"),
		FMath::IsNearlyEqual(FVector::Dist(PilotPushDown.RightHandTarget.LocationCm, StickPivotCm), ExpectedArmCm, 0.01));

	FSpacePilotFlightInputs BankRightInputs = NeutralInputs;
	BankRightInputs.Roll = 1.0f;
	BankRightInputs.Pitch = 0.65f;
	const FSpaceShipErgonomicPoseTarget PilotBankRight = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, BankRightInputs, 0.0f);
	TestTrue(TEXT("Starboard roll (+1) deflects right hand right (+Y > 26 cm)"),
		PilotBankRight.RightHandTarget.LocationCm.Y > 31.0);
	TestTrue(TEXT("Combined pitch+roll right hand stays on exact 18 cm spherical stick arc"),
		FMath::IsNearlyEqual(FVector::Dist(PilotBankRight.RightHandTarget.LocationCm, StickPivotCm), ExpectedArmCm, 0.01));
	TestTrue(TEXT("Starboard bank induces positive head roll tilt & right turn look anticipation"),
		PilotBankRight.HeadTiltOffset.Roll > 4.0f && PilotBankRight.HeadLookTarget.Y > 150.0);
	TestTrue(TEXT("Starboard bank applies opposite torso counter-lean roll (-10 deg)"),
		FMath::IsNearlyEqual(PilotBankRight.SpineCounterLeanRollDeg, -10.0f, 0.05f));

	// Throttle linear fore/aft travel (0.0 -> 0.5 -> 1.0 = exact 14 cm travel along +X).
	FSpacePilotFlightInputs ThrottleIdleInputs = NeutralInputs;
	ThrottleIdleInputs.Throttle = 0.0f;
	const FSpaceShipErgonomicPoseTarget PilotThrottleIdle = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, ThrottleIdleInputs, 0.0f);

	FSpacePilotFlightInputs ThrottleFullInputs = NeutralInputs;
	ThrottleFullInputs.Throttle = 1.0f;
	const FSpaceShipErgonomicPoseTarget PilotThrottleFull = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, ThrottleFullInputs, 0.0f);

	TestTrue(TEXT("Idle throttle (0.0) pulls left hand aft to 33 cm"),
		FMath::IsNearlyEqual(PilotThrottleIdle.LeftHandTarget.LocationCm.X, 33.0, 0.05));
	TestTrue(TEXT("Full throttle (1.0) pushes left hand forward to 47 cm"),
		FMath::IsNearlyEqual(PilotThrottleFull.LeftHandTarget.LocationCm.X, 47.0, 0.05));
	TestTrue(TEXT("Total throttle slider travel matches canonical 14 cm"),
		FMath::IsNearlyEqual(
			PilotThrottleFull.LeftHandTarget.LocationCm.X - PilotThrottleIdle.LeftHandTarget.LocationCm.X,
			14.0,
			0.05));

	// Oppositional rudder pedals under Yaw.
	FSpacePilotFlightInputs YawRightInputs = NeutralInputs;
	YawRightInputs.Yaw = 1.0f;
	const FSpaceShipErgonomicPoseTarget PilotYawRight = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, YawRightInputs, 0.0f);
	const double RightDeltaX = PilotYawRight.RightFootTarget.LocationCm.X - 62.0;
	const double LeftDeltaX = PilotYawRight.LeftFootTarget.LocationCm.X - 62.0;
	TestTrue(TEXT("Yaw +1 pushes right rudder pedal forward (+8 cm)"),
		FMath::IsNearlyEqual(RightDeltaX, 8.0, 0.05));
	TestTrue(TEXT("Yaw +1 pulls left rudder pedal aft (-8 cm) in exact opposition"),
		FMath::IsNearlyEqual(LeftDeltaX, -8.0, 0.05));
	TestTrue(TEXT("Rudder pedal deflections are strictly opposite"),
		FMath::IsNearlyEqual(RightDeltaX + LeftDeltaX, 0.0, 0.01));

	// Living seated breathing oscillation.
	FSpacePilotFlightInputs BreathInputs = NeutralInputs;
	BreathInputs.TimeSec = SpaceShipErgonomicConstants::SeatedBreathPeriodSec * 0.25f;
	const FSpaceShipErgonomicPoseTarget PilotBreathPeak = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, BreathInputs, 0.0f);
	TestTrue(TEXT("Seated breathing produces subtle positive spine pitch at quarter-period"),
		PilotBreathPeak.SpineBreathPitchDeg > 0.7f && PilotBreathPeak.SpineBreathPitchDeg < 1.2f);

	// -------------------------------------------------------------------------
	// 3. Smooth MFD0 / MFD1 / Overhead Reach Blending (Zero Popping)
	// -------------------------------------------------------------------------
	Solver.ResetBlendState();
	FSpacePilotFlightInputs ReachInputs = NeutralInputs;
	const float StepDt = 1.0f / 60.0f;

	// Ramp Left MFD0 reach over 24 frames (0.40 s) and assert zero per-frame popping.
	ReachInputs.bReachingMfdLeft = true;
	FSpaceShipErgonomicPoseTarget PrevPose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::PilotHotas, NeutralInputs, 0.0f);
	double MaxLeftStepCm = 0.0;
	bool bMonotonicLeftAlpha = true;
	for (int32 FrameIdx = 1; FrameIdx <= 24; ++FrameIdx)
	{
		ReachInputs.TimeSec = static_cast<float>(FrameIdx) * StepDt;
		const FSpaceShipErgonomicPoseTarget CurPose = Solver.EvaluateLocalPose(
			ESpaceShipStationAnimMode::PilotHotas, ReachInputs, StepDt);
		const double FrameStepCm = FVector::Dist(PrevPose.LeftHandTarget.LocationCm, CurPose.LeftHandTarget.LocationCm);
		MaxLeftStepCm = FMath::Max(MaxLeftStepCm, FrameStepCm);
		if (CurPose.LeftMfdReachAlpha + KINDA_SMALL_NUMBER < PrevPose.LeftMfdReachAlpha)
		{
			bMonotonicLeftAlpha = false;
		}
		PrevPose = CurPose;
	}
	TestTrue(TEXT("MFD0 reach alpha rises monotonically"), bMonotonicLeftAlpha);
	TestTrue(TEXT("MFD0 reach has zero single-frame popping (max 60Hz step < 5.0 cm)"),
		MaxLeftStepCm > 0.5 && MaxLeftStepCm < 5.0);
	TestTrue(TEXT("Left hand converges accurately on port MFD0 touch surface (60, -23, 107) cm"),
		PrevPose.LeftHandTarget.LocationCm.Equals(FSpaceShipErgonomicSolver::GetCockpitMfdTouchLocalCm(false), 0.1));
	TestEqual(TEXT("Left hand switches to MfdIndexPoint when tapping MFD0"),
		static_cast<uint8>(PrevPose.LeftHandGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::MfdIndexPoint));
	TestTrue(TEXT("Pilot glances left/down toward port MFD0 while tapping"),
		PrevPose.HeadLookTarget.Y < -10.0 && PrevPose.HeadLookTarget.Z < 120.0);

	// Now release MFD0 and reach starboard MFD1 smoothly.
	ReachInputs.bReachingMfdLeft = false;
	ReachInputs.bReachingMfdRight = true;
	double MaxRightStepCm = 0.0;
	for (int32 FrameIdx = 1; FrameIdx <= 24; ++FrameIdx)
	{
		ReachInputs.TimeSec += StepDt;
		const FSpaceShipErgonomicPoseTarget CurPose = Solver.EvaluateLocalPose(
			ESpaceShipStationAnimMode::PilotHotas, ReachInputs, StepDt);
		MaxRightStepCm = FMath::Max(MaxRightStepCm, FVector::Dist(PrevPose.RightHandTarget.LocationCm, CurPose.RightHandTarget.LocationCm));
		PrevPose = CurPose;
	}
	TestTrue(TEXT("MFD1 reach has zero single-frame popping (max 60Hz step < 5.0 cm)"),
		MaxRightStepCm > 0.5 && MaxRightStepCm < 5.0);
	TestTrue(TEXT("Right hand converges accurately on starboard MFD1 touch surface (60, +23, 107) cm"),
		PrevPose.RightHandTarget.LocationCm.Equals(FSpaceShipErgonomicSolver::GetCockpitMfdTouchLocalCm(true), 0.1));
	TestTrue(TEXT("Left hand smoothly returned to HOTAS throttle (40, -28, 74) cm"),
		PrevPose.LeftHandTarget.LocationCm.Equals(FVector(40.0, -28.0, 74.0), 0.1));
	TestEqual(TEXT("Right hand switches to MfdIndexPoint when tapping MFD1"),
		static_cast<uint8>(PrevPose.RightHandGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::MfdIndexPoint));

	// Now reach overhead toggle panel from MFD1 smoothly.
	ReachInputs.bReachingMfdRight = false;
	ReachInputs.bReachingOverhead = true;
	double MaxOverheadStepCm = 0.0;
	for (int32 FrameIdx = 1; FrameIdx <= 24; ++FrameIdx)
	{
		ReachInputs.TimeSec += StepDt;
		const FSpaceShipErgonomicPoseTarget CurPose = Solver.EvaluateLocalPose(
			ESpaceShipStationAnimMode::PilotHotas, ReachInputs, StepDt);
		MaxOverheadStepCm = FMath::Max(MaxOverheadStepCm, FVector::Dist(PrevPose.RightHandTarget.LocationCm, CurPose.RightHandTarget.LocationCm));
		PrevPose = CurPose;
	}
	TestTrue(TEXT("Overhead reach has zero single-frame popping (max 60Hz step < 10.0 cm)"),
		MaxOverheadStepCm > 1.0 && MaxOverheadStepCm < 10.0);
	TestTrue(TEXT("Right hand converges on overhead breaker panel (28, 14, 148) cm"),
		PrevPose.RightHandTarget.LocationCm.Equals(FSpaceShipErgonomicSolver::GetOverheadToggleLocalCm(), 0.1));

	// -------------------------------------------------------------------------
	// 4. Secondary Stations: Copilot, Turret Gunner, Standing Engineering & Ladder
	// -------------------------------------------------------------------------
	Solver.ResetBlendState();
	FSpacePilotFlightInputs CopilotInputs = NeutralInputs;
	CopilotInputs.bReachingMfdLeft = true;
	const FSpaceShipErgonomicPoseTarget CopilotPose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::CopilotMfdOps, CopilotInputs, 0.0f);
	TestTrue(TEXT("Copilot shares identical 48 cm seat pan & 16 deg rake"),
		CopilotPose.PelvisLocationLocalCm.Equals(FVector(0.0, 0.0, 48.0), 0.01)
		&& FMath::IsNearlyEqual(CopilotPose.PelvisRotationLocal.Pitch, 16.0, 0.01));
	TestEqual(TEXT("Copilot tapping MFD0 uses MfdIndexPoint"),
		static_cast<uint8>(CopilotPose.FingerGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::MfdIndexPoint));

	FSpacePilotFlightInputs TurretNeutralInputs = NeutralInputs;
	const FSpaceShipErgonomicPoseTarget TurretNeutral = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::TurretGunnerConsole, TurretNeutralInputs, 0.0f);
	TestTrue(TEXT("Turret gunner left grip matches ergonomic_standards (38, -22, 86) cm"),
		TurretNeutral.LeftHandTarget.LocationCm.Equals(FVector(38.0, -22.0, 86.0), 0.05));
	TestTrue(TEXT("Turret gunner right grip matches ergonomic_standards (38, +22, 86) cm"),
		TurretNeutral.RightHandTarget.LocationCm.Equals(FVector(38.0, 22.0, 86.0), 0.05));
	TestTrue(TEXT("Turret gunner eye height matches 134 cm"),
		FMath::IsNearlyEqual(TurretNeutral.HeadAnchorCm.Z, 134.0, 0.05));

	FSpacePilotFlightInputs TurretAimInputs = NeutralInputs;
	TurretAimInputs.TurretAimYawDeg = 60.0f;
	TurretAimInputs.TurretAimPitchDeg = 40.0f;
	const FSpaceShipErgonomicPoseTarget TurretAimed = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::TurretGunnerConsole, TurretAimInputs, 0.0f);
	TestTrue(TEXT("Turret right yaw moves left grip forward of right grip around twin yoke"),
		TurretAimed.LeftHandTarget.LocationCm.X > TurretAimed.RightHandTarget.LocationCm.X + 5.0);
	TestTrue(TEXT("Turret upward elevation raises both grips & HeadLookTarget"),
		TurretAimed.RightHandTarget.LocationCm.Z > TurretNeutral.RightHandTarget.LocationCm.Z + 1.0
		&& TurretAimed.HeadLookTarget.Z > TurretNeutral.HeadLookTarget.Z + 400.0);

	const FSpaceShipErgonomicPoseTarget EngStandPose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::EngineeringStandConsole, NeutralInputs, 0.0f);
	TestTrue(TEXT("Standing engineering feet grounded at deck Z = 0 cm"),
		FMath::IsNearlyEqual(EngStandPose.LeftFootTarget.LocationCm.Z, 0.0, 0.01)
		&& FMath::IsNearlyEqual(EngStandPose.RightFootTarget.LocationCm.Z, 0.0, 0.01));
	TestTrue(TEXT("Standing engineering hands rest on 96 cm console deck sloped at 35 deg"),
		FMath::IsNearlyEqual(EngStandPose.LeftHandTarget.LocationCm.Z, 96.0, 1.0)
		&& FMath::IsNearlyEqual(EngStandPose.LeftHandTarget.Rotation.Pitch, -35.0, 0.1));

	FSpacePilotFlightInputs LadderInputs = NeutralInputs;
	LadderInputs.TimeSec = 0.5f;
	const FSpaceShipErgonomicPoseTarget LadderPose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::BoardingLadderClimb, LadderInputs, 0.0f);
	TestEqual(TEXT("Boarding ladder uses LadderRungGrip preset"),
		static_cast<uint8>(LadderPose.FingerGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::LadderRungGrip));
	TestTrue(TEXT("Boarding ladder alternates left/right hand heights across rungs"),
		FMath::Abs(LadderPose.LeftHandTarget.LocationCm.Z - LadderPose.RightHandTarget.LocationCm.Z) > 5.0);

	// -------------------------------------------------------------------------
	// 5. Bunk Sleep Supine Posture Grounding (52 cm Mattress & 62 cm Pillow)
	// -------------------------------------------------------------------------
	FSpacePilotFlightInputs BunkInputs = NeutralInputs;
	BunkInputs.TimeSec = SpaceShipErgonomicConstants::BunkSleepBreathPeriodSec * 0.25f;
	const FSpaceShipErgonomicPoseTarget BunkPose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::BunkSleep, BunkInputs, 0.0f);
	TestTrue(TEXT("Bunk sleep pelvis grounded exactly on 52 cm mattress surface"),
		BunkPose.PelvisLocationLocalCm.Equals(FVector(0.0, 0.0, 52.0), 0.01));
	TestTrue(TEXT("Bunk sleep pelvis is supine (Pitch=90, Yaw=180)"),
		FMath::IsNearlyEqual(BunkPose.PelvisRotationLocal.Pitch, 90.0, 0.01)
		&& FMath::IsNearlyEqual(BunkPose.PelvisRotationLocal.Yaw, 180.0, 0.01));
	TestTrue(TEXT("Bunk sleep head grounded on pillow at (+72, 0, 62) cm"),
		BunkPose.HeadAnchorCm.Equals(FVector(72.0, 0.0, 62.0), 0.01));
	TestTrue(TEXT("Bunk sleep hands and feet rest cleanly on 52 cm mattress (no clipping below Z=52)"),
		BunkPose.LeftHandTarget.LocationCm.Z >= 52.0 && BunkPose.LeftHandTarget.LocationCm.Z <= 56.0
		&& BunkPose.RightHandTarget.LocationCm.Z >= 52.0 && BunkPose.RightHandTarget.LocationCm.Z <= 56.0
		&& BunkPose.LeftFootTarget.LocationCm.Z >= 52.0 && BunkPose.RightFootTarget.LocationCm.Z >= 52.0);
	TestEqual(TEXT("Bunk sleep uses RelaxedSleep finger preset"),
		static_cast<uint8>(BunkPose.FingerGripPreset),
		static_cast<uint8>(ESpaceErgonomicFingerGripPreset::RelaxedSleep));
	TestTrue(TEXT("Bunk sleep produces calm slow breathing pitch"),
		BunkPose.SpineBreathPitchDeg > 1.0f && BunkPose.SpineBreathPitchDeg < 1.5f);

	// -------------------------------------------------------------------------
	// 6. Zero-G EVA Buoyant Posture Stability & Extreme Velocity / NaN Stress
	// -------------------------------------------------------------------------
	FSpacePilotFlightInputs EvaT0 = NeutralInputs;
	EvaT0.TimeSec = 0.0f;
	FSpacePilotFlightInputs EvaT1 = NeutralInputs;
	EvaT1.TimeSec = 2.0f;
	const FSpaceShipErgonomicPoseTarget EvaPose0 = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::ZeroGEvaFloat, EvaT0, 0.0f);
	const FSpaceShipErgonomicPoseTarget EvaPose1 = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::ZeroGEvaFloat, EvaT1, 0.0f);
	TestTrue(TEXT("Zero-G EVA float phase advances smoothly within [0, 2*PI)"),
		EvaPose1.ZeroGLimbFloatPhase > EvaPose0.ZeroGLimbFloatPhase
		&& EvaPose1.ZeroGLimbFloatPhase < 2.0f * PI);
	TestTrue(TEXT("Zero-G EVA limbs drift organically over time"),
		FVector::Dist(EvaPose0.RightHandTarget.LocationCm, EvaPose1.RightHandTarget.LocationCm) > 1.0);

	// Extreme EVA velocity + spin + NaN resilience: outputs must stay finite and within MetaHuman arm envelope!
	FSpacePilotFlightInputs EvaExtreme;
	EvaExtreme.TimeSec = 10000.0f;
	EvaExtreme.EvaLinearVelCmS = FVector(10000.0, -8000.0, 6000.0);
	EvaExtreme.EvaAngularVelDegS = FVector(720.0, -540.0, 900.0);
	const FSpaceShipErgonomicPoseTarget EvaExtremePose = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::ZeroGEvaFloat, EvaExtreme, 0.0f);
	TestTrue(TEXT("Extreme EVA targets remain strictly finite"),
		IsVectorFinite(EvaExtremePose.PelvisLocationLocalCm)
		&& IsRotatorFinite(EvaExtremePose.PelvisRotationLocal)
		&& IsVectorFinite(EvaExtremePose.LeftHandTarget.LocationCm)
		&& IsVectorFinite(EvaExtremePose.RightHandTarget.LocationCm)
		&& IsVectorFinite(EvaExtremePose.LeftFootTarget.LocationCm)
		&& IsVectorFinite(EvaExtremePose.RightFootTarget.LocationCm));
	const double ExtremeRightArmDist = FVector::Dist(
		EvaExtremePose.PelvisLocationLocalCm + FVector(0.0, 19.0, 42.0),
		EvaExtremePose.RightHandTarget.LocationCm);
	TestTrue(TEXT("Extreme EVA right hand remains inside anatomical MetaHuman reach (< 78 cm)"),
		ExtremeRightArmDist < static_cast<double>(SpaceShipErgonomicConstants::MaxMetaHumanArmReachCm));

	FSpacePilotFlightInputs EvaNanInputs;
	EvaNanInputs.TimeSec = std::numeric_limits<float>::quiet_NaN();
	EvaNanInputs.EvaLinearVelCmS = FVector(std::numeric_limits<double>::quiet_NaN(), 0.0, 0.0);
	EvaNanInputs.EvaAngularVelDegS = FVector(0.0, std::numeric_limits<double>::infinity(), 0.0);
	const FSpaceShipErgonomicPoseTarget EvaNanSafe = Solver.EvaluateLocalPose(
		ESpaceShipStationAnimMode::ZeroGEvaFloat, EvaNanInputs, 0.0f);
	TestTrue(TEXT("Zero-G EVA sanitizes NaN/Inf inputs cleanly"),
		IsVectorFinite(EvaNanSafe.PelvisLocationLocalCm)
		&& IsVectorFinite(EvaNanSafe.LeftHandTarget.LocationCm)
		&& IsVectorFinite(EvaNanSafe.RightHandTarget.LocationCm)
		&& FMath::IsFinite(EvaNanSafe.ZeroGLimbFloatPhase));

	// -------------------------------------------------------------------------
	// 7. Full 6-DOF Ship Transform Invariance (Orbit, Banking, Inverted, Curved Planet)
	// -------------------------------------------------------------------------
	const FTransform ShipTransforms[4] = {
		// 0: Deep-space orbital translation, level attitude
		FTransform(FRotator(0.0f, 35.0f, 0.0f), FVector(125000.0, -45000.0, 82000.0)),
		// 1: Steep banking combat climb (Pitch=+42, Yaw=-118, Roll=+78)
		FTransform(FRotator(42.0f, -118.0f, 78.0f), FVector(-340000.0, 910000.0, 145000.0)),
		// 2: Fully inverted upside-down zero-G flyby (Roll=180)
		FTransform(FRotator(-12.0f, 165.0f, 180.0f), FVector(50000.0, 620000.0, -180000.0)),
		// 3: Landed on curved planet at 45-deg latitude with ship-local station offset
		FSpaceShipErgonomicSolver::ComposeStationWorldTransform(
			FTransform(FRotator(45.0f, 22.0f, -31.0f), FVector(4200000.0, -1800000.0, 4200000.0)),
			FTransform(FRotator(0.0f, 90.0f, 0.0f), FVector(640.0, -120.0, 185.0))),
	};

	const ESpaceShipStationAnimMode InvarianceModes[4] = {
		ESpaceShipStationAnimMode::PilotHotas,
		ESpaceShipStationAnimMode::TurretGunnerConsole,
		ESpaceShipStationAnimMode::BunkSleep,
		ESpaceShipStationAnimMode::ZeroGEvaFloat,
	};

	FSpacePilotFlightInputs DynamicInputs = BankRightInputs;
	DynamicInputs.Yaw = -0.6f;
	DynamicInputs.Throttle = 0.85f;
	DynamicInputs.TurretAimYawDeg = -45.0f;
	DynamicInputs.TurretAimPitchDeg = 25.0f;
	DynamicInputs.EvaLinearVelCmS = FVector(180.0, -90.0, 45.0);
	DynamicInputs.TimeSec = 1.75f;

	for (int32 ModeIdx = 0; ModeIdx < 4; ++ModeIdx)
	{
		Solver.ResetBlendState();
		const FSpaceShipErgonomicPoseTarget LocalPose = Solver.EvaluateLocalPose(
			InvarianceModes[ModeIdx], DynamicInputs, 0.0f);
		const double LocalPelvisToRightHand = FVector::Dist(LocalPose.PelvisLocationLocalCm, LocalPose.RightHandTarget.LocationCm);
		const double LocalPelvisToLeftHand = FVector::Dist(LocalPose.PelvisLocationLocalCm, LocalPose.LeftHandTarget.LocationCm);
		const double LocalHandSpan = FVector::Dist(LocalPose.LeftHandTarget.LocationCm, LocalPose.RightHandTarget.LocationCm);
		const double LocalPelvisToLeftFoot = FVector::Dist(LocalPose.PelvisLocationLocalCm, LocalPose.LeftFootTarget.LocationCm);
		const double LocalPelvisToHeadLook = FVector::Dist(LocalPose.PelvisLocationLocalCm, LocalPose.HeadLookTarget);
		const FQuat LocalRelRightHandQ = LocalPose.PelvisRotationLocal.Quaternion().Inverse()
			* LocalPose.RightHandTarget.Rotation.Quaternion();

		for (int32 XfIdx = 0; XfIdx < 4; ++XfIdx)
		{
			const FTransform& StationXf = ShipTransforms[XfIdx];
			const FSpaceShipErgonomicPoseTarget WorldPose = FSpaceShipErgonomicSolver::ComputeStationWorldTargets(
				LocalPose, StationXf);

			TestTrue(TEXT("ComputeStationWorldTargets marks pose as world space"), WorldPose.bIsWorldSpace);
			TestTrue(TEXT("6-DOF transform preserves Pelvis->RightHand distance"),
				FMath::IsNearlyEqual(
					FVector::Dist(WorldPose.PelvisLocationWorldCm, WorldPose.RightHandTarget.LocationCm),
					LocalPelvisToRightHand,
					0.01));
			TestTrue(TEXT("6-DOF transform preserves Pelvis->LeftHand distance"),
				FMath::IsNearlyEqual(
					FVector::Dist(WorldPose.PelvisLocationWorldCm, WorldPose.LeftHandTarget.LocationCm),
					LocalPelvisToLeftHand,
					0.01));
			TestTrue(TEXT("6-DOF transform preserves LeftHand<->RightHand span"),
				FMath::IsNearlyEqual(
					FVector::Dist(WorldPose.LeftHandTarget.LocationCm, WorldPose.RightHandTarget.LocationCm),
					LocalHandSpan,
					0.01));
			TestTrue(TEXT("6-DOF transform preserves Pelvis->LeftFoot distance"),
				FMath::IsNearlyEqual(
					FVector::Dist(WorldPose.PelvisLocationWorldCm, WorldPose.LeftFootTarget.LocationCm),
					LocalPelvisToLeftFoot,
					0.01));
			TestTrue(TEXT("6-DOF transform preserves Pelvis->HeadLookTarget distance"),
				FMath::IsNearlyEqual(
					FVector::Dist(WorldPose.PelvisLocationWorldCm, WorldPose.HeadLookTarget),
					LocalPelvisToHeadLook,
					0.05));

			// Exact inverse-transform round-trip recovery.
			const FVector RecoveredRightHand = StationXf.InverseTransformPosition(WorldPose.RightHandTarget.LocationCm);
			const FVector RecoveredPelvis = StationXf.InverseTransformPosition(WorldPose.PelvisLocationWorldCm);
			TestTrue(TEXT("6-DOF inverse transform recovers exact local right hand effector"),
				RecoveredRightHand.Equals(LocalPose.RightHandTarget.LocationCm, 0.01));
			TestTrue(TEXT("6-DOF inverse transform recovers exact local pelvis"),
				RecoveredPelvis.Equals(LocalPose.PelvisLocationLocalCm, 0.01));

			// Relative orientation between pelvis and right hand must remain identical under any 6-DOF rotation.
			const FQuat WorldRelRightHandQ = WorldPose.PelvisRotationWorld.Quaternion().Inverse()
				* WorldPose.RightHandTarget.Rotation.Quaternion();
			const double AngDiffRad = LocalRelRightHandQ.AngularDistance(WorldRelRightHandQ);
			TestTrue(TEXT("6-DOF transform preserves relative Pelvis->RightHand rotation"),
				AngDiffRad < 0.005);
		}
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
