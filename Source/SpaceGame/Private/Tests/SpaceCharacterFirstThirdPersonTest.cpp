// Playable MetaHuman 1st & 3rd Person AAA Pipeline Tests:
// NearClipPlane config, 0.22s 1P<->3P camera blend, context-aware 3P boom distances,
// damped collision spring arm, FOV blend, seated freelook clamping, ergonomic chest
// crate carry inside 92 cm arm reach, and calibrated rifle/pistol Left-Hand foregrip specs.
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceCharacterFirstThirdPersonTest,
	"SpaceGame.Character.FirstThirdPersonMetaHuman",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceCharacterFirstThirdPersonTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// ------------------------------------------------------------------------
	// 1. NearClipPlane Config Verification (<= 3.0 cm prevents 1P weapon/body clipping)
	// ------------------------------------------------------------------------
	{
		float NearClipPlaneCm = 0.0f;
		bool bFoundNearClip = false;
		if (GConfig && GConfig->GetFloat(TEXT("/Script/Engine.Engine"), TEXT("NearClipPlane"), NearClipPlaneCm, GEngineIni))
		{
			bFoundNearClip = true;
		}
		else
		{
			FString DefaultEngineText;
			const FString DefaultEnginePath = FPaths::ProjectConfigDir() / TEXT("DefaultEngine.ini");
			if (FFileHelper::LoadFileToString(DefaultEngineText, *DefaultEnginePath))
			{
				TArray<FString> Lines;
				DefaultEngineText.ParseIntoArrayLines(Lines);
				for (const FString& RawLine : Lines)
				{
					const FString Line = RawLine.TrimStartAndEnd();
					if (Line.StartsWith(TEXT("NearClipPlane=")))
					{
						NearClipPlaneCm = FCString::Atof(*Line.RightChop(14));
						bFoundNearClip = true;
						break;
					}
				}
			}
		}
		TestTrue(TEXT("Config/DefaultEngine.ini defines [/Script/Engine.Engine] NearClipPlane"), bFoundNearClip);
		TestTrue(
			FString::Printf(TEXT("NearClipPlane (%.2f cm) is positive and <= 3.0 cm"), NearClipPlaneCm),
			NearClipPlaneCm > 0.0f && NearClipPlaneCm <= 3.0f);
	}

	// ------------------------------------------------------------------------
	// 2. Smooth 0.22 s 1P<->3P View Blend, Context Boom Distances, Spring Arm & FOV
	// ------------------------------------------------------------------------
	{
		TestTrue(
			TEXT("1P<->3P view blend duration is 0.22 s"),
			FMath::IsNearlyEqual(ASpaceCharacter::ViewBlendDurationSec, 0.22f, 0.01f));

		float BlendAlpha = 0.0f;
		BlendAlpha = ASpaceCharacter::StepViewBlendAlpha(BlendAlpha, /*bTargetThirdPerson=*/true, 0.11f);
		TestTrue(
			FString::Printf(TEXT("Halfway 1P->3P blend at 0.11 s is ~0.50 (got %.3f)"), BlendAlpha),
			FMath::IsNearlyEqual(BlendAlpha, 0.5f, 0.02f));
		BlendAlpha = ASpaceCharacter::StepViewBlendAlpha(BlendAlpha, /*bTargetThirdPerson=*/true, 0.11f);
		TestTrue(
			FString::Printf(TEXT("Full 1P->3P blend at 0.22 s reaches 1.0 (got %.3f)"), BlendAlpha),
			FMath::IsNearlyEqual(BlendAlpha, 1.0f, 0.001f));
		BlendAlpha = ASpaceCharacter::StepViewBlendAlpha(BlendAlpha, /*bTargetThirdPerson=*/false, 0.22f);
		TestTrue(
			FString::Printf(TEXT("Full 3P->1P blend at 0.22 s returns to 0.0 (got %.3f)"), BlendAlpha),
			FMath::IsNearlyEqual(BlendAlpha, 0.0f, 0.001f));

		const double AdsBoomCm = ASpaceCharacter::ComputeContextBoomDistanceCm(/*bAiming=*/true, /*bIndoorOrAboard=*/false);
		const double IndoorBoomCm = ASpaceCharacter::ComputeContextBoomDistanceCm(/*bAiming=*/false, /*bIndoorOrAboard=*/true);
		const double ExplorationBoomCm = ASpaceCharacter::ComputeContextBoomDistanceCm(/*bAiming=*/false, /*bIndoorOrAboard=*/false);
		const double FallbackBoomCm = ASpaceCharacter::ComputeContextBoomDistanceCm(/*bAiming=*/false, /*bIndoorOrAboard=*/false, /*bOrbitActive=*/true);

		TestTrue(
			FString::Printf(TEXT("Context 3P boom hierarchy ADS (%.1f) < Indoor (%.1f) < Exploration (%.1f) < Fallback (%.1f)"),
				AdsBoomCm, IndoorBoomCm, ExplorationBoomCm, FallbackBoomCm),
			AdsBoomCm < IndoorBoomCm && IndoorBoomCm < ExplorationBoomCm && ExplorationBoomCm < FallbackBoomCm);
		TestTrue(TEXT("ADS 3P boom is 125 cm"), FMath::IsNearlyEqual(AdsBoomCm, 125.0, 0.1));
		TestTrue(TEXT("Indoor/aboard 3P boom is 165 cm"), FMath::IsNearlyEqual(IndoorBoomCm, 165.0, 0.1));
		TestTrue(TEXT("Exploration 3P boom is 220 cm"), FMath::IsNearlyEqual(ExplorationBoomCm, 220.0, 0.1));
		TestTrue(TEXT("Orbit/fallback 3P boom is 330 cm"), FMath::IsNearlyEqual(FallbackBoomCm, 330.0, 0.1));

		// Damped collision spring arm: fast retract on wall hit (never penetrates), smooth extend on clear (no 1-frame pop).
		double SpringBoomCm = ExplorationBoomCm;
		SpringBoomCm = ASpaceCharacter::StepDampedBoomLengthCm(SpringBoomCm, ExplorationBoomCm, 95.0, /*bHitObstacle=*/true, 0.016f);
		TestTrue(
			FString::Printf(TEXT("3P spring arm retracts cleanly to obstacle <= 95 cm (got %.2f cm)"), SpringBoomCm),
			SpringBoomCm <= 95.01 && SpringBoomCm >= 28.0);
		const double AfterOneClearFrameCm = ASpaceCharacter::StepDampedBoomLengthCm(SpringBoomCm, ExplorationBoomCm, ExplorationBoomCm, /*bHitObstacle=*/false, 0.016f);
		TestTrue(
			FString::Printf(TEXT("3P spring arm extends smoothly on clear without 1-frame pop (%.2f -> %.2f < %.2f)"),
				SpringBoomCm, AfterOneClearFrameCm, ExplorationBoomCm),
			AfterOneClearFrameCm > SpringBoomCm && AfterOneClearFrameCm < ExplorationBoomCm - 20.0);

		// Smooth FOV blend targets: ADS -15 deg, Sprint +6 deg.
		const float BaseFov = 75.0f;
		const float AdsFov = ASpaceCharacter::ComputeTargetFovDeg(BaseFov, /*bAiming=*/true, /*bSprinting=*/false);
		const float SprintFov = ASpaceCharacter::ComputeTargetFovDeg(BaseFov, /*bAiming=*/false, /*bSprinting=*/true);
		TestTrue(TEXT("ADS target FOV is Base - 15 deg"), FMath::IsNearlyEqual(AdsFov, 60.0f, 0.01f));
		TestTrue(TEXT("Sprint target FOV is Base + 6 deg"), FMath::IsNearlyEqual(SprintFov, 81.0f, 0.01f));
		TestTrue(TEXT("FOV hierarchy ADS < Base < Sprint"), AdsFov < BaseFov && BaseFov < SprintFov);
	}

	// ------------------------------------------------------------------------
	// 3. Seated Smart-Object Freelook Clamping (+/-75 deg yaw, -45..+60 deg pitch, body locked)
	// ------------------------------------------------------------------------
	{
		double YawRightRad = FMath::DegreesToRadians(160.0);
		double PitchUpRad = FMath::DegreesToRadians(88.0);
		ASpaceCharacter::ClampSeatedFreelook(YawRightRad, PitchUpRad);
		TestTrue(
			FString::Printf(TEXT("Seated freelook positive yaw clamps to +75 deg (got %.2f deg)"), FMath::RadiansToDegrees(YawRightRad)),
			FMath::IsNearlyEqual(FMath::RadiansToDegrees(YawRightRad), 75.0, 0.01));
		TestTrue(
			FString::Printf(TEXT("Seated freelook positive pitch clamps to +60 deg (got %.2f deg)"), FMath::RadiansToDegrees(PitchUpRad)),
			FMath::IsNearlyEqual(FMath::RadiansToDegrees(PitchUpRad), 60.0, 0.01));

		double YawLeftRad = FMath::DegreesToRadians(-145.0);
		double PitchDownRad = FMath::DegreesToRadians(-80.0);
		ASpaceCharacter::ClampSeatedFreelook(YawLeftRad, PitchDownRad);
		TestTrue(
			FString::Printf(TEXT("Seated freelook negative yaw clamps to -75 deg (got %.2f deg)"), FMath::RadiansToDegrees(YawLeftRad)),
			FMath::IsNearlyEqual(FMath::RadiansToDegrees(YawLeftRad), -75.0, 0.01));
		TestTrue(
			FString::Printf(TEXT("Seated freelook negative pitch clamps to -45 deg (got %.2f deg)"), FMath::RadiansToDegrees(PitchDownRad)),
			FMath::IsNearlyEqual(FMath::RadiansToDegrees(PitchDownRad), -45.0, 0.01));

		// Mid-range look angles stay unclamped while body seat heading stays locked to seat forward.
		double MidYawRad = FMath::DegreesToRadians(35.0);
		double MidPitchRad = FMath::DegreesToRadians(18.0);
		ASpaceCharacter::ClampSeatedFreelook(MidYawRad, MidPitchRad);
		TestTrue(TEXT("Mid-range seated yaw (+35 deg) passes through unclamped"), FMath::IsNearlyEqual(FMath::RadiansToDegrees(MidYawRad), 35.0, 0.01));
		TestTrue(TEXT("Mid-range seated pitch (+18 deg) passes through unclamped"), FMath::IsNearlyEqual(FMath::RadiansToDegrees(MidPitchRad), 18.0, 0.01));

		const FVector SeatFacing = FVector(1.0, 0.0, 0.0);
		const FVector SeatUp = FVector(0.0, 0.0, 1.0);
		const FVector SeatRight = FVector::CrossProduct(SeatUp, SeatFacing).GetSafeNormal();
		const FVector ClampedLookFwd = (SeatFacing * FMath::Cos(YawRightRad) + SeatRight * FMath::Sin(YawRightRad)).GetSafeNormal();
		// Seat body stays locked at SeatFacing (dot == 1.0) while gaze remains strictly forward hemisphere (dot > 0.25).
		TestTrue(
			TEXT("Seated freelook look ray remains inside forward +/-75 deg cone relative to locked seat facing"),
			FVector::DotProduct(SeatFacing, ClampedLookFwd) >= FMath::Cos(FMath::DegreesToRadians(75.5)));
	}

	// ------------------------------------------------------------------------
	// 4. Ergonomic Chest Carried Crate Distance (<= 75 cm, well inside 92 cm arm reach)
	// ------------------------------------------------------------------------
	{
		struct FFrameCase
		{
			const TCHAR* Name;
			FVector Up;
			FVector Facing;
		};
		const FFrameCase Frames[] = {
			{TEXT("NorthPoleZUp"),     FVector(0.0, 0.0, 1.0), FVector(1.0, 0.0, 0.0)},
			{TEXT("EquatorXUp"),       FVector(1.0, 0.0, 0.0), FVector(0.0, 1.0, 0.0)},
			{TEXT("Banked35ShipDeck"), FRotator(15.0, 30.0, 35.0).Quaternion().GetUpVector(), FRotator(15.0, 30.0, 35.0).Quaternion().GetForwardVector()},
		};
		for (const FFrameCase& Frame : Frames)
		{
			const FVector SafeUp = Frame.Up.GetSafeNormal();
			const FVector SafeFwd = (Frame.Facing - SafeUp * FVector::DotProduct(Frame.Facing, SafeUp)).GetSafeNormal();
			const FVector SafeRight = FVector::CrossProduct(SafeUp, SafeFwd).GetSafeNormal();
			const FVector HeadCm(1000.0, -500.0, 2000.0);
			const FVector CrateCm = ASpaceCharacter::ComputeCarriedCrateLocationCm(HeadCm, SafeFwd, SafeUp);
			const double DistFromHeadCm = FVector::Dist(HeadCm, CrateCm);
			TestTrue(
				FString::Printf(TEXT("%s: Carried crate center distance from head (%.2f cm) <= 75 cm"), Frame.Name, DistFromHeadCm),
				DistFromHeadCm <= 75.0 && DistFromHeadCm >= 35.0);

			// Verify both CrateHandle_L and CrateHandle_R sit comfortably inside 92 cm anatomical arm reach.
			const FVector ShoulderLCm = HeadCm - SafeUp * 20.0 - SafeRight * 18.0;
			const FVector ShoulderRCm = HeadCm - SafeUp * 20.0 + SafeRight * 18.0;
			const FVector HandleLCm = CrateCm - SafeRight * 26.0 + SafeUp * 8.0;
			const FVector HandleRCm = CrateCm + SafeRight * 26.0 + SafeUp * 8.0;
			const double ReachLCm = FVector::Dist(ShoulderLCm, HandleLCm);
			const double ReachRCm = FVector::Dist(ShoulderRCm, HandleRCm);
			TestTrue(
				FString::Printf(TEXT("%s: Left/Right crate handle reach (%.2f / %.2f cm) <= 75 cm and inside %.0f cm arm envelope"),
					Frame.Name, ReachLCm, ReachRCm, ASpaceCharacter::MaxArmReachEnvelopeCm),
				ReachLCm <= 75.0 && ReachRCm <= 75.0 && ReachLCm < ASpaceCharacter::MaxArmReachEnvelopeCm && ReachRCm < ASpaceCharacter::MaxArmReachEnvelopeCm);
		}
	}

	// ------------------------------------------------------------------------
	// 5. Calibrated weapon_rifle & weapon_pistol Left-Hand Foregrip Spec Resolution
	// ------------------------------------------------------------------------
	{
		FSpaceHeldPropMountSpec RifleSpec;
		const bool bFoundRifle = SpaceMetaHuman::FindHeldPropMountSpec(FName(TEXT("weapon_rifle")), RifleSpec);
		TestTrue(TEXT("SpaceMetaHuman::FindHeldPropMountSpec resolves weapon_rifle"), bFoundRifle);
		TestTrue(TEXT("weapon_rifle is marked two-handed"), RifleSpec.bTwoHanded);
		TestTrue(
			FString::Printf(TEXT("weapon_rifle LeftHandForegripLocalCm is forward along barrel (X=%.2f cm)"), RifleSpec.LeftHandForegripLocalCm.X),
			RifleSpec.LeftHandForegripLocalCm.X > 15.0 && RifleSpec.LeftHandForegripLocalCm.X < 40.0);
		TestEqual(TEXT("weapon_rifle attaches to HandGrip_R"), RifleSpec.AttachBoneOrSocket, FName(TEXT("HandGrip_R")));
		TestTrue(TEXT("weapon_rifle has positive muzzle offset"), RifleSpec.MuzzleLocalCm.X > 30.0);

		FSpaceHeldPropMountSpec PistolSpec;
		const bool bFoundPistol = SpaceMetaHuman::FindHeldPropMountSpec(FName(TEXT("weapon_pistol")), PistolSpec);
		TestTrue(TEXT("SpaceMetaHuman::FindHeldPropMountSpec resolves weapon_pistol"), bFoundPistol);
		TestTrue(TEXT("weapon_pistol is marked two-handed for Weaver support"), PistolSpec.bTwoHanded);
		TestFalse(TEXT("weapon_pistol LeftHandForegripLocalCm is non-zero"), PistolSpec.LeftHandForegripLocalCm.IsNearlyZero());
		TestEqual(TEXT("weapon_pistol attaches to HandGrip_R"), PistolSpec.AttachBoneOrSocket, FName(TEXT("HandGrip_R")));
		TestTrue(TEXT("weapon_pistol has positive muzzle offset"), PistolSpec.MuzzleLocalCm.X > 10.0);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
