#pragma once

#include "CoreMinimal.h"
#include "SpaceShipErgonomicAnim.generated.h"

/**
 * Canonical ship cockpit, HOTAS, turret, engineering console, crew bunk & EVA ergonomic metrics.
 *
 * 100% millimeter-accurate parity with:
 *   - Content/Animation/SmartObjects/ergonomic_standards.json (PERMANENT_ERGONOMIC_INVARIANCE_LAW)
 *   - Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json (ship_seated_combat_controls)
 *   - Source/SpaceGame/Private/SpaceShip.cpp (ASpaceShip::BuildCockpitMfds & SyncSeatedCrewAnimBridge)
 *
 * Coordinate convention (station-local deck space, UE centimetres):
 *   - Origin [0, 0, 0]: cockpit/bridge/bunk deck directly under canonical seat/bunk hip center.
 *   - +X: forward (nose / console facing / bunk headboard-pillow direction).
 *   - +Y: right (starboard, UE left-handed).
 *   - +Z: up (deck normal).
 */
namespace SpaceShipErgonomicConstants
{
	// --- Reference UE 5.8 MetaHuman (1.78 m baseline) ---
	inline constexpr float ReferenceCharacterHeightCm = 178.0f;   // 1.78 m
	inline constexpr float StandingEyeHeightCm = 166.0f;          // 1.66 m
	inline constexpr float StandingCapsuleHalfHeightCm = 88.0f;   // 0.88 m
	inline constexpr float SeatedEyeAboveSeatPanCm = 84.0f;       // 0.84 m
	inline constexpr float MaxMetaHumanArmReachCm = 78.0f;        // 0.78 m ergonomic shoulder-to-palm envelope

	// --- Unified V7 Ship Pilot Seat & Dual HOTAS (ship_pilot_hotas) ---
	inline constexpr float SeatPanZCm = 48.0f;                    // 0.48 m seat_pan_z_m
	inline constexpr float SeatRakeDeg = 16.0f;                   // 16.0 deg backrest_rake_deg
	inline constexpr float SeatPelvisOffsetZCm = 10.0f;           // 10.0 cm seat_pelvis_offset_z_cm
	inline constexpr float PilotCapsuleForwardOffsetCm = 14.0f;   // 0.14 m pilot_capsule_forward_offset_m
	inline constexpr float HotasStickForwardReachCm = 30.0f;      // 0.30 m hotas_pedestal_forward_offset_m

	inline constexpr float PilotEyeXCm = -6.0f;                   // -0.06 m pilot_eye_from_deck_m.x
	inline constexpr float PilotEyeYCm = 0.0f;                    //  0.00 m pilot_eye_from_deck_m.y
	inline constexpr float PilotEyeZCm = 132.0f;                  //  1.32 m pilot_eye_from_deck_m.z

	inline constexpr float LeftThrottleNeutralXCm = 40.0f;        //  0.40 m left_throttle_grip_from_deck_m.x
	inline constexpr float LeftThrottleNeutralYCm = -28.0f;       // -0.28 m left_throttle_grip_from_deck_m.y
	inline constexpr float LeftThrottleNeutralZCm = 74.0f;        //  0.74 m left_throttle_grip_from_deck_m.z

	inline constexpr float RightStickNeutralXCm = 44.0f;          //  0.44 m right_flight_stick_grip_from_deck_m.x
	inline constexpr float RightStickNeutralYCm = 26.0f;          //  0.26 m right_flight_stick_grip_from_deck_m.y
	inline constexpr float RightStickNeutralZCm = 76.0f;          //  0.76 m right_flight_stick_grip_from_deck_m.z

	inline constexpr float HotasStickArmLengthCm = 18.0f;         // 0.18 m lever arm from gimbal pivot to palm center
	inline constexpr float HotasStickMaxPitchDeg = 22.0f;         // [-22, +22] deg stick_pitch_deg
	inline constexpr float HotasStickMaxRollDeg = 24.0f;          // [-24, +24] deg stick_roll_deg
	inline constexpr float HotasThrottleTravelCm = 14.0f;         // 0.14 m throttle_travel_m along +X
	inline constexpr float BankTorsoCounterLeanDeg = 10.0f;       // 10.0 deg bank_torso_counter_lean_deg

	inline constexpr float FootPedalCenterXCm = 62.0f;            // 0.62 m footrest_or_pedal_from_deck_m.x
	inline constexpr float FootPedalCenterYCm = 0.0f;             // 0.00 m footrest_or_pedal_from_deck_m.y
	inline constexpr float FootPedalCenterZCm = 14.0f;            // 0.14 m footrest_or_pedal_from_deck_m.z
	inline constexpr float FootPedalHalfStanceYCm = 16.0f;        // +/-16.0 cm left/right rudder pedal stance
	inline constexpr float FootPedalMaxYawTravelCm = 8.0f;        // +/-8.0 cm oppositional rudder travel

	// --- Diegetic Cockpit MFDs & Overhead Breaker Panel (ASpaceShip::BuildCockpitMfds) ---
	inline constexpr float MfdOffsetFromEyeXCm = 66.0f;           // +0.66 m forward from pilot eye
	inline constexpr float MfdOffsetFromEyeSideYCm = 23.0f;       // +/-0.23 m left (MFD0) / right (MFD1)
	inline constexpr float MfdOffsetFromEyeZCm = -25.0f;          // -0.25 m below pilot eye (0% horizon occlusion)
	inline constexpr float MfdLeftTouchXCm = PilotEyeXCm + MfdOffsetFromEyeXCm;           //  60.0 cm
	inline constexpr float MfdLeftTouchYCm = -MfdOffsetFromEyeSideYCm;                    // -23.0 cm
	inline constexpr float MfdLeftTouchZCm = PilotEyeZCm + MfdOffsetFromEyeZCm;           // 107.0 cm
	inline constexpr float MfdRightTouchXCm = PilotEyeXCm + MfdOffsetFromEyeXCm;          //  60.0 cm
	inline constexpr float MfdRightTouchYCm = MfdOffsetFromEyeSideYCm;                    //  23.0 cm
	inline constexpr float MfdRightTouchZCm = PilotEyeZCm + MfdOffsetFromEyeZCm;          // 107.0 cm

	inline constexpr float OverheadToggleXCm = 28.0f;             // 0.28 m overhead_breaker_offset_local_m.x
	inline constexpr float OverheadToggleYCm = 14.0f;             // 0.14 m overhead_breaker_offset_local_m.y
	inline constexpr float OverheadToggleZCm = 148.0f;            // 1.48 m overhead_breaker_offset_local_m.z
	inline constexpr float MfdReachBlendSpeedPerSec = 4.0f;       // 0.25 s smooth ease-in/out reach (zero pop)

	// --- Turret Gunner & Engineering Consoles (secondary_ship_stations & standing_console) ---
	inline constexpr float TurretLeftGripXCm = 38.0f;             //  0.38 m
	inline constexpr float TurretLeftGripYCm = -22.0f;            // -0.22 m
	inline constexpr float TurretLeftGripZCm = 86.0f;             //  0.86 m
	inline constexpr float TurretRightGripXCm = 38.0f;            //  0.38 m
	inline constexpr float TurretRightGripYCm = 22.0f;            //  0.22 m
	inline constexpr float TurretRightGripZCm = 86.0f;            //  0.86 m
	inline constexpr float TurretLookEyeZCm = 134.0f;             //  1.34 m look_at_eye_z_m
	inline constexpr float TurretGimbalAzimuthMaxDeg = 180.0f;    // [-180, +180] deg
	inline constexpr float TurretGimbalElevationMinDeg = -15.0f;  // -15.0 deg
	inline constexpr float TurretGimbalElevationMaxDeg = 75.0f;   // +75.0 deg
	inline constexpr float TurretYokeRadiusCm = 22.0f;            // Half-width of twin-coupled turret yoke

	inline constexpr float EngineeringSeatedHandXCm = 44.0f;      // 0.44 m
	inline constexpr float EngineeringSeatedHandYCm = 22.0f;      // +/-0.22 m
	inline constexpr float EngineeringSeatedHandZCm = 80.0f;      // 0.80 m
	inline constexpr float EngineeringSeatedLookXCm = 115.0f;     // 1.15 m
	inline constexpr float EngineeringSeatedLookZCm = 118.0f;     // 1.18 m

	inline constexpr float StandingConsoleControlDeckZCm = 96.0f; // 0.96 m standing_console_control_deck_z_m
	inline constexpr float StandingConsoleSlopeDeg = 35.0f;       // 35.0 deg sloped_console_face_angle_deg
	inline constexpr float StandingConsoleScreenZCm = 132.0f;     // 1.32 m standing_holo_kiosk_screen_z_m
	inline constexpr float StandingConsoleStandoffCm = 58.0f;     // 0.58 m operator_stand_distance_from_front_edge_m
	inline constexpr float StandingPelvisZCm = 96.0f;             // 0.96 m standing MetaHuman hip datum

	// --- Standard Seating Reference (seated_dining_office_booth) ---
	inline constexpr float StandardChairSeatPanZCm = 48.0f;       // 0.48 m
	inline constexpr float StandardChairBackrestRakeDeg = 10.0f;  // 10.0 deg
	inline constexpr float StandardTableTopZCm = 76.0f;           // 0.76 m

	// --- Crew Bunk & Medbay Bed (bed_and_crew_bunk) ---
	inline constexpr float BunkMattressTopZCm = 52.0f;            // 0.52 m mattress_surface_z_m / supine_hip_z_m
	inline constexpr float BunkPillowHeadOffsetCm = 72.0f;        // 0.72 m pillow_head_offset_along_bed_m
	inline constexpr float BunkPillowTopZCm = 62.0f;              // 0.62 m pillow_top_z_m
	inline constexpr float BunkEntryClearanceSideCm = 60.0f;      // 0.60 m entry_clearance_side_m
	inline constexpr float BunkMinLengthCm = 195.0f;              // 1.95 m mattress_min_length_m
	inline constexpr float BunkMinWidthSingleCm = 85.0f;          // 0.85 m mattress_min_width_single_m

	// --- Zero-G EVA & Boarding Ladder ---
	inline constexpr float EvaNeutralPelvisZCm = 95.0f;           // Neutral buoyant torso datum
	inline constexpr float EvaMaxInertialLagCm = 12.0f;           // Clamp inertial limb drag to protect arm reach
	inline constexpr float EvaMaxAngularLeanDeg = 16.0f;          // Clamp angular torso lag during fast zero-G spin
	inline constexpr float LadderRungSpacingCm = 30.0f;           // 0.30 m standard ship boarding ladder rung pitch
	inline constexpr float LadderStandoffXCm = 28.0f;             // 0.28 m pelvis standoff aft of ladder rail plane
	inline constexpr float LadderRailHalfWidthYCm = 21.0f;        // 0.42 m ladder width

	// --- Living Breathing & Micro-Motion Periods (seconds) ---
	inline constexpr float SeatedBreathPeriodSec = 3.8f;
	inline constexpr float BunkSleepBreathPeriodSec = 5.4f;
	inline constexpr float EvaBreathPeriodSec = 4.2f;
}

/**
 * Unified ship station & EVA ergonomic posture modes shared identically across all 8 V7 hulls.
 */
UENUM(BlueprintType)
enum class ESpaceShipStationAnimMode : uint8
{
	None = 0,
	PilotHotas,
	CopilotMfdOps,
	TurretGunnerConsole,
	EngineeringStandConsole,
	BunkSleep,
	ZeroGEvaFloat,
	BoardingLadderClimb,
};

/**
 * Calibrated MetaHuman hand/finger grip presets consumed by CR_SpaceMetaHuman_FBIK & hand pose layers.
 */
UENUM(BlueprintType)
enum class ESpaceErgonomicFingerGripPreset : uint8
{
	Neutral = 0,
	HotasTriggerGrip,
	ThrottlePalmGrip,
	MfdIndexPoint,
	RelaxedSleep,
	LadderRungGrip,
	ConsoleTypeHover,
	EvaZeroGFloat,
};

/**
 * Live flight, console, turret, ladder, and zero-G EVA control inputs driving FSpaceShipErgonomicSolver.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpacePilotFlightInputs
{
	GENERATED_BODY()

	/** Pitch axis [-1..1]: +1 pulls stick aft (nose up), -1 pushes stick forward (nose down). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float Pitch = 0.0f;

	/** Roll axis [-1..1]: +1 deflects stick right/starboard, -1 deflects stick left/port. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float Roll = 0.0f;

	/** Yaw axis [-1..1]: +1 pushes right rudder pedal forward & pulls left aft, -1 opposes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float Yaw = 0.0f;

	/** Throttle slider [0..1]: 0.0 aft idle, 0.5 neutral detent, 1.0 full forward burn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float Throttle = 0.5f;

	/** True while left hand reaches smoothly to port diegetic touchscreen MFD0. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	bool bReachingMfdLeft = false;

	/** True while right hand reaches smoothly to starboard diegetic touchscreen MFD1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	bool bReachingMfdRight = false;

	/** True while right hand reaches smoothly to overhead breaker/toggle panel. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	bool bReachingOverhead = false;

	/** Turret gunner target azimuth in degrees [-180..180]. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float TurretAimYawDeg = 0.0f;

	/** Turret gunner target elevation in degrees [-15..75]. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float TurretAimPitchDeg = 0.0f;

	/** Station/body-local linear velocity in cm/s during ZeroGEvaFloat. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	FVector EvaLinearVelCmS = FVector::ZeroVector;

	/** Station/body-local angular velocity in deg/s during ZeroGEvaFloat (Roll=X, Pitch=Y, Yaw=Z). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	FVector EvaAngularVelDegS = FVector::ZeroVector;

	/** Monotonic simulation clock in seconds driving breathing, EVA buoyant drift, and ladder cycles. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SpaceShipErgonomic")
	float TimeSec = 0.0f;
};

/**
 * Single 6-DOF IK effector target (hand or foot) ready for CR_SpaceMetaHuman_FBIK.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceErgonomicEffectorTarget
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FVector LocationCm = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FRotator Rotation = FRotator::ZeroRotator;

	/** IK blend alpha [0..1]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float Weight = 0.0f;
};

/**
 * Complete station-local or world-space transformed ergonomic pose & IK effector target set
 * consumed directly by CR_SpaceMetaHuman_FBIK and USpaceAnimInstance.
 */
USTRUCT(BlueprintType)
struct SPACEGAME_API FSpaceShipErgonomicPoseTarget
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	ESpaceShipStationAnimMode Mode = ESpaceShipStationAnimMode::None;

	/** False in station-local deck coordinates; true after ComputeStationWorldTargets(...). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	bool bIsWorldSpace = false;

	/** Pelvis position in station-local deck cm (e.g. [0, 0, 48] seated, [0, 0, 52] bunk supine). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FVector PelvisLocationLocalCm = FVector::ZeroVector;

	/** Pelvis orientation in station-local frame (e.g. Pitch=16 deg cockpit seat rake). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FRotator PelvisRotationLocal = FRotator::ZeroRotator;

	/** Pelvis position in world cm (populated by ComputeStationWorldTargets; mirrors local otherwise). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FVector PelvisLocationWorldCm = FVector::ZeroVector;

	/** Pelvis orientation in world space (populated by ComputeStationWorldTargets; mirrors local otherwise). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FRotator PelvisRotationWorld = FRotator::ZeroRotator;

	/** Head/eye anchor datum (e.g. [-6, 0, 132] pilot eye, [72, 0, 62] bunk pillow top). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FVector HeadAnchorCm = FVector::ZeroVector;

	/** Right-hand FBIK effector (HOTAS flight stick arc, MFD1 reach, overhead toggle, turret right grip, etc.). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FSpaceErgonomicEffectorTarget RightHandTarget;

	/** Left-hand FBIK effector (HOTAS throttle travel, MFD0 reach, turret left grip, console deck, etc.). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FSpaceErgonomicEffectorTarget LeftHandTarget;

	/** Left-foot FBIK effector (rudder pedal yaw travel, footrest pin, deck ground, ladder rung, or EVA float). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FSpaceErgonomicEffectorTarget LeftFootTarget;

	/** Right-foot FBIK effector (oppositional rudder pedal yaw travel, footrest pin, deck ground, ladder rung, or EVA float). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FSpaceErgonomicEffectorTarget RightFootTarget;

	/** 3D look-at point in active coordinate frame (bank turn anticipation, active MFD glance, turret sightline, etc.). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FVector HeadLookTarget = FVector::ZeroVector;

	/** Subtle additive G-force / turning head tilt offset in degrees. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	FRotator HeadTiltOffset = FRotator::ZeroRotator;

	/** Living additive upper-spine breathing pitch in degrees (seated, standing, bunk sleep, EVA). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float SpineBreathPitchDeg = 0.0f;

	/** Additive torso bank counter-lean roll in degrees during high-G flight turns. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float SpineCounterLeanRollDeg = 0.0f;

	/** Continuous phase [0, 2*PI) driving buoyant microgravity limb float in ZeroGEvaFloat. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float ZeroGLimbFloatPhase = 0.0f;

	/** Smoothed [0..1] blend alpha for port MFD0 touchscreen reach. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float LeftMfdReachAlpha = 0.0f;

	/** Smoothed [0..1] blend alpha for starboard MFD1 touchscreen reach. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float RightMfdReachAlpha = 0.0f;

	/** Effectors carry an anatomical palm frame for calibrated moving controls.
	 *  +X from wrist to middle knuckle. +Z out of the back of the hand. */
	bool bPalmFrames = false;
	/** Left boost and right hold plunger fractions. Negative when the
	 *  seat has no fitted thumb controls. */
	float LeftThumbPress = -1.f;
	float RightThumbPress = -1.f;

	/** Smoothed [0..1] blend alpha for overhead breaker/toggle panel reach. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	float OverheadReachAlpha = 0.0f;

	/** Primary dominant hand/finger grip preset for the active station state. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	ESpaceErgonomicFingerGripPreset FingerGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;

	/** Per-hand left finger grip preset (e.g. ThrottlePalmGrip vs MfdIndexPoint). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	ESpaceErgonomicFingerGripPreset LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;

	/** Per-hand right finger grip preset (e.g. HotasTriggerGrip vs MfdIndexPoint). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceShipErgonomic")
	ESpaceErgonomicFingerGripPreset RightHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
};

/**
 * Pure deterministic, zero-UWorld C++ ergonomic pose & IK target solver for all 8 V7 ship hulls.
 *
 * The solver uses the shared station metrics from ergonomic_standards.json. A
 * station with animated controls can attach the resulting reach to its grips.
 */
class SPACEGAME_API FSpaceShipErgonomicSolver
{
public:
	FSpaceShipErgonomicSolver() = default;

	/** Resets persistent MFD/overhead reach blend state (e.g. when entering a new station). */
	void ResetBlendState();

	/**
	 * Evaluates exact station-local ergonomic pose & IK targets.
	 * When DeltaTimeSec > 0, MFD0 / MFD1 / Overhead reach alphas blend smoothly with C1 ease-in/out
	 * (zero popping). When DeltaTimeSec <= 0, reach alphas evaluate directly at requested state.
	 */
	FSpaceShipErgonomicPoseTarget EvaluateLocalPose(
		ESpaceShipStationAnimMode Mode,
		const FSpacePilotFlightInputs& Inputs,
		float DeltaTimeSec = 0.0f);

	/**
	 * Evaluates local targets and transforms them cleanly into world space through StationWorldTransform.
	 */
	FSpaceShipErgonomicPoseTarget EvaluateWorldPose(
		ESpaceShipStationAnimMode Mode,
		const FSpacePilotFlightInputs& Inputs,
		const FTransform& StationWorldTransform,
		float DeltaTimeSec = 0.0f);

	/**
	 * Transforms a station-local ergonomic pose target cleanly through any 6-DOF ship/station FTransform
	 * (invariant in zero-G orbit, inverted banking flight, and landed on curved planets).
	 */
	static FSpaceShipErgonomicPoseTarget ComputeStationWorldTargets(
		const FSpaceShipErgonomicPoseTarget& LocalTarget,
		const FTransform& StationWorldTransform);

	/**
	 * Composes a ship actor's 6-DOF world transform with a station's ship-local transform.
	 */
	static FTransform ComposeStationWorldTransform(
		const FTransform& ShipWorldTransform,
		const FTransform& StationInShipTransform);

	/**
	 * Computes the exact spherical-arc right-hand HOTAS grip location and orientation around the
	 * canonical gimbal pivot for normalized Pitch [-1..1] and Roll [-1..1].
	 */
	static FSpaceErgonomicEffectorTarget ComputeHotasStickTargetLocal(float Pitch, float Roll);

	/**
	 * Computes the exact linear throttle slider grip location and wrist pitch for Throttle [0..1].
	 */
	static FSpaceErgonomicEffectorTarget ComputeHotasThrottleTargetLocal(float Throttle);

	/**
	 * Computes oppositional left/right rudder pedal foot targets for Yaw [-1..1].
	 */
	static void ComputeRudderPedalTargetsLocal(
		float Yaw,
		FSpaceErgonomicEffectorTarget& OutLeftFoot,
		FSpaceErgonomicEffectorTarget& OutRightFoot);

	/** Returns the canonical HOTAS flight stick gimbal pivot in station-local deck cm. */
	static FVector GetHotasStickPivotLocalCm();

	/** Returns the canonical MFD0 (port) or MFD1 (starboard) touch target in station-local deck cm. */
	static FVector GetCockpitMfdTouchLocalCm(bool bRightMfd);

	/** Returns the canonical overhead breaker/toggle touch target in station-local deck cm. */
	static FVector GetOverheadToggleLocalCm();

	/** Returns current linear reach progress [0..1] for diagnostics and smooth-blend inspection. */
	float GetLeftMfdProgress() const { return LeftMfdProgress; }
	float GetRightMfdProgress() const { return RightMfdProgress; }
	float GetOverheadProgress() const { return OverheadProgress; }

private:
	static float AdvanceReachProgress(float CurrentProgress, bool bTargetActive, float DeltaTimeSec);
	static float SmoothStep01(float Value);
	static FSpaceErgonomicEffectorTarget BlendReachEffector(
		const FSpaceErgonomicEffectorTarget& BaseTarget,
		const FVector& ReachLocationCm,
		const FRotator& ReachRotation,
		float SmoothAlpha,
		float ArcLiftZCm);

	void EvaluatePilotHotas(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateCopilotMfdOps(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateTurretGunner(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateEngineeringStand(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateBunkSleep(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateZeroGEva(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;
	void EvaluateBoardingLadder(const FSpacePilotFlightInputs& Inputs, FSpaceShipErgonomicPoseTarget& OutPose) const;

	float LeftMfdProgress = 0.0f;
	float RightMfdProgress = 0.0f;
	float OverheadProgress = 0.0f;
};
