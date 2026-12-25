#pragma once

#include "CoreMinimal.h"

class AActor;
class UClass;
class USceneComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
struct FSpaceNpcAnimBridgeState;
struct FStreamableHandle;

/**
 * Single-source-of-truth calibrated mount specification for an NPC/character weapon or handheld prop.
 *
 * RelativeLocationCm and RelativeRotationDeg are authored in the canonical right-hand palm grip frame
 * matching SK_Mannequin's HandGrip_R socket on hand_r:
 *   - Origin (0,0,0) = center of curled right palm hollow (7.012 cm distal along hand_r -X, 2.049 cm into palm along hand_r +Y)
 *   - +Y = forward along index finger / barrel axis (hand_r -X)
 *   - +Z = thumb-side up (hand_r +Z)
 *   - +X = inward across palm toward character's left (hand_r +Y)
 *
 * When a UE 5.8 MetaHuman body skeleton lacks a HandGrip_R socket and falls back to the raw hand_r bone,
 * SpaceMetaHuman::ResolveHeldPropAttachment() automatically composes CanonicalHandGripInHandR() so every
 * weapon and prop sits naturally INSIDE the palm instead of protruding sideways from the wrist.
 */
struct SPACEGAME_API FSpaceHeldPropMountSpec
{
	FName PropId = NAME_None;
	const TCHAR* MeshPath = nullptr;
	FVector RelativeLocationCm = FVector::ZeroVector;
	FRotator RelativeRotationDeg = FRotator::ZeroRotator;
	FVector RelativeScale = FVector::OneVector;
	FVector LeftHandForegripLocalCm = FVector::ZeroVector;
	FRotator LeftHandForegripLocalRotDeg = FRotator::ZeroRotator;
	FVector MuzzleLocalCm = FVector::ZeroVector;
	bool bTwoHanded = false;
	FName AttachBoneOrSocket = FName(TEXT("HandGrip_R"));
	float PhysicalMaxDimM = 0.0f;
};

/**
 * Role-based visual archetype driving deterministic outfit colorways, fabric wear,
 * headgear preference, and crowd diversity across Port Meridian, Mos Karran, outposts, and ship crews.
 */
enum class ESpaceNpcArchetype : uint8
{
	SecurityConcordGuard = 0, // Concord Security / Arden Defense tactical uniforms
	StarportPilot,            // Concord Aerospace & starport flight-crew suits
	MechanicEngineer,         // Industrial rig coveralls, utility vests, grease/wear
	MerchantVendor,           // Bazaar, stall, and cantina commercial fabrics
	CivilianCommuter,         // Cosmopolitan Port Meridian civic & streetwear diversity
	MosKarranDesertLocal,     // Sun-bleached linen, indigo/terracotta desert wraps & dust wear
	HighSocietyDignitary,     // Tailored Port Meridian haute civic couture & metallic trim
	OutlawMercenary,          // Scavenged frontier armor/jackets & weathered outlaw tones
	Count
};

/**
 * Deterministic per-NPC appearance specification applied via dynamic material parameters
 * across garment zones (torso, jacket, legs, boots, trim), skin melanin/roughness, and hair/grooms.
 */
struct SPACEGAME_API FSpaceMetaHumanAppearanceSpec
{
	ESpaceNpcArchetype Archetype = ESpaceNpcArchetype::CivilianCommuter;
	int32 Seed = 0;
	int32 VariantIndex = 0;

	// Garment zone linear-RGB palette overrides
	FLinearColor TorsoColor = FLinearColor(0.28f, 0.34f, 0.42f, 1.0f);
	FLinearColor JacketColor = FLinearColor(0.18f, 0.22f, 0.28f, 1.0f);
	FLinearColor LegsColor = FLinearColor(0.14f, 0.16f, 0.20f, 1.0f);
	FLinearColor BootsColor = FLinearColor(0.08f, 0.08f, 0.09f, 1.0f);
	FLinearColor TrimAccentColor = FLinearColor(0.75f, 0.58f, 0.24f, 1.0f);

	// Fabric PBR surface variation
	float OutfitRoughnessOffset = 0.0f; // [-0.12, +0.12]
	float OutfitWearAmount = 0.15f;     // [0.0, 1.0]

	// Subtle natural skin melanin, warmth & roughness variation
	FLinearColor SkinTint = FLinearColor(1.0f, 1.0f, 1.0f, 1.0f);
	float SkinTintMost = 1.f;	// how far that may brighten a channel
	float SkinMelaninShift = 0.0f;      // [-0.14, +0.14]
	float SkinRoughnessOffset = 0.0f;   // [-0.08, +0.08]
	float SkinRednessOffset = 0.0f;     // [-0.06, +0.06]
	FLinearColor SkinSeen = FLinearColor(0.0f, 0.0f, 0.0f, 0.0f); // the face as one colour (alpha 0: not known); shirts keep away from it

	// Natural hair / eyebrow / beard melanin, warmth, greying & roughness variation
	FLinearColor HairTint = FLinearColor(0.18f, 0.14f, 0.11f, 1.0f);
	float HairMelanin = 0.55f;          // [0.05, 0.95]
	float HairRedness = 0.18f;          // [0.0, 0.85]
	float HairRoughness = 0.38f;        // [0.22, 0.62]
	float HairGreyAmount = 0.0f;        // [0.0, 0.85]

	// Natural height variation & accessory hint
	float BodyHeightScale = 1.0f;       // [0.95, 1.05]
	bool bPreferHelmetOrHeadgear = false;
	bool bFemale = false;               // of the head worn: which lashes suit it
};

/**
 * Canonical body-build fit keys matching Epic's UE 5.8 MetaHuman Crowd Sample ChaosCloth garments
 * (`f_med_nrw`, `f_med_ovw`, `m_med_nrw`, `m_med_ovw`).
 */
enum class ESpaceCrowdBodyBuild : uint8
{
	FemaleMediumNarrow = 0,     // f_med_nrw (ShortFemale, AverageFemale, TallFemale)
	FemaleMediumOverweight = 1, // f_med_ovw (HeavysetFemale)
	MaleMediumNarrow = 2,       // m_med_nrw (ShortMale, AverageMale, TallMale)
	MaleMediumOverweight = 3,   // m_med_ovw (HeavysetMale)
	Count
};

/** Garment layer slot for UE 5.8 MetaHuman Crowd Sample 3-piece ChaosCloth outfits. */
enum class ESpaceCrowdOutfitSlot : uint8
{
	Top = 0,
	Bottom = 1,
	Shoes = 2,
};

/** Static catalog entry for one of the 16 assembled MetaHumans in `/MetaHumanCrowdContent/Characters/Assembled/`. */
struct SPACEGAME_API FSpaceCrowdPresetSpec
{
	const TCHAR* RoleKey = nullptr;
	const TCHAR* FolderName = nullptr;
	const TCHAR* BlueprintPath = nullptr;
	const TCHAR* BodyPath = nullptr;
	const TCHAR* FacePath = nullptr;
	ESpaceCrowdBodyBuild BodyBuild = ESpaceCrowdBodyBuild::FemaleMediumNarrow;
	bool bIsFemale = true;
};

/** Static catalog entry for a UE 5.8 MetaHuman Crowd Sample ChaosCloth outfit piece across all 4 body builds. */
struct SPACEGAME_API FSpaceCrowdOutfitPieceSpec
{
	const TCHAR* OutfitId = nullptr;
	ESpaceCrowdOutfitSlot Slot = ESpaceCrowdOutfitSlot::Top;
	const TCHAR* ClothAssetPaths[static_cast<int32>(ESpaceCrowdBodyBuild::Count)] = {nullptr, nullptr, nullptr, nullptr};
	const TCHAR* CrowdMaterialPath = nullptr;
};

/** Resolved 3-piece layered outfit (Top + Bottom + Shoes) with optional `M_Fabric_Crowd` material overrides. */
struct SPACEGAME_API FSpaceCrowdOutfitTriplet
{
	FString TopClothPath;
	FString TopMaterialPath;
	FString BottomClothPath;
	FString BottomMaterialPath;
	FString ShoesClothPath;
	FString ShoesMaterialPath;

	bool HasCoreGarments() const
	{
		return !TopClothPath.IsEmpty() && !BottomClothPath.IsEmpty();
	}
};

/**
 * Expressive RigLogic facial mood states driven by NPC behavior, combat readiness,
 * social venue context, circadian fatigue, and hit-reaction impulses.
 */
enum class ESpaceFacialMood : uint8
{
	Neutral = 0,     // Calm attentive baseline
	RelaxedSmile,    // Warm soft Duchenne smile in cafes, lounges, and plazas
	Cheerful,        // Bright conversational smile and laughter
	FocusedCombat,   // Aiming / combat scowl: brow furrow + eye squint + jaw clench
	DefensiveAlert,  // Guarded / suspicious / low-cover vigilance
	AngryHostile,    // Open hostility / aggressive snarl
	FatiguedResting, // Heavy drooping eyelids and relaxed jaw when resting / sleeping
	PainFlinch,      // Acute HitReact grimace: eye squeeze, nose wrinkle, lip raise, brow down
	Count
};

/**
 * Input snapshot for the procedural RigLogic Expressive Facial State Machine.
 */
struct SPACEGAME_API FSpaceFacialStateInput
{
	ESpaceFacialMood Mood = ESpaceFacialMood::Neutral;
	float MoodWeight = 1.0f;         // [0, 1] overall mood expression gain
	float TimeSec = 0.0f;            // Monotonic world/animation time in seconds
	uint32 PersonalitySeed = 0u;     // Deterministic per-NPC seed desynchronizing blink/saccade/speech
	float LookYawRad = 0.0f;         // Desired eye gaze yaw in radians (+right, -left)
	float LookPitchRad = 0.0f;       // Desired eye gaze pitch in radians (+up, -down)
	bool bIsSpeaking = false;        // Active dialogue / greeting / vendor speech
	float SpeechEnergy = 1.0f;       // [0, 1.5] lip & jaw articulation energy
	float DirectorJawTalk = 0.0f;    // [0, 1] optional FSpaceConversationDirector JawTalk blend
	float DirectorSmile = 0.0f;      // [0, 1] optional live conversation Smile blend
	float DirectorBrowFurrow = 0.0f; // [0, 1] optional live conversation BrowFurrow blend
	float HitReactAlpha = 0.0f;      // [0, 1] acute pain flinch overlay impulse
	float FatigueAlpha = 0.0f;       // [0, 1] additional rest/sleep lid droop blend
};

/**
 * Runtime loader and LOD/RigLogic face controller for assembled UE 5.8 MetaHumans under /Game/MetaHumans/
 * (indexed by Content/MetaHumans/cast.json or discovered via the Asset Registry + Blueprint SCS/CDO).
 *
 * When built MetaHuman assets exist for a role, ApplyToCharacter loads the Body skeletal mesh onto BodyMesh
 * and attaches Face (USkeletalMeshComponent, tagged "SpaceMetaHumanFace"), Grooms (UGroomComponent: hair,
 * eyebrows, beard, eyelashes), DefaultGarment Outfits (UChaosClothComponent), and any skeletal-mesh garments/hair
 * as leader-pose followers so USpaceAnimInstance / ABP_SpaceMetaHuman_Body drives the complete character.
 */
namespace SpaceMetaHuman
{
	/** Phase B crowd & face LOD hard caps (enforced by UpdateFaceLodAndRigLogic & live showcases). */
	static constexpr int32 MaxActiveNearFaceCount = 16;
	static constexpr int32 MaxMidLodCount = 48;
	static constexpr float NearFaceLodMaxCm = 1800.0f; // < 18 m -> NearRigLogic (capped at <= 16)
	static constexpr float MidLodMaxCm = 4500.0f;      // 18..45 m -> MidLeaderPose + URO; > 45 m -> FarCards

	/** Distance & cap-governed MetaHuman Face / Groom / URO LOD tier. */
	enum class EFaceLodTier : uint8
	{
		NearRigLogic = 0,
		MidLeaderPose = 1,
		FarCards = 2
	};

	/** Evaluated frame of the 13 official UE 5.8 MetaHuman CTRL_expressions_* DNA curves strictly in [0, 1]. */
	struct SPACEGAME_API FRigLogicCurveFrame
	{
		TArray<TPair<FName, float>> Curves;
	};

	/** Stream a resident's selected appearance while their existing street body stays live. */
	SPACEGAME_API TSharedPtr<FStreamableHandle> StreamAppearance(const FString& Role, int32 Seed, const FString& RegionHint = FString());

	/** Poll package loading and deferred card data without blocking on either. */
	/** The light mesh of the same person in the same clothes, for a distance. Empty where none was built. */
	SPACEGAME_API FString StreetFigure(const FString& Role, int32 Seed, const FString& RegionHint);
	/** Asks for thousands of people the game can make and compares each with their figure for the distance: body, sex, head, skin and hair. Returns how many differ; the log says who. */
	SPACEGAME_API int32 AuditStreetFigures();
	/** Every trade the game gives to somebody, for checks. */
	SPACEGAME_API TConstArrayView<const TCHAR*> Trades();
	/** Which head this person has (the path of its face mesh). */
	SPACEGAME_API FString HeadOf(const FString& Role, int32 Seed);
	/** The hairstyle on that head (its path), empty for whoever wears something over it. */
	SPACEGAME_API FString HairOf(const FString& Role, int32 Seed);
	/** How much larger or smaller than their body was made somebody stands: all grown up, whoever carries a weapon a little taller. */
	SPACEGAME_API double BodyScale(const FString& Role, int32 Seed);
	/** Skin, hair colour and haircut of the same person, for the material of that mesh. */
	SPACEGAME_API void PaintStreetFigure(class UMaterialInstanceDynamic* Paint, const FString& Role, int32 Seed, const FString& RegionHint);
	/** The hat, cap or wrap of the same person, on the figure in the distance. Nothing for most people. */
	SPACEGAME_API class USceneComponent* PutOnHeadwear(class USkeletalMeshComponent* Body, class AActor* Owner, const FString& Role, int32 Seed, const FString& RegionHint);
	SPACEGAME_API bool IsAppearanceReady(const TSharedPtr<FStreamableHandle>& Request);

	/**
	 * Loads an assembled MetaHuman for Role onto BodyMesh and attaches its Face, Grooms, Outfits, and Hair to Owner.
	 * Optional RegionHint (e.g. "mos_karran", "kharis", "meridian") steers CrowdSample outfit & color palettes.
	 * Returns true if a MetaHuman was applied; false if no built MetaHuman exists for Role.
	 */
	SPACEGAME_API bool ApplyToCharacter(USkeletalMeshComponent* BodyMesh, AActor* Owner, const FString& Role, int32 Seed,
		bool bHideHeadForFirstPerson, TArray<USceneComponent*>& OutExtraParts,
		const FString& RegionHint = FString(), bool bResident = false);

	/** Select the resident voice set from the same resolved cast member as the body. */
	SPACEGAME_API bool UseUpperVoiceSet(const FString& Role, int32 Seed);

	/** Hides or shows MetaHuman Face and Hair/Groom parts for first-person vs third-person camera views. */
	SPACEGAME_API void SetFirstPersonHeadHidden(TArray<USceneComponent*>& Parts, bool bHidden);

	/** Overload for UPROPERTY TObjectPtr arrays on character/NPC actors. */
	SPACEGAME_API void SetFirstPersonHeadHidden(TArray<TObjectPtr<USceneComponent>>& Parts, bool bHidden);

	/** Keep the hidden first-person head out of strand culling.
	 * Restore authored grooms and their detail levels for any visible view. */
	struct FSeatHair;
	SPACEGAME_API void SetSeatHair(const TArray<TObjectPtr<USceneComponent>>& Parts, bool bSeated, TSharedPtr<FSeatHair>& State);

	/** The suit's back unit docks with a reclined ship seat. Hides or restores that part of the uniform. */
	SPACEGAME_API void SetBackUnitDocked(const TArray<TObjectPtr<USceneComponent>>& Parts, bool bDocked);

	/** Returns HandGrip_R if present on BodyMesh, otherwise falls back to the standard hand_r bone. */
	SPACEGAME_API FName HandGripSocket(const USkeletalMeshComponent* BodyMesh);

	/**
	 * Canonical SK_Mannequin HandGrip_R socket transform relative to the hand_r wrist bone.
	 * Extracted directly from Content/Characters/Mannequins/Meshes/SK_Mannequin.uasset:
	 *   RelativeLocation = (-7.012, +2.049, 0.0) cm, RelativeRotation = FRotator(0, +90, 0).
	 */
	SPACEGAME_API FTransform CanonicalHandGripInHandR();

	/**
	 * Canonical SK_Mannequin HandGrip_L socket transform relative to the hand_l wrist bone.
	 * Extracted directly from Content/Characters/Mannequins/Meshes/SK_Mannequin.uasset:
	 *   RelativeLocation = (+7.521, -2.529, 0.0) cm, RelativeRotation = FRotator(0, +90, 180).
	 */
	SPACEGAME_API FTransform CanonicalHandGripInHandL();
	/** How a tablet lies on the left hand, in hand_l. */
	SPACEGAME_API FTransform TabletInHandL();

	/** Returns the read-only catalog of all calibrated weapon and handheld prop mount specs. */
	SPACEGAME_API TArrayView<const FSpaceHeldPropMountSpec> HeldPropMountCatalog();

	/** Looks up a calibrated mount spec by HeldPropId (case-insensitive FName). Returns true if found. */
	SPACEGAME_API bool FindHeldPropMountSpec(FName InHeldPropId, FSpaceHeldPropMountSpec& OutSpec);

	/**
	 * Resolves the attach bone/socket name on BodyMesh and the exact relative transform to apply for Spec.
	 * Automatically bridges missing HandGrip_R (on UE 5.8 MetaHuman body skeletons) onto hand_r via
	 * CanonicalHandGripInHandR() while preserving non-uniform RelativeScale without shear.
	 */
	SPACEGAME_API FTransform ResolveHeldPropAttachment(
		const USkeletalMeshComponent* BodyMesh,
		const FSpaceHeldPropMountSpec& Spec,
		FName& OutAttachBoneOrSocket);

	/** Guarded load of /Game/Animation/Blueprints/ABP_SpaceMetaHuman_Body (falls back cleanly to USpaceAnimInstance). */
	SPACEGAME_API UClass* ResolveBodyAnimClass();

	/** Guarded load of /Game/Animation/Blueprints/ABP_SpaceMetaHuman_Face (defaults cleanly to USpaceFaceAnimInstance). */
	SPACEGAME_API UClass* ResolveFaceAnimClass();

	/** Locates the Face USkeletalMeshComponent tagged "SpaceMetaHumanFace" attached to Owner (nullptr if absent). */
	SPACEGAME_API USkeletalMeshComponent* FindFaceComponent(AActor* Owner);

	/** Evaluates Face/URO/Groom LOD tier enforcing < 18 m & ActiveNearFaceCount < 16 -> NearRigLogic, 18..45 m -> Mid, > 45 m -> Far. */
	SPACEGAME_API EFaceLodTier EvaluateFaceLodTier(float ViewerDistanceCm, int32 ActiveNearFaceCount);

	/**
	 * Resolves whether a UGroomComponent should force Hair Cards (`bUseCards`) for a given LOD tier.
	 * - Never forces Cards when the groom asset lacks valid Cards geometry.
	 * - ALWAYS forces Cards when Strands were trimmed to <= 1 dummy curve (`bAssetHasUsableStrands == false`,
	 *   as exported by MetaHuman Creator OPTIMIZED/MEDIUM pipeline) and valid Cards exist, preventing both
	 *   100% bald characters and HairStrandsVoxelization crashes on planetary LWC coordinates.
	 * - Respects `bSpecRequestsCards` at Near/Mid when full Strands exist, and enables Cards at FarCards when valid.
	 */
	SPACEGAME_API bool ResolveGroomUseCards(
		bool bSpecRequestsCards,
		bool bAssetHasValidCards,
		EFaceLodTier LodTier,
		bool bAssetHasUsableStrands = true);

	/**
	 * Resolves the exact `SetForcedLOD` index for a UGroomComponent.
	 * When `bUseCards` is true and `FirstValidCardsLod >= 0`, locks to `FirstValidCardsLod` (e.g. LOD 3 on
	 * MetaHuman Creator OPTIMIZED/MEDIUM grooms whose Cards mesh only populates LOD 3) so UE 5.8's
	 * `GroomManager` never evaluates `Cards.IsValid(0) == false -> EHairGeometryType::NoneGeometry`.
	 */
	SPACEGAME_API int32 ResolveGroomForcedLod(
		bool bUseCards,
		int32 FirstValidCardsLod,
		EFaceLodTier LodTier);

	/** Returns the read-only catalog of all 16 assembled MetaHuman presets from `/MetaHumanCrowdContent`. */
	SPACEGAME_API TArrayView<const FSpaceCrowdPresetSpec> CrowdSamplePresets();

	/** Returns the read-only catalog of all 16 ChaosCloth outfit pieces (5 Tops, 5 Bottoms, 6 Shoes) from `/MetaHumanCrowdContent`. */
	SPACEGAME_API TArrayView<const FSpaceCrowdOutfitPieceSpec> CrowdSampleOutfits();

	/**
	 * Deterministically resolves a 3-piece layered outfit (Top + Bottom + Shoes) matched to Archetype & BodyBuild.
	 * When `bRequirePackagesOnDisk` is true, filters to pieces whose `/MetaHumanCrowdContent/...` packages exist on disk.
	 */
	SPACEGAME_API FSpaceCrowdOutfitTriplet ResolveCrowdOutfitTriplet(
		ESpaceNpcArchetype Archetype,
		ESpaceCrowdBodyBuild BodyBuild,
		int32 Seed,
		bool bRequirePackagesOnDisk = true);

	/** Evaluates all 13 official UE 5.8 MetaHuman CTRL_expressions_* DNA curves strictly clamped to [0, 1]. */
	SPACEGAME_API FRigLogicCurveFrame EvaluateRigLogicDnaCurves(const FSpaceNpcAnimBridgeState& Bridge);

	/** Maps a gameplay role name (plus optional region hint such as "mos_karran" or "meridian") to an ESpaceNpcArchetype. */
	SPACEGAME_API ESpaceNpcArchetype ResolveArchetypeForRole(const FString& Role, const FString& RegionHint = FString());

	/** Returns the canonical human-readable identifier for an ESpaceNpcArchetype. */
	SPACEGAME_API const TCHAR* ArchetypeName(ESpaceNpcArchetype Archetype);

	/** Resolves a deterministic per-NPC appearance spec (outfit zones, skin melanin/roughness, hair tint/melanin) for an archetype & seed. */
	SPACEGAME_API FSpaceMetaHumanAppearanceSpec ResolveAppearanceSpecForArchetype(ESpaceNpcArchetype Archetype, int32 Seed);

	/** Resolves a deterministic per-NPC appearance spec directly from Role, Seed, and optional RegionHint. */
	SPACEGAME_API FSpaceMetaHumanAppearanceSpec ResolveAppearanceSpec(const FString& Role, int32 Seed, const FString& RegionHint = FString());

	/**
	 * Applies dynamic material parameter overrides from Spec across BodyMesh and attached MetaHuman ExtraParts
	 * (garment torso/jacket/legs/boots/trim zones, subtle skin melanin/roughness variation, and hair/groom tint/melanin).
	 * Returns the number of dynamic material instances configured.
	 */
	SPACEGAME_API int32 ApplyAppearanceOverrides(
		USkeletalMeshComponent* BodyMesh,
		const TArray<USceneComponent*>& ExtraParts,
		const FSpaceMetaHumanAppearanceSpec& Spec);

	/** Returns the canonical human-readable identifier for an ESpaceFacialMood. */
	SPACEGAME_API const TCHAR* FacialMoodName(ESpaceFacialMood Mood);

	/** Resolves the active ESpaceFacialMood from live NPC bridge state (combat/aiming, social venue, rest/sleep, mood, HitReact). */
	SPACEGAME_API ESpaceFacialMood ResolveFacialMood(const FSpaceNpcAnimBridgeState& Bridge, float HitReactAlpha = 0.0f);

	/**
	 * Evaluates the full 40-curve procedural RigLogic Expressive Facial State Machine strictly in [0, 1]:
	 *   - 19 mood/expression DNA curves (smile, frown, brow raise/furrow, cheek raise, squint, nose wrinkle, lid press, jaw clench)
	 *   - 2 natural blink cadence curves with deterministic micro-asymmetry & double-blinks
	 *   - 8 eye-dart saccade + gaze target curves
	 *   - 11 speech lip & jaw articulation curves
	 */
	SPACEGAME_API FRigLogicCurveFrame EvaluateExpressiveRigLogicCurves(const FSpaceFacialStateInput& Input);

	/** Bridge-driven convenience overload resolving ESpaceFacialMood from Bridge and evaluating all 40 expressive RigLogic curves. */
	SPACEGAME_API FRigLogicCurveFrame EvaluateExpressiveRigLogicCurves(
		const FSpaceNpcAnimBridgeState& Bridge,
		float TimeSec,
		uint32 PersonalitySeed,
		float LookYawRad = 0.0f,
		float LookPitchRad = 0.0f,
		float MoodWeight = 1.0f,
		float HitReactAlpha = 0.0f);

	/**
	 * Applies Near RigLogic Face AnimInstance (live DNA mood curves, autonomous blinking, eye gaze + micro-saccades,
	 * and speech lip-sync), Mid LeaderPose + URO, or Far Groom cards to Owner.
	 * Returns the resolved EFaceLodTier.
	 */
	SPACEGAME_API EFaceLodTier UpdateFaceLodAndRigLogic(
		AActor* Owner,
		const FSpaceNpcAnimBridgeState& Bridge,
		int32 ActiveNearFaceCount,
		float LookYawRad = 0.0f,
		float LookPitchRad = 0.0f,
		float MoodWeight = 1.0f);

	/** True if any assembled MetaHuman role was found under /Game/MetaHumans. */
	SPACEGAME_API bool HasAnyBuilt();

	/** Returns sorted list of all discovered built role names (e.g. pilot, dock_master, officer, ...). */
	SPACEGAME_API TArray<FString> BuiltRoles();

	/**
	 * True when single canonical slim MetaHuman NPC mode is active (`space.NpcSingleArchetype=1`, opt-in
	 * while locking in NPC furniture/pose/outfit foundations; pass `-MultiArchetypeNpcs` or set
	 * `space.NpcSingleArchetype=0` to re-enable the full multi-build crowd catalog without rewriting).
	 */
	SPACEGAME_API bool IsSingleArchetypeNpcModeEnabled();

	/** Canonical slimmer narrow-build MetaHuman preset key (`crowd_average_male_01`, m_med_nrw, 1.799 m). */
	SPACEGAME_API const TCHAR* CanonicalSlimNpcRoleKey();

	/** Clears the cached registry so newly built assets or cast.json edits are picked up. */
	SPACEGAME_API void ReloadRegistry();
}
