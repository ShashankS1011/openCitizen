#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class USceneComponent;

/**
 * Bitmask flags for all Smart-Object interaction slot kinds defined in
 * Content/Animation/SmartObjects/prop_interaction_registry.json (props[] + ship_station_bindings).
 */
namespace ESpaceSmartSlotKind
{
	inline constexpr uint32 None                 = 0u;
	inline constexpr uint32 SitOfficeChair       = 1u << 0;  // sit_office_chair
	inline constexpr uint32 SitDinerBooth        = 1u << 1;  // sit_diner_booth
	inline constexpr uint32 SitBarStoolHigh      = 1u << 2;  // sit_bar_stool_high
	inline constexpr uint32 SitPlazaBench        = 1u << 3;  // sit_plaza_bench
	inline constexpr uint32 SitTransitBench      = 1u << 4;  // sit_transit_bench
	inline constexpr uint32 SitLoungeLow         = 1u << 5;  // sit_lounge_low
	inline constexpr uint32 SitFloorCushion      = 1u << 6;  // sit_floor_cushion
	inline constexpr uint32 LieBunkSleep         = 1u << 7;  // lie_bunk_sleep
	inline constexpr uint32 StandVendorCounter   = 1u << 8;  // stand_vendor_counter
	inline constexpr uint32 StandKioskBrowse     = 1u << 9;  // stand_kiosk_browse
	inline constexpr uint32 StandConsoleOperate  = 1u << 10; // stand_console_operate
	inline constexpr uint32 StandWorkbenchRepair = 1u << 11; // stand_workbench_repair
	inline constexpr uint32 StandButtonPress     = 1u << 12; // stand_button_press
	inline constexpr uint32 StandCratePickupDrop = 1u << 13; // stand_crate_pickup_drop
	inline constexpr uint32 StandElevatorRide    = 1u << 14; // stand_elevator_ride
	inline constexpr uint32 SitPilotHelm         = 1u << 15; // sit_pilot_helm
	inline constexpr uint32 SitEngineeringChair  = 1u << 16; // sit_engineering_chair

	// Phase B VS2 — Tactical Combat Cover & Ship Turret Gunner (strictly additive bits 17..19)
	inline constexpr uint32 CombatCoverLow       = 1u << 17; // combat_cover_low  (0.85..1.35 m crouch cover)
	inline constexpr uint32 CombatCoverHigh      = 1u << 18; // combat_cover_high (>= 1.80 m standing cover)
	inline constexpr uint32 SitTurretGunner      = 1u << 19; // sit_turret_gunner (V7 ship turret twin-grip)

	inline constexpr uint32 SitAny =
		SitOfficeChair | SitDinerBooth | SitBarStoolHigh | SitPlazaBench |
		SitTransitBench | SitLoungeLow | SitFloorCushion | SitPilotHelm | SitEngineeringChair;

	inline constexpr uint32 SocialSeated =
		SitDinerBooth | SitBarStoolHigh | SitPlazaBench | SitLoungeLow |
		SitFloorCushion | SitOfficeChair;

	inline constexpr uint32 StandAny =
		StandVendorCounter | StandKioskBrowse | StandConsoleOperate |
		StandWorkbenchRepair | StandButtonPress | StandCratePickupDrop | StandElevatorRide;

	inline constexpr uint32 WorkAny =
		SitOfficeChair | StandVendorCounter | StandConsoleOperate |
		StandWorkbenchRepair | StandCratePickupDrop | SitEngineeringChair;

	inline constexpr uint32 CoverAny = CombatCoverLow | CombatCoverHigh;

	inline constexpr uint32 All = 0xFFFFFFFFu;
}

/**
 * Conversational & behavioral mood state driving RigLogic facial curves and upper-body posture
 * targets for Phase B MetaHuman NPC retargeting.
 */
enum class ESpaceNpcMood : uint8
{
	Neutral = 0,
	Cheerful,
	Defensive,
	Angry,
};

/**
 * Normalized RigLogic facial expression and conversational posture curve targets for an NPC mood.
 */
struct SPACEGAME_API FSpaceNpcMoodCurves
{
	ESpaceNpcMood Mood = ESpaceNpcMood::Neutral;
	float MouthSmile = 0.0f;       // [0..1] AU12 lip corner puller
	float MouthFrown = 0.0f;       // [0..1] AU15 lip corner depressor
	float BrowRaise = 0.0f;        // [0..1] AU1+2 inner/outer brow raise
	float BrowFurrow = 0.0f;       // [0..1] AU4 brow lowerer
	float EyeSquint = 0.0f;        // [0..1] AU6 cheek raiser / squint
	float JawClench = 0.0f;        // [0..1] masseter tension
	float HeadTiltDeg = 0.0f;      // [-15..+15] expressive roll/tilt
	float SpineLeanDeg = 0.0f;     // [-12..+12] + forward engagement, - defensive lean back
	float ArmCrossWeight = 0.0f;   // [0..1] crossed-arm / guarded stance blend
	float GestureEnergy = 0.5f;    // [0..1] conversational hand gesture amplitude
	float BlinkRateScale = 1.0f;   // [0.5..1.8] relative blink cadence
};

/**
 * Vertex-profiled (< 5 mm contact accuracy) local-space slot definition loaded from
 * Content/Animation/SmartObjects/prop_interaction_registry.json.
 */
struct SPACEGAME_API FSpaceSmartObjectSlotDef
{
	FString SlotName;
	FString SlotKindName;
	uint32 SlotKindMask = ESpaceSmartSlotKind::None;
	FString ContextualAnimPath;
	TArray<FString> ActivityTags;
	FVector EntryStandLocalM = FVector::ZeroVector;
	FVector SeatHipLocalM = FVector::ZeroVector;
	bool bHasSeatHip = false;
	FVector FacingLocal = FVector::ForwardVector;
	FVector HandIKTargetLocalM = FVector::ZeroVector;
	bool bHasHandIK = false;
	TArray<FString> PartnerSlotNames;
	TArray<FString> HeldPropPool;
	TArray<ESpaceNpcMood> SupportedMoods;
	bool bAllowPlayer = true;
	bool bAllowNpc = true;
	int32 VerticalSliceTier = 1;

	// Phase B VS2 additive tactical cover metadata (zero/false for civilian slots)
	float EffectiveCoverHeightM = 0.0f;
	float CoverWidthM = 0.0f;
	bool bAllowPopupFire = false;
	bool bAllowLeftPeek = false;
	bool bAllowRightPeek = false;
	FVector LeftPeekLocalM = FVector::ZeroVector;
	FVector RightPeekLocalM = FVector::ZeroVector;
	FVector PopupPeekLocalM = FVector::ZeroVector;
};

/**
 * Prop definition (modular .glb mesh or arch_* interior ensemble) loaded from
 * prop_interaction_registry.json.
 */
struct SPACEGAME_API FSpacePropInteractionDef
{
	FString PartId;
	FString Family;
	int32 VerticalSliceTier = 1;
	FString UEStaticMeshPath;
	FString SourceGlb;
	FString BoundsSource;
	FVector BoundsMinM = FVector::ZeroVector;
	FVector BoundsMaxM = FVector::ZeroVector;
	FVector BoundsSizeM = FVector::ZeroVector;
	TArray<FSpaceSmartObjectSlotDef> Slots;
};

/**
 * Ship station slot template parsed from ship_station_bindings.slot_templates.
 */
struct SPACEGAME_API FSpaceShipStationTemplate
{
	FString StationRole;
	FString SlotKindName;
	uint32 SlotKindMask = ESpaceSmartSlotKind::None;
	FString ContextualAnimPath;
	TArray<FString> ActivityTags;
	int32 VerticalSliceTier = 1;
};

/**
 * Per-ship interactive station count summary parsed from ship_station_bindings.ships.
 */
struct SPACEGAME_API FSpaceShipStationSummary
{
	FString ShipId;
	int32 Stations = 0;
	int32 Bunks = 0;
	int32 Doors = 0;
	int32 Elevators = 0;
	int32 TotalSlots = 0;
};

/**
 * Active reservation handle and resolved world-space (cm) targets for an interactive slot.
 */
struct SPACEGAME_API FSpaceSmartObjectClaim
{
	int32 ClaimHandle = INDEX_NONE;
	int32 SlotId = INDEX_NONE;
	int32 PartnerSlotId = INDEX_NONE;
	TArray<int32> PartnerSlotIds;
	FName SiteKey = NAME_None;
	int32 BuildingId = INDEX_NONE;
	FString PartId;
	FString Family;
	FString SlotName;
	uint32 SlotKindMask = ESpaceSmartSlotKind::None;
	FString ContextualAnimPath;
	FVector EntryStandWorldCm = FVector::ZeroVector;
	FVector SeatHipWorldCm = FVector::ZeroVector;
	bool bHasSeatHip = false;
	FVector FacingWorld = FVector::ForwardVector;
	FVector HandIKTargetWorldCm = FVector::ZeroVector;
	bool bHasHandIK = false;
	TArray<FString> ActivityTags;
	TArray<FString> HeldPropPool;
	bool bAllowPlayer = true;
	bool bAllowNpc = true;
	int32 VerticalSliceTier = 1;

	// Phase B VS2 additive tactical cover world-space (cm) targets (zero/false for civilian slots)
	float EffectiveCoverHeightM = 0.0f;
	float CoverWidthM = 0.0f;
	bool bAllowPopupFire = false;
	bool bAllowLeftPeek = false;
	bool bAllowRightPeek = false;
	FVector LeftPeekWorldCm = FVector::ZeroVector;
	FVector RightPeekWorldCm = FVector::ZeroVector;
	FVector PopupPeekWorldCm = FVector::ZeroVector;

	// A moving cabin owns its seats for its lifetime. These are never
	// entered into the static site's spatial buckets or handle table.
	TWeakObjectPtr<USceneComponent> MovingSeatFrame;
	int32 MovingSeatIndex = INDEX_NONE;

	bool IsValid() const
	{
		return MovingSeatIndex != INDEX_NONE ? MovingSeatFrame.IsValid()
			: ClaimHandle != INDEX_NONE && SlotId != INDEX_NONE;
	}
};

/**
 * Pure zero-actor Smart-Object runtime registry backed by a 16 m 2D spatial hash.
 *
 * Designed for streaming planetary cities (Port Meridian V11, Mos Karran V4), all 65 outposts,
 * and V7 ship interiors with zero AActor / UObject overhead per prop slot, strict non-overlapping
 * claim locks, paired-conversation partner slot linking, and O(K) zero-leak teardown when
 * Tier-2 building interiors stream out.
 */
class SPACEGAME_API FSpaceSmartObjectRegistry
{
public:
	static constexpr double SpatialCellSizeCm = 1600.0; // 16 m spatial hash buckets

	FSpaceSmartObjectRegistry() = default;

	/** Resolves Content/Animation/SmartObjects/prop_interaction_registry.json under FPaths::ProjectContentDir(). */
	static FString ResolveDefaultRegistryPath();

	/** Resolves Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json under FPaths::ProjectContentDir(). */
	static FString ResolveDefaultCoverPropsPath();

	/** Converts a JSON slot_kind string (e.g. "sit_diner_booth", "combat_cover_low") into its ESpaceSmartSlotKind bitflag. */
	static uint32 SlotKindFromString(const FString& InKindStr);

	/** Converts a JSON mood string ("Neutral"/"Cheerful"/"Defensive"/"Angry") into ESpaceNpcMood. */
	static bool MoodFromString(const FString& InMoodStr, ESpaceNpcMood& OutMood);

	/** Returns calibrated RigLogic facial & conversational posture curves for the given mood. */
	static FSpaceNpcMoodCurves GetMoodCurves(ESpaceNpcMood Mood);

	/** Loads prop definitions and ship station bindings from disk JSON. Replaces any prior definitions. */
	bool LoadFromFile(const FString& InFilePath, FString* OutError = nullptr);

	/** Loads prop definitions and ship station bindings from a parsed JSON root object. */
	bool LoadFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError = nullptr);

	/**
	 * Additive Phase B VS2 loader reading tactical_cover_prop_classifier from
	 * Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json (25 cover props across 8 families).
	 * Preserves PropDefinitionCount() and all civilian prop definitions & live slots untouched.
	 */
	bool LoadCoverPropsFromFile(const FString& InFilePath, FString* OutError = nullptr);

	/** Additive Phase B VS2 cover prop loader from a parsed JSON root object. */
	bool LoadCoverPropsFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError = nullptr);

	/** Clears all loaded definitions AND live instances. */
	void Reset();

	/** Clears all live registered prop instances and claims while preserving loaded JSON definitions. */
	void ClearLiveInstances();

	/**
	 * Instantiates every interaction slot defined for PropKindOrAsset in exact world-space cm.
	 * PropKindOrAsset may be a part_id ("mkf_padded_booth_table_4m"), an arch_* ensemble id,
	 * a UE static mesh path ("/Game/.../SM_mk_int_ergo_chair.SM_mk_int_ergo_chair"), or a family name.
	 * When bModularYMirror is true, prop-local Y is negated prior to InstanceWorldCm transform
	 * (matching ASpaceSite::SiteLocalCm for spacegame_modular_site_v2 assets).
	 * Returns the number of live slots registered (0 if PropKindOrAsset is not interactive).
	 */
	int32 RegisterSitePropInstance(
		FName SiteKey,
		int32 BuildingId,
		const FString& PropKindOrAsset,
		const FTransform& InstanceWorldCm,
		bool bModularYMirror = true,
		bool bPlayerOnly = false);

	/** Register one fitted part of an assembly, without creating the assembly's other seats or links. */
	int32 RegisterSitePropSlot(FName SiteKey, int32 BuildingId, const FString& Part,
		const FString& SlotName, const FTransform& InstanceWorldCm, bool bModularYMirror);

	/** A place measured in the world: it behaves as one slot of a known part, but stands exactly here. */
	struct FFitted
	{
		FVector EntryCm = FVector::ZeroVector, HipCm = FVector::ZeroVector, FacingWorld = FVector::ForwardVector;
		bool bSeat = false;
	};
	/** Returns the slot's id, or INDEX_NONE when there is no such part. The hands are left free. */
	int32 RegisterFittedSlot(FName SiteKey, const FString& Part, const FString& SlotName, const FFitted& Fit);

	/** Instant zero-leak teardown of every slot belonging to (SiteKey, BuildingId). Returns removed slot count. */
	int32 UnregisterBuilding(FName SiteKey, int32 BuildingId);

	/** Instant zero-leak teardown of every slot belonging to SiteKey. Returns removed slot count. */
	int32 UnregisterSite(FName SiteKey);

	/** Rebase one moving site's world-space slots without dropping reservations. */
	int32 MoveAttachedSite(FName SiteKey, const FTransform& Was, const FTransform& Now);

	/** Read-only range query. Looking at a seat must never reserve it or advance a claim handle.
	 * The callback receives the stable slot id and squared distance from its entry, in cm.
	 * Do not register or remove objects during the visit. */
	void VisitOpenSlots(const FVector& WorldCm, float MaxRadiusM, uint32 KindMask, bool bForPlayer,
		TFunctionRef<void(int32, double)> Visit) const;

	/**
	 * Reserves the nearest unclaimed slot within MaxRadiusM matching KindMask and caller eligibility.
	 * Guarantees zero double-booking across concurrent claimants. When bPreferPairedFree is true,
	 * favors slots with an unclaimed partner slot on the same prop (e.g., opposite diner booth seat).
	 */
	bool ClaimNearestSlot(
		const FVector& NpcWorldCm,
		float MaxRadiusM,
		uint32 KindMask,
		int32 ClaimantId,
		FSpaceSmartObjectClaim& OutClaim,
		bool bForPlayer = false,
		bool bPreferPairedFree = false);

	/**
	 * Reserves a specific live slot by SlotId (e.g., claiming a paired conversation PartnerSlotId).
	 * Fails cleanly if the slot does not exist, is already claimed, or disallows the caller role.
	 */
	bool ClaimSlotById(
		int32 SlotId,
		int32 ClaimantId,
		FSpaceSmartObjectClaim& OutClaim,
		bool bForPlayer = false);

	/**
	 * Reserves the best unclaimed tactical cover slot (CombatCoverLow | CombatCoverHigh) within MaxRadiusM
	 * oriented toward ThreatWorldCm (Dot(FacingWorld, ThreatDir) > 0.35), returning the chosen peek target
	 * in world cm and peek mode (0=Hidden, 1=PopUp, 2=LeanLeft, 3=LeanRight).
	 */
	bool ClaimBestTacticalCover(
		const FVector& NpcWorldCm,
		const FVector& ThreatWorldCm,
		float MaxRadiusM,
		int32 ClaimantId,
		FSpaceSmartObjectClaim& OutClaim,
		FVector& OutPeekWorldCm,
		uint8& OutPeekMode,
		bool bForPlayer = false,
		uint32 CoverKindMask = ESpaceSmartSlotKind::CoverAny);

	/** Is there room for a person at a place? Asked once, when one is first wanted, and the answer kept; no answer: asked again the next time.
	 * It may move the place along its front; the second argument says whether another place is too near. Without it all places are taken as free. */
	using FRoom = TFunction<TOptional<bool>(FSpaceSmartObjectClaim& Place, TFunctionRef<bool(const FVector&)> Taken)>;
	void SetRoom(FRoom In) { Room = MoveTemp(In); }
	bool HasRoom(int32 SlotId);

	/** Releases an active reservation. Fails safely if ClaimHandle is invalid or owned by another ClaimantId. */
	bool ReleaseClaim(int32 ClaimHandle, int32 ClaimantId);

	/** Inspects a live slot's world transform and metadata without altering reservation state. */
	bool GetSlotInfo(int32 SlotId, FSpaceSmartObjectClaim& OutInfo) const;

	/** Returns all live SlotIds registered under (SiteKey, BuildingId) in deterministic order. */
	void GetBuildingSlotIds(FName SiteKey, int32 BuildingId, TArray<int32>& OutSlotIds) const;

	/** Validate a riding occupant without copying slot metadata or partner arrays. */
	bool HoldsSlot(int32 SlotId,int32 ClaimHandle,int32 ClaimantId) const;
	bool IsSlotClaimed(int32 SlotId) const;

	/** Resolves a prop definition by part_id, UE static mesh path, or family alias (nullptr if unknown). */
	const FSpacePropInteractionDef* FindPropDef(const FString& PropKindOrAsset) const;

	/** Resolves an additive VS2 tactical cover prop definition by part_id, mesh path, or cover family (nullptr if unknown). */
	const FSpacePropInteractionDef* FindCoverPropDef(const FString& PropKindOrAsset) const;

	/** Returns all loaded prop definitions. */
	const TArray<FSpacePropInteractionDef>& GetPropDefs() const { return PropDefs; }

	/** Returns all loaded additive VS2 tactical cover prop definitions. */
	const TArray<FSpacePropInteractionDef>& GetCoverPropDefs() const { return CoverPropDefs; }

	/** Returns all loaded ship station templates. */
	const TArray<FSpaceShipStationTemplate>& GetShipStationTemplates() const { return ShipStationTemplates; }

	/** Returns all loaded per-ship station summaries. */
	const TArray<FSpaceShipStationSummary>& GetShipStationSummaries() const { return ShipStationSummaries; }

	int32 PropDefinitionCount() const { return PropDefs.Num(); }
	int32 DistinctFamilyCount() const { return DistinctFamilies.Num(); }
	int32 CoverPropDefinitionCount() const { return CoverPropDefs.Num(); }
	int32 CoverLowPropDefinitionCount() const { return CoverLowPropCounter; }
	int32 CoverHighPropDefinitionCount() const { return CoverHighPropCounter; }
	int32 CoverDistinctFamilyCount() const { return CoverDistinctFamilies.Num(); }
	int32 ShipStationTemplateCount() const { return ShipStationTemplates.Num(); }
	int32 LiveSlotCount() const { return LiveSlotCounter; }
	int32 ActiveClaimCount() const { return ActiveClaimCounter; }
	int32 GridCellCount() const { return SpatialGrid.Num(); }
	int32 RegisteredBuildingCount() const { return BuildingToSlots.Num(); }

private:
	struct FBuildingKey
	{
		FName SiteKey = NAME_None;
		int32 BuildingId = INDEX_NONE;

		bool operator==(const FBuildingKey& Other) const
		{
			return SiteKey == Other.SiteKey && BuildingId == Other.BuildingId;
		}

		friend uint32 GetTypeHash(const FBuildingKey& Key)
		{
			const uint32 NameHash = HashCombine(
				::GetTypeHash(Key.SiteKey.GetComparisonIndex().ToUnstableInt()),
				::GetTypeHash(Key.SiteKey.GetNumber()));
			return HashCombine(NameHash, ::GetTypeHash(Key.BuildingId));
		}
	};

	enum class ERoom : uint8 { NotAsked, Free, Blocked };
	struct FLiveSlot
	{
		bool bOccupied = false;
		ERoom Room = ERoom::NotAsked;
		bool bIsCoverSlot = false;
		bool bPlayerOnly = false, bNpcOnly = false;
		int32 PropDefIndex = INDEX_NONE;
		int32 SlotDefIndex = INDEX_NONE;
		FName SiteKey = NAME_None;
		int32 BuildingId = INDEX_NONE;
		uint32 SlotKindMask = ESpaceSmartSlotKind::None;
		FIntPoint GridCell = FIntPoint::ZeroValue;
		FVector EntryStandWorldCm = FVector::ZeroVector;
		FVector SeatHipWorldCm = FVector::ZeroVector;
		bool bHasSeatHip = false;
		FVector FacingWorld = FVector::ForwardVector;
		FVector HandIKTargetWorldCm = FVector::ZeroVector;
		bool bHasHandIK = false;
		FVector LeftPeekWorldCm = FVector::ZeroVector;
		FVector RightPeekWorldCm = FVector::ZeroVector;
		FVector PopupPeekWorldCm = FVector::ZeroVector;
		TArray<int32> PartnerSlotIds;
		int32 ClaimantId = INDEX_NONE;
		int32 ClaimHandle = INDEX_NONE;
	};

	static FIntPoint WorldToGridCell(const FVector& WorldPosCm);
	int32 ResolvePropDefIndex(const FString& PropKindOrAsset) const;
	int32 ResolveCoverPropDefIndex(const FString& PropKindOrAsset) const;
	const FSpacePropInteractionDef* ResolveLivePropDef(const FLiveSlot& LiveSlot) const;
	int32 RegisterSlotsForPropDef(
		FName SiteKey,
		int32 BuildingId,
		int32 DefIdx,
		bool bIsCoverDef,
		const FTransform& InstanceWorldCm,
		bool bModularYMirror,
		int32 OnlySlot = INDEX_NONE,
		bool bPlayerOnly = false);
	void ClearCoverDefinitions();
	void PopulateClaimPayload(int32 SlotIndex, FSpaceSmartObjectClaim& OutClaim) const;
	int32 PickBestPartnerSlot(const FLiveSlot& LiveSlot) const;
	bool HasFreePartnerSlot(const FLiveSlot& LiveSlot) const;
	void RemoveSlotInternal(int32 SlotIndex);

	TArray<FSpacePropInteractionDef> PropDefs;
	TSet<FString> DistinctFamilies;
	TMap<FString, int32> PartIdLowerToDefIndex;
	TMap<FString, int32> MeshPathLowerToDefIndex;
	TMap<FString, int32> FamilyLowerToDefIndex;

	TArray<FSpacePropInteractionDef> CoverPropDefs;
	TSet<FString> CoverDistinctFamilies;
	TMap<FString, int32> CoverPartIdLowerToDefIndex;
	TMap<FString, int32> CoverMeshPathLowerToDefIndex;
	TMap<FString, int32> CoverFamilyLowerToDefIndex;
	int32 CoverLowPropCounter = 0;
	int32 CoverHighPropCounter = 0;

	TArray<FSpaceShipStationTemplate> ShipStationTemplates;
	TArray<FSpaceShipStationSummary> ShipStationSummaries;

	TArray<FLiveSlot> LiveSlots;
	TArray<int32> FreeSlotIndices;
	TMap<FIntPoint, TArray<int32>> SpatialGrid;
	TMap<FBuildingKey, TArray<int32>> BuildingToSlots;
	TMap<FName, TSet<int32>> SiteToBuildings;
	TMap<int32, int32> ClaimHandleToSlotIndex;

	FRoom Room;
	int32 LiveSlotCounter = 0;
	int32 ActiveClaimCounter = 0;
	int32 NextClaimHandle = 1;
};
