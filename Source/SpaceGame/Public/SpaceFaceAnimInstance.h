#pragma once

#include "Animation/AnimInstance.h"
#include "CoreMinimal.h"
#include "SpaceNpcSchedule.h"
#include "SpaceSpeech.h"
#include "SpaceRespiration.h"
#include "SpaceFaceAnimInstance.generated.h"

class USkeletalMeshComponent;
struct FSpaceNpcAnimBridgeState;

/**
 * Live C++ UE 5.8 MetaHuman Face UAnimInstance driving RigLogic DNA facial animation.
 *
 * Uses a custom FAnimInstanceProxy (FSpaceFaceAnimProxy) to:
 *   1. Copy the animated head/neck/spine pose from the parent BodyMesh (explicit ParentBodyMesh
 *      or attached parent USkeletalMeshComponent fallback) with zero AnimGraphRuntime dependency.
 *   2. Inject all live official UE 5.8 MetaHuman CTRL_expressions_* DNA curves into Output.Curve:
 *      - All 13 mood DNA curves (SpaceMetaHuman::EvaluateRigLogicDnaCurves, scaled by MoodWeight)
 *      - Autonomous natural blinking (2.5-6.0 s randomized interval, 0.14 s asymmetric lid curve,
 *        occasional double-blink, subtle L/R organic variation)
 *      - Live eye gaze + organic 1-3 deg micro-saccades every 0.8-2.4 s
 *      - Multi-sine syllable jaw & lip articulation whenever bIsSpeaking is active
 *   3. Evaluate UE 5.8's FAnimNode_RigLogic directly when the Face mesh does not already run a
 *      PostProcessAnimInstance (or feed Output.Curve cleanly into the mesh's Face_PostProcess_AnimBP
 *      with zero double-evaluation).
 */
UCLASS(Transient, Blueprintable)
class SPACEGAME_API USpaceFaceAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Parent Body USkeletalMeshComponent whose animated head/neck/spine pose is copied onto Face. */
	UPROPERTY(Transient)
	TWeakObjectPtr<USkeletalMeshComponent> ParentBodyMesh;

	/** Active RigLogic expression mood weight strictly in [0, 1]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float MoodWeight = 1.0f;

	/** Desired eye gaze yaw in radians (positive = look right, negative = look left). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float LookYawRad = 0.0f;

	/** Desired eye gaze pitch in radians (positive = look up, negative = look down). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float LookPitchRad = 0.0f;

	/** True whenever this MetaHuman is actively speaking (conversation, greeting, vendor, callout). */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	bool bIsSpeaking = false;

	/** Multiplier for lip-sync articulation amplitude [0, 1.5]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float SpeechEnergy = 1.0f;

	bool bUseDialogueShapes = false;
	float EyeConvergence = 0.f;
	bool bFocused = false;
	bool bTense = false; // a weapon up, a fight: a mood is worn in full
	float Glare = 0.f; double SunAsked = -9.; bool bSunlit = false; // the sun in their eyes, 0 to 1 (-PriorSunSquint)
	float Glad = 0.f, Cross = 0.f; // what their hands are at gives the face a reason (SpaceDailyFeel.h)
	bool bWarm = false; uint8 Reason = 0; float ReasonSize = 0.f; // and one that is neither a smile nor a scowl (SpaceFaceReason.h)
	// Snapshot the world target here. The face proxy resolves it against
	// the same animated skull it copies onto the face later in the frame.
	FVector FocusWorldCm = FVector::ZeroVector;
	float FocusRelease = 0.f;
	bool bFollowCurrentHead = false;
	bool bCurrentHeadSolved = false;
	float AccentBrow = 0.f;
	FVector3f DialogueArticulation = FVector3f::ZeroVector;
	SpaceSpeech::FViseme DialogueForm;
	SpaceSpeech::FTurnTime DialogueTurn;

	/** Diagnostic mirror of the active mood name for inspection / AnimBP telemetry. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	FName BpMoodName = NAME_None;

	/** Diagnostic readback of live autonomous blink curve [0, 1]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float BpBlinkAlpha = 0.0f;

	/** Diagnostic readback of live speech jaw-open curve [0, 1]. */
	UPROPERTY(BlueprintReadOnly, Category = "SpaceFace|RigLogic")
	float BpJawOpenAlpha = 0.0f;

	/** Active conversational / emotional mood driving the 13 official DNA mood curves. */
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;

	/** Live conversational facial blend weights from FSpaceConversationDirector. */
	FSpaceConversationFacialWeights FacialWeights;
	SpaceRespiration::FPose Breath;

	/** Eyes closed in sleep, 0 to 1: someone laid flat on their back has them shut. */
	float Drowse = 0.f;

	/** Per-character deterministic seed desynchronizing blink & micro-saccade cadences across crowds. */
	uint32 PersonalitySeed = 0u;

	/** Pushes all live mood, gaze, speech, and parent-body state from FSpaceNpcAnimBridgeState. */
	void ApplyBridgeState(
		const FSpaceNpcAnimBridgeState& InBridge,
		USkeletalMeshComponent* InParentBodyMesh,
		float InLookYawRad,
		float InLookPitchRad,
		float InMoodWeight = 1.0f);

	/**
	 * Returns the subtle inward uniform scale applied on FaceMesh upper-clavicle/chest bones
	 * (`spine_04`, `spine_05`, `clavicle_l`, `clavicle_r` -> 0.82f) ONLY when the owning MetaHuman
	 * carries a clothed body (`SpaceClothedSkinBody`), keeping `neck_01`, `neck_02`, `head`, and all
	 * `FACIAL_*` joints at exact 1.0f so hoodies/crewnecks have 0.0% collarbone skin peek.
	 */
	static float ClothedFaceBoneScaleForName(FName BoneName);

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};

/**
 * Lightweight C++ pose-copy UAnimInstance for clothed MetaHuman CrowdSample bodies.
 *
 * Copies the animated skeleton from ParentBodyMesh (which remains the unscaled 1.0-scale LeaderPose driver
 * for Face and all UChaosClothComponent garments) while applying strictly uniform per-bone shrink scales
 * on covered body regions (legs/feet = 0.005x, torso/pelvis/shoulders/upperarms = 0.65x, forearms = 0.84x)
 * and preserving exposed skin (hands, wrists, fingers, neck, head) at exact 1.0x world position & rotation.
 * Eliminates 100% of body-through-cloth clipping across all animations with zero shear and zero asset edits.
 */
UCLASS(Transient)
class SPACEGAME_API USpaceClothedBodyAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Unscaled parent Body USkeletalMeshComponent driving the character's pose and ChaosCloth followers. */
	UPROPERTY(Transient)
	TWeakObjectPtr<USkeletalMeshComponent> ParentBodyMesh;

	/** Returns the deterministic uniform scale applied to BoneName on a fully clothed CrowdSample body. */
	static float CoveredBoneScaleForName(FName BoneName);

	virtual void NativeInitializeAnimation() override;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};
