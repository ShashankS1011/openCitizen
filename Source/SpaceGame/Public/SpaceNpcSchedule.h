#pragma once

#include "CoreMinimal.h"

/**
 * Canonical Smart-Object slot_kind and prop family identifiers matching
 * Content/Animation/SmartObjects/prop_interaction_registry.json (zero coupling to
 * SpaceSmartObjectRegistry.h; pure POD FName contracts).
 */
namespace SpaceNpcSlotIds
{
	// --- Exact 15 prop slot_kind strings from prop_interaction_registry.json ---
	SPACEGAME_API FName SitBarStoolHigh();       // "sit_bar_stool_high"
	SPACEGAME_API FName SitDinerBooth();         // "sit_diner_booth"
	SPACEGAME_API FName SitPlazaBench();         // "sit_plaza_bench"
	SPACEGAME_API FName SitOfficeChair();        // "sit_office_chair"
	SPACEGAME_API FName SitLoungeLow();          // "sit_lounge_low"
	SPACEGAME_API FName SitFloorCushion();       // "sit_floor_cushion"
	SPACEGAME_API FName SitTransitBench();       // "sit_transit_bench"
	SPACEGAME_API FName LieBunkSleep();          // "lie_bunk_sleep"
	SPACEGAME_API FName StandVendorCounter();    // "stand_vendor_counter"
	SPACEGAME_API FName StandKioskBrowse();      // "stand_kiosk_browse"
	SPACEGAME_API FName StandConsoleOperate();   // "stand_console_operate"
	SPACEGAME_API FName StandWorkbenchRepair();  // "stand_workbench_repair"
	SPACEGAME_API FName StandButtonPress();      // "stand_button_press"
	SPACEGAME_API FName StandCratePickupDrop();  // "stand_crate_pickup_drop"
	SPACEGAME_API FName StandElevatorRide();     // "stand_elevator_ride"

	// --- Extra 2 V7 ship station slot_kind strings ---
	SPACEGAME_API FName SitPilotHelm();          // "sit_pilot_helm"
	SPACEGAME_API FName SitEngineeringChair();   // "sit_engineering_chair"

	// --- Canonical prop family strings from prop_interaction_registry.json ---
	SPACEGAME_API FName FamilyBarCounter();      // "bar_counter"
	SPACEGAME_API FName FamilyDinerBooth();      // "diner_booth"
	SPACEGAME_API FName FamilyPlazaBench();      // "plaza_bench"
	SPACEGAME_API FName FamilyOfficeChair();     // "office_chair"
	SPACEGAME_API FName FamilyWorkstationDesk(); // "workstation_desk"
	SPACEGAME_API FName FamilyWorkbench();       // "workbench"
	SPACEGAME_API FName FamilyConsolePanel();    // "console_panel"
	SPACEGAME_API FName FamilyMarketStall();     // "market_stall"
	SPACEGAME_API FName FamilyHoloKiosk();       // "holo_kiosk"
	SPACEGAME_API FName FamilyDoorIntercom();    // "door_intercom"
	SPACEGAME_API FName FamilyCargoCrate();      // "cargo_crate"
	SPACEGAME_API FName FamilyFloorCushions();   // "floor_cushions"
	SPACEGAME_API FName FamilyTransitVehicle();  // "transit_vehicle"
	SPACEGAME_API FName FamilyElevatorCab();     // "elevator_cab"
	SPACEGAME_API FName FamilyDiningTable();     // "dining_table"
	SPACEGAME_API FName FamilyLoungeSeating();   // "lounge_seating"
	SPACEGAME_API FName FamilyVendingKiosk();    // "vending_kiosk"
	SPACEGAME_API FName FamilyCommBooth();       // "comm_booth"
	SPACEGAME_API FName FamilyTicketKiosk();     // "ticket_kiosk"
	SPACEGAME_API FName FamilyTransitBench();    // "transit_bench"
	SPACEGAME_API FName FamilyConferenceTable(); // "conference_table"
	SPACEGAME_API FName FamilyKitchenCounter();  // "kitchen_counter"
	SPACEGAME_API FName FamilyCrewBunk();        // "crew_bunk"
	SPACEGAME_API FName FamilyMedbayBed();       // "medbay_bed"

	/** Exact 15 prop slot_kind FNames from prop_interaction_registry.json. */
	SPACEGAME_API const TArray<FName>& AllPropSlotKinds();

	/** All 17 slot_kind FNames (15 prop + 2 V7 ship station slot_kinds). */
	SPACEGAME_API const TArray<FName>& AllSlotKinds();

	/** All 24 prop family FNames from prop_interaction_registry.json. */
	SPACEGAME_API const TArray<FName>& AllPropFamilies();

	/** True when InSlotKind matches one of the 15 prop slot_kind strings. */
	SPACEGAME_API bool IsCanonicalPropSlotKind(FName InSlotKind);

	/** True when InSlotKind matches any of the 17 prop or ship slot_kind strings. */
	SPACEGAME_API bool IsCanonicalSlotKind(FName InSlotKind);

	/** True when InFamily matches one of the 24 prop family strings. */
	SPACEGAME_API bool IsCanonicalPropFamily(FName InFamily);

	/** Resolves a prop family name (e.g., "diner_booth") into its canonical slot_kind ("sit_diner_booth"). */
	SPACEGAME_API FName SlotKindForPropFamily(FName InFamily, bool bStaffOperator = false);

	/** Resolves a canonical slot_kind (e.g., "sit_diner_booth") into its primary prop family ("diner_booth"). */
	SPACEGAME_API FName PrimaryPropFamilyForSlotKind(FName InSlotKind);

	/** True when the slot_kind or prop family supports paired seated conversations. */
	SPACEGAME_API bool IsPairedConversationAnchor(FName InSlotKindOrFamily);
}

/**
 * World district / settlement archetype governing venue and prop-family flavor.
 */
enum class ESpaceNpcRegion : uint8
{
	PortMeridian = 0,
	MosKarran,
	Outpost,
};

/**
 * 14 authentic civilian roles spanning Port Meridian (8), Mos Karran (4), and Outposts (2).
 */
enum class ESpaceNpcRole : uint8
{
	// Port Meridian (8)
	CivicOfficial = 0,
	CorporateAnalyst,
	MarketVendor,
	IndustrialTech,
	DockWorker,
	UnderworldFixer,
	TransitCommuter,
	CantinaPatron,

	// Mos Karran (4)
	SoukMerchant,
	SalvageTinker,
	DesertCantinaRegular,
	HomesteadResident,

	// Planetary Outposts (2)
	BaseEngineer,
	CargoHandler,

	Count,
};

/**
 * High-level civilian daily activity resolved continuously from 24-hour circadian time.
 */
enum class ESpaceNpcActivity : uint8
{
	Commute = 0,
	Work,
	EatDrink,
	Socialize,
	BrowseShop,
	CarryCargo,
	InspectTerminal,
	SitRest,
	RideTransit,
	RideElevator,
	Patrol,

	Count,
};

/**
 * Coordinated emotional mood for seated and standing multi-NPC social conversations.
 */
enum class ESpaceConversationMood : uint8
{
	Neutral = 0,
	Cheerful,
	Defensive,
	Angry,

	Count,
};

/**
 * Turn-taking speaker and listener gesture track identifiers for MetaHuman upper-body animation.
 */
enum class ESpaceConversationGesture : uint8
{
	IdleListen = 0,
	NodAgree,
	ExplainHands,
	LaughCheerful,
	CrossArmsDefensive,
	PointArgumentAngry,
	SipDrink,
	EatBite,
	CheckDatapad,

	Count,
};

/**
 * Spatial formation of a 2-3 NPC social conversation cluster.
 */
enum class ESpaceConversationFormation : uint8
{
	Standing = 0,
	Seated,
};

/**
 * Lifecycle state of an active social conversation group.
 */
enum class ESpaceConversationGroupState : uint8
{
	Active = 0,
	YieldingToPlayer,
	Disbanded,
};

/**
 * 16 MetaHuman GASP Motion Matching / Control Rig IK locomotion, prop-carry, seated, and combat overlays.
 */
enum class ESpaceLocomotionOverlay : uint8
{
	RelaxedWalk = 0,
	BriskWalk,
	Jog,
	CarryCargoCrateTwoHand,
	HoldDrinkGlass,
	ArmedPatrolRifleLow,
	ArmedAimRifle,
	CombatCoverLow,
	CombatCoverHigh,
	HandToHandGuard,
	SeatedPilotPrimary,
	SeatedEngineeringSecondary,
	SeatedBarDrink,
	SeatedDinerEat,
	SeatedTransitIdle,
	OperateWallPanel,

	Count,
};

/**
 * Armed readiness input for locomotion & combat stance layer resolution.
 */
enum class ESpaceNpcArmedState : uint8
{
	Unarmed = 0,
	RifleLowReady,
	RifleAiming,
	HandToHand,
};

/**
 * Tactical cover posture input for locomotion & combat stance layer resolution.
 */
enum class ESpaceNpcCoverState : uint8
{
	None = 0,
	LowCover,
	HighCover,
};

/**
 * Deterministic per-NPC personality profile preventing robotic crowd lockstep.
 */
struct SPACEGAME_API FSpaceNpcPersonality
{
	/** Shift start/end offset in hours, strictly bounded in [-0.75, +0.75]. */
	float ShiftOffsetHours = 0.0f;

	/** Target Smart-Object dwell duration in seconds, strictly bounded in [20.0, 90.0]. */
	float DwellDurationSec = 45.0f;

	/** Normalized venue propensities [0..1] used to rank bar / diner / plaza / kiosk slots. */
	float BarPropensity = 0.5f;
	float DinerPropensity = 0.5f;
	float PlazaPropensity = 0.5f;
	float KioskPropensity = 0.5f;

	/** Social cluster affinity [0..1] and gait urgency bias [0..1]. */
	float Sociability = 0.5f;
	float PaceBias = 0.5f;

	/** Sub-block errand cycle phase offset in [0..1) so identical roles diversify naturally. */
	float ErrandPhaseOffset01 = 0.0f;

	/** Default baseline conversational mood bias. */
	ESpaceConversationMood BaselineMood = ESpaceConversationMood::Neutral;
};

/**
 * Lightweight immutable civilian identity + personality descriptor for schedule evaluation.
 */
struct SPACEGAME_API FSpaceNpcProfile
{
	int32 NpcId = INDEX_NONE;
	ESpaceNpcRole Role = ESpaceNpcRole::TransitCommuter;
	FSpaceNpcPersonality Personality;
};

/**
 * Resolved circadian schedule decision, prioritized Smart-Object preferences, and animation hints.
 */
struct SPACEGAME_API FSpaceNpcScheduleDecision
{
	int32 NpcId = INDEX_NONE;
	ESpaceNpcRole Role = ESpaceNpcRole::TransitCommuter;
	ESpaceNpcRegion Region = ESpaceNpcRegion::PortMeridian;
	double EffectiveLocalHour = 12.0;
	ESpaceNpcActivity Activity = ESpaceNpcActivity::SitRest;

	/** True during overnight rest windows (prioritizes lie_bunk_sleep / crew_bunk). */
	bool bOvernightRest = false;

	/** True when this activity prefers paired seated social slots (booths, bars, benches, cushions). */
	bool bPrefersPairedSocialSlot = false;

	/** Target dwell duration at the claimed Smart-Object slot [20..90 s]. */
	float DwellDurationSec = 45.0f;

	/** Normalized progress [0..1] inside the active schedule block. */
	float BlockProgress01 = 0.0f;

	/** Suggested locomotion/interaction overlay & movement speed cap for GASP Motion Matching. */
	ESpaceLocomotionOverlay SuggestedOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float TargetSpeedCmPerSec = 135.0f;

	/** Optional held prop asset ID matching prop_interaction_registry.json held_prop_pool (or NAME_None). */
	FName SuggestedHeldProp = NAME_None;

	/** Prioritized canonical slot_kind IDs (e.g. sit_diner_booth, stand_crate_pickup_drop). */
	TArray<FName> PreferredSlotKinds;

	/** Prioritized canonical prop family IDs (e.g. diner_booth, bar_counter, plaza_bench). */
	TArray<FName> PreferredPropFamilies;
};

/**
 * MetaHuman RigLogic facial blend weights and conversational posture openness, all strictly in [0..1].
 */
struct SPACEGAME_API FSpaceConversationFacialWeights
{
	float Smile = 0.0f;
	float BrowFurrow = 0.0f;
	float JawTalk = 0.0f;
	float HeadNod = 0.0f;
	float PostureOpenness = 0.5f;
	float Laugh = 0.0f; // out loud: the mouth open and the eyes narrow, whatever else they feel
	float Pain = 0.0f; // hurt: the eyes screwed up and the teeth shown, in waves
};

/**
 * Live per-member conversational turn, gesture, and RigLogic facial state inside a cluster.
 */
struct SPACEGAME_API FSpaceConversationMemberState
{
	int32 NpcId = INDEX_NONE;
	bool bIsSpeaking = false;
	bool bYieldingToPlayer = false;
	int32 TurnsSpoken = 0;
	ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights FacialWeights;
};

/**
 * Active 2-3 NPC seated or standing social conversation cluster.
 */
struct SPACEGAME_API FSpaceConversationGroup
{
	int32 GroupId = INDEX_NONE;
	ESpaceConversationFormation Formation = ESpaceConversationFormation::Standing;
	ESpaceConversationGroupState State = ESpaceConversationGroupState::Active;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;

	/** Canonical slot_kind (e.g. sit_diner_booth) or prop family (e.g. diner_booth) for seated clusters. */
	FName AnchorSlotKind = NAME_None;
	FName AnchorPropFamily = NAME_None;

	FVector AnchorWorldCm = FVector::ZeroVector;
	FVector PlayerFocusWorldCm = FVector::ZeroVector;

	int32 ActiveSpeakerIndex = 0;
	int32 CompletedTurnCount = 0;
	float TurnElapsedSec = 0.0f;
	float CurrentTurnDurationSec = 5.0f;
	float GroupElapsedSec = 0.0f;
	float YieldElapsedSec = 0.0f;
	uint32 TurnSeed = 1u;

	TArray<FSpaceConversationMemberState> Members;
};

/**
 * Spatial clustering candidate passed to FSpaceConversationDirector::FormGroupsFromCandidates().
 */
struct SPACEGAME_API FSpaceConversationCandidate
{
	int32 NpcId = INDEX_NONE;
	FVector WorldLocationCm = FVector::ZeroVector;
	bool bIsSeated = false;
	int32 AnchorPropInstanceId = INDEX_NONE;
	FName SlotKindOrFamily = NAME_None;
	ESpaceConversationMood PreferredMood = ESpaceConversationMood::Neutral;
};

/**
 * Input context for resolving the active MetaHuman GASP Motion Matching / IK Rig animation layer.
 */
struct SPACEGAME_API FSpaceLocomotionContext
{
	ESpaceNpcActivity Activity = ESpaceNpcActivity::SitRest;
	FName ActiveSlotKind = NAME_None;
	bool bInActiveSlot = false;
	bool bCarryingCargoCrate = false;
	bool bHoldingDrink = false;
	bool bHurrying = false;
	bool bSprintingOrJogging = false;
	float Urgency01 = 0.0f;
	ESpaceNpcArmedState ArmedState = ESpaceNpcArmedState::Unarmed;
	ESpaceNpcCoverState CoverState = ESpaceNpcCoverState::None;
};

/**
 * Resolved GASP Motion Matching / Control Rig IK locomotion layer parameters.
 */
struct SPACEGAME_API FSpaceLocomotionLayerSpec
{
	ESpaceLocomotionOverlay Overlay = ESpaceLocomotionOverlay::RelaxedWalk;
	float MaxSpeedCmPerSec = 135.0f;
	float MaxAccelCmPerSec2 = 420.0f;
	float TurnRateDegPerSec = 240.0f;
	float InertializationBlendSec = 0.22f;
	bool bIsSeated = false;
	bool bIsStationaryInteraction = false;
	bool bUseUpperBodyOverlay = false;
	bool bRequiresLeftHandIK = false;
	bool bRequiresRightHandIK = false;
	bool bAllowTurnInPlace = true;
	bool bAllowFootLockIK = true;
	FName PoseSearchDatabaseTag = NAME_None;
};

/**
 * Rich 24-hour circadian civilian daily routine director across Port Meridian, Mos Karran,
 * and planetary outposts. Pure value-oriented simulation with zero UObject overhead.
 */
class SPACEGAME_API FSpaceNpcDailySchedule
{
public:
	static constexpr float MinShiftOffsetHours = -0.75f;
	static constexpr float MaxShiftOffsetHours = 0.75f;
	static constexpr float MinDwellDurationSec = 20.0f;
	static constexpr float MaxDwellDurationSec = 90.0f;

	FSpaceNpcDailySchedule() = default;

	/** Wraps any finite hour value cleanly into [0.0, 24.0). Non-finite values default to 12.0. */
	static double NormalizeTimeOfDayHours(double InHours);

	/** Returns the settlement region associated with InRole. */
	static ESpaceNpcRegion GetRoleRegion(ESpaceNpcRole InRole);

	/** Stable FName label for a civilian role (e.g. "CivicOfficial"). */
	static FName RoleToName(ESpaceNpcRole InRole);

	/** Parses a role name or SpaceNpcLife alias (e.g. "trader", "scrapper", "CivicOfficial"). */
	static bool RoleFromName(FName InName, ESpaceNpcRole& OutRole);

	/** Stable FName label for a civilian activity (e.g. "EatDrink"). */
	static FName ActivityToName(ESpaceNpcActivity InActivity);

	/** Builds a deterministic personality profile for (InNpcId, InRole). */
	static FSpaceNpcPersonality MakeDeterministicPersonality(int32 InNpcId, ESpaceNpcRole InRole);

	/** Builds a complete civilian profile with deterministic personality traits. */
	static FSpaceNpcProfile MakeProfile(int32 InNpcId, ESpaceNpcRole InRole);

	/** Evaluates a single civilian's active routine and prioritized Smart-Object preferences into OutDecision (zero alloc on reuse). */
	void EvaluateNpc(
		const FSpaceNpcProfile& InProfile,
		double InTimeOfDayHours,
		FSpaceNpcScheduleDecision& OutDecision) const;

	/** Convenience overload returning a new FSpaceNpcScheduleDecision by value. */
	FSpaceNpcScheduleDecision EvaluateNpc(
		const FSpaceNpcProfile& InProfile,
		double InTimeOfDayHours) const;

	/** Evaluates an entire civilian population into InOutDecisions (reuses capacity for < 1 ms @ 500 NPCs). */
	void StepPopulation(
		const TArray<FSpaceNpcProfile>& InProfiles,
		double InTimeOfDayHours,
		TArray<FSpaceNpcScheduleDecision>& InOutDecisions) const;

	/** Returns the calibrated GASP Motion Matching / IK Rig layer spec for a specific overlay enum. */
	static FSpaceLocomotionLayerSpec GetLocomotionLayerSpec(ESpaceLocomotionOverlay InOverlay);

	/** Resolves the target locomotion/prop-carry/combat overlay from runtime context. */
	static ESpaceLocomotionOverlay ResolveLocomotionOverlay(const FSpaceLocomotionContext& InContext);

	/** Resolves both the overlay and full speed/IK layer specification in one call. */
	static FSpaceLocomotionLayerSpec ResolveLocomotionLayer(const FSpaceLocomotionContext& InContext);
};

/**
 * Seated & standing 2-3 NPC social conversation cluster, mood, turn-taking gesture,
 * and MetaHuman RigLogic facial blend director.
 */
class SPACEGAME_API FSpaceConversationDirector
{
public:
	static constexpr int32 MinGroupSize = 2;
	static constexpr int32 MaxGroupSize = 3;
	static constexpr float MinTurnDurationSec = 3.5f;
	static constexpr float MaxTurnDurationSec = 7.5f;
	static constexpr float YieldFadeDurationSec = 0.40f;

	FSpaceConversationDirector() = default;

	/** Clears all active conversation groups and resets group ID counter. */
	void Reset();

	/**
	 * Creates a 2-3 NPC seated or standing conversation cluster with coordinated mood and turn-taking.
	 * Returns GroupId (> 0) on success, or INDEX_NONE if inputs are invalid (size not in 2..3, duplicate IDs,
	 * or seated anchor does not support paired conversations).
	 */
	int32 CreateGroup(
		const TArray<int32>& InMemberNpcIds,
		ESpaceConversationFormation InFormation,
		FName InAnchorSlotKindOrFamily,
		ESpaceConversationMood InMood,
		const FVector& InAnchorWorldCm = FVector::ZeroVector,
		uint32 InDeterministicSeed = 0u);

	/**
	 * Automatically clusters eligible seated (paired prop instance) and standing nearby candidates
	 * into 2-3 NPC conversation groups. Returns the number of newly created groups.
	 */
	int32 FormGroupsFromCandidates(
		const TArray<FSpaceConversationCandidate>& InCandidates,
		float InMaxStandingPairRadiusCm = 450.0f,
		uint32 InDeterministicSeed = 0u);

	/** Advances turn timers, cycles speakers smoothly every 3.5..7.5 s, and updates gestures + RigLogic weights. */
	void Tick(float InDeltaSeconds);

	/** Gracefully yields a conversation group when the player approaches or interacts. */
	bool InterruptForPlayer(int32 InGroupId, const FVector& InPlayerWorldCm = FVector::ZeroVector);

	/** Resumes a previously player-yielded group back into active turn-taking. */
	bool ResumeAfterPlayer(int32 InGroupId);

	/** Disbands and removes a conversation group. */
	bool DisbandGroup(int32 InGroupId);

	/** Removes an NPC from its current group (disbanding the group if fewer than 2 members remain). */
	bool RemoveNpcFromGroup(int32 InNpcId);

	/** Looks up a live group by GroupId (nullptr if absent). */
	const FSpaceConversationGroup* FindGroup(int32 InGroupId) const;

	/** Looks up the active group containing InNpcId (nullptr if NPC is not in a group). */
	const FSpaceConversationGroup* FindGroupForNpc(int32 InNpcId) const;

	/** Copies the latest member state (gesture + RigLogic facial weights) for InNpcId. */
	bool GetMemberState(int32 InNpcId, FSpaceConversationMemberState& OutState) const;

	/** Evaluates MetaHuman RigLogic facial blend weights [0..1] for any mood/speaker/gesture combination. */
	static FSpaceConversationFacialWeights EvaluateFacialWeights(
		ESpaceConversationMood InMood,
		bool bInIsSpeaking,
		ESpaceConversationGesture InGesture,
		float InPhaseSeconds,
		bool bInYieldingToPlayer = false,
		float InTurnBlendAlpha = 1.0f);

	/** Stable FName label for a conversation mood ("Neutral", "Cheerful", "Defensive", "Angry"). */
	static FName MoodToName(ESpaceConversationMood InMood);

	/** Parses a conversation mood string ("Neutral", "Cheerful", "Defensive", "Angry"). */
	static bool MoodFromName(FName InName, ESpaceConversationMood& OutMood);

	int32 ActiveGroupCount() const { return Groups.Num(); }
	const TArray<FSpaceConversationGroup>& GetGroups() const { return Groups; }

private:
	static float ComputeTurnDurationSec(uint32& InOutSeed);
	static ESpaceConversationGesture PickSpeakerGesture(
		ESpaceConversationMood InMood,
		ESpaceConversationFormation InFormation,
		FName InAnchorSlotKind,
		uint32 InTurnHash);
	static ESpaceConversationGesture PickListenerGesture(
		ESpaceConversationMood InMood,
		ESpaceConversationFormation InFormation,
		FName InAnchorSlotKind,
		uint32 InListenerHash);
	static void RefreshGroupExpressions(FSpaceConversationGroup& InOutGroup);

	TArray<FSpaceConversationGroup> Groups;
	TMap<int32, int32> GroupIdToIndex;
	TMap<int32, int32> NpcIdToGroupId;
	int32 NextGroupId = 1;
};

// =============================================================================
// Phase B VS3: Living Civilian Micro-Behaviors, Crowd Social Micro-Encounters,
// Player Gaze/Greeting & Gunfire/Starship-Wash Reactions
// =============================================================================

/**
 * Civilian role bucket governing subtle player-proximity gaze tracking & counter greeting pulses.
 */
enum class ESpaceCivilianAwarenessRole : uint8
{
	None = 0,
	Shopkeeper,
	Bartender,
	BenchSitter,
	StandingPatron,
};

/**
 * Dynamic civilian threat/alert emotional reaction mood (preserves locked 4-mood ESpaceConversationMood).
 */
enum class ESpaceCivilianReactionMood : uint8
{
	Calm = 0,
	Alert,
	Fearful,
};

/**
 * Civilian defensive / evasive movement response to gunfire or starship landing thruster wash.
 */
enum class ESpaceCivilianHazardAction : uint8
{
	None = 0,
	DuckCover,
	BriskScatter,
	SprintScatter,
};

/**
 * Subtle standing idle micro-fidget variety eliminating frozen-mannequin pedestrians.
 */
enum class ESpaceIdleMicroFidget : uint8
{
	CheckDatapadWrist = 0,
	WeightShift,
	GlanceSkyShips,
	RelaxedCounterLean,

	Count,
};

/**
 * Passing pedestrian snapshot supplied to FSpaceCivilianMicroBehaviorDirector social micro-encounter pairing.
 */
struct SPACEGAME_API FSpacePedestrianEncounterCandidate
{
	int32 NpcId = INDEX_NONE;
	FVector WorldLocationCm = FVector::ZeroVector;
	FVector EyeWorldCm = FVector::ZeroVector;
	FVector ForwardWorld = FVector::ForwardVector;
	FVector PlanetUpWorld = FVector::UpVector;
	ESpaceNpcActivity Activity = ESpaceNpcActivity::Commute;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	bool bIsWalking = false;
	bool bInSmartObjectSlot = false;
	bool bIsSeated = false;
	bool bOvernightRest = false;
	bool bInConversation = false;
};

/**
 * Live 2-pedestrian passing social micro-encounter state (2.5-5.5 s, CivilianSocial DB routed).
 */
struct SPACEGAME_API FSpaceSocialMicroEncounter
{
	int32 EncounterId = INDEX_NONE;
	int32 NpcAId = INDEX_NONE;
	int32 NpcBId = INDEX_NONE;
	FVector NpcALocationCm = FVector::ZeroVector;
	FVector NpcBLocationCm = FVector::ZeroVector;
	FVector NpcAEyeWorldCm = FVector::ZeroVector;
	FVector NpcBEyeWorldCm = FVector::ZeroVector;
	FVector PlanetUpWorld = FVector::UpVector;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	float DurationSec = 3.5f;
	float ElapsedSec = 0.0f;
	int32 SpeakerIndex = 0;
	uint32 EncounterSeed = 1u;
	FName PoseSearchDatabaseTag = NAME_None;
	FString PoseSearchDatabasePath;
};

/**
 * Per-NPC view of an active passing social micro-encounter for driving SpaceNpcLife & USpaceAnimInstance::Bridge.
 */
struct SPACEGAME_API FSpaceSocialMicroEncounterView
{
	bool bActive = false;
	int32 EncounterId = INDEX_NONE;
	int32 PartnerNpcId = INDEX_NONE;
	FVector PartnerLocationCm = FVector::ZeroVector;
	FVector LookAtPartnerEyeWorldCm = FVector::ZeroVector;
	FVector FacingTowardPartnerWorld = FVector::ForwardVector;
	bool bIsSpeaking = false;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights FacialWeights;
	FName PoseSearchDatabaseTag = NAME_None;
	FString PoseSearchDatabasePath;
	float ElapsedSec = 0.0f;
	float RemainingSec = 0.0f;
	float DurationSec = 0.0f;
};

/**
 * Input context for evaluating player-proximity gaze tracking and vendor/bar counter greeting pulses.
 */
struct SPACEGAME_API FSpacePlayerAwarenessInput
{
	int32 NpcId = INDEX_NONE;
	ESpaceCivilianAwarenessRole AwarenessRole = ESpaceCivilianAwarenessRole::None;
	FVector NpcLocationCm = FVector::ZeroVector;
	FVector NpcForwardWorld = FVector::ForwardVector;
	FVector PlanetUpWorld = FVector::UpVector;
	FVector PlayerLocationCm = FVector::ZeroVector;
	FVector PlayerEyeWorldCm = FVector::ZeroVector;
	bool bPlayerPresent = false;
	bool bAtVendorOrBarCounter = false;
	bool bInHazardReaction = false;
	ESpaceConversationMood BaselineMood = ESpaceConversationMood::Neutral;
};

/**
 * Resolved gaze tracking & polite nod/greeting pulse output for shopkeepers, bartenders, sitters & standing patrons.
 */
struct SPACEGAME_API FSpacePlayerAwarenessResult
{
	bool bTrackPlayerGaze = false;
	bool bGreetingPulseActive = false;
	bool bGreetingJustTriggered = false;
	float DistanceToPlayerCm = 0.0f;
	float ForwardDot = 0.0f;
	float GreetingRemainingSec = 0.0f;
	FVector LookAtWorldCm = FVector::ZeroVector;
	ESpaceConversationMood EffectiveMood = ESpaceConversationMood::Neutral;
	ESpaceConversationGesture GreetingGesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights FacialWeights;
};

/**
 * Recorded world-event gunfire or starship landing thruster-wash hazard pulse.
 */
struct SPACEGAME_API FSpaceCivilianHazardPulse
{
	uint64 PulseId = 0ull;
	FVector OriginWorldCm = FVector::ZeroVector;
	float RadiusCm = 2200.0f;
	bool bIsGunfire = true;
	double IssuedWorldTimeSec = 0.0;
};

/**
 * Per-NPC active reaction state for gunfire (<= 22 m) and starship thruster wash (<= 16 m),
 * driving duck/scatter overlays (WalkBrisk / JogSprint / CombatCoverLow) and 12-20 s calm recovery.
 */
struct SPACEGAME_API FSpaceCivilianHazardReactionState
{
	bool bActive = false;
	bool bJustTriggered = false;
	bool bJustRecovered = false;
	bool bLastHazardWasGunfire = false;
	ESpaceCivilianReactionMood ReactionMood = ESpaceCivilianReactionMood::Calm;
	ESpaceCivilianHazardAction Action = ESpaceCivilianHazardAction::None;
	ESpaceLocomotionOverlay SuggestedOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
	FName PoseSearchDatabaseTag = NAME_None;
	FString PoseSearchDatabasePath;
	float TargetSpeedCmPerSec = 0.0f;
	bool bShouldCrouchDuck = false;
	bool bBreakCasualSmartSlot = false;
	FVector HazardOriginWorldCm = FVector::ZeroVector;
	FVector ScatterDirectionWorld = FVector::ZeroVector;
	FVector SuggestedScatterTargetWorldCm = FVector::ZeroVector;
	float CalmElapsedSec = 0.0f;
	float RecoveryDurationSec = 16.0f;
	uint64 LastProcessedPulseId = 0ull;
	ESpaceConversationMood RigLogicMappedMood = ESpaceConversationMood::Neutral;
	FSpaceConversationFacialWeights FacialWeights;
};

/**
 * Deterministic standing idle micro-fidget output routed through USpaceAnimInstance::Bridge.
 */
struct SPACEGAME_API FSpaceIdleMicroFidgetState
{
	ESpaceIdleMicroFidget Fidget = ESpaceIdleMicroFidget::WeightShift;
	int32 CycleIndex = 0;
	float CycleDurationSec = 6.0f;
	float Phase01 = 0.0f;
	float WeightShiftOffset01 = 0.0f;
	ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
	bool bHasLookAtOffset = false;
	FVector LookAtWorldCm = FVector::ZeroVector;
	float HeadYawOffsetRad = 0.0f;
	float HeadPitchOffsetRad = 0.0f;
	FSpaceConversationFacialWeights FacialWeights;
};

/**
 * Zero-UObject Phase B VS3 civilian micro-behavior director managing:
 *   1. Passing pedestrian social micro-encounters (2.5-5.5 s, >= 18 s cooldown, hard active pair cap, CivilianSocial DB).
 *   2. Player-proximity awareness gaze tracking (<= 4.5 m, forward dot > 0.25) & counter/bar greeting pulse.
 *   3. Gunfire (<= 22 m) & starship landing thruster-wash (<= 16 m) duck/scatter reactions (WalkBrisk/JogSprint) + 12-20 s calm recovery.
 *   4. Standing idle micro-fidget rotation (datapad/wrist check, weight shift, sky/ship glance, relaxed counter lean).
 */
class SPACEGAME_API FSpaceCivilianMicroBehaviorDirector
{
public:
	// --- 1. Social Micro-Encounter Constants ---
	static constexpr float MinMicroEncounterDurationSec = 2.5f;
	static constexpr float MaxMicroEncounterDurationSec = 5.5f;
	static constexpr float MicroEncounterCooldownSec = 18.0f;
	static constexpr int32 DefaultMaxActiveEncounterPairs = 6;
	static constexpr float MicroEncounterTriggerRadiusCm = 240.0f;
	static constexpr float MicroEncounterMaxVerticalDeltaCm = 90.0f;

	// --- 2. Player Awareness & Counter Greeting Constants ---
	static constexpr float PlayerGazeMaxDistanceCm = 450.0f;       // 4.5 m
	static constexpr float PlayerGazeMinForwardDot = 0.25f;        // Forward cone dot > 0.25
	static constexpr float CounterGreetingMaxDistanceCm = 320.0f;  // 3.2 m vendor/bar approach
	static constexpr float CounterGreetingDurationSec = 2.4f;
	static constexpr float CounterGreetingCooldownSec = 16.0f;

	// --- 3. Gunfire & Starship Thruster-Wash Hazard Constants ---
	static constexpr float DefaultGunfireReactionRadiusCm = 2200.0f;   // 22.0 m
	static constexpr float DefaultShipWashReactionRadiusCm = 1600.0f;  // 16.0 m
	static constexpr float GunfireInnerFearRadiusCm = 1100.0f;         // 11.0 m close gunfire -> Fearful
	static constexpr float ShipWashInnerFearRadiusCm = 800.0f;         // 8.0 m close downwash -> Fearful
	static constexpr float MinHazardRecoveryCalmSec = 12.0f;
	static constexpr float MaxHazardRecoveryCalmSec = 20.0f;
	static constexpr float HazardPulseMaxAgeSec = 3.0f;

	// --- 4. Standing Idle Micro-Fidget Constants ---
	static constexpr float MinIdleFidgetDurationSec = 4.5f;
	static constexpr float MaxIdleFidgetDurationSec = 8.5f;

	FSpaceCivilianMicroBehaviorDirector() = default;

	/** Shared runtime director used by SpaceNpcLife and global NotifyCivilianHazardPulse(). */
	static FSpaceCivilianMicroBehaviorDirector& GetGlobalDirector();

	/** Clears the global runtime director state cleanly (useful for world transitions & unit tests). */
	static void ResetGlobalDirector();

	// --- Canonical Motion Matching Database Tags & Asset Paths ---
	static FName CivilianSocialDatabaseTag();
	static FString CivilianSocialDatabasePath();
	static FName WalkBriskDatabaseTag();
	static FString WalkBriskDatabasePath();
	static FName JogSprintDatabaseTag();
	static FString JogSprintDatabasePath();
	static FName CombatCoverLowDatabaseTag();
	static FString CombatCoverLowDatabasePath();

	/** Resets all encounters, cooldowns, greeting timers, and active hazard states. */
	void Reset();

	/** Sets the hard cap on simultaneous passing social micro-encounter pairs (clamped to [1, 16]). */
	void SetMaxActiveEncounterPairs(int32 InMaxPairs);
	int32 GetMaxActiveEncounterPairs() const { return MaxActiveEncounterPairs; }

	/** Advances active encounters and prunes expired world hazard pulses. */
	void Tick(float InDeltaSeconds, double InWorldTimeSec);

	/** Advances timers at most once per game-world timestamp so many ticking NPCs never double-step timers. */
	void TickIfNeeded(double InWorldTimeSec);

	// --- 1. Civilian Social Micro-Encounters ---
	static bool IsMoodCompatibleForMicroEncounter(ESpaceConversationMood InMood);
	static bool IsActivityCompatibleForMicroEncounter(ESpaceNpcActivity InActivity, bool bInOvernightRest);

	bool CanPairPedestrians(
		const FSpacePedestrianEncounterCandidate& InA,
		const FSpacePedestrianEncounterCandidate& InB,
		double InWorldTimeSec) const;

	int32 TryStartSocialMicroEncounter(
		const FSpacePedestrianEncounterCandidate& InA,
		const FSpacePedestrianEncounterCandidate& InB,
		double InWorldTimeSec,
		uint32 InDeterministicSeed = 0u);

	int32 EvaluatePassingPedestrians(
		const TArray<FSpacePedestrianEncounterCandidate>& InCandidates,
		double InWorldTimeSec,
		uint32 InDeterministicSeed = 0u);

	bool UpdateEncounterMemberPose(
		int32 InNpcId,
		const FVector& InWorldLocationCm,
		const FVector& InEyeWorldCm);

	bool CancelMicroEncounterForNpc(
		int32 InNpcId,
		double InWorldTimeSec,
		bool bInApplyCooldown = true);

	bool QueryMicroEncounterForNpc(int32 InNpcId, FSpaceSocialMicroEncounterView& OutView) const;
	bool IsNpcOnEncounterCooldown(int32 InNpcId, double InWorldTimeSec) const;
	float GetNpcEncounterCooldownRemainingSec(int32 InNpcId, double InWorldTimeSec) const;
	int32 ActiveMicroEncounterCount() const { return ActiveEncounters.Num(); }
	const TArray<FSpaceSocialMicroEncounter>& GetActiveEncounters() const { return ActiveEncounters; }

	// --- 2. Player-Proximity Awareness & Counter/Kiosk Greeting ---
	static ESpaceCivilianAwarenessRole ClassifyAwarenessRole(
		const FString& InRawRole,
		bool bInIsSeated,
		bool bInIsStandingIdle,
		FName InActiveSlotKind = NAME_None);

	static bool IsEligibleForPlayerGaze(ESpaceCivilianAwarenessRole InRole);
	static bool IsVendorOrBarCounterRole(ESpaceCivilianAwarenessRole InRole, bool bInAtVendorOrBarCounter);

	FSpacePlayerAwarenessResult EvaluatePlayerAwareness(
		const FSpacePlayerAwarenessInput& InInput,
		double InWorldTimeSec);

	// --- 3. Dynamic Gunfire & Starship Thruster-Wash Hazard Reactions ---
	uint64 NotifyHazardPulse(
		const FVector& InWorldPosCm,
		float InRadiusCm,
		bool bInIsGunfire,
		double InWorldTimeSec = -1.0);

	bool NotifyHazardPulseIfStale(
		const FVector& InWorldPosCm,
		float InRadiusCm,
		bool bInIsGunfire,
		double InWorldTimeSec,
		double InMinIntervalSec = 1.0);

	bool EvaluateCivilianHazardReaction(
		int32 InNpcId,
		const FVector& InNpcLocationCm,
		const FVector& InPlanetUpWorld,
		bool bInHasNearbyCover,
		double InWorldTimeSec,
		float InDeltaSeconds,
		FSpaceCivilianHazardReactionState& OutState);

	bool QueryCivilianHazardReaction(int32 InNpcId, FSpaceCivilianHazardReactionState& OutState) const;
	void ClearNpcState(int32 InNpcId, double InWorldTimeSec);
	int32 RecentHazardPulseCount() const { return RecentHazardPulses.Num(); }
	int32 ActiveHazardReactorCount() const;

	static FName ReactionMoodToName(ESpaceCivilianReactionMood InMood);
	static FName HazardActionToName(ESpaceCivilianHazardAction InAction);

	// --- 4. Standing Idle Micro-Fidget Variety ---
	static FSpaceIdleMicroFidgetState EvaluateIdleMicroFidget(
		int32 InNpcId,
		double InWorldTimeSec,
		bool bInAtCounterOrRail,
		const FVector& InNpcLocationCm,
		const FVector& InNpcForwardWorld,
		const FVector& InPlanetUpWorld,
		ESpaceConversationMood InBaselineMood = ESpaceConversationMood::Neutral);

	static FName IdleMicroFidgetToName(ESpaceIdleMicroFidget InFidget);

private:
	struct FGreetingState
	{
		double GreetingEndWorldTimeSec = -1.0e9;
		double CooldownUntilWorldTimeSec = -1.0e9;
	};

	void RemoveEncounterAtSwap(int32 InEncounterIdx, double InWorldTimeSec, bool bInApplyCooldown);

	TArray<FSpaceSocialMicroEncounter> ActiveEncounters;
	TMap<int32, int32> EncounterIdToIndex;
	TMap<int32, int32> NpcIdToEncounterId;
	TMap<int32, double> EncounterCooldownUntilSec;
	TMap<int32, FGreetingState> PlayerGreetingStates;
	TArray<FSpaceCivilianHazardPulse> RecentHazardPulses;
	TMap<int32, FSpaceCivilianHazardReactionState> ActiveHazardReactions;

	int32 MaxActiveEncounterPairs = DefaultMaxActiveEncounterPairs;
	int32 NextEncounterId = 1;
	uint64 NextHazardPulseId = 1ull;
	double LastTickedWorldTimeSec = -1.0;
	double LatestKnownWorldTimeSec = 0.0;
};

/**
 * Lightweight world-event civilian hazard reaction hook for gunfire (<= 22 m) and starship
 * landing thruster wash (<= 16 m). Routes into FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector().
 */
SPACEGAME_API uint64 NotifyCivilianHazardPulse(
	const FVector& WorldPosCm,
	float RadiusCm,
	bool bIsGunfire);
