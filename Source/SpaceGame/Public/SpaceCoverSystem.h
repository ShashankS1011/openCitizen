#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Templates/Function.h"
#include "SpaceCoverSystem.generated.h"

enum class ESpaceStance : uint8;
class FSpaceSmartObjectRegistry;

/**
 * Canonical ergonomic and tactical cover metrics aligned 100% with:
 *   - Content/Animation/SmartObjects/ergonomic_standards.json (1.78 m UE 5.8 MetaHuman)
 *   - Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json (cover standoff, peek & crouch contracts)
 *
 * Coordinate convention:
 *   - UE world centimetres (100.0 cm/m), +Z / PlanetUpWorld tangent-plane local gravity.
 *   - WallNormal is a unit horizontal vector pointing FROM the sheltered NPC side THROUGH the
 *     cover obstacle TOWARD the threat side (matching cover_facing_local / FacingWorld).
 *   - EdgeRightDir = Cross(Up, WallNormal) in UE left-handed coordinates (+X Fwd, +Y Right, +Z Up).
 */
namespace SpaceCoverConstants
{
	// --- Ergonomic Cover Height Bands (cm) ---
	inline constexpr float LowCoverMinHeightCm = 85.0f;       // 0.85 m minimum valid low cover
	inline constexpr float LowCoverMaxHeightCm = 135.0f;      // 1.35 m maximum canonical low cover
	inline constexpr float StandardLowCoverMinCm = 95.0f;     // 0.95 m standardized barricade/bench lower bound
	inline constexpr float StandardLowCoverMaxCm = 115.0f;    // 1.15 m standardized barricade/bench upper bound
	inline constexpr float HighCoverMinHeightCm = 155.0f;     // 1.55 m minimum valid high standing cover
	inline constexpr float StandardHighCoverMinCm = 165.0f;   // 1.65 m standardized bulkhead/wall cover

	// --- MetaHuman 1.78 m Ergonomic Contact & Posture Geometry (cm) ---
	inline constexpr float ReferenceCharacterHeightCm = 178.0f;  // 1.78 m baseline MetaHuman
	inline constexpr float StandingEyeHeightCm = 166.0f;         // 1.66 m standing eye Z
	inline constexpr float StandingCapsuleHalfHeightCm = 88.0f;  // 0.88 m standing / HighCover capsule half-height
	inline constexpr float LowCoverCapsuleHalfHeightCm = 62.0f;  // 0.62 m crouched LowCover capsule half-height
	inline constexpr float LowCoverPelvisDropCm = 26.0f;         // 88 - 62 cm pelvis drop in LowCover
	inline constexpr float CoverBackOffsetCm = 42.0f;            // 0.42 m canonical cover_standoff_m
	inline constexpr float LowCoverPopUpOffsetCm = 32.0f;        // 0.32 m popup_vertical_clearance_m
	inline constexpr float CornerPeekLateralOffsetCm = 42.0f;    // 0.42 m side_lean_lateral_m / corner_peek_clearance_m
	inline constexpr float CornerPeekForwardOffsetCm = 18.0f;    // 0.18 m corner_peek_forward_m
	inline constexpr float MinCoverWidthCm = 50.0f;              // 0.50 m minimum usable cover width
	inline constexpr float SlotSpacingCm = 110.0f;               // 1.10 m per-operator lateral slot spacing
	inline constexpr float CornerDetectMarginCm = 55.0f;         // 0.55 m distance from edge end for corner peek & shoulder flip

	// --- Ballistic Concealment, Flank & Anti-Clustering Thresholds ---
	inline constexpr float ConcealmentDotMin = 0.45f;            // dot(WallNormal, DirToThreat) > 0.45 for valid ballistic cover
	inline constexpr float FlankedDotThreshold = 0.15f;          // dot(WallNormal, DirToThreat) < 0.15 -> cover compromised/flanked
	inline constexpr float AntiClusterMinDistCm = 160.0f;        // 1.60 m anti-clustering radius around squadmates
	inline constexpr float FlankAngleOptimalMinDeg = 35.0f;      // 35 deg minimum flanking angle off threat forward
	inline constexpr float FlankAngleOptimalMaxDeg = 85.0f;      // 85 deg maximum flanking angle off threat forward

	// --- Optimal Weapon Engagement Ranges (cm) ---
	inline constexpr float RifleOptimalMinRangeCm = 900.0f;      // 9.0 m
	inline constexpr float RiflePreferredRangeCm = 1600.0f;      // 16.0 m
	inline constexpr float RifleOptimalMaxRangeCm = 2600.0f;     // 26.0 m
	inline constexpr float PistolOptimalMinRangeCm = 350.0f;     // 3.5 m
	inline constexpr float PistolPreferredRangeCm = 750.0f;      // 7.5 m
	inline constexpr float PistolOptimalMaxRangeCm = 1200.0f;    // 12.0 m
	inline constexpr float UnarmedOptimalMinRangeCm = 150.0f;    // 1.5 m
	inline constexpr float UnarmedPreferredRangeCm = 250.0f;     // 2.5 m
	inline constexpr float UnarmedOptimalMaxRangeCm = 500.0f;    // 5.0 m

	// --- Division Tactical Locomotion Speeds (cm/s) ---
	inline constexpr float CoverMoveLowSpeedCm = 90.0f;          // 0.90 m/s crouched shimmy along low cover
	inline constexpr float CoverMoveHighSpeedCm = 105.0f;        // 1.05 m/s standing shimmy along high cover
	inline constexpr float CoverApproachSpeedCm = 280.0f;        // 2.80 m/s jog into cover
	inline constexpr float CoverToCoverDashSpeedCm = 360.0f;     // 3.60 m/s Division-style hunched dash between cover
	inline constexpr float VaultOverSpeedCm = 260.0f;            // 2.60 m/s low-cover vault speed
	inline constexpr float CoverArrivalToleranceCm = 35.0f;      // 0.35 m snap/settle threshold

	// --- World Trace Probing Heights & Tolerances (cm) ---
	inline constexpr float ProbeWaistHeightCm = 85.0f;           // Low-cover confirmation ray height
	inline constexpr float ProbeLowTopHeightCm = 140.0f;         // Above low cover lip, below high cover
	inline constexpr float ProbeHighHeadHeightCm = 165.0f;       // Full standing high-cover confirmation ray height
	inline constexpr float ProbeCornerStepLateralCm = 52.0f;     // Lateral step when scanning edge endpoints & corners
	inline constexpr float MaxVerticalWallNormalZ = 0.35f;       // Reject floor/ceiling slopes from vertical cover walls
}

/**
 * Physical cover height class governing posture and valid peek trajectories.
 */
UENUM(BlueprintType)
enum class ESpaceCoverHeight : uint8
{
	None = 0,
	Low,   // 0.85..1.35 m: crouch behind & peek over top or around ends
	High,  // >= 1.55 m: stand flush & lean around left/right corner
};

/**
 * Tom Clancy's The Division style tactical cover state machine states.
 */
UENUM(BlueprintType)
enum class ESpaceCoverState : uint8
{
	Exposed = 0,
	ApproachingCover,
	CoverIdle,
	CoverMoveAlongEdge,
	CoverPeekOverTop,
	CoverPeekLeftCorner,
	CoverPeekRightCorner,
	CoverBlindFire,
	CoverReloading,
	CoverToCoverDash,
	VaultingOverLowCover,
};

/**
 * Shoulder/body orientation while pressed flush against a cover surface.
 * Automatically flips near left/right cover corners so the weapon clears the corner cleanly.
 */
UENUM(BlueprintType)
enum class ESpaceCoverFacing : uint8
{
	LeftShoulder = 0,
	RightShoulder,
};

/**
 * Continuous physical cover segment (barricade, booth divider, crate bank, console, wall, or ship bulkhead).
 * Canonicalized so StartWorldCm is always the Left end (-EdgeRightDir) and EndWorldCm is the Right end (+EdgeRightDir)
 * when facing along WallNormal toward the threat side.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceCoverEdge
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 EdgeId = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector StartWorldCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector EndWorldCm = FVector::ZeroVector;

	/** Unit horizontal normal pointing FROM the sheltered NPC side THROUGH the cover toward the threat. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector WallNormal = FVector::ForwardVector;

	/** Local planet/ship up axis for curved-world and banking-ship tangent-plane projection. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector UpVector = FVector::UpVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float HeightCm = 105.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	ESpaceCoverHeight CoverHeight = ESpaceCoverHeight::Low;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bHasLeftCorner = true;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bHasRightCorner = true;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bCanVaultOver = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bDynamicProbe = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FName SourcePropId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FName SiteKey = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 BuildingId = INDEX_NONE;

	bool IsValid() const { return EdgeId != INDEX_NONE && CoverHeight != ESpaceCoverHeight::None; }
	float GetLengthCm() const { return static_cast<float>(FVector::Dist(StartWorldCm, EndWorldCm)); }
	FVector GetRightDir() const;
	FVector GetMidpointCm() const { return (StartWorldCm + EndWorldCm) * 0.5; }
	FVector GetSurfacePointAtAlpha(float Alpha01) const;
	FVector GetStandPointAtAlpha(float Alpha01, float BackOffsetCm = SpaceCoverConstants::CoverBackOffsetCm) const;
};

/**
 * Discrete claimable operator slot along a continuous FSpaceCoverEdge.
 * Enforces strict single-occupant mutex so two NPCs never stack in the same cover spot.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceCoverSlot
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 SlotId = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 EdgeId = INDEX_NONE;

	/** Normalized position [0..1] along the parent FSpaceCoverEdge (0 = Left corner, 1 = Right corner). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float EdgeAlpha01 = 0.5f;

	/** Sheltered operator stand/crouch anchor (SurfaceLocationCm - WallNormal * BackOffsetCm). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector StandLocationCm = FVector::ZeroVector;

	/** Contact point on the cover wall face directly behind the operator. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector SurfaceLocationCm = FVector::ZeroVector;

	/** Unit horizontal normal pointing through cover toward the threat side. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector WallNormal = FVector::ForwardVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector UpVector = FVector::UpVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float HeightCm = 105.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	ESpaceCoverHeight CoverHeight = ESpaceCoverHeight::Low;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bCanPeekOverTop = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bCanPeekLeftCorner = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bCanPeekRightCorner = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bCanVaultOver = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector PopUpPeekWorldCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector LeftPeekWorldCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FVector RightPeekWorldCm = FVector::ZeroVector;

	/** Active occupant ID (INDEX_NONE when unoccupied). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 OccupantId = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	int32 ClaimHandle = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	FName SourcePropId = NAME_None;

	bool IsValid() const { return SlotId != INDEX_NONE && EdgeId != INDEX_NONE; }
	bool IsClaimed() const { return OccupantId != INDEX_NONE && ClaimHandle != INDEX_NONE; }
	bool IsClaimedBy(int32 InOccupantId) const { return InOccupantId != INDEX_NONE && OccupantId == InOccupantId; }
	bool HasAnyPeek() const { return bCanPeekOverTop || bCanPeekLeftCorner || bCanPeekRightCorner; }
};

/**
 * Prop-local cover extraction descriptor for Smart-Object barricades, booths, crates, consoles, and bulkheads.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceCoverSmartPropDescriptor
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	FName PropId = NAME_None;

	/** Prop-local AABB min in metres (+Z up, floor contact at Z=0). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	FVector LocalBoundsMinM = FVector(-1.2, -0.3, 0.0);

	/** Prop-local AABB max in metres (+Z up). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	FVector LocalBoundsMaxM = FVector(1.2, 0.3, 1.10);

	/** Effective ballistic height in metres (<= 0 falls back to LocalBoundsMaxM.Z - LocalBoundsMinM.Z). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	float EffectiveHeightM = 1.10f;

	/** Primary local WallNormal (points from cover anchor through prop toward threat). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	FVector LocalWallNormal = FVector(0.0, 1.0, 0.0);

	/** When true, extracts opposing cover edges on both faces (ideal for freestanding barricades/crates). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	bool bDoubleSided = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	bool bHasLeftCorner = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	bool bHasRightCorner = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceCover")
	bool bCanVaultOver = true;

	/** Canonical Tier-3 deployable cover barricade (mkh_deployable_cover_barricade, 1.10 m low cover). */
	static FSpaceCoverSmartPropDescriptor MakeDeployableBarricadeDescriptor();

	/** Canonical padded diner booth divider (mkf_padded_booth_table_4m, 1.15 m low cover). */
	static FSpaceCoverSmartPropDescriptor MakeBoothDividerDescriptor();

	/** Canonical tactical command console (mk_int_tactical_console, 1.05 m low cover). */
	static FSpaceCoverSmartPropDescriptor MakeTacticalConsoleDescriptor();

	/** Canonical V7 armored ship blast bulkhead (aw_int_armored_blast_bulkhead_4m, 3.30 m high cover). */
	static FSpaceCoverSmartPropDescriptor MakeShipBulkheadDescriptor();
};

/**
 * Transparent tactical score breakdown for a candidate cover slot.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceCoverScoreBreakdown
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float TotalScore = -1.0e6f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float ConcealmentDot = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float ConcealmentScore = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float RangeScore = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float FlankBonusScore = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float DistancePenalty = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float ClusteringPenalty = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float DashPathScore = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	float HeightPreferenceBonus = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bValidBallisticCover = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bFlanked = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover")
	bool bHasDashLine = true;
};

/**
 * Clean animation bridge snapshot emitted every tick by FSpaceDivisionCoverController::Tick().
 * Ready for direct consumption by USpaceAnimInstance without coupling SpaceAnimInstance.h to AI internals.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceCoverAnimSnapshot
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	ESpaceCoverState CoverState = ESpaceCoverState::Exposed;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	ESpaceCoverHeight CoverHeight = ESpaceCoverHeight::None;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	ESpaceCoverFacing FacingShoulder = ESpaceCoverFacing::RightShoulder;

	/** Unit horizontal wall normal pointing from sheltered NPC side through cover toward threat. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	FVector WallNormalWorld = FVector::ZeroVector;

	/** Target world location (cm) for root motion / locomotion steering along cover or during dashes. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	FVector DesiredActorLocationCm = FVector::ZeroVector;

	/** Resolved world-space peek eye/muzzle location (cm) for AimOffset & weapon ray origin. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	FVector PeekTargetWorldCm = FVector::ZeroVector;

	/** Smooth [0..1] peek lean/pop-up blend weight. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float PeekAlpha = 0.0f;

	/** Smooth [0..1] crouch posture weight (1.0 tucked behind low cover, 0.0 standing high cover / exposed). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float CrouchAlpha = 0.0f;

	/** Smooth [0..1] blind-fire blend weight when firing under heavy suppression without exposing head. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float BlindFireAlpha = 0.0f;

	/** Active locomotion / cover-to-cover dash speed in cm/s. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float DashSpeedCmPerSec = 0.0f;

	/** Exact ergonomic back-offset standoff from cover face in cm (42.0 cm canonical). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float BackOffsetCm = SpaceCoverConstants::CoverBackOffsetCm;

	/** Active capsule half-height in cm (62.0 cm LowCover crouch vs 88.0 cm standing/HighCover). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float CapsuleHalfHeightCm = SpaceCoverConstants::StandingCapsuleHalfHeightCm;

	/** Active pelvis vertical drop in cm (up to 26.0 cm in LowCover crouch). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	float PelvisDropCm = 0.0f;

	/** 1-to-1 compatibility code for FSpaceNpcAnimBridgeState::CoverPeekMode (0=Hidden, 1=PopUp, 2=LeanLeft, 3=LeanRight). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	uint8 LegacyBridgePeekMode = 0;

	/** True when character's back should remain flush to WallNormal (CoverIdle, CoverMoveAlongEdge, CoverReloading). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	bool bBackFlushToWall = false;

	/** True when the operator has cleared the cover lip/corner and may discharge rounds safely. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	bool bCanFireWeapon = false;

	/** True while vaulting across low cover. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceCover|Anim")
	bool bVaulting = false;
};

/**
 * Pure C++ query input for tactical cover scoring and selection.
 */
struct SPACEGAME_API FSpaceCoverQueryParams
{
	FSpaceCoverQueryParams();

	FVector SearchOriginCm = FVector::ZeroVector;
	FVector ThreatLocationCm = FVector::ZeroVector;
	/** Optional unit forward direction of the threat; when non-zero, enables flanking angle scoring. */
	FVector ThreatForwardDir = FVector::ZeroVector;
	FVector UpVector = FVector::UpVector;

	float MaxSearchRadiusCm = 2200.0f;
	float MaxDashDistanceCm = 1400.0f;
	int32 RequesterId = INDEX_NONE;
	int32 ExcludeSlotId = INDEX_NONE;
	int32 ExcludeEdgeId = INDEX_NONE;

	/** Weapon stance (defaults to ESpaceStance::Rifle in constructor). */
	ESpaceStance WeaponStance;

	bool bPreferHighCover = false;
	bool bPreferFlanking = false;
	bool bRequireDashPathClear = false;

	/** Optional extra squadmate world positions (cm) factored into anti-clustering spacing. */
	TArray<FVector> SquadmatePositionsCm;

	/** Optional predicate verifying an unbroken cover-to-cover dash path from A to B. */
	TFunction<bool(const FVector& /*FromCm*/, const FVector& /*ToCm*/)> DashPathClearPredicate;
};

/**
 * Output of a tactical cover search query.
 */
struct SPACEGAME_API FSpaceCoverQueryResult
{
	bool bFound = false;
	FSpaceCoverSlot Slot;
	FSpaceCoverEdge Edge;
	FSpaceCoverScoreBreakdown Score;
};

/**
 * Pure-C++ tactical cover store, Smart-Object extractor, occupancy mutex, and Division scoring engine.
 * Designed for zero-world-dependency unit testing AND hosted live inside USpaceCoverSubsystem.
 */
class SPACEGAME_API FSpaceCoverQuery
{
public:
	FSpaceCoverQuery() = default;

	/** Clears all edges, slots, and claims. */
	void Reset();

	// --- Pure Static Geometry, Concealment & Scoring Helpers ---

	/** Classifies physical cover height (cm): < 85 -> None, 85..154.9 -> Low, >= 155 -> High. */
	static ESpaceCoverHeight ClassifyCoverHeight(float HeightCm);

	/** Projects a vector onto the horizontal tangent plane defined by UpVector. */
	static FVector ProjectOntoTangentPlane(const FVector& Vector, const FVector& UpVector);

	/**
	 * True when dot(WallNormal, DirToThreat) > SpaceCoverConstants::ConcealmentDotMin (0.45),
	 * guaranteeing true ballistic concealment along the local tangent plane.
	 */
	static bool IsConcealedFromThreat(
		const FVector& SlotStandCm,
		const FVector& WallNormal,
		const FVector& ThreatCm,
		const FVector& UpVector,
		float& OutConcealmentDot);

	/**
	 * True when dot(WallNormal, DirToThreat) < SpaceCoverConstants::FlankedDotThreshold (0.15),
	 * indicating the threat has flanked around the cover plane.
	 */
	static bool IsFlankedByThreat(
		const FVector& SlotStandCm,
		const FVector& WallNormal,
		const FVector& ThreatCm,
		const FVector& UpVector,
		float& OutConcealmentDot);

	/** Evaluates optimal weapon engagement range score [0..1] for Rifle vs Pistol vs Unarmed. */
	static float ComputeOptimalRangeScore(float DistToThreatCm, ESpaceStance WeaponStance);

	/**
	 * Evaluates flanking angle bonus [0..1] relative to the threat's forward axis.
	 * Peaks in the tactical flanking envelope [35..85 deg] off ThreatForwardDir.
	 */
	static float ComputeFlankAngleBonus(
		const FVector& SlotStandCm,
		const FVector& ThreatCm,
		const FVector& ThreatForwardDir,
		const FVector& UpVector);

	// --- Cover Registration & Teardown ---

	/**
	 * Registers a continuous cover edge and automatically subdivides it into discrete claimable FSpaceCoverSlots.
	 * Canonicalizes Start/End order so Start is always Left (-EdgeRightDir) and End is always Right (+EdgeRightDir).
	 * Returns the assigned EdgeId (or INDEX_NONE if height/width fails ergonomic cover rules).
	 */
	int32 RegisterCoverEdge(
		const FVector& StartWorldCm,
		const FVector& EndWorldCm,
		const FVector& WallNormal,
		float HeightCm,
		bool bHasLeftCorner = true,
		bool bHasRightCorner = true,
		bool bCanVaultOver = false,
		FName SourcePropId = NAME_None,
		FName SiteKey = NAME_None,
		int32 BuildingId = INDEX_NONE,
		const FVector& UpVector = FVector::UpVector,
		bool bDynamicProbe = false);

	/**
	 * Extracts one or two (if bDoubleSided) cover edges from a Smart-Object prop descriptor
	 * (such as mkh_deployable_cover_barricade, diner booths, crates, consoles, or ship bulkheads).
	 * Returns the number of edges registered.
	 */
	int32 RegisterSmartObjectProp(
		const FSpaceCoverSmartPropDescriptor& PropDesc,
		const FTransform& InstanceWorldCm,
		FName SiteKey = NAME_None,
		int32 BuildingId = INDEX_NONE);

	/**
	 * Imports cover edges directly from a prop definition stored in FSpaceSmartObjectRegistry
	 * (combat_cover_and_weapon_stances.json 25 tactical cover props).
	 * Returns the number of edges registered.
	 */
	int32 ImportFromSmartObjectRegistry(
		const FSpaceSmartObjectRegistry& Registry,
		const FString& PropKindOrAsset,
		const FTransform& InstanceWorldCm,
		FName SiteKey = NAME_None,
		int32 BuildingId = INDEX_NONE,
		bool bModularYMirror = true);

	/** Returns true if a cover edge with nearly identical midpoint and normal already exists (probe deduplication). */
	bool HasNearbyEquivalentEdge(
		const FVector& MidpointWorldCm,
		const FVector& WallNormal,
		float ToleranceCm = 65.0f,
		float MinNormalDot = 0.85f) const;

	bool UnregisterEdge(int32 EdgeId);
	int32 UnregisterBuilding(FName SiteKey, int32 BuildingId);
	int32 UnregisterSite(FName SiteKey);

	// --- Scoring, Querying & Occupancy Claim Mutex ---

	FSpaceCoverScoreBreakdown ScoreCoverSlot(
		const FSpaceCoverSlot& Slot,
		const FSpaceCoverQueryParams& Params) const;

	FSpaceCoverQueryResult FindBestCover(const FSpaceCoverQueryParams& Params) const;

	/**
	 * Finds a distinct nearby cover slot suitable for a Division-style CoverToCoverDash
	 * (excludes CurrentSlotId and prefers a different cover edge or well-spaced position within MaxDashDistanceCm).
	 */
	bool FindAdjacentCoverForDash(
		int32 CurrentSlotId,
		const FSpaceCoverQueryParams& Params,
		FSpaceCoverQueryResult& OutTarget) const;

	/** Reserves a cover slot exclusively for OccupantId. Fails if already claimed by another occupant. */
	bool ClaimSlot(int32 SlotId, int32 OccupantId, int32& OutClaimHandle);

	/** Releases an occupancy claim held by OccupantId. */
	bool ReleaseSlot(int32 SlotId, int32 OccupantId);

	/** Releases all cover slots currently claimed by OccupantId. Returns count released. */
	int32 ReleaseAllSlotsForOccupant(int32 OccupantId);

	/** Atomically finds and claims the highest-scoring cover slot for Params.RequesterId. */
	bool ClaimBestCover(
		const FSpaceCoverQueryParams& Params,
		FSpaceCoverQueryResult& OutResult,
		int32& OutClaimHandle);

	const FSpaceCoverEdge* FindEdge(int32 EdgeId) const;
	const FSpaceCoverSlot* FindSlot(int32 SlotId) const;
	void GetSlotsForEdge(int32 EdgeId, TArray<FSpaceCoverSlot>& OutSlots) const;

	int32 EdgeCount() const { return Edges.Num(); }
	int32 SlotCount() const { return Slots.Num(); }
	int32 ClaimedSlotCount() const;

private:
	TMap<int32, FSpaceCoverEdge> Edges;
	TMap<int32, FSpaceCoverSlot> Slots;
	TMap<int32, TArray<int32>> EdgeToSlotIds;
	int32 NextEdgeId = 1;
	int32 NextSlotId = 1;
	int32 NextClaimHandle = 1;
};

/**
 * Per-tick tactical input fed into FSpaceDivisionCoverController::Tick().
 */
struct SPACEGAME_API FSpaceDivisionCoverInput
{
	FSpaceDivisionCoverInput();

	FVector ActorLocationCm = FVector::ZeroVector;
	FVector ThreatLocationCm = FVector::ZeroVector;
	FVector ThreatForwardDir = FVector::ZeroVector;
	FVector UpVector = FVector::UpVector;

	int32 OccupantId = INDEX_NONE;
	ESpaceStance WeaponStance;

	bool bHasThreat = false;
	bool bWantsToFire = false;
	bool bWantsReload = false;
	bool bIsReloading = false;
	bool bWantsVault = false;
	bool bUnderSuppression = false;
	bool bAutoSeekCover = true;
	bool bAllowCoverToCoverDash = true;
	bool bPreferHighCover = false;
	bool bPreferFlanking = false;

	/** Incoming fire suppression intensity [0..1]. >= 0.55 favors blind-fire; >= 0.85 triggers relocation dash. */
	float SuppressionLevel01 = 0.0f;

	/** Lateral shimmy input [-1..+1] along the current cover edge (-1 = Left, +1 = Right). */
	float DesiredEdgeSlideAxis = 0.0f;

	float MaxSearchRadiusCm = 2200.0f;
	float MaxDashDistanceCm = 1400.0f;
	float BurstDurationSec = 1.6f;
	float CoverCooldownSec = 1.0f;
	float ReloadDurationSec = 1.8f;

	TArray<FVector> SquadmatePositionsCm;
	TFunction<bool(const FVector& /*FromCm*/, const FVector& /*ToCm*/)> DashPathClearPredicate;
};

/**
 * Tom Clancy's The Division tactical cover state machine for a single NPC or player combatant.
 *
 * Clean state lifecycle:
 *   Exposed -> ApproachingCover -> CoverIdle
 *     -> CoverPeekOverTop / CoverPeekLeftCorner / CoverPeekRightCorner / CoverBlindFire
 *     -> CoverReloading (automatically ducks back behind cover!)
 *     -> CoverToCoverDash (when flanked or heavily suppressed!)
 *     -> VaultingOverLowCover (vault over low barricade/bench)
 */
class SPACEGAME_API FSpaceDivisionCoverController
{
public:
	FSpaceDivisionCoverController() = default;

	/** Resets state machine and releases any held cover slot in Query. */
	void Reset(FSpaceCoverQuery* OptionalQuery = nullptr, int32 OccupantId = INDEX_NONE);

	/** Assigns and locks an already-claimed slot so the controller approaches or settles into it. */
	bool AssignClaimedSlot(
		int32 SlotId,
		int32 ClaimHandle,
		const FSpaceCoverQuery& Query,
		bool bStartInCoverIdle = false);

	/**
	 * Explicitly commands a Division-style CoverToCoverDash toward a new cover slot.
	 * Claims TargetSlotId (if not already claimed by OccupantId) and releases the prior slot cleanly.
	 */
	bool CommandDashToSlot(
		int32 TargetSlotId,
		int32 OccupantId,
		const FVector& CurrentActorLocationCm,
		FSpaceCoverQuery& Query);

	/** Advances the cover state machine by DeltaSeconds and returns the latest FSpaceCoverAnimSnapshot. */
	FSpaceCoverAnimSnapshot Tick(
		float DeltaSeconds,
		const FSpaceDivisionCoverInput& Input,
		FSpaceCoverQuery& Query);

	ESpaceCoverState GetState() const { return State; }
	ESpaceCoverHeight GetCoverHeight() const { return ActiveCoverHeight; }
	ESpaceCoverFacing GetFacingShoulder() const { return FacingShoulder; }
	int32 GetActiveSlotId() const { return ActiveSlotId; }
	int32 GetActiveEdgeId() const { return ActiveEdgeId; }
	float GetCurrentEdgeAlpha01() const { return CurrentEdgeAlpha01; }
	float GetStateTimerSec() const { return StateTimerSec; }
	const FSpaceCoverAnimSnapshot& GetLastSnapshot() const { return LastSnapshot; }

private:
	void TransitionTo(ESpaceCoverState NewState);
	void UpdateShoulderFacingForEdge(
		const FSpaceCoverEdge& Edge,
		const FSpaceCoverSlot& Slot,
		const FVector& ThreatLocationCm,
		bool bHasThreat);
	ESpaceCoverState ChoosePeekState(
		const FSpaceCoverEdge& Edge,
		const FSpaceCoverSlot& Slot,
		const FVector& ThreatLocationCm) const;
	bool TryStartCoverToCoverDash(
		const FSpaceDivisionCoverInput& Input,
		FSpaceCoverQuery& Query);
	FSpaceCoverAnimSnapshot BuildSnapshot(
		float DeltaSeconds,
		const FSpaceDivisionCoverInput& Input,
		const FSpaceCoverQuery& Query);

	ESpaceCoverState State = ESpaceCoverState::Exposed;
	ESpaceCoverHeight ActiveCoverHeight = ESpaceCoverHeight::None;
	ESpaceCoverFacing FacingShoulder = ESpaceCoverFacing::RightShoulder;

	int32 ActiveSlotId = INDEX_NONE;
	int32 ActiveEdgeId = INDEX_NONE;
	int32 ActiveClaimHandle = INDEX_NONE;
	float CurrentEdgeAlpha01 = 0.5f;
	float StateTimerSec = 0.0f;
	float TimeInCurrentCoverSec = 0.0f;

	// Cover-to-cover dash & vault trajectory tracking
	FVector DashStartLocationCm = FVector::ZeroVector;
	FVector DashTargetLocationCm = FVector::ZeroVector;
	float DashProgress01 = 0.0f;
	FVector VaultStartLocationCm = FVector::ZeroVector;
	FVector VaultEndLocationCm = FVector::ZeroVector;
	FVector VaultWallNormal = FVector::ForwardVector;

	// Smoothed animation outputs
	float SmoothedPeekAlpha = 0.0f;
	float SmoothedCrouchAlpha = 0.0f;
	float SmoothedBlindFireAlpha = 0.0f;
	FVector CurrentAnchorLocationCm = FVector::ZeroVector;
	FSpaceCoverAnimSnapshot LastSnapshot;
};

/**
 * Live UWorldSubsystem hosting SpaceGame's Division-style tactical cover query store and
 * runtime trace-based world cover probing (waist + head rays) for arbitrary walls and bulkheads.
 */
UCLASS()
class SPACEGAME_API USpaceCoverSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Direct access to the underlying pure-C++ cover registry, scoring engine, and occupancy mutex. */
	FSpaceCoverQuery& GetCoverQuery() { return CoverQuery; }
	const FSpaceCoverQuery& GetCoverQuery() const { return CoverQuery; }

	/**
	 * Performs radial waist (85 cm) + low-top (140 cm) + high-head (165 cm) line-trace sweeps around
	 * OriginWorldCm to dynamically extract cover edges from arbitrary walls, bulkheads, and world props.
	 * Automatically deduplicates against existing cover edges. Returns newly registered edge count.
	 */
	int32 ProbeWorldCoverAround(
		const FVector& OriginWorldCm,
		float ProbeRadiusCm = 1200.0f,
		int32 RadialRayCount = 16,
		const FVector& UpVector = FVector::UpVector,
		const AActor* IgnoreActor = nullptr);

	/**
	 * Verifies via world collision trace that a hunched cover-to-cover dash path between FromCm and ToCm
	 * is unobstructed by solid geometry.
	 */
	bool IsDashPathClearInWorld(
		const FVector& FromCm,
		const FVector& ToCm,
		const FVector& UpVector = FVector::UpVector,
		const AActor* IgnoreActor = nullptr) const;

	/** Convenience helper building a FSpaceCoverQueryParams bound to this subsystem's world dash trace. */
	FSpaceCoverQueryParams MakeWorldQueryParams(
		const FVector& SearchOriginCm,
		const FVector& ThreatLocationCm,
		int32 RequesterId,
		ESpaceStance WeaponStance,
		const FVector& UpVector = FVector::UpVector,
		const AActor* IgnoreActor = nullptr) const;

private:
	FSpaceCoverQuery CoverQuery;
};
