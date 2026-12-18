#pragma once

#include "CoreMinimal.h"
#include "Templates/Function.h"
#include "SpaceTraversalSystem.generated.h"

class AActor;
class UWorld;
enum class ESpaceStance : uint8;

/**
 * Canonical ergonomic and traversal geometry metrics aligned 100% with:
 *   - Content/Animation/SmartObjects/ergonomic_standards.json (1.78 m UE 5.8 MetaHuman)
 *   - Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json (low-cover barricades)
 *   - Content/Animation/MetaHuman/Retargeted/Locomotion/Jog/ (44 retargeted Epic GASP traversal & jump clips)
 *
 * Coordinate convention:
 *   - UE world centimetres (100.0 cm/m), planet-up-aware local tangent frame defined by UpVector.
 *   - WallNormal is a unit horizontal vector tangent to UpVector pointing OUTWARD from the obstacle's
 *     front face back toward the approaching character (matching FHitResult::ImpactNormal).
 *   - AcrossDir = -WallNormal points horizontally INTO and ACROSS the obstacle along the traversal path.
 */
namespace SpaceTraversalConstants
{
	// --- MetaHuman 1.78 m Ergonomic Baseline (cm) ---
	inline constexpr float ReferenceCharacterHeightCm = 178.0f;  // 1.78 m baseline MetaHuman
	inline constexpr float StandingEyeHeightCm = 166.0f;         // 1.66 m standing eye Z
	inline constexpr float StandingCapsuleHalfHeightCm = 88.0f;  // 0.88 m standing capsule half-height
	inline constexpr float StandingCapsuleRadiusCm = 34.0f;      // 0.34 m MetaHuman capsule radius

	// --- Canonical Obstacle Height & Depth Bands (cm) ---
	inline constexpr float StepUpMinHeightCm = 30.0f;            // 0.30 m minimum low step-up
	inline constexpr float StepUpMaxHeightCm = 55.0f;            // 0.55 m maximum low step-up
	inline constexpr float HurdleMinHeightCm = 50.0f;            // 0.50 m minimum hurdle height
	inline constexpr float HurdleMaxHeightCm = 95.0f;            // 0.95 m maximum hurdle height
	inline constexpr float HurdleMaxDepthCm = 85.0f;             // 0.85 m maximum hurdle obstacle thickness
	inline constexpr float VaultMinHeightCm = 85.0f;             // 0.85 m minimum vault height (low cover floor)
	inline constexpr float VaultMaxHeightCm = 130.0f;            // 1.30 m maximum vault height
	inline constexpr float VaultMaxDepthCm = 115.0f;             // 1.15 m maximum vault obstacle thickness
	inline constexpr float BarricadeCanonicalHeightCm = 105.0f;  // 1.05 m canonical deployable barricade (mkh_deployable_cover_barricade)
	inline constexpr float MantleMinHeightCm = 125.0f;           // 1.25 m minimum medium mantle ledge height
	inline constexpr float MantleMaxHeightCm = 215.0f;           // 2.15 m maximum medium mantle ledge height
	inline constexpr float MantleMinLedgeDepthCm = 45.0f;        // 0.45 m minimum walkable ledge depth to climb onto

	// --- Approach Speed Tier Thresholds (cm/s) ---
	inline constexpr float WalkSpeedThresholdCmS = 80.0f;        // < 80 cm/s -> Stand; 80..239.9 -> Walk (135-185 cm/s)
	inline constexpr float RunSpeedThresholdCmS = 240.0f;        // >= 240 cm/s -> Run (Jog 360 / Vault 260 cm/s)
	inline constexpr float HurdleTallVariantHeightCm = 75.0f;    // >= 75 cm prefers GASP V2 hurdle clip

	// --- Multi-Ray Probing Geometry (cm) ---
	inline constexpr float DefaultMaxProbeDistanceCm = 160.0f;   // Forward reach for obstacle detection
	inline constexpr float LowStepProbeHeightCm = 36.0f;         // Low ray catching 0.30..0.55 m curbs/steps
	inline constexpr float TorsoProbeHeightCm = 72.0f;           // Primary torso/waist ray catching hurdles & barricades
	inline constexpr float HighLedgeProbeHeightCm = 140.0f;      // High chest ray catching elevated mantle ledges
	inline constexpr float TopRayStartAboveMaxCm = 45.0f;        // Start height margin above MantleMaxHeightCm
	inline constexpr float TopSurfaceInsetCm = 12.0f;            // Horizontal inset past front face for top ray
	inline constexpr float DepthScanStepCm = 15.0f;              // Incremental horizontal stride across obstacle top
	inline constexpr float DepthScanMaxCm = 160.0f;              // Maximum horizontal depth scan across top surface
	inline constexpr float TopContinuityToleranceCm = 22.0f;     // Vertical tolerance when tracking flat obstacle top
	inline constexpr float LandingForwardOffsetCm = 55.0f;       // Far-side landing offset past BackLedgePoint
	inline constexpr float MantleLandingInsetCm = 45.0f;         // Top-surface landing inset past FrontLedgePoint
	inline constexpr float MaxLandingDropCm = 160.0f;            // Reject lethal drops beyond 1.60 m below start feet
	inline constexpr float VaultClearanceHeadroomCm = 115.0f;    // Minimum headroom above top lip for tucked vault/hurdle
	inline constexpr float StandingHeadroomCm = 178.0f;          // Full standing MetaHuman headroom for mantle/landing
	inline constexpr float MaxWallNormalUpDot = 0.45f;           // Reject floors/ceilings from vertical obstacle hits

	// --- Warp Trajectory Clearance & Contact Tuning (cm / normalized) ---
	inline constexpr float HurdleApexClearanceCm = 24.0f;        // Minimum feet clearance above obstacle top during hurdle
	inline constexpr float VaultApexClearanceCm = 14.0f;         // Minimum feet clearance above barricade top during vault
	inline constexpr float MantleApexClearanceCm = 8.0f;         // Minimum feet clearance over front lip during mantle crest
	inline constexpr float StepUpApexClearanceCm = 6.0f;         // Minimum feet clearance over low step edge
	inline constexpr float HandPlantVerticalOffsetCm = 1.5f;     // Slight palm offset above FrontLedgePoint surface
	inline constexpr float HandPlantHalfSpanCm = 18.0f;          // Left/right hand lateral spread for two-hand mantle
	inline constexpr float ApproachStandOffCm = 22.0f;           // Horizontal standoff before rising up a vertical ledge

	// --- Verified On-Disk GASP Catalog Counts ---
	inline constexpr int32 ExpectedGaspTraversalAndJumpClipCount = 44; // 38 Traversal + 6 Unarmed Jump in Locomotion/Jog/
	inline constexpr int32 ExpectedArmedJumpClipCount = 12;            // 6 Pistol + 6 Rifle Jump in Combat/Rifle/
}

/**
 * Classified traversal action produced by geometric obstacle probing.
 */
UENUM(BlueprintType)
enum class ESpaceTraversalAction : uint8
{
	None = 0,
	StepUpLow,     // 0.30-0.55 m low curb / step platform
	HurdleLow,     // 0.50-0.95 m, depth <= 0.85 m, clear over without stopping
	VaultCover,    // 0.85-1.30 m, depth <= 1.15 m (mkh_deployable_cover_barricade & low cover)
	MantleMedium,  // 1.25-2.15 m climb up onto ledge / platform
};

/**
 * Approach speed tier mapping directly to Epic GASP traversal clip variants (stand / walk / run).
 */
UENUM(BlueprintType)
enum class ESpaceTraversalSpeedTier : uint8
{
	Stand = 0,
	Walk,
	Run,
};

/**
 * GASP body style variant available on disk (Neutral tactical vs Relaxed civilian).
 */
UENUM(BlueprintType)
enum class ESpaceTraversalStyle : uint8
{
	Neutral = 0,
	Relaxed,
};

/**
 * Lead takeoff foot selecting between GASP Lfoot and Rfoot traversal clips.
 */
UENUM(BlueprintType)
enum class ESpaceTraversalFoot : uint8
{
	Left = 0,
	Right,
};

/**
 * Lifecycle phase of an active warp-driven traversal maneuver.
 */
UENUM(BlueprintType)
enum class ESpaceTraversalPhase : uint8
{
	Inactive = 0,
	ApproachToLedge,
	ClearObstacle,
	Landing,
	Completed,
};

/**
 * Airborne Jump / Fall / Land sub-phase matching the verified GASP Jump clip set.
 */
UENUM(BlueprintType)
enum class ESpaceJumpAnimPhase : uint8
{
	Start = 0,
	StartLoop,
	Apex,
	FallLoop,
	FallLand,
	RecoveryAdditive,
};

/**
 * Minimal world-agnostic raycast hit result used by FSpaceTraversalProber so multi-ray
 * obstacle probing runs identically in live UWorld AND pure zero-world unit tests.
 */
struct SPACEGAME_API FSpaceTraversalRayHit
{
	bool bBlockingHit = false;
	FVector ImpactPoint = FVector::ZeroVector;
	FVector ImpactNormal = FVector::UpVector;
	float DistanceCm = 0.0f;
};

/** Injectable line-trace functor for pure deterministic geometric probing. */
using FSpaceTraversalRayQueryFn = TFunction<bool(const FVector& /*StartCm*/, const FVector& /*EndCm*/, FSpaceTraversalRayHit& /*OutHit*/)>;

/**
 * Input parameters for planet-up-aware multi-ray traversal obstacle probing.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceTraversalProbeParams
{
	GENERATED_BODY()

	/** Character feet world location (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	FVector ActorFeetLocationCm = FVector::ZeroVector;

	/** Intended horizontal movement / facing direction (projected onto tangent plane of UpVector). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	FVector ForwardDir = FVector::ForwardVector;

	/** Local planet/ship up axis for curved-planet and banking-ship tangent-plane projection. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	FVector UpVector = FVector::UpVector;

	/** Current character horizontal speed (cm/s) used for speed-aware probe reach & hurdle/vault preference. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	float ApproachSpeedCmS = 0.0f;

	/** Maximum forward probe distance from ActorFeetLocationCm (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	float MaxProbeDistanceCm = SpaceTraversalConstants::DefaultMaxProbeDistanceCm;

	/** Optional extra horizontal clearance radius (cm) checked around the landing zone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceTraversal")
	float CapsuleRadiusCm = SpaceTraversalConstants::StandingCapsuleRadiusCm;
};

/**
 * Multi-ray geometric obstacle probe output in planet-up-aware 3D space.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceTraversalProbeResult
{
	GENERATED_BODY()

	/** True when a valid, unobstructed traversal action was classified. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bValid = false;

	/** Classified traversal action (None when blocked or outside ergonomic bounds). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	ESpaceTraversalAction Action = ESpaceTraversalAction::None;

	/** Measured obstacle vertical height above ActorFeetLocationCm along UpVector (cm). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	float ObstacleHeightCm = 0.0f;

	/** Measured obstacle horizontal thickness along AcrossDir (-WallNormal) in cm. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	float ObstacleDepthCm = 0.0f;

	/** Horizontal distance from ActorFeetLocationCm to the obstacle front face (cm). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	float ApproachDistanceCm = 0.0f;

	/** Vertical drop (positive = landing lower than start feet) along UpVector (cm). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	float DropHeightCm = 0.0f;

	/** Top front lip of the obstacle (world cm) — primary hand-plant and warp apex reference. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	FVector FrontLedgePoint = FVector::ZeroVector;

	/** Top back lip of the obstacle (world cm) when a far drop-off edge was found. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	FVector BackLedgePoint = FVector::ZeroVector;

	/** Resolved feet landing point (world cm): far-side floor for Hurdle/Vault, top ledge for Mantle/StepUp. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	FVector LandingPoint = FVector::ZeroVector;

	/** Unit horizontal normal pointing outward from obstacle front face back toward the actor. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	FVector WallNormal = FVector::ForwardVector;

	/** Local planet/ship up axis preserved from probe input. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	FVector UpVector = FVector::UpVector;

	/** True when the obstacle has a detected front vertical wall hit. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bHasFrontWall = false;

	/** True when the top surface downward ray located a solid ledge top. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bHasTopSurface = false;

	/** True when the obstacle top ended within DepthScanMaxCm (freestanding wall / barricade). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bHasBackEdge = false;

	/** True when sufficient vertical headroom exists above the obstacle lip/landing. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bHasHeadroom = false;

	/** True when the far-side floor (Vault/Hurdle) or ledge top (Mantle/StepUp) is clear and safe to land on. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal")
	bool bClearLandingSpace = false;
};

/**
 * Verified on-disk Epic GASP MetaHuman traversal clip entry and warp timing metadata.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceTraversalClipSpec
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	bool bValid = false;

	/** Verified UE asset path under /Game/Animation/MetaHuman/Retargeted/... */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	FString AssetPath;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	ESpaceTraversalAction Action = ESpaceTraversalAction::None;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	ESpaceTraversalSpeedTier SpeedTier = ESpaceTraversalSpeedTier::Walk;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	ESpaceTraversalStyle Style = ESpaceTraversalStyle::Neutral;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	ESpaceTraversalFoot LeadFoot = ESpaceTraversalFoot::Left;

	/** Nominal clip playback duration (seconds) at PlayRate = 1.0. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	float NominalDurationSec = 0.85f;

	/** Recommended playback rate multiplier (e.g., faster for StepUpLow or high-speed hurdles). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	float PlayRate = 1.0f;

	/** Normalized time [0..1] when the character reaches hand-plant / apex crest over FrontLedgePoint. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	float ApexNormalizedTime = 0.36f;

	/** Normalized time [0..1] when the character clears BackLedgePoint and starts descending to LandingPoint. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	float ClearNormalizedTime = 0.72f;

	/** Peak hand-plant IK blend weight [0..1] for Control Rig / FBIK ledge contact. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	float PeakHandPlantIKWeight = 1.0f;

	/** True when this clip uses a V2 variant on disk. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Clip")
	bool bIsV2Variant = false;
};

/**
 * Per-tick animation & motion-warp snapshot emitted by FSpaceTraversalController::Tick().
 * Ready for direct consumption by USpaceAnimInstance and ASpaceCharacter / squad NPCs.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceTraversalAnimSnapshot
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	bool bActive = false;

	/** True on the tick the traversal reaches NormalizedProgress == 1.0 and hands back to locomotion. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	bool bCompleted = false;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	ESpaceTraversalAction Action = ESpaceTraversalAction::None;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	ESpaceTraversalPhase Phase = ESpaceTraversalPhase::Inactive;

	/** Exact verified /Game/Animation/MetaHuman/Retargeted/... AnimSequence path. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FString ActiveClipPath;

	/** Current animation playback time in seconds. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float ClipPlayTimeSec = 0.0f;

	/** Normalized traversal progress [0..1]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float NormalizedProgress = 0.0f;

	/** Smooth [0..1] motion-warp blend authority (1.0 during active obstacle crossing, 0.0 idle/complete). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float WarpAlpha = 0.0f;

	/** Warp-interpolated character feet world location (cm) guaranteed to clear obstacle top. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FVector WarpedActorLocationCm = FVector::ZeroVector;

	/** Warp-interpolated character world rotation aligned to planet UpVector and obstacle AcrossDir. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FRotator WarpedActorRotation = FRotator::ZeroRotator;

	/** Primary world-space hand-plant IK target on FrontLedgePoint (cm) for Control Rig / FBIK. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FVector HandPlantWorldTargetCm = FVector::ZeroVector;

	/** Left-hand world-space ledge IK target (cm) for two-hand mantles / vaults. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FVector LeftHandPlantWorldCm = FVector::ZeroVector;

	/** Right-hand world-space ledge IK target (cm) for two-hand mantles / vaults. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	FVector RightHandPlantWorldCm = FVector::ZeroVector;

	/** Smooth [0..1] hand-plant IK blend alpha peaking at ledge contact. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float HandPlantIKAlpha = 0.0f;

	/** Recommended post-traversal forward exit speed (cm/s) for momentum-preserving locomotion handoff. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float ExitSpeedCmS = 0.0f;

	/** Obstacle top height (cm) along UpVector relative to start feet, preserved for debug & telemetry. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceTraversal|Anim")
	float ObstacleHeightCm = 0.0f;
};

/**
 * Input payload to start a warp-driven traversal maneuver on FSpaceTraversalController.
 */
struct SPACEGAME_API FSpaceTraversalStartParams
{
	FVector StartLocationCm = FVector::ZeroVector;
	FRotator StartRotation = FRotator::ZeroRotator;
	float ApproachSpeedCmS = 0.0f;
	FSpaceTraversalProbeResult Probe;
	ESpaceTraversalStyle Style = ESpaceTraversalStyle::Neutral;
	ESpaceTraversalFoot LeadFoot = ESpaceTraversalFoot::Left;
	bool bUseV2Variant = false;
};

/**
 * Planet-up-aware multi-ray geometric obstacle prober and action classifier.
 * Supports both live UWorld line traces and pure injectable ray queries for deterministic tests.
 */
class SPACEGAME_API FSpaceTraversalProber
{
public:
	/** Projects a vector onto the horizontal tangent plane perpendicular to UpVector. */
	static FVector ProjectOntoTangentPlane(const FVector& Vector, const FVector& UpVector);

	/** Normalizes UpVector safely, defaulting to FVector::UpVector if nearly zero. */
	static FVector SafeUp(const FVector& UpVector);

	/**
	 * Classifies an already-populated FSpaceTraversalProbeResult into ESpaceTraversalAction
	 * (None / StepUpLow / HurdleLow / VaultCover / MantleMedium) and updates bValid & Action.
	 */
	static ESpaceTraversalAction ClassifyObstacle(
		FSpaceTraversalProbeResult& InOutResult,
		float ApproachSpeedCmS = 0.0f);

	/**
	 * Pure geometric classifier convenience helper taking raw obstacle dimensions and clearance flags.
	 */
	static ESpaceTraversalAction ClassifyDimensions(
		float ObstacleHeightCm,
		float ObstacleDepthCm,
		bool bClearLandingSpace,
		bool bHasHeadroom = true,
		bool bHasBackEdge = true,
		float ApproachSpeedCmS = 0.0f);

	/**
	 * Executes the full multi-ray geometric probe (forward torso/ledge ray, downward top-surface ray,
	 * headroom ray, incremental depth/back-edge scan, and far-side/ledge landing floor ray) using
	 * an injectable ray query function in arbitrary planet-up 3D space.
	 */
	static FSpaceTraversalProbeResult ProbeWithQuery(
		const FSpaceTraversalProbeParams& Params,
		const FSpaceTraversalRayQueryFn& RayQuery);

	/**
	 * Executes the multi-ray geometric probe against a live UE 5.8 UWorld via ECC_WorldStatic traces.
	 */
	static FSpaceTraversalProbeResult ProbeWorld(
		const UWorld* World,
		const FSpaceTraversalProbeParams& Params,
		const AActor* IgnoreActor = nullptr);
};

/**
 * Canonical catalog and selector over all 44 verified on-disk retargeted Epic GASP MetaHuman
 * traversal & jump clips (plus 12 armed Pistol/Rifle jump clips).
 * Every single asset path returned is verified to exist under Content/Animation/MetaHuman/Retargeted/.
 */
class SPACEGAME_API FSpaceTraversalClipCatalog
{
public:
	/** Maps horizontal approach speed (cm/s) to Stand (< 80), Walk (80..239.9), or Run (>= 240). */
	static ESpaceTraversalSpeedTier ClassifySpeedTier(float ApproachSpeedCmS);

	/**
	 * Selects the exact verified /Game/Animation/MetaHuman/Retargeted/... GASP AnimSequence clip
	 * and warp timing metadata for (Action, ApproachSpeedCmS, ObstacleHeightCm).
	 */
	static FSpaceTraversalClipSpec SelectClip(
		ESpaceTraversalAction Action,
		float ApproachSpeedCmS,
		float ObstacleHeightCm,
		ESpaceTraversalStyle Style = ESpaceTraversalStyle::Neutral,
		ESpaceTraversalFoot LeadFoot = ESpaceTraversalFoot::Left,
		bool bUseV2Variant = false);

	/** Convenience wrapper returning just the verified UE asset path (empty when Action == None). */
	static FString SelectClipPath(
		ESpaceTraversalAction Action,
		float ApproachSpeedCmS,
		float ObstacleHeightCm,
		ESpaceTraversalStyle Style = ESpaceTraversalStyle::Neutral,
		ESpaceTraversalFoot LeadFoot = ESpaceTraversalFoot::Left,
		bool bUseV2Variant = false);

	/**
	 * Selects the verified GASP Jump / Fall / Land AnimSequence path for Unarmed, Pistol, or Rifle stance.
	 */
	static FString SelectJumpClipPath(
		ESpaceJumpAnimPhase Phase,
		ESpaceStance Stance);

	/** Returns all 44 verified on-disk GASP traversal (38) + unarmed jump (6) paths in Locomotion/Jog/. */
	static void GetAllGaspTraversalAndJumpClipPaths(TArray<FString>& OutAssetPaths);

	/** Returns all 12 verified on-disk armed Pistol (6) + Rifle (6) jump paths in Combat/Rifle/. */
	static void GetAllArmedJumpClipPaths(TArray<FString>& OutAssetPaths);

	/** Total verified GASP traversal + jump clips cataloged (44 in Locomotion/Jog/). */
	static int32 GetGaspTraversalAndJumpClipCount();
};

/**
 * Warp-driven traversal controller for a single playable MetaHuman or squad NPC.
 *
 * Lifecycle:
 *   Inactive -> StartTraversal() -> ApproachToLedge -> ClearObstacle -> Landing -> Completed -> Inactive
 *
 * Computes smooth planet-up-aware 3D warp trajectories from entry -> hand-plant apex above
 * FrontLedgePoint -> clear over BackLedgePoint -> settle cleanly at LandingPoint with guaranteed
 * vertical clearance above the obstacle top and clean handoff back to locomotion.
 */
class SPACEGAME_API FSpaceTraversalController
{
public:
	FSpaceTraversalController() = default;

	/** Immediately resets controller back to Inactive locomotion state. */
	void Reset();

	/**
	 * Begins a new traversal maneuver from a valid FSpaceTraversalProbeResult.
	 * Returns false without mutating active state if Probe is invalid or Action == None.
	 */
	bool StartTraversal(const FSpaceTraversalStartParams& Params);

	/**
	 * Advances the active traversal by DeltaSeconds and returns the updated FSpaceTraversalAnimSnapshot.
	 * Upon reaching NormalizedProgress == 1.0, snaps cleanly to LandingPoint, clears active flag,
	 * and marks bCompleted = true on the completion frame before returning to Inactive locomotion.
	 */
	FSpaceTraversalAnimSnapshot Tick(float DeltaSeconds);

	bool IsActive() const { return bActive; }
	ESpaceTraversalAction GetActiveAction() const { return ActiveAction; }
	ESpaceTraversalPhase GetPhase() const { return Phase; }
	float GetNormalizedProgress() const { return NormalizedProgress; }
	const FSpaceTraversalClipSpec& GetActiveClip() const { return ActiveClip; }
	const FSpaceTraversalProbeResult& GetActiveProbe() const { return ActiveProbe; }
	const FSpaceTraversalAnimSnapshot& GetLastSnapshot() const { return LastSnapshot; }

private:
	FVector EvaluateWarpedLocation(float Alpha01) const;
	FRotator EvaluateWarpedRotation(float Alpha01) const;
	float EvaluateHandPlantIKAlpha(float Alpha01) const;
	float EvaluateWarpAlpha(float Alpha01) const;
	ESpaceTraversalPhase EvaluatePhase(float Alpha01) const;
	float ComputeExitSpeedCmS() const;
	void ComputeHandPlantTargets(FVector& OutPrimaryCm, FVector& OutLeftCm, FVector& OutRightCm) const;

	bool bActive = false;
	ESpaceTraversalAction ActiveAction = ESpaceTraversalAction::None;
	ESpaceTraversalPhase Phase = ESpaceTraversalPhase::Inactive;
	FSpaceTraversalProbeResult ActiveProbe;
	FSpaceTraversalClipSpec ActiveClip;

	FVector StartLocationCm = FVector::ZeroVector;
	FQuat StartRotationQuat = FQuat::Identity;
	FQuat TargetRotationQuat = FQuat::Identity;
	FVector UpDir = FVector::UpVector;
	FVector AcrossDir = FVector::ForwardVector;
	FVector RightDir = FVector::RightVector;
	float ApproachSpeedCmS = 0.0f;

	float ElapsedSec = 0.0f;
	float NormalizedProgress = 0.0f;
	FSpaceTraversalAnimSnapshot LastSnapshot;
};
