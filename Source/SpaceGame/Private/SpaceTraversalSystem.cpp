#include "SpaceTraversalSystem.h"

#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "SpaceAnimInstance.h"

namespace
{
	FVector SafeNormalizedOrFallback(const FVector& Vec, const FVector& Fallback)
	{
		return Vec.GetSafeNormal(UE_SMALL_NUMBER, Fallback);
	}

	float SmoothStep01(float Alpha)
	{
		const float T = FMath::Clamp(Alpha, 0.0f, 1.0f);
		return T * T * (3.0f - 2.0f * T);
	}

	FQuat MakePlanetAlignedQuat(const FVector& ForwardTangent, const FVector& UpAxis)
	{
		const FVector Up = SafeNormalizedOrFallback(UpAxis, FVector::UpVector);
		FVector Fwd = ForwardTangent - Up * FVector::DotProduct(ForwardTangent, Up);
		if (Fwd.IsNearlyZero())
		{
			const FVector FallbackRef = (FMath::Abs(FVector::DotProduct(Up, FVector::ForwardVector)) < 0.9f)
				? FVector::ForwardVector
				: FVector::RightVector;
			Fwd = FallbackRef - Up * FVector::DotProduct(FallbackRef, Up);
		}
		Fwd = SafeNormalizedOrFallback(Fwd, FVector::ForwardVector);
		return FRotationMatrix::MakeFromXZ(Fwd, Up).ToQuat();
	}

	// =========================================================================
	// Verified On-Disk Epic GASP MetaHuman Traversal & Jump Clip Catalog
	// Directory: Content/Animation/MetaHuman/Retargeted/Locomotion/Jog/ (44 clips)
	//          + Content/Animation/MetaHuman/Retargeted/Combat/Rifle/   (12 armed jump clips)
	// =========================================================================

	// --- Neutral Hurdle (10 verified clips) ---
	const TCHAR* const kGaspNeutralHurdleStandV2L = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_stand_F_V2_Lfoot");
	const TCHAR* const kGaspNeutralHurdleStandV2R = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_stand_F_V2_Rfoot");
	const TCHAR* const kGaspNeutralHurdleWalkV1L  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_walk_F_Lfoot");
	const TCHAR* const kGaspNeutralHurdleWalkV1R  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspNeutralHurdleWalkV2L  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_walk_F_V2_Lfoot");
	const TCHAR* const kGaspNeutralHurdleWalkV2R  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_walk_F_V2_Rfoot");
	const TCHAR* const kGaspNeutralHurdleRunV1L   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot");
	const TCHAR* const kGaspNeutralHurdleRunV1R   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_run_F_Rfoot");
	const TCHAR* const kGaspNeutralHurdleRunV2L   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_run_F_V2_Lfoot");
	const TCHAR* const kGaspNeutralHurdleRunV2R   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_run_F_V2_Rfoot");

	// --- Neutral Mantle (6 verified clips) ---
	const TCHAR* const kGaspNeutralMantleStandL   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_stand_F_Lfoot");
	const TCHAR* const kGaspNeutralMantleStandR   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_stand_F_Rfoot");
	const TCHAR* const kGaspNeutralMantleWalkL    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_walk_F_Lfoot");
	const TCHAR* const kGaspNeutralMantleWalkR    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspNeutralMantleRunL     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_run_F_Lfoot");
	const TCHAR* const kGaspNeutralMantleRunR     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_run_F_Rfoot");

	// --- Neutral Vault (3 verified clips) ---
	const TCHAR* const kGaspNeutralVaultStandL    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_stand_F_Lfoot");
	const TCHAR* const kGaspNeutralVaultWalkR     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspNeutralVaultRunL      = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_run_F_Lfoot");

	// --- Relaxed Hurdle (10 verified clips) ---
	const TCHAR* const kGaspRelaxedHurdleStandV2L = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_stand_F_V2_Lfoot");
	const TCHAR* const kGaspRelaxedHurdleStandV2R = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_stand_F_V2_Rfoot");
	const TCHAR* const kGaspRelaxedHurdleWalkV1L  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_walk_F_Lfoot");
	const TCHAR* const kGaspRelaxedHurdleWalkV1R  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspRelaxedHurdleWalkV2L  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_walk_F_V2_Lfoot");
	const TCHAR* const kGaspRelaxedHurdleWalkV2R  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_walk_F_V2_Rfoot");
	const TCHAR* const kGaspRelaxedHurdleRunV1L   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_run_F_Lfoot");
	const TCHAR* const kGaspRelaxedHurdleRunV1R   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_run_F_Rfoot");
	const TCHAR* const kGaspRelaxedHurdleRunV2L   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_run_F_V2_Lfoot");
	const TCHAR* const kGaspRelaxedHurdleRunV2R   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Hurdle_1_0_run_F_V2_Rfoot");

	// --- Relaxed Mantle (6 verified clips) ---
	const TCHAR* const kGaspRelaxedMantleStandL   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_stand_F_Lfoot");
	const TCHAR* const kGaspRelaxedMantleStandR   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_stand_F_Rfoot");
	const TCHAR* const kGaspRelaxedMantleWalkL    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_walk_F_Lfoot");
	const TCHAR* const kGaspRelaxedMantleWalkR    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspRelaxedMantleRunL     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_run_F_Lfoot");
	const TCHAR* const kGaspRelaxedMantleRunR     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Mantle_1_0_run_F_Rfoot");

	// --- Relaxed Vault (3 verified clips) ---
	const TCHAR* const kGaspRelaxedVaultStandL    = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Vault_1_0_stand_F_Lfoot");
	const TCHAR* const kGaspRelaxedVaultWalkR     = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Vault_1_0_walk_F_Rfoot");
	const TCHAR* const kGaspRelaxedVaultRunL      = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Vault_1_0_run_F_Lfoot");

	// --- Unarmed Jump / Fall / Land (6 verified clips -> 38 + 6 = 44 total in Locomotion/Jog/) ---
	const TCHAR* const kGaspUnarmedJumpStart      = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Start");
	const TCHAR* const kGaspUnarmedJumpStartLoop  = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Start_Loop");
	const TCHAR* const kGaspUnarmedJumpApex       = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Apex");
	const TCHAR* const kGaspUnarmedJumpFallLoop   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Fall_Loop");
	const TCHAR* const kGaspUnarmedJumpFallLand   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Fall_Land");
	const TCHAR* const kGaspUnarmedJumpRecovery   = TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_RecoveryAdditive");

	// --- Armed Pistol Jump / Fall / Land (6 verified clips in Combat/Rifle/) ---
	const TCHAR* const kGaspPistolJumpStart       = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_Start");
	const TCHAR* const kGaspPistolJumpStartLoop   = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_Start_Loop");
	const TCHAR* const kGaspPistolJumpApex        = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_Apex");
	const TCHAR* const kGaspPistolJumpFallLoop    = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_Fall_Loop");
	const TCHAR* const kGaspPistolJumpFallLand    = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_Fall_Land");
	const TCHAR* const kGaspPistolJumpRecovery    = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Jump_RecoveryAdditive");

	// --- Armed Rifle Jump / Fall / Land (6 verified clips in Combat/Rifle/) ---
	const TCHAR* const kGaspRifleJumpStart        = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Start");
	const TCHAR* const kGaspRifleJumpStartLoop    = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Start_Loop");
	const TCHAR* const kGaspRifleJumpApex         = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Apex");
	const TCHAR* const kGaspRifleJumpFallLoop     = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Fall_Loop");
	const TCHAR* const kGaspRifleJumpFallLand     = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Fall_Land");
	const TCHAR* const kGaspRifleJumpRecovery     = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_RecoveryAdditive");

	const TCHAR* const kAllGaspTraversalAndJumpClips[] = {
		// Neutral Hurdle (10)
		kGaspNeutralHurdleStandV2L,
		kGaspNeutralHurdleStandV2R,
		kGaspNeutralHurdleWalkV1L,
		kGaspNeutralHurdleWalkV1R,
		kGaspNeutralHurdleWalkV2L,
		kGaspNeutralHurdleWalkV2R,
		kGaspNeutralHurdleRunV1L,
		kGaspNeutralHurdleRunV1R,
		kGaspNeutralHurdleRunV2L,
		kGaspNeutralHurdleRunV2R,
		// Neutral Mantle (6)
		kGaspNeutralMantleStandL,
		kGaspNeutralMantleStandR,
		kGaspNeutralMantleWalkL,
		kGaspNeutralMantleWalkR,
		kGaspNeutralMantleRunL,
		kGaspNeutralMantleRunR,
		// Neutral Vault (3)
		kGaspNeutralVaultStandL,
		kGaspNeutralVaultWalkR,
		kGaspNeutralVaultRunL,
		// Relaxed Hurdle (10)
		kGaspRelaxedHurdleStandV2L,
		kGaspRelaxedHurdleStandV2R,
		kGaspRelaxedHurdleWalkV1L,
		kGaspRelaxedHurdleWalkV1R,
		kGaspRelaxedHurdleWalkV2L,
		kGaspRelaxedHurdleWalkV2R,
		kGaspRelaxedHurdleRunV1L,
		kGaspRelaxedHurdleRunV1R,
		kGaspRelaxedHurdleRunV2L,
		kGaspRelaxedHurdleRunV2R,
		// Relaxed Mantle (6)
		kGaspRelaxedMantleStandL,
		kGaspRelaxedMantleStandR,
		kGaspRelaxedMantleWalkL,
		kGaspRelaxedMantleWalkR,
		kGaspRelaxedMantleRunL,
		kGaspRelaxedMantleRunR,
		// Relaxed Vault (3)
		kGaspRelaxedVaultStandL,
		kGaspRelaxedVaultWalkR,
		kGaspRelaxedVaultRunL,
		// Unarmed Jump / Fall / Land (6)
		kGaspUnarmedJumpStart,
		kGaspUnarmedJumpStartLoop,
		kGaspUnarmedJumpApex,
		kGaspUnarmedJumpFallLoop,
		kGaspUnarmedJumpFallLand,
		kGaspUnarmedJumpRecovery,
	};

	const TCHAR* const kAllArmedJumpClips[] = {
		kGaspPistolJumpStart,
		kGaspPistolJumpStartLoop,
		kGaspPistolJumpApex,
		kGaspPistolJumpFallLoop,
		kGaspPistolJumpFallLand,
		kGaspPistolJumpRecovery,
		kGaspRifleJumpStart,
		kGaspRifleJumpStartLoop,
		kGaspRifleJumpApex,
		kGaspRifleJumpFallLoop,
		kGaspRifleJumpFallLand,
		kGaspRifleJumpRecovery,
	};
}

// ============================================================================
// FSpaceTraversalProber
// ============================================================================

FVector FSpaceTraversalProber::SafeUp(const FVector& UpVector)
{
	return SafeNormalizedOrFallback(UpVector, FVector::UpVector);
}

FVector FSpaceTraversalProber::ProjectOntoTangentPlane(const FVector& Vector, const FVector& UpVector)
{
	const FVector Up = SafeUp(UpVector);
	return Vector - Up * FVector::DotProduct(Vector, Up);
}

ESpaceTraversalAction FSpaceTraversalProber::ClassifyDimensions(
	float ObstacleHeightCm,
	float ObstacleDepthCm,
	bool bClearLandingSpace,
	bool bHasHeadroom,
	bool bHasBackEdge,
	float ApproachSpeedCmS)
{
	using namespace SpaceTraversalConstants;

	if (!bHasHeadroom)
	{
		return ESpaceTraversalAction::None;
	}
	if (ObstacleHeightCm < StepUpMinHeightCm || ObstacleHeightCm > MantleMaxHeightCm)
	{
		return ESpaceTraversalAction::None;
	}

	const bool bCanCrossOver = bHasBackEdge && bClearLandingSpace;

	// 1. Low step-up strictly below hurdle minimum (0.30..0.50 m)
	if (ObstacleHeightCm < HurdleMinHeightCm)
	{
		return bClearLandingSpace ? ESpaceTraversalAction::StepUpLow : ESpaceTraversalAction::None;
	}

	// 2. HurdleLow band: 0.50..0.95 m, depth <= 0.85 m, clear far-side landing space.
	//    In the 0.85..0.95 m overlap zone with VaultCover:
	//      - Fast running approach (>= RunSpeedThresholdCmS) prefers HurdleLow (clear without stopping).
	//      - Standing/walking approach over >= 0.85 m prefers VaultCover (hand-plant cover vault).
	const bool bInHurdleHeight = (ObstacleHeightCm >= HurdleMinHeightCm && ObstacleHeightCm <= HurdleMaxHeightCm);
	const bool bInHurdleDepth = (ObstacleDepthCm > 0.0f && ObstacleDepthCm <= HurdleMaxDepthCm);
	if (bCanCrossOver && bInHurdleHeight && bInHurdleDepth)
	{
		const bool bStrictlyBelowVault = (ObstacleHeightCm < VaultMinHeightCm);
		const bool bFastHurdleOverlap = (ApproachSpeedCmS >= RunSpeedThresholdCmS);
		if (bStrictlyBelowVault || bFastHurdleOverlap)
		{
			return ESpaceTraversalAction::HurdleLow;
		}
	}

	// 3. StepUpLow fallback for 0.50..0.55 m deep platforms / curbs that are too thick to hurdle.
	if (ObstacleHeightCm <= StepUpMaxHeightCm)
	{
		const bool bDeepWalkableStep = (!bHasBackEdge || ObstacleDepthCm > HurdleMaxDepthCm);
		if (bDeepWalkableStep && bClearLandingSpace)
		{
			return ESpaceTraversalAction::StepUpLow;
		}
		return ESpaceTraversalAction::None;
	}

	// 4. VaultCover band: 0.85..1.30 m, depth <= 1.15 m, clear far-side landing space
	//    (matches 1.05..1.10 m mkh_deployable_cover_barricade & low cover).
	const bool bInVaultHeight = (ObstacleHeightCm >= VaultMinHeightCm && ObstacleHeightCm <= VaultMaxHeightCm);
	const bool bInVaultDepth = (ObstacleDepthCm > 0.0f && ObstacleDepthCm <= VaultMaxDepthCm);
	if (bCanCrossOver && bInVaultHeight && bInVaultDepth)
	{
		return ESpaceTraversalAction::VaultCover;
	}

	// 5. MantleMedium band: 1.25..2.15 m climb up onto a ledge or platform
	//    (or deep non-vaultable ledges > 1.15 m thick inside 0.85..2.15 m when landing on top is clear).
	const bool bInMantleHeight = (ObstacleHeightCm >= MantleMinHeightCm && ObstacleHeightCm <= MantleMaxHeightCm);
	const bool bWideLedgeSurface = (!bHasBackEdge || ObstacleDepthCm >= MantleMinLedgeDepthCm);
	if (bInMantleHeight && bWideLedgeSurface && bClearLandingSpace)
	{
		return ESpaceTraversalAction::MantleMedium;
	}

	// Deep solid platform between 0.55..1.25 m (too thick to vault across, safe walkable top):
	if (ObstacleHeightCm > StepUpMaxHeightCm && ObstacleHeightCm < MantleMinHeightCm)
	{
		const bool bTooDeepToVault = (!bHasBackEdge || ObstacleDepthCm > VaultMaxDepthCm);
		if (bTooDeepToVault && bClearLandingSpace)
		{
			return ESpaceTraversalAction::MantleMedium;
		}
	}

	return ESpaceTraversalAction::None;
}

ESpaceTraversalAction FSpaceTraversalProber::ClassifyObstacle(
	FSpaceTraversalProbeResult& InOutResult,
	float ApproachSpeedCmS)
{
	if (!InOutResult.bHasFrontWall || !InOutResult.bHasTopSurface)
	{
		InOutResult.Action = ESpaceTraversalAction::None;
		InOutResult.bValid = false;
		return ESpaceTraversalAction::None;
	}

	const ESpaceTraversalAction Classified = ClassifyDimensions(
		InOutResult.ObstacleHeightCm,
		InOutResult.ObstacleDepthCm,
		InOutResult.bClearLandingSpace,
		InOutResult.bHasHeadroom,
		InOutResult.bHasBackEdge,
		ApproachSpeedCmS);

	InOutResult.Action = Classified;
	InOutResult.bValid = (Classified != ESpaceTraversalAction::None);
	return Classified;
}

FSpaceTraversalProbeResult FSpaceTraversalProber::ProbeWithQuery(
	const FSpaceTraversalProbeParams& Params,
	const FSpaceTraversalRayQueryFn& RayQuery)
{
	using namespace SpaceTraversalConstants;

	FSpaceTraversalProbeResult Result;
	const FVector Up = SafeUp(Params.UpVector);
	Result.UpVector = Up;

	if (!RayQuery)
	{
		return Result;
	}

	FVector Forward = ProjectOntoTangentPlane(Params.ForwardDir, Up);
	if (Forward.IsNearlyZero())
	{
		return Result;
	}
	Forward = Forward.GetSafeNormal();

	const double MaxProbeDist = static_cast<double>(FMath::Max(Params.MaxProbeDistanceCm, 40.0f));
	const FVector FeetCm = Params.ActorFeetLocationCm;

	// -------------------------------------------------------------------------
	// Ray 1: Forward obstacle face rays (torso -> low step -> high ledge)
	// -------------------------------------------------------------------------
	const float ForwardRayHeights[] = {
		TorsoProbeHeightCm,
		LowStepProbeHeightCm,
		HighLedgeProbeHeightCm,
	};

	FSpaceTraversalRayHit WallHit;
	bool bFoundWall = false;
	for (int32 Idx = 0; Idx < static_cast<int32>(UE_ARRAY_COUNT(ForwardRayHeights)); ++Idx)
	{
		const double ProbeH = static_cast<double>(ForwardRayHeights[Idx]);
		const FVector Start = FeetCm + Up * ProbeH;
		const FVector End = Start + Forward * MaxProbeDist;
		FSpaceTraversalRayHit CandidateHit;
		if (RayQuery(Start, End, CandidateHit) && CandidateHit.bBlockingHit)
		{
			const double NormalUpDot = FMath::Abs(FVector::DotProduct(CandidateHit.ImpactNormal.GetSafeNormal(), Up));
			if (NormalUpDot <= static_cast<double>(MaxWallNormalUpDot))
			{
				WallHit = CandidateHit;
				bFoundWall = true;
				break;
			}
		}
	}

	if (!bFoundWall)
	{
		return Result;
	}

	Result.bHasFrontWall = true;
	FVector WallNormal = ProjectOntoTangentPlane(WallHit.ImpactNormal, Up).GetSafeNormal(UE_SMALL_NUMBER, -Forward);
	if (FVector::DotProduct(WallNormal, Forward) > 0.0)
	{
		WallNormal = -WallNormal;
	}
	Result.WallNormal = WallNormal;

	const FVector AcrossDir = -WallNormal;
	const FVector FrontWallFootOffset = ProjectOntoTangentPlane(WallHit.ImpactPoint - FeetCm, Up);
	const FVector FrontWallFootPoint = FeetCm + FrontWallFootOffset;
	Result.ApproachDistanceCm = static_cast<float>(FMath::Max(0.0, FVector::DotProduct(FrontWallFootOffset, AcrossDir)));

	// -------------------------------------------------------------------------
	// Ray 2: Downward top-surface ray to extract ObstacleHeightCm & FrontLedgePoint
	// -------------------------------------------------------------------------
	const FVector TopProbeHoriz = FrontWallFootPoint + AcrossDir * static_cast<double>(TopSurfaceInsetCm);
	const double TopStartH = static_cast<double>(MantleMaxHeightCm + TopRayStartAboveMaxCm);
	const double TopEndH = static_cast<double>(StepUpMinHeightCm - 10.0f);

	FSpaceTraversalRayHit TopHit;
	const bool bHitTop = RayQuery(
		TopProbeHoriz + Up * TopStartH,
		TopProbeHoriz + Up * TopEndH,
		TopHit) && TopHit.bBlockingHit;

	if (!bHitTop)
	{
		return Result;
	}

	const double MeasuredHeight = FVector::DotProduct(TopHit.ImpactPoint - FeetCm, Up);
	if (MeasuredHeight < static_cast<double>(StepUpMinHeightCm) ||
		MeasuredHeight > static_cast<double>(MantleMaxHeightCm))
	{
		Result.ObstacleHeightCm = static_cast<float>(MeasuredHeight);
		return Result;
	}

	Result.bHasTopSurface = true;
	Result.ObstacleHeightCm = static_cast<float>(MeasuredHeight);
	Result.FrontLedgePoint = FrontWallFootPoint + Up * MeasuredHeight;

	// -------------------------------------------------------------------------
	// Ray 2b: Headroom verification above FrontLedgePoint
	// -------------------------------------------------------------------------
	FSpaceTraversalRayHit HeadroomHit;
	const bool bBlockedVaultHeadroom = RayQuery(
		Result.FrontLedgePoint + Up * 12.0,
		Result.FrontLedgePoint + Up * static_cast<double>(VaultClearanceHeadroomCm),
		HeadroomHit) && HeadroomHit.bBlockingHit;
	const bool bBlockedStandingHeadroom = bBlockedVaultHeadroom || (RayQuery(
		Result.FrontLedgePoint + Up * 12.0,
		Result.FrontLedgePoint + Up * static_cast<double>(StandingHeadroomCm),
		HeadroomHit) && HeadroomHit.bBlockingHit);

	Result.bHasHeadroom = !bBlockedVaultHeadroom;
	if (!Result.bHasHeadroom)
	{
		return Result;
	}

	// -------------------------------------------------------------------------
	// Ray 3: Incremental depth / back-edge scan along AcrossDir
	// -------------------------------------------------------------------------
	double LastTopDist = static_cast<double>(TopSurfaceInsetCm);
	double LastTopHeight = MeasuredHeight;
	bool bFoundDropOff = false;
	double DropOffScanDist = static_cast<double>(DepthScanMaxCm);

	for (double ScanDist = static_cast<double>(TopSurfaceInsetCm + DepthScanStepCm);
		 ScanDist <= static_cast<double>(DepthScanMaxCm);
		 ScanDist += static_cast<double>(DepthScanStepCm))
	{
		const FVector SliceHoriz = FrontWallFootPoint + AcrossDir * ScanDist;
		FSpaceTraversalRayHit SliceHit;
		const bool bSliceHit = RayQuery(
			SliceHoriz + Up * (MeasuredHeight + 30.0),
			SliceHoriz + Up * (MeasuredHeight - static_cast<double>(TopContinuityToleranceCm) - 15.0),
			SliceHit) && SliceHit.bBlockingHit;

		if (bSliceHit)
		{
			const double SliceHeight = FVector::DotProduct(SliceHit.ImpactPoint - FeetCm, Up);
			if (FMath::Abs(SliceHeight - MeasuredHeight) <= static_cast<double>(TopContinuityToleranceCm))
			{
				LastTopDist = ScanDist;
				LastTopHeight = SliceHeight;
				continue;
			}
		}

		bFoundDropOff = true;
		DropOffScanDist = ScanDist;
		break;
	}

	if (bFoundDropOff)
	{
		// Refine BackLedgePoint via 3-step binary search between LastTopDist and DropOffScanDist (~2 cm precision).
		double LowDist = LastTopDist;
		double HighDist = DropOffScanDist;
		for (int32 Iter = 0; Iter < 3; ++Iter)
		{
			const double MidDist = 0.5 * (LowDist + HighDist);
			const FVector MidHoriz = FrontWallFootPoint + AcrossDir * MidDist;
			FSpaceTraversalRayHit MidHit;
			const bool bMidHit = RayQuery(
				MidHoriz + Up * (MeasuredHeight + 30.0),
				MidHoriz + Up * (MeasuredHeight - static_cast<double>(TopContinuityToleranceCm) - 15.0),
				MidHit) && MidHit.bBlockingHit;

			if (bMidHit)
			{
				const double MidHeight = FVector::DotProduct(MidHit.ImpactPoint - FeetCm, Up);
				if (FMath::Abs(MidHeight - MeasuredHeight) <= static_cast<double>(TopContinuityToleranceCm))
				{
					LowDist = MidDist;
					LastTopHeight = MidHeight;
					continue;
				}
			}
			HighDist = MidDist;
		}

		Result.bHasBackEdge = true;
		Result.ObstacleDepthCm = static_cast<float>(LowDist);
		Result.BackLedgePoint = FrontWallFootPoint + AcrossDir * LowDist + Up * LastTopHeight;
	}
	else
	{
		Result.bHasBackEdge = false;
		Result.ObstacleDepthCm = DepthScanMaxCm;
		Result.BackLedgePoint = FrontWallFootPoint + AcrossDir * static_cast<double>(DepthScanMaxCm) + Up * LastTopHeight;
	}

	// -------------------------------------------------------------------------
	// Ray 4: Far-side landing floor ray (Hurdle/Vault) OR top-ledge landing ray (Mantle/StepUp)
	// -------------------------------------------------------------------------
	const bool bCandidateCrossOver =
		Result.bHasBackEdge &&
		Result.ObstacleDepthCm <= VaultMaxDepthCm &&
		Result.ObstacleHeightCm >= HurdleMinHeightCm &&
		Result.ObstacleHeightCm <= VaultMaxHeightCm;

	if (bCandidateCrossOver)
	{
		const double FarOffset = static_cast<double>(Result.ObstacleDepthCm + LandingForwardOffsetCm);
		const FVector LandingProbeHoriz = FrontWallFootPoint + AcrossDir * FarOffset;

		// Check horizontal corridor above obstacle top to landing zone is unobstructed.
		FSpaceTraversalRayHit CorridorHit;
		const bool bCorridorBlocked = RayQuery(
			Result.FrontLedgePoint + Up * 35.0,
			LandingProbeHoriz + Up * (MeasuredHeight + 35.0),
			CorridorHit) && CorridorHit.bBlockingHit;

		if (!bCorridorBlocked)
		{
			FSpaceTraversalRayHit FloorHit;
			const bool bFloorFound = RayQuery(
				LandingProbeHoriz + Up * (MeasuredHeight + 35.0),
				LandingProbeHoriz - Up * static_cast<double>(MaxLandingDropCm),
				FloorHit) && FloorHit.bBlockingHit;

			if (bFloorFound)
			{
				const double LandingH = FVector::DotProduct(FloorHit.ImpactPoint - FeetCm, Up);
				const double DropCm = -LandingH;
				const double FloorUpDot = FVector::DotProduct(FloorHit.ImpactNormal.GetSafeNormal(), Up);
				const bool bValidDrop =
					DropCm <= static_cast<double>(MaxLandingDropCm) &&
					LandingH < (MeasuredHeight - 25.0) &&
					FloorUpDot >= 0.55;

				if (bValidDrop)
				{
					// Verify standing headroom at the landing floor point.
					FSpaceTraversalRayHit LandingCeilingHit;
					const bool bLandingCeilingBlocked = RayQuery(
						FloorHit.ImpactPoint + Up * 18.0,
						FloorHit.ImpactPoint + Up * static_cast<double>(StandingHeadroomCm),
						LandingCeilingHit) && LandingCeilingHit.bBlockingHit;

					if (!bLandingCeilingBlocked)
					{
						Result.LandingPoint = FloorHit.ImpactPoint;
						Result.DropHeightCm = static_cast<float>(DropCm);
						Result.bClearLandingSpace = true;
					}
				}
			}
		}
	}
	else
	{
		// Ledge-top landing for MantleMedium or StepUpLow.
		if (bBlockedStandingHeadroom)
		{
			Result.bHasHeadroom = false;
			Result.bClearLandingSpace = false;
			return Result;
		}

		const double MaxSafeInset = Result.bHasBackEdge
			? FMath::Min(static_cast<double>(MantleLandingInsetCm), static_cast<double>(Result.ObstacleDepthCm) * 0.65)
			: static_cast<double>(MantleLandingInsetCm);
		const double LedgeInset = FMath::Max(static_cast<double>(TopSurfaceInsetCm), MaxSafeInset);
		const FVector LedgeLandingHoriz = FrontWallFootPoint + AcrossDir * LedgeInset;

		FSpaceTraversalRayHit LedgeFloorHit;
		const bool bLedgeSurfaceHit = RayQuery(
			LedgeLandingHoriz + Up * (MeasuredHeight + 35.0),
			LedgeLandingHoriz + Up * (MeasuredHeight - static_cast<double>(TopContinuityToleranceCm)),
			LedgeFloorHit) && LedgeFloorHit.bBlockingHit;

		if (bLedgeSurfaceHit)
		{
			FSpaceTraversalRayHit LedgeCeilingHit;
			const bool bLedgeCeilingBlocked = RayQuery(
				LedgeFloorHit.ImpactPoint + Up * 15.0,
				LedgeFloorHit.ImpactPoint + Up * static_cast<double>(StandingHeadroomCm),
				LedgeCeilingHit) && LedgeCeilingHit.bBlockingHit;

			const bool bDeepEnoughToStand = (!Result.bHasBackEdge || Result.ObstacleDepthCm >= MantleMinLedgeDepthCm);
			if (!bLedgeCeilingBlocked && bDeepEnoughToStand)
			{
				Result.LandingPoint = LedgeFloorHit.ImpactPoint;
				Result.DropHeightCm = static_cast<float>(-FVector::DotProduct(LedgeFloorHit.ImpactPoint - FeetCm, Up));
				Result.bClearLandingSpace = true;
			}
			else if (bLedgeCeilingBlocked)
			{
				Result.bHasHeadroom = false;
			}
		}
	}

	ClassifyObstacle(Result, Params.ApproachSpeedCmS);
	return Result;
}

FSpaceTraversalProbeResult FSpaceTraversalProber::ProbeWorld(
	const UWorld* World,
	const FSpaceTraversalProbeParams& Params,
	const AActor* IgnoreActor)
{
	if (!World)
	{
		FSpaceTraversalProbeResult Empty;
		Empty.UpVector = SafeUp(Params.UpVector);
		return Empty;
	}

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(SpaceTraversalProbe), false, IgnoreActor);
	QueryParams.bReturnPhysicalMaterial = false;

	const FSpaceTraversalRayQueryFn WorldQuery =
		[World, QueryParams](const FVector& StartCm, const FVector& EndCm, FSpaceTraversalRayHit& OutHit) -> bool
		{
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, StartCm, EndCm, ECC_WorldStatic, QueryParams))
			{
				OutHit.bBlockingHit = false;
				return false;
			}
			OutHit.bBlockingHit = Hit.bBlockingHit;
			OutHit.ImpactPoint = Hit.ImpactPoint;
			OutHit.ImpactNormal = Hit.ImpactNormal;
			OutHit.DistanceCm = static_cast<float>(FVector::Dist(StartCm, Hit.ImpactPoint));
			return Hit.bBlockingHit;
		};

	return ProbeWithQuery(Params, WorldQuery);
}

// ============================================================================
// FSpaceTraversalClipCatalog
// ============================================================================

ESpaceTraversalSpeedTier FSpaceTraversalClipCatalog::ClassifySpeedTier(float ApproachSpeedCmS)
{
	if (ApproachSpeedCmS >= SpaceTraversalConstants::RunSpeedThresholdCmS)
	{
		return ESpaceTraversalSpeedTier::Run;
	}
	if (ApproachSpeedCmS >= SpaceTraversalConstants::WalkSpeedThresholdCmS)
	{
		return ESpaceTraversalSpeedTier::Walk;
	}
	return ESpaceTraversalSpeedTier::Stand;
}

FSpaceTraversalClipSpec FSpaceTraversalClipCatalog::SelectClip(
	ESpaceTraversalAction Action,
	float ApproachSpeedCmS,
	float ObstacleHeightCm,
	ESpaceTraversalStyle Style,
	ESpaceTraversalFoot LeadFoot,
	bool bUseV2Variant)
{
	FSpaceTraversalClipSpec Spec;
	if (Action == ESpaceTraversalAction::None)
	{
		return Spec;
	}

	const ESpaceTraversalSpeedTier Tier = ClassifySpeedTier(ApproachSpeedCmS);
	const bool bRelaxed = (Style == ESpaceTraversalStyle::Relaxed);
	const bool bRightFoot = (LeadFoot == ESpaceTraversalFoot::Right);

	Spec.bValid = true;
	Spec.Action = Action;
	Spec.SpeedTier = Tier;
	Spec.Style = Style;
	Spec.LeadFoot = LeadFoot;

	switch (Action)
	{
	case ESpaceTraversalAction::HurdleLow:
	{
		const bool bPreferV2 = bUseV2Variant || (ObstacleHeightCm >= SpaceTraversalConstants::HurdleTallVariantHeightCm);
		switch (Tier)
		{
		case ESpaceTraversalSpeedTier::Stand:
			// Stand Hurdle on disk uses V2 for both Lfoot and Rfoot.
			Spec.bIsV2Variant = true;
			Spec.NominalDurationSec = 0.88f;
			Spec.PlayRate = 1.0f;
			Spec.ApexNormalizedTime = 0.34f;
			Spec.ClearNormalizedTime = 0.72f;
			Spec.PeakHandPlantIKWeight = 0.65f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedHurdleStandV2R : kGaspRelaxedHurdleStandV2L;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralHurdleStandV2R : kGaspNeutralHurdleStandV2L;
			}
			break;

		case ESpaceTraversalSpeedTier::Walk:
			Spec.bIsV2Variant = bPreferV2;
			Spec.NominalDurationSec = 0.78f;
			Spec.PlayRate = 1.0f;
			Spec.ApexNormalizedTime = 0.32f;
			Spec.ClearNormalizedTime = 0.70f;
			Spec.PeakHandPlantIKWeight = 0.60f;
			if (bRelaxed)
			{
				if (bPreferV2)
				{
					Spec.AssetPath = bRightFoot ? kGaspRelaxedHurdleWalkV2R : kGaspRelaxedHurdleWalkV2L;
				}
				else
				{
					Spec.AssetPath = bRightFoot ? kGaspRelaxedHurdleWalkV1R : kGaspRelaxedHurdleWalkV1L;
				}
			}
			else
			{
				if (bPreferV2)
				{
					Spec.AssetPath = bRightFoot ? kGaspNeutralHurdleWalkV2R : kGaspNeutralHurdleWalkV2L;
				}
				else
				{
					Spec.AssetPath = bRightFoot ? kGaspNeutralHurdleWalkV1R : kGaspNeutralHurdleWalkV1L;
				}
			}
			break;

		case ESpaceTraversalSpeedTier::Run:
			Spec.bIsV2Variant = bPreferV2;
			Spec.NominalDurationSec = 0.66f;
			Spec.PlayRate = 1.05f;
			Spec.ApexNormalizedTime = 0.30f;
			Spec.ClearNormalizedTime = 0.68f;
			Spec.PeakHandPlantIKWeight = 0.55f;
			if (bRelaxed)
			{
				if (bPreferV2)
				{
					Spec.AssetPath = bRightFoot ? kGaspRelaxedHurdleRunV2R : kGaspRelaxedHurdleRunV2L;
				}
				else
				{
					Spec.AssetPath = bRightFoot ? kGaspRelaxedHurdleRunV1R : kGaspRelaxedHurdleRunV1L;
				}
			}
			else
			{
				if (bPreferV2)
				{
					Spec.AssetPath = bRightFoot ? kGaspNeutralHurdleRunV2R : kGaspNeutralHurdleRunV2L;
				}
				else
				{
					Spec.AssetPath = bRightFoot ? kGaspNeutralHurdleRunV1R : kGaspNeutralHurdleRunV1L;
				}
			}
			break;
		}
		break;
	}

	case ESpaceTraversalAction::VaultCover:
	{
		// Verified on-disk GASP Vault clips: stand=Lfoot, walk=Rfoot, run=Lfoot (for both Neutral & Relaxed).
		Spec.ApexNormalizedTime = 0.34f;
		Spec.ClearNormalizedTime = 0.72f;
		Spec.PeakHandPlantIKWeight = 1.0f;
		switch (Tier)
		{
		case ESpaceTraversalSpeedTier::Stand:
			Spec.LeadFoot = ESpaceTraversalFoot::Left;
			Spec.NominalDurationSec = 0.92f;
			Spec.PlayRate = 1.0f;
			Spec.AssetPath = bRelaxed ? kGaspRelaxedVaultStandL : kGaspNeutralVaultStandL;
			break;

		case ESpaceTraversalSpeedTier::Walk:
			Spec.LeadFoot = ESpaceTraversalFoot::Right;
			Spec.NominalDurationSec = 0.80f;
			Spec.PlayRate = 1.0f;
			Spec.AssetPath = bRelaxed ? kGaspRelaxedVaultWalkR : kGaspNeutralVaultWalkR;
			break;

		case ESpaceTraversalSpeedTier::Run:
			Spec.LeadFoot = ESpaceTraversalFoot::Left;
			Spec.NominalDurationSec = 0.68f;
			Spec.PlayRate = 1.05f;
			Spec.AssetPath = bRelaxed ? kGaspRelaxedVaultRunL : kGaspNeutralVaultRunL;
			break;
		}
		break;
	}

	case ESpaceTraversalAction::MantleMedium:
	{
		// Scale duration slightly for taller ledges (1.25 m -> ~0.95 s; 2.15 m -> ~1.25 s).
		const float HeightScale01 = FMath::Clamp(
			(ObstacleHeightCm - SpaceTraversalConstants::MantleMinHeightCm) /
			FMath::Max(1.0f, SpaceTraversalConstants::MantleMaxHeightCm - SpaceTraversalConstants::MantleMinHeightCm),
			0.0f,
			1.0f);
		Spec.ApexNormalizedTime = 0.38f;
		Spec.ClearNormalizedTime = 0.78f;
		Spec.PeakHandPlantIKWeight = 1.0f;

		switch (Tier)
		{
		case ESpaceTraversalSpeedTier::Stand:
			Spec.NominalDurationSec = FMath::Lerp(1.02f, 1.28f, HeightScale01);
			Spec.PlayRate = 1.0f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleStandR : kGaspRelaxedMantleStandL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleStandR : kGaspNeutralMantleStandL;
			}
			break;

		case ESpaceTraversalSpeedTier::Walk:
			Spec.NominalDurationSec = FMath::Lerp(0.92f, 1.16f, HeightScale01);
			Spec.PlayRate = 1.0f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleWalkR : kGaspRelaxedMantleWalkL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleWalkR : kGaspNeutralMantleWalkL;
			}
			break;

		case ESpaceTraversalSpeedTier::Run:
			Spec.NominalDurationSec = FMath::Lerp(0.82f, 1.06f, HeightScale01);
			Spec.PlayRate = 1.05f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleRunR : kGaspRelaxedMantleRunL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleRunR : kGaspNeutralMantleRunL;
			}
			break;
		}
		break;
	}

	case ESpaceTraversalAction::StepUpLow:
	{
		// Reuses the verified GASP Mantle clip set at crisp accelerated cadence with zero hand-plant needed.
		Spec.ApexNormalizedTime = 0.36f;
		Spec.ClearNormalizedTime = 0.74f;
		Spec.PeakHandPlantIKWeight = 0.0f;
		Spec.PlayRate = 1.35f;

		switch (Tier)
		{
		case ESpaceTraversalSpeedTier::Stand:
			Spec.NominalDurationSec = 0.56f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleStandR : kGaspRelaxedMantleStandL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleStandR : kGaspNeutralMantleStandL;
			}
			break;

		case ESpaceTraversalSpeedTier::Walk:
			Spec.NominalDurationSec = 0.50f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleWalkR : kGaspRelaxedMantleWalkL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleWalkR : kGaspNeutralMantleWalkL;
			}
			break;

		case ESpaceTraversalSpeedTier::Run:
			Spec.NominalDurationSec = 0.44f;
			if (bRelaxed)
			{
				Spec.AssetPath = bRightFoot ? kGaspRelaxedMantleRunR : kGaspRelaxedMantleRunL;
			}
			else
			{
				Spec.AssetPath = bRightFoot ? kGaspNeutralMantleRunR : kGaspNeutralMantleRunL;
			}
			break;
		}
		break;
	}

	case ESpaceTraversalAction::None:
	default:
		Spec.bValid = false;
		break;
	}

	return Spec;
}

FString FSpaceTraversalClipCatalog::SelectClipPath(
	ESpaceTraversalAction Action,
	float ApproachSpeedCmS,
	float ObstacleHeightCm,
	ESpaceTraversalStyle Style,
	ESpaceTraversalFoot LeadFoot,
	bool bUseV2Variant)
{
	return SelectClip(Action, ApproachSpeedCmS, ObstacleHeightCm, Style, LeadFoot, bUseV2Variant).AssetPath;
}

FString FSpaceTraversalClipCatalog::SelectJumpClipPath(
	ESpaceJumpAnimPhase Phase,
	ESpaceStance Stance)
{
	switch (Stance)
	{
	case ESpaceStance::Pistol:
		switch (Phase)
		{
		case ESpaceJumpAnimPhase::Start:            return FString(kGaspPistolJumpStart);
		case ESpaceJumpAnimPhase::StartLoop:        return FString(kGaspPistolJumpStartLoop);
		case ESpaceJumpAnimPhase::Apex:             return FString(kGaspPistolJumpApex);
		case ESpaceJumpAnimPhase::FallLoop:         return FString(kGaspPistolJumpFallLoop);
		case ESpaceJumpAnimPhase::FallLand:         return FString(kGaspPistolJumpFallLand);
		case ESpaceJumpAnimPhase::RecoveryAdditive: return FString(kGaspPistolJumpRecovery);
		}
		break;

	case ESpaceStance::Rifle:
		switch (Phase)
		{
		case ESpaceJumpAnimPhase::Start:            return FString(kGaspRifleJumpStart);
		case ESpaceJumpAnimPhase::StartLoop:        return FString(kGaspRifleJumpStartLoop);
		case ESpaceJumpAnimPhase::Apex:             return FString(kGaspRifleJumpApex);
		case ESpaceJumpAnimPhase::FallLoop:         return FString(kGaspRifleJumpFallLoop);
		case ESpaceJumpAnimPhase::FallLand:         return FString(kGaspRifleJumpFallLand);
		case ESpaceJumpAnimPhase::RecoveryAdditive: return FString(kGaspRifleJumpRecovery);
		}
		break;

	case ESpaceStance::Unarmed:
	default:
		switch (Phase)
		{
		case ESpaceJumpAnimPhase::Start:            return FString(kGaspUnarmedJumpStart);
		case ESpaceJumpAnimPhase::StartLoop:        return FString(kGaspUnarmedJumpStartLoop);
		case ESpaceJumpAnimPhase::Apex:             return FString(kGaspUnarmedJumpApex);
		case ESpaceJumpAnimPhase::FallLoop:         return FString(kGaspUnarmedJumpFallLoop);
		case ESpaceJumpAnimPhase::FallLand:         return FString(kGaspUnarmedJumpFallLand);
		case ESpaceJumpAnimPhase::RecoveryAdditive: return FString(kGaspUnarmedJumpRecovery);
		}
		break;
	}
	return FString(kGaspUnarmedJumpStart);
}

void FSpaceTraversalClipCatalog::GetAllGaspTraversalAndJumpClipPaths(TArray<FString>& OutAssetPaths)
{
	OutAssetPaths.Reset();
	const int32 Count = static_cast<int32>(UE_ARRAY_COUNT(kAllGaspTraversalAndJumpClips));
	OutAssetPaths.Reserve(Count);
	for (int32 Idx = 0; Idx < Count; ++Idx)
	{
		OutAssetPaths.Add(FString(kAllGaspTraversalAndJumpClips[Idx]));
	}
}

void FSpaceTraversalClipCatalog::GetAllArmedJumpClipPaths(TArray<FString>& OutAssetPaths)
{
	OutAssetPaths.Reset();
	const int32 Count = static_cast<int32>(UE_ARRAY_COUNT(kAllArmedJumpClips));
	OutAssetPaths.Reserve(Count);
	for (int32 Idx = 0; Idx < Count; ++Idx)
	{
		OutAssetPaths.Add(FString(kAllArmedJumpClips[Idx]));
	}
}

int32 FSpaceTraversalClipCatalog::GetGaspTraversalAndJumpClipCount()
{
	return static_cast<int32>(UE_ARRAY_COUNT(kAllGaspTraversalAndJumpClips));
}

// ============================================================================
// FSpaceTraversalController
// ============================================================================

void FSpaceTraversalController::Reset()
{
	bActive = false;
	ActiveAction = ESpaceTraversalAction::None;
	Phase = ESpaceTraversalPhase::Inactive;
	ActiveProbe = FSpaceTraversalProbeResult{};
	ActiveClip = FSpaceTraversalClipSpec{};
	StartLocationCm = FVector::ZeroVector;
	StartRotationQuat = FQuat::Identity;
	TargetRotationQuat = FQuat::Identity;
	UpDir = FVector::UpVector;
	AcrossDir = FVector::ForwardVector;
	RightDir = FVector::RightVector;
	ApproachSpeedCmS = 0.0f;
	ElapsedSec = 0.0f;
	NormalizedProgress = 0.0f;
	LastSnapshot = FSpaceTraversalAnimSnapshot{};
}

bool FSpaceTraversalController::StartTraversal(const FSpaceTraversalStartParams& Params)
{
	if (!Params.Probe.bValid || Params.Probe.Action == ESpaceTraversalAction::None)
	{
		return false;
	}

	const FSpaceTraversalClipSpec SelectedClip = FSpaceTraversalClipCatalog::SelectClip(
		Params.Probe.Action,
		Params.ApproachSpeedCmS,
		Params.Probe.ObstacleHeightCm,
		Params.Style,
		Params.LeadFoot,
		Params.bUseV2Variant);

	if (!SelectedClip.bValid || SelectedClip.NominalDurationSec <= 0.0f)
	{
		return false;
	}

	bActive = true;
	ActiveAction = Params.Probe.Action;
	Phase = ESpaceTraversalPhase::ApproachToLedge;
	ActiveProbe = Params.Probe;
	ActiveClip = SelectedClip;

	UpDir = FSpaceTraversalProber::SafeUp(Params.Probe.UpVector);
	const FVector WallNormalTangent = FSpaceTraversalProber::ProjectOntoTangentPlane(Params.Probe.WallNormal, UpDir);
	AcrossDir = SafeNormalizedOrFallback(-WallNormalTangent, FVector::ForwardVector);
	RightDir = SafeNormalizedOrFallback(FVector::CrossProduct(UpDir, AcrossDir), FVector::RightVector);

	StartLocationCm = Params.StartLocationCm;
	StartRotationQuat = Params.StartRotation.Quaternion();
	TargetRotationQuat = MakePlanetAlignedQuat(AcrossDir, UpDir);
	ApproachSpeedCmS = FMath::Max(0.0f, Params.ApproachSpeedCmS);

	ElapsedSec = 0.0f;
	NormalizedProgress = 0.0f;

	FVector PrimaryHandCm = FVector::ZeroVector;
	FVector LeftHandCm = FVector::ZeroVector;
	FVector RightHandCm = FVector::ZeroVector;
	ComputeHandPlantTargets(PrimaryHandCm, LeftHandCm, RightHandCm);

	LastSnapshot = FSpaceTraversalAnimSnapshot{};
	LastSnapshot.bActive = true;
	LastSnapshot.bCompleted = false;
	LastSnapshot.Action = ActiveAction;
	LastSnapshot.Phase = Phase;
	LastSnapshot.ActiveClipPath = ActiveClip.AssetPath;
	LastSnapshot.ClipPlayTimeSec = 0.0f;
	LastSnapshot.NormalizedProgress = 0.0f;
	LastSnapshot.WarpAlpha = EvaluateWarpAlpha(0.0f);
	LastSnapshot.WarpedActorLocationCm = StartLocationCm;
	LastSnapshot.WarpedActorRotation = Params.StartRotation;
	LastSnapshot.HandPlantWorldTargetCm = PrimaryHandCm;
	LastSnapshot.LeftHandPlantWorldCm = LeftHandCm;
	LastSnapshot.RightHandPlantWorldCm = RightHandCm;
	LastSnapshot.HandPlantIKAlpha = EvaluateHandPlantIKAlpha(0.0f);
	LastSnapshot.ExitSpeedCmS = ComputeExitSpeedCmS();
	LastSnapshot.ObstacleHeightCm = ActiveProbe.ObstacleHeightCm;

	return true;
}

FSpaceTraversalAnimSnapshot FSpaceTraversalController::Tick(float DeltaSeconds)
{
	if (!bActive)
	{
		// Cleanly return Inactive locomotion snapshot once traversal has completed or never started.
		FSpaceTraversalAnimSnapshot IdleSnap;
		IdleSnap.bActive = false;
		IdleSnap.bCompleted = false;
		IdleSnap.Action = ESpaceTraversalAction::None;
		IdleSnap.Phase = ESpaceTraversalPhase::Inactive;
		IdleSnap.WarpedActorLocationCm = LastSnapshot.WarpedActorLocationCm;
		IdleSnap.WarpedActorRotation = LastSnapshot.WarpedActorRotation;
		LastSnapshot = IdleSnap;
		return IdleSnap;
	}

	const float ClampedDt = FMath::Max(0.0f, DeltaSeconds);
	const float EffectivePlayRate = FMath::Max(0.25f, ActiveClip.PlayRate);
	const float EffectiveDuration = FMath::Max(0.10f, ActiveClip.NominalDurationSec);

	ElapsedSec += ClampedDt * EffectivePlayRate;
	NormalizedProgress = FMath::Clamp(ElapsedSec / EffectiveDuration, 0.0f, 1.0f);

	const bool bFinishedNow = (NormalizedProgress >= 1.0f - 1.0e-4f);
	if (bFinishedNow)
	{
		NormalizedProgress = 1.0f;
	}

	Phase = bFinishedNow ? ESpaceTraversalPhase::Completed : EvaluatePhase(NormalizedProgress);

	FVector PrimaryHandCm = FVector::ZeroVector;
	FVector LeftHandCm = FVector::ZeroVector;
	FVector RightHandCm = FVector::ZeroVector;
	ComputeHandPlantTargets(PrimaryHandCm, LeftHandCm, RightHandCm);

	FSpaceTraversalAnimSnapshot Snap;
	Snap.bActive = !bFinishedNow;
	Snap.bCompleted = bFinishedNow;
	Snap.Action = ActiveAction;
	Snap.Phase = Phase;
	Snap.ActiveClipPath = ActiveClip.AssetPath;
	Snap.ClipPlayTimeSec = FMath::Min(ElapsedSec, EffectiveDuration);
	Snap.NormalizedProgress = NormalizedProgress;
	Snap.WarpAlpha = bFinishedNow ? 0.0f : EvaluateWarpAlpha(NormalizedProgress);
	Snap.WarpedActorLocationCm = bFinishedNow ? ActiveProbe.LandingPoint : EvaluateWarpedLocation(NormalizedProgress);
	Snap.WarpedActorRotation = EvaluateWarpedRotation(NormalizedProgress);
	Snap.HandPlantWorldTargetCm = PrimaryHandCm;
	Snap.LeftHandPlantWorldCm = LeftHandCm;
	Snap.RightHandPlantWorldCm = RightHandCm;
	Snap.HandPlantIKAlpha = bFinishedNow ? 0.0f : EvaluateHandPlantIKAlpha(NormalizedProgress);
	Snap.ExitSpeedCmS = ComputeExitSpeedCmS();
	Snap.ObstacleHeightCm = ActiveProbe.ObstacleHeightCm;

	LastSnapshot = Snap;

	if (bFinishedNow)
	{
		bActive = false;
		ActiveAction = ESpaceTraversalAction::None;
	}

	return Snap;
}

FVector FSpaceTraversalController::EvaluateWarpedLocation(float Alpha01) const
{
	using namespace SpaceTraversalConstants;

	const float T = FMath::Clamp(Alpha01, 0.0f, 1.0f);
	const float ApexT = FMath::Clamp(ActiveClip.ApexNormalizedTime, 0.20f, 0.45f);
	const float ClearT = FMath::Clamp(ActiveClip.ClearNormalizedTime, ApexT + 0.20f, 0.85f);

	const FVector FrontDelta = ActiveProbe.FrontLedgePoint - StartLocationCm;
	const FVector BackRef = ActiveProbe.bHasBackEdge ? ActiveProbe.BackLedgePoint : ActiveProbe.LandingPoint;
	const FVector BackDelta = BackRef - StartLocationCm;
	const FVector EndDelta = ActiveProbe.LandingPoint - StartLocationCm;

	const FVector FrontHorz = FSpaceTraversalProber::ProjectOntoTangentPlane(FrontDelta, UpDir);
	const FVector BackHorz = FSpaceTraversalProber::ProjectOntoTangentPlane(BackDelta, UpDir);
	const FVector EndHorz = FSpaceTraversalProber::ProjectOntoTangentPlane(EndDelta, UpDir);

	const double ObsTopH = FVector::DotProduct(FrontDelta, UpDir);
	const double EndH = FVector::DotProduct(EndDelta, UpDir);

	FVector HorzOffset = FVector::ZeroVector;
	double HeightOffset = 0.0;

	if (ActiveAction == ESpaceTraversalAction::HurdleLow ||
		ActiveAction == ESpaceTraversalAction::VaultCover)
	{
		const double ApexClearance = static_cast<double>(
			(ActiveAction == ESpaceTraversalAction::HurdleLow) ? HurdleApexClearanceCm : VaultApexClearanceCm);
		const double ApexH = ObsTopH + ApexClearance;

		if (T <= ApexT)
		{
			const float U = T / ApexT;
			const float SmoothU = SmoothStep01(U);
			HorzOffset = FrontHorz * static_cast<double>(SmoothU);
			HeightOffset = ApexH * FMath::Sin(static_cast<double>(U) * (UE_PI * 0.5));
		}
		else if (T <= ClearT)
		{
			const float U = (T - ApexT) / (ClearT - ApexT);
			HorzOffset = FMath::Lerp(FrontHorz, BackHorz, static_cast<double>(U));
			// Gentle parabolic crown guarantees feet/capsule remain strictly above ObsTopH + ApexClearance across entire obstacle span!
			const double CrownCm = 4.0 * FMath::Sin(static_cast<double>(U) * UE_PI);
			HeightOffset = ApexH + CrownCm;
		}
		else
		{
			const float U = (T - ClearT) / FMath::Max(1.0e-4f, 1.0f - ClearT);
			const float SmoothU = SmoothStep01(U);
			HorzOffset = FMath::Lerp(BackHorz, EndHorz, static_cast<double>(SmoothU));
			HeightOffset = FMath::Lerp(ApexH, EndH, static_cast<double>(SmoothU));
		}
	}
	else
	{
		// MantleMedium & StepUpLow: climb vertically in front of the face first, crest strictly above ObsTopH, then glide onto LandingPoint.
		const double ApexClearance = static_cast<double>(
			(ActiveAction == ESpaceTraversalAction::MantleMedium) ? MantleApexClearanceCm : StepUpApexClearanceCm);
		const double StandOff = FMath::Min(static_cast<double>(ApproachStandOffCm), FrontHorz.Size() * 0.5);
		const FVector PreLipHorz = FrontHorz - AcrossDir * StandOff;
		const double CrestH = FMath::Max(ObsTopH, EndH) + ApexClearance;

		if (T <= ApexT)
		{
			const float U = T / ApexT;
			const float SmoothU = SmoothStep01(U);
			HorzOffset = PreLipHorz * static_cast<double>(SmoothU);
			HeightOffset = CrestH * static_cast<double>(SmoothU);
		}
		else if (T <= ClearT)
		{
			const float U = (T - ApexT) / (ClearT - ApexT);
			const float SmoothU = SmoothStep01(U);
			HorzOffset = FMath::Lerp(PreLipHorz, EndHorz, static_cast<double>(SmoothU));
			// Stay above ObsTopH while crossing the front lip, easing down cleanly to EndH by ClearT.
			const double DescendAlpha = static_cast<double>(U * U);
			HeightOffset = FMath::Lerp(CrestH, EndH, DescendAlpha);
		}
		else
		{
			HorzOffset = EndHorz;
			HeightOffset = EndH;
		}
	}

	return StartLocationCm + HorzOffset + UpDir * HeightOffset;
}

FRotator FSpaceTraversalController::EvaluateWarpedRotation(float Alpha01) const
{
	const float RotAlpha = SmoothStep01(FMath::Clamp(Alpha01 / 0.40f, 0.0f, 1.0f));
	return FQuat::Slerp(StartRotationQuat, TargetRotationQuat, static_cast<double>(RotAlpha)).GetNormalized().Rotator();
}

float FSpaceTraversalController::EvaluateHandPlantIKAlpha(float Alpha01) const
{
	if (ActiveClip.PeakHandPlantIKWeight <= 0.0f)
	{
		return 0.0f;
	}

	const float ContactStart = 0.14f;
	const float ContactPeakStart = FMath::Max(ContactStart + 0.06f, ActiveClip.ApexNormalizedTime - 0.08f);
	const float ContactPeakEnd = FMath::Min(0.66f, ActiveClip.ApexNormalizedTime + 0.18f);
	const float ContactEnd = FMath::Min(0.80f, ContactPeakEnd + 0.14f);

	float Weight01 = 0.0f;
	if (Alpha01 <= ContactStart || Alpha01 >= ContactEnd)
	{
		Weight01 = 0.0f;
	}
	else if (Alpha01 < ContactPeakStart)
	{
		Weight01 = SmoothStep01((Alpha01 - ContactStart) / FMath::Max(1.0e-4f, ContactPeakStart - ContactStart));
	}
	else if (Alpha01 <= ContactPeakEnd)
	{
		Weight01 = 1.0f;
	}
	else
	{
		Weight01 = 1.0f - SmoothStep01((Alpha01 - ContactPeakEnd) / FMath::Max(1.0e-4f, ContactEnd - ContactPeakEnd));
	}

	return Weight01 * ActiveClip.PeakHandPlantIKWeight;
}

float FSpaceTraversalController::EvaluateWarpAlpha(float Alpha01) const
{
	const float T = FMath::Clamp(Alpha01, 0.0f, 1.0f);
	if (T <= 0.08f)
	{
		return SmoothStep01(T / 0.08f);
	}
	if (T >= 0.88f)
	{
		return 1.0f - SmoothStep01((T - 0.88f) / 0.12f);
	}
	return 1.0f;
}

ESpaceTraversalPhase FSpaceTraversalController::EvaluatePhase(float Alpha01) const
{
	if (Alpha01 >= 1.0f)
	{
		return ESpaceTraversalPhase::Completed;
	}
	if (Alpha01 < ActiveClip.ApexNormalizedTime)
	{
		return ESpaceTraversalPhase::ApproachToLedge;
	}
	if (Alpha01 < ActiveClip.ClearNormalizedTime)
	{
		return ESpaceTraversalPhase::ClearObstacle;
	}
	return ESpaceTraversalPhase::Landing;
}

float FSpaceTraversalController::ComputeExitSpeedCmS() const
{
	switch (ActiveAction)
	{
	case ESpaceTraversalAction::HurdleLow:
		// Clear over without stopping: preserve ~85% of approach speed with brisk floor of 220 cm/s.
		return FMath::Max(ApproachSpeedCmS * 0.85f, 220.0f);
	case ESpaceTraversalAction::VaultCover:
		return FMath::Max(ApproachSpeedCmS * 0.72f, 165.0f);
	case ESpaceTraversalAction::StepUpLow:
		return FMath::Max(ApproachSpeedCmS * 0.85f, 135.0f);
	case ESpaceTraversalAction::MantleMedium:
		return FMath::Clamp(ApproachSpeedCmS * 0.45f, 90.0f, 185.0f);
	case ESpaceTraversalAction::None:
	default:
		return 0.0f;
	}
}

void FSpaceTraversalController::ComputeHandPlantTargets(
	FVector& OutPrimaryCm,
	FVector& OutLeftCm,
	FVector& OutRightCm) const
{
	const FVector BaseLedge = ActiveProbe.FrontLedgePoint + UpDir * static_cast<double>(SpaceTraversalConstants::HandPlantVerticalOffsetCm);
	const double HalfSpan = static_cast<double>(SpaceTraversalConstants::HandPlantHalfSpanCm);

	OutPrimaryCm = BaseLedge;
	OutLeftCm = BaseLedge - RightDir * HalfSpan;
	OutRightCm = BaseLedge + RightDir * HalfSpan;
}
