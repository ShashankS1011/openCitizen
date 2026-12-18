#pragma once

#include "CoreMinimal.h"
#include "SpaceNpcSchedule.h"
#include "SpaceSmartObjectRegistry.h"

class FJsonObject;
struct FSpaceNpcAnimBridgeState;

/**
 * Canonical AAA MetaHuman ergonomic constants mirrored directly from
 * Content/Animation/SmartObjects/ergonomic_standards.json (v1.0.0, UE 5.8.4).
 *
 * Ensures eye-gaze targets, seated/standing conversation heights, crouch-cover capsule
 * drops, and V7 ship crew station postures stay invariant across every Tier-3 prop variant.
 */
namespace SpaceErgonomicStandards
{
	inline constexpr float StandingHeightM = 1.78f;
	inline constexpr float StandingEyeZM = 1.66f;
	inline constexpr float CapsuleHalfHeightM = 0.88f;
	inline constexpr float CrouchCoverCapsuleHalfHeightM = 0.62f;
	inline constexpr float CrouchCoverEyeZM = 1.08f;
	inline constexpr float SeatedEyeAboveSeatPanM = 0.84f;

	// Archetype 1: Ship Pilot Seat & Dual HOTAS Flight Controls
	inline constexpr float ShipPilotSeatPanZM = 0.48f;
	inline constexpr float ShipPilotEyeFromDeckZM = 1.32f;
	inline constexpr float ShipTurretGunnerEyeZM = 1.34f;
	inline constexpr float ShipEngineeringLookAtZM = 1.18f;

	// Archetype 2: Seated Dining, Office Chair, Booth, Bench & Lounge Seating
	inline constexpr float DiningChairSeatPanZM = 0.48f;
	inline constexpr float DiningTableTopZM = 0.76f;
	inline constexpr float SeatedEntryStandDistM = 0.62f;

	// Archetype 3a: Seated High Bar Stool & Bar Counter
	inline constexpr float BarStoolSeatPanZM = 0.76f;
	inline constexpr float BarCounterTopZM = 1.08f;

	// Archetype 3b: Seated Kharis Floor Cushion & Low Table
	inline constexpr float FloorCushionHipZM = 0.18f;
	inline constexpr float LowTableTopZM = 0.48f;

	// Archetype 4: Bed, Crew Bunk & Medbay Scanner Bed
	inline constexpr float BunkMattressSurfaceZM = 0.52f;
	inline constexpr float BunkPillowTopZM = 0.62f;

	// Archetype 5: Standing Console, Door Intercom, Kiosk, Counter & Workbench
	inline constexpr float KeypadButtonIntercomZM = 1.12f;
	inline constexpr float StandingConsoleControlDeckZM = 0.96f;
	inline constexpr float StandingWorkbenchTopZM = 0.94f;
	inline constexpr float StandingCounterTransactionZM = 0.96f;
	inline constexpr float StandingHoloKioskScreenZM = 1.32f;
	inline constexpr float OperatorStandDistFromFrontEdgeM = 0.58f;

	/** Resolves canonical MetaHuman eye height (metres above deck/floor) for any registry slot_kind. */
	SPACEGAME_API float ResolveEyeHeightM(FName InSlotKind, bool bInCrouching = false);

	/** Resolves canonical V7 turret gunner slot_kind FName ("sit_turret_gunner"). */
	SPACEGAME_API FName SitTurretGunnerSlotKind();
}

/**
 * Four smooth daily time-of-day routine blocks driven by local planet solar time (0..24h).
 */
enum class ESpaceDailySchedulePhase : uint8
{
	MorningCommuteCafe = 0, // ~05:30 - 09:30: morning commute, transit, cafe/diner breakfast
	MiddayWorkShift,        // ~09:30 - 17:30: workbench, terminal, patrol, vendor, hangar mechanic, ship crew
	EveningSocialDiner,     // ~17:30 - 22:30: diner, bar/cantina, Kharis tea lounge, plaza socialize
	NightRestBunk,          // ~22:30 - 05:30: residential/crew bunk sleep or quiet night watch

	Count,
};

/**
 * High-level Living World functional duty archetype extending ESpaceNpcRole with
 * vendor/customer loops, hangar mechanics, security patrol, and V7 ship crew billets.
 */
enum class ESpaceLivingDutyRole : uint8
{
	Civilian = 0,
	Vendor,
	Customer,
	HangarMechanic,
	SecurityPatrol,
	ShipPilot,
	ShipCopilotWeapons,
	ShipFlightEngineer,
	ShipCargoLoader,
	ShipOffDutyCrew,

	Count,
};

/**
 * Synchronized 2-NPC social conversation turn-taking micro-phase.
 * Speaker cycles Talking <-> Gesturing while listener cycles Listening <-> Nodding.
 */
enum class ESpaceSocialTurnPhase : uint8
{
	Talking = 0,
	Listening,
	Nodding,
	Gesturing,

	Count,
};

/**
 * Vendor-customer counter transaction stage for stalls, cantina bars, and food counters.
 */
enum class ESpaceVendorLoopPhase : uint8
{
	Approaching = 0,
	BrowsingMenu,
	Transacting,
	Farewell,

	Count,
};

/**
 * Dynamic gunfire / threat civilian reaction state machine:
 *   Calm -> Startled (turn head toward gunshot) -> DuckAndCower (crouch behind nearest cover/booth)
 *        -> FleeToSafeZone -> Calm (after combat ends + calm-down cooldown).
 */
enum class ESpaceCivilianAlertState : uint8
{
	Calm = 0,
	Startled,
	DuckAndCower,
	FleeToSafeZone,

	Count,
};

/**
 * Shipboard crew duty assignment category mapped to unified V7 ship stations[] and bunks[].
 */
enum class ESpaceShipCrewDuty : uint8
{
	Pilot = 0,
	CopilotWeapons,
	FlightEngineer,
	CargoDeckLoader,
	OffDutyBunkRest,
	PreflightDeckCheck,

	Count,
};

/**
 * Operational posture of a docked or airborne V7 ship governing crew station rotation.
 */
enum class ESpaceShipOperationalMode : uint8
{
	DockedAtPad = 0,
	PreflightLaunch,
	InFlightCruise,
	CombatStations,

	Count,
};

/**
 * Single configurable time-of-day block inside an NPC's daily routine schedule.
 */
struct SPACEGAME_API FSpaceDailyScheduleBlock
{
	ESpaceDailySchedulePhase Phase = ESpaceDailySchedulePhase::MiddayWorkShift;
	float StartSolarHour = 9.5f;
	float EndSolarHour = 17.5f;
	ESpaceNpcActivity DefaultActivity = ESpaceNpcActivity::Work;
	ESpaceLocomotionOverlay DefaultOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float TargetSpeedCmPerSec = 135.0f;
	FName SuggestedHeldProp = NAME_None;
	bool bPrefersPairedSocial = false;
	bool bAllowVendorCustomerLoop = false;
	bool bOvernightRest = false;
	TArray<FName> PreferredSlotKinds;
	TArray<FName> PreferredPropFamilies;
};

/**
 * Per-NPC daily schedule profile pairing deterministic solar-time jitter (preventing crowd lockstep)
 * with all 4 daily time-of-day blocks and underlying FSpaceNpcProfile circadian traits.
 */
struct SPACEGAME_API FSpaceNpcDailyScheduleProfile
{
	int32 NpcId = INDEX_NONE;
	ESpaceNpcRole CivilianRole = ESpaceNpcRole::TransitCommuter;
	ESpaceLivingDutyRole DutyRole = ESpaceLivingDutyRole::Civilian;
	ESpaceNpcRegion Region = ESpaceNpcRegion::PortMeridian;
	FSpaceNpcProfile BaseProfile;

	/** Deterministic per-NPC solar jitter strictly within [-0.75, +0.75] hours. */
	float SolarJitterHours = 0.0f;

	/** True when this NPC prefers night-watch shifts (e.g. security patrol / late bartender). */
	bool bNightShiftWorker = false;

	/** Optional assigned V7 ship ID (NAME_None for city/outpost civilians). */
	FName AssignedShipId = NAME_None;

	/** Four canonical daily blocks (Morning, Midday, Evening, Night). */
	TArray<FSpaceDailyScheduleBlock> Blocks;
};

/**
 * Continuous evaluation snapshot for one NPC's time-of-day schedule block at local planet solar time.
 */
struct SPACEGAME_API FSpaceNpcScheduleBlockEval
{
	int32 NpcId = INDEX_NONE;
	double RawSolarHour = 12.0;
	double EffectiveSolarHour = 12.0;
	ESpaceDailySchedulePhase ActivePhase = ESpaceDailySchedulePhase::MiddayWorkShift;
	ESpaceDailySchedulePhase NextPhase = ESpaceDailySchedulePhase::EveningSocialDiner;

	/** Smooth [0..1] transition weight near block boundary (0 = approaching switch, 1 = settled in block). */
	float PhaseBlendAlpha = 1.0f;

	/** Normalized [0..1] progress through the active time-of-day block. */
	float PhaseProgress01 = 0.0f;

	/** Bitmask of all preferred ESpaceSmartSlotKind flags for Smart-Object registry claiming. */
	uint32 PreferredSlotKindMask = ESpaceSmartSlotKind::None;

	ESpaceNpcActivity Activity = ESpaceNpcActivity::Work;
	ESpaceLocomotionOverlay SuggestedOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float TargetSpeedCmPerSec = 135.0f;
	FName SuggestedHeldProp = NAME_None;
	bool bPrefersPairedSocial = false;
	bool bAllowVendorCustomerLoop = false;
	bool bOvernightRest = false;

	TArray<FName> PreferredSlotKinds;
	TArray<FName> PreferredPropFamilies;

	/** Underlying FSpaceNpcDailySchedule evaluation kept in sync with SpaceNpcSchedule.h. */
	FSpaceNpcScheduleDecision CircadianDecision;
};

/**
 * Facial mood, gesture, eye-gaze, and facing intent cues ready for SpaceMetaHuman RigLogic & SpaceAnimInstance.
 */
struct SPACEGAME_API FSpaceSocialCueOutput
{
	int32 NpcId = INDEX_NONE;
	int32 PartnerNpcId = INDEX_NONE;
	bool bInSocialPair = false;
	bool bIsSpeaking = false;
	ESpaceSocialTurnPhase TurnPhase = ESpaceSocialTurnPhase::Listening;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights FacialWeights;
	FSpaceNpcMoodCurves RigLogicMoodCurves;
	float DesiredFacingYawDeg = 0.0f;
	FVector FacingDirectionWorld = FVector::ForwardVector;
	FVector LookAtEyeWorldCm = FVector::ZeroVector;
	bool bHasLookAtTarget = false;
};

/**
 * Synchronized 2-NPC social conversation pair within 1.3-2.4 m (idle / cafe / plaza / tea lounge).
 * Computes exact facing yaw & eye-gaze targets, alternates speaker/listener turns through
 * Talking -> Listening -> Nodding -> Gesturing, and emits RigLogic facial mood & gesture cues.
 */
struct SPACEGAME_API FSpaceSocialPairSession
{
	static constexpr float MinPairDistanceM = 1.3f;
	static constexpr float MaxPairDistanceM = 2.4f;
	static constexpr float MinPairDistanceCm = MinPairDistanceM * 100.0f;
	static constexpr float MaxPairDistanceCm = MaxPairDistanceM * 100.0f;
	static constexpr float MinTurnDurationSec = 3.2f;
	static constexpr float MaxTurnDurationSec = 6.0f;
	static constexpr float MinSessionDurationSec = 14.0f;
	static constexpr float MaxSessionDurationSec = 36.0f;

	int32 SessionId = INDEX_NONE;
	int32 NpcAId = INDEX_NONE;
	int32 NpcBId = INDEX_NONE;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	FName AnchorSlotKind = NAME_None;
	bool bSeated = false;

	/** Current world positions & planet-up vector (cm) updated each tick. */
	FVector NpcALocationCm = FVector::ZeroVector;
	FVector NpcBLocationCm = FVector::ZeroVector;
	FVector PlanetUpWorld = FVector::UpVector;
	float SeparationDistanceM = 1.8f;

	/** Speaker index (0 = NpcA speaking, 1 = NpcB speaking) and turn-taking timing. */
	int32 ActiveSpeakerIndex = 0;
	int32 CompletedTurns = 0;
	float TurnElapsedSec = 0.0f;
	float TurnDurationSec = 4.2f;
	float SessionElapsedSec = 0.0f;
	float SessionDurationSec = 24.0f;
	uint32 DeterministicSeed = 1u;

	/** Live per-participant RigLogic mood, gesture, facing yaw, and eye-gaze cues. */
	FSpaceSocialCueOutput CueA;
	FSpaceSocialCueOutput CueB;

	/** Recomputes facing yaw, ergonomic eye-gaze targets, turn phases, gestures, and RigLogic weights. */
	void RefreshOutputs();
};

/**
 * Live vendor-customer interaction loop at a stall, kitchen counter, or cantina bar.
 */
struct SPACEGAME_API FSpaceVendorCustomerSession
{
	static constexpr float MinInteractionDistM = 1.0f;
	static constexpr float MaxInteractionDistM = 2.8f;

	int32 SessionId = INDEX_NONE;
	int32 VendorNpcId = INDEX_NONE;
	int32 CustomerNpcId = INDEX_NONE;
	FName CounterSlotKind = NAME_None;
	ESpaceVendorLoopPhase Phase = ESpaceVendorLoopPhase::Approaching;
	float PhaseElapsedSec = 0.0f;
	float TotalElapsedSec = 0.0f;
	FSpaceSocialCueOutput VendorCue;
	FSpaceSocialCueOutput CustomerCue;
};

/**
 * Registered cover or booth refuge anchor used by DuckAndCower civilian reactions.
 */
struct SPACEGAME_API FSpaceCoverRefugeAnchor
{
	int32 AnchorId = INDEX_NONE;
	FVector WorldLocationCm = FVector::ZeroVector;
	FVector CoverNormalWorld = FVector::ForwardVector;
	FName SourceSlotKind = NAME_None; // e.g., sit_diner_booth, sit_plaza_bench, combat_cover_low
	bool bLowCoverCrouch = true;
};

/**
 * Registered safe zone refuge anchor used by FleeToSafeZone civilian reactions.
 */
struct SPACEGAME_API FSpaceSafeZoneAnchor
{
	int32 SafeZoneId = INDEX_NONE;
	FName Label = NAME_None;
	FVector WorldLocationCm = FVector::ZeroVector;
	float SafeRadiusCm = 400.0f;
};

/**
 * Per-NPC dynamic gunfire/threat reaction state with calm-down cooldown.
 */
struct SPACEGAME_API FSpaceCivilianAlertRecord
{
	static constexpr float DefaultStartledDurationSec = 0.85f;
	static constexpr float DefaultDuckCowerDurationSec = 3.2f;
	static constexpr float DefaultCalmDownCooldownSec = 14.0f;
	static constexpr float CloseEscalationDistanceCm = 1200.0f; // <= 12 m gunshot escalates Duck -> Flee

	int32 NpcId = INDEX_NONE;
	ESpaceCivilianAlertState State = ESpaceCivilianAlertState::Calm;
	FVector LastThreatWorldCm = FVector::ZeroVector;
	FVector AssignedCoverWorldCm = FVector::ZeroVector;
	FVector AssignedSafeZoneWorldCm = FVector::ZeroVector;
	int32 AssignedCoverAnchorId = INDEX_NONE;
	int32 AssignedSafeZoneId = INDEX_NONE;

	float StateElapsedSec = 0.0f;
	float TimeSinceLastThreatSec = 0.0f;
	float StartledDurationSec = DefaultStartledDurationSec;
	float DuckDurationSec = DefaultDuckCowerDurationSec;
	float CalmDownCooldownSec = DefaultCalmDownCooldownSec;
	float ThreatSeverity01 = 0.0f;

	/** Head-turn look target (toward gunshot in Startled) and desired facing / crouch state. */
	FVector HeadLookTargetWorldCm = FVector::ZeroVector;
	float DesiredHeadYawDeg = 0.0f;
	bool bCrouching = false;
	ESpaceLocomotionOverlay AlertOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float AlertTargetSpeedCmPerSec = 135.0f;
	ESpaceConversationMood AlertMood = ESpaceConversationMood::Neutral;
	FSpaceConversationFacialWeights AlertFacialWeights;
};

/**
 * Single physical station or berth on a V7 ship (loaded from Content/Ships/V7/<ship>_report.json stations[]/bunks[]).
 */
struct SPACEGAME_API FSpaceShipStationSlot
{
	FName StationName = NAME_None;
	FName RoleTag = NAME_None; // pilot, copilot, captain, gunner, navigator, engineer, crew, cargo, bunk
	FName CanonicalSlotKind = NAME_None;
	ESpaceShipCrewDuty DutyCategory = ESpaceShipCrewDuty::PreflightDeckCheck;
	FVector SeatLocalM = FVector::ZeroVector;
	FVector StandLocalM = FVector::ZeroVector;
	FVector FacingLocal = FVector::ForwardVector;
	bool bIsSeated = true;
	bool bIsPilotHelm = false;
	int32 AssignedNpcId = INDEX_NONE;
};

/**
 * Single crew member assigned to a docked or in-flight V7 ship roster.
 */
struct SPACEGAME_API FSpaceShipCrewMember
{
	int32 NpcId = INDEX_NONE;
	FName Callsign = NAME_None;
	ESpaceShipCrewDuty PrimaryDuty = ESpaceShipCrewDuty::FlightEngineer;
	ESpaceShipCrewDuty ActiveDuty = ESpaceShipCrewDuty::FlightEngineer;
	int32 AssignedStationIndex = INDEX_NONE;
	FName AssignedStationName = NAME_None;
	FName ActiveSlotKind = NAME_None;
	FVector TargetSeatWorldCm = FVector::ZeroVector;
	FVector TargetStandWorldCm = FVector::ZeroVector;
	FVector FacingWorld = FVector::ForwardVector;
	bool bIsSeated = false;
	bool bOnDutyWatch = true;
	float WatchOffsetHours = 0.0f;
};

/**
 * V7 Ship Crew Deck Roster managing zero-double-booking station assignment for docked and
 * in-flight ships across Meridian, Arden, and Mos Karran pads (pilot, co-pilot/weapons,
 * flight engineer, cargo deck loader, preflight check, and off-duty bunk rest).
 */
class SPACEGAME_API FSpaceShipCrewRoster
{
public:
	FSpaceShipCrewRoster() = default;
	explicit FSpaceShipCrewRoster(
		FName InShipId,
		FName InDockedSiteKey = NAME_None,
		const FTransform& InShipWorldTransformCm = FTransform::Identity);

	/** Parses stations[] and bunks[] directly from a V7 *_report.json file on disk (adds cargo/preflight deck slots). */
	bool LoadFromV7ReportFile(const FString& InReportPath, FString* OutError = nullptr);

	/** Parses stations[] and bunks[] from an already-parsed V7 ship report JSON object. */
	bool LoadFromV7ReportJson(const TSharedPtr<FJsonObject>& InRoot, FString* OutError = nullptr);

	/** Populates a canonical offline station layout for any of the 8 V7 hulls (halcyon_v7, wyvern_v7, bastion_v7, etc.). */
	void PopulateCanonicalV7Layout(FName InShipId);

	/** Adds a custom station/bunk/cargo slot to this ship deck roster. Returns station index. */
	int32 AddStation(const FSpaceShipStationSlot& InStation);

	/** Appends canonical docked cargo-deck loader and preflight inspection stations if absent. */
	void EnsureDeckSupportStations();

	/** Registers a crew member on this ship (rejects duplicate NpcId). */
	bool AddCrewMember(int32 InNpcId, FName InCallsign, ESpaceShipCrewDuty InPrimaryDuty);

	/** Removes a crew member and cleanly releases any occupied station. */
	bool RemoveCrewMember(int32 InNpcId);

	/** Sets operational mode (DockedAtPad, PreflightLaunch, InFlightCruise, CombatStations). */
	void SetOperationalMode(ESpaceShipOperationalMode InMode) { OperationalMode = InMode; }
	ESpaceShipOperationalMode GetOperationalMode() const { return OperationalMode; }

	/** Updates ship world transform (cm) and refreshes assigned crew world targets. */
	void SetShipWorldTransformCm(const FTransform& InTransformCm);
	const FTransform& GetShipWorldTransformCm() const { return ShipWorldTransformCm; }

	/** When true, reserves the primary pilot helm for the player (NPC pilot yields to copilot/preflight). */
	void SetPlayerAtHelm(bool bInPlayerAtHelm) { bPlayerAtHelm = bInPlayerAtHelm; }
	bool IsPlayerAtHelm() const { return bPlayerAtHelm; }

	/**
	 * Deterministically assigns every crew member to a unique compatible station according to
	 * operational mode and local solar hour (off-duty bunk rotation). Guarantees zero double-booking.
	 * Returns the number of crew members successfully assigned to stations.
	 */
	int32 AssignCrew(double InLocalSolarHour);

	/** Releases all station assignments without removing crew members. */
	void ClearAllAssignments();

	/** Invariant check: returns true iff no station holds >1 NPC and no NPC holds >1 station. */
	bool VerifyZeroDoubleBooking() const;

	/** Finds a crew member's current assignment (nullptr if absent). */
	const FSpaceShipCrewMember* FindCrewMember(int32 InNpcId) const;

	/** Maps a V7 JSON station role string ("pilot", "gunner", "navigator", "engineer", "bunk", etc.) to duty & slot_kind. */
	static ESpaceShipCrewDuty ClassifyV7StationRole(
		const FString& InRoleStr,
		const FString& InNameStr,
		FName& OutCanonicalSlotKind,
		bool& OutIsSeated,
		bool& OutIsPilotHelm);

	FName GetShipId() const { return ShipId; }
	FName GetDockedSiteKey() const { return DockedSiteKey; }
	int32 StationCount() const { return Stations.Num(); }
	int32 CrewCount() const { return Crew.Num(); }
	int32 OccupiedStationCount() const;
	const TArray<FSpaceShipStationSlot>& GetStations() const { return Stations; }
	const TArray<FSpaceShipCrewMember>& GetCrew() const { return Crew; }

private:
	int32 FindBestFreeStation(
		ESpaceShipCrewDuty InDesiredDuty,
		const TArray<ESpaceShipCrewDuty>& InFallbackDuties) const;
	void RefreshCrewWorldTargets();

	FName ShipId = NAME_None;
	FName DockedSiteKey = NAME_None;
	FTransform ShipWorldTransformCm = FTransform::Identity;
	ESpaceShipOperationalMode OperationalMode = ESpaceShipOperationalMode::DockedAtPad;
	bool bPlayerAtHelm = false;
	TArray<FSpaceShipStationSlot> Stations;
	TArray<FSpaceShipCrewMember> Crew;
};

/**
 * Spatial pose & contextual status supplied per registered NPC each frame.
 */
struct SPACEGAME_API FSpaceLivingNpcRuntimePose
{
	FVector WorldLocationCm = FVector::ZeroVector;
	FVector ForwardWorld = FVector::ForwardVector;
	FVector PlanetUpWorld = FVector::UpVector;
	FName CurrentSlotKind = NAME_None;
	bool bIsSeated = false;
	bool bIsIdleOrSocializing = true;
	bool bAtVendorCounter = false;
};

/**
 * Unified per-NPC director output combining Time-of-Day Schedule, Social Conversation,
 * Vendor-Customer Loop, Ship Crew Roster, and Dynamic Gunfire Alert Reaction.
 */
struct SPACEGAME_API FSpaceNpcLivingDirectorOutput
{
	int32 NpcId = INDEX_NONE;
	FSpaceNpcScheduleBlockEval Schedule;
	FSpaceSocialCueOutput SocialCue;
	FSpaceCivilianAlertRecord Alert;

	bool bHasVendorSession = false;
	ESpaceVendorLoopPhase VendorPhase = ESpaceVendorLoopPhase::Approaching;

	bool bHasShipDuty = false;
	FName AssignedShipId = NAME_None;
	ESpaceShipCrewDuty ShipDuty = ESpaceShipCrewDuty::PreflightDeckCheck;
	FName ShipStationName = NAME_None;
	FVector ShipTargetWorldCm = FVector::ZeroVector;

	/** Highest-priority resolved animation & behavioral cues for SpaceAnimInstance & SpaceMetaHuman. */
	ESpaceLocomotionOverlay ResolvedOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float ResolvedSpeedCmPerSec = 135.0f;
	ESpaceConversationMood ResolvedMood = ESpaceConversationMood::Neutral;
	ESpaceConversationGesture ResolvedGesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights ResolvedFacialWeights;
	FVector ResolvedLookAtWorldCm = FVector::ZeroVector;
	bool bHasLookAtTarget = false;
	bool bIsSpeaking = false;
	bool bIsCrouching = false;
	float DesiredFacingYawDeg = 0.0f;
	FName ResolvedSlotKind = NAME_None;
	FName ResolvedHeldProp = NAME_None;
};

/**
 * Standalone, modular, zero-UObject Living World Director orchestrating:
 *   1. Smooth 24-hour Time-of-Day Schedule Blocks (Morning Commute/Cafe -> Midday Work Shift ->
 *      Evening Diner/Tea Lounge/Plaza Socialize -> Night Rest/Bunk Sleep) with per-NPC jitter.
 *   2. Synchronized 2-NPC Social Conversations within 1.3-2.4 m with exact facing yaw, ergonomic
 *      eye-gaze targets, Talking->Listening->Nodding->Gesturing turn-taking, and RigLogic cues.
 *   3. Vendor-Customer counter loops across market stalls, kitchen counters, and cantina bars.
 *   4. Unified V7 Ship Crew Deck Rosters with zero double-booking across docked & in-flight hulls.
 *   5. Dynamic Gunfire/Threat Civilian Reactions (Calm -> Startled -> DuckAndCower -> FleeToSafeZone)
 *      with automatic calm-down cooldown and schedule resumption once combat ends.
 */
class SPACEGAME_API FSpaceNpcLivingDirector
{
public:
	static constexpr float DefaultSocialPairCooldownSec = 15.0f;
	static constexpr float DefaultVendorCooldownSec = 20.0f;
	static constexpr float BlockTransitionWindowHours = 0.25f;
	static constexpr float DefaultGunfireAlertRadiusM = 28.0f;

	FSpaceNpcLivingDirector() = default;

	/** Resets all registered NPCs, sessions, alerts, anchors, and ship rosters. */
	void Reset();

	// -------------------------------------------------------------------------
	// 1. Time-of-Day Schedule Blocks & Registration
	// -------------------------------------------------------------------------

	/** Builds a canonical 4-block daily schedule profile with deterministic per-NPC solar jitter. */
	static FSpaceNpcDailyScheduleProfile MakeDailyScheduleProfile(
		int32 InNpcId,
		ESpaceNpcRole InCivilianRole,
		ESpaceLivingDutyRole InDutyRole = ESpaceLivingDutyRole::Civilian,
		FName InAssignedShipId = NAME_None);

	/** Evaluates an NPC's time-of-day schedule block at local planet solar time (0..24h). */
	FSpaceNpcScheduleBlockEval EvaluateScheduleBlock(
		const FSpaceNpcDailyScheduleProfile& InProfile,
		double InLocalSolarHour) const;

	/** Registers an NPC into the Living World Director (updates profile if NpcId already exists). */
	void RegisterNpc(
		const FSpaceNpcDailyScheduleProfile& InProfile,
		const FSpaceLivingNpcRuntimePose& InInitialPose);

	/** Unregisters an NPC and cleanly releases any social pair, vendor session, or alert state. */
	bool UnregisterNpc(int32 InNpcId);

	/** Updates live world pose & slot state for a registered NPC. */
	bool UpdateNpcPose(int32 InNpcId, const FSpaceLivingNpcRuntimePose& InPose);

	/** Registers a cover/booth anchor usable by DuckAndCower reactions. Returns AnchorId. */
	int32 RegisterCoverAnchor(
		const FVector& InWorldLocationCm,
		const FVector& InCoverNormalWorld,
		FName InSourceSlotKind,
		bool bInLowCoverCrouch = true);

	/** Registers a safe zone anchor usable by FleeToSafeZone reactions. Returns SafeZoneId. */
	int32 RegisterSafeZone(
		FName InLabel,
		const FVector& InWorldLocationCm,
		float InSafeRadiusCm = 400.0f);

	// -------------------------------------------------------------------------
	// 2. Synchronized 2-NPC Social Conversations & Vendor-Customer Loops
	// -------------------------------------------------------------------------

	/**
	 * Attempts to pair two registered idle/cafe/plaza NPCs within [1.3 m, 2.4 m].
	 * Returns SessionId (> 0) on success or INDEX_NONE if ineligible or out of distance bounds.
	 */
	int32 TryStartSocialPair(
		int32 InNpcAId,
		int32 InNpcBId,
		ESpaceConversationMood InMood = ESpaceConversationMood::Neutral,
		FName InAnchorSlotKind = NAME_None,
		bool bInSeated = false);

	/** Automatically discovers and pairs eligible idle/cafe/plaza NPCs within [1.3 m, 2.4 m]. */
	int32 AutoPairSocialConversations();

	/** Ends an active 2-NPC social conversation session and applies cooldown. */
	bool EndSocialPair(int32 InSessionId);

	/** Looks up the active social pair session containing InNpcId (nullptr if none). */
	const FSpaceSocialPairSession* FindSocialPairForNpc(int32 InNpcId) const;

	/** Attempts to pair a registered Vendor and Customer into a counter transaction loop. */
	int32 TryStartVendorCustomerLoop(int32 InVendorNpcId, int32 InCustomerNpcId, FName InCounterSlotKind);

	/** Automatically pairs idle Customers near active Vendors within counter range. */
	int32 AutoPairVendorCustomerLoops();

	// -------------------------------------------------------------------------
	// 3. V7 Ship Crew Deck Rosters
	// -------------------------------------------------------------------------

	/** Registers or replaces a V7 ship crew deck roster by ShipId. */
	FSpaceShipCrewRoster& RegisterShipRoster(const FSpaceShipCrewRoster& InRoster);

	/** Finds a registered V7 ship crew roster (mutable or const). */
	FSpaceShipCrewRoster* FindShipRoster(FName InShipId);
	const FSpaceShipCrewRoster* FindShipRoster(FName InShipId) const;

	/** Removes a ship crew roster cleanly. */
	bool UnregisterShipRoster(FName InShipId);

	// -------------------------------------------------------------------------
	// 4. Dynamic Gunfire / Threat Civilian Reactions
	// -------------------------------------------------------------------------

	/**
	 * Broadcasts a gunfire or combat threat pulse at InThreatWorldCm within InAlertRadiusM.
	 * Affected Calm civilians enter Startled (turning head toward gunshot), active social/vendor
	 * sessions break immediately, and close threats escalate DuckAndCower -> FleeToSafeZone.
	 * Returns the number of civilians alerted.
	 */
	int32 NotifyGunfireEvent(
		const FVector& InThreatWorldCm,
		float InAlertRadiusM = DefaultGunfireAlertRadiusM,
		float InSeverity01 = 1.0f);

	/** Returns the live alert state for a registered civilian (Calm if unknown). */
	ESpaceCivilianAlertState GetNpcAlertState(int32 InNpcId) const;

	/** Copies the full alert record for a registered civilian. */
	bool GetNpcAlertRecord(int32 InNpcId, FSpaceCivilianAlertRecord& OutRecord) const;

	// -------------------------------------------------------------------------
	// 5. Simulation Step & SpaceAnimInstance / SpaceMetaHuman Bridge Output
	// -------------------------------------------------------------------------

	/**
	 * Advances all Living World subsystems smoothly by InDeltaSeconds at InLocalPlanetSolarHour (0..24h).
	 */
	void Tick(float InDeltaSeconds, double InLocalPlanetSolarHour);

	/** Copies the unified director output for InNpcId (false if NpcId is not registered). */
	bool GetNpcOutput(int32 InNpcId, FSpaceNpcLivingDirectorOutput& OutOutput) const;

	/**
	 * Applies this director's resolved mood, gesture, RigLogic facial weights, eye-gaze LookAt,
	 * speaking flag, overlay, and crouch state directly onto USpaceAnimInstance::Bridge.
	 */
	bool ApplyToAnimBridge(int32 InNpcId, FSpaceNpcAnimBridgeState& InOutBridge) const;

	/** Computes exact tangent-plane facing yaw (degrees) from InFromWorldCm toward InToWorldCm. */
	static float ComputeTangentFacingYawDeg(
		const FVector& InFromWorldCm,
		const FVector& InToWorldCm,
		const FVector& InPlanetUpWorld,
		FVector& OutFacingDirWorld);

	/** Stable FName labels for diagnostics and telemetry. */
	static FName SchedulePhaseToName(ESpaceDailySchedulePhase InPhase);
	static FName TurnPhaseToName(ESpaceSocialTurnPhase InPhase);
	static FName AlertStateToName(ESpaceCivilianAlertState InState);
	static FName ShipCrewDutyToName(ESpaceShipCrewDuty InDuty);

	int32 RegisteredNpcCount() const { return NpcRecords.Num(); }
	int32 ActiveSocialPairCount() const { return SocialPairs.Num(); }
	int32 ActiveVendorSessionCount() const { return VendorSessions.Num(); }
	int32 ShipRosterCount() const { return ShipRosters.Num(); }
	double GetSimTimeSec() const { return SimTimeSec; }
	double GetLastLocalSolarHour() const { return LastLocalSolarHour; }
	const TArray<FSpaceSocialPairSession>& GetActiveSocialPairs() const { return SocialPairs; }
	const TArray<FSpaceVendorCustomerSession>& GetActiveVendorSessions() const { return VendorSessions; }
	const TMap<FName, FSpaceShipCrewRoster>& GetShipRosters() const { return ShipRosters; }

private:
	struct FNpcRecord
	{
		FSpaceNpcDailyScheduleProfile Profile;
		FSpaceLivingNpcRuntimePose Pose;
		double ScheduleDueSec = -1.;
		FSpaceCivilianAlertRecord AlertRecord;
		double SocialCooldownUntilSec = -1.0e9;
		double VendorCooldownUntilSec = -1.0e9;
		FSpaceNpcLivingDirectorOutput CachedOutput;
	};

	void TickAlertStates(float InDeltaSeconds);
	void TickSocialPairs(float InDeltaSeconds);
	void TickVendorSessions(float InDeltaSeconds);
	void RebuildCachedOutputs();
	void CancelSocialAndVendorForNpc(int32 InNpcId, bool bInApplyCooldown);
	const FSpaceCoverRefugeAnchor* FindBestCoverForNpc(
		const FVector& InNpcWorldCm,
		const FVector& InThreatWorldCm) const;
	const FSpaceSafeZoneAnchor* FindBestSafeZoneForNpc(
		const FVector& InNpcWorldCm,
		const FVector& InThreatWorldCm) const;
	bool IsNpcEligibleForSocialPair(const FNpcRecord& InRecord) const;

	FSpaceNpcDailySchedule CircadianSchedule;
	TMap<int32, FNpcRecord> NpcRecords;
	TArray<FSpaceSocialPairSession> SocialPairs;
	TMap<int32, int32> NpcIdToSocialSessionId;
	TArray<FSpaceVendorCustomerSession> VendorSessions;
	TMap<int32, int32> NpcIdToVendorSessionId;
	TArray<FSpaceCoverRefugeAnchor> CoverAnchors;
	TArray<FSpaceSafeZoneAnchor> SafeZones;
	TMap<FName, FSpaceShipCrewRoster> ShipRosters;

	double SimTimeSec = 0.0;
	double LastLocalSolarHour = 12.0;
	int32 NextSocialSessionId = 1;
	int32 NextVendorSessionId = 1;
	int32 NextCoverAnchorId = 1;
	int32 NextSafeZoneId = 1;
};
