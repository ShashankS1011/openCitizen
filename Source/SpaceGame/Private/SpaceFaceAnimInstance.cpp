#include "SpaceFaceAnimInstance.h"
#include "SpaceRestFace.h"
#include "SpaceFaceReason.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

#include "AnimNode_RigLogic.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ReferenceSkeleton.h"
#include "SpaceAnimInstance.h"
#include "SpaceBodyWaits.h"
#include "SpaceDailyLife.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "SpaceCloudscape.h"
#include "SpaceEyeContact.h"
#include "SpaceMetaHuman.h"
#include "SpaceSpokenFaces.h"
#include "SpacePortraitResponse.h"
#include "SpaceReplyFace.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"

namespace
{
	uint32 NextFacePrng(uint32& State)
	{
		if (State == 0u)
		{
			State = 0x9E3779B9u;
		}
		State ^= State << 13;
		State ^= State >> 17;
		State ^= State << 5;
		return State;
	}

	float RandRange01(uint32& State, const float MinVal, const float MaxVal)
	{
		const uint32 Bits = NextFacePrng(State) >> 8;
		const float Unit = static_cast<float>(Bits) * (1.0f / 16777216.0f);
		return MinVal + (MaxVal - MinVal) * Unit;
	}

	ESpaceNpcMood ConversationToNpcMood(const ESpaceConversationMood InMood)
	{
		switch (InMood)
		{
		case ESpaceConversationMood::Cheerful:  return ESpaceNpcMood::Cheerful;
		case ESpaceConversationMood::Defensive: return ESpaceNpcMood::Defensive;
		case ESpaceConversationMood::Angry:     return ESpaceNpcMood::Angry;
		default:                                return ESpaceNpcMood::Neutral;
		}
	}

	FName MoodToName(const ESpaceConversationMood InMood)
	{
		switch (InMood)
		{
		case ESpaceConversationMood::Cheerful:  return FName(TEXT("Cheerful"));
		case ESpaceConversationMood::Defensive: return FName(TEXT("Defensive"));
		case ESpaceConversationMood::Angry:     return FName(TEXT("Angry"));
		default:                                return FName(TEXT("Neutral"));
		}
	}

	/**
	 * NaN/zero-scale-safe replacement for BoneCS.GetRelativeTransform(ParentCS):
	 * prevents division-by-zero / giant stretched-line vertex spikes if any parent bone on BodyMesh
	 * has a collapsed/hidden scale or non-finite transform during 1P/3P transitions.
	 */
	bool SafeGetRelativeTransform(const FTransform& BoneCS, const FTransform& ParentCS, FTransform& OutRelative)
	{
		if (BoneCS.ContainsNaN() || ParentCS.ContainsNaN())
		{
			return false;
		}
		FTransform SafeParent = ParentCS;
		FVector SafeScale = SafeParent.GetScale3D();
		constexpr double MinScale = 1.0e-3;
		if (FMath::Abs(SafeScale.X) < MinScale) { SafeScale.X = (SafeScale.X < 0.0) ? -MinScale : MinScale; }
		if (FMath::Abs(SafeScale.Y) < MinScale) { SafeScale.Y = (SafeScale.Y < 0.0) ? -MinScale : MinScale; }
		if (FMath::Abs(SafeScale.Z) < MinScale) { SafeScale.Z = (SafeScale.Z < 0.0) ? -MinScale : MinScale; }
		SafeParent.SetScale3D(SafeScale);

		FTransform Rel = BoneCS.GetRelativeTransform(SafeParent);
		if (Rel.ContainsNaN())
		{
			return false;
		}
		// Reject runaway relative offsets (> 50 m local bone jump = guaranteed skinned-mesh spike).
		if (Rel.GetLocation().SizeSquared() > (5000.0 * 5000.0))
		{
			return false;
		}
		Rel.NormalizeRotation();
		OutRelative = Rel;
		return true;
	}

	struct FSpaceFaceAnimProxy;

	/**
	 * Internal upstream FAnimNode_Base wired into FAnimNode_RigLogic::AnimSequence via SetLinkNode.
	 * Copies the parent BodyMesh head/neck/spine transforms into Output.Pose and writes all live
	 * official UE 5.8 MetaHuman CTRL_expressions_* DNA curves into Output.Curve right before
	 * FAnimNode_RigLogic runs its DNA solver.
	 */
	struct FSpaceFaceSourceNode : public FAnimNode_Base
	{
		const FSpaceFaceAnimProxy* OwnerProxy = nullptr;

		virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override
		{
			FAnimNode_Base::Initialize_AnyThread(Context);
		}

		virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override
		{
			FAnimNode_Base::CacheBones_AnyThread(Context);
		}

		virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override
		{
			FAnimNode_Base::Update_AnyThread(Context);
		}

		virtual void Evaluate_AnyThread(FPoseContext& Output) override;

		virtual void GatherDebugData(FNodeDebugData& DebugData) override
		{
			DebugData.AddDebugItem(TEXT("SpaceFaceSourceNode"));
		}
	};

	// All anchors are in the local space of the body head joint. No face
	// sockets are read while the face is being evaluated, and a wardrobe
	// swap invalidates the cache together with the pose copy map.
	struct FSpaceEyeRig
	{
		int32 HeadIndex = INDEX_NONE;
		FQuat Rest = FQuat::Identity;
		FVector Left = FVector::ZeroVector, Right = FVector::ZeroVector;
		SpaceEyeContact::FPair Optical;
		FQuat PreviousFrame = FQuat::Identity;
		bool bTracking = false;

		void Bind(const FReferenceSkeleton& Body, const FReferenceSkeleton& Face)
		{
			*this = {};
			HeadIndex = Body.FindBoneIndex(TEXT("head"));
			if (HeadIndex == INDEX_NONE) { return; }
			for (int32 Joint = HeadIndex; Joint != INDEX_NONE; Joint = Body.GetParentIndex(Joint))
			{
				Rest = Body.GetRefBonePose()[Joint].GetRotation() * Rest;
			}
			Rest.Normalize();
			const int32 FaceHead = Face.FindBoneIndex(TEXT("head"));
			const auto Offset = [&](FName Name) -> FVector
			{
				if (FaceHead == INDEX_NONE) { return FVector::ZeroVector; }
				int32 I = Face.FindBoneIndex(Name);
				FTransform Local = FTransform::Identity;
				while (I != INDEX_NONE && I != FaceHead)
				{
					Local = Local * Face.GetRefBonePose()[I];
					I = Face.GetParentIndex(I);
				}
				return I == FaceHead ? Local.GetLocation() : FVector::ZeroVector;
			};
			Left = Offset(TEXT("FACIAL_L_Eye"));
			Right = Offset(TEXT("FACIAL_R_Eye"));
			const double Gap = FVector::Distance(Left,Right);
			if (!(Gap > 4. && Gap < 8.5 && Left.Size() < 20. && Right.Size() < 20.))
			{
				Left = Rest.UnrotateVector(FVector(3.15,8.4,6.1));
				Right = Rest.UnrotateVector(FVector(-3.15,8.4,6.1));
				return;
			}
			static const bool bAlignPupils = !FParse::Param(FCommandLine::Get(),TEXT("NoPupilAlignment"));
			if (bAlignPupils)
			{
				const auto Bias = [&](FName Pupil, const FVector& Eye)
				{
					const FVector Axis = Rest.RotateVector(Offset(Pupil) - Eye);
					return SpaceEyeContact::OpticalOffset(Axis.X,Axis.Y,Axis.Z);
				};
				Optical.Left = Bias(TEXT("FACIAL_L_Pupil"),Left);
				Optical.Right = Bias(TEXT("FACIAL_R_Pupil"),Right);
			}
		}

		bool Solve(const FTransform& Head, const FVector& Target, float Release,
			float& Yaw, float& Pitch, float& Convergence, float& LastYaw, float& LastPitch,
			SpaceEyeContact::FPair& Correction)
		{
			const FQuat Frame = (Head.GetRotation() * Rest.Inverse()).GetNormalized();
			const FVector L = Frame.UnrotateVector(Target - Head.TransformPosition(Left));
			const FVector R = Frame.UnrotateVector(Target - Head.TransformPosition(Right));
			if (L.Y <= 12. || R.Y <= 12. || L.ContainsNaN() || R.ContainsNaN()) { return false; }
			const FVector Mid = (L + R) * .5;
			const auto Angles = [](const FVector& V) { return SpaceEyeContact::Angles(V.X,V.Y,V.Z); };
			const auto Centre = Angles(Mid);
			Correction.Left = SpaceEyeContact::Relative(Angles(L),Centre,Optical.Left);
			Correction.Right = SpaceEyeContact::Relative(Angles(R),Centre,Optical.Right);
			Yaw = FMath::Clamp(Centre.Yaw + .129f * Release, -.49f, .49f);
			Pitch = FMath::Clamp(Centre.Pitch - .085f * FMath::Abs(Release), -.32f, .32f);
			Convergence = FMath::Clamp(static_cast<float>(FMath::Atan2(.5*FVector::Distance(L,R),Mid.Size())), 0.f, .055f);

			// Smooth a change of fixation, not the head's rotation underneath
			// it. Carry the last line of sight into this frame before filtering.
			if (bTracking)
			{
				const double Planar = FMath::Cos(LastPitch);
				const FVector Ray(-FMath::Sin(LastYaw)*Planar,FMath::Cos(LastYaw)*Planar,FMath::Sin(LastPitch));
				const FVector Carried = Frame.UnrotateVector(PreviousFrame.RotateVector(Ray));
				if (Carried.Y > .5)
				{
					const auto Prior = Angles(Carried);
					LastYaw = Prior.Yaw;
					LastPitch = Prior.Pitch;
				}
			}
			PreviousFrame = Frame;
			return true;
		}
	};

	struct FSpaceFaceAnimProxy : public FAnimInstanceProxy
	{
		explicit FSpaceFaceAnimProxy(UAnimInstance* Instance)
			: FAnimInstanceProxy(Instance)
		{
		}

		virtual void Initialize(UAnimInstance* InAnimInstance) override
		{
			FAnimInstanceProxy::Initialize(InAnimInstance);
			SourceNode.OwnerProxy = this;
			RigLogicNode.AnimSequence.SetLinkNode(&SourceNode);
			bRigLogicInitialized = false;
			CachedRigMesh = nullptr;
			CachedBoneSerial = 0u;
			CachedMapBodyMesh = nullptr;
			CachedMapFaceMesh = nullptr;
			FaceToBodyBoneMap.Reset();
			FaceCollarboneScales.Reset();
			bOwnerHasClothedSkinBody = false;
			EyeRig = {};
			Contact = {};
			LipRelease = {};
			TurnPose = {};
			TurnTail = 0.f;
		}

		virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

			USpaceFaceAnimInstance* FaceOwner = Cast<USpaceFaceAnimInstance>(InAnimInstance);
			if (!FaceOwner)
			{
				return;
			}

			const float StepDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
			FaceClockSec += StepDt;

			// Seed PRNG once per character so crowds never blink or saccade in unison.
			if (!bPrngSeeded)
			{
				uint32 Seed = FaceOwner->PersonalitySeed;
				if (Seed == 0u)
				{
					if (const AActor* OwningActor = FaceOwner->GetOwningActor())
					{
						Seed = GetTypeHash(OwningActor->GetFName()) ^ static_cast<uint32>(OwningActor->GetUniqueID() * 2654435761u);
					}
					else
					{
						Seed = static_cast<uint32>(FaceOwner->GetUniqueID() * 2654435761u);
					}
				}
				PrngState = (Seed != 0u) ? Seed : 0x51A7F321u;
				bPrngSeeded = true;
				NextBlinkCountdownSec = RandRange01(PrngState, 0.6f, 4.2f);
				NextSaccadeCountdownSec = RandRange01(PrngState, 0.3f, 1.8f);
				SpeechPhaseOffset = RandRange01(PrngState, 0.0f, UE_TWO_PI);
				RestSmile.Begin(PrngState); Idle.Begin(PrngState); Worked.Begin(PrngState);
			}

			// Snapshot live mood, gaze, and speech parameters on the Game Thread.
			Mood = FaceOwner->Mood;
			MoodWeight = FMath::Clamp(FaceOwner->MoodWeight, 0.0f, 1.0f);
			TargetLookYawRad = FMath::Clamp(FaceOwner->LookYawRad, -0.75f, 0.75f);
			TargetLookPitchRad = FMath::Clamp(FaceOwner->LookPitchRad, -0.50f, 0.50f);
			bIsSpeaking = FaceOwner->bIsSpeaking;
			bUseDialogueShapes = FaceOwner->bUseDialogueShapes;
			bFocused = FaceOwner->bFocused;
			bTense = FaceOwner->bTense; Glad = FaceOwner->Glad; Cross = FaceOwner->Cross; Reason = FaceOwner->Reason; ReasonSize = FaceOwner->ReasonSize; bWarm = FaceOwner->bWarm;
			SunIn += (FaceOwner->Glare-SunIn)*(1.f-FMath::Exp(-StepDt*(FaceOwner->Glare > SunIn ? 3.2f : 1.1f))); // (screwed up in a moment, let go slowly)
			Brow = FaceOwner->AccentBrow;
			Articulation = FaceOwner->DialogueArticulation;
			Form = FaceOwner->DialogueForm;
			SpeechEnergy = FMath::Clamp(FaceOwner->SpeechEnergy, 0.0f, 1.5f);
			FacialWeights = FaceOwner->FacialWeights;
			Breath = FaceOwner->Breath;
			Drowse = FMath::FInterpConstantTo(Drowse, FaceOwner->Drowse, StepDt, 1.6f);
			static const bool bExpressive = !FParse::Param(FCommandLine::Get(),TEXT("PriorReplyFaces")) &&
				!FParse::Param(FCommandLine::Get(),TEXT("LegacyPortrait"));
			if (bExpressive && FaceOwner->DialogueTurn.Time >= 0.f)
			{
				const bool bGuarded = Mood == ESpaceConversationMood::Angry || Mood == ESpaceConversationMood::Defensive;
				TurnPose.Follow(SpaceReplyFace::FContour::At(FaceOwner->DialogueTurn,Brow,FaceOwner->FocusRelease,
					Mood == ESpaceConversationMood::Cheerful,bGuarded),StepDt);
				TurnTail = .88f;
			}
			else if (TurnTail > 0.f)
			{
				TurnTail -= StepDt;
				if (TurnTail > 0.f) { TurnPose.Follow({},StepDt); }
				else { TurnPose = {}; }
			}

			// Detect whether the Face SkeletalMeshComponent already runs a PostProcessAnimInstance
			// (e.g. MetaHuman's baked Face_PostProcess_AnimBP with RigLogic) to avoid double-solving.
			USkeletalMeshComponent* FaceComp = GetSkelMeshComponent();
			bFaceHasActivePostProcess = (FaceComp != nullptr
				&& FaceComp->GetPostProcessInstance() != nullptr
				&& !FaceComp->GetDisablePostProcessBlueprint());

			// Detect whether the owning MetaHuman has a clothed body (`SpaceClothedSkinBody`) so we apply
			// the lower face mesh correction under high collars
			// while leaving neck_01/neck_02/head and all FACIAL_* joints at exact 1.0x scale.
			// The face includes the upper chest. A sealed uniform has no extra
			// skin component, but still needs that chest tucked under its collar.
			bOwnerHasClothedSkinBody = false;
			if (const AActor* OwningActor = FaceOwner->GetOwningActor())
			{
				static const FName ClothedBodyTag(TEXT("SpaceClothedSkinBody"));
				static const FName UniformTag(TEXT("SpaceCustomUniform"));
				TInlineComponentArray<USkeletalMeshComponent*, 8> ActorSkelComps;
				OwningActor->GetComponents<USkeletalMeshComponent>(ActorSkelComps);
				for (const USkeletalMeshComponent* SkelComp : ActorSkelComps)
				{
					if (SkelComp && (SkelComp->ComponentHasTag(ClothedBodyTag) || SkelComp->ComponentHasTag(UniformTag)))
					{
						bOwnerHasClothedSkinBody = true;
						break;
					}
				}
			}

			// Resolve parent BodyMesh (explicit ParentBodyMesh, falling back to attached parent).
			USkeletalMeshComponent* BodyComp = FaceOwner->ParentBodyMesh.Get();
			if (!BodyComp && FaceComp)
			{
				BodyComp = Cast<USkeletalMeshComponent>(FaceComp->GetAttachParent());
			}

			bHasValidBodySnapshot = false;
			if (BodyComp && FaceComp)
			{
				const USkeletalMesh* BodySkelMesh = BodyComp->GetSkeletalMeshAsset();
				const USkeletalMesh* FaceSkelMesh = FaceComp->GetSkeletalMeshAsset();
				const TArray<FTransform>& BodyCS = BodyComp->GetComponentSpaceTransforms();
				if (BodySkelMesh && FaceSkelMesh && BodyCS.Num() > 0)
				{
					if (BodySkelMesh != CachedMapBodyMesh || FaceSkelMesh != CachedMapFaceMesh)
					{
						RebuildFaceToBodyBoneMap(BodySkelMesh, FaceSkelMesh);
					}
					CachedBodyCompSpaceTransforms = BodyCS;
					bHasValidBodySnapshot = (FaceToBodyBoneMap.Num() > 0);
				}
			}

			SpaceEyeContact::FPair Correction;
			float DesiredConvergence = FaceOwner->EyeConvergence;
			bool bSolved = false;
			if (FaceOwner->bFollowCurrentHead && bHasValidBodySnapshot && FaceComp &&
				CachedBodyCompSpaceTransforms.IsValidIndex(EyeRig.HeadIndex))
			{
				const FTransform Head = CachedBodyCompSpaceTransforms[EyeRig.HeadIndex] * FaceComp->GetComponentTransform();
				bSolved = EyeRig.Solve(Head, FaceOwner->FocusWorldCm, FaceOwner->FocusRelease,
					TargetLookYawRad, TargetLookPitchRad, DesiredConvergence, SmoothedLookYawRad, SmoothedLookPitchRad, Correction);
			}
			EyeRig.bTracking = bSolved;
			Contact.Follow(bSolved,Correction,StepDt);
			Convergence = FMath::Lerp(Convergence, DesiredConvergence, 1.f - FMath::Exp(-20.f * StepDt));
			const bool bSpokenFaces = SpaceSpokenFaces::Enabled() && Cast<ASpaceNpc>(FaceOwner->GetOwningActor()) != nullptr;
			BlinkOnATurn(FaceComp, StepDt);
			StepAutonomousFacialState(StepDt, bSpokenFaces, DeltaSeconds);
			LayOwnFace(BodyComp, FaceOwner->PersonalitySeed, StepDt);
			LayReason(StepDt);
			LaySun();
			KeepEyesOpen(StepDt);
			Trace(FaceOwner->GetOwningActor());
			FaceOwner->bCurrentHeadSolved = bSolved;
			FaceOwner->BpMoodName = MoodToName(Mood);
			FaceOwner->BpBlinkAlpha = LastBlinkAlpha;
			FaceOwner->BpJawOpenAlpha = LastJawOpenAlpha;
		}

		virtual void UpdateAnimationNode(const FAnimationUpdateContext& InContext) override
		{
			if (!bFaceHasActivePostProcess && bRigLogicInitialized)
			{
				RigLogicNode.Update_AnyThread(InContext);
			}
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceFaceRig);
			const FBoneContainer& TargetBones = Output.Pose.GetBoneContainer();
			if (!TargetBones.IsValid() || Output.Pose.GetNumBones() <= 0)
			{
				Output.ResetToRefPose();
				return true;
			}

			if (bFaceHasActivePostProcess)
			{
				// Face mesh already executes its own PostProcess RigLogic AnimBP right after us:
				// output the copied body pose + all live CTRL_expressions_* DNA curves cleanly.
				EvaluateSourcePoseAndCurves(Output);
				return true;
			}

			// No PostProcessAnimBP active on the Face mesh: run UE 5.8's FAnimNode_RigLogic directly!
			if (!bRigLogicInitialized)
			{
				SourceNode.OwnerProxy = this;
				RigLogicNode.AnimSequence.SetLinkNode(&SourceNode);
				FAnimationInitializeContext InitContext(this);
				RigLogicNode.Initialize_AnyThread(InitContext);
				bRigLogicInitialized = true;
				CachedRigMesh = nullptr;
				CachedBoneSerial = 0u;
			}

			const USkeletalMesh* CurMesh = TargetBones.GetSkeletalMeshAsset();
			const uint32 CurSerial = static_cast<uint32>(TargetBones.GetSerialNumber());
			if (CurMesh != CachedRigMesh || CurSerial != CachedBoneSerial)
			{
				FAnimationCacheBonesContext CacheContext(this);
				RigLogicNode.CacheBones_AnyThread(CacheContext);
				CachedRigMesh = CurMesh;
				CachedBoneSerial = CurSerial;
			}

			RigLogicNode.Evaluate_AnyThread(Output);
			return true;
		}

		void EvaluateSourcePoseAndCurves(FPoseContext& Output) const
		{
			Output.ResetToRefPose();
			const FBoneContainer& TargetBones = Output.Pose.GetBoneContainer();
			if (!TargetBones.IsValid() || Output.Pose.GetNumBones() <= 0)
			{
				return;
			}

			// 1. Copy parent BodyMesh pose (root -> spine -> neck_01 -> neck_02 -> head) so the face
			//    follows body locomotion, aim offsets, and head look-at with zero drift, while all
			//    FACIAL_* child joints retain their exact local reference transforms for RigLogic.
			//    The face includes geometry over the shoulders. Pull its lower edge
			//    towards the upper spine while keeping the jaw and neck independent.
			if (bHasValidBodySnapshot && CachedBodyCompSpaceTransforms.Num() > 0)
			{
				const auto ResolveFaceBoneCS = [this](const int32 FaceMeshIdx, FTransform& OutCS) -> bool
				{
					if (!FaceToBodyBoneMap.IsValidIndex(FaceMeshIdx))
					{
						return false;
					}
					const int32 BodyBoneIdx = FaceToBodyBoneMap[FaceMeshIdx];
					if (BodyBoneIdx == INDEX_NONE || !CachedBodyCompSpaceTransforms.IsValidIndex(BodyBoneIdx))
					{
						return false;
					}
					OutCS = CachedBodyCompSpaceTransforms[BodyBoneIdx];
					if (bOwnerHasClothedSkinBody && FaceCollarboneScales.IsValidIndex(FaceMeshIdx))
					{
						const float TuckScale = FaceCollarboneScales[FaceMeshIdx];
						if (TuckScale != 1.0f)
						{
							OutCS.SetScale3D(OutCS.GetScale3D() * TuckScale);
							if (CachedBodyCompSpaceTransforms.IsValidIndex(UpperSpine))
							{
								const FVector Centre = CachedBodyCompSpaceTransforms[UpperSpine].GetLocation();
								OutCS.SetLocation(FMath::Lerp(Centre, OutCS.GetLocation(), static_cast<double>(TuckScale)));
							}
						}
					}
					return true;
				};

				for (const FCompactPoseBoneIndex CompactIdx : Output.Pose.ForEachBoneIndex())
				{
					const int32 FaceMeshIdx = TargetBones.MakeMeshPoseIndex(CompactIdx).GetInt();
					FTransform BoneCS = FTransform::Identity;
					if (!ResolveFaceBoneCS(FaceMeshIdx, BoneCS))
					{
						continue;
					}

					const FCompactPoseBoneIndex ParentCompactIdx = Output.Pose.GetParentBoneIndex(CompactIdx);
					if (ParentCompactIdx.IsValid())
					{
						const int32 ParentFaceMeshIdx = TargetBones.MakeMeshPoseIndex(ParentCompactIdx).GetInt();
						FTransform ParentCS = FTransform::Identity;
						if (ResolveFaceBoneCS(ParentFaceMeshIdx, ParentCS))
						{
							FTransform RelXf = FTransform::Identity;
							if (SafeGetRelativeTransform(BoneCS, ParentCS, RelXf))
							{
								Output.Pose[CompactIdx] = RelXf;
							}
						}
					}
					else if (!BoneCS.ContainsNaN())
					{
						Output.Pose[CompactIdx] = BoneCS;
					}
				}
				Output.Pose.NormalizeRotations();
			}

			// 2. Inject all evaluated official UE 5.8 MetaHuman CTRL_expressions_* DNA curves.
			for (const TPair<FName, float>& Entry : LiveCurveFrame)
			{
				Output.Curve.Set(Entry.Key, FMath::Clamp(Entry.Value, 0.0f, 1.0f));
			}
		}

	private:
		void RebuildFaceToBodyBoneMap(const USkeletalMesh* BodySkelMesh, const USkeletalMesh* FaceSkelMesh)
		{
			CachedMapBodyMesh = BodySkelMesh;
			CachedMapFaceMesh = FaceSkelMesh;
			FaceToBodyBoneMap.Reset();
			FaceCollarboneScales.Reset();

			const FReferenceSkeleton& BodyRef = BodySkelMesh->GetRefSkeleton();
			UpperSpine = BodyRef.FindBoneIndex(TEXT("spine_05"));
			const FReferenceSkeleton& FaceRef = FaceSkelMesh->GetRefSkeleton();
			EyeRig.Bind(BodyRef,FaceRef);
			Contact = {};
			const int32 FaceBoneCount = FaceRef.GetNum();
			FaceToBodyBoneMap.Init(INDEX_NONE, FaceBoneCount);
			FaceCollarboneScales.Init(1.0f, FaceBoneCount);

			for (int32 FaceIdx = 0; FaceIdx < FaceBoneCount; ++FaceIdx)
			{
				const FName BoneName = FaceRef.GetBoneName(FaceIdx);
				const int32 BodyIdx = BodyRef.FindBoneIndex(BoneName);
				if (BodyIdx != INDEX_NONE)
				{
					FaceToBodyBoneMap[FaceIdx] = BodyIdx;
				}
				FaceCollarboneScales[FaceIdx] = USpaceFaceAnimInstance::ClothedFaceBoneScaleForName(BoneName);
			}
		}

		/** -FaceTrace: what the faces do, ten times a second, into faces.csv beside the pictures (Tools/qa/body/faces.py). */
		void Trace(const AActor* Person)
		{
			static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("FaceTrace"));
			if (!bOn || !Person || !IsInGameThread() || FaceClockSec < TracedAt+.1f) { return; }
			TracedAt = FaceClockSec;
			static TUniquePtr<FArchive> File = [] { FString Folder; if (!FParse::Value(FCommandLine::Get(), TEXT("AutoQAShotDir="), Folder)) { Folder = FPaths::ProjectSavedDir(); } return TUniquePtr<FArchive>(IFileManager::Get().CreateFileWriter(*(Folder/TEXT("faces.csv")))); }();
			if (!File) { return; }
			static const FName Smile[] = {TEXT("CTRL_expressions_mouthCornerPullL"), TEXT("CTRL_expressions_mouthCornerPullR")}, Lid(TEXT("CTRL_expressions_eyeBlinkL")), Cheek(TEXT("CTRL_expressions_eyeCheekRaiseL")), Squint(TEXT("CTRL_expressions_eyeSquintInnerL")), Brow1(TEXT("CTRL_expressions_browDownL")),
				Right(TEXT("CTRL_expressions_eyeLookRightL")), Left(TEXT("CTRL_expressions_eyeLookLeftL")), Upper(TEXT("CTRL_expressions_eyeLookUpL")), Lower(TEXT("CTRL_expressions_eyeLookDownL"));
			const auto Of = [this](const FName K) { float V = 0.f; for (const TPair<FName, float>& E : LiveCurveFrame) { if (E.Key == K) { V = E.Value; } } return V; };
			const auto Line = StringCast<ANSICHAR>(*FString::Printf(TEXT("%.2f,%u,%d,%d,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f,%.2f,%.3f,%.2f,%d,%.2f\n"), FApp::GetCurrentTime(), Person->GetUniqueID(), static_cast<int32>(ConversationToNpcMood(Mood)), int32(bUseDialogueShapes), int32(bIsSpeaking), int32(bFocused),
				Of(Smile[0]), Of(Smile[1]), Of(Lid), Of(Cheek), Of(Squint), Of(Brow1), Of(Right)-Of(Left), Of(Upper)-Of(Lower), HeadFast, SunIn, Of(TEXT("CTRL_expressions_jawOpen")), RestSmile.Mood, int32(Reason), ReasonSize));
			File->Serialize(const_cast<ANSICHAR*>(Line.Get()), Line.Length());
			static int32 Lines = 0; if (++Lines % 200 == 0) { File->Flush(); }
		}

		/** Whoever turns the head quickly to something else mostly blinks as they set out: the more surely, the faster. One throw of the dice for each turn. */
		void BlinkOnATurn(const USkeletalMeshComponent* FaceComp, const float StepDt)
		{
			static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorHeadBlink"));
			SinceBlink = bBlinkActive ? 0.f : SinceBlink+StepDt;
			HeadTurns = FVector2f::ZeroVector;
			if (!FaceComp || StepDt <= 1.e-4f || !bHasValidBodySnapshot || !CachedBodyCompSpaceTransforms.IsValidIndex(EyeRig.HeadIndex)) { bHeadKnown = false; return; }
			const FQuat Now = FaceComp->GetComponentQuat()*CachedBodyCompSpaceTransforms[EyeRig.HeadIndex].GetRotation();
			const float Fast = bHeadKnown ? FMath::RadiansToDegrees(static_cast<float>(HeadWas.AngularDistance(Now)))/StepDt : 0.f;
			if (bHeadKnown && Fast < 900.f)
			{
				// (To the right, and up, as the head sees it: the body looks along +Y with +X on its left.)
				const FVector By = (Now*HeadWas.Inverse()).GetNormalized().ToRotationVector()/StepDt; const FQuat As = FaceComp->GetComponentQuat();
				HeadTurns = FVector2f(static_cast<float>(By | As.GetAxisZ()), static_cast<float>(By | As.GetAxisX()));
			}
			HeadWas = Now; bHeadKnown = true;
			if (bPrior) { return; }
			// (Faster than any head: a cut.)
			HeadFast = Fast > 900.f ? 0.f : FMath::FInterpTo(HeadFast, Fast, StepDt, 25.f);
			if (HeadFast < 30.f) { bTurnThrown = false; }
			else if (HeadFast > 70.f && !bTurnThrown)
			{
				bTurnThrown = true;
				if (SinceBlink > .7f && !bBlinkActive && RandRange01(PrngState, 0.f, 1.f) < FMath::GetMappedRangeValueClamped(FVector2f(60.f, 190.f), FVector2f(.35f, .95f), HeadFast)) { bPendingDoubleBlink = false; NextBlinkCountdownSec = 0.f; }
			}
		}

		/** -PriorGrin: whoever is of a cheerful kind grins with their eyes screwed up for as long as they live, by themselves as well, and others scowl. */
		static bool Rests() { static const bool bOn = !FParse::Param(FCommandLine::Get(), TEXT("PriorGrin")); return bOn; }
		static SpaceRestFace::EKind KindOf(const ESpaceNpcMood Is) { return Is == ESpaceNpcMood::Cheerful ? SpaceRestFace::EKind::Cheerful : Is == ESpaceNpcMood::Defensive ? SpaceRestFace::EKind::Guarded : Is == ESpaceNpcMood::Angry ? SpaceRestFace::EKind::Angry : SpaceRestFace::EKind::Plain; }
		/** What the day gives the face a reason for, over whatever else it does; the words keep the mouth. */
		void LayReason(const float StepDt)
		{
			static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorReasonFace"));
			if (bPrior || !Rests()) { return; }
			Worked.Step(bTense ? SpaceDaily::EFeel::None : static_cast<SpaceDaily::EFeel>(Reason), ReasonSize, FMath::Max(SpeechBlend, bIsSpeaking ? 1.f : 0.f), FMath::Max(LaughNow, PainNow), StepDt);
			if (!Worked.Any()) { return; }
			static const FName Names[SpaceFaceReason::Parts][2] = {
				{TEXT("CTRL_expressions_browDownL"), TEXT("CTRL_expressions_browDownR")}, {TEXT("CTRL_expressions_browRaiseInL"), TEXT("CTRL_expressions_browRaiseInR")}, {TEXT("CTRL_expressions_browRaiseOuterL"), TEXT("CTRL_expressions_browRaiseOuterR")},
				{TEXT("CTRL_expressions_eyeWidenL"), TEXT("CTRL_expressions_eyeWidenR")}, {TEXT("CTRL_expressions_eyeSquintInnerL"), TEXT("CTRL_expressions_eyeSquintInnerR")}, {TEXT("CTRL_expressions_eyeCheekRaiseL"), TEXT("CTRL_expressions_eyeCheekRaiseR")},
				{TEXT("CTRL_expressions_eyeBlinkL"), TEXT("CTRL_expressions_eyeBlinkR")}, {TEXT("CTRL_expressions_noseWrinkleL"), TEXT("CTRL_expressions_noseWrinkleR")}, {TEXT("CTRL_expressions_mouthCornerDepressL"), TEXT("CTRL_expressions_mouthCornerDepressR")},
				{TEXT("CTRL_expressions_mouthStretchL"), TEXT("CTRL_expressions_mouthStretchR")}, {TEXT("CTRL_expressions_mouthLipsPressL"), TEXT("CTRL_expressions_mouthLipsPressR")}, {TEXT("CTRL_expressions_jawOpen"), NAME_None}};
			for (int32 P = 0; P < SpaceFaceReason::Parts; ++P)
			{
				for (int32 S = 0; S < 2; ++S)
				{
					const float V = Worked.Now[P][S];
					if (V < .004f || Names[P][S].IsNone()) { continue; }
					bool bHas = false;
					for (TPair<FName, float>& Each : LiveCurveFrame) { if (Each.Key == Names[P][S]) { Each.Value = FMath::Max(Each.Value, V); bHas = true; } }
					if (!bHas) { LiveCurveFrame.Add({Names[P][S], V}); }
				}
			}
		}

		/** The sun in their eyes: lids and brows, over whatever else the face does. */
		void LaySun()
		{
			if (SunIn < .01f) { return; }
			static const TPair<FName, float> Parts[] = {{TEXT("CTRL_expressions_eyeSquintInnerL"), .40f}, {TEXT("CTRL_expressions_eyeSquintInnerR"), .40f}, {TEXT("CTRL_expressions_eyeCheekRaiseL"), .15f},
				{TEXT("CTRL_expressions_eyeCheekRaiseR"), .15f}, {TEXT("CTRL_expressions_browDownL"), .20f}, {TEXT("CTRL_expressions_browDownR"), .20f}};
			for (const TPair<FName, float>& Part : Parts)
			{
				bool bHas = false;
				for (TPair<FName, float>& Each : LiveCurveFrame) { if (Each.Key == Part.Key) { Each.Value = FMath::Max(Each.Value, Part.Value*SunIn); bHas = true; } }
				if (!bHas) { LiveCurveFrame.Add({Part.Key, Part.Value*SunIn}); }
			}
		}

		/** With a weapon up nobody shuts their eyes: the sun, the ache of a wound and the scowl over it each took a share of the lids, and between them
		 * somebody ran and took aim for three seconds with nothing left open. Only right after a hit are they screwed up. */
		void KeepEyesOpen(const float StepDt)
		{
			static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOpenEyes"));
			WideNow += ((bTense && !bPrior && Drowse < .05f && FacialWeights.Pain < .7f ? 1.f : 0.f)-WideNow)*(1.f-FMath::Exp(-StepDt*7.f));
			if (WideNow < .01f) { return; }
			static const TPair<FName, float> Most[] = {{TEXT("CTRL_expressions_eyeSquintInnerL"), .22f}, {TEXT("CTRL_expressions_eyeSquintInnerR"), .22f}, {TEXT("CTRL_expressions_eyeCheekRaiseL"), .16f},
				{TEXT("CTRL_expressions_eyeCheekRaiseR"), .16f}, {TEXT("CTRL_expressions_eyeLidPressL"), .08f}, {TEXT("CTRL_expressions_eyeLidPressR"), .08f}, {TEXT("CTRL_expressions_eyeBlinkL"), .10f}, {TEXT("CTRL_expressions_eyeBlinkR"), .10f}};
			for (TPair<FName, float>& Each : LiveCurveFrame)
			{
				for (int32 I = 0; I < UE_ARRAY_COUNT(Most); ++I)
				{
					if (Each.Key != Most[I].Key) { continue; }
					const float Top = I < 6 ? Most[I].Value : FMath::Max(Most[I].Value, LastBlinkAlpha); // (a blink is a blink)
					Each.Value = FMath::Lerp(Each.Value, FMath::Min(Each.Value, Top), WideNow);
				}
			}
		}

		/** What of a mood's curve is in the face just now. */
		float Worn(const ESpaceNpcMood Is, const FName Curve, const float Full) const
		{
			static const FName Smile[] = {TEXT("CTRL_expressions_mouthCornerPullL"), TEXT("CTRL_expressions_mouthCornerPullR")}, Cheek[] = {TEXT("CTRL_expressions_eyeCheekRaiseL"), TEXT("CTRL_expressions_eyeCheekRaiseR")},
				Squint[] = {TEXT("CTRL_expressions_eyeSquintInnerL"), TEXT("CTRL_expressions_eyeSquintInnerR")}, Raise[] = {TEXT("CTRL_expressions_browRaiseInL"), TEXT("CTRL_expressions_browRaiseInR")};
			const bool bDark = Is == ESpaceNpcMood::Defensive || Is == ESpaceNpcMood::Angry;
			for (int32 S = 0; S < 2; ++S)
			{
				if (Curve == Smile[S]) { return RestSmile.Rest[S]+.68f*RestSmile.Side[S]; }
				if (Curve == Cheek[S]) { return .34f*RestSmile.Eyes+(bDark ? Full*RestSmile.Mood : 0.f); }
				if (Curve == Squint[S]) { return .08f*RestSmile.Eyes+(bDark ? Full*RestSmile.Mood : 0.f); }
				if (Curve == Raise[S]) { return .04f+RestSmile.Brow[S]+.10f*RestSmile.Eyes; }
			}
			return bDark ? Full*RestSmile.Mood : Full*.5f;
		}

		/** A calm face as somebody really had it who stood waiting: with that same stand the whole of it, eyes too; with any other body brows, cheeks and
		 * mouth from another second of it, for half of the people in a mirror. Never while they talk, laugh, hurt, sleep or are in a mood. */
		void LayOwnFace(const USkeletalMeshComponent* BodyComp, const uint32 Seed, const float StepDt)
		{
			if (!SpaceWaits::HasFace()) { return; }
			const USpaceAnimInstance* Body = BodyComp ? Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()) : nullptr;
			int32 Wait = INDEX_NONE; float At = 0.f;
			const float Stand = Body ? Body->WaitShown(Wait, At) : 0.f;
			const bool bTheirs = Wait == SpaceWaits::Own && Stand > .3f;
			const bool bFree = Body && !bIsSpeaking && !bUseDialogueShapes && SpeechBlend < .05f && Drowse < .05f && LaughNow < .05f && PainNow < .05f && TurnTail <= 0.f
				&& (Rests() ? !bTense && RestSmile.Mood < .3f && RestSmile.Eyes < .02f : ConversationToNpcMood(Mood) == ESpaceNpcMood::Neutral) && !(bTheirs && bFocused);
			const uint32 Key = Seed*2654435761u;
			TakenClock += StepDt*(.95f+.1f*static_cast<float>((Key>>9)&255u)/255.f);
			// (From the one to the other only by way of their own.)
			const float Goal = bFree && (bTheirs == bTakenTheirs || TakenShare <= 0.f) ? (bTheirs ? 1.f : .8f) : 0.f;
			if (TakenShare <= 0.f) { bTakenTheirs = bTheirs; }
			TakenShare = FMath::FInterpConstantTo(TakenShare, Goal, StepDt, 2.2f);
			SpaceWaits::Face(LiveCurveFrame, bTakenTheirs ? At : TakenClock+(Key>>17)*.0021f, FMath::SmoothStep(0.f, 1.f, TakenShare), bTakenTheirs, !bTakenTheirs && (Key&64u) != 0u);
		}

		void StepAutonomousFacialState(const float StepDt, bool bSpokenFaces, float Elapsed)
		{
			const ESpaceNpcMood NpcMood = ConversationToNpcMood(Mood);
			const FSpaceNpcMoodCurves MoodCurves = FSpaceSmartObjectRegistry::GetMoodCurves(NpcMood);
			const float SafeBlinkRate = FMath::Clamp(MoodCurves.BlinkRateScale, 0.5f, 1.8f);

			// Allow a blink that was already due to land in the conversational
			// turn gap. Preserve the refractory period and any pending double.
			const bool bAddressing = bUseDialogueShapes && bIsSpeaking;
			if (bWasAddressing && !bAddressing && bFocused && !bBlinkActive && !bPendingDoubleBlink
				&& NextBlinkCountdownSec > .21f && NextBlinkCountdownSec < 1.39f)
			{
				NextBlinkCountdownSec = RandRange01(PrngState, .055f, .21f);
				NextSaccadeCountdownSec = NextBlinkCountdownSec + .1f;
			}
			bWasAddressing = bAddressing;
			// --- A. Autonomous Natural Blinking (2.5-6.0 s interval, 0.18 s curve, occasional double-blink) ---
			static const bool bLegacy = FParse::Param(FCommandLine::Get(), TEXT("LegacyPortrait"));
			if (bBlinkActive)
			{
				BlinkElapsedSec += StepDt;
				if (BlinkElapsedSec >= SpacePortraits::BlinkDuration)
				{
					bBlinkActive = false;
					BlinkElapsedSec = 0.0f;
					if (!bPendingDoubleBlink && RandRange01(PrngState, 0.0f, 1.0f) < 0.18f)
					{
						bPendingDoubleBlink = true;
						NextBlinkCountdownSec = RandRange01(PrngState, 0.20f, 0.30f);
					}
					else
					{
						bPendingDoubleBlink = false;
						const float BaseInterval = RandRange01(PrngState, 2.5f, 6.0f);
						NextBlinkCountdownSec = FMath::Clamp(BaseInterval / SafeBlinkRate, 1.5f, 7.5f);
					}
				}
			}
			else
			{
				NextBlinkCountdownSec -= StepDt;
				if (NextBlinkCountdownSec <= 0.0f)
				{
					bBlinkActive = true;
					BlinkElapsedSec = 0.0f;
					BlinkAsymmetry = RandRange01(PrngState, -0.03f, 0.03f);
				}
			}

			const float BlinkVal = FMath::Max(Drowse, bBlinkActive ? SpacePortraits::EvaluateBlinkEnvelope(
				BlinkElapsedSec, StepDt, LastBlinkAlpha, bLegacy) : 0.f);
			const float Offset = SpacePortraits::BlinkOffset(BlinkVal, BlinkAsymmetry, bLegacy);
			const float BlinkL = FMath::Clamp(BlinkVal * (1.0f + Offset), 0.0f, 1.0f);
			const float BlinkR = FMath::Clamp(BlinkVal * (1.0f - Offset), 0.0f, 1.0f);
			LastBlinkAlpha = BlinkVal;

			// --- B. Live Eye Gaze & Organic 1-3 deg Micro-Saccades (every 0.8-2.4 s) ---
			NextSaccadeCountdownSec -= StepDt;
			if (NextSaccadeCountdownSec <= 0.0f)
			{
				NextSaccadeCountdownSec = RandRange01(PrngState, 0.8f, 2.4f);
				// 1-3 deg organic gaze micro-saccade around the primary look target
				const float SaccadeMagRad = FMath::DegreesToRadians(bFocused
					? RandRange01(PrngState, .26f, 1.06f) : RandRange01(PrngState, 1.f, 3.f));
				const float SaccadeAngle = RandRange01(PrngState, 0.0f, UE_TWO_PI);
				TargetSaccadeYawRad = SaccadeMagRad * FMath::Cos(SaccadeAngle);
				TargetSaccadePitchRad = SaccadeMagRad * 0.65f * FMath::Sin(SaccadeAngle);
			}

			const float GazeAlpha = 1.0f - FMath::Exp((bFocused ? -29.f : -14.f) * StepDt);
			const float SaccadeAlpha = 1.0f - FMath::Exp(-22.0f * StepDt);
			SmoothedLookYawRad += (TargetLookYawRad - SmoothedLookYawRad) * GazeAlpha;
			SmoothedLookPitchRad += (TargetLookPitchRad - SmoothedLookPitchRad) * GazeAlpha;
			SmoothedSaccadeYawRad += (TargetSaccadeYawRad - SmoothedSaccadeYawRad) * SaccadeAlpha;
			SmoothedSaccadePitchRad += (TargetSaccadePitchRad - SmoothedSaccadePitchRad) * SaccadeAlpha;

			// (Eyes that nobody holds rest here and there, and are ahead of the head wherever it turns. They only ever trembled by a degree or two: -PriorIdleGaze.)
			static const bool bPriorGaze = FParse::Param(FCommandLine::Get(), TEXT("PriorIdleGaze"));
			if (!bPriorGaze)
			{
				Idle.Step(HeadTurns.X, HeadTurns.Y, bFocused || bUseDialogueShapes || FMath::Abs(TargetLookYawRad)+FMath::Abs(TargetLookPitchRad) > .03f || Drowse > .1f, StepDt);
				if (Idle.bBlinks && SinceBlink > .9f && !bBlinkActive) { bPendingDoubleBlink = false; NextBlinkCountdownSec = 0.f; }
			}
			const float FinalYawRad = SmoothedLookYawRad + SmoothedSaccadeYawRad + (bPriorGaze ? 0.f : Idle.Yaw);
			const float FinalPitchRad = SmoothedLookPitchRad + SmoothedSaccadePitchRad + (bPriorGaze ? 0.f : Idle.Pitch);

			const auto Eyes = Contact.Pose(FinalYawRad,FinalPitchRad,Convergence,BlinkVal);
			const float LeftEye = Eyes.Left.Side;
			const float RightEye = Eyes.Right.Side;
			const float LookUp = Eyes.Up();
			const float LookDown = Eyes.Down();

			// --- C. Speech. The recorded take leads the audio slightly. Legacy
			// exchanges still use the director's jaw and procedural cadence.
			const float SpeechTarget = bIsSpeaking ? 1.0f : 0.0f;
			const float SpeechRampRate = bIsSpeaking ? 12.0f : 9.0f;
			SpeechBlend += (SpeechTarget - SpeechBlend) * (1.0f - FMath::Exp(-SpeechRampRate * StepDt));

			const bool bPhonetic = bUseDialogueShapes && Form.Timed;
			const float Spread = bPhonetic ? Form.Spread * SpeechBlend : 0.f;
			const float Dental = bPhonetic ? Form.Dental * SpeechBlend : 0.f;
			const float Tip = bPhonetic ? Form.Tip * SpeechBlend : 0.f;
			const float Labial = bPhonetic ? Form.Bite * SpeechBlend : 0.f;
			const float Stress = bPhonetic ? Form.Accent * SpeechBlend : 0.f;
			float JawOpen = 0.0f;
			float FunnelUpper = 0.0f;
			float FunnelLower = 0.0f;
			float UpperLipRaise = 0.0f;
			float LowerLipDepress = 0.0f;
			float MouthStretch = 0.0f;

			const bool bSettling = bSpokenFaces && !bIsSpeaking && !bUseDialogueShapes;
			if (bSettling)
			{
				LipRelease.Settle(Elapsed, JawOpen, FunnelUpper, FunnelLower, UpperLipRaise, LowerLipDepress, MouthStretch);
			}
			else if (SpeechBlend > 0.005f)
			{
				const float T = FaceClockSec + SpeechPhaseOffset;
				// Multi-frequency syllable & phrase cadence envelope strictly in [0, 1].
				const float SyllA = 0.5f + 0.5f * FMath::Sin(T * 7.2f);
				const float SyllB = 0.5f + 0.5f * FMath::Sin(T * 12.6f + 1.3f);
				const float PhraseGate = 0.35f + 0.65f * (0.5f + 0.5f * FMath::Sin(T * 2.4f + 0.5f));
				const float RawEnvelope = FMath::Clamp((0.58f * SyllA + 0.42f * SyllB) * PhraseGate, 0.0f, 1.0f);

				// Blend with live FSpaceConversationDirector JawTalk when available.
				const float DirectorJaw = FMath::Clamp(FacialWeights.JawTalk, 0.0f, 1.0f);
				const float SyllableAmp = bUseDialogueShapes ? Articulation.X : (DirectorJaw > 0.05f)
					? FMath::Lerp(RawEnvelope, DirectorJaw, 0.45f)
					: RawEnvelope;

				const float Gain = SpeechBlend * SpeechEnergy;
				JawOpen = FMath::Clamp(SyllableAmp * (bPhonetic ? .458f + .085f*Stress : .52f) * Gain, 0.f, .85f);

				// Alternate rounded vowels (mouthFunnel*) vs wide vowels (mouthStretch*) organically.
				const float VowelShape = bUseDialogueShapes ? Articulation.Y : 0.5f + 0.5f * FMath::Sin(T * 4.9f + 0.7f);
				const float FunnelAmp = SyllableAmp * VowelShape * Gain;
				const float StretchAmp = SyllableAmp * (1.0f - VowelShape) * Gain;

				FunnelUpper = FMath::Clamp(FunnelAmp * 0.42f, 0.0f, 0.65f);
				FunnelLower = FMath::Clamp(FunnelAmp * 0.36f, 0.0f, 0.60f);
				UpperLipRaise = FMath::Clamp(SyllableAmp * 0.24f * Gain, 0.0f, 0.45f);
				LowerLipDepress = FMath::Clamp(SyllableAmp * 0.32f * Gain, 0.0f, 0.55f);
				// The lips on /i/ widen with very little jaw opening. /a/ opens
				// predominantly vertically. A little upper tooth exposure on /s/.
				MouthStretch = FMath::Clamp(bPhonetic ? .10f*StretchAmp + .23f*Spread : .36f*StretchAmp, 0.f, .55f);
				UpperLipRaise += .076f*Spread + .096f*Labial + .074f*Dental;
				LowerLipDepress = LowerLipDepress*(1.f-.85f*Labial) + .047f*Dental;
			}
			// An inhalation can part the lips after a run. Give speech
			// complete priority so closures on consonants remain intact.
			const float AirGap = bUseDialogueShapes || bIsSpeaking ? 0.f : Breath.Jaw*(1.f-SpeechBlend);
			JawOpen = FMath::Max(JawOpen,AirGap);
			LowerLipDepress = FMath::Max(LowerLipDepress,AirGap*.17f);
			if (bUseDialogueShapes)
			{
				// Duration-independent response keeps the 16 Hz consonants out of
				// the animation state machine and takes the edge off dropped frames.
				const float Rate = Articulation.Z > 0.28f ? 52.f : 27.f;
				JawOpen = FMath::Lerp(LastJawOpenAlpha, JawOpen, 1.f - FMath::Exp(-StepDt * Rate));
			}
			LastJawOpenAlpha = JawOpen;
			// Laughing out loud: open and wide, and it shakes with the breath.
			LaughNow += (FMath::Clamp(FacialWeights.Laugh, 0.f, 1.f)-LaughNow)*(1.f-FMath::Exp(-StepDt*7.f));
			if (LaughNow > .01f)
			{
				JawOpen = FMath::Max(JawOpen, LaughNow*(.25f+.06f*FMath::Sin(LaughClock += StepDt*24.f)));
				UpperLipRaise = FMath::Max(UpperLipRaise, .30f*LaughNow);
				MouthStretch = FMath::Max(MouthStretch, .16f*LaughNow);
			}
			// Pain comes in waves, each its own length: the eyes screwed up, the lip off the teeth, and a breath let out between.
			PainNow += (FMath::Clamp(FacialWeights.Pain, 0.f, 1.f)-PainNow)*(1.f-FMath::Exp(-StepDt*6.f));
			float PainWave = 0.f;
			if (PainNow > .01f)
			{
				PainClock += StepDt;
				PainWave = PainNow*(.62f+.26f*FMath::Sin(PainClock*1.9f+SpeechPhaseOffset)+.12f*FMath::Sin(PainClock*4.7f));
				const float Free = 1.f-.8f*SpeechBlend;
				JawOpen = FMath::Max(JawOpen, Free*PainNow*(.05f+.09f*FMath::Max(0.f, FMath::Sin(PainClock*1.9f+SpeechPhaseOffset+2.2f))));
				UpperLipRaise = FMath::Max(UpperLipRaise, .38f*Free*PainWave);
				MouthStretch = FMath::Max(MouthStretch, .42f*Free*PainWave);
			}

			// --- D. Assemble Complete Official UE 5.8 MetaHuman CTRL_expressions_* Curve Frame ---
			FSpaceNpcAnimBridgeState MoodBridge;
			MoodBridge.Mood = Mood;
			MoodBridge.FacialWeights = FacialWeights;
			MoodBridge.bIsSpeaking = bIsSpeaking;
			const SpaceMetaHuman::FRigLogicCurveFrame MoodFrame = SpaceMetaHuman::EvaluateRigLogicDnaCurves(MoodBridge);

			LiveCurveFrame.Reset();
			LiveCurveFrame.Reserve(MoodFrame.Curves.Num() + 56);

			// Time constants for the whole expression are deliberately slower
			// than the phonemes. Don't snap to a grin on the first audio frame.
			const float Response = 1.f-FMath::Exp(-StepDt*(bUseDialogueShapes ? 8.8f : 6.1f));
			const float AccentSide = FMath::Sin(SpeechPhaseOffset);
			const float Press = bUseDialogueShapes ? FMath::Clamp(Articulation.Z,0.f,1.f) : 0.f;
			const float Round = bUseDialogueShapes ? FMath::Clamp(Articulation.Y,0.f,1.f) : 0.f;
			const float Listening = bUseDialogueShapes ? (1.f-SpeechBlend) : 0.f;
			const float Express = 1.f-.37f*Listening;
			const float Emphasis = FMath::Clamp(Brow, 0.f, 1.f);
			if (!bLegacy)
			{
				const bool bCheerful = NpcMood == ESpaceNpcMood::Cheerful;
				Reaction.Update(Response, bCheerful || NpcMood == ESpaceNpcMood::Neutral, bCheerful,
					bUseDialogueShapes, bFocused, Emphasis, Listening, Breath.Nostril, MoodWeight);
			}
			if (Expression.Num() != MoodFrame.Curves.Num())
			{
				Expression.Reset();
				Expression.AddZeroed(MoodFrame.Curves.Num());
			}
			int32 CurveIndex = 0;
			float Clench = 0.f;
			float Smile = 0.f;
			static const FName SmileL(TEXT("CTRL_expressions_mouthCornerPullL"));
			static const FName SmileR(TEXT("CTRL_expressions_mouthCornerPullR"));
			static const FName SquintL(TEXT("CTRL_expressions_eyeSquintInnerL"));
			static const FName SquintR(TEXT("CTRL_expressions_eyeSquintInnerR"));
			static const FName PressU(TEXT("CTRL_expressions_mouthPressU"));

			// (A mood is no mask: a smile answers something and goes again, SpaceRestFace.h.)
			const bool bRests = Rests();
			if (bRests)
			{
				SpaceRestFace::FSees Sees; Sees.Kind = bWarm && NpcMood == ESpaceNpcMood::Neutral ? SpaceRestFace::EKind::Cheerful : KindOf(NpcMood);
				Sees.bCompany = bUseDialogueShapes; Sees.bSpeaks = bIsSpeaking; Sees.bMeets = bFocused; Sees.bTense = bTense; Sees.Glad = Glad; Sees.Cross = Cross;
				RestSmile.Step(Sees, StepDt);
			}
			const float Quick = 1.f-FMath::Exp(-StepDt*16.f);

			// 1. All 13 official mood DNA curves scaled by MoodWeight.
			for (const TPair<FName, float>& Entry : MoodFrame.Curves)
			{
				float& Current = Expression[CurveIndex++];
				if (bRests) { Current += (Worn(NpcMood, Entry.Key, Entry.Value)*MoodWeight-Current)*Quick; }
				else { Current += (Entry.Value*MoodWeight-Current)*Response; }
				float Value = Current*Express;
				if (Entry.Key == PressU)
				{
					// This aggregate control is split into four quadrants in the DNA.
					Clench = Value * (1.f-.8f*SpeechBlend) * (1.f-LaughNow);
					continue;
				}
				if (Entry.Key == SmileL || Entry.Key == SmileR)
				{
					Value *= (.87f-.29f*Round-.26f*Press)*(1.f + (Entry.Key == SmileL ? .082f : -.082f)*AccentSide);
					Value *= Reaction.SmileScale(Emphasis, Listening) * TurnPose.Smile;
					if (TurnTail>0.f)
					{
						const float Free = MoodWeight*SpaceReplyFace::FContour::CornerShare(Press,Round);
						Value += (Entry.Key == SmileL ? TurnPose.CornerL : TurnPose.CornerR)*Free;
					}
					Value = FMath::Max(Value, .84f*LaughNow);
					Smile = FMath::Max(Smile,Value);
				}
				// The cheek raise already lifts the lower lid in a smile. Full
				// inner squint on top of it can hide both irises for a whole reply.
				if (Entry.Key == SquintL || Entry.Key == SquintR) { Value *= (1.f - .46f * Reaction.Warmth)*TurnPose.Cheek; }
				if (bUseDialogueShapes)
				{
					static const FName RaiseL(TEXT("CTRL_expressions_browRaiseInL"));
					static const FName RaiseR(TEXT("CTRL_expressions_browRaiseInR"));
					static const FName CheekL(TEXT("CTRL_expressions_eyeCheekRaiseL"));
					static const FName CheekR(TEXT("CTRL_expressions_eyeCheekRaiseR"));
					// A passing expression during a stressed word, quieter as the listener waits.
					if (Entry.Key == RaiseL) { Value = Value*TurnPose.InnerBrow + Brow*.17f; }
					if (Entry.Key == RaiseR) { Value = Value*TurnPose.InnerBrow + Brow*.13f; }
					if (Entry.Key == CheekL || Entry.Key == CheekR) { Value *= (.68f + .24f * Brow)*TurnPose.Cheek; }
				}
				static const FName LaughCheek[] = {TEXT("CTRL_expressions_eyeCheekRaiseL"),TEXT("CTRL_expressions_eyeCheekRaiseR")};
				if (Entry.Key == LaughCheek[0] || Entry.Key == LaughCheek[1]) { Value = FMath::Max(Value, FMath::Max(.62f*LaughNow, .66f*PainWave)); }
				if (Entry.Key == SquintL || Entry.Key == SquintR) { Value = FMath::Max(Value, .88f*PainWave); }
				LiveCurveFrame.Add({Entry.Key, FMath::Clamp(Value, 0.0f, 1.0f)});
			}

			static const FName Nostril[] = {TEXT("CTRL_expressions_noseNostrilDilateL"),TEXT("CTRL_expressions_noseNostrilDilateR")};
			static const FName Lids[] = {TEXT("CTRL_expressions_eyeLidPressL"),TEXT("CTRL_expressions_eyeLidPressR")};
			for (const FName K : Nostril) { LiveCurveFrame.Add({K,Breath.Nostril*(1.f-.58f*SpeechBlend)+TurnPose.Intake*MoodWeight}); }
			for (const FName K : Lids) { LiveCurveFrame.Add({K,Breath.LidPress*(1.f-BlinkVal)}); }
			if (TurnTail > 0.f)
			{
				static const FName ArchL(TEXT("CTRL_expressions_browRaiseOuterL"));
				static const FName ArchR(TEXT("CTRL_expressions_browRaiseOuterR"));
				LiveCurveFrame.Add({ArchL,TurnPose.OuterL*MoodWeight});
				LiveCurveFrame.Add({ArchR,TurnPose.OuterR*MoodWeight});
			}

			// 2. Autonomous Blink curves.
			static const FName NameEyeBlinkL(TEXT("CTRL_expressions_eyeBlinkL"));
			static const FName NameEyeBlinkR(TEXT("CTRL_expressions_eyeBlinkR"));
			const float Lid = Eyes.Lid + Reaction.Lift(BlinkVal, LookUp, LookDown);
			const float Drop = FMath::Max(0.f, -Lid);
			LiveCurveFrame.Add({NameEyeBlinkL, FMath::Min(1.f,BlinkL+Drop)});
			LiveCurveFrame.Add({NameEyeBlinkR, FMath::Min(1.f,BlinkR+Drop)});
			static const FName LidL(TEXT("CTRL_expressions_eyeUpperLidUpL"));
			static const FName LidR(TEXT("CTRL_expressions_eyeUpperLidUpR"));
			static const FName BrowL(TEXT("CTRL_expressions_browRaiseOuterL"));
			static const FName BrowR(TEXT("CTRL_expressions_browRaiseOuterR"));
			LiveCurveFrame.Add({LidL,FMath::Max(0.f, Lid)});
			LiveCurveFrame.Add({LidR,FMath::Max(0.f, Lid)});
			const float GazeBrow = .06f * LookUp + .14f * Reaction.Attention;
			LiveCurveFrame.Add({BrowL,GazeBrow + Brow*(.10f+.044f*AccentSide)});
			LiveCurveFrame.Add({BrowR,GazeBrow + Brow*(.10f-.044f*AccentSide)});

			// 3. Live Eye Gaze + Micro-Saccade curves.
			static const FName NameEyeLookLeftL(TEXT("CTRL_expressions_eyeLookLeftL"));
			static const FName NameEyeLookLeftR(TEXT("CTRL_expressions_eyeLookLeftR"));
			static const FName NameEyeLookRightL(TEXT("CTRL_expressions_eyeLookRightL"));
			static const FName NameEyeLookRightR(TEXT("CTRL_expressions_eyeLookRightR"));
			static const FName NameEyeLookUpL(TEXT("CTRL_expressions_eyeLookUpL"));
			static const FName NameEyeLookUpR(TEXT("CTRL_expressions_eyeLookUpR"));
			static const FName NameEyeLookDownL(TEXT("CTRL_expressions_eyeLookDownL"));
			static const FName NameEyeLookDownR(TEXT("CTRL_expressions_eyeLookDownR"));
			LiveCurveFrame.Add({NameEyeLookLeftL, FMath::Max(0.f, -LeftEye)});
			LiveCurveFrame.Add({NameEyeLookLeftR, FMath::Max(0.f, -RightEye)});
			LiveCurveFrame.Add({NameEyeLookRightL, FMath::Max(0.f, LeftEye)});
			LiveCurveFrame.Add({NameEyeLookRightR, FMath::Max(0.f, RightEye)});
			LiveCurveFrame.Add({NameEyeLookUpL, Eyes.Left.Up()});
			LiveCurveFrame.Add({NameEyeLookUpR, Eyes.Right.Up()});
			LiveCurveFrame.Add({NameEyeLookDownL, Eyes.Left.Down()});
			LiveCurveFrame.Add({NameEyeLookDownR, Eyes.Right.Down()});

			// 4. Speech Jaw & Lip Articulation curves (strictly official UE 5.8 DNA names).
			static const FName NameJawOpen(TEXT("CTRL_expressions_jawOpen"));
			static const FName NameMouthFunnelUL(TEXT("CTRL_expressions_mouthFunnelUL"));
			static const FName NameMouthFunnelUR(TEXT("CTRL_expressions_mouthFunnelUR"));
			static const FName NameMouthFunnelDL(TEXT("CTRL_expressions_mouthFunnelDL"));
			static const FName NameMouthFunnelDR(TEXT("CTRL_expressions_mouthFunnelDR"));
			static const FName NameMouthUpperLipRaiseL(TEXT("CTRL_expressions_mouthUpperLipRaiseL"));
			static const FName NameMouthUpperLipRaiseR(TEXT("CTRL_expressions_mouthUpperLipRaiseR"));
			static const FName NameMouthLowerLipDepressL(TEXT("CTRL_expressions_mouthLowerLipDepressL"));
			static const FName NameMouthLowerLipDepressR(TEXT("CTRL_expressions_mouthLowerLipDepressR"));
			static const FName NameMouthStretchL(TEXT("CTRL_expressions_mouthStretchL"));
			static const FName NameMouthStretchR(TEXT("CTRL_expressions_mouthStretchR"));
			LiveCurveFrame.Add({NameJawOpen, JawOpen});
			// Light lower-lip contact on /f/ and /v/, full bilabial closure
			// on /p/, /b/ and /m/. Lip rounding starts just before the jaw.
			const float Bite = bPhonetic ? .43f*Labial : .31f*FMath::SmoothStep(.18f,.38f,Press)*(1.f-FMath::SmoothStep(.46f,.66f,Press))
				* FMath::SmoothStep(.002f,.028f,Articulation.X);
			const float Seal = FMath::SmoothStep(.38f,.86f,Press);
			const float LipPress = FMath::Max(Clench,Press*(1.f-Bite));
			const float Purse = Round*(.12f+.17f*SpeechBlend)*(1.f-Seal);
			static const FName Upper[] = {TEXT("CTRL_expressions_mouthPressUL"),TEXT("CTRL_expressions_mouthPressUR")};
			static const FName Lower[] = {TEXT("CTRL_expressions_mouthPressDL"),TEXT("CTRL_expressions_mouthPressDR")};
			static const FName BiteDn[] = {TEXT("CTRL_expressions_mouthLowerLipBiteL"),TEXT("CTRL_expressions_mouthLowerLipBiteR")};
			static const FName Pursed[] = {TEXT("CTRL_expressions_mouthLipsPurseUL"),TEXT("CTRL_expressions_mouthLipsPurseUR"),
				TEXT("CTRL_expressions_mouthLipsPurseDL"),TEXT("CTRL_expressions_mouthLipsPurseDR")};
			static const FName Together[] = {TEXT("CTRL_expressions_mouthLipsTogetherUL"),TEXT("CTRL_expressions_mouthLipsTogetherUR"),
				TEXT("CTRL_expressions_mouthLipsTogetherDL"),TEXT("CTRL_expressions_mouthLipsTogetherDR")};
			static const FName Dimple[] = {TEXT("CTRL_expressions_mouthDimpleL"),TEXT("CTRL_expressions_mouthDimpleR")};
			for (const FName K : Upper) { LiveCurveFrame.Add({K,LipPress}); }
			for (const FName K : Lower) { LiveCurveFrame.Add({K,FMath::Max(.62f*Clench,LipPress-.09f*Clench)}); }
			for (const FName K : BiteDn) { LiveCurveFrame.Add({K,Bite}); }
			for (const FName K : Pursed) { LiveCurveFrame.Add({K,Purse}); }
			for (const FName K : Together) { LiveCurveFrame.Add({K,.48f*Seal}); }
			for (const FName K : Dimple) { LiveCurveFrame.Add({K,.14f*Smile}); }
			// Lift the blade behind the teeth for /l,t,d,n/. Advance it
			// slightly on /th/. All channels go back to rest on interruption.
			static const FName TipUp(TEXT("CTRL_expressions_tongueTipUp"));
			static const FName TongueUp(TEXT("CTRL_expressions_tongueUp"));
			static const FName TongueOut(TEXT("CTRL_expressions_tongueOut"));
			static const FName TongueNarrow(TEXT("CTRL_expressions_tongueNarrow"));
			static const FName JawForward(TEXT("CTRL_expressions_jawFwd"));
			static const FName Larynx(TEXT("CTRL_expressions_neckThroatUp"));
			const float Release = 1.f-Seal;
			LiveCurveFrame.Add({TipUp, .56f*Tip*Release});
			LiveCurveFrame.Add({TongueUp, .24f*Tip*Release});
			LiveCurveFrame.Add({TongueOut, .216f*Dental*Release});
			LiveCurveFrame.Add({TongueNarrow, .16f*Tip*Release});
			LiveCurveFrame.Add({JawForward, (.07f*Dental+.029f*Round)*Release});
			Throat += (.105f*Stress-Throat)*(1.f-FMath::Exp(-StepDt*11.f));
			LiveCurveFrame.Add({Larynx, Throat});
			UpperLipRaise *= (1.f-.54f*Round-.42f*Press);
			LowerLipDepress *= (1.f-.62f*Round-.52f*Press);
			if (bSpokenFaces && !bSettling)
			{
				LipRelease.Record(JawOpen, FunnelUpper, FunnelLower, UpperLipRaise, LowerLipDepress, MouthStretch, Seal);
			}
			LiveCurveFrame.Add({NameMouthFunnelUL, FunnelUpper});
			LiveCurveFrame.Add({NameMouthFunnelUR, FunnelUpper});
			LiveCurveFrame.Add({NameMouthFunnelDL, FunnelLower});
			LiveCurveFrame.Add({NameMouthFunnelDR, FunnelLower});
			const float Bias = .091f*AccentSide*Stress;
			LiveCurveFrame.Add({NameMouthUpperLipRaiseL, UpperLipRaise*(1.f+Bias)});
			LiveCurveFrame.Add({NameMouthUpperLipRaiseR, UpperLipRaise*(1.f-Bias)});
			LiveCurveFrame.Add({NameMouthLowerLipDepressL, LowerLipDepress});
			LiveCurveFrame.Add({NameMouthLowerLipDepressR, LowerLipDepress});
			LiveCurveFrame.Add({NameMouthStretchL, MouthStretch*(1.f+Bias)});
			LiveCurveFrame.Add({NameMouthStretchR, MouthStretch*(1.f-Bias)});
		}

		// Native RigLogic pipeline (used when Face mesh has no active PostProcessAnimBP).
		FSpaceFaceSourceNode SourceNode;
		FAnimNode_RigLogic RigLogicNode;
		bool bRigLogicInitialized = false;
		bool bFaceHasActivePostProcess = false;
		const USkeletalMesh* CachedRigMesh = nullptr;
		uint32 CachedBoneSerial = 0u;

		// Parent BodyMesh -> FaceMesh pose snapshot (rebuilt only on mesh change).
		const USkeletalMesh* CachedMapBodyMesh = nullptr;
		const USkeletalMesh* CachedMapFaceMesh = nullptr;
		int32 UpperSpine = INDEX_NONE;
		TArray<int32> FaceToBodyBoneMap;
		TArray<float> FaceCollarboneScales;
		TArray<FTransform> CachedBodyCompSpaceTransforms;
		bool bHasValidBodySnapshot = false;
		bool bOwnerHasClothedSkinBody = false;

		// Autonomous facial simulation state (Game Thread PreUpdate -> Worker Thread Evaluate).
		bool bPrngSeeded = false;
		uint32 PrngState = 0x51A7F321u;
		float FaceClockSec = 0.0f;
		float SpeechPhaseOffset = 0.0f;

		bool bBlinkActive = false;
		bool bPendingDoubleBlink = false;
		float BlinkElapsedSec = 0.0f;
		float NextBlinkCountdownSec = 2.0f;
		float BlinkAsymmetry = 0.0f;
		float LastBlinkAlpha = 0.0f;
		float Drowse = 0.f;
		SpaceRestFace::FSmile RestSmile; SpaceRestFace::FGaze Idle; FVector2f HeadTurns = FVector2f::ZeroVector; bool bTense = false; float Glad = 0.f, Cross = 0.f, SunIn = 0.f;
		SpaceFaceReason::FFace Worked; uint8 Reason = 0; float ReasonSize = 0.f; bool bWarm = false; // a heavy load, a fright, a yawn (-PriorReasonFace)

		float NextSaccadeCountdownSec = 1.2f;
		float TargetSaccadeYawRad = 0.0f;
		float TargetSaccadePitchRad = 0.0f;
		float SmoothedSaccadeYawRad = 0.0f;
		float SmoothedSaccadePitchRad = 0.0f;
		float TargetLookYawRad = 0.0f;
		float Convergence = 0.f;
		float Brow = 0.f;
		SpacePortraits::FExpression Reaction;
		SpaceReplyFace::FContour TurnPose;
		float TurnTail = 0.f;
		float TargetLookPitchRad = 0.0f;
		float SmoothedLookYawRad = 0.0f;
		float SmoothedLookPitchRad = 0.0f;
		FSpaceEyeRig EyeRig;
		SpaceEyeContact::FContact Contact;

		ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
		float MoodWeight = 1.0f;
		bool bIsSpeaking = false;
		bool bUseDialogueShapes = false;
		FVector3f Articulation = FVector3f::ZeroVector;
		SpaceSpeech::FViseme Form;
		float Throat = 0.f;
		bool bWasAddressing = false;
		float SpeechEnergy = 1.0f;
		SpaceRespiration::FPose Breath;
		float SpeechBlend = 0.0f;
		float LastJawOpenAlpha = 0.0f;
		float LaughNow = 0.f, LaughClock = 0.f, PainNow = 0.f, PainClock = 0.f, WideNow = 0.f;
		SpaceSpokenFaces::FRelease LipRelease;
		bool bFocused = false;
		TArray<float,TInlineAllocator<16>> Expression;
		FSpaceConversationFacialWeights FacialWeights;

		TArray<TPair<FName, float>> LiveCurveFrame;
		FQuat HeadWas = FQuat::Identity; float HeadFast = 0.f, SinceBlink = 9.f; bool bHeadKnown = false, bTurnThrown = false;
		float TakenShare = 0.f, TakenClock = 0.f; bool bTakenTheirs = false; // (SpaceBodyWaits.h)
		float TracedAt = -1.f;
	};

	void FSpaceFaceSourceNode::Evaluate_AnyThread(FPoseContext& Output)
	{
		if (OwnerProxy)
		{
			OwnerProxy->EvaluateSourcePoseAndCurves(Output);
		}
		else
		{
			Output.ResetToRefPose();
		}
	}
}

/** How much of the sun gets through the weather about the viewer: 1 under an open sky, 0 under a closed one, in a storm or in thick dust. Asked twice a second for all. */
static float SunGetsThrough(UWorld& World, const double Now)
{
	static TWeakObjectPtr<UMaterialParameterCollection> Weather; static double Asked = -9.; static float Through = 1.f;
	if (FMath::Abs(Now-Asked) < .5) { return Through; }
	Asked = Now;
	// (Only found, never loaded: the weather does that, and without it the sky is open.)
	if (!Weather.IsValid()) { Weather = FindObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Planet/Weather/MPC_Precipitation.MPC_Precipitation")); }
	FLinearColor State(0.f, 0.f, 0.f, 0.f);
	if (Weather.IsValid()) { if (UMaterialParameterCollectionInstance* Values = World.GetParameterCollectionInstance(Weather.Get())) { Values->GetVectorParameterValue(TEXT("SurfaceState"), State); } }
	return Through = (1.f-FMath::SmoothStep(.10f, .40f, State.A))*FMath::SmoothStep(.70f, .90f, SpaceCloudscape::DustLight());
}

void USpaceFaceAnimInstance::ApplyBridgeState(
	const FSpaceNpcAnimBridgeState& InBridge,
	USkeletalMeshComponent* InParentBodyMesh,
	const float InLookYawRad,
	const float InLookPitchRad,
	const float InMoodWeight)
{
	ParentBodyMesh = InParentBodyMesh;
	Mood = InBridge.Mood;
	MoodWeight = FMath::Clamp(InMoodWeight, 0.0f, 1.0f);
	LookYawRad = FMath::IsFinite(InLookYawRad) ? FMath::Clamp(InLookYawRad, -0.75f, 0.75f) : 0.0f;
	LookPitchRad = FMath::IsFinite(InLookPitchRad) ? FMath::Clamp(InLookPitchRad, -0.50f, 0.50f) : 0.0f;
	bIsSpeaking = InBridge.bIsSpeaking;
	bUseDialogueShapes = InBridge.bSpeakingToPlayer || InBridge.bInStreetTalk;
	DialogueArticulation = InBridge.Articulation;
	DialogueForm = InBridge.Form;
	DialogueTurn = InBridge.bSpeakingToPlayer && InBridge.SpeechCue.bAddressed
		? InBridge.SpeechCue.Face : SpaceSpeech::FTurnTime{};
	EyeConvergence = 0.f;
	AccentBrow = bUseDialogueShapes ? InBridge.SpeechCue.Brow : 0.f;
	bFocused = (bUseDialogueShapes || InBridge.Attention > .01f) && InBridge.bHasLookAtTarget;
	const ESpaceLocomotionOverlay With = InBridge.LayerSpec.Overlay;
	bTense = With == ESpaceLocomotionOverlay::ArmedAimRifle || With == ESpaceLocomotionOverlay::ArmedPatrolRifleLow || With == ESpaceLocomotionOverlay::CombatCoverLow || With == ESpaceLocomotionOverlay::CombatCoverHigh || With == ESpaceLocomotionOverlay::HandToHandGuard
		|| InBridge.WeaponForegripIKAlpha > .35f || InBridge.MeleeActionId > 0u;
	Glad = Cross = ReasonSize = 0.f; Reason = 0;
	bWarm = false;
	if (const ASpaceNpc* Person = Cast<ASpaceNpc>(GetOwningActor()))
	{
		// (A talk gives the mood of the line that is spoken, mostly none: whoever is of a cheerful kind is so while they listen and greet as well.)
		static const bool bPriorNature = FParse::Param(FCommandLine::Get(), TEXT("PriorNatureInTalk"));
		bWarm = !bPriorNature && Person->GetRoutineProfile().Personality.BaselineMood == ESpaceConversationMood::Cheerful;
		// The sun against the way the face looks, and one look every second and a half at whether something stands between. Only from near.
		static const bool bPriorSun = FParse::Param(FCommandLine::Get(), TEXT("PriorSunSquint"));
		static TWeakObjectPtr<ADirectionalLight> Sun; static double Looked = -9.;
		UWorld* World = Person->GetWorld(); const double Now = World ? World->GetTimeSeconds() : 0.;
		if (!Sun.IsValid() && World && FMath::Abs(Now-Looked) > 2.) { Looked = Now; if (TActorIterator<ADirectionalLight> It(World); It) { Sun = *It; } }
		Glare = 0.f;
		if (!bPriorSun && World && Sun.IsValid() && InParentBodyMesh && InBridge.ViewerDistanceCm < 1500.f)
		{
			static const FName Skull(TEXT("head"));
			const FVector ToSun = -Sun->GetActorForwardVector(), Face = InParentBodyMesh->GetSocketQuaternion(Skull).GetAxisY();
			const float Into = ToSun.Dot(Person->GetActorUpVector()) > .04 ? static_cast<float>(FMath::SmoothStep(.1, .8, Face.Dot(ToSun))) : 0.f;
			if (Into > .01f && FMath::Abs(Now-SunAsked) > 1.3+.05*(Person->GetUniqueID()%9))
			{
				SunAsked = Now;
				FCollisionQueryParams Query(FName(TEXT("SunInTheEyes")), false, Person);
				const FVector Eye = InParentBodyMesh->GetSocketLocation(Skull);
				bSunlit = !World->LineTraceTestByChannel(Eye, Eye+ToSun*30000., ECC_Visibility, Query);
			}
			if (bSunlit) { Glare = Into*SunGetsThrough(*World, Now)*(.7f+.05f*static_cast<float>((Person->GetUniqueID()*2654435761u)>>29)); }
		}
		if (const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Person))
		{
			const SpaceDaily::FFeel Has = Life->Feeling();
			if (Has.Kind == SpaceDaily::EFeel::Cross) { Cross = static_cast<float>(Has.Strength); }
			else if (Has.Kind == SpaceDaily::EFeel::Smile) { Glad = static_cast<float>(Has.Strength); }
			else { Reason = static_cast<uint8>(Has.Kind); ReasonSize = static_cast<float>(Has.Strength); }
		}
	}
	FocusWorldCm = InBridge.LookAtWorldCm + InBridge.FixationOffsetCm;
	FocusRelease = bUseDialogueShapes ? InBridge.SpeechCue.Glance : 0.f;
	static const bool bLegacyGaze = FParse::Param(FCommandLine::Get(), TEXT("LegacyEyeContact"));
	bFollowCurrentHead = bFocused && !bLegacyGaze;
	if (bFocused && bLegacyGaze && InParentBodyMesh && InParentBodyMesh->GetSkeletalMeshAsset())
	{
		// Solve the eyes from the final animated head in mesh coordinates (+Y forwards).
		// This compensates for seated height, head turns, and speech nods on any planet.
		static const FName Skull(TEXT("head"));
		const FReferenceSkeleton& Ref = InParentBodyMesh->GetSkeletalMeshAsset()->GetRefSkeleton();
		const int32 Bone = Ref.FindBoneIndex(Skull);
		if (Bone != INDEX_NONE)
		{
			FQuat Rest = FQuat::Identity;
			for (int32 Joint = Bone; Joint != INDEX_NONE; Joint = Ref.GetParentIndex(Joint))
			{
				Rest = Ref.GetRefBonePose()[Joint].GetRotation() * Rest;
			}
			const FTransform Head = InParentBodyMesh->GetSocketTransform(Skull);
			const FQuat Frame = (Head.GetRotation() * Rest.Inverse()).GetNormalized();
			FVector Origin = Head.GetLocation() + Frame.RotateVector(FVector(0., 8.4, 6.1));
			double HalfSeparation = 3.15;
			const USkeletalMeshComponent* Skin = GetSkelMeshComponent();
			static const FName Left(TEXT("FACIAL_L_Eye"));
			static const FName Right(TEXT("FACIAL_R_Eye"));
			if (Skin && Skin->GetBoneIndex(Left) != INDEX_NONE && Skin->GetBoneIndex(Right) != INDEX_NONE)
			{
				const FVector L = Skin->GetSocketLocation(Left);
				const FVector R = Skin->GetSocketLocation(Right);
				const double Gap = FVector::Distance(L, R);
				const FVector Mid = (L + R) * .5;
				if (Gap > 4. && Gap < 8.5 && FVector::DistSquared(Mid, Origin) < 144.)
				{
					Origin = Mid;
					HalfSeparation = .5 * Gap;
				}
			}
			const FVector Aim = Frame.UnrotateVector(InBridge.LookAtWorldCm + InBridge.FixationOffsetCm - Origin);
			if (Aim.Y > 12. && !Aim.ContainsNaN())
			{
				const float Release = bUseDialogueShapes ? InBridge.SpeechCue.Glance : 0.f;
				LookYawRad = FMath::Clamp(static_cast<float>(FMath::Atan2(-Aim.X, Aim.Y)) + .129f * Release, -.49f, .49f);
				LookPitchRad = FMath::Clamp(static_cast<float>(FMath::Atan2(Aim.Z, Aim.Size2D())) - .085f * FMath::Abs(Release), -.32f, .32f);
				EyeConvergence = FMath::Clamp(static_cast<float>(FMath::Atan2(HalfSeparation, Aim.Size())), 0.f, .055f);
			}
		}
	}
	Drowse = 0.f;
	if (const AActor* Person = InParentBodyMesh ? InParentBodyMesh->GetOwner() : nullptr; Person && !InBridge.bIsSpeaking && !InBridge.PlanetUpWorld.IsNearlyZero())
	{
		const double Upright = FVector::DotProduct(Person->GetActorUpVector(), InBridge.PlanetUpWorld.GetSafeNormal());
		Drowse = 1.f - static_cast<float>(FMath::SmoothStep(.1, .32, Upright));
	}
	// (For looking at closed lids: a blink is over in a fifth of a second.)
	static const bool bShut = FParse::Param(FCommandLine::Get(), TEXT("EyesShut"));
	if (bShut) { Drowse = 1.f; }
	FacialWeights = InBridge.FacialWeights;
	Breath = InBridge.Respiration.Pose;
	BpMoodName = MoodToName(Mood);
}

float USpaceFaceAnimInstance::ClothedFaceBoneScaleForName(const FName BoneName)
{
	if (BoneName == NAME_None)
	{
		return 1.0f;
	}
	const FString Lower = BoneName.ToString().ToLower();
	// Lower vertices of the face share weights with clavicles. Keeping
	// these separate from the head preserves eye alignment and groom bindings.
	if (Lower == TEXT("spine_05"))
	{
		return 0.32f;
	}
	if (Lower == TEXT("spine_04")
		|| Lower == TEXT("clavicle_l")
		|| Lower == TEXT("clavicle_r")
		|| Lower.StartsWith(TEXT("clavicle_")))
	{
		return 0.25f;
	}
	return 1.0f;
}

void USpaceFaceAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	if (!ParentBodyMesh.IsValid())
	{
		if (const USkeletalMeshComponent* FaceComp = GetOwningComponent())
		{
			if (USkeletalMeshComponent* AttachedBody = Cast<USkeletalMeshComponent>(FaceComp->GetAttachParent()))
			{
				ParentBodyMesh = AttachedBody;
			}
		}
	}
}

void USpaceFaceAnimInstance::NativeUpdateAnimation(const float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
}

FAnimInstanceProxy* USpaceFaceAnimInstance::CreateAnimInstanceProxy()
{
	return new FSpaceFaceAnimProxy(this);
}

void USpaceFaceAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}

namespace
{
	struct FSpaceClothedBodyAnimProxy : public FAnimInstanceProxy
	{
		enum class EUniformLeaf : uint8 { None, Rigid, Corrective };

		explicit FSpaceClothedBodyAnimProxy(UAnimInstance* Instance)
			: FAnimInstanceProxy(Instance)
		{
		}

		virtual void Initialize(UAnimInstance* InAnimInstance) override
		{
			FAnimInstanceProxy::Initialize(InAnimInstance);
			CachedBodyMeshAsset = nullptr;
			CachedOwnerMeshAsset = nullptr;
			OwnerToBodyBoneMap.Reset();
			OwnerBoneScales.Reset();
			FilledBodyBones.Reset();
			CachedBodyCompSpaceTransforms.Reset();
			bHasValidSnapshot = false;
		}

		virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

			USpaceClothedBodyAnimInstance* ClothedOwner = Cast<USpaceClothedBodyAnimInstance>(InAnimInstance);
			USkeletalMeshComponent* OwnerComp = GetSkelMeshComponent();
			USkeletalMeshComponent* BodyComp = ClothedOwner ? ClothedOwner->ParentBodyMesh.Get() : nullptr;
			if (!BodyComp && OwnerComp)
			{
				BodyComp = Cast<USkeletalMeshComponent>(OwnerComp->GetAttachParent());
			}

			bHasValidSnapshot = false;
			if (BodyComp && OwnerComp)
			{
				const bool bCustomUniformNow = OwnerComp->ComponentHasTag(FName(TEXT("SpaceCustomUniform")));
				const USkeletalMesh* BodySkelMesh = BodyComp->GetSkeletalMeshAsset();
				const USkeletalMesh* OwnerSkelMesh = OwnerComp->GetSkeletalMeshAsset();
				const TArray<FTransform>& BodyCS = BodyComp->GetComponentSpaceTransforms();
				if (BodySkelMesh && OwnerSkelMesh && BodyCS.Num() > 0)
				{
					if (BodySkelMesh != CachedBodyMeshAsset
						|| OwnerSkelMesh != CachedOwnerMeshAsset
						|| bCustomUniformNow != bIsCustomUniform)
					{
						bIsCustomUniform = bCustomUniformNow;
						RebuildBoneMap(BodySkelMesh, OwnerSkelMesh);
					}
					CachedBodyCompSpaceTransforms = BodyCS;
					// The source array is skeleton-sized even when this body LOD
					// never wrote some of the garment's corrective joints.
					FilledBodyBones.Reset();
					const auto& Filled = BodyComp->FillComponentSpaceTransformsRequiredBones;
					if (bGuardUniformLeaves && Filled.Num() < BodyCS.Num())
					{
						FilledBodyBones.Init(false, BodyCS.Num());
						for (const FBoneIndexType Index : Filled)
						{
							if (FilledBodyBones.IsValidIndex(Index)) { FilledBodyBones[Index] = true; }
						}
					}
					bHasValidSnapshot = (OwnerToBodyBoneMap.Num() > 0);
				}
			}
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceClothes);
			Output.ResetToRefPose();
			const FBoneContainer& TargetBones = Output.Pose.GetBoneContainer();
			if (!TargetBones.IsValid() || Output.Pose.GetNumBones() <= 0 || !bHasValidSnapshot
				|| CachedBodyCompSpaceTransforms.IsEmpty())
			{
				return true;
			}

			const auto ResolveScaledCS = [this](const int32 OwnerMeshIdx, FTransform& OutCS) -> bool
			{
				if (!OwnerToBodyBoneMap.IsValidIndex(OwnerMeshIdx))
				{
					return false;
				}
				const int32 BodyBoneIdx = OwnerToBodyBoneMap[OwnerMeshIdx];
				if (BodyBoneIdx == INDEX_NONE || !CachedBodyCompSpaceTransforms.IsValidIndex(BodyBoneIdx))
				{
					return false;
				}
				if (bIsCustomUniform)
				{
					// Copy animated links at full scale. The loop below handles
					// rigid toes and unavailable corrective leaves separately.
					OutCS = CachedBodyCompSpaceTransforms[BodyBoneIdx];
					return true;
				}
				OutCS = CachedBodyCompSpaceTransforms[BodyBoneIdx];
				const float UniformScale = OwnerBoneScales.IsValidIndex(OwnerMeshIdx) ? OwnerBoneScales[OwnerMeshIdx] : 1.0f;
				OutCS.SetScale3D(OutCS.GetScale3D() * UniformScale);
				// Scaling each joint in place leaves the corrective joints on the
				// surface, producing small islands of skin through the trousers and
				// shoulders. Collapse the covered joints around the same centre.
				const int32 Anchor = OwnerToAnchor[OwnerMeshIdx];
				if (CachedBodyCompSpaceTransforms.IsValidIndex(Anchor))
				{
					const FVector Centre = CachedBodyCompSpaceTransforms[Anchor].GetLocation();
					OutCS.SetLocation(FMath::Lerp(Centre, OutCS.GetLocation(), static_cast<double>(UniformScale)));
				}
				return true;
			};

			for (const FCompactPoseBoneIndex CompactIdx : Output.Pose.ForEachBoneIndex())
			{
				const int32 OwnerMeshIdx = TargetBones.MakeMeshPoseIndex(CompactIdx).GetInt();
				const EUniformLeaf Leaf = bIsCustomUniform && UniformLeaves.IsValidIndex(OwnerMeshIdx)
					? UniformLeaves[OwnerMeshIdx] : EUniformLeaf::None;
				if (Leaf == EUniformLeaf::Rigid)
				{
					// Keep boot toes rigidly in authored RefPose relative to foot_l/foot_r (zero toe-spike stretch!).
					continue;
				}
				// A body some way off does not work out its small joints, and those are left standing where a person at rest has them. The skin of both
				// elbows stayed up there while its owner knelt or lay down: arms a metre long. The authored place beside the parent will do.
				static const bool bPriorUnfilled = FParse::Param(FCommandLine::Get(), TEXT("PriorUnfilledJoints"));
				if (!bPriorUnfilled && bGuardUniformLeaves && FilledBodyBones.Num() > 0 && OwnerToBodyBoneMap.IsValidIndex(OwnerMeshIdx)
					&& FilledBodyBones.IsValidIndex(OwnerToBodyBoneMap[OwnerMeshIdx]) && !FilledBodyBones[OwnerToBodyBoneMap[OwnerMeshIdx]])
				{
					continue;
				}
				FTransform BoneCS = FTransform::Identity;
				if (!ResolveScaledCS(OwnerMeshIdx, BoneCS))
				{
					continue;
				}

				const FCompactPoseBoneIndex ParentCompactIdx = Output.Pose.GetParentBoneIndex(CompactIdx);
				if (ParentCompactIdx.IsValid())
				{
					const int32 ParentOwnerMeshIdx = TargetBones.MakeMeshPoseIndex(ParentCompactIdx).GetInt();
					FTransform ParentCS = FTransform::Identity;
					if (ResolveScaledCS(ParentOwnerMeshIdx, ParentCS))
					{
						FTransform RelXf = FTransform::Identity;
						if (SafeGetRelativeTransform(BoneCS, ParentCS, RelXf))
						{
							if (Leaf == EUniformLeaf::Corrective)
							{
								const int32 Source = OwnerToBodyBoneMap[OwnerMeshIdx];
								const bool bFilled = FilledBodyBones.Num() == 0 || FilledBodyBones[Source];
								if (!CanCopyCorrective(bFilled, RelXf.GetTranslation().SizeSquared(),
									Output.Pose[CompactIdx].GetTranslation().SizeSquared()))
								{
									// The authored local offset still follows the animated thumb or shoulder.
									continue;
								}
							}
							Output.Pose[CompactIdx] = RelXf;
						}
					}
				}
				else if (!BoneCS.ContainsNaN())
				{
					Output.Pose[CompactIdx] = BoneCS;
				}
			}

			Output.Pose.NormalizeRotations();
			return true;
		}

	private:
		// A stale identity transform can be finite yet put a cuff vertex
		// a fifth of the way down to the character's origin. Allow twice
		// the authored offset, with 8 cm of room for small hand helpers.
		static bool CanCopyCorrective(bool bFilled, double LocalLengthSq, double BindLengthSq)
		{
			return bFilled && LocalLengthSq <= FMath::Max(8.0 * 8.0, 4.0 * BindLengthSq);
		}

		void RebuildBoneMap(const USkeletalMesh* BodySkelMesh, const USkeletalMesh* OwnerSkelMesh)
		{
			CachedBodyMeshAsset = BodySkelMesh;
			CachedOwnerMeshAsset = OwnerSkelMesh;
			OwnerToBodyBoneMap.Reset();
			OwnerBoneScales.Reset();
			UniformLeaves.Reset();

			const FReferenceSkeleton& BodyRef = BodySkelMesh->GetRefSkeleton();
			const FReferenceSkeleton& OwnerRef = OwnerSkelMesh->GetRefSkeleton();
			const int32 BoneCount = OwnerRef.GetNum();
			OwnerToBodyBoneMap.Init(INDEX_NONE, BoneCount);
			OwnerBoneScales.Init(1.0f, BoneCount);
			OwnerToAnchor.Init(INDEX_NONE, BoneCount);
			const int32 Hip = BodyRef.FindBoneIndex(TEXT("pelvis"));
			const int32 Sternum = BodyRef.FindBoneIndex(TEXT("spine_04"));
			const int32 ShoulderL = BodyRef.FindBoneIndex(TEXT("upperarm_l"));
			const int32 ShoulderR = BodyRef.FindBoneIndex(TEXT("upperarm_r"));
			bGuardUniformLeaves = bIsCustomUniform && OwnerSkelMesh->GetName().StartsWith(TEXT("SKM_Orbital_"));
			UniformLeaves.Init(EUniformLeaf::None, BoneCount);

			for (int32 Idx = 0; Idx < BoneCount; ++Idx)
			{
				const FName BoneName = OwnerRef.GetBoneName(Idx);
				const int32 BodyIdx = BodyRef.FindBoneIndex(BoneName);
				if (BodyIdx != INDEX_NONE)
				{
					OwnerToBodyBoneMap[Idx] = BodyIdx;
				}
				if (bIsCustomUniform)
				{
					const FString Lower = BoneName.ToString().ToLower();
					if (Lower == TEXT("ball_l") || Lower == TEXT("ball_r") || Lower.Contains(TEXT("toe")))
					{
						UniformLeaves[Idx] = EUniformLeaf::Rigid;
					}
					else if (bGuardUniformLeaves &&
						(Lower.StartsWith(TEXT("thumb_01_side_out_")) || Lower.StartsWith(TEXT("middle_metacarpal_slide_"))
						|| Lower.StartsWith(TEXT("wrist_inner_")) || Lower.StartsWith(TEXT("wrist_outer_"))
						|| Lower.StartsWith(TEXT("clavicle_out_")) || Lower.StartsWith(TEXT("clavicle_scap_"))
						|| Lower.StartsWith(TEXT("clavicle_pec_")) || Lower.StartsWith(TEXT("spine_04_latissimus_"))))
					{
						UniformLeaves[Idx] = EUniformLeaf::Corrective;
					}
					OwnerBoneScales[Idx] = 1.0f;
				}
				else
				{
					const float Scale = USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(BoneName);
					OwnerBoneScales[Idx] = Scale;
					if (Scale < 0.2f)
					{
						const FString Lower = BoneName.ToString().ToLower();
						if (Lower.Contains(TEXT("upperarm")) || Lower.Contains(TEXT("deltoid"))
							|| Lower.Contains(TEXT("bicep")) || Lower.Contains(TEXT("tricep")) || Lower.Contains(TEXT("elbow")))
						{
							// Keep the length of the arm when the elbow bends.
							OwnerToAnchor[Idx] = Lower.EndsWith(TEXT("_l")) ? ShoulderL : ShoulderR;
						}
						else if (Scale < 0.01f || Lower.Contains(TEXT("pelvis")) || Lower.Contains(TEXT("hip"))
							|| Lower.Contains(TEXT("glute")) || Lower.Contains(TEXT("waist")))
						{
							OwnerToAnchor[Idx] = Hip;
						}
						else
						{
							OwnerToAnchor[Idx] = Sternum;
						}
					}
				}
			}
		}

		const USkeletalMesh* CachedBodyMeshAsset = nullptr;
		const USkeletalMesh* CachedOwnerMeshAsset = nullptr;
		TArray<int32> OwnerToBodyBoneMap;
		TArray<float> OwnerBoneScales;
		TArray<int32> OwnerToAnchor;
		TArray<EUniformLeaf> UniformLeaves;
		TBitArray<> FilledBodyBones;
		TArray<FTransform> CachedBodyCompSpaceTransforms;
		bool bIsCustomUniform = false;
		bool bGuardUniformLeaves = false;
		bool bHasValidSnapshot = false;
	};
}

float USpaceClothedBodyAnimInstance::CoveredBoneScaleForName(const FName BoneName)
{
	if (BoneName == NAME_None)
	{
		return 1.0f;
	}
	const FString Lower = BoneName.ToString().ToLower();

	// 0. Exposed anatomical regions (root, neck, head, hands, wrists, fingers): ALWAYS preserve
	//    exact 1.0x anatomical scale so neck seam, head alignment, hands, and weapon/prop grips
	//    remain pixel-perfect with zero pinching or shear.
	if (Lower == TEXT("root")
		|| Lower == TEXT("head")
		|| Lower.StartsWith(TEXT("neck_"))
		|| Lower.StartsWith(TEXT("hand_"))
		|| Lower.StartsWith(TEXT("wrist_"))
		|| Lower.StartsWith(TEXT("thumb_"))
		|| Lower.StartsWith(TEXT("index_"))
		|| Lower.StartsWith(TEXT("middle_"))
		|| Lower.StartsWith(TEXT("ring_"))
		|| Lower.StartsWith(TEXT("pinky_"))
		|| Lower.StartsWith(TEXT("metacarpal_"))
		|| Lower.StartsWith(TEXT("weapon_")))
	{
		return 1.0f;
	}

	// 1. Legs, knees & feet (100% covered by full-length pants + boots/sneakers): collapse to microscopic
	//    0.5% uniform scale inside pelvis/pants so thigh, knee, shin, ankle & foot skin can NEVER clip through.
	if (Lower.StartsWith(TEXT("thigh_"))
		|| Lower.StartsWith(TEXT("calf_"))
		|| Lower.StartsWith(TEXT("knee_"))
		|| Lower.StartsWith(TEXT("ankle_"))
		|| Lower.StartsWith(TEXT("foot_"))
		|| Lower.StartsWith(TEXT("ball_"))
		|| Lower.StartsWith(TEXT("bigtoe_"))
		|| Lower.StartsWith(TEXT("indextoe_"))
		|| Lower.StartsWith(TEXT("middletoe_"))
		|| Lower.StartsWith(TEXT("ringtoe_"))
		|| Lower.StartsWith(TEXT("pinkytoe_"))
		|| Lower.Contains(TEXT("thigh"))
		|| Lower.Contains(TEXT("calf"))
		|| Lower.Contains(TEXT("knee"))
		|| Lower.Contains(TEXT("shin"))
		|| Lower.Contains(TEXT("ankle"))
		|| Lower.Contains(TEXT("heel"))
		|| Lower.Contains(TEXT("toe"))
		|| Lower.Contains(TEXT("foot")))
	{
		return 0.005f;
	}

	// 2. Pelvis, torso, clavicles, upper arms & MetaHuman body RBF corrective helper bones
	//    (deltoid, pec, scap, trapez, latissimus, bicep, tricep, breast, rib, stomach, hip, glute, elbow):
	//    shrink aggressively to 15% uniform scale (spine_05 at 28% right below neck base) so chest,
	//    collarbones, shoulders, bra straps, ribs, elbows & hips stay 100% inside crewneck sweaters,
	//    hoodies, jackets & uniforms across BOTH CrowdSample AND hero body builds, while non-zero
	//    uniform scale keeps child hands/neck at exact 0.000 mm world position with zero shear.
	if (Lower == TEXT("spine_05"))
	{
		return 0.42f;
	}
	if (Lower.StartsWith(TEXT("pelvis"))
		|| Lower.StartsWith(TEXT("spine_"))
		|| Lower.StartsWith(TEXT("clavicle_"))
		|| Lower.StartsWith(TEXT("upperarm_"))
		|| Lower.Contains(TEXT("deltoid"))
		|| Lower.Contains(TEXT("pec"))
		|| Lower.Contains(TEXT("scap"))
		|| Lower.Contains(TEXT("trapez"))
		|| Lower.Contains(TEXT("latissimus"))
		|| Lower.Contains(TEXT("lat_"))
		|| Lower.Contains(TEXT("bicep"))
		|| Lower.Contains(TEXT("tricep"))
		|| Lower.Contains(TEXT("breast"))
		|| Lower.Contains(TEXT("rib"))
		|| Lower.Contains(TEXT("stomach"))
		|| Lower.Contains(TEXT("hip"))
		|| Lower.Contains(TEXT("glute"))
		|| Lower.Contains(TEXT("elbow"))
		|| Lower.Contains(TEXT("shoulder"))
		|| Lower.Contains(TEXT("clavicle"))
		|| Lower.Contains(TEXT("upperarm"))
		|| Lower.Contains(TEXT("waist"))
		|| Lower.Contains(TEXT("abdomen"))
		|| Lower.Contains(TEXT("torso"))
		|| Lower.Contains(TEXT("chest"))
		|| Lower.Contains(TEXT("sternum")))
	{
		return 0.12f;
	}

	// 3. Forearms: clear inward shrink (45%) under long sleeves with smooth taper at wrist cuff (85%).
	if (Lower.StartsWith(TEXT("lowerarm_twist_02_")))
	{
		return 0.85f;
	}
	if (Lower.StartsWith(TEXT("lowerarm_")) || Lower.Contains(TEXT("forearm")))
	{
		return 0.45f;
	}

	// 4. Any other uncategorized bone preserves exact 1.0x anatomical scale.
	return 1.0f;
}

void USpaceClothedBodyAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	if (!ParentBodyMesh.IsValid())
	{
		if (const USkeletalMeshComponent* OwnerComp = GetOwningComponent())
		{
			if (USkeletalMeshComponent* AttachedBody = Cast<USkeletalMeshComponent>(OwnerComp->GetAttachParent()))
			{
				ParentBodyMesh = AttachedBody;
			}
		}
	}
}

FAnimInstanceProxy* USpaceClothedBodyAnimInstance::CreateAnimInstanceProxy()
{
	return new FSpaceClothedBodyAnimProxy(this);
}

void USpaceClothedBodyAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}
