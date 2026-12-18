// Phase B Vertical Slice 1 — Lane 2 (Track B2-Anim): Planet-Up Motion Matching, FBIK, Retirement Guards & RigLogic Face LOD Tests.
#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Misc/AutomationTest.h"
#include "Misc/MemStack.h"
#include "Misc/PackageName.h"
#include "PoseSearch/PoseSearchDatabase.h"
#if WITH_EDITOR
#include "PoseSearch/PoseSearchDerivedData.h"
#endif
#include "PoseSearch/PoseSearchHistory.h"
#include "PoseSearch/PoseSearchLibrary.h"
#include "PoseSearch/PoseSearchSchema.h"
#include "SpaceAnimInstance.h"
#include "SpaceFaceAnimInstance.h"
#include "SpaceMetaHuman.h"
#include "SpaceNpcSchedule.h"
#include "UObject/Package.h"

namespace
{
	float FindRigLogicCurve(const SpaceMetaHuman::FRigLogicCurveFrame& Frame, const FName CurveName, bool& bOutFound)
	{
		for (const TPair<FName, float>& Pair : Frame.Curves)
		{
			if (Pair.Key == CurveName)
			{
				bOutFound = true;
				return Pair.Value;
			}
		}
		bOutFound = false;
		return -1.0f;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceAnimPipelineTest,
	"SpaceGame.Animation.PhaseBPipeline",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceAnimPipelineTest::RunTest(const FString& Parameters)
{
	// ------------------------------------------------------------------------
	// 1. Planet-Up Tangent-Frame Velocity & Trajectory Invariance
	//    (Standard +Z, Equatorial, South Pole, and 35-deg Banked Ship Deck)
	// ------------------------------------------------------------------------
	struct FSurfaceFrame
	{
		const TCHAR* Label;
		FQuat Orientation;
	};
	const TArray<FSurfaceFrame> Frames = {
		{TEXT("FlatZUp"),          FQuat::Identity},
		{TEXT("EquatorialXUp"),    FRotationMatrix::MakeFromZX(FVector(1.0, 0.0, 0.0), FVector(0.0, 1.0, 0.0)).ToQuat()},
		{TEXT("SouthPolarNegZUp"), FRotationMatrix::MakeFromZX(FVector(0.0, 0.0, -1.0), FVector(0.0, 1.0, 0.0)).ToQuat()},
		{TEXT("Banked35ShipDeck"), FRotator(18.0, 42.0, 35.0).Quaternion()},
	};

	const FVector2D ExpectedLocalVelCm(145.0, -38.0);
	const FVector2D DesiredLocalVelCm(180.0, 24.0);
	const float TestYawDeltaRad = 0.52f;

	TArray<FVector2D> RefPositionsCm;
	TArray<float> RefYawsRad;
	USpaceAnimInstance::BuildLocalTangentTrajectory(
		ExpectedLocalVelCm, DesiredLocalVelCm, TestYawDeltaRad, RefPositionsCm, RefYawsRad);

	TestEqual(TEXT("Local tangent trajectory emits 6 canonical MotionTrajectory samples"), RefPositionsCm.Num(), 6);
	TestEqual(TEXT("Local tangent trajectory yaw array matches 6 samples"), RefYawsRad.Num(), 6);
	if (RefPositionsCm.Num() == 6 && RefYawsRad.Num() == 6)
	{
		TestTrue(TEXT("Past sample t=-0.4s lies behind origin along local +X"), RefPositionsCm[0].X < -10.0);
		TestTrue(TEXT("Present sample t=0.0s sits at exact origin"), RefPositionsCm[2].Equals(FVector2D::ZeroVector, 1.0e-4));
		TestTrue(TEXT("Future samples progress monotonically forward"),
			RefPositionsCm[3].X > 0.0 && RefPositionsCm[4].X > RefPositionsCm[3].X && RefPositionsCm[5].X > RefPositionsCm[4].X);
		TestTrue(TEXT("Future yaw eases monotonically toward target yaw"),
			RefYawsRad[3] > 0.0f && RefYawsRad[4] > RefYawsRad[3] && RefYawsRad[5] > RefYawsRad[4] && RefYawsRad[5] <= TestYawDeltaRad + 1.0e-4f);
	}

	for (const FSurfaceFrame& Frame : Frames)
	{
		const FVector FrameUp = Frame.Orientation.GetUpVector();
		const FVector FrameFwd = Frame.Orientation.GetForwardVector();
		const FVector FrameRight = FVector::CrossProduct(FrameUp, FrameFwd).GetSafeNormal();
		// Add a 22 cm/s vertical perturbation along PlanetUpWorld; tangent projection must strip it out completely!
		const FVector WorldVelCm = FrameFwd * ExpectedLocalVelCm.X + FrameRight * ExpectedLocalVelCm.Y + FrameUp * 22.0;
		const FVector2D Projected = USpaceAnimInstance::ProjectVelocityToPlanetTangent(WorldVelCm, FrameFwd, FrameUp);

		TestTrue(
			FString::Printf(TEXT("%s tangent velocity projection matches exact (145, -38) cm/s (got %.2f, %.2f)"),
				Frame.Label, Projected.X, Projected.Y),
			Projected.Equals(ExpectedLocalVelCm, 1.0e-2));

		TArray<FVector2D> FramePos;
		TArray<float> FrameYaw;
		USpaceAnimInstance::BuildLocalTangentTrajectory(Projected, DesiredLocalVelCm, TestYawDeltaRad, FramePos, FrameYaw);
		TestEqual(FString::Printf(TEXT("%s trajectory count == 6"), Frame.Label), FramePos.Num(), 6);
		if (FramePos.Num() == 6 && RefPositionsCm.Num() == 6)
		{
			for (int32 SampleIdx = 0; SampleIdx < 6; ++SampleIdx)
			{
				TestTrue(
					FString::Printf(TEXT("%s sample %d invariant to rotated planet/deck normal"), Frame.Label, SampleIdx),
					FramePos[SampleIdx].Equals(RefPositionsCm[SampleIdx], 1.0e-2)
						&& FMath::IsNearlyEqual(FrameYaw[SampleIdx], RefYawsRad[SampleIdx], 1.0e-3f));
			}
		}

		// Verify 4-segment look-at clamp stays strictly inside +/-70 deg even for 150-deg behind/overhead targets.
		const FVector ActorOriginCm(1000.0, -400.0, 250.0);
		const FVector ExtremeTargetCm = ActorOriginCm - FrameFwd * 200.0 + FrameRight * 180.0 + FrameUp * 500.0;
		float ClampedYaw = 0.0f;
		float ClampedPitch = 0.0f;
		USpaceAnimInstance::ComputeClampedLookAtAngles(ActorOriginCm, FrameFwd, FrameUp, ExtremeTargetCm, ClampedYaw, ClampedPitch);
		constexpr float MaxLookDegRad = 70.0f * (UE_PI / 180.0f) + 1.0e-3f;
		TestTrue(
			FString::Printf(TEXT("%s look-at yaw/pitch clamped within +/-70 deg (yaw=%.3f pitch=%.3f)"), Frame.Label, ClampedYaw, ClampedPitch),
			FMath::Abs(ClampedYaw) <= MaxLookDegRad && FMath::Abs(ClampedPitch) <= MaxLookDegRad);
	}

	// ------------------------------------------------------------------------
	// 2. StraightenSpine & SitAstride Retirement Guards + Telemetry Counters
	// ------------------------------------------------------------------------
	USpaceAnimInstance::ResetPipelineTelemetryCounters();
	TestFalse(TEXT("StraightenSpine disabled on MetaHumans (default)"),
		USpaceAnimInstance::ShouldApplyStraightenSpine(true, false));
	TestFalse(TEXT("StraightenSpine stays disabled on MetaHumans even with hard-suit flag"),
		USpaceAnimInstance::ShouldApplyStraightenSpine(true, true));
	TestTrue(TEXT("StraightenSpine preserved for legacy non-MetaHuman EVA spacesuits"),
		USpaceAnimInstance::ShouldApplyStraightenSpine(false, false));

	TestFalse(TEXT("SitAstride retired whenever character is in a Smart-Object slot"),
		USpaceAnimInstance::ShouldApplySitAstride(true, true));
	TestFalse(TEXT("SitAstride inactive when Ride.bOn is false"),
		USpaceAnimInstance::ShouldApplySitAstride(false, false));
	TestTrue(TEXT("SitAstride preserved strictly for speeder bikes (Ride.bOn && !bInSmartObjectSlot)"),
		USpaceAnimInstance::ShouldApplySitAstride(true, false));

	TestEqual(TEXT("StraightenSpine MetaHuman call telemetry starts at 0"),
		USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount(), 0);
	TestEqual(TEXT("SitAstride SmartObject call telemetry starts at 0"),
		USpaceAnimInstance::GetSitAstrideSmartObjectCallCount(), 0);
	TestNotNull(TEXT("ResolveBodyAnimClass falls back cleanly to USpaceAnimInstance when ABP not baked"),
		SpaceMetaHuman::ResolveBodyAnimClass());

	// ------------------------------------------------------------------------
	// 3. MetaHuman Face LOD Tiering (< 18 m & <= 16 Near Cap, 18-45 m Mid, > 45 m Far)
	// ------------------------------------------------------------------------
	TestEqual(TEXT("MaxActiveNearFaceCount locked at 16"), SpaceMetaHuman::MaxActiveNearFaceCount, 16);
	TestEqual(TEXT("MaxMidLodCount locked at 48"), SpaceMetaHuman::MaxMidLodCount, 48);

	TestEqual(TEXT("4.5 m with 0 active near faces -> NearRigLogic"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(450.0f, 0)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::NearRigLogic));
	TestEqual(TEXT("17.99 m with 15 active near faces -> NearRigLogic"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(1799.0f, 15)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::NearRigLogic));
	TestEqual(TEXT("4.5 m when active near cap (16) reached -> demoted to MidLeaderPose"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(450.0f, 16)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::MidLeaderPose));
	TestEqual(TEXT("18.0 m boundary -> MidLeaderPose"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(1800.0f, 0)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::MidLeaderPose));
	TestEqual(TEXT("45.0 m boundary -> MidLeaderPose"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(4500.0f, 0)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::MidLeaderPose));
	TestEqual(TEXT("45.01 m -> FarCards"),
		static_cast<uint8>(SpaceMetaHuman::EvaluateFaceLodTier(4501.0f, 0)),
		static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::FarCards));

	// ------------------------------------------------------------------------
	// 4. All 13 Official UE 5.8 CTRL_expressions_* RigLogic DNA Curves x 4 Moods
	// ------------------------------------------------------------------------
	const TArray<FName> OfficialDnaCurves = {
		FName(TEXT("CTRL_expressions_mouthCornerPullL")),
		FName(TEXT("CTRL_expressions_mouthCornerPullR")),
		FName(TEXT("CTRL_expressions_mouthCornerDepressL")),
		FName(TEXT("CTRL_expressions_mouthCornerDepressR")),
		FName(TEXT("CTRL_expressions_browRaiseInL")),
		FName(TEXT("CTRL_expressions_browRaiseInR")),
		FName(TEXT("CTRL_expressions_browDownL")),
		FName(TEXT("CTRL_expressions_browDownR")),
		FName(TEXT("CTRL_expressions_eyeCheekRaiseL")),
		FName(TEXT("CTRL_expressions_eyeCheekRaiseR")),
		FName(TEXT("CTRL_expressions_mouthPressU")),
		FName(TEXT("CTRL_expressions_eyeSquintInnerL")),
		FName(TEXT("CTRL_expressions_eyeSquintInnerR")),
	};

	const ESpaceConversationMood AllMoods[4] = {
		ESpaceConversationMood::Neutral,
		ESpaceConversationMood::Cheerful,
		ESpaceConversationMood::Defensive,
		ESpaceConversationMood::Angry,
	};

	SpaceMetaHuman::FRigLogicCurveFrame MoodFrames[4];
	for (int32 MoodIdx = 0; MoodIdx < 4; ++MoodIdx)
	{
		FSpaceNpcAnimBridgeState MoodBridge;
		MoodBridge.bMetaHumanPipelineActive = true;
		MoodBridge.Mood = AllMoods[MoodIdx];
		MoodBridge.ViewerDistanceCm = 350.0f;

		MoodFrames[MoodIdx] = SpaceMetaHuman::EvaluateRigLogicDnaCurves(MoodBridge);
		TestEqual(
			FString::Printf(TEXT("Mood %d emits exact 13 official CTRL_expressions_* DNA curves"), MoodIdx),
			MoodFrames[MoodIdx].Curves.Num(),
			13);

		for (const FName ExpectedCurve : OfficialDnaCurves)
		{
			bool bFound = false;
			const float Val = FindRigLogicCurve(MoodFrames[MoodIdx], ExpectedCurve, bFound);
			TestTrue(
				FString::Printf(TEXT("Mood %d contains curve %s in [0, 1]"), MoodIdx, *ExpectedCurve.ToString()),
				bFound && FMath::IsFinite(Val) && Val >= 0.0f && Val <= 1.0f);
		}

		// Null-owner UpdateFaceLodAndRigLogic must resolve tier safely without crashing.
		TestEqual(
			FString::Printf(TEXT("UpdateFaceLodAndRigLogic(nullptr) returns NearRigLogic at 3.5 m (mood %d)"), MoodIdx),
			static_cast<uint8>(SpaceMetaHuman::UpdateFaceLodAndRigLogic(nullptr, MoodBridge, 0)),
			static_cast<uint8>(SpaceMetaHuman::EFaceLodTier::NearRigLogic));
	}

	// Verify distinct signatures across all 4 moods (Neutral=0, Cheerful=1, Defensive=2, Angry=3).
	bool bTmpFound = false;
	const float NeutralSmile = FindRigLogicCurve(MoodFrames[0], FName(TEXT("CTRL_expressions_mouthCornerPullL")), bTmpFound);
	const float CheerfulSmile = FindRigLogicCurve(MoodFrames[1], FName(TEXT("CTRL_expressions_mouthCornerPullL")), bTmpFound);
	const float DefensiveFrown = FindRigLogicCurve(MoodFrames[2], FName(TEXT("CTRL_expressions_mouthCornerDepressL")), bTmpFound);
	const float AngryFrown = FindRigLogicCurve(MoodFrames[3], FName(TEXT("CTRL_expressions_mouthCornerDepressL")), bTmpFound);
	const float DefensiveBrow = FindRigLogicCurve(MoodFrames[2], FName(TEXT("CTRL_expressions_browDownL")), bTmpFound);
	const float AngryBrow = FindRigLogicCurve(MoodFrames[3], FName(TEXT("CTRL_expressions_browDownL")), bTmpFound);
	const float AngryJaw = FindRigLogicCurve(MoodFrames[3], FName(TEXT("CTRL_expressions_mouthPressU")), bTmpFound);

	TestTrue(TEXT("Cheerful smile (> 0.65) distinctly exceeds Neutral smile"), CheerfulSmile > 0.65f && CheerfulSmile > NeutralSmile + 0.4f);
	TestTrue(TEXT("Angry frown (> 0.60) exceeds Defensive frown (> 0.25)"), AngryFrown > 0.60f && DefensiveFrown > 0.25f && AngryFrown > DefensiveFrown);
	TestTrue(TEXT("Angry brow furrow (> 0.80) exceeds Defensive (> 0.40)"), AngryBrow > 0.80f && DefensiveBrow > 0.40f && AngryBrow > DefensiveBrow);
	TestTrue(TEXT("Angry jaw clench mouthPressU (> 0.75) strongly engaged"), AngryJaw > 0.75f);

	// Verify live speaking modulation keeps all 13 DNA curves strictly in [0, 1].
	FSpaceNpcAnimBridgeState SpeakingBridge;
	SpeakingBridge.bMetaHumanPipelineActive = true;
	SpeakingBridge.Mood = ESpaceConversationMood::Cheerful;
	SpeakingBridge.bIsSpeaking = true;
	SpeakingBridge.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
		ESpaceConversationMood::Cheerful, true, ESpaceConversationGesture::LaughCheerful, 1.3f, false, 1.0f);
	const SpaceMetaHuman::FRigLogicCurveFrame SpeakFrame = SpaceMetaHuman::EvaluateRigLogicDnaCurves(SpeakingBridge);
	TestEqual(TEXT("Speaking RigLogic frame emits 13 DNA curves"), SpeakFrame.Curves.Num(), 13);
	for (const TPair<FName, float>& Entry : SpeakFrame.Curves)
	{
		TestTrue(
			FString::Printf(TEXT("Speaking curve %s strictly in [0, 1] (%.3f)"), *Entry.Key.ToString(), Entry.Value),
			FMath::IsFinite(Entry.Value) && Entry.Value >= 0.0f && Entry.Value <= 1.0f);
	}

	// ------------------------------------------------------------------------
	// 5. Native UE 5.8 PoseSearch Motion Matching: BuildTangentTrajectory,
	//    SelectMotionMatchingDatabasePath & Live UPoseSearchLibrary::MotionMatch
	// ------------------------------------------------------------------------
	{
		// 5A. Deterministic 7-sample FTransformTrajectory in character-local tangent space
		const FTransformTrajectory SteadyTraj = USpaceAnimInstance::BuildTangentTrajectory(
			FVector2D(150.0, 0.0), 0.52f, 150.0f);
		TestEqual(TEXT("BuildTangentTrajectory emits exact 7 samples"), SteadyTraj.Samples.Num(), 7);
		static constexpr float ExpectedTimes[7] = {-0.4f, -0.2f, -0.1f, 0.0f, 0.2f, 0.4f, 0.6f};
		if (SteadyTraj.Samples.Num() == 7)
		{
			for (int32 Idx = 0; Idx < 7; ++Idx)
			{
				const FTransformTrajectorySample& S = SteadyTraj.Samples[Idx];
				TestTrue(
					FString::Printf(TEXT("Trajectory sample %d TimeInSeconds == %.1f"), Idx, ExpectedTimes[Idx]),
					FMath::IsNearlyEqual(S.TimeInSeconds, ExpectedTimes[Idx], 1.0e-4f));
				TestTrue(
					FString::Printf(TEXT("Trajectory sample %d stays strictly in tangent plane (Z==0)"), Idx),
					FMath::IsNearlyZero(S.Position.Z, 1.0e-4));
				TestTrue(
					FString::Printf(TEXT("Trajectory sample %d Facing quaternion is unit-length"), Idx),
					FMath::IsNearlyEqual(S.Facing.Size(), 1.0, 1.0e-3));
			}
			TestTrue(TEXT("Past sample t=-0.4s sits behind origin at (-60, 0, 0)"),
				SteadyTraj.Samples[0].Position.Equals(FVector(-60.0, 0.0, 0.0), 1.0e-2));
			TestTrue(TEXT("Present sample t=0.0s sits at exact origin with Identity facing"),
				SteadyTraj.Samples[3].Position.Equals(FVector::ZeroVector, 1.0e-4)
				&& SteadyTraj.Samples[3].Facing.Equals(FQuat::Identity, 1.0e-4));
			TestTrue(TEXT("Future samples progress monotonically forward along +X"),
				SteadyTraj.Samples[4].Position.X > 0.0
				&& SteadyTraj.Samples[5].Position.X > SteadyTraj.Samples[4].Position.X
				&& SteadyTraj.Samples[6].Position.X > SteadyTraj.Samples[5].Position.X);

			const double Yaw4 = SteadyTraj.Samples[4].Facing.Rotator().Yaw;
			const double Yaw5 = SteadyTraj.Samples[5].Facing.Rotator().Yaw;
			const double Yaw6 = SteadyTraj.Samples[6].Facing.Rotator().Yaw;
			TestTrue(TEXT("Future trajectory facing yaws monotonically toward target"),
				Yaw4 > 0.0 && Yaw5 > Yaw4 && Yaw6 > Yaw5);
		}

		// Idle & braking trajectories must stay finite and well-behaved
		const FTransformTrajectory IdleTraj = USpaceAnimInstance::BuildTangentTrajectory(FVector2D::ZeroVector, 0.0f, 0.0f);
		TestEqual(TEXT("Idle BuildTangentTrajectory emits 7 samples"), IdleTraj.Samples.Num(), 7);
		for (const FTransformTrajectorySample& S : IdleTraj.Samples)
		{
			TestTrue(TEXT("Idle trajectory sample at origin with Identity facing"),
				S.Position.Equals(FVector::ZeroVector, 1.0e-4) && S.Facing.Equals(FQuat::Identity, 1.0e-4));
		}

		const FTransformTrajectory BrakeTraj = USpaceAnimInstance::BuildTangentTrajectory(FVector2D::ZeroVector, 0.0f, 160.0f);
		if (BrakeTraj.Samples.Num() == 7)
		{
			TestTrue(TEXT("Braking past sample lies behind origin and future decelerates smoothly"),
				BrakeTraj.Samples[0].Position.X < -10.0
				&& BrakeTraj.Samples[6].Position.X > 0.0
				&& BrakeTraj.Samples[6].Position.X < 160.0 * 0.6);
		}

		// 5B. Deterministic Motion Matching database routing across all 11 canonical routes + Smart-Object exclusion
		{
			FSpaceNpcAnimBridgeState RouteBridge;
			RouteBridge.bMetaHumanPipelineActive = true;

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
			TestEqual(TEXT("CarryCargoCrateTwoHand routes to PSD_Carry_CargoCrate"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 110.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Carry_CargoCrate")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
			TestEqual(TEXT("CombatCoverHigh routes to PSD_Combat_CoverHigh"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Rifle, 60.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverHigh")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverLow;
			TestEqual(TEXT("CoverLow routes to PSD_Combat_CoverLow"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Rifle, 60.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverLow")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::HandToHandGuard;
			TestEqual(TEXT("HandToHandGuard routes to PSD_Combat_UnarmedCQC"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 110.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Combat_UnarmedCQC")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
			TestEqual(TEXT("Rifle ADS slow routes to PSD_Armed_Rifle_ADS"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Rifle, 120.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_ADS")));
			TestEqual(TEXT("Rifle ADS fast (>=260 cm/s) routes to PSD_Armed_Rifle_LowReady"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Rifle, 320.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_LowReady")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
			TestEqual(TEXT("Rifle LowReady routes to PSD_Armed_Rifle_LowReady"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Rifle, 150.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_LowReady")));
			RouteBridge.bWeaponPistol = true;
			TestEqual(TEXT("Pistol LowReady routes to PSD_Armed_Rifle_LowReady"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Pistol, 150.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_LowReady")));
			RouteBridge.bWeaponPistol = false;

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::Jog;
			TestEqual(TEXT("Unarmed Jog (>=260 cm/s) routes to PSD_Unarmed_JogSprint"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 300.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::BriskWalk;
			TestEqual(TEXT("Unarmed BriskWalk (140..260 cm/s) routes to PSD_Unarmed_WalkBrisk"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 180.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkBrisk")));

			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::RelaxedWalk;
			TestEqual(TEXT("Unarmed RelaxedWalk (<140 cm/s) routes to PSD_Unarmed_WalkRelaxed"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 100.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkRelaxed")));
			TestEqual(TEXT("Unarmed Idle (0 cm/s) routes to PSD_Unarmed_WalkRelaxed"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 0.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkRelaxed")));

			RouteBridge.bInSmartObjectSlot = true;
			RouteBridge.ActiveSlotKind = SpaceNpcSlotIds::SitPlazaBench();
			TestTrue(TEXT("Fixed Smart-Object slot returns empty database path"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 0.0f).IsEmpty());

			RouteBridge.bInSmartObjectSlot = false;
			RouteBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::SeatedPilotPrimary;
			TestTrue(TEXT("SeatedPilotPrimary overlay returns empty database path"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(RouteBridge, ESpaceStance::Unarmed, 0.0f).IsEmpty());
		}

		// 5C. Live UPoseSearchDatabase load + UPoseSearchLibrary::MotionMatch verification when indexed poses exist
		const FString WalkDbPath = TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkRelaxed");
		if (FPackageName::DoesPackageExist(WalkDbPath))
		{
			UPoseSearchDatabase* WalkDb = LoadObject<UPoseSearchDatabase>(
				nullptr, *WalkDbPath, nullptr, LOAD_Quiet | LOAD_NoWarn);
			bool bWalkDbReady = IsValid(WalkDb) && IsValid(WalkDb->Schema.Get()) && WalkDb->GetNumAnimationAssets() > 0;
#if WITH_EDITOR
			if (bWalkDbReady)
			{
				const UE::PoseSearch::EAsyncBuildIndexResult BuildRes =
					UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
						WalkDb,
						UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest | UE::PoseSearch::ERequestAsyncBuildFlag::WaitForCompletion);
				bWalkDbReady = (BuildRes == UE::PoseSearch::EAsyncBuildIndexResult::Success);
			}
#endif
			if (bWalkDbReady && WalkDb->GetSearchIndex().GetNumPoses() > 0)
			{
				USkeletalMeshComponent* TestSkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
				USpaceAnimInstance* TestAnimInst = NewObject<USpaceAnimInstance>(TestSkelComp);
				UE::PoseSearch::FPoseHistory TestHistory;
				TestHistory.Initialize_AnyThread(8, 0.05f);
				TestHistory.SetTrajectory(
					USpaceAnimInstance::BuildTangentTrajectory(FVector2D(120.0, 0.0), 0.0f, 120.0f),
					1.0f);

				const FPoseSearchContinuingProperties ContinuingProps{};
				const FPoseSearchFutureProperties FutureProps{};
				const FPoseSearchEvent SearchEvent{};

				const UObject* AnimContextsArr[1] = { TestAnimInst };
				const UE::PoseSearch::FRole RolesArr[1] = { UE::PoseSearch::DefaultRole };
				const UE::PoseSearch::IPoseHistory* PoseHistoriesArr[1] = { &TestHistory };
				const UObject* AssetsToSearchArr[1] = { WalkDb };

				FMemMark MotionMatchMemMark(FMemStack::Get());
PRAGMA_DISABLE_DEPRECATION_WARNINGS
				const UE::PoseSearch::FSearchResult LiveResult = UPoseSearchLibrary::MotionMatch(
					TArrayView<const UObject*>(AnimContextsArr, 1),
					TArrayView<const UE::PoseSearch::FRole>(RolesArr, 1),
					TArrayView<const UE::PoseSearch::IPoseHistory*>(PoseHistoriesArr, 1),
					TArrayView<const UObject*>(AssetsToSearchArr, 1),
					ContinuingProps,
					FutureProps,
					SearchEvent);
PRAGMA_ENABLE_DEPRECATION_WARNINGS

				TestTrue(TEXT("Live UPoseSearchLibrary::MotionMatch returns a valid FSearchResult"),
					LiveResult.IsValid());
				const UObject* MatchedAsset = LiveResult.GetCurrentResultAnimationAsset();
				TestNotNull(TEXT("Live MotionMatch returns a non-null animation asset"), MatchedAsset);
				TestTrue(TEXT("Live MotionMatch asset time & pose cost are finite"),
					FMath::IsFinite(LiveResult.GetAssetTime())
					&& FMath::IsFinite(static_cast<float>(LiveResult.PoseCost)));
				AddInfo(FString::Printf(
					TEXT("Live MotionMatch PASS: db=%s assets=%d indexed_poses=%d matched=%s time=%.3f cost=%.4f"),
					*WalkDb->GetName(),
					WalkDb->GetNumAnimationAssets(),
					WalkDb->GetSearchIndex().GetNumPoses(),
					MatchedAsset ? *MatchedAsset->GetName() : TEXT("NONE"),
					LiveResult.GetAssetTime(),
					static_cast<float>(LiveResult.PoseCost)));
			}
			else
			{
				AddInfo(FString::Printf(
					TEXT("WalkDb %s present but not yet indexed (assets=%d, ready=%d); run configure_motion_matching_schemas.py to index."),
					*WalkDbPath,
					IsValid(WalkDb) ? WalkDb->GetNumAnimationAssets() : 0,
					bWalkDbReady ? 1 : 0));
			}
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceMotionMatchingAllDatabasesTest,
	"SpaceGame.Animation.MotionMatchingAllDatabases",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceMotionMatchingAllDatabasesTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	const TArray<FString> AllDbPaths = USpaceAnimInstance::GetAllCanonicalMotionMatchingDatabasePaths();
	TestEqual(TEXT("Canonical Motion Matching database registry has exact 11 databases"), AllDbPaths.Num(), 11);

	USkeletalMeshComponent* TestSkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	USpaceAnimInstance* TestAnimInst = NewObject<USpaceAnimInstance>(TestSkelComp);
	TestNotNull(TEXT("Transient USpaceAnimInstance created for multi-database MotionMatch sweep"), TestAnimInst);

	int32 ValidDbs = 0;
	int32 TotalAssets = 0;
	int32 TotalIndexedPoses = 0;

	for (const FString& DbPath : AllDbPaths)
	{
		const bool bExists = FPackageName::DoesPackageExist(DbPath);
		TestTrue(FString::Printf(TEXT("Database package exists: %s"), *DbPath), bExists);
		if (!bExists)
		{
			continue;
		}

		UPoseSearchDatabase* Db = LoadObject<UPoseSearchDatabase>(
			nullptr, *DbPath, nullptr, LOAD_Quiet | LOAD_NoWarn);
		TestNotNull(FString::Printf(TEXT("Loaded UPoseSearchDatabase: %s"), *DbPath), Db);
		if (!IsValid(Db))
		{
			continue;
		}

		const int32 AssetCount = Db->GetNumAnimationAssets();
		TestNotNull(FString::Printf(TEXT("%s has bound UPoseSearchSchema"), *Db->GetName()), Db->Schema.Get());
		TestTrue(
			FString::Printf(TEXT("%s has > 0 animation assets (got %d)"), *Db->GetName(), AssetCount),
			AssetCount > 0);

		bool bDbReady = IsValid(Db->Schema.Get()) && AssetCount > 0;
#if WITH_EDITOR
		if (bDbReady)
		{
			const UE::PoseSearch::EAsyncBuildIndexResult BuildRes =
				UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
					Db,
					UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest | UE::PoseSearch::ERequestAsyncBuildFlag::WaitForCompletion);
			TestEqual(
				FString::Printf(TEXT("%s RequestAsyncBuildIndex returns Success"), *Db->GetName()),
				static_cast<int32>(BuildRes),
				static_cast<int32>(UE::PoseSearch::EAsyncBuildIndexResult::Success));
			bDbReady = (BuildRes == UE::PoseSearch::EAsyncBuildIndexResult::Success);
		}
#endif
		if (!bDbReady)
		{
			continue;
		}

		const int32 NumPoses = Db->GetSearchIndex().GetNumPoses();
		TestTrue(
			FString::Printf(TEXT("%s has > 0 indexed KD-tree poses (got %d)"), *Db->GetName(), NumPoses),
			NumPoses > 0);
		if (NumPoses <= 0)
		{
			continue;
		}

		// Choose a realistic query trajectory tailored to each database's movement domain.
		FVector2D QueryVelCm(120.0, 0.0);
		float QuerySpeedCm = 120.0f;
		if (DbPath.Contains(TEXT("JogSprint")))
		{
			QueryVelCm = FVector2D(340.0, 0.0);
			QuerySpeedCm = 340.0f;
		}
		else if (DbPath.Contains(TEXT("WalkBrisk")))
		{
			QueryVelCm = FVector2D(190.0, 0.0);
			QuerySpeedCm = 190.0f;
		}
		else if (DbPath.Contains(TEXT("Seated")))
		{
			QueryVelCm = FVector2D::ZeroVector;
			QuerySpeedCm = 0.0f;
		}
		else if (DbPath.Contains(TEXT("Cover")) || DbPath.Contains(TEXT("ADS")) || DbPath.Contains(TEXT("CQC")))
		{
			QueryVelCm = FVector2D(90.0, 20.0);
			QuerySpeedCm = 92.0f;
		}

		UE::PoseSearch::FPoseHistory TestHistory;
		TestHistory.Initialize_AnyThread(8, 0.05f);
		TestHistory.SetTrajectory(
			USpaceAnimInstance::BuildTangentTrajectory(QueryVelCm, 0.0f, QuerySpeedCm),
			1.0f);

		const FPoseSearchContinuingProperties ContinuingProps{};
		const FPoseSearchFutureProperties FutureProps{};
		const FPoseSearchEvent SearchEvent{};

		const UObject* AnimContextsArr[1] = { TestAnimInst };
		const UE::PoseSearch::FRole RolesArr[1] = { UE::PoseSearch::DefaultRole };
		const UE::PoseSearch::IPoseHistory* PoseHistoriesArr[1] = { &TestHistory };
		const UObject* AssetsToSearchArr[1] = { Db };

		FMemMark MemMark(FMemStack::Get());
PRAGMA_DISABLE_DEPRECATION_WARNINGS
		const UE::PoseSearch::FSearchResult Result = UPoseSearchLibrary::MotionMatch(
			TArrayView<const UObject*>(AnimContextsArr, 1),
			TArrayView<const UE::PoseSearch::FRole>(RolesArr, 1),
			TArrayView<const UE::PoseSearch::IPoseHistory*>(PoseHistoriesArr, 1),
			TArrayView<const UObject*>(AssetsToSearchArr, 1),
			ContinuingProps,
			FutureProps,
			SearchEvent);
PRAGMA_ENABLE_DEPRECATION_WARNINGS

		TestTrue(FString::Printf(TEXT("%s live MotionMatch returned valid FSearchResult"), *Db->GetName()), Result.IsValid());
		const UAnimSequence* MatchedSeq = Cast<UAnimSequence>(Result.GetCurrentResultAnimationAsset());
		TestNotNull(FString::Printf(TEXT("%s live MotionMatch returned non-null UAnimSequence*"), *Db->GetName()), MatchedSeq);
		const float MatchedTime = Result.GetAssetTime();
		const float MatchedCost = static_cast<float>(Result.PoseCost);
		TestTrue(
			FString::Printf(TEXT("%s live MotionMatch time (%.3f) & cost (%.4f) are finite"), *Db->GetName(), MatchedTime, MatchedCost),
			FMath::IsFinite(MatchedTime) && FMath::IsFinite(MatchedCost));

		if (Result.IsValid() && MatchedSeq != nullptr)
		{
			++ValidDbs;
			TotalAssets += AssetCount;
			TotalIndexedPoses += NumPoses;
		}

		AddInfo(FString::Printf(
			TEXT("DB %s: assets=%d indexed_poses=%d matched=%s time=%.3f cost=%.4f"),
			*Db->GetName(),
			AssetCount,
			NumPoses,
			MatchedSeq ? *MatchedSeq->GetName() : TEXT("NONE"),
			MatchedTime,
			MatchedCost));
	}

	TestEqual(TEXT("All 11 / 11 canonical UPoseSearchDatabases passed live MotionMatch"), ValidDbs, 11);
	TestTrue(TEXT("Total indexed poses across all 11 databases > 0"), TotalIndexedPoses > 0);
	AddInfo(FString::Printf(
		TEXT("MotionMatchingAllDatabases PASS: dbs=%d/11 total_assets=%d total_indexed_poses=%d"),
		ValidDbs,
		TotalAssets,
		TotalIndexedPoses));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceMetaHumanCrowdAndGroomTest,
	"SpaceGame.Animation.MetaHumanCrowdAndGroom",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceMetaHumanCrowdAndGroomTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// 1. Verify all 16 CrowdSample MetaHuman presets cover all 4 body builds & both genders with valid paths.
	const TArrayView<const FSpaceCrowdPresetSpec> Presets = SpaceMetaHuman::CrowdSamplePresets();
	TestEqual(TEXT("CrowdSamplePresets exposes exact 16 assembled MetaHumans"), Presets.Num(), 16);

	int32 FemaleCount = 0;
	int32 MaleCount = 0;
	int32 BuildCounts[static_cast<int32>(ESpaceCrowdBodyBuild::Count)] = {0, 0, 0, 0};
	TSet<FString> UniqueRoleKeys;
	TSet<FString> UniqueBodyPaths;
	TSet<FString> UniqueFacePaths;

	for (const FSpaceCrowdPresetSpec& Preset : Presets)
	{
		TestNotNull(TEXT("Preset RoleKey non-null"), Preset.RoleKey);
		TestNotNull(TEXT("Preset BodyPath non-null"), Preset.BodyPath);
		TestNotNull(TEXT("Preset FacePath non-null"), Preset.FacePath);
		TestNotNull(TEXT("Preset BlueprintPath non-null"), Preset.BlueprintPath);

		if (Preset.RoleKey && Preset.BodyPath && Preset.FacePath && Preset.BlueprintPath)
		{
			const FString RoleKey(Preset.RoleKey);
			const FString BodyPath(Preset.BodyPath);
			const FString FacePath(Preset.FacePath);
			TestTrue(FString::Printf(TEXT("Preset %s RoleKey starts with crowd_"), *RoleKey), RoleKey.StartsWith(TEXT("crowd_")));
			TestTrue(FString::Printf(TEXT("Preset %s BodyPath mounted under /MetaHumanCrowdContent/"), *RoleKey),
				BodyPath.StartsWith(TEXT("/MetaHumanCrowdContent/Characters/Assembled/")));
			TestTrue(FString::Printf(TEXT("Preset %s FacePath mounted under /MetaHumanCrowdContent/"), *RoleKey),
				FacePath.StartsWith(TEXT("/MetaHumanCrowdContent/Characters/Assembled/")));
			UniqueRoleKeys.Add(RoleKey);
			UniqueBodyPaths.Add(BodyPath);
			UniqueFacePaths.Add(FacePath);
		}

		if (Preset.bIsFemale)
		{
			++FemaleCount;
		}
		else
		{
			++MaleCount;
		}
		const int32 BuildIdx = static_cast<int32>(Preset.BodyBuild);
		if (BuildIdx >= 0 && BuildIdx < static_cast<int32>(ESpaceCrowdBodyBuild::Count))
		{
			++BuildCounts[BuildIdx];
		}
	}

	TestEqual(TEXT("16 unique CrowdSample role keys"), UniqueRoleKeys.Num(), 16);
	TestEqual(TEXT("16 unique CrowdSample body meshes"), UniqueBodyPaths.Num(), 16);
	TestEqual(TEXT("16 unique CrowdSample face meshes"), UniqueFacePaths.Num(), 16);
	TestEqual(TEXT("8 female CrowdSample presets"), FemaleCount, 8);
	TestEqual(TEXT("8 male CrowdSample presets"), MaleCount, 8);
	TestEqual(TEXT("6 FemaleMediumNarrow presets (Short/Avg/Tall Female x2)"),
		BuildCounts[static_cast<int32>(ESpaceCrowdBodyBuild::FemaleMediumNarrow)], 6);
	TestEqual(TEXT("2 FemaleMediumOverweight presets (Heavyset Female x2)"),
		BuildCounts[static_cast<int32>(ESpaceCrowdBodyBuild::FemaleMediumOverweight)], 2);
	TestEqual(TEXT("6 MaleMediumNarrow presets (Short/Avg/Tall Male x2)"),
		BuildCounts[static_cast<int32>(ESpaceCrowdBodyBuild::MaleMediumNarrow)], 6);
	TestEqual(TEXT("2 MaleMediumOverweight presets (Heavyset Male x2)"),
		BuildCounts[static_cast<int32>(ESpaceCrowdBodyBuild::MaleMediumOverweight)], 2);

	// 2. Verify all 10 verified on-disk CrowdSample ChaosCloth outfit pieces cover Tops (4), Bottoms (3), Shoes (3) x 4 builds.
	const TArrayView<const FSpaceCrowdOutfitPieceSpec> Outfits = SpaceMetaHuman::CrowdSampleOutfits();
	TestEqual(TEXT("CrowdSampleOutfits exposes exact 10 verified on-disk outfit pieces"), Outfits.Num(), 10);

	int32 TopCount = 0;
	int32 BottomCount = 0;
	int32 ShoesCount = 0;
	for (const FSpaceCrowdOutfitPieceSpec& Piece : Outfits)
	{
		TestNotNull(TEXT("OutfitId non-null"), Piece.OutfitId);
		if (Piece.Slot == ESpaceCrowdOutfitSlot::Top) { ++TopCount; }
		else if (Piece.Slot == ESpaceCrowdOutfitSlot::Bottom) { ++BottomCount; }
		else if (Piece.Slot == ESpaceCrowdOutfitSlot::Shoes) { ++ShoesCount; }

		for (int32 B = 0; B < static_cast<int32>(ESpaceCrowdBodyBuild::Count); ++B)
		{
			TestNotNull(TEXT("Outfit cloth path populated for every body build"), Piece.ClothAssetPaths[B]);
			if (Piece.ClothAssetPaths[B])
			{
				const FString PathStr(Piece.ClothAssetPaths[B]);
				TestTrue(FString::Printf(TEXT("Outfit cloth path %s under /MetaHumanCrowdContent/Outfits/"), *PathStr),
					PathStr.StartsWith(TEXT("/MetaHumanCrowdContent/Outfits/")));
				TestFalse(FString::Printf(TEXT("Outfit cloth path %s is not a Dataflow graph"), *PathStr),
					PathStr.Contains(TEXT("_Dataflow")));
			}
		}
	}
	TestEqual(TEXT("4 CrowdSample Tops"), TopCount, 4);
	TestEqual(TEXT("3 CrowdSample Bottoms"), BottomCount, 3);
	TestEqual(TEXT("3 CrowdSample Shoes"), ShoesCount, 3);

	// 3. Verify deterministic 3-piece outfit resolution across all 8 archetypes x 4 body builds (offline catalog mode).
	TSet<FString> DistinctCombinations;
	for (int32 ArchIdx = 0; ArchIdx < static_cast<int32>(ESpaceNpcArchetype::Count); ++ArchIdx)
	{
		const ESpaceNpcArchetype Arch = static_cast<ESpaceNpcArchetype>(ArchIdx);
		for (int32 BuildIdx = 0; BuildIdx < static_cast<int32>(ESpaceCrowdBodyBuild::Count); ++BuildIdx)
		{
			const ESpaceCrowdBodyBuild Build = static_cast<ESpaceCrowdBodyBuild>(BuildIdx);
			const FSpaceCrowdOutfitTriplet TripletA = SpaceMetaHuman::ResolveCrowdOutfitTriplet(Arch, Build, 100 + ArchIdx * 17 + BuildIdx, false);
			const FSpaceCrowdOutfitTriplet TripletB = SpaceMetaHuman::ResolveCrowdOutfitTriplet(Arch, Build, 100 + ArchIdx * 17 + BuildIdx, false);
			TestTrue(TEXT("Triplet has core Top + Bottom garments"), TripletA.HasCoreGarments());
			TestFalse(TEXT("Triplet resolves Shoes garment"), TripletA.ShoesClothPath.IsEmpty());
			TestEqual(TEXT("Triplet Top is deterministic"), TripletA.TopClothPath, TripletB.TopClothPath);
			TestEqual(TEXT("Triplet Bottom is deterministic"), TripletA.BottomClothPath, TripletB.BottomClothPath);
			TestEqual(TEXT("Triplet Shoes is deterministic"), TripletA.ShoesClothPath, TripletB.ShoesClothPath);
			TestFalse(TEXT("Triplet excludes broken M_fabric_simpler top OA_TshirtLngSlv"),
				TripletA.TopClothPath.Contains(TEXT("OA_TshirtLngSlv")));
			TestFalse(TEXT("Triplet excludes broken M_fabric_simpler top OA_TshirtTkPushCufSlv"),
				TripletA.TopClothPath.Contains(TEXT("OA_TshirtTkPushCufSlv")));
			TestFalse(TEXT("Triplet excludes skin-tight OA_Jeans_slm"),
				TripletA.BottomClothPath.Contains(TEXT("OA_Jeans_slm")));
			DistinctCombinations.Add(TripletA.TopClothPath + TEXT("|") + TripletA.BottomClothPath + TEXT("|") + TripletA.ShoesClothPath);
		}
	}
	TestTrue(
		FString::Printf(TEXT("Crowd outfit resolver generates rich variety across archetypes/builds (got %d combos)"), DistinctCombinations.Num()),
		DistinctCombinations.Num() >= 16);

	// 4. Verify Bald-MetaHuman Groom fix:
	//    - Full-strand grooms (bAssetHasUsableStrands=true) stay on Strands at Near/Mid and use Cards at FarCards.
	//    - Trimmed OPTIMIZED/MEDIUM grooms (bAssetHasUsableStrands=false, CurveCount <= 1) ALWAYS force Cards
	//      when valid Cards exist and lock ForcedLOD to FirstValidCardsLod (e.g. LOD 3) so UE 5.8 never
	//      drops to NoneGeometry or crashes HairStrandsVoxelization on dummy 1-curve strands.
	TestFalse(TEXT("NearRigLogic + use_cards=false + hasCards=true + usableStrands=true -> Strands (false)"),
		SpaceMetaHuman::ResolveGroomUseCards(false, true, SpaceMetaHuman::EFaceLodTier::NearRigLogic, true));
	TestFalse(TEXT("MidLeaderPose + use_cards=false + hasCards=true + usableStrands=true -> Strands (false)"),
		SpaceMetaHuman::ResolveGroomUseCards(false, true, SpaceMetaHuman::EFaceLodTier::MidLeaderPose, true));
	TestTrue(TEXT("FarCards + use_cards=false + hasCards=true + usableStrands=true -> Cards (true)"),
		SpaceMetaHuman::ResolveGroomUseCards(false, true, SpaceMetaHuman::EFaceLodTier::FarCards, true));
	TestFalse(TEXT("FarCards + hasCards=false -> NEVER forces Cards (prevents invisible Strands-only grooms)"),
		SpaceMetaHuman::ResolveGroomUseCards(false, false, SpaceMetaHuman::EFaceLodTier::FarCards, true));
	TestFalse(TEXT("NearRigLogic + use_cards=true + hasCards=false -> NEVER forces Cards"),
		SpaceMetaHuman::ResolveGroomUseCards(true, false, SpaceMetaHuman::EFaceLodTier::NearRigLogic, true));
	TestTrue(TEXT("NearRigLogic + use_cards=true + hasCards=true -> honors Cards request"),
		SpaceMetaHuman::ResolveGroomUseCards(true, true, SpaceMetaHuman::EFaceLodTier::NearRigLogic, true));
	TestTrue(TEXT("Trimmed OPTIMIZED/MEDIUM groom (usableStrands=false, hasCards=true) forces Cards at NearRigLogic"),
		SpaceMetaHuman::ResolveGroomUseCards(false, true, SpaceMetaHuman::EFaceLodTier::NearRigLogic, false));
	TestTrue(TEXT("Trimmed OPTIMIZED/MEDIUM groom (usableStrands=false, hasCards=true) forces Cards at MidLeaderPose"),
		SpaceMetaHuman::ResolveGroomUseCards(false, true, SpaceMetaHuman::EFaceLodTier::MidLeaderPose, false));
	TestEqual(TEXT("Cards groom locks ForcedLOD to FirstValidCardsLod (LOD 3)"),
		SpaceMetaHuman::ResolveGroomForcedLod(true, 3, SpaceMetaHuman::EFaceLodTier::NearRigLogic), 3);
	TestEqual(TEXT("Cards groom keeps ForcedLOD at FirstValidCardsLod (LOD 3) even at FarCards"),
		SpaceMetaHuman::ResolveGroomForcedLod(true, 3, SpaceMetaHuman::EFaceLodTier::FarCards), 3);
	TestEqual(TEXT("Strands groom uses ForcedLOD 0 at NearRigLogic"),
		SpaceMetaHuman::ResolveGroomForcedLod(false, 3, SpaceMetaHuman::EFaceLodTier::NearRigLogic), 0);
	TestEqual(TEXT("Strands groom uses auto LOD (-1) at FarCards"),
		SpaceMetaHuman::ResolveGroomForcedLod(false, -1, SpaceMetaHuman::EFaceLodTier::FarCards), -1);

	// 5. Verify zero-clipping clothed-body bone masking collapses covered legs/feet (0.5% to pelvis origin)
	//    & shrinks covered torso/shoulders/upperarms/RBF helpers (15%) + forearms (45%) while keeping exposed hands/neck at 1.0x.
	TestTrue(TEXT("Covered leg bone thigh_l collapses <= 1%"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("thigh_l"))) <= 0.01f);
	TestTrue(TEXT("Covered leg bone calf_r collapses <= 1%"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("calf_r"))) <= 0.01f);
	TestTrue(TEXT("Covered foot bone foot_l collapses <= 1%"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("foot_l"))) <= 0.01f);
	TestTrue(TEXT("Covered leg scale stays > 0 (zero-div safe)"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("thigh_r"))) > 0.0f);
	TestTrue(TEXT("Covered torso spine_03 shrinks cleanly inside sweater/hoodie"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("spine_03"))) <= 0.20f
		&& USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("spine_03"))) >= 0.10f);
	TestTrue(TEXT("Covered shoulder upperarm_r shrinks cleanly inside sleeve"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("upperarm_r"))) <= 0.20f
		&& USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("upperarm_r"))) >= 0.10f);
	TestTrue(TEXT("Covered MetaHuman RBF helper clavicle_pec_l shrinks cleanly inside collar"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("clavicle_pec_l"))) <= 0.20f
		&& USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("clavicle_pec_l"))) >= 0.10f);
	TestTrue(TEXT("Covered MetaHuman RBF helper deltoid_r shrinks cleanly inside shoulder"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("deltoid_r"))) <= 0.20f
		&& USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("deltoid_r"))) >= 0.10f);
	TestTrue(TEXT("Covered forearm lowerarm_l shrinks cleanly inside sleeve"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("lowerarm_l"))) <= 0.50f
		&& USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("lowerarm_l"))) >= 0.40f);
	TestEqual(TEXT("Exposed hand_r preserves exact 1.0x anatomical scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("hand_r"))), 1.0f);
	TestEqual(TEXT("Exposed finger index_01_l preserves exact 1.0x scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("index_01_l"))), 1.0f);
	TestEqual(TEXT("Exposed wrist_outer_r preserves exact 1.0x scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("wrist_outer_r"))), 1.0f);
	TestEqual(TEXT("Exposed neck_01 preserves exact 1.0x scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("neck_01"))), 1.0f);
	TestEqual(TEXT("Exposed head preserves exact 1.0x scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("head"))), 1.0f);
	TestEqual(TEXT("Root bone preserves exact 1.0x scale"),
		USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(FName(TEXT("root"))), 1.0f);

	return true;
}

#endif
