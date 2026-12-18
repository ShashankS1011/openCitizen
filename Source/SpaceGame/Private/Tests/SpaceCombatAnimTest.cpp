// Phase B Vertical Slice 2 — Lane V2-2 (Track B2-CombatAnim):
// Combat Overlays, Rifle/Pistol Foregrip IK, 8-Way AimOffset, Recoil Recovery,
// Two-Handed Crate Carry Symmetry, Planet-Up Low/High Cover & Hand-to-Hand CQC Tests.
#if WITH_DEV_AUTOMATION_TESTS

#include "Components/SkeletalMeshComponent.h"
#include "Misc/AutomationTest.h"
#include "SpaceAnimInstance.h"
#include "SpaceNpcSchedule.h"
#include "UObject/Package.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceCombatAnimTest,
	"SpaceGame.Animation.CombatOverlays",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceCombatAnimTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// ------------------------------------------------------------------------
	// 1. Additive VS2 Zero-State Leaves VS1 Civilian Animation Completely Untouched
	// ------------------------------------------------------------------------
	{
		FSpaceNpcAnimBridgeState DefaultBridge;
		TestTrue(TEXT("VS2 CoverNormalWorld defaults to ZeroVector"), DefaultBridge.CoverNormalWorld.IsNearlyZero());
		TestTrue(TEXT("VS2 CoverPeekWorldCm defaults to ZeroVector"), DefaultBridge.CoverPeekWorldCm.IsNearlyZero());
		TestEqual(TEXT("VS2 CoverPeekMode defaults to 0 (Hidden)"), static_cast<int32>(DefaultBridge.CoverPeekMode), 0);
		TestFalse(TEXT("VS2 bWeaponPistol defaults to false"), DefaultBridge.bWeaponPistol);
		TestEqual(TEXT("VS2 AimOffsetYawDeg defaults to 0"), DefaultBridge.AimOffsetYawDeg, 0.0f);
		TestEqual(TEXT("VS2 AimOffsetPitchDeg defaults to 0"), DefaultBridge.AimOffsetPitchDeg, 0.0f);
		TestEqual(TEXT("VS2 WeaponForegripIKAlpha defaults to 0"), DefaultBridge.WeaponForegripIKAlpha, 0.0f);
		TestEqual(TEXT("VS2 RecoilPulseId defaults to 0"), DefaultBridge.RecoilPulseId, 0u);
		TestEqual(TEXT("VS2 MeleeActionId defaults to 0"), DefaultBridge.MeleeActionId, 0u);
		TestTrue(TEXT("VS2 ActiveCombatMontageSlot defaults to NAME_None"), DefaultBridge.ActiveCombatMontageSlot.IsNone());

		const ESpaceLocomotionOverlay CivilianOverlays[] = {
			ESpaceLocomotionOverlay::RelaxedWalk,
			ESpaceLocomotionOverlay::BriskWalk,
			ESpaceLocomotionOverlay::Jog,
			ESpaceLocomotionOverlay::HoldDrinkGlass,
			ESpaceLocomotionOverlay::SeatedPilotPrimary,
			ESpaceLocomotionOverlay::SeatedEngineeringSecondary,
			ESpaceLocomotionOverlay::SeatedBarDrink,
			ESpaceLocomotionOverlay::SeatedDinerEat,
			ESpaceLocomotionOverlay::SeatedTransitIdle,
			ESpaceLocomotionOverlay::OperateWallPanel,
		};
		for (const ESpaceLocomotionOverlay Overlay : CivilianOverlays)
		{
			FSpaceNpcAnimBridgeState CivBridge;
			CivBridge.bMetaHumanPipelineActive = true;
			CivBridge.LayerSpec.Overlay = Overlay;
			const FSpaceCombatOverlayEval CivEval = USpaceAnimInstance::ComputeCombatOverlayWeights(CivBridge);
			TestFalse(TEXT("Civilian VS1 overlay stays neutral (bCombatOrCarryActive == false)"), CivEval.bCombatOrCarryActive);
			TestEqual(TEXT("Civilian VS1 spine_02 combat weight is 0"), CivEval.Spine02BlendWeight, 0.0f);
			TestEqual(TEXT("Civilian VS1 capsule height remains 88 cm"), CivEval.CapsuleHalfHeightCm, 88.0f);
		}
	}

	// ------------------------------------------------------------------------
	// 2. Tangent-Plane Cover Normal Projection at Planet Equator, Poles & Banked Deck
	// ------------------------------------------------------------------------
	{
		struct FCoverSurfaceCase
		{
			const TCHAR* Label;
			FVector PlanetUp;
			FVector RawCoverNormal;
		};
		const FCoverSurfaceCase Cases[] = {
			{TEXT("EquatorXUp"),       FVector(1.0, 0.0, 0.0),  FVector(0.65, 0.80, -0.35)},
			{TEXT("NorthPoleZUp"),     FVector(0.0, 0.0, 1.0),  FVector(0.70, -0.40, 0.55)},
			{TEXT("SouthPoleNegZUp"),  FVector(0.0, 0.0, -1.0), FVector(-0.35, 0.90, -0.60)},
			{TEXT("Banked35ShipDeck"), FRotator(18.0, 42.0, 35.0).Quaternion().GetUpVector(), FVector(0.50, 0.45, 0.74)},
		};

		for (const FCoverSurfaceCase& Case : Cases)
		{
			const FVector SafeUp = Case.PlanetUp.GetSafeNormal();
			const FVector Projected = USpaceAnimInstance::ProjectCoverNormalToTangentPlane(Case.RawCoverNormal, Case.PlanetUp);
			const double OrthoDot = FMath::Abs(FVector::DotProduct(Projected, SafeUp));
			TestTrue(
				FString::Printf(TEXT("%s cover normal is unit-length (len=%.4f)"), Case.Label, Projected.Size()),
				FMath::IsNearlyEqual(Projected.Size(), 1.0, 1.0e-4));
			TestTrue(
				FString::Printf(TEXT("%s cover normal orthogonal to PlanetUp (|dot|=%.6f < 1e-4)"), Case.Label, OrthoDot),
				OrthoDot < 1.0e-4);
		}

		// Degenerate zero or vertical-only cover normals return ZeroVector safely (zero NaN).
		TestTrue(TEXT("Zero cover normal projects safely to ZeroVector"),
			USpaceAnimInstance::ProjectCoverNormalToTangentPlane(FVector::ZeroVector, FVector::UpVector).IsNearlyZero());
		TestTrue(TEXT("Collinear vertical cover normal projects safely to ZeroVector"),
			USpaceAnimInstance::ProjectCoverNormalToTangentPlane(FVector(0.0, 0.0, 1.0), FVector(0.0, 0.0, 1.0)).IsNearlyZero());
	}

	// ------------------------------------------------------------------------
	// 3. Rifle Low-Ready vs Rifle ADS vs Pistol Low-Ready vs Pistol ADS & AimOffset Clamping
	// ------------------------------------------------------------------------
	{
		// Rifle Low-Ready Patrol
		FSpaceNpcAnimBridgeState RifleLowBridge;
		RifleLowBridge.bMetaHumanPipelineActive = true;
		RifleLowBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
		RifleLowBridge.bWeaponPistol = false;
		const FSpaceCombatOverlayEval RifleLow = USpaceAnimInstance::ComputeCombatOverlayWeights(RifleLowBridge);
		TestTrue(TEXT("Rifle Low-Ready active"), RifleLow.bCombatOrCarryActive && RifleLow.bUseTwoHandGrip && !RifleLow.bIsWeaponPistol);
		TestTrue(TEXT("Rifle Low-Ready spine_02=0.90, clavicle=1.0"),
			FMath::IsNearlyEqual(RifleLow.Spine02BlendWeight, 0.90f, 1.0e-3f)
			&& FMath::IsNearlyEqual(RifleLow.ClavicleBlendWeight, 1.0f, 1.0e-3f));
		TestTrue(TEXT("Rifle Low-Ready WeaponGrip_R=0.95, WeaponForegrip_L=1.0"),
			FMath::IsNearlyEqual(RifleLow.RightHandIKWeight, 0.95f, 1.0e-3f)
			&& FMath::IsNearlyEqual(RifleLow.LeftHandIKWeight, 1.0f, 1.0e-3f));
		TestEqual(TEXT("Rifle Low-Ready left socket WeaponForegrip_L"), RifleLow.LeftHandSocketName, FName(TEXT("WeaponForegrip_L")));
		TestTrue(TEXT("Rifle Low-Ready foregrip offset [0.28, 0, -0.02] m"),
			RifleLow.LeftHandOffsetLocalM.Equals(FVector(0.28, 0.0, -0.02), 1.0e-4));
		TestTrue(TEXT("Rifle Low-Ready muzzle discipline -28 deg pitch / +22 deg yaw"),
			FMath::IsNearlyEqual(RifleLow.MuzzlePitchDeg, -28.0f, 1.0e-2f)
			&& FMath::IsNearlyEqual(RifleLow.MuzzleYawDeg, 22.0f, 1.0e-2f));

		// Rifle ADS + Extreme AimOffset Clamping
		FSpaceNpcAnimBridgeState RifleAdsBridge;
		RifleAdsBridge.bMetaHumanPipelineActive = true;
		RifleAdsBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
		RifleAdsBridge.bWeaponPistol = false;
		RifleAdsBridge.AimOffsetYawDeg = 145.0f;
		RifleAdsBridge.AimOffsetPitchDeg = -110.0f;
		const FSpaceCombatOverlayEval RifleAds = USpaceAnimInstance::ComputeCombatOverlayWeights(RifleAdsBridge);
		TestTrue(TEXT("Rifle ADS spine_02=1.0, R=1.0, L=1.0"),
			FMath::IsNearlyEqual(RifleAds.Spine02BlendWeight, 1.0f, 1.0e-3f)
			&& FMath::IsNearlyEqual(RifleAds.RightHandIKWeight, 1.0f, 1.0e-3f)
			&& FMath::IsNearlyEqual(RifleAds.LeftHandIKWeight, 1.0f, 1.0e-3f));
		TestTrue(TEXT("Rifle ADS foregrip offset [0.31, -0.01, -0.015] m"),
			RifleAds.LeftHandOffsetLocalM.Equals(FVector(0.31, -0.01, -0.015), 1.0e-4));
		TestTrue(TEXT("Rifle ADS AimOffset yaw clamped to +90 deg"), FMath::IsNearlyEqual(RifleAds.ClampedAimYawDeg, 90.0f, 1.0e-3f));
		TestTrue(TEXT("Rifle ADS AimOffset pitch clamped to -65 deg"), FMath::IsNearlyEqual(RifleAds.ClampedAimPitchDeg, -65.0f, 1.0e-3f));

		RifleAdsBridge.AimOffsetYawDeg = -140.0f;
		RifleAdsBridge.AimOffsetPitchDeg = 95.0f;
		const FSpaceCombatOverlayEval RifleAdsHi = USpaceAnimInstance::ComputeCombatOverlayWeights(RifleAdsBridge);
		TestTrue(TEXT("Rifle ADS AimOffset yaw clamped to -90 deg"), FMath::IsNearlyEqual(RifleAdsHi.ClampedAimYawDeg, -90.0f, 1.0e-3f));
		TestTrue(TEXT("Rifle ADS AimOffset pitch clamped to +70 deg"), FMath::IsNearlyEqual(RifleAdsHi.ClampedAimPitchDeg, 70.0f, 1.0e-3f));

		// Pistol Low-Ready Patrol (single-hand) vs Pistol ADS (Weaver two-hand 0.95 support grip)
		FSpaceNpcAnimBridgeState PistolLowBridge;
		PistolLowBridge.bMetaHumanPipelineActive = true;
		PistolLowBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
		PistolLowBridge.bWeaponPistol = true;
		const FSpaceCombatOverlayEval PistolLow = USpaceAnimInstance::ComputeCombatOverlayWeights(PistolLowBridge);
		TestTrue(TEXT("Pistol Low-Ready active, single-hand grip"),
			PistolLow.bCombatOrCarryActive && PistolLow.bIsWeaponPistol && !PistolLow.bUseTwoHandGrip);
		TestEqual(TEXT("Pistol Low-Ready LeftHandIKWeight == 0.0"), PistolLow.LeftHandIKWeight, 0.0f);
		TestTrue(TEXT("Pistol Low-Ready RightHandIKWeight == 0.95"), FMath::IsNearlyEqual(PistolLow.RightHandIKWeight, 0.95f, 1.0e-3f));

		FSpaceNpcAnimBridgeState PistolAdsBridge;
		PistolAdsBridge.bMetaHumanPipelineActive = true;
		PistolAdsBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
		PistolAdsBridge.bWeaponPistol = true;
		PistolAdsBridge.AimOffsetYawDeg = 35.0f;
		PistolAdsBridge.AimOffsetPitchDeg = 12.0f;
		const FSpaceCombatOverlayEval PistolAds = USpaceAnimInstance::ComputeCombatOverlayWeights(PistolAdsBridge);
		TestTrue(TEXT("Pistol ADS active, two-hand Weaver support grip"),
			PistolAds.bCombatOrCarryActive && PistolAds.bIsWeaponPistol && PistolAds.bUseTwoHandGrip);
		TestTrue(TEXT("Pistol ADS LeftHandIKWeight == 0.95"), FMath::IsNearlyEqual(PistolAds.LeftHandIKWeight, 0.95f, 1.0e-3f));
		TestEqual(TEXT("Pistol ADS support socket PistolSupport_L"), PistolAds.LeftHandSocketName, FName(TEXT("PistolSupport_L")));
		TestTrue(TEXT("Pistol ADS Weaver offset [0.05, -0.02, -0.01] m"),
			PistolAds.LeftHandOffsetLocalM.Equals(FVector(0.05, -0.02, -0.01), 1.0e-4));
	}

	// ------------------------------------------------------------------------
	// 4. Recoil Pulse Trigger (2.4 cm / 3.2 deg) & Clean 0.16 s Recovery Decay
	// ------------------------------------------------------------------------
	{
		float RecoilTimer = USpaceAnimInstance::RifleRecoilRecoverySec;
		float KickCm = 0.0f;
		float PitchDeg = 0.0f;
		USpaceAnimInstance::StepRecoilRecovery(RecoilTimer, 0.0f, KickCm, PitchDeg);
		TestTrue(TEXT("Peak recoil kickback == 2.4 cm on trigger"), FMath::IsNearlyEqual(KickCm, 2.4f, 1.0e-3f));
		TestTrue(TEXT("Peak recoil pitch == 3.2 deg on trigger"), FMath::IsNearlyEqual(PitchDeg, 3.2f, 1.0e-3f));

		float MidKickCm = 0.0f;
		float MidPitchDeg = 0.0f;
		USpaceAnimInstance::StepRecoilRecovery(RecoilTimer, 0.08f, MidKickCm, MidPitchDeg);
		TestTrue(TEXT("Mid-recovery (0.08 s) recoil strictly between 0 and peak"),
			MidKickCm > 0.0f && MidKickCm < KickCm && MidPitchDeg > 0.0f && MidPitchDeg < PitchDeg);

		float EndKickCm = 1.0f;
		float EndPitchDeg = 1.0f;
		USpaceAnimInstance::StepRecoilRecovery(RecoilTimer, 0.10f, EndKickCm, EndPitchDeg);
		TestTrue(TEXT("Recoil decays cleanly to 0 after >= 0.16 s"),
			FMath::IsNearlyZero(EndKickCm, 1.0e-4f) && FMath::IsNearlyZero(EndPitchDeg, 1.0e-4f) && FMath::IsNearlyZero(RecoilTimer, 1.0e-5f));
	}

	// ------------------------------------------------------------------------
	// 5. Two-Handed Crate Carry Symmetry & Low vs High Cover Crouch / Peek Transitions
	// ------------------------------------------------------------------------
	{
		FSpaceNpcAnimBridgeState CrateBridge;
		CrateBridge.bMetaHumanPipelineActive = true;
		CrateBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
		const FSpaceCombatOverlayEval CrateEval = USpaceAnimInstance::ComputeCombatOverlayWeights(CrateBridge);
		TestTrue(TEXT("Crate carry active with spine_02=1.0, L=1.0, R=1.0"),
			CrateEval.bCombatOrCarryActive && CrateEval.bIsCrateCarry
			&& FMath::IsNearlyEqual(CrateEval.Spine02BlendWeight, 1.0f, 1.0e-3f)
			&& FMath::IsNearlyEqual(CrateEval.LeftHandIKWeight, 1.0f, 1.0e-3f)
			&& FMath::IsNearlyEqual(CrateEval.RightHandIKWeight, 1.0f, 1.0e-3f));
		TestTrue(TEXT("Crate handles symmetric [0.28, +/-0.26, 0.08] m"),
			CrateEval.LeftHandOffsetLocalM.Equals(FVector(0.28, -0.26, 0.08), 1.0e-4)
			&& CrateEval.RightHandOffsetLocalM.Equals(FVector(0.28, 0.26, 0.08), 1.0e-4)
			&& FMath::IsNearlyEqual(CrateEval.LeftHandOffsetLocalM.Y, -CrateEval.RightHandOffsetLocalM.Y, 1.0e-5));
		TestEqual(TEXT("Crate left socket CrateHandle_L"), CrateEval.LeftHandSocketName, FName(TEXT("CrateHandle_L")));
		TestEqual(TEXT("Crate right socket CrateHandle_R"), CrateEval.RightHandSocketName, FName(TEXT("CrateHandle_R")));

		// Low Cover (62 cm crouch capsule, CoverLipBrace_L, PopUp +0.32 m, LeanLeft -0.42 m, LeanRight +0.42 m)
		FSpaceNpcAnimBridgeState LowCovBridge;
		LowCovBridge.bMetaHumanPipelineActive = true;
		LowCovBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverLow;
		LowCovBridge.CoverPeekMode = 0;
		const FSpaceCombatOverlayEval LowHidden = USpaceAnimInstance::ComputeCombatOverlayWeights(LowCovBridge);
		TestTrue(TEXT("Low Cover crouch capsule == 62 cm, pelvis drop == 26 cm"),
			LowHidden.bIsLowCover
			&& FMath::IsNearlyEqual(LowHidden.CapsuleHalfHeightCm, 62.0f, 1.0e-3f)
			&& FMath::IsNearlyEqual(LowHidden.CoverPelvisDropCm, 26.0f, 1.0e-3f));
		TestEqual(TEXT("Low Cover brace socket CoverLipBrace_L"), LowHidden.CoverBraceSocketName, FName(TEXT("CoverLipBrace_L")));
		TestTrue(TEXT("Low Cover Hidden peek offset is Zero"), LowHidden.CoverPeekOffsetLocalM.IsNearlyZero());

		LowCovBridge.CoverPeekMode = 1; // PopUp
		const FSpaceCombatOverlayEval LowPopUp = USpaceAnimInstance::ComputeCombatOverlayWeights(LowCovBridge);
		TestTrue(TEXT("Low Cover PopUp raises Z by +0.32 m"), FMath::IsNearlyEqual(LowPopUp.CoverPeekOffsetLocalM.Z, 0.32, 1.0e-4));

		LowCovBridge.CoverPeekMode = 2; // LeanLeft
		const FSpaceCombatOverlayEval LowLeanL = USpaceAnimInstance::ComputeCombatOverlayWeights(LowCovBridge);
		TestTrue(TEXT("Low Cover LeanLeft shifts Y by -0.42 m"), FMath::IsNearlyEqual(LowLeanL.CoverPeekOffsetLocalM.Y, -0.42, 1.0e-4));

		LowCovBridge.CoverPeekMode = 3; // LeanRight
		const FSpaceCombatOverlayEval LowLeanR = USpaceAnimInstance::ComputeCombatOverlayWeights(LowCovBridge);
		TestTrue(TEXT("Low Cover LeanRight shifts Y by +0.42 m"), FMath::IsNearlyEqual(LowLeanR.CoverPeekOffsetLocalM.Y, 0.42, 1.0e-4));

		// High Cover (88 cm standing capsule, 0 pelvis drop, CoverWallBrace_L, L/R peek +/-0.42 m)
		FSpaceNpcAnimBridgeState HighCovBridge;
		HighCovBridge.bMetaHumanPipelineActive = true;
		HighCovBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
		HighCovBridge.CoverPeekMode = 2;
		const FSpaceCombatOverlayEval HighPeekL = USpaceAnimInstance::ComputeCombatOverlayWeights(HighCovBridge);
		TestTrue(TEXT("High Cover standing capsule == 88 cm, pelvis drop == 0 cm"),
			HighPeekL.bIsHighCover
			&& FMath::IsNearlyEqual(HighPeekL.CapsuleHalfHeightCm, 88.0f, 1.0e-3f)
			&& FMath::IsNearlyZero(HighPeekL.CoverPelvisDropCm, 1.0e-3f));
		TestEqual(TEXT("High Cover brace socket CoverWallBrace_L"), HighPeekL.CoverBraceSocketName, FName(TEXT("CoverWallBrace_L")));
		TestTrue(TEXT("High Cover LeanLeft shifts Y by -0.42 m, X by +0.18 m"),
			FMath::IsNearlyEqual(HighPeekL.CoverPeekOffsetLocalM.Y, -0.42, 1.0e-4)
			&& FMath::IsNearlyEqual(HighPeekL.CoverPeekOffsetLocalM.X, 0.18, 1.0e-4));
	}

	// ------------------------------------------------------------------------
	// 6. Hand-to-Hand CQC Guard Fists & MeleeActionId Pulse Tracking
	// ------------------------------------------------------------------------
	{
		FSpaceNpcAnimBridgeState CqcBridge;
		CqcBridge.bMetaHumanPipelineActive = true;
		CqcBridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::HandToHandGuard;
		const FSpaceCombatOverlayEval CqcEval = USpaceAnimInstance::ComputeCombatOverlayWeights(CqcBridge);
		TestTrue(TEXT("CQC HandToHandGuard active with spine_02=0.95, clavicle=1.0"),
			CqcEval.bCombatOrCarryActive && CqcEval.bIsHandToHandGuard && !CqcEval.bUseTwoHandGrip
			&& FMath::IsNearlyEqual(CqcEval.Spine02BlendWeight, 0.95f, 1.0e-3f)
			&& FMath::IsNearlyEqual(CqcEval.ClavicleBlendWeight, 1.0f, 1.0e-3f));
		TestTrue(TEXT("CQC unarmed guard fists L:[0.24,-0.14,0.22] m, R:[0.16,+0.15,0.20] m"),
			CqcEval.LeftHandOffsetLocalM.Equals(FVector(0.24, -0.14, 0.22), 1.0e-4)
			&& CqcEval.RightHandOffsetLocalM.Equals(FVector(0.16, 0.15, 0.20), 1.0e-4));
		TestTrue(TEXT("CQC weapon hand IK weights remain 0.0"),
			FMath::IsNearlyZero(CqcEval.LeftHandIKWeight, 1.0e-4f) && FMath::IsNearlyZero(CqcEval.RightHandIKWeight, 1.0e-4f));

		float MeleeTimer = 0.48f;
		float StrikeAlpha = 0.0f;
		USpaceAnimInstance::StepMeleeStrikePulse(MeleeTimer, 0.0f, StrikeAlpha, 0.48f);
		TestTrue(TEXT("Melee strike pulse initializes to 1.0"), FMath::IsNearlyEqual(StrikeAlpha, 1.0f, 1.0e-3f));
		USpaceAnimInstance::StepMeleeStrikePulse(MeleeTimer, 0.24f, StrikeAlpha, 0.48f);
		TestTrue(TEXT("Melee strike pulse mid-decay == 0.5"), FMath::IsNearlyEqual(StrikeAlpha, 0.5f, 1.0e-3f));
		USpaceAnimInstance::StepMeleeStrikePulse(MeleeTimer, 0.30f, StrikeAlpha, 0.48f);
		TestTrue(TEXT("Melee strike pulse decays cleanly to 0"), FMath::IsNearlyZero(StrikeAlpha, 1.0e-4f));
	}

	// ------------------------------------------------------------------------
	// 7. Live USpaceAnimInstance NativeUpdateAnimation Sync & Retirement Guards Unbroken
	// ------------------------------------------------------------------------
	{
		USkeletalMeshComponent* DummySkel = NewObject<USkeletalMeshComponent>(GetTransientPackage());
		USpaceAnimInstance* Anim = NewObject<USpaceAnimInstance>(DummySkel);
		TestNotNull(TEXT("Transient USpaceAnimInstance constructs cleanly"), Anim);
		if (Anim)
		{
			Anim->Bridge.bMetaHumanPipelineActive = true;
			Anim->Bridge.PlanetUpWorld = FVector(1.0, 0.0, 0.0); // Planet equator!
			Anim->Bridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
			Anim->Bridge.bWeaponPistol = false;
			Anim->Bridge.AimOffsetYawDeg = 42.0f;
			Anim->Bridge.AimOffsetPitchDeg = -18.0f;
			Anim->Bridge.CoverNormalWorld = FVector(0.5, 0.8, 0.3);
			Anim->Bridge.RecoilPulseId = 1u;
			Anim->NativeUpdateAnimation(0.016f);

			TestEqual(TEXT("BpRecoilPulseCount tracks monotonic RecoilPulseId=1"), Anim->BpRecoilPulseCount, 1);
			TestTrue(TEXT("BpRecoilKickbackCm peaks at 2.4 cm on RecoilPulseId increment"),
				FMath::IsNearlyEqual(Anim->BpRecoilKickbackCm, 2.4f, 1.0e-2f));
			TestTrue(TEXT("BpRecoilPitchDeg peaks at 3.2 deg on RecoilPulseId increment"),
				FMath::IsNearlyEqual(Anim->BpRecoilPitchDeg, 3.2f, 1.0e-2f));
			TestTrue(TEXT("BpCoverNormalTangentWorld orthogonal to equatorial PlanetUp"),
				FMath::Abs(FVector::DotProduct(Anim->BpCoverNormalTangentWorld, FVector(1.0, 0.0, 0.0))) < 1.0e-4);

			// Advance past 0.16 s recovery without incrementing RecoilPulseId.
			Anim->NativeUpdateAnimation(0.20f);
			TestTrue(TEXT("BpRecoilKickbackCm recovers to 0 after 0.20 s"), FMath::IsNearlyZero(Anim->BpRecoilKickbackCm, 1.0e-4f));
			TestTrue(TEXT("BpRecoilPitchDeg recovers to 0 after 0.20 s"), FMath::IsNearlyZero(Anim->BpRecoilPitchDeg, 1.0e-4f));

			// Verify CQC MeleeActionId increment & montage slot mirror.
			Anim->Bridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::HandToHandGuard;
			Anim->Bridge.MeleeActionId = 1u;
			Anim->NativeUpdateAnimation(0.016f);
			TestEqual(TEXT("BpMeleeActionCount tracks monotonic MeleeActionId=1"), Anim->BpMeleeActionCount, 1);
			TestTrue(TEXT("BpMeleeStrikeAlpha active on MeleeActionId increment"), Anim->BpMeleeStrikeAlpha > 0.5f);
			TestEqual(TEXT("BpActiveCombatMontageSlot defaults to UpperBody.MeleeStrike"),
				Anim->BpActiveCombatMontageSlot, FName(TEXT("UpperBody.MeleeStrike")));
		}

		// Retirement guards strictly preserved.
		TestFalse(TEXT("StraightenSpine remains disabled for MetaHumans"),
			USpaceAnimInstance::ShouldApplyStraightenSpine(true, false));
		TestFalse(TEXT("SitAstride remains retired for Smart-Object slots"),
			USpaceAnimInstance::ShouldApplySitAstride(true, true));
		TestTrue(TEXT("SitAstride remains active strictly for speeder bikes"),
			USpaceAnimInstance::ShouldApplySitAstride(true, false));
	}

	// ------------------------------------------------------------------------
	// 8. Retargeted MetaHuman GASP/Lyra `MH_` Alias Normalization & Priority Resolution
	// ------------------------------------------------------------------------
	{
		TestEqual(
			TEXT("NormalizeMetaHumanClipAlias strips MH_ prefix from Lyra Rifle ADS"),
			USpaceAnimInstance::NormalizeMetaHumanClipAlias(FName(TEXT("MH_MM_Rifle_Idle_ADS"))),
			FName(TEXT("MM_Rifle_Idle_ADS")));
		TestEqual(
			TEXT("NormalizeMetaHumanClipAlias strips MH_ prefix from GASP Bench Sit"),
			USpaceAnimInstance::NormalizeMetaHumanClipAlias(FName(TEXT("MH_M_interaction_bench_idle_loop"))),
			FName(TEXT("M_interaction_bench_idle_loop")));
		TestEqual(
			TEXT("NormalizeMetaHumanClipAlias preserves unprefixed legacy Mannequin clip"),
			USpaceAnimInstance::NormalizeMetaHumanClipAlias(FName(TEXT("MM_Idle"))),
			FName(TEXT("MM_Idle")));
		TestTrue(
			TEXT("NormalizeMetaHumanClipAlias handles NAME_None safely"),
			USpaceAnimInstance::NormalizeMetaHumanClipAlias(NAME_None).IsNone());

		TSet<FName> MixedPool;
		MixedPool.Add(FName(TEXT("MM_Idle")));
		MixedPool.Add(FName(TEXT("MF_Rifle_Idle_ADS")));
		MixedPool.Add(FName(TEXT("MH_M_Relaxed_Stand_Idle_Loop")));
		MixedPool.Add(FName(TEXT("MH_MM_Rifle_Idle_ADS")));
		MixedPool.Add(FName(TEXT("MH_int_sit_bench_sit_idle_loop")));

		const TArray<FName> IdlePriority = {
			FName(TEXT("MH_M_Relaxed_Stand_Idle_Loop")),
			FName(TEXT("MH_MM_Unarmed_Idle_Ready")),
			FName(TEXT("MM_Idle")),
		};
		TestEqual(
			TEXT("MetaHuman prefers GASP MH_M_Relaxed_Stand_Idle_Loop over legacy MM_Idle"),
			USpaceAnimInstance::ResolvePreferredClipName(IdlePriority, MixedPool, /*bPreferMetaHuman=*/true),
			FName(TEXT("MH_M_Relaxed_Stand_Idle_Loop")));
		TestEqual(
			TEXT("Legacy Mannequin skips MH_ clips and selects MM_Idle"),
			USpaceAnimInstance::ResolvePreferredClipName(IdlePriority, MixedPool, /*bPreferMetaHuman=*/false),
			FName(TEXT("MM_Idle")));

		const TArray<FName> BenchPriority = {
			FName(TEXT("MH_M_interaction_bench_idle_loop")),
			FName(TEXT("MH_int_sit_bench_sit_idle_loop")),
		};
		TestEqual(
			TEXT("Bench sit falls back cleanly to on-disk MH_int_sit_bench_sit_idle_loop"),
			USpaceAnimInstance::ResolvePreferredClipName(BenchPriority, MixedPool, /*bPreferMetaHuman=*/true),
			FName(TEXT("MH_int_sit_bench_sit_idle_loop")));

		const TArray<FName> RiflePriority = {
			FName(TEXT("MM_Rifle_Idle_ADS")),
			FName(TEXT("MF_Rifle_Idle_ADS")),
		};
		TestEqual(
			TEXT("MetaHuman auto-upgrades unprefixed MM_Rifle_Idle_ADS to MH_MM_Rifle_Idle_ADS"),
			USpaceAnimInstance::ResolvePreferredClipName(RiflePriority, MixedPool, /*bPreferMetaHuman=*/true),
			FName(TEXT("MH_MM_Rifle_Idle_ADS")));
		TestEqual(
			TEXT("Legacy Mannequin selects unprefixed MF_Rifle_Idle_ADS"),
			USpaceAnimInstance::ResolvePreferredClipName(RiflePriority, MixedPool, /*bPreferMetaHuman=*/false),
			FName(TEXT("MF_Rifle_Idle_ADS")));
	}

	return true;
}

#endif
