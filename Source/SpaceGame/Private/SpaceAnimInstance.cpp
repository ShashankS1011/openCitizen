#include "SpaceAnimInstance.h"
#include "SpaceReceiverMotion.h"
#include "SpaceShoulderRig.h"
#include "SpaceBenchWorld.h"
#include "SpaceBenchFeet.h"
#include "SpaceDayTrip.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"
#include "SpaceGait.h"
#include "SpacePlayerStride.h"
#include "SpacePlayerCrouch.h"
#include "SpaceGroundProfile.h"
#include "SpaceResidentStride.h"
#include "SpaceWyvernHelm.h"
#include "SpaceWyvernTransfer.h"
#include "SpaceCourierMotion.h"
#include "SpaceSite.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "BonePose.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/MemStack.h"
#include "Misc/PackageName.h"
#include "PoseSearch/PoseSearchDatabase.h"
#if WITH_EDITOR
#include "PoseSearch/PoseSearchDerivedData.h"
#endif
#include "PoseSearch/PoseSearchHistory.h"
#include "PoseSearch/PoseSearchLibrary.h"
#include "PoseSearch/PoseSearchSchema.h"
#include <atomic>
#include <initializer_list>

bool SpacePlayerStride::Enabled()
{
	static const bool bEnabled = !FParse::Param(FCommandLine::Get(), TEXT("LegacyPlayerMotion"));
	return bEnabled;
}

bool SpaceResidentStride::Enabled()
{
	static const bool bEnabled = !FParse::Param(FCommandLine::Get(), TEXT("LegacyResidentStride"));
	return bEnabled;
}

bool SpaceResidentStride::IndividualWalks()
{
	static const bool bVaried = !FParse::Param(FCommandLine::Get(), TEXT("UniformResidentWalk"));
	return bVaried && Enabled();
}

bool SpaceAttention::WalkingTurns()
{
	static const bool bTurns = !FParse::Param(FCommandLine::Get(), TEXT("LegacyWalkTurns"));
	return bTurns && SpaceResidentStride::Enabled();
}

bool SpacePlayerCrouch::Enabled()
{
	static const bool bEnabled = !FParse::Param(FCommandLine::Get(), TEXT("LegacyPilotCrouch"));
	return bEnabled && SpacePlayerStride::Enabled();
}

namespace
{
	FName ResidentWalkTake()
	{
		static const FName Take(TEXT("MH_M_Neutral_Walk_Loop_F"));
		return Take;
	}

	FName PilotCrouchTake(bool Lower)
	{
		static const FName Entry(TEXT("MH_MM_Unarmed_Crouch_Entry"));
		static const FName Exit(TEXT("MH_MM_Unarmed_Crouch_Exit"));
		return Lower ? Entry : Exit;
	}

	FName PilotStrideTake(SpacePlayerStride::ETake Take)
	{
		static const FName Names[] = {
			NAME_None,
			TEXT("MH_M_Relaxed_Walk_Start_F_Lfoot"), TEXT("MH_M_Relaxed_Walk_Start_F_Rfoot"),
			TEXT("MH_M_Relaxed_Run_Start_F_Lfoot"), TEXT("MH_M_Relaxed_Run_Start_F_Rfoot"),
			TEXT("MH_M_Relaxed_Sprint_Start_F_Lfoot"), TEXT("MH_M_Relaxed_Sprint_Start_F_Rfoot"),
			TEXT("MH_M_Relaxed_Walk_Stop_F_Lfoot"), TEXT("MH_M_Relaxed_Walk_Stop_F_Rfoot"),
			TEXT("MH_M_Relaxed_Run_Stop_F_Lfoot"), TEXT("MH_M_Relaxed_Run_Stop_F_Rfoot"),
			TEXT("MH_M_Relaxed_Sprint_Stop_F_Lfoot"), TEXT("MH_M_Relaxed_Sprint_Stop_F_Rfoot"),
			TEXT("MH_M_Relaxed_Stand_Turn_090_L"), TEXT("MH_M_Relaxed_Stand_Turn_090_R")
		};
		static_assert(UE_ARRAY_COUNT(Names)==static_cast<int32>(SpacePlayerStride::ETake::Count));
		return Names[static_cast<int32>(Take)];
	}

	FName PilotGradeTake(bool bUp, bool bRun)
	{
		static const FName Names[] = {
			TEXT("MH_M_Relaxed_Walk_Slope_down_Loop_F"), TEXT("MH_M_Relaxed_Walk_Slope_up_Loop_F"),
			TEXT("MH_M_Relaxed_Run_Slope_down_Loop_F"), TEXT("MH_M_Relaxed_Run_Slope_up_Loop_F")
		};
		return Names[(bUp ? 1 : 0)+(bRun ? 2 : 0)];
	}

	struct FPilotGround
	{
		SpaceGround::FProfile Surface;
		SpaceGround::FGrade Source;
		bool bStable = false;
		bool bForward = false;
		bool bLanding = false;

		bool TracksTread() const { return bStable && (Surface.Stairs() || bLanding); }

		// Only called for the moving character's grounded body on the
		// game thread. The worker gets this immutable surface in mesh space.
		void Sample(const AActor& Walker, const FTransform& Mesh, SpaceGround::FFlight Flight,
			SpaceResidentStride::FSurvey* Survey = nullptr)
		{
			const UWorld* World = Walker.GetWorld();
			if (Survey) { Survey->Support=SpaceResidentStride::ESupport::Sweep; }
			if (!World) { Surface = {}; return; }
			FCollisionQueryParams Query(TEXT("PilotFooting"),false,&Walker);
			FCollisionResponseParams Responses;
			Responses.CollisionResponse.SetResponse(ECC_Pawn,ECR_Ignore);
			const auto Probe = [&](double X,double Y)
			{
				FHitResult Hit;
				SpaceGround::FPlane Plane;
				const FVector Start = Mesh.TransformPosition(FVector(X,Y,82.));
				const FVector End = Mesh.TransformPosition(FVector(X,Y,-92.));
				if (World->LineTraceSingleByChannel(Hit,Start,End,ECC_Visibility,Query,Responses) && !Hit.bStartPenetrating)
				{
					const FVector Normal = Mesh.InverseTransformVectorNoScale(Hit.ImpactNormal);
					if (Normal.Z>.73)
					{
						Plane = {Mesh.InverseTransformPosition(Hit.ImpactPoint).Z,-Normal.X/Normal.Z,-Normal.Y/Normal.Z,true};
					}
				}
				return Plane;
			};
			const auto Vertical = [&](double Y) { return Probe(0.,Y); };
			const auto Riser = [&](double A, double B, double ZA, double ZB)
			{
				const double Z = .5*(ZA+ZB);
				const FVector Low = Mesh.TransformPosition(FVector(0.,ZA<ZB ? A : B,Z));
				const FVector High = Mesh.TransformPosition(FVector(0.,ZA<ZB ? B : A,Z));
				FHitResult Hit;
				if (World->LineTraceSingleByChannel(Hit,Low,High,ECC_Visibility,Query,Responses) && !Hit.bStartPenetrating)
				{
					const FVector N = Mesh.InverseTransformVectorNoScale(Hit.ImpactNormal);
					if (FMath::Abs(N.Y)>.6)
					{
						return SpaceGround::FEdge{Mesh.InverseTransformPosition(Hit.ImpactPoint).Y,-N.X/N.Y};
					}
				}
				// Open risers have no vertical face. Locate the edge of the
				// next tread to within two centimetres instead.
				for (int32 J=0; J<2; ++J)
				{
					const double Mid = .5*(A+B);
					const auto Plane = Vertical(Mid);
					if (!Plane.Hit) { break; }
					if (FMath::Abs(Plane.Z-ZA)<2.) { A=Mid; } else { B=Mid; }
				}
				return SpaceGround::FEdge{.5*(A+B),0.};
			};
			Surface.Trace(Vertical,Riser,Flight,Survey!=nullptr);
			if (Flight.Run>0. && !Surface.Valid) { Surface.FollowStairs(Vertical,Riser,Flight); }
			if (Survey)
			{
				Survey->Support=SpaceResidentStride::Fit(Surface,[&](double X){ return Probe(X,0.); });
			}
		}
	};

	const TCHAR* ClipFolder = TEXT("/Game/Characters/Mannequins/Anims");
	const TCHAR* MetaHumanClipFolder = TEXT("/Game/Animation/MetaHuman/Locomotion");
	const TCHAR* MetaHumanRetargetedFolder = TEXT("/Game/Animation/MetaHuman/Retargeted");

	// All 11 canonical Epic GASP + Lyra UPoseSearchDatabase asset paths (lazily loaded once on Game Thread).
	const TCHAR* DbPathUnarmedWalkRelaxed = TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkRelaxed");
	const TCHAR* DbPathUnarmedWalkBrisk   = TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkBrisk");
	const TCHAR* DbPathUnarmedJogSprint   = TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint");
	const TCHAR* DbPathCarryCargoCrate    = TEXT("/Game/Animation/GASP/Databases/PSD_Carry_CargoCrate");
	const TCHAR* DbPathSeatedSocial       = TEXT("/Game/Animation/GASP/Databases/PSD_Seated_CivilianSocial");
	const TCHAR* DbPathSeatedShipCrew     = TEXT("/Game/Animation/GASP/Databases/PSD_Seated_ShipCrew");
	const TCHAR* DbPathArmedRifleLowReady = TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_LowReady");
	const TCHAR* DbPathArmedRifleADS      = TEXT("/Game/Animation/GASP/Databases/PSD_Armed_Rifle_ADS");
	const TCHAR* DbPathCombatCoverLow     = TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverLow");
	const TCHAR* DbPathCombatCoverHigh    = TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverHigh");
	const TCHAR* DbPathCombatUnarmedCQC   = TEXT("/Game/Animation/GASP/Databases/PSD_Combat_UnarmedCQC");

	const TCHAR* AllPopulatedMotionMatchingDatabases[11] = {
		DbPathUnarmedWalkRelaxed,
		DbPathUnarmedWalkBrisk,
		DbPathUnarmedJogSprint,
		DbPathCarryCargoCrate,
		DbPathSeatedSocial,
		DbPathSeatedShipCrew,
		DbPathArmedRifleLowReady,
		DbPathArmedRifleADS,
		DbPathCombatCoverLow,
		DbPathCombatCoverHigh,
		DbPathCombatUnarmedCQC,
	};

	FTransformTrajectory ConvertCharTrajectoryToMeshCompSpace(const FTransformTrajectory& InCharLocal)
	{
		FTransformTrajectory Out;
		Out.Samples.Reserve(InCharLocal.Samples.Num());
		for (const FTransformTrajectorySample& Sample : InCharLocal.Samples)
		{
			FTransformTrajectorySample CompSample;
			// Character Actor Local (+X Forward, +Y Right, +Z Planet-Up) ->
			// MetaHuman Body Component Space (+X Left, +Y Forward, +Z Planet-Up).
			CompSample.Position = FVector(-Sample.Position.Y, Sample.Position.X, Sample.Position.Z);
			CompSample.Facing = Sample.Facing;
			CompSample.TimeInSeconds = Sample.TimeInSeconds;
			Out.Samples.Add(CompSample);
		}
		return Out;
	}

	// Travel directions the clips come in, clockwise from straight ahead, 45 degrees apart.
	const TCHAR* DirectionNames[8] = {TEXT("Fwd"), TEXT("Fwd_Right"), TEXT("Right"), TEXT("Bwd_Right"), TEXT("Bwd"), TEXT("Bwd_Left"),
		TEXT("Left"), TEXT("Fwd_Left")};

	// Speeds, metres a second: below WalkFull the idle is mixed in; between JogStart and JogFull
	// walking gives way to jogging. The clips are played faster or slower to match the ground.
	// Full translation at a deliberate walk. A 3.2 m/s player is already
	// jogging. Holding the walk/run midpoint there blended incompatible
	// support phases and made both feet skate.
	constexpr float WalkFull = .77f;
	constexpr float JogStart = 2.15f;
	constexpr float JogFull = 3.1f;
	constexpr float WalkClipSpeed = 1.62f;
	constexpr float JogClipSpeed = 4.05f;
	constexpr float AimRangeRad = 1.05f; // the aim poses are for about 60 degrees up and down
	constexpr float MaxLookAtRad = 70.0f * (UE_PI / 180.0f); // +/-70 deg comfortable MetaHuman look cone

	// Foot-lock IK sphere-sweep envelope along -PlanetUpWorld (15 cm foot sole diameter bridges open catwalk grates).
	constexpr double FootTraceUpCm = 26.0;
	constexpr double FootTraceDownCm = 42.0;
	constexpr float MaxFootOffsetCm = 18.0f;
	constexpr float FootSoleSweepRadiusCm = 7.5f;
	constexpr double MinFootWalkableNormalDot = 0.65; // ~49.5 deg max slope; rejects handrails, walls, and vertical curb sides
	constexpr float FootLedgeDropGuardCm = 16.0f;
	constexpr float MaxFootPelvisDropCm = 14.0f;

	std::atomic<int32> GStraightenSpineMetaHumanCalls{0};
	std::atomic<int32> GSitAstrideSmartObjectCalls{0};
	std::atomic<int32> GMotionMatchSearchCalls{0};
	std::atomic<int32> GMotionMatchHitCalls{0};

	FName OverlayToName(const ESpaceLocomotionOverlay InOverlay)
	{
		switch (InOverlay)
		{
		case ESpaceLocomotionOverlay::RelaxedWalk:                return FName(TEXT("RelaxedWalk"));
		case ESpaceLocomotionOverlay::BriskWalk:                  return FName(TEXT("BriskWalk"));
		case ESpaceLocomotionOverlay::Jog:                        return FName(TEXT("Jog"));
		case ESpaceLocomotionOverlay::CarryCargoCrateTwoHand:     return FName(TEXT("CarryCargoCrateTwoHand"));
		case ESpaceLocomotionOverlay::HoldDrinkGlass:             return FName(TEXT("HoldDrinkGlass"));
		case ESpaceLocomotionOverlay::ArmedPatrolRifleLow:        return FName(TEXT("ArmedPatrolRifleLow"));
		case ESpaceLocomotionOverlay::ArmedAimRifle:              return FName(TEXT("ArmedAimRifle"));
		case ESpaceLocomotionOverlay::CombatCoverLow:             return FName(TEXT("CombatCoverLow"));
		case ESpaceLocomotionOverlay::CombatCoverHigh:            return FName(TEXT("CombatCoverHigh"));
		case ESpaceLocomotionOverlay::HandToHandGuard:            return FName(TEXT("HandToHandGuard"));
		case ESpaceLocomotionOverlay::SeatedPilotPrimary:         return FName(TEXT("SeatedPilotPrimary"));
		case ESpaceLocomotionOverlay::SeatedEngineeringSecondary: return FName(TEXT("SeatedEngineeringSecondary"));
		case ESpaceLocomotionOverlay::SeatedBarDrink:             return FName(TEXT("SeatedBarDrink"));
		case ESpaceLocomotionOverlay::SeatedDinerEat:             return FName(TEXT("SeatedDinerEat"));
		case ESpaceLocomotionOverlay::SeatedTransitIdle:          return FName(TEXT("SeatedTransitIdle"));
		case ESpaceLocomotionOverlay::OperateWallPanel:           return FName(TEXT("OperateWallPanel"));
		default:                                                  return FName(TEXT("RelaxedWalk"));
		}
	}

	FName GestureToName(const ESpaceConversationGesture InGesture)
	{
		switch (InGesture)
		{
		case ESpaceConversationGesture::IdleListen:         return FName(TEXT("IdleListen"));
		case ESpaceConversationGesture::NodAgree:           return FName(TEXT("NodAgree"));
		case ESpaceConversationGesture::ExplainHands:       return FName(TEXT("ExplainHands"));
		case ESpaceConversationGesture::LaughCheerful:      return FName(TEXT("LaughCheerful"));
		case ESpaceConversationGesture::CrossArmsDefensive: return FName(TEXT("CrossArmsDefensive"));
		case ESpaceConversationGesture::PointArgumentAngry: return FName(TEXT("PointArgumentAngry"));
		case ESpaceConversationGesture::SipDrink:           return FName(TEXT("SipDrink"));
		case ESpaceConversationGesture::EatBite:            return FName(TEXT("EatBite"));
		case ESpaceConversationGesture::CheckDatapad:       return FName(TEXT("CheckDatapad"));
		default:                                            return FName(TEXT("IdleListen"));
		}
	}

	void BuildPlanetTangentBasis(
		const FVector& ActorForward,
		const FVector& PlanetUpWorld,
		FVector& OutTangentFwd,
		FVector& OutTangentRight,
		FVector& OutSafeUp)
	{
		OutSafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		FVector FwdProj = ActorForward - OutSafeUp * FVector::DotProduct(ActorForward, OutSafeUp);
		if (FwdProj.IsNearlyZero(1.0e-5))
		{
			const FVector RefAxis = (FMath::Abs(OutSafeUp.Z) < 0.9) ? FVector::UpVector : FVector::ForwardVector;
			FwdProj = FVector::CrossProduct(RefAxis, OutSafeUp);
		}
		OutTangentFwd = FwdProj.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		OutTangentRight = FVector::CrossProduct(OutSafeUp, OutTangentFwd).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	}

	bool IsClipCompatible(const UAnimSequence* Clip, const FBoneContainer& Bones)
	{
		if (!Clip || !Bones.IsValid())
		{
			return false;
		}
		const USkeleton* ClipSkel = Clip->GetSkeleton();
		const USkeleton* PoseSkel = Bones.GetSkeletonAsset();
		if (!ClipSkel || !PoseSkel)
		{
			return false;
		}
		if (ClipSkel == PoseSkel)
		{
			return true;
		}
		if (const USkeletalMesh* PoseMesh = Bones.GetSkeletalMeshAsset())
		{
			return ClipSkel->IsCompatibleMesh(PoseMesh);
		}
		return false;
	}

	bool IsClipCompatibleWithOwner(
		const UAnimSequence* Clip,
		const USkeletalMesh* OwnerMesh,
		const USkeleton* OwnerSkel)
	{
		if (!Clip)
		{
			return false;
		}
		if (!OwnerMesh && !OwnerSkel)
		{
			return true;
		}
		const USkeleton* ClipSkel = Clip->GetSkeleton();
		if (!ClipSkel)
		{
			return false;
		}
		if (OwnerSkel && ClipSkel == OwnerSkel)
		{
			return true;
		}
		if (OwnerMesh)
		{
			return ClipSkel->IsCompatibleMesh(OwnerMesh);
		}
		return false;
	}

	/**
	 * Legacy spacesuit spine straightening (disabled for MetaHumans via ShouldApplyStraightenSpine).
	 */
	void StraightenSpine(FCompactPose& Pose, const float Keep)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		if (!Bones.IsValid() || Pose.GetNumBones() <= 0)
		{
			return;
		}
		const auto Find = [&Bones](const TCHAR* Name)
		{
			const int32 Mesh = Bones.GetPoseBoneIndexForBoneName(FName(Name));
			return Mesh == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
		};
		const auto MeshRotation = [&Pose](FCompactPoseBoneIndex Bone)
		{
			FQuat Rotation = Pose[Bone].GetRotation();
			for (FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
			{
				Rotation = Pose[Parent].GetRotation() * Rotation;
			}
			return Rotation;
		};
		const TCHAR* SpineNames[5] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05")};
		const TCHAR* KeptNames[3] = {TEXT("clavicle_l"), TEXT("clavicle_r"), TEXT("neck_01")};
		FCompactPoseBoneIndex Kept[3] = {Find(KeptNames[0]), Find(KeptNames[1]), Find(KeptNames[2])};
		FCompactPoseBoneIndex Chest = Find(SpineNames[4]);
		if (!Chest.IsValid())
		{
			Chest = Find(SpineNames[2]);
		}
		if (!Chest.IsValid())
		{
			return;
		}
		FQuat Aimed[3];
		for (int32 Index = 0; Index < 3; ++Index)
		{
			Aimed[Index] = Kept[Index].IsValid() ? MeshRotation(Kept[Index]) : FQuat::Identity;
		}
		for (const TCHAR* Name : SpineNames)
		{
			const FCompactPoseBoneIndex Bone = Find(Name);
			if (Bone.IsValid())
			{
				Pose[Bone].SetRotation(FQuat::Slerp(Pose.GetRefPose(Bone).GetRotation(), Pose[Bone].GetRotation(), Keep));
			}
		}
		const FQuat ChestNow = MeshRotation(Chest);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			if (Kept[Index].IsValid() && Pose.GetParentBoneIndex(Kept[Index]) == Chest)
			{
				Pose[Kept[Index]].SetRotation((ChestNow.Inverse() * Aimed[Index]).GetNormalized());
			}
		}
	}

	/**
	 * Lays the body astride a speeder bike saddle (retired for Smart-Object slots via ShouldApplySitAstride).
	 */
	void SitAstride(FCompactPose& Pose, const FSpaceRidePose& Ride)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		if (!Bones.IsValid() || Pose.GetNumBones() <= 0)
		{
			return;
		}
		const auto Find = [&Bones](const FString& Name)
		{
			const int32 Mesh = Bones.GetPoseBoneIndexForBoneName(FName(*Name));
			return Mesh == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
		};
		const auto InBody = [&Pose](FCompactPoseBoneIndex Bone)
		{
			FTransform Out = Pose[Bone];
			for (FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
			{
				Out = Out * Pose[Parent];
			}
			return Out;
		};
		const auto Turn = [&Pose, &InBody](FCompactPoseBoneIndex Bone, const FQuat& InBodyRotation)
		{
			const FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone);
			const FQuat Above = Parent.IsValid() ? InBody(Parent).GetRotation() : FQuat::Identity;
			Pose[Bone].SetRotation((Above.Inverse() * InBodyRotation).GetNormalized());
		};
		const auto Aim = [&](const FString& BoneName, const FString& NextName, const FVector& Toward)
		{
			const FCompactPoseBoneIndex Bone = Find(BoneName);
			const FCompactPoseBoneIndex NextBone = Find(NextName);
			if (!Bone.IsValid() || !NextBone.IsValid())
			{
				return;
			}
			const FTransform Now = InBody(Bone);
			const FVector Along = (InBody(NextBone).GetLocation() - Now.GetLocation()).GetSafeNormal();
			const FVector Want = (Toward - Now.GetLocation()).GetSafeNormal();
			if (!Along.IsNearlyZero() && !Want.IsNearlyZero())
			{
				Turn(Bone, FQuat::FindBetweenNormals(Along, Want) * Now.GetRotation());
			}
		};

		const TCHAR* Sides[2] = {TEXT("l"), TEXT("r")};
		FQuat FootStanding[2];
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FCompactPoseBoneIndex Foot = Find(FString::Printf(TEXT("foot_%s"), Sides[Side]));
			FootStanding[Side] = Foot.IsValid() ? InBody(Foot).GetRotation() : FQuat::Identity;
		}
		const double Lean = FMath::DegreesToRadians(Ride.LeanDeg);
		const FQuat Forward = FQuat::FindBetweenNormals(FVector::UpVector, FVector(0.0, FMath::Sin(Lean), FMath::Cos(Lean)));
		const FQuat Back = FQuat::FindBetweenNormals(FVector(0.0, FMath::Sin(Lean * 0.8), FMath::Cos(Lean * 0.8)), FVector::UpVector);
		if (const FCompactPoseBoneIndex Spine = Find(TEXT("spine_01")); Spine.IsValid() && !Ride.bLegsOnly)
		{
			Turn(Spine, Forward * InBody(Spine).GetRotation());
		}
		if (const FCompactPoseBoneIndex Neck = Find(TEXT("neck_01")); Neck.IsValid() && !Ride.bLegsOnly)
		{
			Turn(Neck, Back * InBody(Neck).GetRotation());
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FString S = Sides[Side];
			Aim(TEXT("thigh_") + S, TEXT("calf_") + S, Ride.Knee[Side]);
			Aim(TEXT("calf_") + S, TEXT("foot_") + S, Ride.Ankle[Side]);
			if (const FCompactPoseBoneIndex Foot = Find(TEXT("foot_") + S); Foot.IsValid())
			{
				Turn(Foot, FootStanding[Side]);
			}
			if (!Ride.bLegsOnly)
			{
				Aim(TEXT("upperarm_") + S, TEXT("lowerarm_") + S, Ride.Elbow[Side]);
				Aim(TEXT("lowerarm_") + S, TEXT("hand_") + S, Ride.Wrist[Side]);
			}
		}
	}

	void ApplyDistributedLookAt(
		FCompactPose& Pose,
		const float YawRad,
		const float PitchRad,
		const TCHAR* const* BoneNames,
		const float* BoneShares,
		const int32 BoneCount,
		const float RollRad = 0.f)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		for (int32 Index = 0; Index < BoneCount; ++Index)
		{
			const int32 MeshIdx = Bones.GetPoseBoneIndexForBoneName(FName(BoneNames[Index]));
			if (MeshIdx == INDEX_NONE)
			{
				continue;
			}
			const FCompactPoseBoneIndex Bone = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIdx));
			if (!Bone.IsValid())
			{
				continue;
			}
			FQuat Above = FQuat::Identity;
			for (FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
			{
				Above = Pose[Parent].GetRotation() * Above;
			}
			FQuat Turn = FQuat(FVector::UpVector, YawRad * BoneShares[Index])
				* FQuat(FVector::ForwardVector, PitchRad * BoneShares[Index]);
			if (RollRad != 0.f) { Turn *= FQuat(FVector::RightVector, RollRad * BoneShares[Index]); }
			Pose[Bone].SetRotation((Above.Inverse() * Turn * Above * Pose[Bone].GetRotation()).GetNormalized());
		}
	}

	// In a close conversation an authored glance away should carry the hands
	// and shoulders, with the eyes returning to the visitor. Work in mesh space
	// (+Y faces forward) so the correction also holds on the far side of a moon.
	void AttendToSpeaker(FCompactPose& Pose, const float Yaw, const float Pitch, const float Weight,
		const SpaceSpeech::FCue& Cue, const float Resting)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 MeshIdx = Bones.GetPoseBoneIndexForBoneName(TEXT("head"));
		if (MeshIdx == INDEX_NONE) { return; }
		FQuat Rest = FQuat::Identity;
		FQuat Posed = FQuat::Identity;
		const FCompactPoseBoneIndex Head = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIdx));
		if (!Head.IsValid()) { return; }
		for (auto Joint = Head; Joint.IsValid(); Joint = Pose.GetParentBoneIndex(Joint))
		{
			Rest = Bones.GetRefPoseTransform(Joint).GetRotation() * Rest;
			Posed = Pose[Joint].GetRotation() * Posed;
		}
		const FQuat Current = (Posed * Rest.Inverse()).GetNormalized();
		const FVector Looking = Current.RotateVector(FVector::RightVector);
		const float ActualYaw = static_cast<float>(FMath::Atan2(-Looking.X, Looking.Y));
		const float ActualPitch = static_cast<float>(FMath::Atan2(Looking.Z, Looking.Size2D()));
		const FQuat Upright = FQuat(FVector::UpVector,ActualYaw)*FQuat(FVector::ForwardVector,ActualPitch);
		const FVector ActualUp = Upright.UnrotateVector(Current.GetUpVector());
		const float ActualRoll = static_cast<float>(FMath::Atan2(ActualUp.X,ActualUp.Z));

		// Pitch about the turned head's side axis. A pitch about world X when
		// looking sideways produces a very visible sideways kink instead.
		const float Turn = FMath::Clamp(FMath::UnwindRadians(.74f*Yaw + Cue.Yaw - ActualYaw),-1.18f,1.18f);
		const float Lift = FMath::Clamp(.76f*Pitch + Cue.Pitch - ActualPitch,-.73f,.73f);
		// A standing worker can keep watching their task between glances.
		// Recover only the excessive head cant left by the base clip, using
		// the skull frame itself so yaw never turns into a lateral bend.
		const float Limit = FMath::Lerp(.135f, .061f, Weight);
		const float Lean = FMath::Clamp(ActualRoll*(1.f-.69f*Weight),-Limit,Limit) + Cue.Roll;
		const float Strength = FMath::Max(Weight,Resting);
		const float Gaze = Weight/FMath::Max(.001f,Strength);
		const FQuat Desired = FQuat(FVector::UpVector,ActualYaw+Turn*Gaze)
			* FQuat(FVector::ForwardVector,ActualPitch+Lift*Gaze) * FQuat(FVector::RightVector,Lean);
		const FQuat Correction = (Desired * Current.Inverse()).GetNormalized();
		const TCHAR* Chain[] = {TEXT("spine_05"),TEXT("neck_01"),TEXT("neck_02"),TEXT("head")};
		const bool bPinned = Cue.bConversation && !Cue.bHandsFree;
		const float Shares[] = {bPinned ? 0.f : .09f,bPinned ? .35f : .26f,.27f,.32f};
		float Carry = 0.f;
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Chain); ++Index)
		{
			Carry += Shares[Index];
			const int32 JointIdx = Bones.GetPoseBoneIndexForBoneName(FName(Chain[Index]));
			if (JointIdx == INDEX_NONE) { continue; }
			const FCompactPoseBoneIndex Joint = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(JointIdx));
			if (!Joint.IsValid()) { continue; }
			FQuat Above = FQuat::Identity;
			for (auto Parent = Pose.GetParentBoneIndex(Joint); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
			{
				Above = Pose[Parent].GetRotation() * Above;
			}
			const FQuat Step = FQuat::Slerp(FQuat::Identity,Correction,Strength*Carry);
			Pose[Joint].SetRotation((Above.Inverse()*Step*Above*Pose[Joint].GetRotation()).GetNormalized());
			Carry = 0.f;
		}
	}

	enum class EServiceCarry : uint8 { None, Cup, Tray, Reader };

	struct FSmartObjectPoseParams
	{
		USpaceAnimInstance::FKitAnimation FieldKit;
		USpaceAnimInstance::FPanelAnimation Panel;
		FTransform ScannerInMesh = FTransform::Identity;
		float ScannerGrip = 0.f;
		float ScannerPress = 0.f;
		float ScannerDial = 0.f;
		bool bOperateScanner = false;
		EServiceCarry CarryKind = EServiceCarry::None;
		bool bCarryFromChest = false;
		SpaceRefreshment::FPose CupMotion;
		SpaceCheckout::FTurn Checkout;
		float GreetingSecondsLeft = 0.f;
		SpaceHandGame::FThrow RoundHand;
		FVector ToPartner=FVector::ZeroVector;
		SpaceCounterService::FPose Table;
		FVector BarFront = FVector::ZeroVector;
		FVector PickupLocal = FVector::ZeroVector;
		float ReceiveAlpha = 0.f;
		FTransform ItemInWrist = FTransform::Identity;
		FQuat GripInWrist = FQuat::Identity;
		FVector RimCm = FVector::ZeroVector;
		FVector LipInHead = FVector::ZeroVector;
		bool bMetaHumanActive = false;
		bool bInSmartObject = false;
		bool bHasSeatHipTarget = false;
		FName ActiveSlotKind = NAME_None;
		ESpaceLocomotionOverlay Overlay = ESpaceLocomotionOverlay::RelaxedWalk;
		ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
		bool bIsSpeaking = false;
		bool bHasLeftHandLocal = false;
		bool bHasRightHandLocal = false;
		FVector LeftHandLocalCm = FVector::ZeroVector;
		FVector RightHandLocalCm = FVector::ZeroVector;
		float HandIKAlpha = 0.0f;
		float GroundSpeedCm = 0.0f;
		float FreeHandWeight = 0.f;
		float StridePhase = 0.0f;
		float IdlePhaseSec = 0.0f;
		float LeftFootOffsetCm = 0.0f;
		float RightFootOffsetCm = 0.0f;

		// Phase B VS2 Combat, Cover, Weapon & CQC Pose Parameters
		FSpaceCombatOverlayEval CombatEval;
		uint8 CoverPeekMode = 0;
		float CoverPeekBlendAlpha = 0.0f;
		FVector CoverPeekOffsetLocalCm = FVector::ZeroVector;
		float CoverPelvisDropCm = 0.0f;
		FVector CoverNormalComp = FVector::ZeroVector;
		float RecoilKickbackCm = 0.0f;
		float RecoilPitchDeg = 0.0f;
		int32 MeleeActionCount = 0;
		float MeleeStrikeAlpha = 0.0f;

		// Real retargeted Epic GASP / Lyra mocap base flags (prevent double-bend over authentic mocap).
		bool bHasSeatedMocapBase = false;
		bool bHasCrouchMocapBase = false;
		bool bBlendingGaits = false;
		bool bHasMeleeMocapBase = false;
		bool bHasArmedMocapBase = false;

		// Calibrated Two-Hand Weapon/Prop Left-Hand IK & Seated Pelvis Surface Alignment
		bool bHasLeftHandIKTarget = false;
		FVector LeftHandIKTargetCompCm = FVector::ZeroVector;
		bool bHasLeftHandIKRot = false;
		FQuat LeftHandIKRotComp = FQuat::Identity;
		float LeftHandIKAlpha = 0.0f;
		float SeatPelvisOffsetZ = 0.0f;
		float PilotSitting = 1.f;
		float BenchFootRest = 1.f;
		SpaceBench::FFeet BenchFeet;
		bool bPassengerMount = false;
		FVector PassengerPelvis = FVector::ZeroVector;
		bool bHasTargetSeatedPelvisZ = false;
		float TargetSeatedPelvisZCm = 0.0f;
		float TargetSeatSurfaceZCm = 0.0f;

		// Universal Planet-Up Foot-Lock IK, Finger Grip Archetype & Upper-Body Weapon Suppression
		bool bInAir = false;
		bool bEnableFootLock = false;
		FTransform MeshInSupport = FTransform::Identity;
		double ContactDeltaSeconds = 0.;
		bool bPlayerStride = false;
		bool bLevelWalk = false;
		bool bEaseToeOff = false;
		bool bMeasureToeSpeed = false;
		bool bReturnToRest = false;
		SpaceAttention::FWeight Standing;
		float WalkBank = 0.f, WalkTwist = 0.f;
		SpacePlayerCrouch::FFrame Posture;
		SpacePlayerStride::FSample Transition;
		const FPilotGround* Ground = nullptr;
		FVector LeftFootNormalComp = FVector::UpVector;
		FVector RightFootNormalComp = FVector::UpVector;
		FName HeldPropId = NAME_None;
		ESpaceStance EffectiveStance = ESpaceStance::Unarmed;
		float UpperBodySuppressWeaponIKAlpha = 0.0f;

		// Division Tactical Cover, GASP Obstacle Traversal & Ship Ergonomic Flags
		bool bDivisionCoverActive = false;
		float DivisionCoverPeekAlpha = 0.0f;
		float DivisionCoverCrouchAlpha = 0.0f;
		float DivisionCoverBlindFireAlpha = 0.0f;
		bool bDivisionBackFlushToWall = false;
		ESpaceCoverFacing DivisionCoverFacingShoulder = ESpaceCoverFacing::RightShoulder;
		bool bTraversalActive = false;
		bool bShipErgonomicActive = false;
	};

	struct FShipErgonomicProxyParams
	{
		bool bActive = false;
		ESpaceShipStationAnimMode Mode = ESpaceShipStationAnimMode::None;
		bool bHasValidCompTargets = false;
		bool bPalmFrames = false;
		bool bPassenger = false;
		bool bTransfer = false;
		float TransferStance = 0.f;
		float Armrest[2] = {};
		FVector2D ThumbPress = FVector2D(-1., -1.);
		float GripAmount[2] = {1.f, 1.f};
		float LeftReach = 0.f;
		float RightReach = 0.f;

		FVector RightHandCompCm = FVector::ZeroVector;
		FQuat RightHandRotComp = FQuat::Identity;
		float RightHandWeight = 0.0f;

		FVector LeftHandCompCm = FVector::ZeroVector;
		FQuat LeftHandRotComp = FQuat::Identity;
		float LeftHandWeight = 0.0f;

		FVector LeftFootCompCm = FVector::ZeroVector;
		FQuat LeftFootRotComp = FQuat::Identity;
		float LeftFootWeight = 0.0f;

		FVector RightFootCompCm = FVector::ZeroVector;
		FQuat RightFootRotComp = FQuat::Identity;
		float RightFootWeight = 0.0f;

		float SpineBreathPitchDeg = 0.0f;
		float SpineCounterLeanRollDeg = 0.0f;
		FRotator HeadTiltOffset = FRotator::ZeroRotator;
		bool bSuppressHeadTilt = false;
		ESpaceErgonomicFingerGripPreset LeftHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		ESpaceErgonomicFingerGripPreset RightHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
	};

	FVector CharLocalMetersToBodyCompCm(const FVector& CharLocalM, const FVector& ReferenceCompCm)
	{
		// Character Actor Local (+X Fwd, +Y Right, +Z Up) -> MetaHuman Body Component Space (+X Left, +Y Forward, +Z Up)
		return ReferenceCompCm + FVector(-CharLocalM.Y * 100.0, CharLocalM.X * 100.0, CharLocalM.Z * 100.0);
	}

	FCompactPoseBoneIndex FindCompactBone(const FCompactPose& Pose, const FName BoneName)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 MeshIdx = Bones.GetPoseBoneIndexForBoneName(BoneName);
		return MeshIdx == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIdx));
	}

	FTransform GetBoneCompTransform(const FCompactPose& Pose, const FCompactPoseBoneIndex Bone)
	{
		FTransform Out = Pose[Bone];
		for (FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
		{
			Out = Out * Pose[Parent];
		}
		return Out;
	}

	void SetBoneCompRotation(FCompactPose& Pose, const FCompactPoseBoneIndex Bone, const FQuat& CompRotation)
	{
		if (!Bone.IsValid())
		{
			return;
		}
		const FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone);
		const FQuat ParentRot = Parent.IsValid() ? GetBoneCompTransform(Pose, Parent).GetRotation() : FQuat::Identity;
		Pose[Bone].SetRotation((ParentRot.Inverse() * CompRotation).GetNormalized());
	}

	void ApplyCompSpaceDeltaRotation(FCompactPose& Pose, const FName BoneName, const FQuat& DeltaCompRot)
	{
		const FCompactPoseBoneIndex Bone = FindCompactBone(Pose, BoneName);
		if (!Bone.IsValid())
		{
			return;
		}
		const FQuat CurrentCompRot = GetBoneCompTransform(Pose, Bone).GetRotation();
		SetBoneCompRotation(Pose, Bone, (DeltaCompRot * CurrentCompRot).GetNormalized());
	}

	// Apply breathing before the reach and grip solves so a planted
	// hand or a carried cup can keep its authored target. Counter-rotate
	// the neck to leave the eyes level through a full inspiration.
	void ApplyBreath(FCompactPose& Pose, const SpaceRespiration::FPose& Breath)
	{
		static const FName Spine(TEXT("spine_03"));
		static const FName Neck(TEXT("neck_01"));
		static const FName Keys[] = {TEXT("clavicle_l"),TEXT("clavicle_r")};
		const double Rise = FMath::DegreesToRadians(double(Breath.ChestDeg));
		ApplyCompSpaceDeltaRotation(Pose,Spine,FQuat(FVector::ForwardVector,Rise));
		ApplyCompSpaceDeltaRotation(Pose,Neck,FQuat(FVector::ForwardVector,-.83*Rise));
		const FVector Lift(0.,.24*Breath.ShoulderCm,Breath.ShoulderCm);
		for (const auto& Name : Keys)
		{
			const auto Index = FindCompactBone(Pose,Name);
			if (!Index.IsValid()) { continue; }
			const auto Parent = Pose.GetParentBoneIndex(Index);
			if (Parent.IsValid())
			{
				Pose[Index].AddToTranslation(GetBoneCompTransform(Pose,Parent).InverseTransformVector(Lift));
			}
		}
	}

	/**
	 * Analytic 2-bone limb IK solver in Body Component Space (+X Left, +Y Forward, +Z Up).
	 * Cleanly drives thighs/calves or upperarms/lowerarms with zero hyperextension, zero NaN,
	 * and smooth alpha blending (completely independent of legacy SitAstride / StraightenSpine).
	 */
	void SolveTwoBoneLimbIK(
		FCompactPose& Pose,
		const FName RootBoneName,
		const FName MidBoneName,
		const FName EndBoneName,
		const FVector& TargetCompCm,
		const FVector& PoleDirComp,
		const float BlendAlpha)
	{
		const float Alpha = FMath::Clamp(BlendAlpha, 0.0f, 1.0f);
		if (Alpha <= 1.0e-4f)
		{
			return;
		}
		const FCompactPoseBoneIndex RootBone = FindCompactBone(Pose, RootBoneName);
		const FCompactPoseBoneIndex MidBone = FindCompactBone(Pose, MidBoneName);
		const FCompactPoseBoneIndex EndBone = FindCompactBone(Pose, EndBoneName);
		if (!RootBone.IsValid() || !MidBone.IsValid() || !EndBone.IsValid())
		{
			return;
		}

		const FQuat SavedRootLocal = Pose[RootBone].GetRotation();
		const FQuat SavedMidLocal = Pose[MidBone].GetRotation();

		const FTransform RootXf = GetBoneCompTransform(Pose, RootBone);
		const FTransform MidXf = GetBoneCompTransform(Pose, MidBone);
		const FTransform EndXf = GetBoneCompTransform(Pose, EndBone);

		const FVector RootPos = RootXf.GetLocation();
		const FVector MidPos = MidXf.GetLocation();
		const FVector EndPos = EndXf.GetLocation();

		const double L1 = FVector::Dist(RootPos, MidPos);
		const double L2 = FVector::Dist(MidPos, EndPos);
		if (L1 < 1.0 || L2 < 1.0)
		{
			return;
		}

		const FVector RawToTarget = TargetCompCm - RootPos;
		const double RawDist = RawToTarget.Size();
		if (RawDist < 1.0e-3)
		{
			return;
		}

		const double MinDist = FMath::Abs(L1 - L2) + 1.5;
		const double MaxDist = (L1 + L2) * 0.992;
		const double ClampedDist = FMath::Clamp(RawDist, MinDist, MaxDist);
		const FVector DirToTarget = RawToTarget / RawDist;

		FVector BendNormal = PoleDirComp - DirToTarget * FVector::DotProduct(PoleDirComp, DirToTarget);
		if (BendNormal.SizeSquared() < 1.0e-5)
		{
			BendNormal = FVector::CrossProduct(DirToTarget, FVector::UpVector);
			if (BendNormal.SizeSquared() < 1.0e-5)
			{
				BendNormal = FVector::ForwardVector;
			}
		}
		BendNormal.Normalize();

		const double CosRoot = FMath::Clamp(
			(L1 * L1 + ClampedDist * ClampedDist - L2 * L2) / (2.0 * L1 * ClampedDist),
			-0.9999,
			0.9999);
		const double SinRoot = FMath::Sqrt(FMath::Max(0.0, 1.0 - CosRoot * CosRoot));
		const FVector DesiredMidPos = RootPos + (DirToTarget * CosRoot + BendNormal * SinRoot) * L1;
		const FVector ClampedEndPos = RootPos + DirToTarget * ClampedDist;

		const FVector CurUpperDir = (MidPos - RootPos).GetSafeNormal();
		const FVector WantUpperDir = (DesiredMidPos - RootPos).GetSafeNormal();
		if (!CurUpperDir.IsNearlyZero() && !WantUpperDir.IsNearlyZero())
		{
			const FQuat UpperSwing = FQuat::FindBetweenNormals(CurUpperDir, WantUpperDir);
			SetBoneCompRotation(Pose, RootBone, (UpperSwing * RootXf.GetRotation()).GetNormalized());
		}

		const FTransform UpdatedMidXf = GetBoneCompTransform(Pose, MidBone);
		const FTransform UpdatedEndXf = GetBoneCompTransform(Pose, EndBone);
		const FVector CurLowerDir = (UpdatedEndXf.GetLocation() - UpdatedMidXf.GetLocation()).GetSafeNormal();
		const FVector WantLowerDir = (ClampedEndPos - UpdatedMidXf.GetLocation()).GetSafeNormal();
		if (!CurLowerDir.IsNearlyZero() && !WantLowerDir.IsNearlyZero())
		{
			const FQuat LowerSwing = FQuat::FindBetweenNormals(CurLowerDir, WantLowerDir);
			SetBoneCompRotation(Pose, MidBone, (LowerSwing * UpdatedMidXf.GetRotation()).GetNormalized());
		}

		if (Alpha < 0.999f)
		{
			Pose[RootBone].SetRotation(FQuat::Slerp(SavedRootLocal, Pose[RootBone].GetRotation(), Alpha).GetNormalized());
			Pose[MidBone].SetRotation(FQuat::Slerp(SavedMidLocal, Pose[MidBone].GetRotation(), Alpha).GetNormalized());
		}
	}

	bool IsSeatedSlotKind(const FName SlotKind)
	{
		return SlotKind == SpaceNpcSlotIds::SitDinerBooth()
			|| SlotKind == SpaceNpcSlotIds::SitBarStoolHigh()
			|| SlotKind == SpaceNpcSlotIds::SitPlazaBench()
			|| SlotKind == SpaceNpcSlotIds::SitTransitBench()
			|| SlotKind == SpaceNpcSlotIds::SitOfficeChair()
			|| SlotKind == SpaceNpcSlotIds::SitLoungeLow()
			|| SlotKind == SpaceNpcSlotIds::SitFloorCushion()
			|| SlotKind == SpaceNpcSlotIds::SitPilotHelm()
			|| SlotKind == SpaceNpcSlotIds::SitEngineeringChair()
			|| SlotKind == FName(TEXT("sit_turret_gunner"));
	}

	/**
	 * Resolves a validated hand IK target in Body Component Space, falling back to an ergonomic
	 * default if no world target is active or if the world target lies outside anatomical reach.
	 */
	FVector ResolveErgonomicHandTarget(
		const FCompactPose& Pose,
		const FName ShoulderBoneName,
		const bool bHasWorldTarget,
		const FVector& WorldTargetCompCm,
		const FVector& FallbackCompCm,
		const float HandAlpha)
	{
		if (!bHasWorldTarget || HandAlpha <= 0.1f)
		{
			return FallbackCompCm;
		}
		const FCompactPoseBoneIndex ShoulderBone = FindCompactBone(Pose, ShoulderBoneName);
		const FVector ShoulderPos = ShoulderBone.IsValid()
			? GetBoneCompTransform(Pose, ShoulderBone).GetLocation()
			: FVector(FallbackCompCm.X, 0.0, 140.0);
		const double ReachCm = FVector::Dist(ShoulderPos, WorldTargetCompCm);
		// Accept exact world target when anatomically reachable in front/beside the body.
		if (ReachCm >= 12.0 && ReachCm <= 92.0 && WorldTargetCompCm.Y >= -15.0)
		{
			return FMath::Lerp(FallbackCompCm, WorldTargetCompCm, FMath::Clamp(HandAlpha, 0.0f, 1.0f));
		}
		return FallbackCompCm;
	}

	#include "SpaceServicePose.inl"
	#include "SpaceCourierGrip.inl"
	#include "SpaceCheckoutPose.inl"
	#include "SpaceRampGreeting.inl"
	#include "SpaceRoundPose.inl"
	#include "SpaceBenchPose.inl"

	/**
	 * Phase B Procedural Smart-Object & MetaHuman Pose Layer (pre-GASP mocap fallback + IK hand contact).
	 * Runs strictly outside SitAstride() and StraightenSpine() so telemetry counters remain 0.
	 */
	void ApplySmartObjectAndMetaHumanPoseLayer(
		FCompactPose& Pose,
		const FSmartObjectPoseParams& Params,
		const bool bHasBaseClipPose)
	{
		if (!Params.bMetaHumanActive)
		{
			return;
		}

		static const FName BonePelvis(TEXT("pelvis"));
		static const FName BoneSpine01(TEXT("spine_01"));
		static const FName BoneSpine02(TEXT("spine_02"));
		static const FName BoneSpine03(TEXT("spine_03"));
		static const FName BoneClavL(TEXT("clavicle_l"));
		static const FName BoneClavR(TEXT("clavicle_r"));
		static const FName BoneUpperL(TEXT("upperarm_l"));
		static const FName BoneLowerL(TEXT("lowerarm_l"));
		static const FName BoneHandL(TEXT("hand_l"));
		static const FName BoneUpperR(TEXT("upperarm_r"));
		static const FName BoneLowerR(TEXT("lowerarm_r"));
		static const FName BoneHandR(TEXT("hand_r"));
		static const FName BoneThighL(TEXT("thigh_l"));
		static const FName BoneCalfL(TEXT("calf_l"));
		static const FName BoneFootL(TEXT("foot_l"));
		static const FName BoneThighR(TEXT("thigh_r"));
		static const FName BoneCalfR(TEXT("calf_r"));
		static const FName BoneFootR(TEXT("foot_r"));

		const auto ApplySpinePitch = [&](const double PitchRad)
		{
			const FQuat LeanQ = FQuat::FindBetweenNormals(
				FVector::UpVector,
				FVector(0.0, FMath::Sin(PitchRad), FMath::Cos(PitchRad)));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine01, FQuat::Slerp(FQuat::Identity, LeanQ, 0.45));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, LeanQ, 0.35));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, LeanQ, 0.20));
		};

		const auto RelaxShoulders = [&](const double DropDeg)
		{
			const double DropRad = FMath::DegreesToRadians(DropDeg);
			const FQuat DropL = FQuat::FindBetweenNormals(
				FVector(1.0, 0.0, 0.0),
				FVector(FMath::Cos(DropRad), 0.0, -FMath::Sin(DropRad)));
			const FQuat DropR = FQuat::FindBetweenNormals(
				FVector(-1.0, 0.0, 0.0),
				FVector(-FMath::Cos(DropRad), 0.0, -FMath::Sin(DropRad)));
			ApplyCompSpaceDeltaRotation(Pose, BoneClavL, DropL);
			ApplyCompSpaceDeltaRotation(Pose, BoneClavR, DropR);
		};

		const FVector ElbowPoleL(0.48, -0.36, -0.80);
		const FVector ElbowPoleR(-0.48, -0.36, -0.80);
		const FVector KneePoleL(0.10, 0.98, 0.14);
		const FVector KneePoleR(-0.10, 0.98, 0.14);

		// ---------------------------------------------------------------------
		// 1. Active Smart-Object Slot (Seated, Button Press, Workbench, Crate)
		//    (Cover Smart-Object slots route cleanly to Section 2B Tactical Cover!)
		// ---------------------------------------------------------------------
		const bool bCoverSmartSlot = Params.CombatEval.bIsLowCover || Params.CombatEval.bIsHighCover
			|| Params.ActiveSlotKind == FName(TEXT("combat_cover_low"))
			|| Params.ActiveSlotKind == FName(TEXT("combat_cover_high"));
		if (Params.bInSmartObject && !bCoverSmartSlot)
		{
			const FName Slot = Params.ActiveSlotKind;
			const bool bSeated = Params.bHasSeatHipTarget || IsSeatedSlotKind(Slot);

			if (bSeated)
			{
				const bool bTurretGunner = (Slot == FName(TEXT("sit_turret_gunner")));
				const bool bPilotOrEng = (Slot == SpaceNpcSlotIds::SitPilotHelm()
					|| Slot == SpaceNpcSlotIds::SitEngineeringChair()
					|| bTurretGunner);
				const bool bFloorCushion = (Slot == SpaceNpcSlotIds::SitFloorCushion());
				const bool bBarStool = (Slot == SpaceNpcSlotIds::SitBarStoolHigh());
				const bool bDinerOrDesk = (Slot == SpaceNpcSlotIds::SitDinerBooth() || Slot == SpaceNpcSlotIds::SitOfficeChair());
				const bool bActiveSeatedMocap = bHasBaseClipPose && Params.bHasSeatedMocapBase && !bFloorCushion;

				const FCompactPoseBoneIndex ThighIdxL = FindCompactBone(Pose, BoneThighL);
				const FCompactPoseBoneIndex ThighIdxR = FindCompactBone(Pose, BoneThighR);
				const FCompactPoseBoneIndex PelvisIdx = FindCompactBone(Pose, BonePelvis);
				const FCompactPoseBoneIndex FootIdxL = FindCompactBone(Pose, BoneFootL);
				const FCompactPoseBoneIndex FootIdxR = FindCompactBone(Pose, BoneFootR);

				FVector PelvisShift = FVector::ZeroVector;

				if (bActiveSeatedMocap)
				{
					// GASP's M_interaction_bench_idle_loop keeps root at the standing approach edge while
					// offsetting pelvis horizontally onto the bench. Recenter pelvis (X, Y) onto the
					// ref-pose capsule origin AND lock pelvis Z directly to exact TargetSeatedPelvisZCm
					// (seat_surface_z + 8.5 cm sit-bone thickness on canonical m_med_nrw) so hips rest
					// flush ON every chair, booth, bench, and barstool within +/- 1 cm!
					if (PelvisIdx.IsValid())
					{
						FTransform PelvisLocal = Pose[PelvisIdx];
						const FVector RefPelvisLoc = Pose.GetRefPose(PelvisIdx).GetLocation();
						FVector PelvisLoc = PelvisLocal.GetLocation();
						// Retain the lateral weight shift during walk-in. Lock
						// the hips only as the cushion takes the pilot's weight.
						PelvisLoc.X = FMath::Lerp(PelvisLoc.X, RefPelvisLoc.X, Params.PilotSitting);
						PelvisLoc.Y = FMath::Lerp(PelvisLoc.Y, RefPelvisLoc.Y, Params.PilotSitting);
						if (Params.bHasTargetSeatedPelvisZ && !Params.bShipErgonomicActive)
						{
							PelvisLoc.Z = FMath::Lerp(PelvisLoc.Z,static_cast<double>(Params.TargetSeatedPelvisZCm),Params.PilotSitting);
						}
						else
						{
							PelvisLoc.Z += static_cast<double>(Params.SeatPelvisOffsetZ);
						}
						if (Params.bPassengerMount)
						{
							// Retain the authored lateral sit and rise until
							// the guest's weight transfers onto the cushion.
							PelvisLoc = FMath::Lerp(PelvisLoc, Params.PassengerPelvis,
								FMath::SmoothStep(.49, .985, double(Params.PilotSitting)));
						}
						PelvisShift = PelvisLoc-PelvisLocal.GetLocation();
						PelvisLocal.SetLocation(PelvisLoc);
						Pose[PelvisIdx] = PelvisLocal;
					}

					// Counteract GASP's slouched park-bench recline on upright seats (diner booths,
					// office chairs, bar stools, ship helm/tactical seats, and planter benches) so backs
					// and shoulders never clip backward into backrests or planter walls!
					const double UprightPitchDeg = bPilotOrEng
						? 11.5
						: ((bDinerOrDesk || bBarStool) ? 10.5 : 5.5);
					ApplySpinePitch(FMath::DegreesToRadians(UprightPitchDeg * Params.PilotSitting));
				}
				else
				{
					// Procedural fallback when no seated GASP mocap clip is active (or bespoke cross-legged desert cushion).
					// Set pelvis directly to exact TargetSeatedPelvisZCm (zero double-drop drift!) or calibrated fallback.
					if (PelvisIdx.IsValid())
					{
						FTransform PelvisLocal = Pose[PelvisIdx];
						const FVector RefPelvisLoc = Pose.GetRefPose(PelvisIdx).GetLocation();
						FVector PelvisLoc = PelvisLocal.GetLocation();
						PelvisLoc.X = RefPelvisLoc.X;
						PelvisLoc.Y = RefPelvisLoc.Y;
						if (Params.bHasTargetSeatedPelvisZ && !Params.bShipErgonomicActive)
						{
							PelvisLoc.Z = static_cast<double>(Params.TargetSeatedPelvisZCm);
						}
						else
						{
							// MetaHuman standing pelvis rests near Z~93.5 cm above floor:
							// - Floor cushion (~18 cm top + 10 cm = 28 cm) -> drop 65.5 cm
							// - High barstool (~76 cm top + 8.5 cm = 84.5 cm) -> drop 9.0 cm
							// - Pilot/Eng seat (~56 cm) -> drop 34 cm; standard dining/bench (~56.5 cm) -> drop 37 cm
							const double PelvisDropCm = bFloorCushion ? 65.5 : (bBarStool ? 9.0 : (bPilotOrEng ? 34.0 : 37.0));
							PelvisLoc.Z = RefPelvisLoc.Z - PelvisDropCm + static_cast<double>(Params.SeatPelvisOffsetZ);
						}
						PelvisLocal.SetLocation(PelvisLoc);
						Pose[PelvisIdx] = PelvisLocal;
					}

					// Subtle natural torso posture & dropped shoulders.
					const double TorsoPitchDeg = bPilotOrEng ? -6.0 : (bDinerOrDesk ? 4.5 : (bFloorCushion ? 6.0 : -1.5));
					ApplySpinePitch(FMath::DegreesToRadians(TorsoPitchDeg));
					RelaxShoulders(4.5);
				}

				// Universal Exact Seated Leg & Foot-Plant 2-Bone IK (canonical m_med_nrw: foot_l/r ankle Z = 8.6 cm -> sole Z = 0.0 cm):
				// Runs on BOTH GASP seated mocap AND procedural seated poses whenever Ship Ergonomic IK is not active,
				// preventing floating feet on raised barstools, floor-sunk feet on low benches, and knee-table clipping!
				if (!Params.bShipErgonomicActive && !(bActiveSeatedMocap && Params.BenchFeet.Active))
				{
					FQuat RefFootFlatL = SeatFootReference(Pose,FootIdxL);
					FQuat RefFootFlatR = SeatFootReference(Pose,FootIdxR);
					const double LiveHipZ = ThighIdxL.IsValid()
						? GetBoneCompTransform(Pose, ThighIdxL).GetLocation().Z
						: (ThighIdxR.IsValid() ? GetBoneCompTransform(Pose, ThighIdxR).GetLocation().Z : 56.5);
					const bool bHighSeat = bBarStool || (Params.bHasTargetSeatedPelvisZ && Params.TargetSeatSurfaceZCm > 58.0f);

					constexpr double CanonicalAnkleFloorZCm = 8.6; // Exact m_med_nrw standing ankle Z -> sole flush at 0.0 cm
					FVector AnkleTargetL(14.0, 40.0, CanonicalAnkleFloorZCm);
					FVector AnkleTargetR(-14.0, 40.0, CanonicalAnkleFloorZCm);
					FVector LegPoleL = KneePoleL;
					FVector LegPoleR = KneePoleR;

					if (bFloorCushion)
					{
						// Authentic Mos Karran cross-legged tea seating: knees splayed outward, ankles tucked in front on rug/cushion.
						const double CrossAnkleZ = FMath::Max(10.0, LiveHipZ - 15.0);
						AnkleTargetL = FVector(-6.0, 27.0, CrossAnkleZ);
						AnkleTargetR = FVector(6.0, 31.0, CrossAnkleZ - 1.5);
						LegPoleL = FVector(0.82, 0.56, 0.08).GetSafeNormal();
						LegPoleR = FVector(-0.82, 0.56, 0.08).GetSafeNormal();
					}
					else if (bHighSeat)
					{
						// High cantina/noodle barstool: tuck heels cleanly onto footrest ring (~22..32 cm above floor,
						// 8 cm forward right under stool front rim so thighs slope down and knees clear the bar kick-panel!).
						const double FootrestAnkleZ = FMath::Clamp(LiveHipZ - 54.0, 22.0, 32.0);
						AnkleTargetL = FVector(13.0, 8.0, FootrestAnkleZ);
						AnkleTargetR = FVector(-13.0, 8.0, FootrestAnkleZ);
					}
					else if (bPilotOrEng)
					{
						// Cockpit / engineering / turret chair: boots forward on rudder pedals.
						AnkleTargetL = FVector(14.0, 48.0, FMath::Max(CanonicalAnkleFloorZCm, LiveHipZ - 42.0));
						AnkleTargetR = FVector(-14.0, 48.0, FMath::Max(CanonicalAnkleFloorZCm, LiveHipZ - 42.0));
					}
					else if (bDinerOrDesk)
					{
						// Diner booth / cafe chair / dining chair / desk: soles dead flat at Z=0.0 cm,
						// compact Y=34 cm stance so knees stay <= 57 cm (clearing 64..72 cm table undersides with ease!)
						// and boots never collide with center pedestals or opposite booth patrons.
						AnkleTargetL = FVector(13.5, 34.0, CanonicalAnkleFloorZCm);
						AnkleTargetR = FVector(-13.5, 34.0, CanonicalAnkleFloorZCm);
					}

					if (bActiveSeatedMocap && Params.BenchFootRest<1.f)
					{
						static const FName BallL(TEXT("ball_l")), BallR(TEXT("ball_r"));
						FitBenchLeg(Pose,BoneThighL,BoneCalfL,BoneFootL,BallL,PelvisShift,Params.BenchFootRest,
							AnkleTargetL,LegPoleL,RefFootFlatL);
						FitBenchLeg(Pose,BoneThighR,BoneCalfR,BoneFootR,BallR,PelvisShift,Params.BenchFootRest,
							AnkleTargetR,LegPoleR,RefFootFlatR);
					}
					SolveTwoBoneLimbIK(Pose, BoneThighL, BoneCalfL, BoneFootL, AnkleTargetL, LegPoleL, 1.0f);
					SolveTwoBoneLimbIK(Pose, BoneThighR, BoneCalfR, BoneFootR, AnkleTargetR, LegPoleR, 1.0f);

					if (FootIdxL.IsValid())
					{
						SetBoneCompRotation(Pose, FootIdxL, RefFootFlatL);
					}
					if (FootIdxR.IsValid())
					{
						SetBoneCompRotation(Pose, FootIdxR, RefFootFlatR);
					}
				}

				const double HipZ = ThighIdxL.IsValid()
					? GetBoneCompTransform(Pose, ThighIdxL).GetLocation().Z
					: (ThighIdxR.IsValid() ? GetBoneCompTransform(Pose, ThighIdxR).GetLocation().Z : 62.0);

				// When Ship Ergonomic IK is driving this seated station (PilotHotas, CopilotMfdOps,
				// TurretGunnerConsole), yield hand & rudder-pedal IK cleanly to ApplyShipErgonomicPoseLayer.
				if (Params.bShipErgonomicActive)
				{
					return;
				}

				if (bActiveSeatedMocap && !bPilotOrEng && !bDinerOrDesk && !bBarStool)
				{
					// Pure Epic GASP seated bench / lounge mocap: preserve authentic full-body animation
					// and only blend subtle Hand IK when an explicit world prop contact target is active.
					if (Params.HandIKAlpha > 0.5f && Params.bHasLeftHandLocal)
					{
						const FVector HandL = ResolveErgonomicHandTarget(
							Pose, BoneUpperL, true, Params.LeftHandLocalCm, FVector(19.0, 26.0, HipZ + 8.0), Params.HandIKAlpha);
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, HandL, ElbowPoleL, 0.65f);
					}
					if (Params.HandIKAlpha > 0.5f && Params.bHasRightHandLocal)
					{
						const FVector HandR = ResolveErgonomicHandTarget(
							Pose, BoneUpperR, true, Params.RightHandLocalCm, FVector(-19.0, 26.0, HipZ + 8.0), Params.HandIKAlpha);
						SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, HandR, ElbowPoleR, 0.65f);
					}
					return;
				}

				// Seated upper-body arm & hand contact IK (HOTAS stick/throttle, turret grips, diner mug/table, bench fallback).
				FVector DefaultHandL(19.0, 26.0, HipZ + 8.0);
				FVector DefaultHandR(-19.0, 26.0, HipZ + 8.0);
				if (bTurretGunner)
				{
					DefaultHandL = FVector(22.0, 38.0, HipZ + 22.0);  // twin-coupled left turret grip
					DefaultHandR = FVector(-22.0, 38.0, HipZ + 22.0); // twin-coupled right turret grip
				}
				else if (bPilotOrEng)
				{
					DefaultHandL = FVector(22.0, 33.0, HipZ + 12.0);  // left hand on throttle quadrant (clear of console lip)
					DefaultHandR = FVector(-20.0, 34.0, HipZ + 13.0); // right hand on HOTAS flight stick
				}
				else if (bDinerOrDesk || bBarStool)
				{
					DefaultHandL = FVector(16.0, 30.0, HipZ + 22.0);  // forearms cleanly above booth tabletop / bar top
					DefaultHandR = FVector(-16.0, 31.0, HipZ + 23.0); // gripping mug / bowl / datapad
				}
				else if (bFloorCushion)
				{
					DefaultHandL = FVector(22.0, 24.0, HipZ + 4.0);
					DefaultHandR = FVector(-15.0, 30.0, HipZ + 16.0); // spice tea cup
				}

				// Subtle live conversational hand gesture when speaking in a seated booth/bench/cushion cluster.
				if (Params.bIsSpeaking && !bPilotOrEng && !bActiveSeatedMocap)
				{
					const double Wave = FMath::Sin(static_cast<double>(Params.IdlePhaseSec) * 3.1);
					const double LiftCm = (Params.Gesture == ESpaceConversationGesture::PointArgumentAngry) ? 14.0 : 8.5;
					DefaultHandR.Z += LiftCm + 3.0 * Wave;
					DefaultHandR.Y += 6.0;
					DefaultHandL.Z += 4.5 - 2.0 * Wave;
				}

				// Seated hand IK surface clearance: SmartObject HandIKTargetWorldCm stores the exact tabletop/bar-top
				// surface plane, so lift wrist bones +6.0 cm above the surface (and clamp >= HipZ + 22 cm on dining/bar
				// tables) so forearms & palms rest naturally OVER the tabletop instead of clipping inside it!
				FVector SeatedHandLocalL = Params.LeftHandLocalCm;
				FVector SeatedHandLocalR = Params.RightHandLocalCm;
				if (bDinerOrDesk || bBarStool)
				{
					const double MinTableWristZ = HipZ + 23.0;
					if (Params.bHasLeftHandLocal)
					{
						SeatedHandLocalL.Z = FMath::Max(SeatedHandLocalL.Z + 6.0, MinTableWristZ);
					}
					if (Params.bHasRightHandLocal)
					{
						SeatedHandLocalR.Z = FMath::Max(SeatedHandLocalR.Z + 6.5, MinTableWristZ);
					}
				}
				else if (bFloorCushion)
				{
					if (Params.bHasLeftHandLocal)
					{
						SeatedHandLocalL.Z += 5.0;
					}
					if (Params.bHasRightHandLocal)
					{
						SeatedHandLocalR.Z += 6.0;
					}
				}

				const FVector HandTargetL = ResolveErgonomicHandTarget(
					Pose, BoneUpperL, Params.bHasLeftHandLocal, SeatedHandLocalL, DefaultHandL, Params.HandIKAlpha);
				const FVector HandTargetR = ResolveErgonomicHandTarget(
					Pose, BoneUpperR, Params.bHasRightHandLocal, SeatedHandLocalR, DefaultHandR, Params.HandIKAlpha);

				const float SeatedHandWeight = (bActiveSeatedMocap && !bPilotOrEng && !bDinerOrDesk && !bBarStool) ? 0.65f : 1.0f;
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, HandTargetL, ElbowPoleL, SeatedHandWeight);
				SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, HandTargetR, ElbowPoleR, SeatedHandWeight);
				return;
			}

			// Standing Smart-Object Interactions (Intercom Button, Workbench Repair, Console, Cargo Crate).
			RelaxShoulders(4.0);

			if (Slot == SpaceNpcSlotIds::StandButtonPress())
			{
				ApplySpinePitch(FMath::DegreesToRadians(4.0));
				const FVector DefaultButtonR(-14.0, 48.0, 134.0);
				const FVector RelaxedLeft(22.0, 6.0, 88.0);
				const FVector TargetR = ResolveErgonomicHandTarget(
					Pose, BoneUpperR, Params.bHasRightHandLocal, Params.RightHandLocalCm, DefaultButtonR, FMath::Max(Params.HandIKAlpha, 0.85f));
				SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, TargetR, FVector(-0.32, -0.20, -0.92).GetSafeNormal(), 1.0f);
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, RelaxedLeft, ElbowPoleL, 1.0f);
				return;
			}

			if (Slot == SpaceNpcSlotIds::StandWorkbenchRepair()
				|| Slot == SpaceNpcSlotIds::StandConsoleOperate()
				|| Slot == SpaceNpcSlotIds::StandKioskBrowse()
				|| Slot == SpaceNpcSlotIds::StandVendorCounter())
			{
				if (Params.Checkout.Active && Params.Checkout.Natural)
				{
					// Leave the arms clear for the contact solve after look-at.
					ApplySpinePitch(FMath::DegreesToRadians(4.13 + 1.19*Params.Checkout.Read
						+ 2.92*Params.Checkout.Arrival));
					return;
				}
				if (Params.Table.Active)
				{
					// Reserve the wrists for the final contact solve, after
					// the look-at and dialogue layers have rotated the chest.
					ApplySpinePitch(FMath::DegreesToRadians(1.33 + 3.45*Params.Table.Scrub
						+ 10.52*Params.Table.Reach - 2.86*Params.Table.Attention));
					return;
				}
				ApplySpinePitch(FMath::DegreesToRadians(5.0));
				const double WorkOsc = FMath::Sin(static_cast<double>(Params.IdlePhaseSec) * 3.8);
				const bool bIsCounter = (Slot == SpaceNpcSlotIds::StandVendorCounter());
				const FVector DefaultWorkL(17.0, 38.0, bIsCounter ? 114.0 : 106.0);
				const FVector DefaultWorkR(-17.0, 40.0 + 3.0 * WorkOsc, (bIsCounter ? 116.0 : 108.0) + 2.0 * WorkOsc);
				// Lift wrist targets +8.0 cm above counter/workbench surface plane so forearms operate cleanly ABOVE it.
				FVector WorkLocalL = Params.LeftHandLocalCm;
				FVector WorkLocalR = Params.RightHandLocalCm;
				const double MinWorkWristZ = bIsCounter ? 104.0 : 100.0;
				if (Params.bHasLeftHandLocal)
				{
					WorkLocalL.Z = FMath::Max(WorkLocalL.Z + 8.0, MinWorkWristZ);
				}
				if (Params.bHasRightHandLocal)
				{
					WorkLocalR.Z = FMath::Max(WorkLocalR.Z + 9.0 + 2.0 * WorkOsc, MinWorkWristZ + 1.0);
				}
				const FVector TargetL = ResolveErgonomicHandTarget(
					Pose, BoneUpperL, Params.bHasLeftHandLocal, WorkLocalL, DefaultWorkL, Params.HandIKAlpha);
				const FVector TargetR = ResolveErgonomicHandTarget(
					Pose, BoneUpperR, Params.bHasRightHandLocal, WorkLocalR, DefaultWorkR, Params.HandIKAlpha);
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, 1.0f);
				SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, TargetR, ElbowPoleR, 1.0f);
				return;
			}

			if (Slot == SpaceNpcSlotIds::StandCratePickupDrop())
			{
				ApplySpinePitch(FMath::DegreesToRadians(5.0));
				const FVector DefaultCrateL(20.0, 34.0, 106.0);
				const FVector DefaultCrateR(-20.0, 34.0, 106.0);
				const FVector TargetL = ResolveErgonomicHandTarget(
					Pose, BoneUpperL, Params.bHasLeftHandLocal, Params.LeftHandLocalCm, DefaultCrateL, Params.HandIKAlpha);
				const FVector TargetR = ResolveErgonomicHandTarget(
					Pose, BoneUpperR, Params.bHasRightHandLocal, Params.RightHandLocalCm, DefaultCrateR, Params.HandIKAlpha);
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, 1.0f);
				SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, TargetR, ElbowPoleR, 1.0f);
				return;
			}

			// Other standing Smart-Object slots (e.g. StandElevatorRide): relaxed natural arms-down stance.
			SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, FVector(22.0, 6.0, 88.0), ElbowPoleL, 1.0f);
			SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, FVector(-22.0, 6.0, 88.0), ElbowPoleR, 1.0f);
			return;
		}

		// ---------------------------------------------------------------------
		// 2. Active Mobile Carry Overlays (Two-Hand Crate Carry / Hold Drink)
		// ---------------------------------------------------------------------
		if (Params.Overlay == ESpaceLocomotionOverlay::CarryCargoCrateTwoHand)
		{
			if (Params.FieldKit.Active) { return; } // The moving case is fitted after foot locking.
			RelaxShoulders(3.5);
			ApplySpinePitch(FMath::DegreesToRadians(-2.5)); // slight counterweight lean carrying heavy cargo
			if (Params.bCarryFromChest) { return; } // Evaluate both grips after the torso turn.
			const FVector CrateRefCompCm(0.0, 6.0, 98.0);
			const FVector DefaultCrateL = CharLocalMetersToBodyCompCm(Params.CombatEval.LeftHandOffsetLocalM, CrateRefCompCm);
			const FVector DefaultCrateR = CharLocalMetersToBodyCompCm(Params.CombatEval.RightHandOffsetLocalM, CrateRefCompCm);
			const bool bUseCalibratedLeft = Params.bHasLeftHandIKTarget && Params.LeftHandIKAlpha > 0.05f;
			const FVector RawLeftTarget = bUseCalibratedLeft ? Params.LeftHandIKTargetCompCm : Params.LeftHandLocalCm;
			const float RawLeftAlpha = bUseCalibratedLeft
				? Params.LeftHandIKAlpha
				: FMath::Max(Params.HandIKAlpha, Params.CombatEval.LeftHandIKWeight);
			const FVector TargetCrateL = ResolveErgonomicHandTarget(
				Pose, BoneUpperL, bUseCalibratedLeft || Params.bHasLeftHandLocal, RawLeftTarget, DefaultCrateL, RawLeftAlpha);
			const FVector TargetCrateR = ResolveErgonomicHandTarget(
				Pose, BoneUpperR, Params.bHasRightHandLocal, Params.RightHandLocalCm, DefaultCrateR, FMath::Max(Params.HandIKAlpha, Params.CombatEval.RightHandIKWeight));
			SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetCrateL, ElbowPoleL, bUseCalibratedLeft ? Params.LeftHandIKAlpha : Params.CombatEval.LeftHandIKWeight);
			SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, TargetCrateR, ElbowPoleR, Params.CombatEval.RightHandIKWeight);
			if (bUseCalibratedLeft && Params.bHasLeftHandIKRot)
			{
				const FCompactPoseBoneIndex HandLIdx = FindCompactBone(Pose, BoneHandL);
				if (HandLIdx.IsValid())
				{
					const FQuat CurHandL = GetBoneCompTransform(Pose, HandLIdx).GetRotation();
					SetBoneCompRotation(Pose, HandLIdx, FQuat::Slerp(CurHandL, Params.LeftHandIKRotComp, FMath::Clamp(Params.LeftHandIKAlpha, 0.0f, 1.0f)).GetNormalized());
				}
			}
		}
		else if (Params.Overlay == ESpaceLocomotionOverlay::HoldDrinkGlass)
		{
			SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, FVector(-15.0, 27.0, 118.0), ElbowPoleR, 1.0f);
		}
		// ---------------------------------------------------------------------
		// 2B. Phase B VS2 Combat, Tactical Cover, Weapon & CQC Procedural Layer
		// ---------------------------------------------------------------------
		else if (Params.CombatEval.bCombatOrCarryActive)
		{
			const FSpaceCombatOverlayEval& CE = Params.CombatEval;

			// A. Tactical Low / High Cover Posture (Crouch Pelvis Drop + PopUp/Side-Lean + Cover Brace IK)
			if (CE.bIsLowCover || CE.bIsHighCover)
			{
				const bool bActiveCrouchMocap = bHasBaseClipPose && Params.bHasCrouchMocapBase && CE.bIsLowCover;
				const bool bActiveArmedMocap = bHasBaseClipPose && Params.bHasArmedMocapBase;
				const double PopUpLiftCm = (CE.bIsLowCover && Params.CoverPeekMode == 1)
					? static_cast<double>(Params.CoverPeekOffsetLocalCm.Z)
					: 0.0;
				const double RawCoverDropCm = Params.bDivisionCoverActive
					? (static_cast<double>(Params.CoverPelvisDropCm) * static_cast<double>(FMath::Clamp(Params.DivisionCoverCrouchAlpha, 0.0f, 1.0f)))
					: static_cast<double>(Params.CoverPelvisDropCm);
				const double EffectiveDropCm = bActiveCrouchMocap
					? 0.0
					: FMath::Max(0.0, RawCoverDropCm - PopUpLiftCm);
				const double LeanLateralBodyXCm = -static_cast<double>(Params.CoverPeekOffsetLocalCm.Y); // +Y Right -> -X BodyComp
				const double LeanFwdBodyYCm = static_cast<double>(Params.CoverPeekOffsetLocalCm.X);

				const FCompactPoseBoneIndex PelvisIdx = FindCompactBone(Pose, BonePelvis);
				if (PelvisIdx.IsValid() && (EffectiveDropCm > 0.5 || FMath::Abs(LeanLateralBodyXCm) > 0.5))
				{
					FTransform PelvisLocal = Pose[PelvisIdx];
					FVector PelvisLoc = PelvisLocal.GetLocation();
					PelvisLoc.Z -= EffectiveDropCm;
					PelvisLoc.X += LeanLateralBodyXCm * 0.35;
					PelvisLoc.Y += LeanFwdBodyYCm * 0.35;
					PelvisLocal.SetLocation(PelvisLoc);
					Pose[PelvisIdx] = PelvisLocal;
				}

				if (EffectiveDropCm > 2.0)
				{
					// Procedural low-cover crouch leg flexion only when no crouch mocap clip is active.
					const FCompactPoseBoneIndex FootIdxL = FindCompactBone(Pose, BoneFootL);
					const FCompactPoseBoneIndex FootIdxR = FindCompactBone(Pose, BoneFootR);
					const FQuat FootStandL = FootIdxL.IsValid() ? GetBoneCompTransform(Pose, FootIdxL).GetRotation() : FQuat::Identity;
					const FQuat FootStandR = FootIdxR.IsValid() ? GetBoneCompTransform(Pose, FootIdxR).GetRotation() : FQuat::Identity;
					SolveTwoBoneLimbIK(Pose, BoneThighL, BoneCalfL, BoneFootL, FVector(15.0, 12.0, 9.0), KneePoleL, 1.0f);
					SolveTwoBoneLimbIK(Pose, BoneThighR, BoneCalfR, BoneFootR, FVector(-15.0, -14.0, 9.0), KneePoleR, 1.0f);
					if (FootIdxL.IsValid()) { SetBoneCompRotation(Pose, FootIdxL, FootStandL); }
					if (FootIdxR.IsValid()) { SetBoneCompRotation(Pose, FootIdxR, FootStandR); }
				}

				if (!bActiveCrouchMocap)
				{
					const double CoverSpinePitchDeg = CE.bIsLowCover ? (12.0 * (1.0 - static_cast<double>(Params.CoverPeekBlendAlpha)) + 4.0) : 5.0;
					ApplySpinePitch(FMath::DegreesToRadians(CoverSpinePitchDeg));
				}
				if (FMath::Abs(LeanLateralBodyXCm) > 1.0)
				{
					const double LeanRollRad = FMath::DegreesToRadians(FMath::Clamp(LeanLateralBodyXCm * 0.45, -22.0, 22.0));
					const FQuat SideLeanQ = FQuat(FVector(0.0, 1.0, 0.0), LeanRollRad);
					ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, SideLeanQ, 0.55));
					ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, SideLeanQ, 0.45));
				}

				// Division Tactical Cover: back-flush-to-wall shoulder orientation & automatic corner shoulder flip.
				if (Params.bDivisionCoverActive && Params.bDivisionBackFlushToWall)
				{
					const float FlushAlpha = FMath::Clamp(
						1.0f - FMath::Max(Params.DivisionCoverPeekAlpha, Params.DivisionCoverBlindFireAlpha),
						0.0f,
						1.0f);
					if (FlushAlpha > 0.05f)
					{
						const double ShoulderSign = (Params.DivisionCoverFacingShoulder == ESpaceCoverFacing::LeftShoulder) ? -1.0 : 1.0;
						const double FlushYawRad = FMath::DegreesToRadians(ShoulderSign * 22.0 * static_cast<double>(FlushAlpha));
						const FQuat FlushYawQ(FVector::UpVector, FlushYawRad);
						ApplyCompSpaceDeltaRotation(Pose, BoneSpine01, FQuat::Slerp(FQuat::Identity, FlushYawQ, 0.40));
						ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, FlushYawQ, 0.35));
						ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, FlushYawQ, 0.25));
					}
				}

				const double TorsoHeightCm = (bActiveCrouchMocap ? 106.0 : (132.0 - EffectiveDropCm));
				const bool bBlindFiring = Params.bDivisionCoverActive && (Params.DivisionCoverBlindFireAlpha > 0.05f);
				const bool bPeeking = !bBlindFiring && (Params.CoverPeekMode != 0) && (Params.CoverPeekBlendAlpha > 0.25f);
				const float CoverLeftIKAllow = FMath::Clamp(1.0f - Params.UpperBodySuppressWeaponIKAlpha, 0.0f, 1.0f);
				const double AimYawRad = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimYawDeg));
				const double AimPitchRadLocal = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimPitchDeg + Params.RecoilPitchDeg));
				const double KickCm = static_cast<double>(Params.RecoilKickbackCm);

				if (bBlindFiring)
				{
					// Division Blind-Fire: head/torso remain tucked behind cover while arms elevate muzzle clear of cover lip/corner.
					const float BlindAlpha = FMath::Clamp(Params.DivisionCoverBlindFireAlpha, 0.0f, 1.0f);
					const double BlindShoulderSign = (Params.DivisionCoverFacingShoulder == ESpaceCoverFacing::LeftShoulder) ? 1.0 : -1.0;
					const FVector BlindGripR = CE.bIsLowCover
						? FVector(-12.0, 28.0 - KickCm, TorsoHeightCm + 24.0)
						: FVector(BlindShoulderSign * 30.0, 32.0 - KickCm, TorsoHeightCm + 6.0);
					const FVector BlindSupportL = BlindGripR + FVector(CE.bIsWeaponPistol ? 3.0 : 2.0, CE.bIsWeaponPistol ? -3.0 : 24.0, -2.0);
					SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, BlindGripR, ElbowPoleR, CE.RightHandIKWeight * BlindAlpha);
					if (CoverLeftIKAllow > 0.05f)
					{
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, BlindSupportL, ElbowPoleL, CE.LeftHandIKWeight * BlindAlpha * CoverLeftIKAllow);
					}
				}
				else if (bPeeking)
				{
					if (bActiveArmedMocap)
					{
						// Real Lyra weapon mocap active: apply subtle AimOffset spine twist & recoil pitch cleanly.
						const FQuat PeekAimQ = FQuat(FVector::UpVector, AimYawRad * 0.45)
							* FQuat(FVector::ForwardVector, AimPitchRadLocal * 0.35);
						ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, PeekAimQ, 0.5));
						ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, PeekAimQ, 0.5));
					}
					else
					{
						const FVector AimDirComp(-FMath::Sin(AimYawRad) * FMath::Cos(AimPitchRadLocal), FMath::Cos(AimYawRad) * FMath::Cos(AimPitchRadLocal), FMath::Sin(AimPitchRadLocal));
						const FVector GripR = FVector(-14.0 + LeanLateralBodyXCm * 0.65, 22.0 + LeanFwdBodyYCm * 0.5, TorsoHeightCm + 4.0) - AimDirComp * KickCm;
						const FVector SupportL = GripR + AimDirComp * (CE.bIsWeaponPistol ? 5.0 : 29.0) + FVector(CE.bIsWeaponPistol ? 2.0 : 3.0, 0.0, -1.5);
						SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, GripR, ElbowPoleR, CE.RightHandIKWeight);
						if (CoverLeftIKAllow > 0.05f)
						{
							SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, SupportL, ElbowPoleL, CE.LeftHandIKWeight * CoverLeftIKAllow);
						}
					}
				}
				else if (Params.EffectiveStance != ESpaceStance::Unarmed
					&& (!bActiveArmedMocap || Params.bHasLeftHandLocal) && CoverLeftIKAllow > 0.05f)
				{
					// Hidden in cover: weapon tucked compactly across chest + support hand on CoverLipBrace_L / CoverWallBrace_L
					// (automatically yields completely during crouched cover reload/equip/holster so off-hand mag-swaps never clip).
					const FVector DefaultBraceL = CE.bIsLowCover
						? FVector(16.0, 36.0, TorsoHeightCm - 10.0)   // CoverLipBrace_L on low cover ledge
						: FVector(22.0, 34.0, TorsoHeightCm + 6.0);   // CoverWallBrace_L on vertical bulkhead
					const FVector TargetBraceL = ResolveErgonomicHandTarget(
						Pose, BoneUpperL, Params.bHasLeftHandLocal, Params.LeftHandLocalCm, DefaultBraceL, Params.HandIKAlpha);
					if (!bActiveArmedMocap)
					{
						const FVector TuckR(-13.0, 22.0, TorsoHeightCm - 4.0);
						SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, TuckR, ElbowPoleR, CE.RightHandIKWeight);
					}
					SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetBraceL, ElbowPoleL, (bActiveArmedMocap ? 0.70f : CE.LeftHandIKWeight) * CoverLeftIKAllow);
				}
			}
			// B. Hand-to-Hand CQC Guard & Dynamic Melee Strike Pulse (Jab_L / Cross_R)
			else if (CE.bIsHandToHandGuard)
			{
				const bool bActiveMeleeMocap = bHasBaseClipPose && Params.bHasMeleeMocapBase;
				if (!bActiveMeleeMocap)
				{
					ApplySpinePitch(FMath::DegreesToRadians(8.0));
					const FQuat BladeYaw = FQuat(FVector::UpVector, FMath::DegreesToRadians(-14.0));
					ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, BladeYaw, 0.65));

					const FVector ChestOriginCm(0.0, 4.0, 126.0);
					FVector GuardL = CharLocalMetersToBodyCompCm(CE.LeftHandOffsetLocalM, ChestOriginCm);
					FVector GuardR = CharLocalMetersToBodyCompCm(CE.RightHandOffsetLocalM, ChestOriginCm);

					if (Params.MeleeStrikeAlpha > 1.0e-3f)
					{
						const double PunchExtendCm = 34.0 * FMath::Sin(static_cast<double>(Params.MeleeStrikeAlpha) * UE_PI);
						const bool bLeftJab = ((Params.MeleeActionCount & 1) != 0);
						if (bLeftJab)
						{
							GuardL.Y += PunchExtendCm;
							GuardL.X -= 6.0 * (PunchExtendCm / 34.0);
						}
						else
						{
							GuardR.Y += PunchExtendCm * 1.12;
							GuardR.X += 8.0 * (PunchExtendCm / 34.0);
						}
					}

					SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, GuardL, FVector(0.55, -0.35, -0.75).GetSafeNormal(), 1.0f);
					SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, GuardR, FVector(-0.55, -0.35, -0.75).GetSafeNormal(), 1.0f);
				}
			}
			// C. Armed Rifle / Pistol Patrol (Low-Ready) & Aimed (8-Way ADS + Recoil)
			else
			{
				const bool bIsAds = (Params.Overlay == ESpaceLocomotionOverlay::ArmedAimRifle);
				const bool bActiveArmedMocap = bHasBaseClipPose && Params.bHasArmedMocapBase;
				const float WeaponLeftIKAllow = FMath::Clamp(1.0f - Params.UpperBodySuppressWeaponIKAlpha, 0.0f, 1.0f);
				const double AimYawRad = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimYawDeg));
				const double AimPitchRadLocal = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimPitchDeg + Params.RecoilPitchDeg));
				const double KickCm = static_cast<double>(Params.RecoilKickbackCm);

				if (bIsAds)
				{
					ApplySpinePitch(FMath::DegreesToRadians((bActiveArmedMocap ? 0.0 : 5.0) - static_cast<double>(Params.RecoilPitchDeg) * 0.45));
					const FQuat UpperAimQ = FQuat(FVector::UpVector, AimYawRad * 0.45)
						* FQuat(FVector::ForwardVector, AimPitchRadLocal * 0.35);
					ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, UpperAimQ, static_cast<double>(CE.Spine02BlendWeight) * 0.5));
					ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, UpperAimQ, static_cast<double>(CE.Spine02BlendWeight) * 0.5));

					if (bActiveArmedMocap)
					{
						// Real Lyra Rifle/Pistol ADS mocap active: preserve natural arm posture and only apply
						// explicit world-space left-hand weapon foregrip target when supplied.
						if (Params.bHasLeftHandLocal && Params.HandIKAlpha > 0.25f && WeaponLeftIKAllow > 0.05f)
						{
							const FVector TargetL = ResolveErgonomicHandTarget(
								Pose, BoneUpperL, true, Params.LeftHandLocalCm, Params.LeftHandLocalCm, Params.HandIKAlpha);
							SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, CE.LeftHandIKWeight * Params.HandIKAlpha * WeaponLeftIKAllow);
						}
					}
					else
					{
						const FVector AimDirComp(
							-FMath::Sin(AimYawRad) * FMath::Cos(AimPitchRadLocal),
							FMath::Cos(AimYawRad) * FMath::Cos(AimPitchRadLocal),
							FMath::Sin(AimPitchRadLocal));

						if (CE.bIsWeaponPistol)
						{
							// Pistol ADS: two-hand Weaver/Isosceles support grip (`PistolSupport_L`, 0.95 weight).
							const FVector PistolGripR = FVector(-4.0, 20.0, 138.0) + AimDirComp * (26.0 - KickCm);
							const FVector PistolSupportL = PistolGripR + FVector(2.0, -3.5, -1.0);
							const FVector TargetL = ResolveErgonomicHandTarget(
								Pose, BoneUpperL, Params.bHasLeftHandLocal, Params.LeftHandLocalCm, PistolSupportL, FMath::Max(Params.HandIKAlpha, CE.LeftHandIKWeight));
							SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, PistolGripR, ElbowPoleR, CE.RightHandIKWeight);
							SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, CE.LeftHandIKWeight * WeaponLeftIKAllow);
						}
						else
						{
							// Rifle ADS: shoulder-wedged WeaponGrip_R + extended WeaponForegrip_L ([0.31, -0.01, -0.015] m).
							const FVector RifleGripR = FVector(-14.0, 18.0, 136.0) + AimDirComp * (8.0 - KickCm);
							const FVector RifleForegripL = RifleGripR + AimDirComp * 31.0 + FVector(1.0, 0.0, -1.5);
							const FVector TargetL = ResolveErgonomicHandTarget(
								Pose, BoneUpperL, Params.bHasLeftHandLocal, Params.LeftHandLocalCm, RifleForegripL, FMath::Max(Params.HandIKAlpha, CE.LeftHandIKWeight));
							SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, RifleGripR, ElbowPoleR, CE.RightHandIKWeight);
							SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, FVector(0.35, -0.45, -0.82).GetSafeNormal(), CE.LeftHandIKWeight * WeaponLeftIKAllow);
						}
					}
				}
				else if (!bActiveArmedMocap)
				{
					// Procedural pre-mocap Low-Ready Patrol: muzzle disciplined -28 deg pitch / +22 deg yaw.
					ApplySpinePitch(FMath::DegreesToRadians(3.5));
					if (CE.bIsWeaponPistol)
					{
						// Pistol Low-Ready Patrol: single-hand right low-ready, relaxed left arm.
						const FVector PistolPatrolR(-14.0, 26.0, 108.0);
						const FVector RelaxedSideL(22.0, 8.0, 90.0);
						SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, PistolPatrolR, ElbowPoleR, CE.RightHandIKWeight);
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, RelaxedSideL, ElbowPoleL, 0.85f * WeaponLeftIKAllow);
					}
					else
					{
						// Rifle Low-Ready Patrol: WeaponGrip_R (0.95) + WeaponForegrip_L (1.0, [0.28, 0, -0.02] m) across chest.
						const double MuzzlePitchRad = FMath::DegreesToRadians(static_cast<double>(CE.MuzzlePitchDeg));
						const double MuzzleYawRad = FMath::DegreesToRadians(static_cast<double>(CE.MuzzleYawDeg));
						const FVector LowDirComp(
							FMath::Sin(MuzzleYawRad) * FMath::Cos(MuzzlePitchRad),
							FMath::Cos(MuzzleYawRad) * FMath::Cos(MuzzlePitchRad),
							FMath::Sin(MuzzlePitchRad));
						const FVector RiflePatrolR(-15.0, 20.0, 118.0);
						const FVector RiflePatrolL = RiflePatrolR + LowDirComp * 28.0 + FVector(0.0, 0.0, -2.0);
						const FVector TargetL = ResolveErgonomicHandTarget(
							Pose, BoneUpperL, Params.bHasLeftHandLocal, Params.LeftHandLocalCm, RiflePatrolL, FMath::Max(Params.HandIKAlpha, CE.LeftHandIKWeight));
						SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, RiflePatrolR, ElbowPoleR, CE.RightHandIKWeight);
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, CE.LeftHandIKWeight * WeaponLeftIKAllow);
					}
				}
				else if (bActiveArmedMocap && !CE.bIsWeaponPistol)
				{
					// Real Lyra Rifle Low-Ready Patrol: Lyra's MM_Rifle_Walk_Fwd / Idle_Hipfire holds the rifle
					// horizontally ready to fire. Apply an anatomical Low-Ready Rifle Lowering Pose (tilting
					// muzzle ~30 deg downward and ~10 deg inward across torso) when patrolling without aiming,
					// firing, or reloading so ArmedPatrolRifleLow visibly lowers the weapon into relaxed carry!
					const float RecoilFade = 1.0f - FMath::Clamp(Params.RecoilKickbackCm / 0.5f, 0.0f, 1.0f);
					const float LowReadyAlpha = (Params.EffectiveStance == ESpaceStance::Rifle
						&& Params.Overlay == ESpaceLocomotionOverlay::ArmedPatrolRifleLow)
						? (WeaponLeftIKAllow * RecoilFade)
						: 0.0f;
					if (LowReadyAlpha > 0.05f)
					{
						const double DownRad = FMath::DegreesToRadians(30.0 * static_cast<double>(LowReadyAlpha));
						const double InwardRad = FMath::DegreesToRadians(10.0 * static_cast<double>(LowReadyAlpha));
						const FVector LowReadyDir(
							FMath::Sin(InwardRad) * FMath::Cos(DownRad),
							FMath::Cos(InwardRad) * FMath::Cos(DownRad),
							-FMath::Sin(DownRad));
						const FQuat LowReadyTiltQ = FQuat::FindBetweenNormals(
							FVector(0.0, 1.0, 0.0),
							LowReadyDir.GetSafeNormal());
						// Cumulative parent->child weights sum to 1.00 on hand_r so SM_rifle tilts cleanly 30 deg down.
						ApplyCompSpaceDeltaRotation(Pose, BoneClavR, FQuat::Slerp(FQuat::Identity, LowReadyTiltQ, 0.20));
						ApplyCompSpaceDeltaRotation(Pose, BoneUpperR, FQuat::Slerp(FQuat::Identity, LowReadyTiltQ, 0.55));
						ApplyCompSpaceDeltaRotation(Pose, BoneLowerR, FQuat::Slerp(FQuat::Identity, LowReadyTiltQ, 0.15));
						ApplyCompSpaceDeltaRotation(Pose, BoneHandR, FQuat::Slerp(FQuat::Identity, LowReadyTiltQ, 0.10));
					}

					if (Params.bHasLeftHandLocal && Params.HandIKAlpha > 0.25f && WeaponLeftIKAllow > 0.05f)
					{
						// Real Lyra Rifle Low-Ready / Hipfire mocap active + explicit world foregrip lock.
						const FVector TargetL = ResolveErgonomicHandTarget(
							Pose, BoneUpperL, true, Params.LeftHandLocalCm, Params.LeftHandLocalCm, Params.HandIKAlpha);
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, ElbowPoleL, CE.LeftHandIKWeight * Params.HandIKAlpha * WeaponLeftIKAllow);
					}
				}
			}

			// D. Calibrated Two-Bone Left-Hand Weapon Foregrip / Support Lock (runs for ALL armed rifles,
			//    procedural pistol fallback, and cover peek stances so hand_l NEVER drifts off-weapon!
			//    For real retargeted Lyra MH_MM_Pistol_* clips, native two-handed Weaver support hand pose
			//    already wraps the right hand/grip cleanly without IK wrist twisting. Automatically yields
			//    during Reload/Equip upper-body animations and smoothly glides back onto foregrip at t=0.80..0.98.)
			const float ForegripAllow = FMath::Clamp(1.0f - Params.UpperBodySuppressWeaponIKAlpha, 0.0f, 1.0f);
			const bool bSkipPistolMocapLeftIK = CE.bIsWeaponPistol && bHasBaseClipPose && Params.bHasArmedMocapBase;
			if (CE.bUseTwoHandGrip && !CE.bIsCrateCarry && !CE.bIsHandToHandGuard && !bSkipPistolMocapLeftIK && ForegripAllow > 0.05f)
			{
				const FVector WeaponElbowPoleL = FVector(0.32, -0.45, -0.84).GetSafeNormal();
				const float EffectiveLeftAlpha = Params.LeftHandIKAlpha * ForegripAllow;
				const bool bHasCalibratedTarget = Params.bHasLeftHandIKTarget && EffectiveLeftAlpha > 0.05f;
				if (bHasCalibratedTarget)
				{
					const FVector TargetL = ResolveErgonomicHandTarget(
						Pose, BoneUpperL, true, Params.LeftHandIKTargetCompCm, Params.LeftHandIKTargetCompCm, EffectiveLeftAlpha);
					SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, TargetL, WeaponElbowPoleL, EffectiveLeftAlpha);
					if (Params.bHasLeftHandIKRot)
					{
						const FCompactPoseBoneIndex HandLIdx = FindCompactBone(Pose, BoneHandL);
						if (HandLIdx.IsValid())
						{
							const FQuat CurHandL = GetBoneCompTransform(Pose, HandLIdx).GetRotation();
							SetBoneCompRotation(Pose, HandLIdx, FQuat::Slerp(CurHandL, Params.LeftHandIKRotComp, FMath::Clamp(EffectiveLeftAlpha, 0.0f, 1.0f)).GetNormalized());
						}
					}
				}
				else if (CE.LeftHandIKWeight * ForegripAllow > 0.25f)
				{
					// Deterministic hand_r-anchored safety net: lock hand_l onto the rifle foregrip (or pistol
					// Weaver support grip) derived directly from the live animated hand_r bone position!
					const FCompactPoseBoneIndex HandRIdx = FindCompactBone(Pose, BoneHandR);
					if (HandRIdx.IsValid())
					{
						const float NetWeight = CE.LeftHandIKWeight * ForegripAllow;
						const FVector HandRPos = GetBoneCompTransform(Pose, HandRIdx).GetLocation();
						const double AimYawRad = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimYawDeg));
						const double AimPitchRadLocal = FMath::DegreesToRadians(static_cast<double>(CE.ClampedAimPitchDeg));
						const FVector AimDirComp(
							-FMath::Sin(AimYawRad) * FMath::Cos(AimPitchRadLocal),
							FMath::Cos(AimYawRad) * FMath::Cos(AimPitchRadLocal),
							FMath::Sin(AimPitchRadLocal));
						const FVector SafeTargetL = CE.bIsWeaponPistol
							? (HandRPos + FVector(3.5, -2.0, -1.5))
							: (HandRPos + AimDirComp * 26.0 + FVector(2.0, 0.0, -1.5));
						const FVector ClampedTargetL = ResolveErgonomicHandTarget(
							Pose, BoneUpperL, true, SafeTargetL, SafeTargetL, NetWeight);
						SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, ClampedTargetL, WeaponElbowPoleL, NetWeight);
					}
				}
			}
		}

		// ---------------------------------------------------------------------
		// 3. Pre-GASP Fallback When Base Clips Are Not Compatible With MetaHuman
		//    (Prevents static reference A-pose during plaza stroll / catwalk walk!)
		//    NOTE: Universal Planet-Up Foot-Lock IK + Pelvis Drop now runs OUTSIDE
		//    this block via ApplyUniversalFootLockIK() on EVERY grounded MetaHuman.
		// ---------------------------------------------------------------------
		if (!bHasBaseClipPose)
		{
			RelaxShoulders(5.0);
			const double BreathRad = FMath::DegreesToRadians(1.2 * FMath::Sin(static_cast<double>(Params.IdlePhaseSec) * 1.6));
			ApplySpinePitch(BreathRad);

			const float MoveWeight = FMath::Clamp(Params.GroundSpeedCm / 120.0f, 0.0f, 1.0f);
			const double PhaseRad = static_cast<double>(Params.StridePhase) * UE_TWO_PI;
			const double SinP = FMath::Sin(PhaseRad);
			const double CosP = FMath::Cos(PhaseRad);

			if (MoveWeight > 0.05f)
			{
				const FCompactPoseBoneIndex FootIdxL = FindCompactBone(Pose, BoneFootL);
				const FCompactPoseBoneIndex FootIdxR = FindCompactBone(Pose, BoneFootR);
				const FQuat FootStandingL = FootIdxL.IsValid() ? GetBoneCompTransform(Pose, FootIdxL).GetRotation() : FQuat::Identity;
				const FQuat FootStandingR = FootIdxR.IsValid() ? GetBoneCompTransform(Pose, FootIdxR).GetRotation() : FQuat::Identity;

				const double StrideLen = 28.0 * static_cast<double>(MoveWeight);
				const double LiftL = FMath::Max(0.0, CosP) * 10.0 * static_cast<double>(MoveWeight);
				const double LiftR = FMath::Max(0.0, -CosP) * 10.0 * static_cast<double>(MoveWeight);

				const FVector FootTargetL(11.0, StrideLen * SinP, 9.0 + LiftL);
				const FVector FootTargetR(-11.0, -StrideLen * SinP, 9.0 + LiftR);

				SolveTwoBoneLimbIK(Pose, BoneThighL, BoneCalfL, BoneFootL, FootTargetL, KneePoleL, MoveWeight);
				SolveTwoBoneLimbIK(Pose, BoneThighR, BoneCalfR, BoneFootR, FootTargetR, KneePoleR, MoveWeight);

				if (FootIdxL.IsValid())
				{
					SetBoneCompRotation(Pose, FootIdxL, FootStandingL);
				}
				if (FootIdxR.IsValid())
				{
					SetBoneCompRotation(Pose, FootIdxR, FootStandingR);
				}
			}

			// Natural arms down at sides (with gentle counter-swing while walking, unless carrying crate/drink or active combat stance).
			if (!Params.CombatEval.bCombatOrCarryActive && Params.Overlay != ESpaceLocomotionOverlay::CarryCargoCrateTwoHand)
			{
				const double ArmSwing = 16.0 * static_cast<double>(MoveWeight);
				const double SpeakLiftR = Params.bIsSpeaking ? (14.0 + 3.0 * FMath::Sin(static_cast<double>(Params.IdlePhaseSec) * 3.1)) : 0.0;
				const FVector HandL(22.0, 6.0 - ArmSwing * SinP, 88.0 + FMath::Abs(SinP) * 3.0 * MoveWeight);
				const FVector HandR(-22.0, 6.0 + ArmSwing * SinP + (Params.bIsSpeaking ? 16.0 : 0.0), 88.0 + SpeakLiftR + FMath::Abs(SinP) * 3.0 * MoveWeight);
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, HandL, ElbowPoleL, 1.0f);
				if (Params.Overlay != ESpaceLocomotionOverlay::HoldDrinkGlass)
				{
					SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, HandR, ElbowPoleR, 1.0f);
				}
			}
		}
	}

	/** Computes a bone's component-space Z height in the skeleton's reference pose. */
	double GetRefBoneCompZ(const FCompactPose& Pose, const FCompactPoseBoneIndex Bone)
	{
		if (!Bone.IsValid())
		{
			return 10.0;
		}
		FTransform Out = Pose.GetRefPose(Bone);
		for (FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
		{
			Out = Out * Pose.GetRefPose(Parent);
		}
		return Out.GetLocation().Z;
	}

	// One anchor per foot. Only the game thread reads the mesh and its moving
	// support. Pose evaluation sees a value snapshot and owns the two anchors.
	struct FToeAnchor
	{
		SpaceGait::FContact Contact;
		SpaceGround::FTread Tread;
		FVector SupportPoint = FVector::ZeroVector;
		FVector RawPoint = FVector::ZeroVector;
		double LastLift = 0.;
		bool bValid = false;

		FVector Displacement(const FCompactPose& Pose, const FName ToeName, const FSmartObjectPoseParams& Params)
		{
			const FCompactPoseBoneIndex ToeIdx = FindCompactBone(Pose, ToeName);
			if (!ToeIdx.IsValid()) { *this = FToeAnchor{}; return FVector::ZeroVector; }
			const FVector Toe = GetBoneCompTransform(Pose, ToeIdx).GetTranslation();
			const double Reference = GetRefBoneCompZ(Pose, ToeIdx);
			const double Source = Params.Ground ? Params.Ground->Source.SourceHeight(Toe.Y,true) : 0.;
			const double Lift = Toe.Z - Source - FMath::Clamp(Reference, 0., 4.);
			const double Dt = Params.ContactDeltaSeconds;
			const double Rise = bValid && Dt > 1.e-4 ? (Lift - LastLift) / Dt : 0.;
			// Compare consecutive uncorrected samples relative to the
			// same floor or moving deck, in unscaled skeleton centimetres.
			const double TravelRate = Params.bMeasureToeSpeed && bValid && Dt>1.e-4 && Dt<.102
				? FVector::Dist2D(Toe,Params.MeshInSupport.InverseTransformPosition(RawPoint))/Dt : 0.;
			RawPoint = Params.MeshInSupport.TransformPosition(Toe);
			LastLift = Lift;
			bValid = true;
			FVector Shift = Contact.bPlanted ? Params.MeshInSupport.InverseTransformPosition(SupportPoint) - Toe : FVector::ZeroVector;
			Shift.Z = 0.;
			const double Alpha = Contact.Update(Dt, Lift, Shift.Size(), Params.GroundSpeedCm, Rise, TravelRate);
			const bool bTrackingTread = Params.Ground && Params.Ground->TracksTread();
			if (!(Dt>0. && Dt<.102) || (!bTrackingTread && (!Contact.bPlanted || Contact.bJustLanded || !Params.Ground)))
			{
				Tread = {};
			}
			if (Contact.bJustLanded)
			{
				SupportPoint = Params.MeshInSupport.TransformPosition(Toe);
			}
			if (Alpha <= 0.) { return FVector::ZeroVector; }
			return Shift.GetClampedToMaxSize(13.5) * Alpha;
		}
	};

	struct FStrideAnchors
	{
		FToeAnchor Left;
		FToeAnchor Right;
		SpaceGait::FTurn Turn;
		FVector Facing = FVector::ZeroVector;
		FVector Origin = FVector::ZeroVector;
		FTransform Flat[2];
		FVector Shift[2] = {FVector::ZeroVector, FVector::ZeroVector};
		FQuat Tilt[2] = {FQuat::Identity, FQuat::Identity};
		double Side = 0.;
		double Drop = 0.;
		double ReachSink = 0.;
		bool bActive = false;

		SpaceGait::FTransfer Transfer;
		SpaceGait::FClearance Clearance[2];
		SpaceGait::FToeRelease Release[2];
		FVector LastToe[2] = {FVector::ZeroVector, FVector::ZeroVector};
		bool bHasToe[2] = {};
		FTransform LastAnkle[2];
		FTransform Initial[2];
		FTransform Rest[2];
		double IdleTime = 0.;
		bool bMeasuredRest = false;
		bool bRecovering = false;
		bool bLastAnkle = false;
		int32 FirstPlant = INDEX_NONE;
		bool bLanded[2] = {};
		SpacePlayerStride::FFootfall Catch[2];
		SpacePlayerCrouch::FPrints Prints;
		FQuat BeforePosture[2] = {FQuat::Identity,FQuat::Identity};

		// The regular branch snapshot is intentionally taken before IK.
		// A braking foot may be half a stride away from that authored
		// position. Start from the last two solved feet on the support.
		bool ChangePosture(const FSmartObjectPoseParams& Params, const FCompactPose& Pose,
			const FTransform& L,const FTransform& R)
		{
			const auto& Motion=Params.Posture;
			if (!Motion.Active() || !bLastAnkle || Params.ContactDeltaSeconds<=0. || Params.GroundSpeedCm>32.
				|| Params.Ground || FMath::Abs(Params.LeftFootOffsetCm)>3.
				|| FMath::Abs(Params.RightFootOffsetCm)>3.)
			{
				Prints.Valid=false;
				return false;
			}
			if (Motion.Mark)
			{
				const auto Print=[&](int32 I, FName Bone, const FTransform& Raw)
				{
					const auto Id=FindCompactBone(Pose,Bone);
					if (!Id.IsValid()) { return SpacePlayerCrouch::FToe{0.,0.,-1.}; }
					const FTransform Last=LastAnkle[I].GetRelativeTransform(Params.MeshInSupport);
					BeforePosture[I]=Last.GetRotation();
					const FVector Offset=Raw.InverseTransformPosition(GetBoneCompTransform(Pose,Id).GetLocation());
					const FVector Toe=Last.TransformPosition(Offset);
					const double Lift=FMath::Min(Toe.Z-2.44,Last.GetLocation().Z-7.85);
					return SpacePlayerCrouch::FToe{Toe.X,Toe.Y,FMath::Max(0.,Lift)};
				};
				Prints.Mark(Motion.Low,Print(0,TEXT("ball_l"),L),Print(1,TEXT("ball_r"),R));
			}
			if (!Prints.Valid) { return false; }
			const double Hold=Motion.Influence*(1.-SpacePlayerCrouch::Smooth(0.,.29,Motion.FootPhase));
			Tilt[0]=FQuat::Slerp(FQuat::Identity,BeforePosture[0]*L.GetRotation().Inverse(),Hold).GetNormalized();
			Tilt[1]=FQuat::Slerp(FQuat::Identity,BeforePosture[1]*R.GetRotation().Inverse(),Hold).GetNormalized();
			Transfer={};
			// If the next input starts a walk, Step must be ready to push
			// off these prints even as the torso finishes its crossfade.
			Transfer.Rest=.12;
			FirstPlant=INDEX_NONE;
			bRecovering=false;
			Side=Drop=0.;
			return true;
		}

		void Remember(const FTransform& Frame, const FTransform& L, const FTransform& R)
		{
			LastAnkle[0] = L * Frame;
			LastAnkle[1] = R * Frame;
			bLastAnkle = true;
		}

		// Blend the ankle in the support's frame. An idle-to-run crossfade
		// in bone space can drag a boot almost half a metre on a short start.
		// Sample the *solved* last ankle so that a deceleration begins at the
		// actual contact on the floor, including aboard a moving ship.
		bool Step(const FSmartObjectPoseParams& Params, const FTransform& L, const FTransform& R,
			FVector& PinLeft, FVector& PinRight)
		{
			const FTransform& Frame = Params.MeshInSupport;
			Transfer.Advance(Params.ContactDeltaSeconds, Params.GroundSpeedCm);
			const double Elapsed = Params.Transition.Elapsed;
			const bool bLevel = !Params.Ground || !Params.Ground->Surface.Valid;
			if (Params.bReturnToRest && bLevel && !Transfer.Active && Params.GroundSpeedCm<8.
				&& Params.Transition.Take==SpacePlayerStride::ETake::None)
			{
				IdleTime += Params.ContactDeltaSeconds;
				if (IdleTime>.075 && L.GetLocation().Size2D()<29. && R.GetLocation().Size2D()<29.
					&& FMath::Abs(L.GetLocation().Z-8.)<6. && FMath::Abs(R.GetLocation().Z-8.)<6.)
				{
					Rest[0]=L;
					Rest[1]=R;
					bMeasuredRest=true;
				}
			}
			else { IdleTime=0.; }
			if (!Params.Transition.Stops() || !bLevel || !Params.bReturnToRest) { bRecovering=false; }
			if (Params.Transition.Stops() && (Elapsed<SpacePlayerStride::FFootfall::Duration || bRecovering) && bLastAnkle
				&& Params.ContactDeltaSeconds > 0.)
			{
				Transfer.Active = false;
				Left = Right = FToeAnchor{};
				if (Params.Transition.Crossfade > 0. || FirstPlant == INDEX_NONE)
				{
					bRecovering = Params.bReturnToRest && bMeasuredRest && bLevel && Elapsed<.176;
					Initial[0] = LastAnkle[0];
					Initial[1] = LastAnkle[1];
					const auto Height = [&](int32 I)
					{
						const double Heel = Frame.InverseTransformPosition(Initial[I].GetLocation()).Z - 7.85;
						return bHasToe[I] ? FMath::Min(Heel, Frame.InverseTransformPosition(LastToe[I]).Z-2.44) : Heel;
					};
					FirstPlant = Height(0) < Height(1) ? 0 : 1;
					bLanded[0] = bLanded[1] = false;
					const FVector Prior = Frame.InverseTransformPosition(Initial[FirstPlant].GetLocation());
					bLanded[FirstPlant] = Prior.Size2D()<64. && Prior.Z<29.;
				}
				Side = Drop = 0.;
				for (int32 I=0; I<2; ++I)
				{
					const FTransform& Raw = I==0 ? L : R;
					FVector& Pin = I==0 ? PinLeft : PinRight;
					const bool bFirst = I==FirstPlant;
					const FTransform Foot = Initial[I].GetRelativeTransform(Frame);
					// If a sprint ended in flight or the old print has passed
					// beyond leg reach, let that boot travel into the landing.
					if (!bLanded[I])
					{
						if (Elapsed >= (bFirst ? .04 : .12))
						{
							Initial[I] = Raw * Frame;
							bLanded[I] = true;
						}
						Pin = FVector::ZeroVector;
						Tilt[I] = FQuat::Identity;
						Catch[I] = SpacePlayerStride::FFootfall::Brake(Elapsed,bFirst);
						continue;
					}
					if (bRecovering)
					{
						// Rest is a local pose. The loaded ankle is in the
						// frame of the floor, including a moving flight deck.
						const FTransform& Goal = Rest[I];
						const double Travel = FMath::Max(FVector::Dist2D(Goal.GetLocation(),Foot.GetLocation()),
							16.*Goal.GetRotation().AngularDistance(Foot.GetRotation()));
						const auto Motion = SpacePlayerStride::FFootfall::Recover(Elapsed,bFirst,Travel);
						Catch[I] = Motion;
						Pin = FMath::Lerp(Goal.GetLocation(),Foot.GetLocation(),Motion.Hold)-Raw.GetLocation();
						Pin.Z = 0.;
						const FQuat TurnTo = FQuat::Slerp(Goal.GetRotation(),Foot.GetRotation(),Motion.Hold);
						Tilt[I] = (TurnTo*Raw.GetRotation().Inverse()).GetNormalized();
						Drop = FMath::Max(Drop,SpacePlayerStride::FFootfall::Settle(Elapsed,Travel));
						Side += (I==0 ? -.20 : .20)*Motion.Arc;
						continue;
					}
					FVector Offset = Foot.GetLocation()-Raw.GetLocation();
					Offset.Z = 0.;
					Catch[I] = SpacePlayerStride::FFootfall::Brake(Elapsed,bFirst,Offset.Size());
					Pin = Offset*Catch[I].Hold;
					const FQuat Delta = (Foot.GetRotation()*Raw.GetRotation().Inverse()).GetNormalized();
					Tilt[I] = FQuat::Slerp(FQuat::Identity,Delta,Catch[I].Hold);
				}
				return true;
			}
			FirstPlant = INDEX_NONE;
			if (Params.Transition.Starts() || Params.Transition.Stops())
			{
				// Toe-off and recovery are already in these takes.
				Transfer.Active = false;
				return false;
			}
			if (!Transfer.Active || !bLastAnkle) { return false; }
			if (Transfer.JustBegan)
			{
				Initial[0] = LastAnkle[0];
				Initial[1] = LastAnkle[1];
				if (!Transfer.Moving)
				{
					const double LeftHeight = Frame.InverseTransformPosition(Initial[0].GetLocation()).Z;
					const double RightHeight = Frame.InverseTransformPosition(Initial[1].GetLocation()).Z;
					// Settle the airborne foot first. If both are down, catch
					// balance on the foot with the smaller placement error.
					Transfer.Swing = FMath::Abs(LeftHeight - RightHeight) > .7
						? (LeftHeight > RightHeight ? 0 : 1) : (Left.Contact.bPlanted ? 1 : 0);
				}
			}
			const FTransform Start[] = {Initial[0].GetRelativeTransform(Frame), Initial[1].GetRelativeTransform(Frame)};
			const double TravelL = FVector::Dist2D(Start[0].GetLocation(), L.GetLocation());
			const double TravelR = FVector::Dist2D(Start[1].GetLocation(), R.GetLocation());
			if (FMath::Max(TravelL, TravelR) > 158.)
			{
				Transfer = {};
				return false;
			}
			if (Transfer.Swing < 0 && (FMath::Max(TravelL, TravelR) > 5.5 || Transfer.Phase >= .34))
			{
				// Let the motion-matched clip choose the stepping side. The
				// foot moving farthest from its previous print swings first.
				Transfer.Swing = TravelL + FMath::Max(0., L.GetLocation().Z - Start[0].GetLocation().Z) >
					TravelR + FMath::Max(0., R.GetLocation().Z - Start[1].GetLocation().Z) ? 0 : 1;
			}
			const double Speed = Params.GroundSpeedCm;
			const double Fast = FMath::SmoothStep(235., 485., Speed);
			const double Span = FMath::Max(TravelL, TravelR);
			const double Balance = Transfer.Moving ? 1. : FMath::SmoothStep(3., 17., Span);
			Side = Drop = 0.;
			for (int32 I = 0; I < 2; ++I)
			{
				const auto Curve = Transfer.Step(I);
				const FTransform& Raw = I == 0 ? L : R;
				FVector& Pin = I == 0 ? PinLeft : PinRight;
				const FTransform& Foot = Start[I];
				const FVector At = Raw.GetLocation();
				const double Gap = I == 0 ? TravelL : TravelR;
				const double Strength = Transfer.Moving ? 1. : FMath::SmoothStep(2., 10., Gap);
				const double Hold = Curve.Hold * (1. - FMath::SmoothStep(49., 83., Foot.GetLocation().Size2D()));
				const FVector Desired = FMath::Lerp(At + Pin, Foot.GetLocation(), Hold);
				Pin = Desired - At;
				const double Arch = Curve.Lift * Strength * (1. - Fast * .16);
				// The capture may already contain toe-off. Do not add another
				// full arc to a high swing knee or a heel raised by a stair.
				Pin.Z += Arch * (1. - FMath::SmoothStep(10., 19., Desired.Z));
				const FQuat HoldRot = (Foot.GetRotation() * Raw.GetRotation().Inverse()).GetNormalized();
				Tilt[I] = (FQuat(FVector::ForwardVector, Curve.Rock * Strength)
					* FQuat::Slerp(FQuat::Identity, HoldRot, Hold)).GetNormalized();
				const double WeightShift = Curve.Lift * Balance;
				Side += (I == 0 ? 1. : -1.) * WeightShift * (Params.bPlayerStride ? -.185 : .185);
				Drop += WeightShift * .16;
			}
			return true;
		}

		// Integrate the change in yaw of the body relative to its support.
		// The animated upper body, idle breathing and gaze can all continue
		// independently while weight transfers between planted toes.
		bool Pivot(const FSmartObjectPoseParams& Params, const FTransform& L, const FTransform& R)
		{
			const FTransform& Frame = Params.MeshInSupport;
			const FVector Now = Frame.GetUnitAxis(EAxis::Y);
			const FVector At = Frame.GetLocation();
			const double Dt = Params.ContactDeltaSeconds;
			const bool bStable = Dt > 0. && Dt < .102 && !Facing.IsZero()
				&& FVector::DistSquared(Origin, At) < 4. * 4.;
			const double Delta = FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(Facing, Now), Frame.GetUnitAxis(EAxis::Z)),
				FVector::DotProduct(Facing, Now));
			Facing = Now;
			Origin = At;
			// An idle pivot deliberately holds its last angles at rest.
			// A new posture can now inherit those solved prints instead
			// of holding a standing footprint throughout a squat.
			if (Params.Posture.Mark && FMath::Abs(Delta)<.011)
			{
				Turn = {};
				bActive = false;
			}
			if (!bStable || Params.GroundSpeedCm > 14.f)
			{
				Turn = {};
				if (!bStable) { bActive = false; }
			}
			else
			{
				Turn.Advance(Dt, Delta);
			}
			if (!Turn.bTurning)
			{
				if (!bActive)
				{
					Flat[0] = L;
					Flat[1] = R;
					Side = Drop = 0.;
					return false;
				}
				// Dissolve the last pivot into the start of the next gait.
				const double Fade = FMath::Exp(-26. * Dt);
				Side *= Fade;
				Drop *= Fade;
				double Remaining = 0.;
				for (int32 I=0; I<2; ++I)
				{
					Shift[I] *= Fade;
					Tilt[I] = FQuat::Slerp(FQuat::Identity, Tilt[I], Fade);
					Remaining += Shift[I].Size() + 10.*Tilt[I].GetAngle();
				}
				bActive = Remaining > .04;
				return bActive;
			}
			bActive = true;
			Left = Right = FToeAnchor{};
			for (int32 I=0; I<2; ++I)
			{
				const FTransform& Foot = I == 0 ? L : R;
				const FQuat Rotate(FVector::UpVector, Turn.Yaw[I]);
				const FVector Target = Rotate.RotateVector(Flat[I].GetLocation()) + FVector::UpVector * Turn.Lift[I];
				Shift[I] = Target - Foot.GetLocation();
				Tilt[I] = (Rotate * FQuat(FVector::ForwardVector, Turn.Roll[I])
					* Flat[I].GetRotation() * Foot.GetRotation().Inverse()).GetNormalized();
			}
			Side = Turn.SideCm;
			Drop = Turn.DownCm;
			return true;
		}
	};

	/**
	 * AAA Upgrade 1: Universal Planet-Up Foot-Lock 2-Bone Leg IK + Pelvis Drop + Ankle Ground-Normal Alignment.
	 * Runs OUTSIDE `if (!bHasBaseClipPose)` so EVERY grounded MetaHuman (player + NPCs, Motion Matching +
	 * GASP/Lyra clips + fallback) plants both feet cleanly on stairs, slopes, ramps, and uneven catwalks,
	 * gated cleanly to zero when airborne, seated, or when a foot is mid-swing (> 12 cm above local ground).
	 */
	void ApplyUniversalFootLockIK(
		FCompactPose& Pose,
		const FSmartObjectPoseParams& Params,
		float& InOutSmoothedPelvisDropCm,
		FStrideAnchors& Anchors,
		const float DeltaSeconds)
	{
		const float SafeDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
		const bool bAllowed = Params.bMetaHumanActive
			&& Params.bEnableFootLock
			&& !Params.bInAir
			&& !Params.bInSmartObject
			&& !Params.bHasSeatedMocapBase
			&& !Params.bTraversalActive
			&& !Params.bShipErgonomicActive
			&& !(Params.CombatEval.bIsLowCover && !Params.bHasCrouchMocapBase);

		if (!bAllowed)
		{
			Anchors = FStrideAnchors{};
			InOutSmoothedPelvisDropCm = FMath::FInterpTo(InOutSmoothedPelvisDropCm, 0.0f, SafeDt, 14.0f);
			return;
		}

		static const FName BonePelvis(TEXT("pelvis"));
		static const FName BoneThighL(TEXT("thigh_l"));
		static const FName BoneCalfL(TEXT("calf_l"));
		static const FName BoneFootL(TEXT("foot_l"));
		static const FName BoneThighR(TEXT("thigh_r"));
		static const FName BoneCalfR(TEXT("calf_r"));
		static const FName BoneFootR(TEXT("foot_r"));

		const FCompactPoseBoneIndex PelvisIdx = FindCompactBone(Pose, BonePelvis);
		const FCompactPoseBoneIndex ThighIdxL = FindCompactBone(Pose, BoneThighL);
		const FCompactPoseBoneIndex CalfIdxL = FindCompactBone(Pose, BoneCalfL);
		const FCompactPoseBoneIndex FootIdxL = FindCompactBone(Pose, BoneFootL);
		const FCompactPoseBoneIndex ThighIdxR = FindCompactBone(Pose, BoneThighR);
		const FCompactPoseBoneIndex CalfIdxR = FindCompactBone(Pose, BoneCalfR);
		const FCompactPoseBoneIndex FootIdxR = FindCompactBone(Pose, BoneFootR);

		if (!PelvisIdx.IsValid() || !FootIdxL.IsValid() || !FootIdxR.IsValid())
		{
			return;
		}

		const FVector SafeNormL = Params.LeftFootNormalComp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector SafeNormR = Params.RightFootNormalComp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);

		const bool bLeftFlat = (FMath::Abs(Params.LeftFootOffsetCm) < 0.25f) && (SafeNormL.Z > 0.998);
		const bool bRightFlat = (FMath::Abs(Params.RightFootOffsetCm) < 0.25f) && (SafeNormR.Z > 0.998);
		static const FName ToeL(TEXT("ball_l"));
		static const FName ToeR(TEXT("ball_r"));
		const FTransform OrigFootXfL = GetBoneCompTransform(Pose, FootIdxL);
		const FTransform OrigFootXfR = GetBoneCompTransform(Pose, FootIdxR);
		const bool bTurning = Anchors.Pivot(Params, OrigFootXfL, OrigFootXfR);
		FVector HoldL = bTurning ? Anchors.Shift[0] : Anchors.Left.Displacement(Pose, ToeL, Params);
		FVector HoldR = bTurning ? Anchors.Shift[1] : Anchors.Right.Displacement(Pose, ToeR, Params);
		if (bTurning) { Anchors.Transfer = {}; }
		if (bTurning) { Anchors.Prints.Valid=false; }
		const bool bPosture = !bTurning && Anchors.ChangePosture(Params,Pose,OrigFootXfL,OrigFootXfR);
		const bool bTransfer = !bTurning && !bPosture && Anchors.Step(Params, OrigFootXfL, OrigFootXfR, HoldL, HoldR);
		const bool bBalance = bTurning || bTransfer || bPosture;
		FQuat SurfaceTilt[2] = {FQuat::Identity,FQuat::Identity};
		double Load[2] = {};
		// Keep both ends of a boot on the same side of the ground.
		// A retargeted crossover can otherwise put the toe joint several
		// centimetres through a flat deck even with a valid ankle target.
		const auto KeepSoleClear = [&Pose, bBalance, bTurning, bPosture, &Params, &Anchors, &SurfaceTilt, &Load](int32 I, FName Toe,
			const FTransform& Foot, FVector& Hold)
		{
			const auto Ball = FindCompactBone(Pose, Toe);
			if (!Ball.IsValid()) { return; }
			const FVector FromAnkle = GetBoneCompTransform(Pose, Ball).GetTranslation() - Foot.GetLocation();
			const FVector Offset = bBalance ? Anchors.Tilt[I].RotateVector(FromAnkle) : FromAnkle;
			// Measure the target after horizontal planting, before leg reach
			// clamps or vertical correction. Keep the previous point in the
			// support frame and measure travel in the actor's tangent plane.
			FVector At = Foot.GetLocation() + Hold;
			FVector BallAt = At + Offset;
			const FTransform& Frame = Params.MeshInSupport;
			const bool bPrior = Anchors.bHasToe[I] && !bTurning;
			const FVector Prior = bPrior ? Frame.InverseTransformPosition(Anchors.LastToe[I]) : BallAt;
			FToeAnchor& Anchor = I==0 ? Anchors.Left : Anchors.Right;
			if (bPosture)
			{
				const auto& Motion=Params.Posture;
				const auto Goal=Anchors.Prints.Boot[I].At(Motion.FootPhase);
				const double Sole=FMath::Min(At.Z-7.85,BallAt.Z-2.44);
				const FVector Move(Goal.X-BallAt.X,Goal.Y-BallAt.Y,FMath::Clamp(Goal.Lift-Sole,-32.,32.));
				const FVector Correction=Move*Motion.Influence;
				Hold+=Correction;
				At+=Correction;
				BallAt+=Correction;
				if (Motion.Influence>.999)
				{
					Anchor.Contact={};
					Anchor.Contact.bPlanted=Goal.Lift<.45;
					Anchor.SupportPoint=Frame.TransformPosition(BallAt);
				}
			}
			const bool bStable = Params.Ground && Params.Ground->TracksTread() && !bBalance;
			const double ContactDt = Params.ContactDeltaSeconds;
			const bool bSame = bPrior && ContactDt>0. && ContactDt<.102;
			const bool bDownhill = bStable && Params.Ground->bForward && Params.Ground->Surface.Grade<0.
				&& Params.GroundSpeedCm>12.;
			if (bSame && (bDownhill || (Params.bLevelWalk && !bBalance)) && FMath::Abs(Prior.X-BallAt.X)<15.)
			{
				const double Source = bDownhill ? Params.Ground->Source.SourceHeight(Foot.GetLocation().Y+FromAnkle.Y,true) : 0.;
				const double Advance = SpaceGround::RetreatGuard(Prior.Y-BallAt.Y,BallAt.Z-2.44-Source,ContactDt);
				Hold.Y += Advance;
				At.Y += Advance;
				BallAt.Y += Advance;
			}
			const bool bFlat = Params.bEaseToeOff && Params.bLevelWalk && bSame && !bBalance
				&& !bStable && Params.GroundSpeedCm>60. && (!Params.Ground ||
					(!Params.Ground->Surface.Stairs() && FMath::Abs(Params.Ground->Surface.MotionGrade())<.075
						&& FMath::Abs(Params.Ground->Source.Blend)<.01));
			auto& Release=Anchors.Release[I];
			const double Weight=Release.Advance(ContactDt,bFlat,Anchor.Contact.bPlanted,Hold.X,Hold.Y);
			if (Weight>0.)
			{
				// RetreatGuard can already supply part of the forward
				// correction on the first unloaded sample.
				const double Forward=Weight*Release.Y-Hold.Y;
				const double Room=.45*FMath::Max(0.,BallAt.Y-Prior.Y);
				const FVector Carry(Weight*Release.X,FMath::Max(Forward,-Room),0.);
				Hold+=Carry;
				At+=Carry;
				BallAt+=Carry;
			}
			if (bStable && bSame)
			{
				// Preserve the projected toe in support space even when the
				// clip transitions from approach to its first planted frame.
				if (Anchor.Tread.Held) { Anchor.Tread.ToeOffset += Prior.Y-BallAt.Y; }
			}
			else if (Params.Ground && Params.Ground->bStable) { Anchor.Tread = {}; }
			const double Travel = FVector::Dist2D(Prior,BallAt);
			Anchors.LastToe[I] = Frame.TransformPosition(BallAt);
			Anchors.bHasToe[I] = true;
			const double Minimum = Anchors.Clearance[I].Advance(Params.ContactDeltaSeconds,Travel,Params.GroundSpeedCm);
			const double Clearance = bFlat
				? SpaceGait::LevelClearance(Minimum,Params.GroundSpeedCm,FMath::Min(At.Z-7.85,BallAt.Z-2.44))
				: Minimum;
			const bool bBrake = !bTurning && Params.Transition.Stops() && Anchors.FirstPlant != INDEX_NONE;
			if (const auto* Ground = Params.Ground)
			{
				// Sample the new pose after planting in XY. Traces at last
				// frame's ankle can be a whole stair behind during a run.
				const double RawY = Foot.GetLocation().Y;
				const double Gap = FMath::Min(At.Z-7.85-Ground->Source.SourceHeight(RawY,false),
					BallAt.Z-2.44-Ground->Source.SourceHeight(RawY+FromAnkle.Y,true));
				const auto Place = SpaceGround::FPlacement::Resolve(Ground->Surface,{At.X,At.Y,At.Z},
					{BallAt.X,BallAt.Y,BallAt.Z},Gap,Clearance,bBrake ? &Anchors.Catch[I] : nullptr,
					bStable || (!bBalance && Anchor.Contact.bPlanted) ? &Anchor.Tread : nullptr,bStable,ContactDt);
				Load[I] = Place.Load;
				const FVector Axis = (Offset ^ FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER,FVector::ForwardVector);
				SurfaceTilt[I] = FQuat(Axis,Place.Pitch);
				if (Ground->Surface.Valid && !Ground->Surface.Stairs())
				{
					const FVector Across = Ground->Surface.Bank(At.X)*FVector::ForwardVector
						+ Ground->Surface.Incline(At.Y)*FVector::RightVector;
					const double Roll = -Place.Load*FMath::Atan(Across.Dot(Axis));
					const FVector Along = (FVector::UpVector ^ Axis).GetSafeNormal();
					SurfaceTilt[I] = FQuat(Along,Roll) * SurfaceTilt[I];
				}
				Hold.Y += Place.Shift;
				Hold.Z += Place.Raise(At.Z,At.Z+SurfaceTilt[I].RotateVector(Offset).Z);
			}
			else if (bBrake)
			{
				Hold.Z += Anchors.Catch[I].Place(FMath::Min(At.Z-7.85,BallAt.Z-2.44),Clearance);
			}
			else if (bPosture)
			{
				Hold.Z += (1.-Params.Posture.Influence)*SpaceGait::SoleCorrection(At.Z,BallAt.Z,Clearance);
			}
			else { Hold.Z += SpaceGait::SoleCorrection(At.Z, BallAt.Z, Clearance); }
		};
		KeepSoleClear(0, ToeL, OrigFootXfL, HoldL);
		KeepSoleClear(1, ToeR, OrigFootXfR, HoldR);
		const bool bLoaded = Params.Standing.Loaded();
		const bool bHoldLeft = Params.Ground || bBalance || bLoaded || HoldL.SizeSquared() > .0225;
		const bool bHoldRight = Params.Ground || bBalance || bLoaded || HoldR.SizeSquared() > .0225;
		if (!bHoldLeft && !bHoldRight && bLeftFlat && bRightFlat && FMath::Abs(InOutSmoothedPelvisDropCm) < 0.25f)
		{
			InOutSmoothedPelvisDropCm = 0.0f;
			Anchors.Remember(Params.MeshInSupport, OrigFootXfL, OrigFootXfR);
			return;
		}

		const double RefFootZL = GetRefBoneCompZ(Pose, FootIdxL);
		const double RefFootZR = GetRefBoneCompZ(Pose, FootIdxR);

		const float SwingLiftLCm = FMath::Max(0.0f, static_cast<float>(OrigFootXfL.GetLocation().Z - RefFootZL));
		const float SwingLiftRCm = FMath::Max(0.0f, static_cast<float>(OrigFootXfR.GetLocation().Z - RefFootZR));

		// Gate smoothly to strictly 0.0 when a foot is mid-swing (> 12 cm above local ground) so swing feet never drag.
		const float StanceWeightL = 1.0f - FMath::Clamp((SwingLiftLCm - 4.0f) / 8.0f, 0.0f, 1.0f);
		const float StanceWeightR = 1.0f - FMath::Clamp((SwingLiftRCm - 4.0f) / 8.0f, 0.0f, 1.0f);

		// Flat-deck / ledge-drop sanity guard: clamp foot offsets to [-16, +16] cm and smoothly fade
		// any drop deeper than 16 cm below the capsule ground plane (ledge overhang / large deck hole)
		// back toward 0.0 cm instead of dragging the character's pelvis down into a bent-knee crouch.
		const auto SanitizeFootOffsetCm = [](const float RawOffsetCm) -> float
		{
			if (RawOffsetCm < -FootLedgeDropGuardCm)
			{
				const float OverDropAlpha = FMath::Clamp((-RawOffsetCm - FootLedgeDropGuardCm) / 2.0f, 0.0f, 1.0f);
				return FMath::Lerp(-FootLedgeDropGuardCm, 0.0f, OverDropAlpha);
			}
			return FMath::Clamp(RawOffsetCm, -FootLedgeDropGuardCm, FootLedgeDropGuardCm);
		};

		const float ClampedOffL = SanitizeFootOffsetCm(Params.LeftFootOffsetCm);
		const float ClampedOffR = SanitizeFootOffsetCm(Params.RightFootOffsetCm);
		const bool bSettling = bTransfer && Anchors.bRecovering && Params.Transition.Stops() && Params.Transition.Elapsed>=.176;
		const float WeightedOffL = Params.Ground ? 0.f : ClampedOffL * (bSettling ? 1.f : StanceWeightL);
		const float WeightedOffR = Params.Ground ? 0.f : ClampedOffR * (bSettling ? 1.f : StanceWeightR);

		if (const auto* Ground = Params.Ground)
		{
			// Move the centre of mass along the mean tread line. Filtering
			// the offset relative to a jumping capsule would reintroduce the
			// same jump. Smooth only the extra flex required by leg reach.
			const double Level = FMath::Clamp(Ground->Surface.Center + FMath::Max(0.,Ground->Source.Blend)*2.7,-22.,9.);
			const bool bStable = Ground->bStable && Ground->Surface.Stairs();
			struct FLegReach { double Span, Length, Vertical; };
			FLegReach Limits[2] = {};
			const auto Reach = [&](int32 I, FCompactPoseBoneIndex Thigh, FCompactPoseBoneIndex Calf,
				const FTransform& Foot, const FVector& Hold)
			{
				if (!Thigh.IsValid() || !Calf.IsValid() || (!bStable && Load[I]<=0.)) { return 0.; }
				const FVector Hip = GetBoneCompTransform(Pose,Thigh).GetLocation();
				const FVector Knee = GetBoneCompTransform(Pose,Calf).GetLocation();
				const FVector Ankle = Foot.GetLocation();
				const FVector Goal = Ankle+Hold;
				const double Leg = FVector::Dist(Knee,Hip)+FVector::Dist(Knee,Ankle);
				const double Span = FVector::Dist2D(Hip,Goal);
				Limits[I] = {Span,Leg,Hip.Z-Goal.Z};
				return SpaceGround::ReachLimit(Span,.989*Leg,Hip.Z,Goal.Z,Load[I],Level);
			};
			const double Sink = FMath::Min(Reach(0,ThighIdxL,CalfIdxL,OrigFootXfL,HoldL),
				Reach(1,ThighIdxR,CalfIdxR,OrigFootXfR,HoldR));
			Anchors.ReachSink = bStable ? SpaceGround::Flex(Anchors.ReachSink,Sink,SafeDt)
				: Sink < Anchors.ReachSink ? Sink : FMath::Lerp(Anchors.ReachSink,Sink,1.-FMath::Exp(-13.*SafeDt));
			InOutSmoothedPelvisDropCm = static_cast<float>(FMath::Clamp(Level+Anchors.ReachSink,-32.,9.));
			if (bStable)
			{
				for (int32 I=0; I<2; ++I)
				{
					const auto& Leg = Limits[I];
					if (Leg.Length<=0.) { continue; }
					const double Distance = Leg.Vertical+InOutSmoothedPelvisDropCm-(bBalance ? Anchors.Drop : 0.);
					(I==0 ? HoldL : HoldR).Z += SpaceGround::PreserveTread(Leg.Span,.991*Leg.Length,Distance);
				}
			}
		}
		else
		{
			Anchors.ReachSink = 0.;
			const float TargetPelvisDropCm = FMath::Clamp(FMath::Min(WeightedOffL, WeightedOffR), -MaxFootPelvisDropCm, 0.0f);
			InOutSmoothedPelvisDropCm = FMath::FInterpTo(InOutSmoothedPelvisDropCm, TargetPelvisDropCm, SafeDt, 14.0f);
		}

		// Compute mocap-preserving knee pole vectors BEFORE pelvis drop.
		const auto ComputeLegKneePole = [&Pose](
			const FCompactPoseBoneIndex InThigh,
			const FCompactPoseBoneIndex InCalf,
			const FCompactPoseBoneIndex InFoot,
			const FVector& DefaultPole) -> FVector
		{
			if (!InThigh.IsValid() || !InCalf.IsValid() || !InFoot.IsValid())
			{
				return DefaultPole;
			}
			const FVector RootPos = GetBoneCompTransform(Pose, InThigh).GetLocation();
			const FVector MidPos = GetBoneCompTransform(Pose, InCalf).GetLocation();
			const FVector EndPos = GetBoneCompTransform(Pose, InFoot).GetLocation();
			const FVector LegDir = (EndPos - RootPos).GetSafeNormal();
			FVector BendVec = (MidPos - RootPos) - LegDir * FVector::DotProduct(MidPos - RootPos, LegDir);
			if (BendVec.SizeSquared() > 4.0)
			{
				BendVec.Normalize();
				if (BendVec.Y >= -0.15)
				{
					return (BendVec * 0.75 + DefaultPole * 0.25).GetSafeNormal();
				}
			}
			return DefaultPole;
		};

		const FVector KneePoleL = ComputeLegKneePole(ThighIdxL, CalfIdxL, FootIdxL, FVector(0.10, 0.98, 0.14).GetSafeNormal());
		const FVector KneePoleR = ComputeLegKneePole(ThighIdxR, CalfIdxR, FootIdxR, FVector(-0.10, 0.98, 0.14).GetSafeNormal());

		if (bBalance || bLoaded || FMath::Abs(InOutSmoothedPelvisDropCm) > 0.05f)
		{
			FTransform Hips = GetBoneCompTransform(Pose, PelvisIdx);
			Hips.AddToTranslation(FVector(bBalance ? Anchors.Side : 0., 0.,
				static_cast<double>(InOutSmoothedPelvisDropCm) - (bBalance ? Anchors.Drop : 0.)));
			if (bLoaded)
			{
				// Both ankle targets above were measured before moving the
				// pelvis. Re-solve toward those same contacts after the shift.
				Hips.AddToTranslation(FVector(Params.Standing.Side,Params.Standing.Forward,-Params.Standing.Down));
			}
			const FCompactPoseBoneIndex HipParent = Pose.GetParentBoneIndex(PelvisIdx);
			Pose[PelvisIdx] = HipParent.IsValid() ? Hips.GetRelativeTransform(GetBoneCompTransform(Pose, HipParent)) : Hips;
		}

		const auto BuildClampedAnkleSlopeTilt = [](const FVector& InNormalComp, const float Weight) -> FQuat
		{
			if (Weight <= 1.0e-3f)
			{
				return FQuat::Identity;
			}
			const FVector SafeN = InNormalComp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const double CosAngle = FMath::Clamp(SafeN.Z, -1.0, 1.0);
			if (CosAngle >= 0.9995)
			{
				return FQuat::Identity;
			}
			const FVector TiltAxis = FVector::CrossProduct(FVector::UpVector, SafeN).GetSafeNormal();
			if (TiltAxis.IsNearlyZero(1.0e-5))
			{
				return FQuat::Identity;
			}
			const double MaxAnkleTiltRad = FMath::DegreesToRadians(35.0);
			const double ClampedAngle = FMath::Min(FMath::Acos(CosAngle), MaxAnkleTiltRad) * static_cast<double>(Weight);
			return FQuat(TiltAxis, ClampedAngle).GetNormalized();
		};

		if (bHoldLeft || (StanceWeightL > 0.01f && (!bLeftFlat || FMath::Abs(InOutSmoothedPelvisDropCm) > 0.1f)))
		{
			const FVector TargetFootL = OrigFootXfL.GetLocation() + HoldL + FVector(0.0, 0.0, static_cast<double>(WeightedOffL));
			SolveTwoBoneLimbIK(Pose, BoneThighL, BoneCalfL, BoneFootL, TargetFootL, KneePoleL, bHoldLeft ? 1.f : StanceWeightL);
			const FQuat AnkleTiltL = Params.Ground ? SurfaceTilt[0] : BuildClampedAnkleSlopeTilt(SafeNormL, StanceWeightL);
			SetBoneCompRotation(Pose, FootIdxL, (AnkleTiltL * (bBalance ? Anchors.Tilt[0] : FQuat::Identity) * OrigFootXfL.GetRotation()).GetNormalized());
		}

		if (bHoldRight || (StanceWeightR > 0.01f && (!bRightFlat || FMath::Abs(InOutSmoothedPelvisDropCm) > 0.1f)))
		{
			const FVector TargetFootR = OrigFootXfR.GetLocation() + HoldR + FVector(0.0, 0.0, static_cast<double>(WeightedOffR));
			SolveTwoBoneLimbIK(Pose, BoneThighR, BoneCalfR, BoneFootR, TargetFootR, KneePoleR, bHoldRight ? 1.f : StanceWeightR);
			const FQuat AnkleTiltR = Params.Ground ? SurfaceTilt[1] : BuildClampedAnkleSlopeTilt(SafeNormR, StanceWeightR);
			SetBoneCompRotation(Pose, FootIdxR, (AnkleTiltR * (bBalance ? Anchors.Tilt[1] : FQuat::Identity) * OrigFootXfR.GetRotation()).GetNormalized());
		}
		Anchors.Remember(Params.MeshInSupport, GetBoneCompTransform(Pose, FootIdxL), GetBoneCompTransform(Pose, FootIdxR));
	}

	/** 5 ergonomic finger grip archetypes for procedural MetaHuman finger curl. */
	enum class EFingerGripArchetype : uint8
	{
		None = 0,
		RifleTriggerAndForegrip,
		PistolWeaver,
		CylinderCup,
		FlatDatapad,
		CratePalms,
	};

	struct FHandFingerCurlSpec
	{
		float ThumbDeg[3] = {0.f, 0.f, 0.f};
		float IndexDeg[3] = {0.f, 0.f, 0.f};
		float MiddleDeg[3] = {0.f, 0.f, 0.f};
		float RingDeg[3] = {0.f, 0.f, 0.f};
		float PinkyDeg[3] = {0.f, 0.f, 0.f};
	};

	EFingerGripArchetype ResolveFingerGripArchetype(
		const FSmartObjectPoseParams& Params,
		bool& OutWantRightHand,
		bool& OutWantLeftHand)
	{
		OutWantRightHand = false;
		OutWantLeftHand = false;

		const FName Prop = Params.HeldPropId;
		const float ForegripAllow = FMath::Clamp(1.0f - Params.UpperBodySuppressWeaponIKAlpha, 0.0f, 1.0f);

		static const FName IdWeaponRifle(TEXT("weapon_rifle"));
		static const FName IdWeaponPistol(TEXT("weapon_pistol"));
		static const FName IdCrate(TEXT("prop_cargo_crate"));
		static const FName IdCrateSmall(TEXT("prop_cargo_crate_small"));
		static const FName IdCoffeeCup(TEXT("prop_coffee_cup"));
		static const FName IdTeaCup(TEXT("prop_tea_cup"));
		static const FName IdSpiceTeaCup(TEXT("prop_spice_tea_cup"));
		static const FName IdTinMug(TEXT("prop_tin_mug"));
		static const FName IdCocktailGlass(TEXT("prop_cocktail_glass"));
		static const FName IdWrench(TEXT("prop_wrench"));
		static const FName IdWrenchTool(TEXT("prop_wrench_tool"));
		static const FName IdScanner(TEXT("prop_scanner"));
		static const FName IdDatapad(TEXT("prop_datapad"));
		static const FName IdClipboard(TEXT("prop_clipboard"));
		static const FName IdNoodleBowl(TEXT("prop_noodle_bowl"));
		static const FName IdServingCloth(TEXT("prop_serving_cloth"));

		if (Prop == IdCrate || Prop == IdCrateSmall || Params.Overlay == ESpaceLocomotionOverlay::CarryCargoCrateTwoHand)
		{
			OutWantRightHand = true;
			OutWantLeftHand = true;
			return EFingerGripArchetype::CratePalms;
		}

		if (Prop == IdWeaponRifle
			|| (Prop.IsNone() && Params.EffectiveStance == ESpaceStance::Rifle && Params.CombatEval.bCombatOrCarryActive && !Params.CombatEval.bIsHandToHandGuard))
		{
			OutWantRightHand = true;
			OutWantLeftHand = (ForegripAllow > 0.2f) && (Params.CombatEval.bUseTwoHandGrip || Params.LeftHandIKAlpha > 0.1f);
			return EFingerGripArchetype::RifleTriggerAndForegrip;
		}

		if (Prop == IdWeaponPistol
			|| (Prop.IsNone() && Params.EffectiveStance == ESpaceStance::Pistol && Params.CombatEval.bCombatOrCarryActive && !Params.CombatEval.bIsHandToHandGuard))
		{
			OutWantRightHand = true;
			OutWantLeftHand = (ForegripAllow > 0.2f) && (Params.CombatEval.bUseTwoHandGrip || Params.LeftHandIKAlpha > 0.1f);
			return EFingerGripArchetype::PistolWeaver;
		}

		if (Prop == IdCoffeeCup || Prop == IdTeaCup || Prop == IdSpiceTeaCup || Prop == IdTinMug
			|| Prop == IdCocktailGlass || Prop == IdWrench || Prop == IdWrenchTool || Prop == IdScanner
			|| Params.Overlay == ESpaceLocomotionOverlay::HoldDrinkGlass)
		{
			OutWantRightHand = true;
			return EFingerGripArchetype::CylinderCup;
		}

		if (Prop == IdDatapad || Prop == IdClipboard || Prop == IdNoodleBowl || Prop == IdServingCloth)
		{
			OutWantRightHand = true;
			return EFingerGripArchetype::FlatDatapad;
		}

		return EFingerGripArchetype::None;
	}

	void ApplyOneHandFingerCurl(
		FCompactPose& Pose,
		const bool bRightHand,
		const FHandFingerCurlSpec& Spec,
		const float GripAlpha)
	{
		if (GripAlpha <= 0.01f)
		{
			return;
		}

		static const FName RightBones[15] = {
			FName(TEXT("thumb_01_r")),  FName(TEXT("thumb_02_r")),  FName(TEXT("thumb_03_r")),
			FName(TEXT("index_01_r")),  FName(TEXT("index_02_r")),  FName(TEXT("index_03_r")),
			FName(TEXT("middle_01_r")), FName(TEXT("middle_02_r")), FName(TEXT("middle_03_r")),
			FName(TEXT("ring_01_r")),   FName(TEXT("ring_02_r")),   FName(TEXT("ring_03_r")),
			FName(TEXT("pinky_01_r")),  FName(TEXT("pinky_02_r")),  FName(TEXT("pinky_03_r")),
		};
		static const FName LeftBones[15] = {
			FName(TEXT("thumb_01_l")),  FName(TEXT("thumb_02_l")),  FName(TEXT("thumb_03_l")),
			FName(TEXT("index_01_l")),  FName(TEXT("index_02_l")),  FName(TEXT("index_03_l")),
			FName(TEXT("middle_01_l")), FName(TEXT("middle_02_l")), FName(TEXT("middle_03_l")),
			FName(TEXT("ring_01_l")),   FName(TEXT("ring_02_l")),   FName(TEXT("ring_03_l")),
			FName(TEXT("pinky_01_l")),  FName(TEXT("pinky_02_l")),  FName(TEXT("pinky_03_l")),
		};

		const FName* FingerNames = bRightHand ? RightBones : LeftBones;
		const FName HandBoneName = bRightHand ? FName(TEXT("hand_r")) : FName(TEXT("hand_l"));

		const FCompactPoseBoneIndex HandIdx = FindCompactBone(Pose, HandBoneName);
		if (!HandIdx.IsValid())
		{
			return;
		}

		FCompactPoseBoneIndex Indices[15];
		FQuat SavedLocals[15];
		for (int32 i = 0; i < 15; ++i)
		{
			Indices[i] = FindCompactBone(Pose, FingerNames[i]);
			if (Indices[i].IsValid())
			{
				SavedLocals[i] = Pose[Indices[i]].GetRotation();
				// Reset finger phalanges cleanly to RefPose before applying calibrated curl to prevent double-curling.
				Pose[Indices[i]].SetRotation(Pose.GetRefPose(Indices[i]).GetRotation());
			}
		}

		const FCompactPoseBoneIndex Index01Idx = Indices[3];
		const FCompactPoseBoneIndex Middle01Idx = Indices[6];
		const FCompactPoseBoneIndex Pinky01Idx = Indices[12];
		if (!Index01Idx.IsValid() || !Middle01Idx.IsValid() || !Pinky01Idx.IsValid())
		{
			for (int32 i = 0; i < 15; ++i)
			{
				if (Indices[i].IsValid())
				{
					Pose[Indices[i]].SetRotation(SavedLocals[i]);
				}
			}
			return;
		}

		const FVector HandPos = GetBoneCompTransform(Pose, HandIdx).GetLocation();
		const FVector IndexPos = GetBoneCompTransform(Pose, Index01Idx).GetLocation();
		const FVector MiddlePos = GetBoneCompTransform(Pose, Middle01Idx).GetLocation();
		const FVector PinkyPos = GetBoneCompTransform(Pose, Pinky01Idx).GetLocation();

		const FVector HandFwd = (MiddlePos - HandPos).GetSafeNormal();
		const FVector AcrossKnuckles = (PinkyPos - IndexPos).GetSafeNormal();
		if (HandFwd.IsNearlyZero(1.0e-4) || AcrossKnuckles.IsNearlyZero(1.0e-4))
		{
			for (int32 i = 0; i < 15; ++i)
			{
				if (Indices[i].IsValid())
				{
					Pose[Indices[i]].SetRotation(SavedLocals[i]);
				}
			}
			return;
		}

		// Geometrically invariant palm-inward hinge axes:
		// Right hand: Cross(Pinky - Index, HandFwd) points into palm hollow.
		// Left hand:  Cross(Index - Pinky, HandFwd) points into palm hollow.
		const FVector FingerCurlAxis = bRightHand ? AcrossKnuckles : -AcrossKnuckles;
		const FVector ThumbOpposeAxis = bRightHand ? HandFwd : -HandFwd;
		const FVector ThumbFlexAxis = (FingerCurlAxis * 0.70 + ThumbOpposeAxis * 0.71).GetSafeNormal();

		const float AllAnglesDeg[15] = {
			Spec.ThumbDeg[0],  Spec.ThumbDeg[1],  Spec.ThumbDeg[2],
			Spec.IndexDeg[0],  Spec.IndexDeg[1],  Spec.IndexDeg[2],
			Spec.MiddleDeg[0], Spec.MiddleDeg[1], Spec.MiddleDeg[2],
			Spec.RingDeg[0],   Spec.RingDeg[1],   Spec.RingDeg[2],
			Spec.PinkyDeg[0],  Spec.PinkyDeg[1],  Spec.PinkyDeg[2],
		};

		// Apply parent-to-child (01 -> 02 -> 03) per finger around anatomical palm-inward hinge.
		for (int32 i = 0; i < 15; ++i)
		{
			if (!Indices[i].IsValid() || FMath::Abs(AllAnglesDeg[i]) < 0.1f)
			{
				continue;
			}
			const FVector& HingeAxis = (i == 0) ? ThumbOpposeAxis : ((i < 3) ? ThumbFlexAxis : FingerCurlAxis);
			const FQuat DeltaQ(HingeAxis, FMath::DegreesToRadians(static_cast<double>(AllAnglesDeg[i])));
			const FQuat CurCompRot = GetBoneCompTransform(Pose, Indices[i]).GetRotation();
			SetBoneCompRotation(Pose, Indices[i], (DeltaQ * CurCompRot).GetNormalized());
		}

		if (GripAlpha < 0.999f)
		{
			for (int32 i = 0; i < 15; ++i)
			{
				if (Indices[i].IsValid())
				{
					Pose[Indices[i]].SetRotation(FQuat::Slerp(SavedLocals[i], Pose[Indices[i]].GetRotation(), GripAlpha).GetNormalized());
				}
			}
		}
	}

	#include "SpaceReceiverPose.inl"
	#include "SpacePanelPose.inl"
	#include "SpaceShoulderPose.inl"

	void RelaxWalkingHands(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
	{
		if (SpaceShoulders::NaturalSwing()) { return; }
		if (Params.FreeHandWeight<=0.f || Params.bInAir || Params.bInSmartObject || Params.bIsSpeaking
			|| Params.GreetingSecondsLeft>0.f || Params.CarryKind!=EServiceCarry::None || !Params.HeldPropId.IsNone()
			|| Params.HandIKAlpha>.001f || Params.LeftHandIKAlpha>.001f || Params.ScannerGrip>.001f
			|| Params.bTraversalActive || Params.bShipErgonomicActive || Params.CombatEval.bCombatOrCarryActive
			|| Params.EffectiveStance!=ESpaceStance::Unarmed || Params.bHasMeleeMocapBase
			|| (Params.Overlay!=ESpaceLocomotionOverlay::RelaxedWalk && Params.Overlay!=ESpaceLocomotionOverlay::BriskWalk
				&& Params.Overlay!=ESpaceLocomotionOverlay::Jog)) { return; }
		const double Motion = SpacePlayerStride::Ease(12.,78.,Params.GroundSpeedCm);
		const double Weight = Params.FreeHandWeight*FMath::Max(Motion,Params.Transition.Stops() ? Params.Transition.Weight : 0.);
		if (Weight<=.001) { return; }

		// MetaHuman mirrors the bone translations. Both hands flex
		// about negative local Z. Work in local space so the wrist,
		// thumb, splay and the original wrist acceleration survive.
		static const FName Digits[][3] = {
			{TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l")},
			{TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l")},
			{TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l")},
			{TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")},
			{TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},
			{TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},
			{TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},
			{TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")}
		};
		const auto Flex = [&Pose](FCompactPoseBoneIndex Bone)
		{
			const FVector Along = Pose[Bone].GetRotation().GetAxisX();
			return -FMath::RadiansToDegrees(FMath::Atan2(Along.Y,Along.X));
		};
		const auto Bend = [&Pose,Weight](FCompactPoseBoneIndex Bone,double Degrees)
		{
			if (Degrees<.01) { return; }
			const FQuat Delta(FVector::UpVector,-FMath::DegreesToRadians(Degrees*Weight));
			Pose[Bone].SetRotation((Delta*Pose[Bone].GetRotation()).GetNormalized());
		};
		for (int32 I=0; I<8; ++I)
		{
			const auto Tip = FindCompactBone(Pose,Digits[I][2]);
			if (!Tip.IsValid()) { continue; }
			const auto Middle = FindCompactBone(Pose,Digits[I][1]);
			const auto Knuckle = FindCompactBone(Pose,Digits[I][0]);
			if (!Middle.IsValid() || !Knuckle.IsValid()) { continue; }
			const auto Adjust = SpacePlayerStride::FFreeFinger::Correction(I%4,Flex(Knuckle),Flex(Middle),Flex(Tip));
			Bend(Middle,Adjust.Middle);
			Bend(Tip,Adjust.Tip);
		}
	}

	bool BuildShipErgonomicFingerCurlSpec(
		const ESpaceErgonomicFingerGripPreset Preset,
		FHandFingerCurlSpec& OutSpec)
	{
		switch (Preset)
		{
		case ESpaceErgonomicFingerGripPreset::HotasTriggerGrip:
			OutSpec = FHandFingerCurlSpec{
				{24.f, 18.f, 12.f},
				{20.f, 30.f, 18.f},
				{50.f, 56.f, 34.f},
				{54.f, 58.f, 36.f},
				{56.f, 58.f, 36.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::ThrottlePalmGrip:
			OutSpec = FHandFingerCurlSpec{
				{18.f, 14.f, 10.f},
				{34.f, 38.f, 22.f},
				{38.f, 42.f, 24.f},
				{40.f, 44.f, 26.f},
				{42.f, 44.f, 26.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::MfdIndexPoint:
			// Extended index finger pressing diegetic touchscreen MFD while remaining fingers curl naturally.
			OutSpec = FHandFingerCurlSpec{
				{22.f, 16.f, 10.f},
				{ 4.f,  6.f,  4.f},
				{48.f, 56.f, 36.f},
				{52.f, 58.f, 38.f},
				{54.f, 60.f, 38.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::LadderRungGrip:
			OutSpec = FHandFingerCurlSpec{
				{26.f, 20.f, 14.f},
				{56.f, 62.f, 38.f},
				{58.f, 64.f, 40.f},
				{60.f, 64.f, 40.f},
				{60.f, 64.f, 40.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::ConsoleTypeHover:
			OutSpec = FHandFingerCurlSpec{
				{12.f,  8.f,  6.f},
				{16.f, 22.f, 14.f},
				{18.f, 24.f, 16.f},
				{20.f, 26.f, 16.f},
				{22.f, 26.f, 16.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::RelaxedSleep:
		case ESpaceErgonomicFingerGripPreset::EvaZeroGFloat:
			OutSpec = FHandFingerCurlSpec{
				{10.f,  8.f,  6.f},
				{14.f, 16.f, 10.f},
				{16.f, 18.f, 12.f},
				{18.f, 20.f, 12.f},
				{20.f, 22.f, 14.f},
			};
			return true;

		case ESpaceErgonomicFingerGripPreset::Neutral:
		default:
			return false;
		}
	}

	/**
	 * Applies GASP obstacle traversal hand-plant IK onto FrontLedgePoint (BodyComp space)
	 * during VaultCover, HurdleLow, and two-hand MantleMedium ledge contact windows.
	 */
	void ApplyTraversalHandPlantIK(
		FCompactPose& Pose,
		const ESpaceTraversalAction Action,
		const FVector& PrimaryPlantCompCm,
		const FVector& LeftPlantCompCm,
		const FVector& RightPlantCompCm,
		const float HandPlantAlpha)
	{
		const float Alpha = FMath::Clamp(HandPlantAlpha, 0.0f, 1.0f);
		if (Alpha <= 0.01f || Action == ESpaceTraversalAction::None || Action == ESpaceTraversalAction::StepUpLow)
		{
			return;
		}

		static const FName BoneUpperL(TEXT("upperarm_l"));
		static const FName BoneLowerL(TEXT("lowerarm_l"));
		static const FName BoneHandL(TEXT("hand_l"));
		static const FName BoneUpperR(TEXT("upperarm_r"));
		static const FName BoneLowerR(TEXT("lowerarm_r"));
		static const FName BoneHandR(TEXT("hand_r"));

		const FVector ElbowPoleL(0.48, -0.36, -0.80);
		const FVector ElbowPoleR(-0.48, -0.36, -0.80);

		const auto SolvePlantHand = [&](
			const FName UpperBone,
			const FName LowerBone,
			const FName HandBone,
			const FVector& TargetCompCm,
			const FVector& PoleDir,
			const float Weight)
		{
			if (Weight <= 0.01f || TargetCompCm.ContainsNaN())
			{
				return;
			}
			const FCompactPoseBoneIndex UpperIdx = FindCompactBone(Pose, UpperBone);
			if (!UpperIdx.IsValid())
			{
				return;
			}
			const FVector ShoulderPos = GetBoneCompTransform(Pose, UpperIdx).GetLocation();
			const double DistCm = FVector::Dist(ShoulderPos, TargetCompCm);
			if (DistCm >= 10.0 && DistCm <= 115.0)
			{
				SolveTwoBoneLimbIK(Pose, UpperBone, LowerBone, HandBone, TargetCompCm, PoleDir, Weight);
			}
		};

		if (Action == ESpaceTraversalAction::MantleMedium)
		{
			SolvePlantHand(BoneUpperL, BoneLowerL, BoneHandL, LeftPlantCompCm, ElbowPoleL, Alpha);
			SolvePlantHand(BoneUpperR, BoneLowerR, BoneHandR, RightPlantCompCm, ElbowPoleR, Alpha);
		}
		else if (Action == ESpaceTraversalAction::VaultCover)
		{
			SolvePlantHand(BoneUpperL, BoneLowerL, BoneHandL, LeftPlantCompCm, ElbowPoleL, Alpha);
			SolvePlantHand(BoneUpperR, BoneLowerR, BoneHandR, RightPlantCompCm, ElbowPoleR, Alpha * 0.55f);
		}
		else if (Action == ESpaceTraversalAction::HurdleLow)
		{
			SolvePlantHand(BoneUpperL, BoneLowerL, BoneHandL, PrimaryPlantCompCm, ElbowPoleL, Alpha);
		}
	}

	/**
	 * Applies calibrated Ship Ergonomic IK & posture targets (HOTAS flight stick/throttle,
	 * cockpit MFD0/MFD1 & overhead reach, rudder pedals, turret grips, engineering console,
	 * bunk sleep, boarding ladder, and zero-G EVA) directly onto the MetaHuman skeleton.
	 */
	void ApplyShipErgonomicPoseLayer(
		FCompactPose& Pose,
		const FShipErgonomicProxyParams& ShipParams)
	{
		if (!ShipParams.bActive || !ShipParams.bHasValidCompTargets)
		{
			return;
		}

		static const FName BoneSpine01(TEXT("spine_01"));
		static const FName BoneSpine02(TEXT("spine_02"));
		static const FName BoneSpine03(TEXT("spine_03"));
		static const FName BoneNeck01(TEXT("neck_01"));
		static const FName BoneHead(TEXT("head"));
		static const FName BoneUpperL(TEXT("upperarm_l"));
		static const FName BoneLowerL(TEXT("lowerarm_l"));
		static const FName BoneHandL(TEXT("hand_l"));
		static const FName BoneUpperR(TEXT("upperarm_r"));
		static const FName BoneLowerR(TEXT("lowerarm_r"));
		static const FName BoneHandR(TEXT("hand_r"));
		static const FName BoneThighL(TEXT("thigh_l"));
		static const FName BoneCalfL(TEXT("calf_l"));
		static const FName BoneFootL(TEXT("foot_l"));
		static const FName BoneThighR(TEXT("thigh_r"));
		static const FName BoneCalfR(TEXT("calf_r"));
		static const FName BoneFootR(TEXT("foot_r"));

		if (ShipParams.bTransfer && ShipParams.TransferStance>.001f)
		{
			// Sink just enough to keep the loaded heel down on the
			// approach. Do this before the arm and leg solves so the
			// support hand stays on the chair. No change once seated.
			const auto Step=[&Pose](FName Upper,FName Lower,FName Sole,const FVector& Target,float Weight)
			{
				if (Weight<=.01f || Target.ContainsNaN()) { return 0.; }
				const auto Hip=FindCompactBone(Pose,Upper);
				const auto Knee=FindCompactBone(Pose,Lower);
				const auto Heel=FindCompactBone(Pose,Sole);
				if (!Hip.IsValid() || !Knee.IsValid() || !Heel.IsValid()) { return 0.; }
				const FVector A=GetBoneCompTransform(Pose,Hip).GetLocation();
				const FVector B=GetBoneCompTransform(Pose,Knee).GetLocation();
				const FVector C=GetBoneCompTransform(Pose,Heel).GetLocation();
				const FVector D=A-Target;
				return Weight*wyvern::transfer::SinkCm(D.Z,D.SizeSquared2D(),FVector::Dist(A,B)+FVector::Dist(B,C));
			};
			const double Down=FMath::Max(
				Step(BoneThighL,BoneCalfL,BoneFootL,ShipParams.LeftFootCompCm,ShipParams.LeftFootWeight),
				Step(BoneThighR,BoneCalfR,BoneFootR,ShipParams.RightFootCompCm,ShipParams.RightFootWeight));
			static const FName Centre(TEXT("pelvis"));
			const auto Base=FindCompactBone(Pose,Centre);
			if (Base.IsValid() && Down>.001)
			{
				const auto Parent=Pose.GetParentBoneIndex(Base);
				const FVector Drop(0.,0.,-Down*ShipParams.TransferStance);
				Pose[Base].AddToTranslation(Parent.IsValid() ? GetBoneCompTransform(Pose,Parent).InverseTransformVector(Drop) : Drop);
			}
		}

		if (ShipParams.bTransfer)
		{
			// Adapt the bench take to the pilot's reclining bucket.
			// Measure before solving arms, preserving the hip, boots
			// and the two world-space hand contacts on the moving seat.
			static const FName Hips(TEXT("pelvis"));
			const auto Centre=FindCompactBone(Pose,Hips);
			const auto Left=FindCompactBone(Pose,BoneUpperL);
			const auto Right=FindCompactBone(Pose,BoneUpperR);
			if (Centre.IsValid() && Left.IsValid() && Right.IsValid())
			{
				const FVector Span=(GetBoneCompTransform(Pose,Left).GetLocation()
					+GetBoneCompTransform(Pose,Right).GetLocation())*.5-GetBoneCompTransform(Pose,Centre).GetLocation();
				const double Tilt=wyvern::transfer::SpineCorrection(Span.Y,Span.Z);
				ApplyCompSpaceDeltaRotation(Pose,BoneSpine01,FQuat(FVector::ForwardVector,Tilt*.62));
				ApplyCompSpaceDeltaRotation(Pose,BoneSpine02,FQuat(FVector::ForwardVector,Tilt*.27));
				ApplyCompSpaceDeltaRotation(Pose,BoneSpine03,FQuat(FVector::ForwardVector,Tilt*.11));
				ApplyCompSpaceDeltaRotation(Pose,BoneNeck01,FQuat(FVector::ForwardVector,FMath::Clamp(-.64*Tilt,-.39,.29)));
			}
		}

		// 1. Living additive upper-spine breathing pitch (degrees).
		if (FMath::Abs(ShipParams.SpineBreathPitchDeg) > 1.0e-3f)
		{
			const double BreathRad = FMath::DegreesToRadians(FMath::Clamp(static_cast<double>(ShipParams.SpineBreathPitchDeg), -8.0, 8.0));
			const FQuat BreathQ = FQuat::FindBetweenNormals(
				FVector::UpVector,
				FVector(0.0, FMath::Sin(BreathRad), FMath::Cos(BreathRad)));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine01, FQuat::Slerp(FQuat::Identity, BreathQ, 0.30));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, BreathQ, 0.40));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, BreathQ, 0.30));
		}

		// 2. High-G flight bank torso counter-lean roll (around BodyComp +Y forward axis).
		if (FMath::Abs(ShipParams.SpineCounterLeanRollDeg) > 0.05f)
		{
			const double CounterRollRad = FMath::DegreesToRadians(FMath::Clamp(static_cast<double>(ShipParams.SpineCounterLeanRollDeg), -18.0, 18.0));
			const FQuat CounterRollQ(FVector(0.0, 1.0, 0.0), CounterRollRad);
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine01, FQuat::Slerp(FQuat::Identity, CounterRollQ, 0.35));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine02, FQuat::Slerp(FQuat::Identity, CounterRollQ, 0.40));
			ApplyCompSpaceDeltaRotation(Pose, BoneSpine03, FQuat::Slerp(FQuat::Identity, CounterRollQ, 0.25));
		}

		const auto ReaderPole = [&ShipParams](double Side, double Reach)
		{
			if (ShipParams.bTransfer)
			{
				// When leaning on the release, bring the elbow around
				// the outside of the pad. The column and throttle need
				// a different bend plane once the hands swing forward.
				const double Brace=ShipParams.Armrest[Side>0. ? 0 : 1];
				return FMath::Lerp(FVector(Side*.32,-.38,-.97),FVector(Side*.86,.42,-.67),Brace);
			}
			if (!ShipParams.bPassenger) { return FVector(Side*.48,-.36,-.8); }
			const auto Arm = SpaceDayTrip::ReaderArm(1., Reach);
			return FVector(Side*Arm.PoleSide,Arm.PoleForward,-.8);
		};
		const FVector ElbowPoleL = ReaderPole(1.,ShipParams.LeftReach);
		const FVector ElbowPoleR = ReaderPole(-1.,ShipParams.RightReach);
		const FVector KneePoleL(0.10, 0.98, 0.14);
		const FVector KneePoleR(-0.10, 0.98, 0.14);

		// 3. Hand IK effectors (HOTAS stick/throttle, MFD0/MFD1, overhead breakers, turret grips, ladder rungs, EVA).
		if (ShipParams.RightHandWeight > 0.01f && !ShipParams.RightHandCompCm.ContainsNaN())
		{
			const FCompactPoseBoneIndex UpperRIdx = FindCompactBone(Pose, BoneUpperR);
			const double ReachR = UpperRIdx.IsValid()
				? FVector::Dist(GetBoneCompTransform(Pose, UpperRIdx).GetLocation(), ShipParams.RightHandCompCm)
				: 50.0;
			if (ReachR >= 8.0 && ReachR <= 130.0)
			{
				SolveTwoBoneLimbIK(Pose, BoneUpperR, BoneLowerR, BoneHandR, ShipParams.RightHandCompCm, ElbowPoleR, ShipParams.RightHandWeight);
			}
		}

		if (ShipParams.LeftHandWeight > 0.01f && !ShipParams.LeftHandCompCm.ContainsNaN())
		{
			const FCompactPoseBoneIndex UpperLIdx = FindCompactBone(Pose, BoneUpperL);
			const double ReachL = UpperLIdx.IsValid()
				? FVector::Dist(GetBoneCompTransform(Pose, UpperLIdx).GetLocation(), ShipParams.LeftHandCompCm)
				: 50.0;
			if (ReachL >= 8.0 && ReachL <= 130.0)
			{
				SolveTwoBoneLimbIK(Pose, BoneUpperL, BoneLowerL, BoneHandL, ShipParams.LeftHandCompCm, ElbowPoleL, ShipParams.LeftHandWeight);
			}
		}

		// 4. Foot IK effectors (rudder pedals, footrests, ladder rungs, bunk heels, EVA neutral bend).
		if (ShipParams.LeftFootWeight > 0.01f && !ShipParams.LeftFootCompCm.ContainsNaN())
		{
			const FCompactPoseBoneIndex ThighLIdx = FindCompactBone(Pose, BoneThighL);
			const double LegDistL = ThighLIdx.IsValid()
				? FVector::Dist(GetBoneCompTransform(Pose, ThighLIdx).GetLocation(), ShipParams.LeftFootCompCm)
				: 75.0;
			if (LegDistL >= 15.0 && LegDistL <= 135.0)
			{
				SolveTwoBoneLimbIK(Pose, BoneThighL, BoneCalfL, BoneFootL, ShipParams.LeftFootCompCm, KneePoleL, ShipParams.LeftFootWeight);
			}
		}

		if (ShipParams.RightFootWeight > 0.01f && !ShipParams.RightFootCompCm.ContainsNaN())
		{
			const FCompactPoseBoneIndex ThighRIdx = FindCompactBone(Pose, BoneThighR);
			const double LegDistR = ThighRIdx.IsValid()
				? FVector::Dist(GetBoneCompTransform(Pose, ThighRIdx).GetLocation(), ShipParams.RightFootCompCm)
				: 75.0;
			if (LegDistR >= 15.0 && LegDistR <= 135.0)
			{
				SolveTwoBoneLimbIK(Pose, BoneThighR, BoneCalfR, BoneFootR, ShipParams.RightFootCompCm, KneePoleR, ShipParams.RightFootWeight);
			}
		}

		if (ShipParams.bTransfer)
		{
			// The moving rudder plate supplies a full sole frame. In mesh
			// component space the reference shoe points along +Y, while
			// the board points along +X. Preserve the rig's ankle roll.
			const auto FitShoe=[&Pose](FName FootName,FName ToeName,const FQuat& Frame,float Weight)
			{
				if (Weight<=.01f || Frame.ContainsNaN()) { return; }
				const auto Ankle=FindCompactBone(Pose,FootName);
				if (!Ankle.IsValid()) { return; }
				const FQuat Goal=(Frame*FQuat(FVector::UpVector,-UE_HALF_PI)*SeatFootReference(Pose,Ankle)).GetNormalized();
				const FQuat Current=GetBoneCompTransform(Pose,Ankle).GetRotation();
				SetBoneCompRotation(Pose,Ankle,FQuat::Slerp(Current,Goal,Weight).GetNormalized());
				const auto Toe=FindCompactBone(Pose,ToeName);
				if (Toe.IsValid())
				{
					Pose[Toe].SetRotation(FQuat::Slerp(Pose[Toe].GetRotation(),Pose.GetRefPose(Toe).GetRotation(),Weight));
				}
			};
			FitShoe(BoneFootL,TEXT("ball_l"),ShipParams.LeftFootRotComp,ShipParams.LeftFootWeight);
			FitShoe(BoneFootR,TEXT("ball_r"),ShipParams.RightFootRotComp,ShipParams.RightFootWeight);
		}

		// 5. Crisp focused pilot head posture: for the player pilot, neutralize any residual casual bench-idle
		//    neck/head yaw or roll so the pilot faces cleanly forward (and tracks ONLY explicit cockpit freelook);
		//    for AI crew, apply subtle G-force / turning head tilt offset.
		if (ShipParams.bSuppressHeadTilt)
		{
			const FBoneContainer& Bones = Pose.GetBoneContainer();
			const FReferenceSkeleton& RefSkel = Bones.GetReferenceSkeleton();
			const TArray<FTransform>& RefPose = RefSkel.GetRefBonePose();
			static const FName Neck02Bone(TEXT("neck_02"));
			const FName NeutralHeadBones[3] = {BoneNeck01, Neck02Bone, BoneHead};
			for (const FName& BoneName : NeutralHeadBones)
			{
				const FCompactPoseBoneIndex CIdx = FindCompactBone(Pose, BoneName);
				if (CIdx.IsValid())
				{
					const int32 MeshIdx = Bones.MakeMeshPoseIndex(CIdx).GetInt();
					if (RefPose.IsValidIndex(MeshIdx))
					{
						Pose[CIdx].SetRotation(RefPose[MeshIdx].GetRotation());
					}
				}
			}
		}
		else if (!ShipParams.HeadTiltOffset.IsNearlyZero(0.05f))
		{
			const double TiltPitchRad = FMath::DegreesToRadians(FMath::Clamp(static_cast<double>(ShipParams.HeadTiltOffset.Pitch), -15.0, 15.0));
			const double TiltYawRad = FMath::DegreesToRadians(FMath::Clamp(static_cast<double>(ShipParams.HeadTiltOffset.Yaw), -15.0, 15.0));
			const double TiltRollRad = FMath::DegreesToRadians(FMath::Clamp(static_cast<double>(ShipParams.HeadTiltOffset.Roll), -15.0, 15.0));
			const FQuat HeadTiltQ = (FQuat(FVector::UpVector, TiltYawRad)
				* FQuat(FVector::ForwardVector, TiltPitchRad)
				* FQuat(FVector(0.0, 1.0, 0.0), TiltRollRad)).GetNormalized();
			ApplyCompSpaceDeltaRotation(Pose, BoneNeck01, FQuat::Slerp(FQuat::Identity, HeadTiltQ, 0.40));
			ApplyCompSpaceDeltaRotation(Pose, BoneHead, FQuat::Slerp(FQuat::Identity, HeadTiltQ, 0.60));
		}

		// The moving controls supply a wrist transform. Build the matching
		// anatomical axes from this skeleton so the palm wraps the grip
		// without relying on a fixed hand bone roll or a particular rig.
		if (ShipParams.bPalmFrames)
		{
			const auto FitPalm = [&Pose,&ShipParams](const bool bRight, const FName WristName, const FQuat& Goal,
				const float Weight, const float Reach)
			{
				const FCompactPoseBoneIndex Wrist = FindCompactBone(Pose, WristName);
				const FCompactPoseBoneIndex Index = FindCompactBone(Pose, bRight ? TEXT("index_01_r") : TEXT("index_01_l"));
				const FCompactPoseBoneIndex Middle = FindCompactBone(Pose, bRight ? TEXT("middle_01_r") : TEXT("middle_01_l"));
				const FCompactPoseBoneIndex Pinky = FindCompactBone(Pose, bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
				if (!Wrist.IsValid() || !Index.IsValid() || !Middle.IsValid() || !Pinky.IsValid() || Weight <= .01f)
				{
					return;
				}
				if (ShipParams.bTransfer)
				{
					// Clear any residual knuckle spread from the civilian
					// animation before measuring the padded glove.
					const auto Ring=FindCompactBone(Pose,bRight ? TEXT("ring_01_r") : TEXT("ring_01_l"));
					for (const auto Finger : {Index,Middle,Ring,Pinky})
					{
						if (!Finger.IsValid()) { continue; }
						const auto Base=Pose.GetParentBoneIndex(Finger);
						if (Base.IsValid() && Pose.GetParentBoneIndex(Base)==Wrist)
						{
							Pose[Base].SetRotation(FQuat::Slerp(Pose[Base].GetRotation(),Pose.GetRefPose(Base).GetRotation(),Weight));
						}
					}
				}
				const FTransform Root = GetBoneCompTransform(Pose, Wrist);
				const FVector Along = GetBoneCompTransform(Pose, Middle).GetLocation() - Root.GetLocation();
				const FVector Across = (GetBoneCompTransform(Pose, Pinky).GetLocation()
					- GetBoneCompTransform(Pose, Index).GetLocation()) * (bRight ? 1. : -1.);
				if (!FVector::CrossProduct(Along, Across).IsNearlyZero())
				{
					const FQuat Current = FRotationMatrix::MakeFromXY(Along, Across).ToQuat();
					const FQuat Fitted = (Goal * Current.Inverse() * Root.GetRotation()).GetNormalized();
					SetBoneCompRotation(Pose, Wrist, FQuat::Slerp(Root.GetRotation(), Fitted, Weight));
				}
				FHandFingerCurlSpec Grasp, Touch;
				BuildShipErgonomicFingerCurlSpec(bRight ? ESpaceErgonomicFingerGripPreset::HotasTriggerGrip
					: ESpaceErgonomicFingerGripPreset::ThrottlePalmGrip, Grasp);
				BuildShipErgonomicFingerCurlSpec(ESpaceErgonomicFingerGripPreset::MfdIndexPoint, Touch);
				// The moulded grips use different widths and taper at
				// each knuckle. The fitted thumb rides the cap even as
				// the column banks or the quadrant crosses a detent.
				const auto& Fit = wyvern::helm::Grip(bRight);
				const float Travel = static_cast<float>(bRight ? ShipParams.ThumbPress.Y : ShipParams.ThumbPress.X);
				const auto Stroke=wyvern::transfer::Panel(bRight,Reach);
				const float Point=ShipParams.bTransfer ? static_cast<float>(Stroke.Point) : Reach;
				for (int32 Joint = 0; Joint < 3; ++Joint)
				{
					if (Travel >= 0.f)
					{
						Grasp.ThumbDeg[Joint] = wyvern::helm::ThumbCurl(Fit, Joint, Travel);
						Grasp.IndexDeg[Joint] = Fit.Curl[1][Joint];
						Grasp.MiddleDeg[Joint] = Fit.Curl[2][Joint];
						Grasp.RingDeg[Joint] = Fit.Curl[3][Joint];
						Grasp.PinkyDeg[Joint] = Fit.Curl[4][Joint];
					}
					if (ShipParams.bTransfer)
					{
						const float Hold=ShipParams.GripAmount[bRight ? 1 : 0]*(1.f-static_cast<float>(Stroke.Open));
						float* Angles[]={Grasp.ThumbDeg,Grasp.IndexDeg,Grasp.MiddleDeg,Grasp.RingDeg,Grasp.PinkyDeg};
						for (int32 Digit=0; Digit<5; ++Digit)
						{
							float& Angle=Angles[Digit][Joint];
							if (Joint==0) { Angle+=wyvern::transfer::GloveAllowance(bRight,Digit); }
							Angle=FMath::Lerp(wyvern::transfer::CushionCurl[Digit][Joint],Angle,Hold);
						}
					}
					Grasp.ThumbDeg[Joint] = FMath::Lerp(Grasp.ThumbDeg[Joint], Touch.ThumbDeg[Joint], Point);
					Grasp.IndexDeg[Joint] = FMath::Lerp(Grasp.IndexDeg[Joint], Touch.IndexDeg[Joint], Point);
					Grasp.MiddleDeg[Joint] = FMath::Lerp(Grasp.MiddleDeg[Joint], Touch.MiddleDeg[Joint], Point);
					Grasp.RingDeg[Joint] = FMath::Lerp(Grasp.RingDeg[Joint], Touch.RingDeg[Joint], Point);
					Grasp.PinkyDeg[Joint] = FMath::Lerp(Grasp.PinkyDeg[Joint], Touch.PinkyDeg[Joint], Point);
				}
				ApplyOneHandFingerCurl(Pose, bRight, Grasp, ShipParams.bTransfer ? Weight : Weight * ShipParams.GripAmount[bRight ? 1 : 0]);
				// The reference fingers already curl. Extend along the actual
				// knuckle chain, preserving each bone's length and axial twist.
				const double Extend = FMath::SmoothStep(.32f, .94f, Reach) * Weight;
				if (Extend <= .001) { return; }
				const FCompactPoseBoneIndex Bend = FindCompactBone(Pose, bRight ? TEXT("index_02_r") : TEXT("index_02_l"));
				const FCompactPoseBoneIndex End = FindCompactBone(Pose, bRight ? TEXT("index_03_r") : TEXT("index_03_l"));
				if (!Bend.IsValid() || !End.IsValid()) { return; }
				const auto Span = wyvern::helm::ContactFromWristCm(bRight);
				const FVector Pad = Root.GetLocation() + Goal.RotateVector(FVector(Span.x, Span.y, Span.z));
				const auto ExtendJoint = [&](const FCompactPoseBoneIndex Proximal, const FCompactPoseBoneIndex Distal, double Rise)
				{
					const FTransform Base = GetBoneCompTransform(Pose, Proximal);
					const FVector Bone = GetBoneCompTransform(Pose, Distal).GetLocation() - Base.GetLocation();
					const FVector Desired = Pad + Goal.GetUpVector()*Rise - Base.GetLocation();
					if (Bone.IsNearlyZero() || Desired.IsNearlyZero()) { return; }
					const FQuat Align = FQuat::FindBetweenNormals(Bone.GetSafeNormal(), Desired.GetSafeNormal());
					const FQuat Shift = FQuat::Slerp(FQuat::Identity, Align, Extend);
					SetBoneCompRotation(Pose, Proximal, (Shift * Base.GetRotation()).GetNormalized());
				};
				ExtendJoint(Index, Bend, .32);
				ExtendJoint(Bend, End, 0.);
			};
			FitPalm(true, BoneHandR, ShipParams.RightHandRotComp, ShipParams.RightHandWeight, ShipParams.RightReach);
			FitPalm(false, BoneHandL, ShipParams.LeftHandRotComp, ShipParams.LeftHandWeight, ShipParams.LeftReach);
			return;
		}

		// 6. Calibrated per-hand finger grip presets (HOTAS trigger, throttle palm, MFD index point, ladder rung, etc.).
		FHandFingerCurlSpec ShipRightCurl;
		if (BuildShipErgonomicFingerCurlSpec(ShipParams.RightHandGripPreset, ShipRightCurl))
		{
			ApplyOneHandFingerCurl(Pose, /*bRightHand=*/true, ShipRightCurl, FMath::Max(ShipParams.RightHandWeight, 0.75f));
		}
		FHandFingerCurlSpec ShipLeftCurl;
		if (BuildShipErgonomicFingerCurlSpec(ShipParams.LeftHandGripPreset, ShipLeftCurl))
		{
			ApplyOneHandFingerCurl(Pose, /*bRightHand=*/false, ShipLeftCurl, FMath::Max(ShipParams.LeftHandWeight, 0.75f));
		}
	}

	/**
	 * AAA Upgrade 2B: Procedural 5-Archetype Finger Grip Curl Solver.
	 * Drives thumb_01..03, index_01..03, middle_01..03, ring_01..03, pinky_01..03 on right hand
	 * (and left hand for rifle foregrip, pistol Weaver support, and two-handed cargo crate carry).
	 * Computes the exact anatomical palm-inward hinge axis from the live hand bones so fingers
	 * NEVER twist, invert, or double-curl across any MetaHuman skeleton or retargeted clip.
	 */
	void ApplyHeldPropFingerCurl(
		FCompactPose& Pose,
		const FSmartObjectPoseParams& Params,
		float& InOutRightGripAlpha,
		float& InOutLeftGripAlpha,
		const float DeltaSeconds)
	{
		if (!Params.bMetaHumanActive || Params.bShipErgonomicActive || Params.FieldKit.Active)
		{
			if (Params.bShipErgonomicActive)
			{
				InOutRightGripAlpha = 0.0f;
				InOutLeftGripAlpha = 0.0f;
			}
			return;
		}

		bool bWantRight = false;
		bool bWantLeft = false;
		const EFingerGripArchetype Archetype = ResolveFingerGripArchetype(Params, bWantRight, bWantLeft);

		// Real retargeted Epic Lyra Rifle/Pistol mocap clips already carry clean anatomical finger poses.
		// Never overwrite them from RefPose (preserves natural Lyra pistol Weaver & rifle trigger/foregrip fingers;
		// procedural finger curl remains active for cups, datapads, cargo crates, and non-mocap fallbacks).
		if (Params.bHasArmedMocapBase
			&& (Archetype == EFingerGripArchetype::RifleTriggerAndForegrip
				|| Archetype == EFingerGripArchetype::PistolWeaver))
		{
			InOutRightGripAlpha = 0.0f;
			InOutLeftGripAlpha = 0.0f;
			return;
		}

		const float SafeDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
		InOutRightGripAlpha = FMath::FInterpTo(InOutRightGripAlpha, bWantRight ? 1.0f : 0.0f, SafeDt, 12.0f);
		InOutLeftGripAlpha = FMath::FInterpTo(InOutLeftGripAlpha, bWantLeft ? 1.0f : 0.0f, SafeDt, 12.0f);

		if (Archetype == EFingerGripArchetype::None || (InOutRightGripAlpha <= 0.01f && InOutLeftGripAlpha <= 0.01f))
		{
			return;
		}

		FHandFingerCurlSpec RightSpec;
		FHandFingerCurlSpec LeftSpec;

		switch (Archetype)
		{
		case EFingerGripArchetype::RifleTriggerAndForegrip:
			// Right hand: firm pistol grip wrap + curved trigger finger
			RightSpec = FHandFingerCurlSpec{
				{24.f, 18.f, 14.f},
				{22.f, 32.f, 18.f},
				{48.f, 56.f, 34.f},
				{52.f, 58.f, 36.f},
				{55.f, 58.f, 36.f},
			};
			// Left hand: firm C-clamp / cradle wrap hugging the 4 cm forward rifle handguard
			LeftSpec = FHandFingerCurlSpec{
				{24.f, 18.f, 12.f},
				{44.f, 52.f, 30.f},
				{48.f, 56.f, 32.f},
				{50.f, 56.f, 34.f},
				{52.f, 54.f, 32.f},
			};
			break;

		case EFingerGripArchetype::PistolWeaver:
			// Right hand: wrapped firmly on pistol grip, high thumb along slide frame
			RightSpec = FHandFingerCurlSpec{
				{16.f, 12.f,  8.f},
				{20.f, 30.f, 16.f},
				{52.f, 58.f, 36.f},
				{56.f, 60.f, 38.f},
				{58.f, 60.f, 38.f},
			};
			// Left hand: Weaver support cupped around right knuckles
			LeftSpec = FHandFingerCurlSpec{
				{14.f, 10.f,  6.f},
				{46.f, 52.f, 32.f},
				{48.f, 54.f, 34.f},
				{50.f, 54.f, 34.f},
				{52.f, 54.f, 34.f},
			};
			break;

		case EFingerGripArchetype::CylinderCup:
			// Natural curved cylinder wrap (~8-9 cm cup/mug/wrench/scanner)
			RightSpec = FHandFingerCurlSpec{
				{26.f, 20.f, 14.f},
				{36.f, 40.f, 26.f},
				{40.f, 44.f, 28.f},
				{42.f, 46.f, 30.f},
				{44.f, 46.f, 30.f},
			};
			break;

		case EFingerGripArchetype::FlatDatapad:
			// Flat pinch/cradle palm & opposing thumb across tablet/clipboard/bowl rim
			RightSpec = FHandFingerCurlSpec{
				{28.f, 16.f, 10.f},
				{16.f, 22.f, 18.f},
				{18.f, 24.f, 20.f},
				{22.f, 26.f, 22.f},
				{26.f, 28.f, 22.f},
			};
			break;

		case EFingerGripArchetype::CratePalms:
			// Open cupped palms gripping cargo crate sides on BOTH hands
			RightSpec = FHandFingerCurlSpec{
				{12.f, 10.f,  8.f},
				{18.f, 20.f, 14.f},
				{20.f, 22.f, 16.f},
				{22.f, 24.f, 16.f},
				{24.f, 26.f, 18.f},
			};
			LeftSpec = RightSpec;
			break;

		default:
			return;
		}

		ApplyOneHandFingerCurl(Pose, /*bRightHand=*/true, RightSpec, InOutRightGripAlpha);
		ApplyOneHandFingerCurl(Pose, /*bRightHand=*/false, LeftSpec, InOutLeftGripAlpha);
	}

	/**
	 * AAA Upgrade 3A: Upper-Body Bone-Masked Layered Blending.
	 * Blends an active upper-body overlay clip (Reload, Equip, Armed Melee, HitReact, Conversational Gesture)
	 * strictly above spine_01 / spine_02 (spine_01=0.35, spine_02=0.70, spine_03+/clavicles/arms/neck/head=1.0)
	 * so players & NPCs can reload, equip, react to hits, and gesture while walking, running, or crouching.
	 */
	void ApplyUpperBodyBoneMaskedLayer(
		FCompactPose& BasePose,
		const FBlendedCurve& BaseCurve,
		const USpaceAnimInstance::FSample& UpperSample)
	{
		const float LayerWeight = FMath::Clamp(UpperSample.Weight, 0.0f, 1.0f);
		if (!UpperSample.Clip || LayerWeight <= 1.0e-3f)
		{
			return;
		}
		const FBoneContainer& Bones = BasePose.GetBoneContainer();
		if (!Bones.IsValid() || !IsClipCompatible(UpperSample.Clip, Bones))
		{
			return;
		}

		FCompactPose UpperPose;
		FBlendedCurve UpperCurve;
		UE::Anim::FStackAttributeContainer UpperAttributes;
		UpperPose.SetBoneContainer(&Bones);
		UpperPose.ResetToRefPose();
		UpperCurve.InitFrom(BaseCurve);
		FAnimationPoseData UpperData(UpperPose, UpperCurve, UpperAttributes);
		UpperSample.Clip->GetAnimationPose(UpperData, FAnimExtractContext(static_cast<double>(UpperSample.Time), true));
		UpperPose.NormalizeRotations();

		const int32 NumBones = BasePose.GetNumBones();
		if (NumBones <= 0 || UpperPose.GetNumBones() != NumBones)
		{
			return;
		}

		static const FName BoneRoot(TEXT("root"));
		static const FName BonePelvis(TEXT("pelvis"));
		static const FName BoneThighL(TEXT("thigh_l"));
		static const FName BoneThighR(TEXT("thigh_r"));
		static const FName BoneSpine01(TEXT("spine_01"));
		static const FName BoneSpine02(TEXT("spine_02"));
		static const FName BoneSpine03(TEXT("spine_03"));
		static const FName BoneSpine04(TEXT("spine_04"));
		static const FName BoneSpine05(TEXT("spine_05"));
		static const FName BoneClavL(TEXT("clavicle_l"));
		static const FName BoneClavR(TEXT("clavicle_r"));
		static const FName BoneNeck01(TEXT("neck_01"));
		static const FName BoneHead(TEXT("head"));

		const FCompactPoseBoneIndex IdxRoot = FindCompactBone(BasePose, BoneRoot);
		const FCompactPoseBoneIndex IdxPelvis = FindCompactBone(BasePose, BonePelvis);
		const FCompactPoseBoneIndex IdxThighL = FindCompactBone(BasePose, BoneThighL);
		const FCompactPoseBoneIndex IdxThighR = FindCompactBone(BasePose, BoneThighR);
		const FCompactPoseBoneIndex IdxSpine01 = FindCompactBone(BasePose, BoneSpine01);
		const FCompactPoseBoneIndex IdxSpine02 = FindCompactBone(BasePose, BoneSpine02);
		const FCompactPoseBoneIndex IdxSpine03 = FindCompactBone(BasePose, BoneSpine03);
		const FCompactPoseBoneIndex IdxSpine04 = FindCompactBone(BasePose, BoneSpine04);
		const FCompactPoseBoneIndex IdxSpine05 = FindCompactBone(BasePose, BoneSpine05);
		const FCompactPoseBoneIndex IdxClavL = FindCompactBone(BasePose, BoneClavL);
		const FCompactPoseBoneIndex IdxClavR = FindCompactBone(BasePose, BoneClavR);
		const FCompactPoseBoneIndex IdxNeck01 = FindCompactBone(BasePose, BoneNeck01);
		const FCompactPoseBoneIndex IdxHead = FindCompactBone(BasePose, BoneHead);

		using SpaceSpeech::EHands;
		const float LeftArm = SpaceSpeech::LeftArm(UpperSample.Hands, LayerWeight);
		const float Spine = UpperSample.Hands == EHands::Left ? .36f :
			(UpperSample.Hands == EHands::Both || UpperSample.Hands == EHands::Right ? .20f : .29f);
		// Single O(N) topological pass (in FCompactPose parent index is strictly < child index).
		TArray<float, TInlineAllocator<160>> BoneMasks;
		BoneMasks.SetNumZeroed(NumBones);

		for (int32 i = 0; i < NumBones; ++i)
		{
			const FCompactPoseBoneIndex BoneIdx(i);
			const FCompactPoseBoneIndex ParentIdx = BasePose.GetParentBoneIndex(BoneIdx);
			float Mask = (ParentIdx.IsValid() && ParentIdx.GetInt() < i) ? BoneMasks[ParentIdx.GetInt()] : 0.0f;

			if (BoneIdx == IdxRoot || BoneIdx == IdxPelvis || BoneIdx == IdxThighL || BoneIdx == IdxThighR)
			{
				Mask = 0.0f;
			}
			else if (BoneIdx == IdxSpine01)
			{
				Mask = 0.35f;
			}
			else if (BoneIdx == IdxSpine02)
			{
				Mask = 0.70f;
			}
			else if (BoneIdx == IdxSpine03 || BoneIdx == IdxSpine04 || BoneIdx == IdxSpine05
				|| BoneIdx == IdxClavL || BoneIdx == IdxClavR || BoneIdx == IdxNeck01 || BoneIdx == IdxHead)
			{
				Mask = 1.0f;
			}

			// The conversation clips are captured facing a partner at the
			// bench. Keep their arm phrasing, but leave eye contact and the
			// motion of the head to the actual speaker and listener.
			if (UpperSample.bSpeakingGesture)
			{
				if (BoneIdx == IdxNeck01 || BoneIdx == IdxHead) { Mask = 0.f; }
				else if (BoneIdx == IdxClavL) { Mask = LeftArm; }
				else if (BoneIdx == IdxClavR && UpperSample.Hands == EHands::Left) { Mask = 0.f; }
				else if (BoneIdx == IdxSpine01 || BoneIdx == IdxSpine02 || BoneIdx == IdxSpine03
					|| BoneIdx == IdxSpine04 || BoneIdx == IdxSpine05) { Mask *= Spine; }
			}
			BoneMasks[i] = Mask;
			const float EffectiveW = Mask * LayerWeight;
			if (EffectiveW > 1.0e-4f)
			{
				const FQuat BlendedRot = FQuat::Slerp(
					BasePose[BoneIdx].GetRotation(),
					UpperPose[BoneIdx].GetRotation(),
					static_cast<double>(EffectiveW)).GetNormalized();
				BasePose[BoneIdx].SetRotation(BlendedRot);
			}
		}
		if (UpperSample.bSpeakingGesture && UpperSample.GestureLift > 0.f)
		{
			const FQuat Arc(FVector::ForwardVector, UpperSample.GestureLift * LayerWeight);
			static const FName UpperL(TEXT("upperarm_l"));
			static const FName UpperR(TEXT("upperarm_r"));
			if (LeftArm > 0.f)
			{
				ApplyCompSpaceDeltaRotation(BasePose, UpperL, FQuat::Slerp(FQuat::Identity, Arc, LeftArm));
			}
			else if (UpperSample.Hands == EHands::Right)
			{
				// The right-hand take turns the trunk across the hanging wrist.
				// Let that shoulder float forward just enough to clear the thigh.
				ApplyCompSpaceDeltaRotation(BasePose, UpperL, FQuat(FVector::ForwardVector, .046f * LayerWeight));
			}
			if (UpperSample.Hands != EHands::Left)
			{
				const FQuat Sweep(FVector::UpVector, UpperSample.GestureSweep * LayerWeight);
				ApplyCompSpaceDeltaRotation(BasePose, UpperR, Sweep * Arc);
			}
		}
	}

	/** Active pose evaluation branch used for 0.20s SmoothStep pose-snapshot mode crossfades. */
	enum class ESpacePoseBranch : uint8
	{
		None = 0,
		MotionMatching,
		Seated,
		Cover,
		CQC,
		Air,
		Traversal,
		ShipErgonomic,
		Death,
		FallbackLocomotion,
	};

	const SpaceGait::FCycle* MeasuredCycle(const UAnimSequence* Sequence)
	{
		static const TMap<FName, SpaceGait::FCycle> Table =
		{
#include "SpaceStrideLibrary.inl"
		};
		return Sequence ? Table.Find(Sequence->GetFName()) : nullptr;
	}

	// Adjacent clips share a physical stride clock regardless of their
	// playback lengths, initial support foot or number of recorded cycles.
	struct FGaitLane
	{
		const UAnimSequence* A = nullptr;
		const UAnimSequence* B = nullptr;
		SpaceGait::FCycle First;
		SpaceGait::FCycle Second;
		SpaceGait::FArc Mix = { 0., 160. };
		const UAnimSequence* Variation = nullptr;
		const SpaceGait::FCycle* Cycle = nullptr;
		double VariationShare = 0.;
		bool bVaryFirst = false;

		FGaitLane(const UAnimSequence* const* Gait, double Angle, double NominalSpeed)
		{
			const double Octant = FMath::Fmod(Angle / (UE_DOUBLE_PI / 4.) + 8., 8.);
			int32 I = FMath::FloorToInt32(Octant) & 7;
			int32 J = (I + 1) & 7;
			const int32 Diagonal = I | 1;
			// Four-way sets duplicate a cardinal in the diagonal slots.
			// Always blend across the full quadrant for these sets.
			if (!Gait[Diagonal] || Gait[Diagonal] == Gait[Diagonal-1] || Gait[Diagonal] == Gait[(Diagonal+1)&7])
			{
				I = Diagonal-1;
				J = (Diagonal+1)&7;
			}
			A = Gait[I] ? Gait[I] : Gait[J];
			B = Gait[J] ? Gait[J] : A;
			if (A == nullptr) { return; }
			const auto Profile = [NominalSpeed](const UAnimSequence* Seq, int32 Slot)
			{
				if (const auto* Found = MeasuredCycle(Seq)) { return *Found; }
				return SpaceGait::FCycle{ 1, FMath::Max(60., Seq->GetPlayLength() * NominalSpeed),
					0., Slot * (UE_DOUBLE_PI / 4.) };
			};
			First = Profile(A, I);
			Second = Profile(B, J);
			Mix = A == B ? SpaceGait::FArc{0., First.Distance} : SpaceGait::Interpolate(First, Second, Angle);
		}

		// A resident's longer stride participates in the same directional
		// solve as every diagonal. Keep both takes on the same support foot
		// during the brief transfer to or from grade locomotion.
		double VaryForward(const UAnimSequence* Original,const UAnimSequence* Other,double Share,double Angle)
		{
			if (!Original || !Other || Other==Original || (A!=Original && B!=Original)) { return 0.; }
			Cycle=MeasuredCycle(Other);
			if (!Cycle) { return 0.; }
			bVaryFirst=A==Original;
			auto& Forward=bVaryFirst ? First : Second;
			Forward.Distance=FMath::Lerp(Forward.Distance,Cycle->Distance,Share);
			Forward.Heading=FMath::Lerp(Forward.Heading,Cycle->Heading,Share);
			Mix=A==B ? SpaceGait::FArc{0.,First.Distance} : SpaceGait::Interpolate(First,Second,Angle);
			Variation=Other;
			VariationShare=Share*(bVaryFirst ? 1.-Mix.WeightB : Mix.WeightB);
			return VariationShare;
		}

		void Add(TArray<USpaceAnimInstance::FSample>& Samples, double Step, float Weight) const
		{
			if (!A || Weight <= 1.e-4f) { return; }
			float ShareB = static_cast<float>(Mix.WeightB) * Weight;
			float ShareA = Weight - ShareB;
			if (Variation && VariationShare>0.)
			{
				const float Share=static_cast<float>(VariationShare)*Weight;
				if (Share>1.e-4f)
				{
					Samples.Add({Variation,static_cast<float>(Cycle->NormalTime(Step)*Variation->GetPlayLength()),Share});
					(bVaryFirst ? ShareA : ShareB)-=Share;
				}
			}
			if (ShareA > 1.e-4f)
			{
				Samples.Add({A, static_cast<float>(First.NormalTime(Step) * A->GetPlayLength()), ShareA});
			}
			if (ShareB > 1.e-4f)
			{
				Samples.Add({B, static_cast<float>(Second.NormalTime(Step) * B->GetPlayLength()), ShareB});
			}
		}
	};

	/**
	 * Strict weapon-stance & posture guard for PoseSearch Motion Matching results.
	 * Shared armed databases (e.g. PSD_Armed_Rifle_LowReady / PSD_Armed_Rifle_ADS) mix Rifle, Pistol,
	 * Shotgun, Crouch, Pivot, and Reload clips. Rejecting mismatched clips here guarantees clean
	 * fallback into verified BindWeaponStance() 8-way Set.Walk / Set.Jog / Set.Idle clips.
	 */
	bool IsMotionMatchedClipAllowedForState(
		const UAnimSequence* Clip,
		const FSmartObjectPoseParams& Params,
		const FVector2D& InDesiredVelLocalCm)
	{
		if (!Clip)
		{
			return false;
		}
		const FString ClipName = Clip->GetName();

		// Always reject traversal, action-montage, additive, and override clips as continuous locomotion bases.
		static const TCHAR* DisallowedTraversalOrActionTokens[] = {
			TEXT("Prone"),
			TEXT("Slide"),
			TEXT("Mantle"),
			TEXT("Jump"),
			TEXT("Fall"),
			TEXT("Land"),
			TEXT("Reload"),
			TEXT("Equip"),
			TEXT("Unequip"),
			TEXT("HitReact"),
			TEXT("Melee"),
			TEXT("OverridePose"),
			TEXT("Emote"),
			TEXT("DryFire"),
			TEXT("Recoil"),
			TEXT("Gesture"),
			TEXT("Interact"),
			TEXT("_Entry"),
			TEXT("_Exit"),
			TEXT("Additive"),
			TEXT("_AO_"),
		};
		for (const TCHAR* Token : DisallowedTraversalOrActionTokens)
		{
			if (ClipName.Contains(Token, ESearchCase::IgnoreCase))
			{
				return false;
			}
		}

		// Posture guard: standing upright (!bWantsCrouch and not in low cover) must never play Crouch/Kneel clips.
		const bool bWantsCrouch = Params.CombatEval.bIsLowCover
			|| Params.Overlay == ESpaceLocomotionOverlay::CombatCoverLow
			|| Params.bHasCrouchMocapBase;
		if (bWantsCrouch && !ClipName.Contains(TEXT("Crouch")) && !ClipName.Contains(TEXT("Kneel")))
		{
			return false;
		}
		if (!bWantsCrouch)
		{
			if (ClipName.Contains(TEXT("Crouch"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Kneel"), ESearchCase::IgnoreCase))
			{
				return false;
			}
		}

		// Strict weapon-stance guard: keep Rifle, Pistol, and Unarmed poses 100% isolated.
		const bool bArmedStance = (Params.EffectiveStance == ESpaceStance::Rifle
			|| Params.EffectiveStance == ESpaceStance::Pistol);
		if (Params.EffectiveStance == ESpaceStance::Rifle)
		{
			if (ClipName.Contains(TEXT("Pistol"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Shotgun"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Unarmed"), ESearchCase::IgnoreCase)
				|| !ClipName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase))
			{
				return false;
			}
		}
		else if (Params.EffectiveStance == ESpaceStance::Pistol)
		{
			if (ClipName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Shotgun"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Unarmed"), ESearchCase::IgnoreCase)
				|| !ClipName.Contains(TEXT("Pistol"), ESearchCase::IgnoreCase))
			{
				return false;
			}
		}
		else
		{
			if (ClipName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Pistol"), ESearchCase::IgnoreCase)
				|| ClipName.Contains(TEXT("Shotgun"), ESearchCase::IgnoreCase))
			{
				return false;
			}
		}

		// Universal grounded locomotion gait & transition hygiene (both Unarmed and Armed):
		// reject GASP/Lyra Pivot/Start/Stop/Turn/Jump/Traversal clips that carry large pelvis XY/Z
		// root-motion shifts and cause 3P character snapping/jumping inside the capsule.
		if (ClipName.Contains(TEXT("Pivot"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Start"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Stop"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("TurnLeft"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("TurnRight"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("TurnInPlace"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Jump"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Fall"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Land"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Vault"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Mantle"), ESearchCase::IgnoreCase)
			|| ClipName.Contains(TEXT("Hurdle"), ESearchCase::IgnoreCase))
		{
			return false;
		}

		const double EffectiveSpeedCm = FMath::Max(
			static_cast<double>(Params.GroundSpeedCm),
			InDesiredVelLocalCm.Size());
		// PoseSearch can return excellent pose matches on a one-shot clip.
		// Only a travelling cycle can supply a continuous walking base.
		const bool bWalkCycle = ClipName.Contains(TEXT("Walk")) || ClipName.Contains(TEXT("Strafe"))
			|| (bWantsCrouch && ClipName.Contains(TEXT("Crouch_Loop_")));
		const bool bRunCycle = ClipName.Contains(TEXT("Run")) || ClipName.Contains(TEXT("Jog"));
		const bool bSprintCycle = ClipName.Contains(TEXT("Sprint"));
		if (EffectiveSpeedCm >= 15. && !bWalkCycle && !bRunCycle && !bSprintCycle) { return false; }
		if (EffectiveSpeedCm > 370. && bWalkCycle) { return false; }
		if (EffectiveSpeedCm < 330. && bSprintCycle) { return false; }
		if (EffectiveSpeedCm < 15.)
		{
			// Idle breaks are timed by the social layer. Picking one from
			// the travel search can snap into a stretch on the last step.
			return !bWalkCycle && !bRunCycle && !bSprintCycle && !ClipName.Contains(TEXT("Break"));
		}
		if (const auto* Gait = MeasuredCycle(Clip))
		{
			const double Ratio = EffectiveSpeedCm / FMath::Max(1., Gait->Speed(Clip->GetPlayLength()));
			if (Ratio < .68 || Ratio > 1.39) { return false; }
		}
		if (ClipName.Contains(TEXT("Idle")) || (bArmedStance && bRunCycle && EffectiveSpeedCm < 240.)) { return false; }

		if (InDesiredVelLocalCm.SizeSquared() > 30.*30.)
		{
			// Signed local axes of GASP and Lyra cycles. Both left-foot and
			// right-foot leads (e.g. RL and RR) travel to the same side.
			FString Tag = ClipName;
			Tag.RemoveFromEnd(TEXT("_offset"));
			FVector2D Dir = FVector2D::ZeroVector;
			if (Tag.EndsWith(TEXT("_FR")) || Tag.EndsWith(TEXT("_Fwd_Right"))) { Dir = {1.,1.}; }
			else if (Tag.EndsWith(TEXT("_FL")) || Tag.EndsWith(TEXT("_Fwd_Left"))) { Dir = {1.,-1.}; }
			else if (Tag.EndsWith(TEXT("_BR")) || Tag.EndsWith(TEXT("_Bwd_Right"))) { Dir = {-1.,1.}; }
			else if (Tag.EndsWith(TEXT("_BL")) || Tag.EndsWith(TEXT("_Bwd_Left"))) { Dir = {-1.,-1.}; }
			else if (Tag.EndsWith(TEXT("_RR")) || Tag.EndsWith(TEXT("_RL")) || Tag.EndsWith(TEXT("_Right")) || Tag.EndsWith(TEXT("_R"))) { Dir = {0.,1.}; }
			else if (Tag.EndsWith(TEXT("_LL")) || Tag.EndsWith(TEXT("_LR")) || Tag.EndsWith(TEXT("_Left")) || Tag.EndsWith(TEXT("_L"))) { Dir = {0.,-1.}; }
			else if (Tag.EndsWith(TEXT("_B")) || Tag.EndsWith(TEXT("_Bwd"))) { Dir = {-1.,0.}; }
			else if (Tag.EndsWith(TEXT("_F")) || Tag.EndsWith(TEXT("_Fwd")) || Tag.Contains(TEXT("LookAtPOI"))) { Dir = {1.,0.}; }
			if (!Dir.IsNearlyZero()
				&& FVector2D::DotProduct(Dir.GetSafeNormal(), InDesiredVelLocalCm.GetSafeNormal()) < .80) { return false; }
		}

		return true;
	}

	float GaitPlayRate(const UAnimSequence& Clip, const float Speed)
	{
		if (const auto* Motion = MeasuredCycle(&Clip))
		{
			return static_cast<float>(SpaceGait::PlaybackRate(Speed, Motion->Speed(Clip.GetPlayLength())));
		}
		const FString Label = Clip.GetName();
		double SourceSpeed = 0.;
		if (Label.Contains(TEXT("Sprint"))) { SourceSpeed = 604.; }
		else if (Label.Contains(TEXT("Run")) || Label.Contains(TEXT("Jog"))) { SourceSpeed = JogClipSpeed * 100.; }
		else if (Label.Contains(TEXT("Walk")) || Label.Contains(TEXT("Crouch_Loop_")))
		{
			SourceSpeed = Label.Contains(TEXT("Crouch")) ? 126. : WalkClipSpeed * 100.;
		}
		return static_cast<float>(SpaceGait::PlaybackRate(Speed, SourceSpeed));
	}

	struct FSpaceAnimProxy : public FAnimInstanceProxy
	{
		struct FPilotTravel
		{
			SpacePlayerStride::FState State;
			SpacePlayerStride::FFrame Frame;
			SpaceGait::FStrideBlend Blend;
			FPilotGround Footing;
			SpaceGround::FGrade Grade;
			FVector PreviousFacing = FVector::ZeroVector;
			FVector PreviousOrigin = FVector::ZeroVector;
			TWeakObjectPtr<const ASpaceShip> Deck;
			bool bGrounded = false;
		};
		FPilotTravel PilotTravel;
		SpacePlayerCrouch::FChange Crouch;

		// Character::Tick supplies input before CharacterMovement. The body
		// component ticks after it. Read travel here on the game thread so
		// the capsule, foot contacts and sampled pose describe the same move.
		bool ReadPilotTravel(USpaceAnimInstance& Owner, double Dt, const FVector& Up)
		{
			const ASpaceCharacter* Walker = Cast<ASpaceCharacter>(Owner.GetOwningActor());
			const UCharacterMovementComponent* Movement = Walker ? Walker->GetCharacterMovement() : nullptr;
			if (!Movement || !bMetaHumanActive || bTraversalActiveProxy || ShipErgonomicProxy.bActive
				|| bInSmartObject || bIsDeadProxy || Ride.bOn || SmartParams.CombatEval.bCombatOrCarryActive
				|| Owner.GetEffectiveStance() != ESpaceStance::Unarmed || Owner.HasMeleeMocapBase()
				|| !(Movement->IsMovingOnGround() || Movement->IsFalling()) || Dt <= 0.)
			{
				PilotTravel = {};
				return false;
			}
			const FVector2D VelocityCm = USpaceAnimInstance::ProjectVelocityToPlanetTangent(
				Walker->GetVelocity(),Walker->GetActorForwardVector(),Up);
			Owner.GroundVelocity = VelocityCm*.01;
			Owner.Bridge.DesiredGroundVelLocalCm = VelocityCm;
			Owner.bInAir = Movement->IsFalling();

			const FTransform& Support = SmartParams.MeshInSupport;
			const ASpaceShip* Deck = Walker->IsAboard() ? Walker->ShipOf() : nullptr;
			const FVector Facing = Support.GetUnitAxis(EAxis::Y);
			const FVector& Prev = PilotTravel.PreviousFacing;
			const FVector Step = Support.InverseTransformVectorNoScale(Support.GetLocation() - PilotTravel.PreviousOrigin);
			const double Speed = VelocityCm.Size();
			static const bool bStableFooting = !FParse::Param(FCommandLine::Get(),TEXT("LegacyFooting"));
			const bool bSameSurface = PilotTravel.bGrounded && !Owner.bInAir && PilotTravel.Deck.Get()==Deck;
			const double StepDt = bStableFooting && bSameSurface
				? SpaceGround::ContactTime(Dt,Step.Size2D(),Speed,Step.Z,Prev.Dot(Facing)) : Dt;
			const bool bContinuous = bSameSurface && StepDt<.102 && Step.Size2D()<StepDt*1020.+2. && FMath::Abs(Step.Z)<65.;
			if (!bContinuous) { PilotTravel.State = {}; }
			if (bContinuous && StepDt!=Dt && SmartParams.ContactDeltaSeconds>0.) { SmartParams.ContactDeltaSeconds = StepDt; }
			PilotTravel.Frame = { StepDt, bContinuous ? Step.Size2D() : Dt*Speed,
				bContinuous ? FMath::Atan2((Prev ^ Facing).Dot(Support.GetUnitAxis(EAxis::Z)), Prev.Dot(Facing)) : 0.,
				Speed, Movement->MaxWalkSpeed, Speed > 1. ? VelocityCm.X/Speed : 1.,
				!Movement->GetCurrentAcceleration().IsNearlyZero(1.) };
			PilotTravel.PreviousFacing = Facing;
			PilotTravel.PreviousOrigin = Support.GetLocation();
			PilotTravel.Deck = Deck;
			PilotTravel.bGrounded = !Owner.bInAir;
			SmartParams.bPlayerStride = true;
			static const bool bLegacyBraking = FParse::Param(FCommandLine::Get(),TEXT("LegacyBraking"));
			SmartParams.bReturnToRest = !bLegacyBraking && !Owner.bInAir;
			if (!bContinuous) { PilotTravel.Grade = {}; }
			const USkeletalMeshComponent* Mesh = Owner.GetSkelMeshComponent();
			if (Mesh && PilotTravel.bGrounded && Owner.Bridge.LayerSpec.bAllowFootLockIK)
			{
				TRACE_CPUPROFILER_EVENT_SCOPE(SpacePlayerFooting);
				const SpaceGround::FFlight Flight = bStableFooting && bContinuous && FMath::Abs(PilotTravel.Frame.Yaw)<.07
					? PilotTravel.Footing.Surface.ContinueFlight(Step.X,Step.Y) : SpaceGround::FFlight{};
				PilotTravel.Footing.bStable = bStableFooting;
				PilotTravel.Footing.bForward = PilotTravel.Frame.Forward>.86;
				PilotTravel.Footing.Sample(*Walker,Mesh->GetComponentTransform(),Flight);
				const auto& Ground = PilotTravel.Footing.Surface;
				SmartParams.bLevelWalk = SmartParams.bMeasureToeSpeed && bContinuous
					&& PilotTravel.Frame.Forward>.91 && Speed>60. && FMath::Abs(PilotTravel.Frame.Yaw)<.067
					&& (!Ground.Valid || (!Ground.Stairs() && FMath::Abs(Ground.MotionGrade())<.12));
				if (Ground.Valid)
				{
					const double Across = Ground.Stairs() ? -Ground.Edges[0].Lateral*Ground.MotionGrade()
						: Ground.Samples[SpaceGround::FProfile::Radius].XGrade;
					Owner.FootingFrame = GFrameCounter;
					Owner.FootingCenterCm = Ground.Center;
					Owner.FootingRiseCmPerSec = Ground.MotionGrade()*VelocityCm.X-Across*VelocityCm.Y;
				}
				PilotTravel.Grade.Advance(PilotTravel.Footing.Surface,StepDt,PilotTravel.Frame.Forward,Speed);
				PilotTravel.Footing.Source = {};
				if (PilotTravel.Footing.Surface.Valid || PilotTravel.Grade.Blend!=0.)
				{
					SmartParams.Ground = &PilotTravel.Footing;
				}
			}
			else { PilotTravel.Grade = {}; PilotTravel.Footing = {}; }
			return true;
		}

		SpaceResidentStride::FSurvey ResidentSurvey;
		SpaceResidentStride::FMotion ResidentMotion;
		SpaceResidentStride::FWalk ResidentWalk;
		uint64 LastResidentFrame = 0;

		// A pedestrian's capsule is advanced directly by the route, not by
		// CharacterMovement. Read the resulting path in scaled body space.
		// Keep the rest of the locomotion stack (including the late ankle,
		// support and balance solves) identical to the local character.
		bool ReadResidentTravel(USpaceAnimInstance& Owner,double Dt,FVector2D& Velocity)
		{
			const ASpaceNpc* Walker = Cast<ASpaceNpc>(Owner.GetOwningActor());
			const USkeletalMeshComponent* Mesh = Owner.GetSkelMeshComponent();
			const bool bFollowing = PilotTravel.bGrounded && LastResidentFrame+1==GFrameCounter;
			if (!Walker || !Mesh || Owner.Bridge.ViewerDistanceCm>(bFollowing ? 1620.f : 1280.f)
				|| !bMetaHumanActive || bTraversalActiveProxy || ShipErgonomicProxy.bActive
				|| bInSmartObject || bIsDeadProxy || Ride.bOn || SmartParams.CombatEval.bCombatOrCarryActive
				|| Owner.GetEffectiveStance()!=ESpaceStance::Unarmed || Owner.HasMeleeMocapBase()
				|| Owner.bInAir || !Owner.Bridge.LayerSpec.bAllowFootLockIK || !Owner.Bridge.HeldPropId.IsNone()
				|| Walker->IsRemotePosePaused() || Walker->ShipAboard() || Walker->OnFlightDeck() || Dt<=0.)
			{
				if (PilotTravel.bGrounded)
				{
					PilotTravel={};
					ResidentMotion={};
					ResidentSurvey={};
				}
				Owner.Corner={};
				return false;
			}

			if (!bFollowing && SpaceResidentStride::IndividualWalks())
			{
				ResidentWalk=SpaceResidentStride::FWalk::Choose(Walker->GaitSeed());
			}
			LastResidentFrame = GFrameCounter;
			const FTransform& Support = SmartParams.MeshInSupport;
			const FVector Facing = Support.GetUnitAxis(EAxis::Y);
			const FVector& Prev = PilotTravel.PreviousFacing;
			const FVector Step = Support.InverseTransformVector(Support.GetLocation()-PilotTravel.PreviousOrigin);
			const double Yaw = bFollowing ? FMath::Atan2((Prev^Facing).Dot(Support.GetUnitAxis(EAxis::Z)),Prev.Dot(Facing)) : 0.;
			const double Scale = FMath::Max(.5,FMath::Abs(Support.GetScale3D().Y));
			const bool bContinuous = ResidentMotion.Advance(Dt,Step.X,Step.Y,Step.Z,Yaw,
				100.*Velocity.X/Scale,100.*Velocity.Y/Scale,bFollowing);
			Velocity=FVector2D(ResidentMotion.ForwardCm,ResidentMotion.RightCm)*.01;
			PilotTravel.Frame=ResidentMotion.Frame;
			PilotTravel.PreviousFacing=Facing;
			PilotTravel.PreviousOrigin=Support.GetLocation();
			PilotTravel.bGrounded=true;
			if (!bContinuous)
			{
				PilotTravel.State={};
				PilotTravel.State.Left=ResidentWalk.Left;
				PilotTravel.Grade={};
			}
			if (SmartParams.ContactDeltaSeconds>0.)
			{
				SmartParams.ContactDeltaSeconds = bContinuous ? PilotTravel.Frame.Dt : 0.;
			}
			SmartParams.bPlayerStride=true;
			SmartParams.bReturnToRest=true;
			auto& Footing=PilotTravel.Footing;
			Footing.bStable=true;
			Footing.bForward=PilotTravel.Frame.Forward>.86;
			if (ResidentSurvey.Probe(Dt,Step.Size2D(),Step.Z,Yaw,bContinuous))
			{
				TRACE_CPUPROFILER_EVENT_SCOPE(SpaceResidentFooting);
				const auto Flight = bContinuous && FMath::Abs(Yaw)<.07
					? Footing.Surface.ContinueFlight(Step.X,Step.Y) : SpaceGround::FFlight{};
				Footing.Sample(*Walker,Mesh->GetComponentTransform(),Flight,&ResidentSurvey);
			}
			const auto& Ground = Footing.Surface;
			if (Ground.Valid)
			{
				const double Across = Ground.Stairs() ? -Ground.Edges[0].Lateral*Ground.MotionGrade() : Ground.Bank(0.);
				Owner.FootingFrame=GFrameCounter;
				Owner.FootingCenterCm=Scale*Ground.Center;
				Owner.FootingRiseCmPerSec=Scale*(Ground.MotionGrade()*ResidentMotion.ForwardCm-Across*ResidentMotion.RightCm);
			}
			PilotTravel.Grade.Advance(Ground,PilotTravel.Frame.Dt,PilotTravel.Frame.Forward,PilotTravel.Frame.Speed,true);
			const auto& Floor = Ground.Samples[SpaceGround::FProfile::Radius];
			const bool bRollingOff = ResidentSurvey.OnLanding(Ground,Dt,bContinuous);
			Footing.bLanding = bRollingOff || (!Ground.Valid && PilotTravel.Grade.Blend!=0.
				&& Floor.Hit && Floor.Flat() && FMath::Abs(Floor.Z)<1.);
			Footing.Source={};
			if (Ground.Valid || PilotTravel.Grade.Blend!=0. || Footing.bLanding) { SmartParams.Ground=&Footing; }
			else if (bContinuous && ResidentSurvey.Support==SpaceResidentStride::ESupport::Level)
			{
				SmartParams.bLevelWalk=ResidentMotion.WalkingForward();
			}
			if (bContinuous && Owner.bLocalAttention && SpaceAttention::WalkingTurns() && !Ground.Stairs())
			{
				Owner.Corner.Advance(Dt,Yaw,ResidentMotion.ForwardCm,ResidentMotion.RightCm);
				if (Owner.Corner.Active())
				{
					SmartParams.WalkBank=static_cast<float>(Owner.Corner.Bank);
					SmartParams.WalkTwist=static_cast<float>(Owner.Corner.Shoulders);
				}
			}
			else { Owner.Corner={}; }
			return true;
		}

		// UE calls PreUpdate before NativeUpdateAnimation. Republish the
		// completed samples while still on the game thread.
		void PublishPilotPose(const USpaceAnimInstance& Owner)
		{
			Base = Owner.BaseSamples;
			Additive = Owner.AdditiveSamples;
			UpperBody = Owner.UpperBodySample;
			IdleBreak = Owner.IdleBreakSample;
			DampedYaw = Owner.DampedLookYawRad;
			DampedPitch = Owner.DampedLookPitchRad;
			ActiveDatabase = Owner.GetActiveMotionMatchingDatabase();
			DesiredTrajectoryCharLocal = Owner.GetMotionMatchingTrajectory();
			DesiredVelLocalCm = Owner.GetDesiredGroundVelLocalCm();
			bInAirProxy = SmartParams.bInAir = Owner.bInAir;
			SmartParams.GroundSpeedCm = Owner.BpGroundSpeedCmPerSec;
			SmartParams.bBlendingGaits = Owner.IsBlendingGaits();
			SmartParams.bHasCrouchMocapBase = Owner.HasCrouchMocapBase();
			SmartParams.bHasSeatedMocapBase = Owner.HasSeatedMocapBase();
			SmartParams.EffectiveStance = Owner.GetEffectiveStance();
			SmartParams.bEnableFootLock = Owner.bBpEnableFootLock;
			SmartParams.LeftFootOffsetCm = Owner.BpLeftFootOffsetCm;
			SmartParams.RightFootOffsetCm = Owner.BpRightFootOffsetCm;
			if (Owner.Bench.Active && Owner.Bridge.bInSmartObjectSlot && !Owner.IsShipErgonomicPoseActive())
			{
				SmartParams.PilotSitting = static_cast<float>(Owner.Bench.Contact);
				SmartParams.BenchFootRest = static_cast<float>(Owner.Bench.FootRest);
				SmartParams.BenchFeet = Owner.Bench.Feet;
				SmartParams.HandIKAlpha *= SmartParams.PilotSitting;
				SmartParams.SeatPelvisOffsetZ = Owner.SeatPelvisOffsetZ*SmartParams.PilotSitting;
				SmartParams.bHasTargetSeatedPelvisZ = Owner.bHasTargetSeatedPelvisZ;
				SmartParams.TargetSeatedPelvisZCm = Owner.TargetSeatedPelvisZCm;
				SmartParams.TargetSeatSurfaceZCm = Owner.TargetSeatSurfaceZCm;
			}
			if (const USkeletalMeshComponent* Body = Owner.GetSkelMeshComponent())
			{
				const FTransform& Mesh = Body->GetComponentTransform();
				SmartParams.LeftFootNormalComp = Mesh.InverseTransformVectorNoScale(Owner.GetLeftFootGroundNormalWorld());
				SmartParams.RightFootNormalComp = Mesh.InverseTransformVectorNoScale(Owner.GetRightFootGroundNormalWorld());
			}
		}

		explicit FSpaceAnimProxy(UAnimInstance* Instance)
			: FAnimInstanceProxy(Instance)
		{
			PoseHistory.Initialize_AnyThread(8, 0.05f);
		}

		virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
			USpaceAnimInstance* Owner = CastChecked<USpaceAnimInstance>(InAnimInstance);
			OwnerAnimObject = Owner;
			LastDeltaSeconds = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
			Base = Owner->BaseSamples;
			Additive = Owner->AdditiveSamples;
			UpperBody = Owner->UpperBodySample;
			IdleBreak = Owner->IdleBreakSample;
			Ride = Owner->Ride;
			HeadYaw = Owner->HeadYawRad;
			HeadPitch = Owner->HeadPitchRad;
			bMetaHumanActive = Owner->Bridge.bMetaHumanPipelineActive;
			bSealedHardSuit = Owner->bSealedHardSuitOptIn;
			bInSmartObject = Owner->Bridge.bInSmartObjectSlot;
			bHasLookTarget = Owner->Bridge.bHasLookAtTarget || Owner->bLocalAttention
				|| (Owner->IsShipErgonomicPoseActive() && !Owner->bIsPlayerControlled);
			bInAirProxy = Owner->bInAir;
			bIsDeadProxy = Owner->IsDeathPoseActive();
			bMeleeStrikeOverride = Owner->HasMeleeMocapBase() && (Owner->BpMeleeStrikeAlpha > 0.01f);
			DampedYaw = Owner->DampedLookYawRad;
			DampedPitch = Owner->DampedLookPitchRad;
			SpeechCue = SpaceSpeech::Follow(SpeechCue, Owner->Bridge.SpeechCue, DeltaSeconds);
			// PreUpdate can see a new claim one frame before the next sample
			// is built. Drop the carried stroke before solving a new contact.
			if (UpperBody.Hands != SpaceSpeech::EHands::Legacy &&
				(!SpeechCue.bHandsFree || !SpaceSpeech::FitsPosture(UpperBody.Hands, bInSmartObject)
					|| bInAirProxy || bIsDeadProxy || Owner->IsShipErgonomicPoseActive()))
			{
				UpperBody = {};
			}
			RestingPosture = FMath::FInterpTo(RestingPosture, Owner->Bridge.bStandingAtRest ? .84f : 0.f,
				FMath::Min(.1f, DeltaSeconds), Owner->Bridge.bStandingAtRest ? 4.5f : 9.f);
			Breathing = Owner->Bridge.Respiration.Pose;
			DialogueAttention = FMath::FInterpTo(DialogueAttention, Owner->Bridge.Attention,
				FMath::Min(0.1f, DeltaSeconds), 9.f);
			ActiveDatabase = Owner->GetActiveMotionMatchingDatabase();
			DesiredTrajectoryCharLocal = Owner->GetMotionMatchingTrajectory();
			DesiredVelLocalCm = Owner->GetDesiredGroundVelLocalCm();

			if (!bProxyClockSeeded)
			{
				bProxyClockSeeded = true;
				ProxyClockSec = Owner->GetInitialPhaseOffsetSec();
			}

			// Sync latest Motion Matching telemetry onto Owner on the Game Thread.
			Owner->SyncMotionMatchingTelemetryFromProxy(
				bProxyMotionMatchingActive,
				ProxyMatchedDatabaseName,
				ProxyMatchedClipName,
				ProxyLastPoseCost,
				ProxySearchCount);

			SmartParams = FSmartObjectPoseParams();
			Shoulders.Capture(Owner->GetSkelMeshComponent(),bMetaHumanActive,
				Owner->bIsPlayerControlled ? FName() : Owner->Bridge.HeldPropId);
			SmartParams.bMetaHumanActive = Owner->Bridge.bMetaHumanPipelineActive;
			SmartParams.bInSmartObject = Owner->Bridge.bInSmartObjectSlot;
			SmartParams.bHasSeatHipTarget = Owner->Bridge.bHasSeatHipTarget;
			SmartParams.ActiveSlotKind = Owner->Bridge.ActiveSlotKind;
			SmartParams.Overlay = Owner->Bridge.LayerSpec.Overlay;
			SmartParams.Gesture = Owner->Bridge.Gesture;
			SmartParams.bIsSpeaking = Owner->Bridge.bIsSpeaking;
			static const bool bLegacyHandSwing = FParse::Param(FCommandLine::Get(),TEXT("LegacyHandSwing"));
			if (!bLegacyHandSwing && SmartParams.bMetaHumanActive && !Owner->bConversingGesture)
			{
				SmartParams.FreeHandWeight = Owner->bIsPlayerControlled ? 1.f
					: 1.f-FMath::SmoothStep(285.f,560.f,Owner->Bridge.ViewerDistanceCm);
			}
			SmartParams.HandIKAlpha = FMath::Clamp(Owner->Bridge.HandIKAlpha, 0.0f, 1.0f);
			if (Owner->bLocalAttention && !bInSmartObject && !bInAirProxy && !bIsDeadProxy
				&& Owner->Bridge.HeldPropId.IsNone() && Owner->Bridge.GreetingSecondsLeft<=0.f
				&& SmartParams.HandIKAlpha<.001f && Owner->LeftHandIKAlpha<.001f
				&& !Owner->IsShipErgonomicPoseActive() && !Owner->FieldKit.Active)
			{
				SmartParams.Standing=Owner->WeightShift.Pose;
			}
			SmartParams.GroundSpeedCm = Owner->BpGroundSpeedCmPerSec;
			SmartParams.LeftFootOffsetCm = Owner->BpLeftFootOffsetCm;
			SmartParams.RightFootOffsetCm = Owner->BpRightFootOffsetCm;
			SmartParams.CombatEval = USpaceAnimInstance::ComputeCombatOverlayWeights(Owner->Bridge);
			SmartParams.CoverPeekMode = Owner->Bridge.CoverPeekMode;
			SmartParams.CoverPeekBlendAlpha = Owner->BpCoverPeekBlendAlpha;
			SmartParams.CoverPeekOffsetLocalCm = Owner->BpCoverPeekOffsetLocalCm;
			SmartParams.CoverPelvisDropCm = Owner->GetSmoothedCoverPelvisDropCm();
			SmartParams.RecoilKickbackCm = Owner->BpRecoilKickbackCm;
			SmartParams.RecoilPitchDeg = Owner->BpRecoilPitchDeg;
			SmartParams.MeleeActionCount = Owner->BpMeleeActionCount;
			SmartParams.MeleeStrikeAlpha = Owner->BpMeleeStrikeAlpha;
			SmartParams.bHasSeatedMocapBase = Owner->HasSeatedMocapBase();
			SmartParams.bHasCrouchMocapBase = Owner->HasCrouchMocapBase();
			SmartParams.bBlendingGaits = Owner->IsBlendingGaits();
			SmartParams.bHasMeleeMocapBase = Owner->HasMeleeMocapBase();
			SmartParams.bHasArmedMocapBase = Owner->HasArmedMocapBase();
			SmartParams.LeftHandIKAlpha = FMath::Clamp(Owner->LeftHandIKAlpha, 0.0f, 1.0f);
			SmartParams.SeatPelvisOffsetZ = FMath::Clamp(Owner->SeatPelvisOffsetZ, -30.0f, 35.0f);
			SmartParams.PilotSitting = Owner->IsShipErgonomicPoseActive() ? Owner->PilotChair.Sitting : 1.f;
			SmartParams.SeatPelvisOffsetZ *= SmartParams.PilotSitting;
			SmartParams.bHasTargetSeatedPelvisZ = Owner->bHasTargetSeatedPelvisZ;
			SmartParams.TargetSeatedPelvisZCm = Owner->TargetSeatedPelvisZCm;
			SmartParams.TargetSeatSurfaceZCm = Owner->TargetSeatSurfaceZCm;
			SmartParams.bInAir = Owner->bInAir;
			SmartParams.bEnableFootLock = Owner->bBpEnableFootLock;
			SmartParams.HeldPropId = Owner->Bridge.HeldPropId;
			SmartParams.CupMotion = Owner->Bridge.CupMotion;
			SmartParams.Checkout = Owner->Bridge.Checkout;
			SmartParams.GreetingSecondsLeft = Owner->Bridge.GreetingSecondsLeft;
			SmartParams.RoundHand=Owner->Bridge.RoundHand;
			SmartParams.Table = Owner->Bridge.Table;
			SmartParams.EffectiveStance = Owner->GetEffectiveStance();
			SmartParams.UpperBodySuppressWeaponIKAlpha = FMath::Clamp(Owner->GetUpperBodyWeaponIKSuppressAlpha(), 0.0f, 1.0f);

			// Sync Division Tactical Cover snapshot state into proxy & pose params.
			SmartParams.bDivisionCoverActive = Owner->IsDivisionCoverSnapshotActive();
			if (SmartParams.bDivisionCoverActive)
			{
				const FSpaceCoverAnimSnapshot& DivSnap = Owner->GetDivisionCoverSnapshot();
				SmartParams.DivisionCoverPeekAlpha = FMath::Clamp(DivSnap.PeekAlpha, 0.0f, 1.0f);
				SmartParams.DivisionCoverCrouchAlpha = FMath::Clamp(DivSnap.CrouchAlpha, 0.0f, 1.0f);
				SmartParams.DivisionCoverBlindFireAlpha = FMath::Clamp(DivSnap.BlindFireAlpha, 0.0f, 1.0f);
				SmartParams.bDivisionBackFlushToWall = DivSnap.bBackFlushToWall;
				SmartParams.DivisionCoverFacingShoulder = DivSnap.FacingShoulder;
			}

			// Sync GASP Obstacle Traversal snapshot state & active clip into proxy.
			const FSpaceTraversalAnimSnapshot& TravSnap = Owner->GetTraversalSnapshot();
			bTraversalActiveProxy = TravSnap.bActive;
			SmartParams.bTraversalActive = bTraversalActiveProxy;
			TraversalClipProxy = bTraversalActiveProxy ? Owner->GetActiveTraversalClip() : nullptr;
			TraversalActionProxy = TravSnap.Action;
			TraversalClipTimeSecProxy = TravSnap.ClipPlayTimeSec;
			TraversalNormalizedTimeProxy = FMath::Clamp(TravSnap.NormalizedProgress, 0.0f, 1.0f);
			TraversalWarpAlphaProxy = FMath::Clamp(TravSnap.WarpAlpha, 0.0f, 1.0f);
			TraversalHandPlantIKAlphaProxy = FMath::Clamp(TravSnap.HandPlantIKAlpha, 0.0f, 1.0f);
			bHasTraversalHandPlantComp = false;

			// Sync Ship Ergonomic pose target into proxy (supports both World Space and Station-Local Deck Space).
			ShipErgonomicProxy = FShipErgonomicProxyParams();
			ShipErgonomicProxy.bActive = Owner->IsShipErgonomicPoseActive();
			SmartParams.bShipErgonomicActive = ShipErgonomicProxy.bActive;
			if (ShipErgonomicProxy.bActive)
			{
				const FSpaceShipErgonomicPoseTarget& ShipPose = Owner->GetShipErgonomicPose();
				ShipErgonomicProxy.Mode = ShipPose.Mode;
				ShipErgonomicProxy.bPalmFrames = ShipPose.bPalmFrames;
				ShipErgonomicProxy.bPassenger = Owner->PilotChair.bPassenger;
				ShipErgonomicProxy.bTransfer = Owner->PilotChair.bTransfer;
				ShipErgonomicProxy.TransferStance = static_cast<float>(wyvern::transfer::Stance(
					Owner->PilotChair.bRising, Owner->PilotChair.Seconds, Owner->PilotChair.Sitting));
				ShipErgonomicProxy.Armrest[0] = Owner->PilotChair.Armrest[0];
				ShipErgonomicProxy.Armrest[1] = Owner->PilotChair.Armrest[1];
				ShipErgonomicProxy.ThumbPress = FVector2D(ShipPose.LeftThumbPress,ShipPose.RightThumbPress);
				ShipErgonomicProxy.GripAmount[0] = Owner->PilotChair.Grasp[0];
				ShipErgonomicProxy.GripAmount[1] = Owner->PilotChair.Grasp[1];
				ShipErgonomicProxy.LeftReach = ShipPose.LeftMfdReachAlpha;
				ShipErgonomicProxy.RightReach = ShipPose.RightMfdReachAlpha;
				ShipErgonomicProxy.RightHandWeight = FMath::Clamp(ShipPose.RightHandTarget.Weight, 0.0f, 1.0f);
				ShipErgonomicProxy.LeftHandWeight = FMath::Clamp(ShipPose.LeftHandTarget.Weight, 0.0f, 1.0f);
				ShipErgonomicProxy.LeftFootWeight = FMath::Clamp(ShipPose.LeftFootTarget.Weight, 0.0f, 1.0f);
				ShipErgonomicProxy.RightFootWeight = FMath::Clamp(ShipPose.RightFootTarget.Weight, 0.0f, 1.0f);
				ShipErgonomicProxy.SpineBreathPitchDeg = Owner->bIsPlayerControlled ? (ShipPose.SpineBreathPitchDeg * 0.35f) : ShipPose.SpineBreathPitchDeg;
				ShipErgonomicProxy.SpineCounterLeanRollDeg = Owner->bIsPlayerControlled ? (ShipPose.SpineCounterLeanRollDeg * 0.45f) : ShipPose.SpineCounterLeanRollDeg;
				ShipErgonomicProxy.HeadTiltOffset = ShipPose.HeadTiltOffset;
				ShipErgonomicProxy.bSuppressHeadTilt = Owner->bIsPlayerControlled;
				ShipErgonomicProxy.LeftHandGripPreset = ShipPose.LeftHandGripPreset;
				ShipErgonomicProxy.RightHandGripPreset = ShipPose.RightHandGripPreset;
			}

			ProxyClockSec += LastDeltaSeconds;
			SmartParams.IdlePhaseSec = ProxyClockSec;
			if (Owner->BpGroundSpeedCmPerSec > 8.0f)
			{
				const float StepFreqHz = FMath::Clamp(Owner->BpGroundSpeedCmPerSec / 145.0f, 0.55f, 1.75f);
				ProxyStridePhase = FMath::Frac(ProxyStridePhase + LastDeltaSeconds * StepFreqHz);
			}
			SmartParams.StridePhase = ProxyStridePhase;

			const USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(Owner->GetOuter());
			if (SkelComp != nullptr)
			{
				CacheServiceGrip(SmartParams, SkelComp);
				const FTransform CompToWorld = SkelComp->GetComponentTransform();
				if (SmartParams.RoundHand.Active)
				{
					SmartParams.ToPartner=CompToWorld.InverseTransformVectorNoScale(Owner->Bridge.ToPartnerWorldCm);
				}
				if (ShipErgonomicProxy.bActive && Owner->PilotChair.bPassenger
					&& SmartParams.bHasSeatHipTarget && SkelComp->GetOwner())
				{
					const FVector Target = Owner->Bridge.SeatHipTargetWorldCm
						+ SkelComp->GetOwner()->GetActorForwardVector()*SpaceDayTrip::PelvisForwardCm
						+ Owner->Bridge.PlanetUpWorld*SpaceDayTrip::PelvisAboveCm;
					const FVector Local = CompToWorld.InverseTransformPosition(Target);
					if (!Local.ContainsNaN() && Local.Size2D()<65. && Local.Z>20. && Local.Z<92.)
					{
						SmartParams.PassengerPelvis = Local;
						SmartParams.bPassengerMount = true;
					}
				}
				if (Owner->Bridge.ScannerGrip > .001f && !ShipErgonomicProxy.bActive && SkelComp->GetOwner())
				{
					const FTransform Unit = Owner->Bridge.ScannerInActor * SkelComp->GetOwner()->GetActorTransform();
					SmartParams.ScannerInMesh = Unit.GetRelativeTransform(CompToWorld);
					SmartParams.ScannerGrip = Owner->Bridge.ScannerGrip;
					SmartParams.ScannerPress = Owner->Bridge.ScannerPress;
					SmartParams.ScannerDial = Owner->Bridge.ScannerDial;
					SmartParams.bOperateScanner = Owner->Bridge.bOperateScanner;
				}
				if (Owner->Panel.Touch.Weight>.001 && !ShipErgonomicProxy.bActive && Owner->bIsPlayerControlled)
				{
					SmartParams.Panel = Owner->Panel;
					SmartParams.Panel.Glass = Owner->Panel.Glass.GetRelativeTransform(CompToWorld);
				}
				if (Owner->FieldKit.Active && !ShipErgonomicProxy.bActive)
				{
					SmartParams.FieldKit=Owner->FieldKit;
					const FTransform KitWorld = Owner->FieldKit.RelativeToPlayer && SkelComp->GetOwner()
						? Owner->FieldKit.CaseFrame*SkelComp->GetOwner()->GetActorTransform() : Owner->FieldKit.CaseFrame;
					SmartParams.FieldKit.CaseFrame=KitWorld.GetRelativeTransform(CompToWorld);
				}
				static const bool bNoStrideAnchors = FParse::Param(FCommandLine::Get(), TEXT("NoStrideAnchors"));
				static const bool bPriorFootContact = FParse::Param(FCommandLine::Get(), TEXT("PriorFootContact"));
				SmartParams.ContactDeltaSeconds = bNoStrideAnchors ? 0. : DeltaSeconds;
				SmartParams.bMeasureToeSpeed = !bPriorFootContact && !bNoStrideAnchors;
				static const bool bPriorToeOff=FParse::Param(FCommandLine::Get(),TEXT("PriorToeOff"));
				SmartParams.bEaseToeOff = SmartParams.bMeasureToeSpeed && !bPriorToeOff;
				const ASpaceShip* Deck = nullptr;
				if (const ASpaceCharacter* Walker = Cast<ASpaceCharacter>(SkelComp->GetOwner()))
				{
					if (Walker->IsAboard()) { Deck = Walker->ShipOf(); }
				}
				else if (const ASpaceNpc* Resident = Cast<ASpaceNpc>(SkelComp->GetOwner()))
				{
					Deck = Resident->ShipAboard();
				}
				SmartParams.MeshInSupport = Deck ? CompToWorld.GetRelativeTransform(Deck->GetActorTransform()) : CompToWorld;
				if (!Owner->LeftHandIKTargetWorld.IsNearlyZero(1.0) && SmartParams.LeftHandIKAlpha > 0.01f)
				{
					SmartParams.LeftHandIKTargetCompCm = CompToWorld.InverseTransformPosition(Owner->LeftHandIKTargetWorld);
					SmartParams.bHasLeftHandIKTarget = true;
					if (!Owner->LeftHandIKRotationWorld.IsNearlyZero(1.0e-3f))
					{
						SmartParams.LeftHandIKRotComp = CompToWorld.InverseTransformRotation(Owner->LeftHandIKRotationWorld.Quaternion()).GetNormalized();
						SmartParams.bHasLeftHandIKRot = true;
					}
				}
				if (SmartParams.Table.Active)
				{
					SmartParams.BarFront = CompToWorld.InverseTransformVectorNoScale(Owner->Bridge.ServiceFront).GetSafeNormal();
				}
				if (Owner->Bridge.ReceiveAlpha > .001f)
				{
					SmartParams.PickupLocal = CompToWorld.InverseTransformPosition(Owner->Bridge.ReceiveTargetWorldCm);
					SmartParams.ReceiveAlpha = Owner->Bridge.ReceiveAlpha;
				}
				if (!Owner->Bridge.LeftHandIKWorldCm.IsNearlyZero(1.0))
				{
					SmartParams.LeftHandLocalCm = CompToWorld.InverseTransformPosition(Owner->Bridge.LeftHandIKWorldCm);
					SmartParams.bHasLeftHandLocal = true;
				}
				if (!Owner->Bridge.RightHandIKWorldCm.IsNearlyZero(1.0))
				{
					SmartParams.RightHandLocalCm = CompToWorld.InverseTransformPosition(Owner->Bridge.RightHandIKWorldCm);
					SmartParams.bHasRightHandLocal = true;
				}
				if (!Owner->BpCoverNormalTangentWorld.IsNearlyZero(1.0e-4))
				{
					SmartParams.CoverNormalComp = CompToWorld.InverseTransformVectorNoScale(Owner->BpCoverNormalTangentWorld).GetSafeNormal();
				}
				SmartParams.LeftFootNormalComp = CompToWorld.InverseTransformVectorNoScale(Owner->GetLeftFootGroundNormalWorld()).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
				SmartParams.RightFootNormalComp = CompToWorld.InverseTransformVectorNoScale(Owner->GetRightFootGroundNormalWorld()).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);

				if (bTraversalActiveProxy && TraversalHandPlantIKAlphaProxy > 0.01f)
				{
					TraversalHandPlantCompCm = CompToWorld.InverseTransformPosition(TravSnap.HandPlantWorldTargetCm);
					TraversalLeftHandPlantCompCm = CompToWorld.InverseTransformPosition(TravSnap.LeftHandPlantWorldCm);
					TraversalRightHandPlantCompCm = CompToWorld.InverseTransformPosition(TravSnap.RightHandPlantWorldCm);
					bHasTraversalHandPlantComp = true;
				}
			}

			if (ShipErgonomicProxy.bActive)
			{
				const FSpaceShipErgonomicPoseTarget& ShipPose = Owner->GetShipErgonomicPose();
				const auto ConvertShipEffector = [SkelComp, &ShipPose](
					const FSpaceErgonomicEffectorTarget& InEff,
					FVector& OutLocComp,
					FQuat& OutRotComp)
				{
					if (ShipPose.bIsWorldSpace && SkelComp != nullptr)
					{
						const FTransform CompXf = SkelComp->GetComponentTransform();
						OutLocComp = CompXf.InverseTransformPosition(InEff.LocationCm);
						OutRotComp = CompXf.InverseTransformRotation(InEff.Rotation.Quaternion()).GetNormalized();
					}
					else
					{
						// Station-Local Deck (+X Forward, +Y Right, +Z Up) -> BodyComp (+X Left, +Y Forward, +Z Up).
						OutLocComp = FVector(-InEff.LocationCm.Y, InEff.LocationCm.X, InEff.LocationCm.Z);
						OutRotComp = (FQuat(FVector::UpVector, UE_HALF_PI) * InEff.Rotation.Quaternion()).GetNormalized();
					}
				};
				ConvertShipEffector(ShipPose.RightHandTarget, ShipErgonomicProxy.RightHandCompCm, ShipErgonomicProxy.RightHandRotComp);
				ConvertShipEffector(ShipPose.LeftHandTarget, ShipErgonomicProxy.LeftHandCompCm, ShipErgonomicProxy.LeftHandRotComp);
				ConvertShipEffector(ShipPose.LeftFootTarget, ShipErgonomicProxy.LeftFootCompCm, ShipErgonomicProxy.LeftFootRotComp);
				ConvertShipEffector(ShipPose.RightFootTarget, ShipErgonomicProxy.RightFootCompCm, ShipErgonomicProxy.RightFootRotComp);
				ShipErgonomicProxy.bHasValidCompTargets = true;
			}
		}

		virtual void PostUpdate(UAnimInstance* InAnimInstance) const override
		{
			FAnimInstanceProxy::PostUpdate(InAnimInstance);
			if (USpaceAnimInstance* Owner = Cast<USpaceAnimInstance>(InAnimInstance))
			{
				Owner->SyncMotionMatchingTelemetryFromProxy(
					bProxyMotionMatchingActive,
					ProxyMatchedDatabaseName,
					ProxyMatchedClipName,
					ProxyLastPoseCost,
					ProxySearchCount);
			}
		}

		void RecordPoseHistorySample(const FCompactPose& InLocalPose, const float InDeltaSeconds)
		{
			FCSPose<FCompactPose> CompSpacePose;
			CompSpacePose.InitPose(InLocalPose);
			UE::PoseSearch::FComponentSpacePoseProvider PoseProvider(CompSpacePose);
			static const TArray<FBoneIndexType> EmptyRequiredBones;
			PoseHistory.EvaluateComponentSpace_AnyThread(
				FMath::Max(InDeltaSeconds, 1.0e-3f),
				PoseProvider,
				/*bStoreScales=*/false,
				/*RootBoneRecoveryTime=*/0.0f,
				/*RootBoneTranslationRecoveryRatio=*/0.0f,
				/*RootBoneRotationRecoveryRatio=*/0.0f,
				/*bNeedsReset=*/bPoseHistoryNeedsReset,
				/*bCacheBones=*/true,
				EmptyRequiredBones);
			bPoseHistoryNeedsReset = false;
			bPoseHistorySeeded = true;
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceBodyRig);
			Output.ResetToRefPose();
			const FBoneContainer& TargetBones = Output.Pose.GetBoneContainer();
			if (!TargetBones.IsValid() || Output.Pose.GetNumBones() <= 0)
			{
				return true;
			}
			if (USpaceAnimInstance::ShouldApplySitAstride(Ride.bOn, bInSmartObject) && !Ride.bLegsOnly)
			{
				if (bInSmartObject)
				{
					GSitAstrideSmartObjectCalls.fetch_add(1, std::memory_order_relaxed);
				}
				SitAstride(Output.Pose, Ride);
				Output.Pose.NormalizeRotations();
				return true;
			}

			const auto EvaluateFallbackBase = [this, &TargetBones, &Output](FAnimationPoseData& OutPoseData) -> float
			{
				float AccumulatedWeight = 0.f;
				for (const USpaceAnimInstance::FSample& Sample : Base)
				{
					if (!Sample.Clip || Sample.Weight <= 0.f || !IsClipCompatible(Sample.Clip, TargetBones))
					{
						continue;
					}
					if (AccumulatedWeight <= 0.f)
					{
						Sample.Clip->GetAnimationPose(OutPoseData, FAnimExtractContext(static_cast<double>(Sample.Time), true));
					}
					else
					{
						FCompactPose Pose;
						FBlendedCurve Curve;
						UE::Anim::FStackAttributeContainer Attributes;
						Pose.SetBoneContainer(&TargetBones);
						Curve.InitFrom(Output.Curve);
						FAnimationPoseData Next(Pose, Curve, Attributes);
						Sample.Clip->GetAnimationPose(Next, FAnimExtractContext(static_cast<double>(Sample.Time), true));
						FAnimationRuntime::BlendTwoPosesTogetherInPlace(
							OutPoseData,
							Next,
							AccumulatedWeight / (AccumulatedWeight + Sample.Weight));
					}
					AccumulatedWeight += Sample.Weight;
				}
				return AccumulatedWeight;
			};

			FAnimationPoseData Result(Output);
			float Total = 0.f;

			// -----------------------------------------------------------------
			// TRUE UE 5.8 Native Runtime Motion Matching (UPoseSearchLibrary::MotionMatch)
			// -----------------------------------------------------------------
			const UPoseSearchDatabase* TargetDb = ActiveDatabase.Get();
			// A search can replace the calibrated take with a loop at an
			// unrelated phase. Keep support-relative travel through the gait.
			const bool bDrivenStride = SmartParams.bPlayerStride && (SmartParams.GroundSpeedCm > 15.f
				|| SmartParams.Transition.Weight > 0.);
			const bool bMotionMatchEligible = bMetaHumanActive
				&& !bDrivenStride
				&& !SmartParams.bBlendingGaits
				&& !bIsDeadProxy
				&& !bInSmartObject
				&& !bInAirProxy
				&& !bMeleeStrikeOverride
				&& !bTraversalActiveProxy
				&& !ShipErgonomicProxy.bActive
				&& SmartParams.EffectiveStance != ESpaceStance::Pistol
				&& OwnerAnimObject != nullptr
				&& TargetDb != nullptr
				&& TargetDb->Schema.Get() != nullptr
				&& TargetDb->GetNumAnimationAssets() > 0
				&& TargetDb->GetSearchIndex().GetNumPoses() > 0;

			if (bMetaHumanActive)
			{
				if (DesiredTrajectoryCharLocal.Samples.Num() > 0)
				{
					PoseHistory.SetTrajectory(ConvertCharTrajectoryToMeshCompSpace(DesiredTrajectoryCharLocal), 1.0f);
				}
				else
				{
					const FTransformTrajectory FallbackTraj = USpaceAnimInstance::BuildTangentTrajectory(
						DesiredVelLocalCm,
						0.0f,
						static_cast<float>(DesiredVelLocalCm.Size()));
					PoseHistory.SetTrajectory(ConvertCharTrajectoryToMeshCompSpace(FallbackTraj), 1.0f);
				}
			}

			const UAnimSequence* ActiveTravSeq = bTraversalActiveProxy ? TraversalClipProxy.Get() : nullptr;
			if (bTraversalActiveProxy && ActiveTravSeq != nullptr && IsClipCompatible(ActiveTravSeq, TargetBones))
			{
				bProxyMotionMatchingActive = false;
				CurrentMatchedClip.Reset();
				PrevMatchedClip.Reset();
				CurrentMatchedDatabase.Reset();
				BlendElapsedSec = BlendDurationSec;

				const float TravLen = FMath::Max(ActiveTravSeq->GetPlayLength(), 0.05f);
				const float TravSampleTime = FMath::Clamp(TraversalNormalizedTimeProxy * TravLen, 0.0f, TravLen);
				ActiveTravSeq->GetAnimationPose(Result, FAnimExtractContext(static_cast<double>(TravSampleTime), false));

				if (TraversalWarpAlphaProxy < 0.99f && !Base.IsEmpty())
				{
					FCompactPose LocoBlendPose;
					FBlendedCurve LocoBlendCurve;
					UE::Anim::FStackAttributeContainer LocoBlendAttrs;
					LocoBlendPose.SetBoneContainer(&TargetBones);
					LocoBlendPose.ResetToRefPose();
					LocoBlendCurve.InitFrom(Output.Curve);
					FAnimationPoseData LocoBlendData(LocoBlendPose, LocoBlendCurve, LocoBlendAttrs);
					if (EvaluateFallbackBase(LocoBlendData) > 0.0f)
					{
						FAnimationRuntime::BlendTwoPosesTogetherInPlace(
							Result,
							LocoBlendData,
							FMath::Clamp(TraversalWarpAlphaProxy, 0.0f, 1.0f));
					}
				}
				Total = 1.0f;
			}
			else if (bMotionMatchEligible)
			{
				// Seed PoseHistory cleanly on Frame 0 so the very first MotionMatch query has valid bone transforms.
				if (!bPoseHistorySeeded)
				{
					FCompactPose SeedPose;
					FBlendedCurve SeedCurve;
					UE::Anim::FStackAttributeContainer SeedAttributes;
					SeedPose.SetBoneContainer(&TargetBones);
					SeedPose.ResetToRefPose();
					SeedCurve.InitFrom(Output.Curve);
					FAnimationPoseData SeedData(SeedPose, SeedCurve, SeedAttributes);
					const float SeedWeight = EvaluateFallbackBase(SeedData);
					SeedPose.NormalizeRotations();
					if (SeedWeight > 0.f && SeedPose.GetNumBones() > 0)
					{
						SeedPose[FCompactPoseBoneIndex(0)] = FTransform::Identity;
					}
					RecordPoseHistorySample(SeedPose, 0.05f);
				}

				const float StepDt = FMath::Max(LastDeltaSeconds, 0.0f);
				SearchCooldownSec = FMath::Max(0.0f, SearchCooldownSec - StepDt);

				bool bNearClipEnd = false;
				if (const UAnimSequence* CurSeqPre = CurrentMatchedClip.Get())
				{
					const float CurLen = FMath::Max(CurSeqPre->GetPlayLength(), 0.05f);
					CurrentMatchedTime += StepDt * GaitPlayRate(*CurSeqPre, SmartParams.GroundSpeedCm);
					if (CurrentMatchedTime >= CurLen - 0.05f)
					{
						bNearClipEnd = true;
						CurrentMatchedTime = FMath::Fmod(CurrentMatchedTime, CurLen);
					}
				}
				if (const UAnimSequence* PrevSeqPre = PrevMatchedClip.Get())
				{
					const float PrevLen = FMath::Max(PrevSeqPre->GetPlayLength(), 0.05f);
					PrevMatchedTime = FMath::Fmod(PrevMatchedTime + StepDt * GaitPlayRate(*PrevSeqPre, SmartParams.GroundSpeedCm), PrevLen);
					BlendElapsedSec += StepDt;
					if (BlendElapsedSec >= BlendDurationSec)
					{
						PrevMatchedClip.Reset();
					}
				}

				bool bSignificantDirChange = false;
				const double CurVelSq = DesiredVelLocalCm.SizeSquared();
				const double PrevVelSq = LastSearchDesiredVelLocalCm.SizeSquared();
				if (CurVelSq > 225.0 && PrevVelSq > 225.0)
				{
					const double CosAngle = FVector2D::DotProduct(
						DesiredVelLocalCm / FMath::Sqrt(CurVelSq),
						LastSearchDesiredVelLocalCm / FMath::Sqrt(PrevVelSq));
					// Immediate re-search if desired velocity direction shifts > 30 degrees.
					bSignificantDirChange = (CosAngle < 0.8660254);
				}
				else if (FMath::Abs(FMath::Sqrt(CurVelSq) - FMath::Sqrt(PrevVelSq)) > 60.0)
				{
					bSignificantDirChange = true;
				}

				// Purge any previously matched clip that no longer satisfies the active weapon-stance / posture guard.
				if (const UAnimSequence* ExistingSeq = CurrentMatchedClip.Get();
					ExistingSeq != nullptr && !IsMotionMatchedClipAllowedForState(ExistingSeq, SmartParams, DesiredVelLocalCm))
				{
					CurrentMatchedClip.Reset();
					PrevMatchedClip.Reset();
					CurrentMatchedDatabase.Reset();
					BlendElapsedSec = BlendDurationSec;
					ProxyMatchedClipName = NAME_None;
					bProxyMotionMatchingActive = false;
				}

				const UPoseSearchDatabase* PrevDbPtr = CurrentMatchedDatabase.Get();
				const bool bDatabaseChanged = (PrevDbPtr != TargetDb);
				const bool bRunSearch = (bDatabaseChanged && TargetDb != LastAttemptDatabase.Get())
					|| (SearchCooldownSec <= 0.0f)
					|| bSignificantDirChange
					|| bNearClipEnd;

				if (bRunSearch)
				{
					SearchCooldownSec = 0.10f;
					LastAttemptDatabase = TargetDb;
					LastSearchDesiredVelLocalCm = DesiredVelLocalCm;

					const UAnimSequence* CurSeq = CurrentMatchedClip.Get();
					FPoseSearchContinuingProperties ContinuingProps;
					ContinuingProps.PlayingAsset = CurSeq;
					ContinuingProps.PlayingAssetAccumulatedTime = CurSeq ? CurrentMatchedTime : 0.0f;
					ContinuingProps.bIsPlayingAssetMirrored = false;
					ContinuingProps.InterruptMode = bDatabaseChanged
						? EPoseSearchInterruptMode::InterruptOnDatabaseChange
						: EPoseSearchInterruptMode::DoNotInterrupt;
					ContinuingProps.PlayingAssetDatabase = PrevDbPtr;

					const FPoseSearchFutureProperties FutureProps{};
					const FPoseSearchEvent SearchEvent{};

					const UObject* AnimContextsArr[1] = { OwnerAnimObject };
					const UE::PoseSearch::FRole RolesArr[1] = { UE::PoseSearch::DefaultRole };
					const UE::PoseSearch::IPoseHistory* PoseHistoriesArr[1] = { &PoseHistory };
					const UObject* AssetsToSearchArr[1] = { TargetDb };

					FMemMark MotionMatchMemMark(FMemStack::Get());
PRAGMA_DISABLE_DEPRECATION_WARNINGS
					const UE::PoseSearch::FSearchResult SearchResult = UPoseSearchLibrary::MotionMatch(
						TArrayView<const UObject*>(AnimContextsArr, 1),
						TArrayView<const UE::PoseSearch::FRole>(RolesArr, 1),
						TArrayView<const UE::PoseSearch::IPoseHistory*>(PoseHistoriesArr, 1),
						TArrayView<const UObject*>(AssetsToSearchArr, 1),
						ContinuingProps,
						FutureProps,
						SearchEvent);
PRAGMA_ENABLE_DEPRECATION_WARNINGS

					++ProxySearchCount;
					GMotionMatchSearchCalls.fetch_add(1, std::memory_order_relaxed);

					bool bAcceptedMatchedSeq = false;
					if (SearchResult.IsValid())
					{
						if (const UAnimSequence* MatchedSeq = Cast<UAnimSequence>(SearchResult.GetCurrentResultAnimationAsset()))
						{
							if (IsClipCompatible(MatchedSeq, TargetBones)
								&& IsMotionMatchedClipAllowedForState(MatchedSeq, SmartParams, DesiredVelLocalCm))
							{
								bAcceptedMatchedSeq = true;
								GMotionMatchHitCalls.fetch_add(1, std::memory_order_relaxed);
								const float MatchedLen = FMath::Max(MatchedSeq->GetPlayLength(), 0.05f);
								const float MatchedTime = FMath::Clamp(SearchResult.GetAssetTime(), 0.0f, MatchedLen);
								const bool bShouldTransition = (!SearchResult.bIsContinuingPoseSearch)
									&& (MatchedSeq != CurSeq || FMath::Abs(MatchedTime - CurrentMatchedTime) > 0.20f);

								if (bShouldTransition)
								{
									if (CurSeq != nullptr)
									{
										PrevMatchedClip = CurSeq;
										PrevMatchedTime = CurrentMatchedTime;
										BlendElapsedSec = 0.0f;
										BlendDurationSec = 0.18f;
									}
									CurrentMatchedClip = MatchedSeq;
									CurrentMatchedTime = MatchedTime;
								}
								else if (CurSeq == nullptr)
								{
									CurrentMatchedClip = MatchedSeq;
									CurrentMatchedTime = MatchedTime;
								}

								CurrentMatchedDatabase = TargetDb;
								ProxyMatchedDatabaseName = TargetDb->GetFName();
								ProxyMatchedClipName = MatchedSeq->GetFName();
								ProxyLastPoseCost = static_cast<float>(SearchResult.PoseCost);
								bProxyMotionMatchingActive = true;
							}
						}
					}

					// Keep a valid continuing cycle when the best new result was
					// an action. Repeatedly resetting it breaks the support phase.
					if (!bAcceptedMatchedSeq && (!CurSeq || bDatabaseChanged || bSignificantDirChange))
					{
						// Rejected mismatched weapon-stance/posture clip (e.g. Pistol/Shotgun/Crouch/Pivot in armed DB):
						// clear matched clip so evaluation falls cleanly into BindWeaponStance() 8-way Walk/Jog/Idle.
						CurrentMatchedClip.Reset();
						PrevMatchedClip.Reset();
						CurrentMatchedDatabase.Reset();
						BlendElapsedSec = BlendDurationSec;
						ProxyMatchedClipName = NAME_None;
						bProxyMotionMatchingActive = false;
					}
				}

				if (const UAnimSequence* ActiveSeq = CurrentMatchedClip.Get();
					ActiveSeq != nullptr
					&& IsClipCompatible(ActiveSeq, TargetBones)
					&& IsMotionMatchedClipAllowedForState(ActiveSeq, SmartParams, DesiredVelLocalCm))
				{
					ActiveSeq->GetAnimationPose(Result, FAnimExtractContext(static_cast<double>(CurrentMatchedTime), true));

					if (const UAnimSequence* PrevSeq = PrevMatchedClip.Get();
						PrevSeq != nullptr
						&& BlendElapsedSec < BlendDurationSec
						&& IsClipCompatible(PrevSeq, TargetBones)
						&& IsMotionMatchedClipAllowedForState(PrevSeq, SmartParams, DesiredVelLocalCm))
					{
						FCompactPose PrevPose;
						FBlendedCurve PrevCurve;
						UE::Anim::FStackAttributeContainer PrevAttributes;
						PrevPose.SetBoneContainer(&TargetBones);
						PrevCurve.InitFrom(Output.Curve);
						FAnimationPoseData PrevData(PrevPose, PrevCurve, PrevAttributes);
						PrevSeq->GetAnimationPose(PrevData, FAnimExtractContext(static_cast<double>(PrevMatchedTime), true));

						const float RawAlpha = FMath::Clamp(BlendElapsedSec / FMath::Max(BlendDurationSec, 1.0e-3f), 0.0f, 1.0f);
						const float SmoothAlpha = FMath::SmoothStep(0.0f, 1.0f, RawAlpha);
						FAnimationRuntime::BlendTwoPosesTogetherInPlace(Result, PrevData, SmoothAlpha);
					}

					Total = 1.0f;
					bProxyMotionMatchingActive = true;

					// Anti-sync standing idle-break overlay over Motion Matching idle when stationary.
					if (IdleBreak.Clip != nullptr
						&& IdleBreak.Weight > 0.01f
						&& SmartParams.GroundSpeedCm < 12.0f
						&& IsClipCompatible(IdleBreak.Clip, TargetBones))
					{
						FCompactPose BreakPose;
						FBlendedCurve BreakCurve;
						UE::Anim::FStackAttributeContainer BreakAttributes;
						BreakPose.SetBoneContainer(&TargetBones);
						BreakCurve.InitFrom(Output.Curve);
						FAnimationPoseData BreakData(BreakPose, BreakCurve, BreakAttributes);
						IdleBreak.Clip->GetAnimationPose(BreakData, FAnimExtractContext(static_cast<double>(IdleBreak.Time), true));
						const float KeepBaseWeight = FMath::Clamp(1.0f - IdleBreak.Weight, 0.0f, 1.0f);
						FAnimationRuntime::BlendTwoPosesTogetherInPlace(Result, BreakData, KeepBaseWeight);
					}
				}
				else
				{
					CurrentMatchedClip.Reset();
					PrevMatchedClip.Reset();
					ProxyMatchedClipName = NAME_None;
					bProxyMotionMatchingActive = false;
					Total = EvaluateFallbackBase(Result);
				}
			}
			else
			{
				bProxyMotionMatchingActive = false;
				CurrentMatchedClip.Reset();
				PrevMatchedClip.Reset();
				CurrentMatchedDatabase.Reset();
				BlendElapsedSec = BlendDurationSec;
				Total = EvaluateFallbackBase(Result);
			}

			for (const USpaceAnimInstance::FSample& Sample : Additive)
			{
				if (!Sample.Clip || Sample.Weight <= 0.f || !Sample.Clip->IsValidAdditive() || !IsClipCompatible(Sample.Clip, TargetBones))
				{
					continue;
				}
				FCompactPose Pose;
				FBlendedCurve Curve;
				UE::Anim::FStackAttributeContainer Attributes;
				Pose.SetBoneContainer(&TargetBones);
				Curve.InitFrom(Output.Curve);
				FAnimationPoseData Extra(Pose, Curve, Attributes);
				Sample.Clip->GetAnimationPose(Extra, FAnimExtractContext(static_cast<double>(Sample.Time), true));
				FAnimationRuntime::AccumulateAdditivePose(Result, Extra, Sample.Weight, Sample.Clip->AdditiveAnimType);
			}
			Output.Pose.NormalizeRotations();
			if (Total > 0.f && Output.Pose.GetNumBones() > 0)
			{
				// Lock root bone (index 0) to Identity so root-motion Epic GASP clips
				// (M_Relaxed_Walk_Loop_*, M_Neutral_Run_Loop_*, M_interaction_bench_*, M_Neutral_Crouch_*)
				// evaluate cleanly in-place inside the physics-driven actor capsule with zero world drift!
				Output.Pose[FCompactPoseBoneIndex(0)] = FTransform::Identity;

				// Prevent any residual root-motion pelvis XY displacement during grounded locomotion
				// from jumping/shifting the 3P character laterally out of its physics capsule.
				if (bMetaHumanActive
					&& !bInSmartObject
					&& !bTraversalActiveProxy
					&& !ShipErgonomicProxy.bActive
					&& !bIsDeadProxy)
				{
					static const FName PelvisBoneName(TEXT("pelvis"));
					const FCompactPoseBoneIndex PelvisIdx = FindCompactBone(Output.Pose, PelvisBoneName);
					if (PelvisIdx.IsValid())
					{
						FTransform PelvisXf = Output.Pose[PelvisIdx];
						FVector PelvisLoc = PelvisXf.GetLocation();
						const double HorizDistSq = PelvisLoc.X * PelvisLoc.X + PelvisLoc.Y * PelvisLoc.Y;
						constexpr double SoftStartCm = 10.0;
						constexpr double MaxPelvisDriftCm = 14.0;
						if (HorizDistSq > (SoftStartCm * SoftStartCm))
						{
							const double HorizDist = FMath::Sqrt(HorizDistSq);
							const double Excess = HorizDist - SoftStartCm;
							const double Span = MaxPelvisDriftCm - SoftStartCm;
							// C^1 smooth asymptotic soft clamp: linear below SoftStartCm, approaches MaxPelvisDriftCm without a hard snap.
							const double ClampedDist = SoftStartCm + Span * (Excess / (Excess + Span));
							const double Scale = ClampedDist / HorizDist;
							PelvisLoc.X *= Scale;
							PelvisLoc.Y *= Scale;
							PelvisXf.SetLocation(PelvisLoc);
							Output.Pose[PelvisIdx] = PelvisXf;
						}
					}
				}
			}

			// Record evaluated base locomotion pose into PoseHistory for subsequent Motion Matching queries.
			if (bMetaHumanActive)
			{
				RecordPoseHistorySample(Output.Pose, LastDeltaSeconds);
			}

			// AAA Upgrade 3A: Upper-Body Bone-Masked Layered Blending (strictly above spine_01 / spine_02)
			// so players & NPCs can reload, equip, react to hits, and gesture while walking/running/crouching.
			if (UpperBody.Clip != nullptr && UpperBody.Weight > 1.0e-3f)
			{
				ApplyUpperBodyBoneMaskedLayer(Output.Pose, Output.Curve, UpperBody);
				Output.Pose.NormalizeRotations();
			}
			if (SpeechCue.bHandsFree && SpeechCue.HasPosture() && bMetaHumanActive && !bIsDeadProxy
				&& !bInAirProxy && !ShipErgonomicProxy.bActive && !bTraversalActiveProxy
				&& (!UpperBody.Clip || UpperBody.bSpeakingGesture))
			{
				// Carry the breath and the change of speaker below the neck.
				// Leave both feet and the seated pelvis exactly on their base.
				const TCHAR* Chain[] = {TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
				const float Shares[] = {.35f,.37f,.28f};
				ApplyDistributedLookAt(Output.Pose, SpeechCue.Turn, SpeechCue.Lean, Chain, Shares, 3, SpeechCue.Shift);
			}
			if (SmartParams.Standing.Loaded() && !bTraversalActiveProxy && SmartParams.bEnableFootLock)
			{
				const TCHAR* Chain[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03")};
				const float Shares[] = {.28f,.39f,.33f};
				ApplyDistributedLookAt(Output.Pose,static_cast<float>(SmartParams.Standing.Turn),0.f,Chain,Shares,3,
					static_cast<float>(SmartParams.Standing.Counter));
			}
			if ((SmartParams.WalkBank!=0.f || SmartParams.WalkTwist!=0.f) && !UpperBody.Clip && !bTraversalActiveProxy)
			{
				// Bring the inside shoulder into the turn. The neck keeps
				// the eyes level while the feet stay on their authored path.
				const TCHAR* Back[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03")};
				const float Torso[]={.32f,.41f,.27f};
				ApplyDistributedLookAt(Output.Pose,SmartParams.WalkTwist,0.f,Back,Torso,3,SmartParams.WalkBank);
				const TCHAR* Neck[]={TEXT("neck_01"),TEXT("neck_02")};
				const float Lift[]={.58f,.42f};
				ApplyDistributedLookAt(Output.Pose,-.74f*SmartParams.WalkTwist,0.f,Neck,Lift,2,-.83f*SmartParams.WalkBank);
			}

			// A clothed Street mesh plays the same measured walk as its
			// close relative. Keep the trunk counter-rotation under the
			// shoulder swing when changing distance.
			const bool bStreetMotion = !bMetaHumanActive && !bSealedHardSuit && !bIsDeadProxy && !Ride.bOn
				&& Total>0.f && !bInSmartObject && JacketFollowsBody(Shoulders,SmartParams);
			if (!bStreetMotion && USpaceAnimInstance::ShouldApplyStraightenSpine(bMetaHumanActive, bSealedHardSuit))
			{
				if (bMetaHumanActive)
				{
					GStraightenSpineMetaHumanCalls.fetch_add(1, std::memory_order_relaxed);
				}
				StraightenSpine(Output.Pose, 0.3f);
			}

			// Phase B procedural Smart-Object & MetaHuman Pose Layer (active seated/standing IK + pre-GASP fallback).
			// Runs cleanly without ever calling SitAstride() or StraightenSpine().
			FSmartObjectPoseParams EffectiveSmartParams = SmartParams;
			EffectiveSmartParams.bCarryFromChest = bMetaHumanActive && Shoulders.Active && Shoulders.Load.Depth>0.
				&& SmartParams.Overlay==ESpaceLocomotionOverlay::CarryCargoCrateTwoHand
				&& SmartParams.EffectiveStance==ESpaceStance::Unarmed && !SmartParams.FieldKit.Active
				&& !SmartParams.bInSmartObject && !bTraversalActiveProxy && !ShipErgonomicProxy.bActive && !Ride.bOn;
			if (bMetaHumanActive && !bIsDeadProxy)
			{
				if (bProxyMotionMatchingActive)
				{
					if (EffectiveSmartParams.CombatEval.bIsLowCover
						&& !(EffectiveSmartParams.CoverPeekMode == 1 && EffectiveSmartParams.CoverPeekBlendAlpha > 0.5f))
					{
						EffectiveSmartParams.bHasCrouchMocapBase = true;
					}
					if (EffectiveSmartParams.CombatEval.bCombatOrCarryActive
						&& !EffectiveSmartParams.CombatEval.bIsCrateCarry
						&& !EffectiveSmartParams.CombatEval.bIsHandToHandGuard)
					{
						EffectiveSmartParams.bHasArmedMocapBase = true;
					}
				}
				if (Total>0.f && !ShipErgonomicProxy.bActive && !bTraversalActiveProxy &&
					!EffectiveSmartParams.CombatEval.bCombatOrCarryActive && FMath::Abs(Breathing.ChestDeg)>.001f)
				{
					ApplyBreath(Output.Pose,Breathing);
				}
				ApplySmartObjectAndMetaHumanPoseLayer(Output.Pose, EffectiveSmartParams, Total > 0.f);

				// GASP Obstacle Traversal Ledge Hand-Plant IK (Vault / Hurdle / Mantle).
				if (bTraversalActiveProxy && bHasTraversalHandPlantComp && TraversalHandPlantIKAlphaProxy > 0.01f)
				{
					ApplyTraversalHandPlantIK(
						Output.Pose,
						TraversalActionProxy,
						TraversalHandPlantCompCm,
						TraversalLeftHandPlantCompCm,
						TraversalRightHandPlantCompCm,
						TraversalHandPlantIKAlphaProxy);
				}

				// Ship Ergonomic Cockpit / HOTAS / MFD / Turret / Engineering / Bunk / Ladder / EVA IK Layer.
				if (ShipErgonomicProxy.bActive)
				{
					ApplyShipErgonomicPoseLayer(Output.Pose, ShipErgonomicProxy);
				}

				// AAA Upgrade 2B: Procedural 5-Archetype Finger Grip Curl Solver (Rifle/Pistol/Cup/Datapad/Crate).
				ApplyHeldPropFingerCurl(
					Output.Pose,
					EffectiveSmartParams,
					SmoothedRightFingerGripAlpha,
					SmoothedLeftFingerGripAlpha,
					LastDeltaSeconds);

				Output.Pose.NormalizeRotations();
			}

			if (bMetaHumanActive && !bIsDeadProxy)
			{
				// Damped 4-segment MetaHuman look-at clamped strictly inside +/-70 deg:
				// spine_04 (15%) + neck_01 (25%) + head (35%) = 75% skeletal, remaining 25% driven by MetaHuman eyes.
				const float TargetYaw = FMath::Clamp(bHasLookTarget ? DampedYaw : HeadYaw, -MaxLookAtRad, MaxLookAtRad);
				float TargetPitch = FMath::Clamp(bHasLookTarget ? DampedPitch : HeadPitch, -MaxLookAtRad, MaxLookAtRad);
				const bool bInWeaponAds = (SmartParams.Overlay == ESpaceLocomotionOverlay::ArmedAimRifle)
					&& (SmartParams.EffectiveStance == ESpaceStance::Rifle || SmartParams.EffectiveStance == ESpaceStance::Pistol);
				if (bInWeaponAds && TargetPitch < 0.0f)
				{
					// Never let LookAt pull the head downward below horizontal eye level during ADS!
					TargetPitch = 0.0f;
				}
				if (FMath::Abs(TargetYaw) > 1.0e-4f || FMath::Abs(TargetPitch) > 1.0e-4f)
				{
					const TCHAR* MetaNames[3] = {TEXT("spine_04"), TEXT("neck_01"), TEXT("head")};
					// A late spinal turn would displace both wrists after the
					// grip solve. On this helm route that share to the neck.
					const float TorsoShare = ShipErgonomicProxy.bPalmFrames ? 0.f : .15f;
					const float MetaShares[3] = {TorsoShare, .4f-TorsoShare, .35f};
					ApplyDistributedLookAt(Output.Pose, TargetYaw * (1.f - DialogueAttention), TargetPitch * (1.f - DialogueAttention), MetaNames, MetaShares, 3);
				}
				if (DialogueAttention > 0.01f || RestingPosture > .01f)
				{
					AttendToSpeaker(Output.Pose, TargetYaw, TargetPitch, DialogueAttention, SpeechCue, RestingPosture);
				}
				if (SmartParams.GreetingSecondsLeft > 0.f)
				{
					ApplyRampGreeting(Output.Pose, SmartParams.GreetingSecondsLeft);
				}
				ApplyServiceGrip(Output.Pose, SmartParams);
				if ((SmartParams.Checkout.Active || SmartParams.Table.Active) && SmartParams.bInSmartObject && SmartParams.bHasRightHandLocal &&
					SmartParams.bHasLeftHandLocal && SmartParams.HandIKAlpha > .01f)
				{
					ApplyCheckoutPose(Output.Pose, SmartParams);
				}
				// A shopkeeper's right hand leaves and returns to the same
				// work surface. The supporting hand stays in contact.
				if (SmartParams.RoundHand.Active) { ApplyRoundHand(Output.Pose,SmartParams); }

				// Rifle ADS optic eye-line correction: Lyra's MH_MF_Rifle_Idle_ADS was authored for a low
				// iron-sight line (~+12.5 cm), craning neck_01/neck_02 forward and canting the cheek down
				// behind the receiver. SM_rifle v3's elevated top-rail holographic optic sits at +16.4..+17.1 cm
				// (+15.7..+18.5 cm window). Distribute +17.0 deg cervical/skull lift neck-first (neck_01 50%,
				// neck_02 35%, head 15%) plus gentle +4.0 deg upright un-cant (45% / 35% / 20%) so the head
				// rises naturally into a poised heads-up optic weld (~+2.05 cm higher than Pass 2's +9 deg,
				// ~+3.9 cm vs raw Lyra) without tilting the gaze skyward, clipping the stock, or affecting 1P ADS.
				if (bInWeaponAds
					&& SmartParams.EffectiveStance == ESpaceStance::Rifle
					&& !SmartParams.CombatEval.bIsWeaponPistol
					&& SmartParams.UpperBodySuppressWeaponIKAlpha < 0.5f)
				{
					const double AdsLiftAlpha = static_cast<double>(
						FMath::Clamp(1.0f - SmartParams.UpperBodySuppressWeaponIKAlpha * 2.0f, 0.0f, 1.0f));
					const double AdsHeadLiftRad = FMath::DegreesToRadians(17.0 * AdsLiftAlpha);
					const FQuat AdsHeadLiftQ = FQuat::FindBetweenNormals(
						FVector(0.0, 1.0, 0.0),
						FVector(0.0, FMath::Cos(AdsHeadLiftRad), FMath::Sin(AdsHeadLiftRad)));
					const double AdsUnrollRad = FMath::DegreesToRadians(4.0 * AdsLiftAlpha);
					const FQuat AdsUnrollQ = FQuat::FindBetweenNormals(
						FVector::UpVector,
						FVector(FMath::Sin(AdsUnrollRad), 0.0, FMath::Cos(AdsUnrollRad)));

					const bool bHasNeck02 = FindCompactBone(Output.Pose, FName(TEXT("neck_02"))).IsValid();
					if (bHasNeck02)
					{
						const FQuat Neck01Delta = (FQuat::Slerp(FQuat::Identity, AdsUnrollQ, 0.45)
							* FQuat::Slerp(FQuat::Identity, AdsHeadLiftQ, 0.50)).GetNormalized();
						const FQuat Neck02Delta = (FQuat::Slerp(FQuat::Identity, AdsUnrollQ, 0.35)
							* FQuat::Slerp(FQuat::Identity, AdsHeadLiftQ, 0.35)).GetNormalized();
						const FQuat HeadDelta = (FQuat::Slerp(FQuat::Identity, AdsUnrollQ, 0.20)
							* FQuat::Slerp(FQuat::Identity, AdsHeadLiftQ, 0.15)).GetNormalized();
						ApplyCompSpaceDeltaRotation(Output.Pose, FName(TEXT("neck_01")), Neck01Delta);
						ApplyCompSpaceDeltaRotation(Output.Pose, FName(TEXT("neck_02")), Neck02Delta);
						ApplyCompSpaceDeltaRotation(Output.Pose, FName(TEXT("head")), HeadDelta);
					}
					else
					{
						const FQuat Neck01Delta = (FQuat::Slerp(FQuat::Identity, AdsUnrollQ, 0.70)
							* FQuat::Slerp(FQuat::Identity, AdsHeadLiftQ, 0.75)).GetNormalized();
						const FQuat HeadDelta = (FQuat::Slerp(FQuat::Identity, AdsUnrollQ, 0.30)
							* FQuat::Slerp(FQuat::Identity, AdsHeadLiftQ, 0.25)).GetNormalized();
						ApplyCompSpaceDeltaRotation(Output.Pose, FName(TEXT("neck_01")), Neck01Delta);
						ApplyCompSpaceDeltaRotation(Output.Pose, FName(TEXT("head")), HeadDelta);
					}
				}
			}
			else if (!bMetaHumanActive && !bIsDeadProxy && (HeadYaw != 0.f || HeadPitch != 0.f))
			{
				// Legacy mannequin 2-bone neck/head gaze.
				const TCHAR* LegacyNames[2] = {TEXT("neck_01"), TEXT("head")};
				const float LegacyShares[2] = {0.4f, 0.6f};
				ApplyDistributedLookAt(Output.Pose, HeadYaw, HeadPitch, LegacyNames, LegacyShares, 2);
			}

			if (USpaceAnimInstance::ShouldApplySitAstride(Ride.bOn, bInSmartObject) && Ride.bLegsOnly)
			{
				if (bInSmartObject)
				{
					GSitAstrideSmartObjectCalls.fetch_add(1, std::memory_order_relaxed);
				}
				SitAstride(Output.Pose, Ride);
				Output.Pose.NormalizeRotations();
			}

			if (bStreetMotion)
			{
				FitJacket(Output.Pose,Shoulders,EffectiveSmartParams);
				Output.Pose.NormalizeRotations();
			}
			// AAA Upgrade 3C: Pose-Snapshot Mode-Transition Crossfade (0.20s SmoothStep)
			// Eliminates 1-frame pops whenever switching Motion Matching <-> Seated <-> Cover <-> CQC <-> Air.
			if (bMetaHumanActive)
			{
				const bool bIsSeatedBranch = SmartParams.bHasSeatedMocapBase
					|| (bInSmartObject && (SmartParams.bHasSeatHipTarget || IsSeatedSlotKind(SmartParams.ActiveSlotKind)));
				const bool bIsCoverBranch = SmartParams.CombatEval.bIsLowCover || SmartParams.CombatEval.bIsHighCover;
				const bool bIsCqcBranch = bMeleeStrikeOverride || SmartParams.CombatEval.bIsHandToHandGuard;

				ESpacePoseBranch CurrentBranch = ESpacePoseBranch::FallbackLocomotion;
				if (bIsDeadProxy)
				{
					CurrentBranch = ESpacePoseBranch::Death;
				}
				else if (bTraversalActiveProxy)
				{
					CurrentBranch = ESpacePoseBranch::Traversal;
				}
				else if (bInAirProxy)
				{
					CurrentBranch = ESpacePoseBranch::Air;
				}
				else if (ShipErgonomicProxy.bActive)
				{
					CurrentBranch = ESpacePoseBranch::ShipErgonomic;
				}
				else if (bIsSeatedBranch)
				{
					CurrentBranch = ESpacePoseBranch::Seated;
				}
				else if (bIsCoverBranch)
				{
					CurrentBranch = ESpacePoseBranch::Cover;
				}
				else if (bIsCqcBranch)
				{
					CurrentBranch = ESpacePoseBranch::CQC;
				}
				else if (bProxyMotionMatchingActive)
				{
					CurrentBranch = ESpacePoseBranch::MotionMatching;
				}

				const int32 NumBones = Output.Pose.GetNumBones();
				const float PilotFade = static_cast<float>(SmartParams.Transition.Crossfade);
				if (LastPoseBranch != ESpacePoseBranch::None
					&& (LastPoseBranch != CurrentBranch || PilotFade > 0.f || SmartParams.Posture.Started)
					&& LastEvaluatedPoseLocal.Num() == NumBones)
				{
					ModeFadeSnapshotLocal = LastEvaluatedPoseLocal;
					ModeFadeElapsedSec = 0.0f;
					const auto Locomotion = [](ESpacePoseBranch Branch)
					{
						return Branch == ESpacePoseBranch::MotionMatching || Branch == ESpacePoseBranch::FallbackLocomotion;
					};
					// A frozen pose consumes most of a footfall at running speed.
					// Body modes may take their time. Switching gait sources may not.
					ModeFadeLength = Locomotion(LastPoseBranch) && Locomotion(CurrentBranch)
						? FMath::Clamp(.14f-.00024f*SmartParams.GroundSpeedCm, .054f, .14f) : ModeFadeDurationSec;
					if (PilotFade > 0.f && Locomotion(LastPoseBranch) && Locomotion(CurrentBranch))
					{
						ModeFadeLength = PilotFade;
					}
					if (SmartParams.Posture.Started) { ModeFadeLength=.134f; }
				}
				LastPoseBranch = CurrentBranch;

				if (ModeFadeElapsedSec < ModeFadeLength && ModeFadeSnapshotLocal.Num() == NumBones)
				{
					ModeFadeElapsedSec += FMath::Max(LastDeltaSeconds, 0.0f);
					const float RawFadeT = FMath::Clamp(ModeFadeElapsedSec / ModeFadeLength, 0.0f, 1.0f);
					const float SmoothFadeT = FMath::SmoothStep(0.0f, 1.0f, RawFadeT);
					if (SmoothFadeT < 0.999f)
					{
						for (int32 i = 0; i < NumBones; ++i)
						{
							FTransform& Dst = Output.Pose[FCompactPoseBoneIndex(i)];
							const FTransform& Src = ModeFadeSnapshotLocal[i];
							Dst.SetTranslation(FMath::Lerp(Src.GetTranslation(), Dst.GetTranslation(), static_cast<double>(SmoothFadeT)));
							Dst.SetRotation(FQuat::Slerp(Src.GetRotation(), Dst.GetRotation(), static_cast<double>(SmoothFadeT)).GetNormalized());
							Dst.SetScale3D(FMath::Lerp(Src.GetScale3D(), Dst.GetScale3D(), static_cast<double>(SmoothFadeT)));
						}
					}
				}

				if (Total > 0.f && NumBones > 0)
				{
					Output.Pose[FCompactPoseBoneIndex(0)] = FTransform::Identity;
				}
				Output.Pose.NormalizeRotations();

				LastEvaluatedPoseLocal.SetNumUninitialized(NumBones);
				for (int32 i = 0; i < NumBones; ++i)
				{
					LastEvaluatedPoseLocal[i] = Output.Pose[FCompactPoseBoneIndex(i)];
				}

				// Keep the transition snapshot before the procedural foot pass.
				// Capturing the solved knees feeds the previous correction back
				// into the next frame. Blending after IK also releases a planted
				// boot as soon as the pose source changes at a stop or reversal.
				if (!bIsDeadProxy && !Ride.bOn)
				{
					ApplyUniversalFootLockIK(Output.Pose, EffectiveSmartParams, SmoothedFootPelvisDropCm, StrideAnchors, LastDeltaSeconds);
					FitJacket(Output.Pose,Shoulders,EffectiveSmartParams,UpperBody.bSpeakingGesture ? UpperBody.Weight : 0.f,
						Total>0.f ? FMath::Max(UpperBody.Weight,IdleBreak.Weight) : 1.f);
					if (CurrentBranch==ESpacePoseBranch::Seated && Total>0.f && EffectiveSmartParams.bHasSeatedMocapBase
						&& EffectiveSmartParams.BenchFeet.Active)
					{
						ApplyBenchContacts(Output.Pose,EffectiveSmartParams);
					}
					if (bMetaHumanActive && SmartParams.FieldKit.Active) { ApplyCourierGrip(Output.Pose,SmartParams.FieldKit); }
					else if (SmartParams.ScannerGrip > .001f) { ApplyReceiverGrip(Output.Pose,SmartParams); }
					else if (bMetaHumanActive && SmartParams.Panel.Touch.Weight>.001) { ApplyPanelPress(Output.Pose,SmartParams.Panel); }
					else if (Total>0.f && bMetaHumanActive && UpperBody.Weight<.001f && IdleBreak.Weight<.001f)
					{
						RelaxWalkingHands(Output.Pose,EffectiveSmartParams);
					}
					Output.Pose.NormalizeRotations();
				}
				else { StrideAnchors = {}; }
			}

			return true;
		}

		TArray<USpaceAnimInstance::FSample> Base;
		TArray<USpaceAnimInstance::FSample> Additive;
		USpaceAnimInstance::FSample UpperBody;
		USpaceAnimInstance::FSample IdleBreak;
		FSpaceRidePose Ride;
		float HeadYaw = 0.f;
		float HeadPitch = 0.f;
		bool bMetaHumanActive = false;
		bool bSealedHardSuit = false;
		bool bInSmartObject = false;
		bool bHasLookTarget = false;
		bool bInAirProxy = false;
		bool bIsDeadProxy = false;
		bool bMeleeStrikeOverride = false;
		float DampedYaw = 0.f;
		float DampedPitch = 0.f;
		float DialogueAttention = 0.f;
		SpaceRespiration::FPose Breathing;
		float RestingPosture = 0.f;
		SpaceSpeech::FCue SpeechCue;
		float ProxyClockSec = 0.f;
		bool bProxyClockSeeded = false;
		float ProxyStridePhase = 0.f;
		float LastDeltaSeconds = 0.016f;
		FSmartObjectPoseParams SmartParams;
		SpaceShoulders::FRig Shoulders;

		// GASP Obstacle Traversal & Ship Ergonomic IK Proxy State
		bool bTraversalActiveProxy = false;
		TWeakObjectPtr<const UAnimSequence> TraversalClipProxy;
		ESpaceTraversalAction TraversalActionProxy = ESpaceTraversalAction::None;
		float TraversalClipTimeSecProxy = 0.0f;
		float TraversalNormalizedTimeProxy = 0.0f;
		float TraversalWarpAlphaProxy = 0.0f;
		float TraversalHandPlantIKAlphaProxy = 0.0f;
		bool bHasTraversalHandPlantComp = false;
		FVector TraversalHandPlantCompCm = FVector::ZeroVector;
		FVector TraversalLeftHandPlantCompCm = FVector::ZeroVector;
		FVector TraversalRightHandPlantCompCm = FVector::ZeroVector;
		FShipErgonomicProxyParams ShipErgonomicProxy;

		// AAA Universal Foot-Lock, Finger Grip & 0.20s Mode-Transition Crossfade Proxy State
		float SmoothedFootPelvisDropCm = 0.0f;
		FStrideAnchors StrideAnchors;
		float SmoothedRightFingerGripAlpha = 0.0f;
		float SmoothedLeftFingerGripAlpha = 0.0f;
		ESpacePoseBranch LastPoseBranch = ESpacePoseBranch::None;
		TArray<FTransform> LastEvaluatedPoseLocal;
		TArray<FTransform> ModeFadeSnapshotLocal;
		float ModeFadeElapsedSec = 0.20f;
		static constexpr float ModeFadeDurationSec = 0.20f;
		float ModeFadeLength = ModeFadeDurationSec;

		// Native UE 5.8 PoseSearch Motion Matching proxy state
		const UObject* OwnerAnimObject = nullptr;
		TWeakObjectPtr<const UPoseSearchDatabase> ActiveDatabase;
		TWeakObjectPtr<const UPoseSearchDatabase> CurrentMatchedDatabase;
		TWeakObjectPtr<const UAnimSequence> CurrentMatchedClip;
		TWeakObjectPtr<const UAnimSequence> PrevMatchedClip;
		float CurrentMatchedTime = 0.0f;
		float PrevMatchedTime = 0.0f;
		float BlendElapsedSec = 0.18f;
		float BlendDurationSec = 0.18f;
		float SearchCooldownSec = 0.0f;
		FVector2D DesiredVelLocalCm = FVector2D::ZeroVector;
		FVector2D LastSearchDesiredVelLocalCm = FVector2D::ZeroVector;
		TWeakObjectPtr<const UPoseSearchDatabase> LastAttemptDatabase;
		FTransformTrajectory DesiredTrajectoryCharLocal;
		UE::PoseSearch::FPoseHistory PoseHistory;
		bool bPoseHistoryNeedsReset = true;
		bool bPoseHistorySeeded = false;

		// Telemetry mirrored back to USpaceAnimInstance on Game Thread
		bool bProxyMotionMatchingActive = false;
		FName ProxyMatchedDatabaseName = NAME_None;
		FName ProxyMatchedClipName = NAME_None;
		float ProxyLastPoseCost = 0.0f;
		int32 ProxySearchCount = 0;
	};
}

FAnimInstanceProxy* USpaceAnimInstance::CreateAnimInstanceProxy()
{
	return new FSpaceAnimProxy(this);
}

FVector2D USpaceAnimInstance::ProjectVelocityToPlanetTangent(
	const FVector& WorldVelCm,
	const FVector& ActorForward,
	const FVector& PlanetUpWorld)
{
	FVector TangentFwd = FVector::ForwardVector;
	FVector TangentRight = FVector::RightVector;
	FVector SafeUp = FVector::UpVector;
	BuildPlanetTangentBasis(ActorForward, PlanetUpWorld, TangentFwd, TangentRight, SafeUp);
	return FVector2D(
		FVector::DotProduct(WorldVelCm, TangentFwd),
		FVector::DotProduct(WorldVelCm, TangentRight));
}

void USpaceAnimInstance::BuildLocalTangentTrajectory(
	const FVector2D& CurrentVelLocalCm,
	const FVector2D& DesiredVelLocalCm,
	const float FacingYawDeltaRad,
	TArray<FVector2D>& OutSamplePositionsCm,
	TArray<float>& OutSampleYawRad)
{
	static constexpr float SampleTimesSec[6] = {-0.40f, -0.20f, 0.0f, 0.20f, 0.40f, 0.80f};
	static constexpr double VelEaseTauSec = 0.35;
	static constexpr double YawEaseTauSec = 0.35;

	OutSamplePositionsCm.Reset(6);
	OutSampleYawRad.Reset(6);

	const double ClampedYaw = FMath::Clamp(static_cast<double>(FacingYawDeltaRad), -static_cast<double>(UE_PI), static_cast<double>(UE_PI));
	for (int32 Idx = 0; Idx < 6; ++Idx)
	{
		const double T = static_cast<double>(SampleTimesSec[Idx]);
		if (T < 0.0)
		{
			OutSamplePositionsCm.Add(CurrentVelLocalCm * T);
			OutSampleYawRad.Add(0.0f);
		}
		else if (T <= 1.0e-6)
		{
			OutSamplePositionsCm.Add(FVector2D::ZeroVector);
			OutSampleYawRad.Add(0.0f);
		}
		else
		{
			const double DecayVel = 1.0 - FMath::Exp(-T / VelEaseTauSec);
			const FVector2D Pos = DesiredVelLocalCm * T + (CurrentVelLocalCm - DesiredVelLocalCm) * (VelEaseTauSec * DecayVel);
			const double DecayYaw = 1.0 - FMath::Exp(-T / YawEaseTauSec);
			OutSamplePositionsCm.Add(Pos);
			OutSampleYawRad.Add(static_cast<float>(ClampedYaw * DecayYaw));
		}
	}
}

FTransformTrajectory USpaceAnimInstance::BuildTangentTrajectory(
	const FVector2D& DesiredVelLocalCm,
	const float FacingYawDeltaRad,
	const float CurrentSpeedCm)
{
	static constexpr float SampleTimesSec[7] = {-0.4f, -0.2f, -0.1f, 0.0f, 0.2f, 0.4f, 0.6f};
	static constexpr double VelEaseTauSec = 0.35;
	static constexpr double YawEaseTauSec = 0.35;

	FTransformTrajectory Trajectory;
	Trajectory.Samples.Reserve(7);

	const double SafeCurrentSpeed = FMath::Max(static_cast<double>(CurrentSpeedCm), 0.0);
	const double DesiredSpeed = DesiredVelLocalCm.Size();
	FVector2D CurrentVelLocalCm = FVector2D::ZeroVector;
	if (SafeCurrentSpeed > 1.0e-3)
	{
		if (DesiredSpeed > 1.0e-3)
		{
			CurrentVelLocalCm = (DesiredVelLocalCm / DesiredSpeed) * SafeCurrentSpeed;
		}
		else
		{
			CurrentVelLocalCm = FVector2D(SafeCurrentSpeed, 0.0);
		}
	}

	const double ClampedYaw = FMath::Clamp(
		static_cast<double>(FacingYawDeltaRad),
		-static_cast<double>(UE_PI),
		static_cast<double>(UE_PI));

	for (int32 Idx = 0; Idx < 7; ++Idx)
	{
		const double T = static_cast<double>(SampleTimesSec[Idx]);
		FTransformTrajectorySample Sample;
		Sample.TimeInSeconds = SampleTimesSec[Idx];

		if (T < 0.0)
		{
			const FVector2D PastPos = CurrentVelLocalCm * T;
			Sample.Position = FVector(PastPos.X, PastPos.Y, 0.0);
			Sample.Facing = FQuat::Identity;
		}
		else if (T <= 1.0e-6)
		{
			Sample.Position = FVector::ZeroVector;
			Sample.Facing = FQuat::Identity;
		}
		else
		{
			const double DecayVel = 1.0 - FMath::Exp(-T / VelEaseTauSec);
			const FVector2D FuturePos = DesiredVelLocalCm * T + (CurrentVelLocalCm - DesiredVelLocalCm) * (VelEaseTauSec * DecayVel);
			const double DecayYaw = 1.0 - FMath::Exp(-T / YawEaseTauSec);
			Sample.Position = FVector(FuturePos.X, FuturePos.Y, 0.0);
			Sample.Facing = FQuat(FVector::UpVector, ClampedYaw * DecayYaw).GetNormalized();
		}

		Trajectory.Samples.Add(Sample);
	}

	return Trajectory;
}

FString USpaceAnimInstance::SelectMotionMatchingDatabasePath(
	const FSpaceNpcAnimBridgeState& InBridge,
	const ESpaceStance InStance,
	const float SpeedCmPerSec)
{
	// Fixed Smart-Object slots (seats, consoles, bunks, fixed cover peeks) use dedicated contextual clips + IK.
	if (InBridge.bInSmartObjectSlot)
	{
		return FString();
	}

	const ESpaceLocomotionOverlay Overlay = InBridge.LayerSpec.Overlay;
	if (Overlay == ESpaceLocomotionOverlay::SeatedPilotPrimary
		|| Overlay == ESpaceLocomotionOverlay::SeatedEngineeringSecondary
		|| Overlay == ESpaceLocomotionOverlay::SeatedBarDrink
		|| Overlay == ESpaceLocomotionOverlay::SeatedDinerEat
		|| Overlay == ESpaceLocomotionOverlay::SeatedTransitIdle
		|| Overlay == ESpaceLocomotionOverlay::OperateWallPanel)
	{
		return FString();
	}

	if (Overlay == ESpaceLocomotionOverlay::CarryCargoCrateTwoHand)
	{
		return FString(DbPathCarryCargoCrate);
	}
	if (Overlay == ESpaceLocomotionOverlay::CombatCoverHigh)
	{
		return FString(DbPathCombatCoverHigh);
	}
	if (Overlay == ESpaceLocomotionOverlay::CombatCoverLow)
	{
		return FString(DbPathCombatCoverLow);
	}
	if (Overlay == ESpaceLocomotionOverlay::HandToHandGuard)
	{
		return FString(DbPathCombatUnarmedCQC);
	}
	if (Overlay == ESpaceLocomotionOverlay::ArmedAimRifle)
	{
		return (SpeedCmPerSec >= 260.0f)
			? FString(DbPathArmedRifleLowReady)
			: FString(DbPathArmedRifleADS);
	}
	if (Overlay == ESpaceLocomotionOverlay::ArmedPatrolRifleLow
		|| InStance == ESpaceStance::Rifle
		|| InStance == ESpaceStance::Pistol)
	{
		return FString(DbPathArmedRifleLowReady);
	}

	if (SpeedCmPerSec >= 260.0f)
	{
		return FString(DbPathUnarmedJogSprint);
	}
	if (SpeedCmPerSec >= 140.0f)
	{
		return FString(DbPathUnarmedWalkBrisk);
	}
	return FString(DbPathUnarmedWalkRelaxed);
}

TArray<FString> USpaceAnimInstance::GetAllCanonicalMotionMatchingDatabasePaths()
{
	TArray<FString> Out;
	Out.Reserve(UE_ARRAY_COUNT(AllPopulatedMotionMatchingDatabases));
	for (const TCHAR* DbPath : AllPopulatedMotionMatchingDatabases)
	{
		Out.Add(FString(DbPath));
	}
	return Out;
}

void USpaceAnimInstance::SyncMotionMatchingTelemetryFromProxy(
	const bool bInActive,
	const FName InDatabaseName,
	const FName InClipName,
	const float InPoseCost,
	const int32 InSearchCount)
{
	bBpMotionMatchingActive = bInActive;
	BpMotionMatchedDatabaseName = InDatabaseName;
	BpMotionMatchedClipName = InClipName;
	BpMotionMatchPoseCost = InPoseCost;
	BpMotionMatchSearchCount = InSearchCount;
}

void USpaceAnimInstance::EnsureMotionMatchingDatabasesLoaded()
{
	if (bMotionMatchingDatabasesAttemptedLoad)
	{
		return;
	}
	bMotionMatchingDatabasesAttemptedLoad = true;
	PoseSearchDatabases.Reset();

	int32 LoadedCount = 0;
	int32 IndexedDbCount = 0;
	int32 TotalIndexedPoses = 0;
	for (const TCHAR* DbPath : AllPopulatedMotionMatchingDatabases)
	{
		const FString PathStr(DbPath);
		if (!FPackageName::DoesPackageExist(PathStr))
		{
			continue;
		}
		UPoseSearchDatabase* LoadedDb = FindObject<UPoseSearchDatabase>(nullptr, DbPath);
		if (!LoadedDb)
		{
			LoadedDb = LoadObject<UPoseSearchDatabase>(nullptr, DbPath, nullptr, LOAD_Quiet | LOAD_NoWarn);
		}
		if (IsValid(LoadedDb))
		{
			PoseSearchDatabases.Add(FName(DbPath), LoadedDb);
			++LoadedCount;
			if (IsValid(LoadedDb->Schema.Get()) && LoadedDb->GetNumAnimationAssets() > 0)
			{
				bool bIndexReady = true;
#if WITH_EDITOR
				const UE::PoseSearch::EAsyncBuildIndexResult BuildRes =
					UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
						LoadedDb,
						UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest);
				bIndexReady = (BuildRes == UE::PoseSearch::EAsyncBuildIndexResult::Success);
#endif
				if (bIndexReady)
				{
					const int32 NumPoses = LoadedDb->GetSearchIndex().GetNumPoses();
					if (NumPoses > 0)
					{
						++IndexedDbCount;
						TotalIndexedPoses += NumPoses;
					}
				}
			}
		}
	}

	static bool bLoggedMotionMatchingLoad = false;
	if (!bLoggedMotionMatchingLoad && LoadedCount > 0)
	{
		bLoggedMotionMatchingLoad = true;
		UE_LOG(LogTemp, Display,
			TEXT("[SpaceAnimInstance] PoseSearch runtime cache ready: %d/11 databases loaded, %d indexed (%d total poses)"),
			LoadedCount,
			IndexedDbCount,
			TotalIndexedPoses);
	}
}

void USpaceAnimInstance::ComputeClampedLookAtAngles(
	const FVector& ActorLocationCm,
	const FVector& ActorForward,
	const FVector& PlanetUpWorld,
	const FVector& LookAtWorldCm,
	float& OutYawRad,
	float& OutPitchRad)
{
	FVector TangentFwd = FVector::ForwardVector;
	FVector TangentRight = FVector::RightVector;
	FVector SafeUp = FVector::UpVector;
	BuildPlanetTangentBasis(ActorForward, PlanetUpWorld, TangentFwd, TangentRight, SafeUp);

	const FVector EyeOriginCm = ActorLocationCm + SafeUp * 68.0;
	const FVector Delta = LookAtWorldCm - EyeOriginCm;
	if (Delta.IsNearlyZero(1.0e-3))
	{
		OutYawRad = 0.0f;
		OutPitchRad = 0.0f;
		return;
	}

	const double FwdDot = FVector::DotProduct(Delta, TangentFwd);
	const double RightDot = FVector::DotProduct(Delta, TangentRight);
	const double UpDot = FVector::DotProduct(Delta, SafeUp);
	const double HorizCm = FMath::Sqrt(FwdDot * FwdDot + RightDot * RightDot);

	OutYawRad = FMath::Clamp(static_cast<float>(FMath::Atan2(RightDot, FwdDot)), -MaxLookAtRad, MaxLookAtRad);
	OutPitchRad = FMath::Clamp(static_cast<float>(FMath::Atan2(UpDot, FMath::Max(HorizCm, 1.0))), -MaxLookAtRad, MaxLookAtRad);
}

FVector USpaceAnimInstance::ProjectCoverNormalToTangentPlane(
	const FVector& CoverNormalWorld,
	const FVector& PlanetUpWorld)
{
	if (CoverNormalWorld.IsNearlyZero(1.0e-6))
	{
		return FVector::ZeroVector;
	}
	const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector TangentProj = CoverNormalWorld - SafeUp * FVector::DotProduct(CoverNormalWorld, SafeUp);
	if (TangentProj.IsNearlyZero(1.0e-6))
	{
		return FVector::ZeroVector;
	}
	return TangentProj.GetSafeNormal();
}

FSpaceCombatOverlayEval USpaceAnimInstance::ComputeCombatOverlayWeights(const FSpaceNpcAnimBridgeState& InBridge)
{
	FSpaceCombatOverlayEval Out;
	Out.CapsuleHalfHeightCm = HighCoverCapsuleHalfHeightCm;
	Out.bIsWeaponPistol = InBridge.bWeaponPistol;

	const ESpaceLocomotionOverlay Overlay = InBridge.LayerSpec.Overlay;
	const bool bHasExplicitForegrip = InBridge.WeaponForegripIKAlpha > 0.0f;
	const float ExplicitForegrip = FMath::Clamp(InBridge.WeaponForegripIKAlpha, 0.0f, 1.0f);
	const float ClampedYaw = FMath::Clamp(InBridge.AimOffsetYawDeg, -AimOffsetYawLimitDeg, AimOffsetYawLimitDeg);
	const float ClampedPitch = FMath::Clamp(InBridge.AimOffsetPitchDeg, AimOffsetPitchMinDeg, AimOffsetPitchMaxDeg);

	switch (Overlay)
	{
	case ESpaceLocomotionOverlay::ArmedPatrolRifleLow:
		Out.bCombatOrCarryActive = true;
		Out.ClavicleBlendWeight = 1.0f;
		Out.RightHandIKWeight = 0.95f;
		Out.RightHandSocketName = FName(TEXT("WeaponGrip_R"));
		Out.ClampedAimYawDeg = ClampedYaw;
		Out.ClampedAimPitchDeg = ClampedPitch;
		if (InBridge.bWeaponPistol)
		{
			// Pistol low-ready patrol: single-hand right hold, left arm free.
			Out.Spine02BlendWeight = 0.95f;
			Out.LeftHandIKWeight = 0.0f;
			Out.LeftHandSocketName = NAME_None;
			Out.bUseTwoHandGrip = false;
			Out.MuzzlePitchDeg = -28.0f;
			Out.MuzzleYawDeg = 18.0f;
		}
		else
		{
			// Rifle low-ready patrol: WeaponGrip_R (0.95) + WeaponForegrip_L (1.0, [0.28, 0, -0.02] m).
			Out.Spine02BlendWeight = 0.90f;
			Out.LeftHandIKWeight = bHasExplicitForegrip ? ExplicitForegrip : 1.0f;
			Out.LeftHandSocketName = FName(TEXT("WeaponForegrip_L"));
			Out.LeftHandOffsetLocalM = FVector(0.28, 0.0, -0.02);
			Out.bUseTwoHandGrip = true;
			Out.MuzzlePitchDeg = -28.0f;
			Out.MuzzleYawDeg = 22.0f;
		}
		break;

	case ESpaceLocomotionOverlay::ArmedAimRifle:
		Out.bCombatOrCarryActive = true;
		Out.ClavicleBlendWeight = 1.0f;
		Out.RightHandIKWeight = 1.0f;
		Out.RightHandSocketName = FName(TEXT("WeaponGrip_R"));
		Out.ClampedAimYawDeg = ClampedYaw;
		Out.ClampedAimPitchDeg = ClampedPitch;
		Out.bUseTwoHandGrip = true;
		if (InBridge.bWeaponPistol)
		{
			// Pistol ADS: Weaver / Isosceles two-hand support grip (0.95 weight).
			Out.Spine02BlendWeight = 0.95f;
			Out.LeftHandIKWeight = bHasExplicitForegrip ? ExplicitForegrip : 0.95f;
			Out.LeftHandSocketName = FName(TEXT("PistolSupport_L"));
			Out.LeftHandOffsetLocalM = FVector(0.05, -0.02, -0.01);
		}
		else
		{
			// Rifle ADS: 8-way AimOffset + locked WeaponForegrip_L ([0.31, -0.01, -0.015] m).
			Out.Spine02BlendWeight = 1.0f;
			Out.LeftHandIKWeight = bHasExplicitForegrip ? ExplicitForegrip : 1.0f;
			Out.LeftHandSocketName = FName(TEXT("WeaponForegrip_L"));
			Out.LeftHandOffsetLocalM = FVector(0.31, -0.01, -0.015);
		}
		break;

	case ESpaceLocomotionOverlay::CarryCargoCrateTwoHand:
		Out.bCombatOrCarryActive = true;
		Out.bIsCrateCarry = true;
		Out.bUseTwoHandGrip = true;
		Out.Spine02BlendWeight = 1.0f;
		Out.ClavicleBlendWeight = 1.0f;
		Out.RightHandIKWeight = 1.0f;
		Out.LeftHandIKWeight = 1.0f;
		Out.RightHandSocketName = FName(TEXT("CrateHandle_R"));
		Out.LeftHandSocketName = FName(TEXT("CrateHandle_L"));
		Out.LeftHandOffsetLocalM = FVector(0.28, -0.26, 0.08);
		Out.RightHandOffsetLocalM = FVector(0.28, 0.26, 0.08);
		break;

	case ESpaceLocomotionOverlay::CombatCoverLow:
		Out.bCombatOrCarryActive = true;
		Out.bIsLowCover = true;
		Out.bUseTwoHandGrip = true;
		Out.Spine02BlendWeight = 0.85f;
		Out.ClavicleBlendWeight = 0.95f;
		Out.RightHandIKWeight = 0.90f;
		Out.LeftHandIKWeight = bHasExplicitForegrip ? ExplicitForegrip : 0.95f;
		Out.RightHandSocketName = FName(TEXT("WeaponGrip_R"));
		Out.LeftHandSocketName = InBridge.bWeaponPistol ? FName(TEXT("PistolSupport_L")) : FName(TEXT("WeaponForegrip_L"));
		Out.CoverBraceSocketName = FName(TEXT("CoverLipBrace_L"));
		Out.LeftHandOffsetLocalM = InBridge.bWeaponPistol ? FVector(0.05, -0.02, -0.01) : FVector(0.27, -0.01, -0.02);
		Out.CapsuleHalfHeightCm = LowCoverCapsuleHalfHeightCm;
		Out.CoverPelvisDropCm = HighCoverCapsuleHalfHeightCm - LowCoverCapsuleHalfHeightCm; // 26 cm crouch drop
		if (InBridge.CoverPeekMode == 1)
		{
			Out.CoverPeekOffsetLocalM = FVector(0.0, 0.0, static_cast<double>(LowCoverPopUpOffsetM));
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		else if (InBridge.CoverPeekMode == 2)
		{
			Out.CoverPeekOffsetLocalM = FVector(0.18, -static_cast<double>(CoverSideLeanOffsetM), 0.10);
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		else if (InBridge.CoverPeekMode == 3)
		{
			Out.CoverPeekOffsetLocalM = FVector(0.18, static_cast<double>(CoverSideLeanOffsetM), 0.10);
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		else if (!InBridge.bInSmartObjectSlot)
		{
			// Manual crouch outside a fixed cover slot still drives CrouchAimGrid cleanly.
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		break;

	case ESpaceLocomotionOverlay::CombatCoverHigh:
		Out.bCombatOrCarryActive = true;
		Out.bIsHighCover = true;
		Out.bUseTwoHandGrip = true;
		Out.Spine02BlendWeight = 0.90f;
		Out.ClavicleBlendWeight = 0.95f;
		Out.RightHandIKWeight = 0.95f;
		Out.LeftHandIKWeight = bHasExplicitForegrip ? ExplicitForegrip : 0.95f;
		Out.RightHandSocketName = FName(TEXT("WeaponGrip_R"));
		Out.LeftHandSocketName = InBridge.bWeaponPistol ? FName(TEXT("PistolSupport_L")) : FName(TEXT("WeaponForegrip_L"));
		Out.CoverBraceSocketName = FName(TEXT("CoverWallBrace_L"));
		Out.LeftHandOffsetLocalM = InBridge.bWeaponPistol ? FVector(0.05, -0.02, -0.01) : FVector(0.29, -0.01, -0.015);
		Out.CapsuleHalfHeightCm = HighCoverCapsuleHalfHeightCm;
		Out.CoverPelvisDropCm = 0.0f;
		if (InBridge.CoverPeekMode == 2)
		{
			Out.CoverPeekOffsetLocalM = FVector(0.18, -static_cast<double>(CoverSideLeanOffsetM), 0.0);
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		else if (InBridge.CoverPeekMode == 3)
		{
			Out.CoverPeekOffsetLocalM = FVector(0.18, static_cast<double>(CoverSideLeanOffsetM), 0.0);
			Out.ClampedAimYawDeg = ClampedYaw;
			Out.ClampedAimPitchDeg = ClampedPitch;
		}
		break;

	case ESpaceLocomotionOverlay::HandToHandGuard:
		Out.bCombatOrCarryActive = true;
		Out.bIsHandToHandGuard = true;
		Out.bUseTwoHandGrip = false;
		Out.Spine02BlendWeight = 0.95f;
		Out.ClavicleBlendWeight = 1.0f;
		Out.RightHandIKWeight = 0.0f;
		Out.LeftHandIKWeight = 0.0f;
		Out.LeftHandOffsetLocalM = FVector(0.24, -0.14, 0.22);
		Out.RightHandOffsetLocalM = FVector(0.16, 0.15, 0.20);
		break;

	default:
		// All VS1 civilian / social / seated overlays stay strictly neutral (zero VS1 perturbation).
		break;
	}

	return Out;
}

void USpaceAnimInstance::StepRecoilRecovery(
	float& InOutRecoilTimerSec,
	const float DeltaSeconds,
	float& OutKickbackCm,
	float& OutPitchDeg,
	const float RecoveryDurationSec)
{
	const float SafeDur = FMath::Max(RecoveryDurationSec, 1.0e-3f);
	InOutRecoilTimerSec = FMath::Clamp(InOutRecoilTimerSec - FMath::Max(DeltaSeconds, 0.0f), 0.0f, SafeDur);
	const float Norm = InOutRecoilTimerSec / SafeDur;
	const float Ease = Norm * Norm; // Crisp exponential-feel quadratic recovery hitting exact 0 at SafeDur
	OutKickbackCm = RifleRecoilKickbackCm * Ease;
	OutPitchDeg = RifleRecoilPitchDeg * Ease;
}

void USpaceAnimInstance::StepMeleeStrikePulse(
	float& InOutStrikeTimerSec,
	const float DeltaSeconds,
	float& OutStrikeAlpha,
	const float StrikeDurationSec)
{
	const float SafeDur = FMath::Max(StrikeDurationSec, 1.0e-3f);
	InOutStrikeTimerSec = FMath::Clamp(InOutStrikeTimerSec - FMath::Max(DeltaSeconds, 0.0f), 0.0f, SafeDur);
	OutStrikeAlpha = (InOutStrikeTimerSec > 0.0f) ? (InOutStrikeTimerSec / SafeDur) : 0.0f;
}

FName USpaceAnimInstance::NormalizeMetaHumanClipAlias(const FName InAssetName)
{
	if (InAssetName.IsNone())
	{
		return NAME_None;
	}
	const FString NameStr = InAssetName.ToString();
	if (NameStr.Len() > 3 && NameStr.StartsWith(TEXT("MH_"), ESearchCase::IgnoreCase))
	{
		return FName(*NameStr.Mid(3));
	}
	return InAssetName;
}

FName USpaceAnimInstance::ResolvePreferredClipName(
	const TArray<FName>& CandidateNames,
	const TSet<FName>& AvailableNames,
	const bool bPreferMetaHuman)
{
	if (CandidateNames.IsEmpty() || AvailableNames.IsEmpty())
	{
		return NAME_None;
	}

	for (const FName Candidate : CandidateNames)
	{
		if (Candidate.IsNone())
		{
			continue;
		}
		const FName BaseAlias = NormalizeMetaHumanClipAlias(Candidate);
		const FName PrefixedName(*FString::Printf(TEXT("MH_%s"), *BaseAlias.ToString()));
		if (bPreferMetaHuman)
		{
			if (AvailableNames.Contains(PrefixedName))
			{
				return PrefixedName;
			}
			if (AvailableNames.Contains(Candidate))
			{
				return Candidate;
			}
			if (AvailableNames.Contains(BaseAlias))
			{
				return BaseAlias;
			}
		}
		else
		{
			const bool bIsMhPrefixed = Candidate.ToString().StartsWith(TEXT("MH_"), ESearchCase::IgnoreCase);
			if (!bIsMhPrefixed && AvailableNames.Contains(Candidate))
			{
				return Candidate;
			}
			if (AvailableNames.Contains(BaseAlias))
			{
				return BaseAlias;
			}
		}
	}
	return NAME_None;
}

bool USpaceAnimInstance::ShouldApplyStraightenSpine(const bool bInMetaHumanPipelineActive, const bool bInSealedHardSuitOptIn)
{
	if (bInMetaHumanPipelineActive)
	{
		return false;
	}
	return bInSealedHardSuitOptIn || !bInMetaHumanPipelineActive;
}

bool USpaceAnimInstance::ShouldApplySitAstride(const bool bRideOn, const bool bInSmartObjectSlot)
{
	return bRideOn && !bInSmartObjectSlot;
}

int32 USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount()
{
	return GStraightenSpineMetaHumanCalls.load(std::memory_order_relaxed);
}

int32 USpaceAnimInstance::GetSitAstrideSmartObjectCallCount()
{
	return GSitAstrideSmartObjectCalls.load(std::memory_order_relaxed);
}

int32 USpaceAnimInstance::GetMotionMatchSearchCallCount()
{
	return GMotionMatchSearchCalls.load(std::memory_order_relaxed);
}

int32 USpaceAnimInstance::GetMotionMatchHitCallCount()
{
	return GMotionMatchHitCalls.load(std::memory_order_relaxed);
}

void USpaceAnimInstance::ResetPipelineTelemetryCounters()
{
	GStraightenSpineMetaHumanCalls.store(0, std::memory_order_relaxed);
	GSitAstrideSmartObjectCalls.store(0, std::memory_order_relaxed);
	GMotionMatchSearchCalls.store(0, std::memory_order_relaxed);
	GMotionMatchHitCalls.store(0, std::memory_order_relaxed);
}

void USpaceAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();

	// Guarantee a valid 7-sample character-local Planet-Up tangent trajectory from Frame 0
	// (covering all 6 UPoseSearchFeatureChannel_Trajectory offsets: -0.4, -0.2, 0.0, 0.2, 0.4, 0.6 s).
	CachedDesiredVelLocalCm = FVector2D::ZeroVector;
	CachedMotionMatchingTrajectory = BuildTangentTrajectory(FVector2D::ZeroVector, 0.0f, 0.0f);

	// AAA Upgrade 3D: Anti-sync per-instance phase randomization so crowds NEVER breathe/sway in lockstep.
	const uint32 InstHash = HashCombineFast(GetTypeHash(GetUniqueID()), GetTypeHash(GetOuter()));
	const float SeedFrac = static_cast<float>(InstHash & 0xFFFFu) / 65535.0f;
	OverlayClipTime = FMath::Fmod(SeedFrac * 23.7f + FMath::FRandRange(0.0f, 11.3f), 30.0f);
	IdleTime = FMath::Fmod(OverlayClipTime * 1.37f, 10.0f);
	InitialPhaseOffsetSec = OverlayClipTime;
	if (const auto* Walker=Cast<ASpaceNpc>(GetOwningActor()); Walker && SpaceResidentStride::IndividualWalks())
	{
		StrideStep=SpaceResidentStride::FWalk::Choose(Walker->GaitSeed()).Phase;
	}
	NextIdleBreakCooldownSec = 6.0f + SeedFrac * 12.0f;
	IdleBreakCursor = static_cast<int32>(InstHash % 17u);
	ActiveIdleBreakClip = nullptr;
	IdleBreakElapsedSec = 0.0f;
	ActiveHitReactClip = nullptr;
	HitReactElapsedSec = 0.0f;
	bIsDead = false;
	DeathElapsedSec = 0.0f;
	DeathDirLocal = FVector(1.0, 0.0, 0.0);
	DeathSeed = 0;
	BpDeathClipName = NAME_None;
	ActiveDeathClip = nullptr;
	bWasDeadLastFrame = false;
	DryFireTime = -1.f;
	UpperBodyGestureBlend = 0.0f;
	UpperBodySample = FSample(); // No carried stroke may outlive its clip library.
	UpperBodyWeaponIKSuppressAlpha = 0.0f;
	LeftFootGroundNormalWorld = FVector::UpVector;
	RightFootGroundNormalWorld = FVector::UpVector;
	bExplicitLeftHandIKSetThisFrame = false;
	bLastFrameUsedBridgeLeftHandIK = false;
	LastBridgeSyncedLeftHandTargetWorld = FVector::ZeroVector;
	LastBridgeSyncedLeftHandAlpha = 0.0f;

	bDivisionCoverSnapshotActive = false;
	DivisionCoverSnapshot = FSpaceCoverAnimSnapshot();
	bBpDivisionCoverActive = false;
	BpDivisionCoverState = ESpaceCoverState::Exposed;
	BpDivisionCoverFacingShoulder = ESpaceCoverFacing::RightShoulder;
	BpDivisionCoverPeekAlpha = 0.0f;
	BpDivisionCoverCrouchAlpha = 0.0f;
	BpDivisionCoverBlindFireAlpha = 0.0f;
	bBpDivisionBackFlushToWall = false;

	TraversalSnapshot = FSpaceTraversalAnimSnapshot();
	TraversalClipCache.Reset();
	AttemptedTraversalClipPaths.Reset();
	ActiveTraversalClip = nullptr;
	CachedTraversalClipPath.Reset();
	bBpTraversalActive = false;
	BpTraversalAction = ESpaceTraversalAction::None;
	BpTraversalClipPath.Reset();
	BpTraversalNormalizedTime = 0.0f;
	BpTraversalWarpAlpha = 0.0f;
	BpTraversalHandPlantWorldCm = FVector::ZeroVector;
	BpTraversalLeftHandPlantWorldCm = FVector::ZeroVector;
	BpTraversalRightHandPlantWorldCm = FVector::ZeroVector;
	BpTraversalHandPlantIKAlpha = 0.0f;

	bShipErgonomicPoseActive = false;
	ShipErgonomicPose = FSpaceShipErgonomicPoseTarget();
	bBpShipErgonomicActive = false;
	BpShipStationMode = ESpaceShipStationAnimMode::None;
	BpShipRightHandTargetCm = FVector::ZeroVector;
	BpShipRightHandRot = FRotator::ZeroRotator;
	BpShipRightHandWeight = 0.0f;
	BpShipLeftHandTargetCm = FVector::ZeroVector;
	BpShipLeftHandRot = FRotator::ZeroRotator;
	BpShipLeftHandWeight = 0.0f;
	BpShipLeftFootTargetCm = FVector::ZeroVector;
	BpShipLeftFootRot = FRotator::ZeroRotator;
	BpShipLeftFootWeight = 0.0f;
	BpShipRightFootTargetCm = FVector::ZeroVector;
	BpShipRightFootRot = FRotator::ZeroRotator;
	BpShipRightFootWeight = 0.0f;
	BpShipHeadLookTargetCm = FVector::ZeroVector;
	BpShipSpineBreathPitchDeg = 0.0f;
	BpShipSpineCounterLeanRollDeg = 0.0f;
	BpShipLeftHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
	BpShipRightHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;

	// Auto-detect MetaHuman body meshes so StraightenSpine() is retired automatically on all 26 MetaHumans,
	// and isolate metahuman_base_skel retargeted clips cleanly from legacy SK_Mannequin spacesuit clips.
	const USkeletalMesh* OwnerMesh = nullptr;
	const USkeleton* OwnerSkel = nullptr;
	if (const USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(GetOuter()))
	{
		OwnerMesh = SkelComp->GetSkeletalMeshAsset();
		OwnerSkel = OwnerMesh ? OwnerMesh->GetSkeleton() : nullptr;
		if (OwnerMesh)
		{
			const FString MeshPath = OwnerMesh->GetPathName();
			const FString SkelName = OwnerSkel ? OwnerSkel->GetName() : FString();
			if (MeshPath.Contains(TEXT("/MetaHumans/"), ESearchCase::IgnoreCase)
				|| SkelName.Contains(TEXT("metahuman"), ESearchCase::IgnoreCase))
			{
				Bridge.bMetaHumanPipelineActive = true;
			}
		}
	}

	if (Bridge.bMetaHumanPipelineActive)
	{
		EnsureMotionMatchingDatabasesLoaded();
	}

	const bool bPreferMetaHuman = Bridge.bMetaHumanPipelineActive;
	Library.Reset();
	for (int32 StanceIdx = 0; StanceIdx < 3; ++StanceIdx)
	{
		Clips[StanceIdx] = FStanceClips();
	}
	BenchSitIdleClip = nullptr;
	PilotSitClip = nullptr;
	PilotRiseClip = nullptr;
	BenchLeftClip = BenchRightClip = nullptr;
	BenchSitConvoLClip = nullptr;
	BenchSitConvoRClip = nullptr;
	StandingConvoAgreeClip = nullptr;
	StandingConvoDisagreeClip = nullptr;
	StandingConvoExplainClip = nullptr;
	CqcStrikePrimaryClip = nullptr;
	CqcStrikeSecondaryClip = nullptr;
	for (int32 QuadIdx = 0; QuadIdx < 4; ++QuadIdx)
	{
		for (int32 SevIdx = 0; SevIdx < 3; ++SevIdx)
		{
			DirectionalHitReacts[QuadIdx][SevIdx].Reset();
		}
	}
	HitReactClips.Reset();
	for (int32 QuadIdx = 0; QuadIdx < 4; ++QuadIdx)
	{
		DirectionalDeathClips[QuadIdx].Reset();
	}
	DeathClips.Reset();
	StandingIdleBreakClips.Reset();
	PistolIdleBreakClip = nullptr;
	RifleIdleBreakClip = nullptr;
	BenchSitTwitchClips.Reset();

	// A cooked registry is immutable. Index a rig family once, keeping the
	// metadata and weak sequence references, never an instance's play state.
	// The editor can reimport while running so it gets a fresh index.
	struct FClipIndex
	{
		TMap<FName, FAssetData> Assets;
		TMap<FName, TWeakObjectPtr<UAnimSequence>> Loaded;
		int32 Retargeted = 0;
	};
	static FClipIndex CookedIndices[2];
	FClipIndex EditorIndex;
	FClipIndex& Index = FPlatformProperties::RequiresCookedData() && IsInGameThread()
		? CookedIndices[bPreferMetaHuman ? 1 : 0] : EditorIndex;
	TMap<FName, FAssetData>& AssetIndex = Index.Assets;
	int32& RetargetedIndexedCount = Index.Retargeted;
	if (AssetIndex.IsEmpty())
	{
		IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
		if (!FPlatformProperties::RequiresCookedData())
		{
			TArray<FString> ScanFolders;
			if (bPreferMetaHuman)
			{
				ScanFolders.Add(FString(MetaHumanRetargetedFolder));
				ScanFolders.Add(FString(MetaHumanClipFolder));
			}
			ScanFolders.Add(FString(ClipFolder));
			Registry.ScanPathsSynchronous(ScanFolders);
		}
		TSet<FName> ExactIndexedKeys;
		const auto IndexFolderClips = [&Registry, &AssetIndex, &ExactIndexedKeys](
			const TCHAR* FolderPath,
			const bool bRegisterStrippedAlias,
			const bool bAllowOverwrite,
			int32* OutCount)
		{
			TArray<FAssetData> FoundAssets;
			Registry.GetAssetsByPath(FName(FolderPath), FoundAssets, /*bRecursive=*/true);
			const FTopLevelAssetPath AnimSeqClassPath = UAnimSequence::StaticClass()->GetClassPathName();
			for (const FAssetData& Asset : FoundAssets)
			{
				if (Asset.AssetClassPath != AnimSeqClassPath)
				{
					continue;
				}
				if (OutCount)
				{
					++(*OutCount);
				}
				const FName ExactName = Asset.AssetName;
				if (bAllowOverwrite || !AssetIndex.Contains(ExactName))
				{
					AssetIndex.Add(ExactName, Asset);
					ExactIndexedKeys.Add(ExactName);
				}
				if (bRegisterStrippedAlias)
				{
					const FName AliasName = NormalizeMetaHumanClipAlias(ExactName);
					if (!AliasName.IsNone() && AliasName != ExactName && (bAllowOverwrite || !ExactIndexedKeys.Contains(AliasName)))
					{
						if (bAllowOverwrite || !AssetIndex.Contains(AliasName))
						{
							AssetIndex.Add(AliasName, Asset);
						}
					}
				}
			}
		};

		if (bPreferMetaHuman)
		{
			IndexFolderClips(MetaHumanRetargetedFolder, /*bRegisterStrippedAlias=*/true, /*bAllowOverwrite=*/true, &RetargetedIndexedCount);
			IndexFolderClips(MetaHumanClipFolder, /*bRegisterStrippedAlias=*/true, /*bAllowOverwrite=*/false, nullptr);
			IndexFolderClips(ClipFolder, /*bRegisterStrippedAlias=*/false, /*bAllowOverwrite=*/false, nullptr);
		}
		else
		{
			IndexFolderClips(ClipFolder, /*bRegisterStrippedAlias=*/false, /*bAllowOverwrite=*/true, nullptr);
		}

	}
	if (AssetIndex.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("No animations indexed under %s / %s."), MetaHumanRetargetedFolder, ClipFolder);
	}

	TSet<const UAnimSequence*> BoundUniqueClips;
	TMap<const USkeleton*, bool> CompatibleSkeletons;
	const auto ResolveClipByName = [this, &Index, &AssetIndex, &BoundUniqueClips, &CompatibleSkeletons, OwnerMesh, OwnerSkel, bPreferMetaHuman](const FName InKey, bool bLoadedOnly=false) -> const UAnimSequence*
	{
		if (InKey.IsNone())
		{
			return nullptr;
		}
		if (const TObjectPtr<UAnimSequence>* Cached = Library.Find(InKey))
		{
			return Cached->Get();
		}
		const FAssetData* FoundData = AssetIndex.Find(InKey);
		if (!FoundData)
		{
			return nullptr;
		}
		TWeakObjectPtr<UAnimSequence>& Cached = Index.Loaded.FindOrAdd(FoundData->PackageName);
		UAnimSequence* LoadedClip = Cached.Get();
		if (!LoadedClip)
		{
			LoadedClip = Cast<UAnimSequence>(bLoadedOnly ? FoundData->FastGetAsset(false) : FoundData->GetAsset());
			Cached = LoadedClip;
		}
		if (!LoadedClip)
		{
			return nullptr;
		}
		const USkeleton* ClipSkeleton = LoadedClip->GetSkeleton();
		const bool* Compatible = CompatibleSkeletons.Find(ClipSkeleton);
		if (!Compatible)
		{
			Compatible = &CompatibleSkeletons.Add(ClipSkeleton, IsClipCompatibleWithOwner(LoadedClip, OwnerMesh, OwnerSkel));
		}
		if (!*Compatible)
		{
			return nullptr;
		}
		Library.Add(FoundData->AssetName, LoadedClip);
		if (bPreferMetaHuman)
		{
			const FName StrippedAlias = NormalizeMetaHumanClipAlias(FoundData->AssetName);
			if (!StrippedAlias.IsNone() && !Library.Contains(StrippedAlias))
			{
				Library.Add(StrippedAlias, LoadedClip);
			}
		}
		BoundUniqueClips.Add(LoadedClip);
		return LoadedClip;
	};

	const auto FindFirst = [&ResolveClipByName, bPreferMetaHuman](std::initializer_list<const TCHAR*> Candidates) -> const UAnimSequence*
	{
		for (const TCHAR* RawName : Candidates)
		{
			if (!RawName || !*RawName)
			{
				continue;
			}
			const FName CandName(RawName);
			if (bPreferMetaHuman)
			{
				const FName BaseAlias = NormalizeMetaHumanClipAlias(CandName);
				const FName PrefixedName(*FString::Printf(TEXT("MH_%s"), *BaseAlias.ToString()));
				if (const UAnimSequence* Hit = ResolveClipByName(PrefixedName))
				{
					return Hit;
				}
				if (const UAnimSequence* Hit = ResolveClipByName(CandName))
				{
					return Hit;
				}
				if (const UAnimSequence* Hit = ResolveClipByName(BaseAlias))
				{
					return Hit;
				}
			}
			else
			{
				const FString RawStr(RawName);
				if (!RawStr.StartsWith(TEXT("MH_"), ESearchCase::IgnoreCase))
				{
					if (const UAnimSequence* Hit = ResolveClipByName(CandName))
					{
						return Hit;
					}
				}
			}
		}
		return nullptr;
	};

	const auto FillMissingDiagonalsFromCardinals = [](const UAnimSequence* (&Gait)[8])
	{
		// Indices: 0=Fwd, 1=Fwd_Right, 2=Right, 3=Bwd_Right, 4=Bwd, 5=Bwd_Left, 6=Left, 7=Fwd_Left
		if (!Gait[1]) { Gait[1] = Gait[0] ? Gait[0] : Gait[2]; }
		if (!Gait[3]) { Gait[3] = Gait[4] ? Gait[4] : Gait[2]; }
		if (!Gait[5]) { Gait[5] = Gait[4] ? Gait[4] : Gait[6]; }
		if (!Gait[7]) { Gait[7] = Gait[0] ? Gait[0] : Gait[6]; }
	};

	// --- 0. Unarmed (Real Epic GASP Relaxed/Neutral 8-Way Locomotion -> Lyra Unarmed -> Mannequin) ---
	{
		const bool bResident = bPreferMetaHuman && SpaceResidentStride::Enabled() && Cast<ASpaceNpc>(GetOwningActor());
		if (bResident || (bPreferMetaHuman && SpacePlayerStride::Enabled() && Cast<ASpaceCharacter>(GetOwningActor())))
		{
			// Only the local character loads these takes. Residents share
			// already-resident compatible clips without synchronous I/O.
			for (int32 I=1; I<static_cast<int32>(SpacePlayerStride::ETake::Count); ++I)
			{
				ResolveClipByName(PilotStrideTake(static_cast<SpacePlayerStride::ETake>(I)),bResident);
			}
			for (int32 I=0; I<4; ++I)
			{
				ResolveClipByName(PilotGradeTake((I&1)!=0,I>=2),bResident);
			}
			if (SpaceResidentStride::IndividualWalks()) { ResolveClipByName(ResidentWalkTake(),bResident); }
			if (!bResident && SpacePlayerCrouch::Enabled())
			{
				ResolveClipByName(PilotCrouchTake(true));
				ResolveClipByName(PilotCrouchTake(false));
			}
		}
		FStanceClips& Unarmed = Clips[0];
		Unarmed.Idle = FindFirst({
			TEXT("MH_M_Relaxed_Stand_Idle_Loop"),
			TEXT("MH_M_Relaxed_Stand_Idle_Break_v01"),
			TEXT("MH_M_Neutral_Stand_Idle_Loop"),
			TEXT("MH_M_Neutral_Stand_Idle_Break_v01"),
			TEXT("MH_LookAtPOI_test_relaxed_idle_loop"),
			TEXT("MH_MM_Unarmed_Idle_Ready"),
			TEXT("MH_MF_Unarmed_Idle_Ready"),
			TEXT("MM_Idle")});
		Unarmed.IdleHipfire = Unarmed.Idle;
		Unarmed.Fall = FindFirst({TEXT("MH_MM_Unarmed_Jump_Fall_Loop"), TEXT("MM_Fall_Loop")});
		Unarmed.CrouchIdle = FindFirst({
			TEXT("MH_M_Neutral_Crouch_Idle_Loop"),
			TEXT("MH_M_Neutral_Crouch_Loop_F"),
			TEXT("MH_MM_Unarmed_Crouch_Idle"),
			TEXT("MH_LookAtPOI_test_crouch_loop")});

		Unarmed.Walk[0] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_F"), TEXT("MH_M_Neutral_Walk_Loop_F"), TEXT("MH_MF_Unarmed_Walk_Fwd"), TEXT("MH_MM_Unarmed_Walk_Fwd"), TEXT("MH_LookAtPOI_test_walk_loop"), TEXT("MF_Unarmed_Walk_Fwd")});
		Unarmed.Walk[1] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_FR"), TEXT("MH_M_Neutral_Walk_Loop_FR"), TEXT("MF_Unarmed_Walk_Fwd_Right")});
		Unarmed.Walk[2] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_RL"), TEXT("MH_M_Relaxed_Walk_Loop_RR_offset"), TEXT("MH_M_Neutral_Walk_Loop_RR"), TEXT("MH_M_Neutral_Walk_Loop_RL"), TEXT("MH_M_Relaxed_Walk_Loop_R"), TEXT("MH_M_Neutral_Walk_Loop_R"), TEXT("MH_MF_Unarmed_Walk_Right"), TEXT("MH_MM_Unarmed_Walk_Right"), TEXT("MF_Unarmed_Walk_Right")});
		Unarmed.Walk[3] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_BR"), TEXT("MH_M_Neutral_Walk_Loop_BR"), TEXT("MF_Unarmed_Walk_Bwd_Right")});
		Unarmed.Walk[4] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_B"), TEXT("MH_M_Neutral_Walk_Loop_B"), TEXT("MH_MF_Unarmed_Walk_Bwd"), TEXT("MH_MM_Unarmed_Walk_Bwd"), TEXT("MF_Unarmed_Walk_Bwd")});
		Unarmed.Walk[5] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_BL"), TEXT("MH_M_Neutral_Walk_Loop_BL"), TEXT("MF_Unarmed_Walk_Bwd_Left")});
		Unarmed.Walk[6] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_LL"), TEXT("MH_M_Relaxed_Walk_Loop_LR_offset"), TEXT("MH_M_Neutral_Walk_Loop_LL"), TEXT("MH_M_Neutral_Walk_Loop_LR"), TEXT("MH_M_Relaxed_Walk_Loop_L"), TEXT("MH_M_Neutral_Walk_Loop_L"), TEXT("MH_MF_Unarmed_Walk_Left"), TEXT("MH_MM_Unarmed_Walk_Left"), TEXT("MF_Unarmed_Walk_Left")});
		Unarmed.Walk[7] = FindFirst({TEXT("MH_M_Relaxed_Walk_Loop_FL"), TEXT("MH_M_Neutral_Walk_Loop_FL"), TEXT("MF_Unarmed_Walk_Fwd_Left")});
		FillMissingDiagonalsFromCardinals(Unarmed.Walk);

		Unarmed.Jog[0] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_F"), TEXT("MH_M_Neutral_Run_Loop_F"), TEXT("MH_MF_Unarmed_Jog_Fwd"), TEXT("MH_MM_Unarmed_Jog_Fwd"), TEXT("MH_LookAtPOI_test_sprint_loop"), TEXT("MF_Unarmed_Jog_Fwd")});
		Unarmed.Jog[1] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_FR"), TEXT("MH_M_Neutral_Run_Loop_FR"), TEXT("MF_Unarmed_Jog_Fwd_Right")});
		Unarmed.Jog[2] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_RL"), TEXT("MH_M_Neutral_Run_Loop_RR"), TEXT("MH_M_Neutral_Run_Loop_RL"), TEXT("MH_M_Relaxed_Run_Loop_RR_offset"), TEXT("MH_M_Relaxed_Run_Loop_R"), TEXT("MH_M_Neutral_Run_Loop_R"), TEXT("MH_MF_Unarmed_Jog_Right"), TEXT("MH_MM_Unarmed_Jog_Right"), TEXT("MF_Unarmed_Jog_Right")});
		Unarmed.Jog[3] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_BR"), TEXT("MH_M_Neutral_Run_Loop_BR"), TEXT("MF_Unarmed_Jog_Bwd_Right")});
		Unarmed.Jog[4] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_B"), TEXT("MH_M_Neutral_Run_Loop_B"), TEXT("MH_MF_Unarmed_Jog_Bwd"), TEXT("MH_MM_Unarmed_Jog_Bwd"), TEXT("MF_Unarmed_Jog_Bwd")});
		Unarmed.Jog[5] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_BL"), TEXT("MH_M_Neutral_Run_Loop_BL"), TEXT("MF_Unarmed_Jog_Bwd_Left")});
		Unarmed.Jog[6] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_LL"), TEXT("MH_M_Neutral_Run_Loop_LL"), TEXT("MH_M_Neutral_Run_Loop_LR"), TEXT("MH_M_Relaxed_Run_Loop_LR_offset"), TEXT("MH_M_Relaxed_Run_Loop_L"), TEXT("MH_M_Neutral_Run_Loop_L"), TEXT("MH_MF_Unarmed_Jog_Left"), TEXT("MH_MM_Unarmed_Jog_Left"), TEXT("MF_Unarmed_Jog_Left")});
		Unarmed.Jog[7] = FindFirst({TEXT("MH_M_Relaxed_Run_Loop_FL"), TEXT("MH_M_Neutral_Run_Loop_FL"), TEXT("MF_Unarmed_Jog_Fwd_Left")});
		FillMissingDiagonalsFromCardinals(Unarmed.Jog);

		Unarmed.CrouchWalk[0] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_F"), TEXT("MH_M_Neutral_Crouch_Loop_F"), TEXT("MH_MM_Unarmed_Crouch_Walk_Fwd")});
		Unarmed.CrouchWalk[1] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_FR"), TEXT("MH_M_Neutral_Crouch_Loop_FR")});
		Unarmed.CrouchWalk[2] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_RR"), TEXT("MH_M_Neutral_Crouch_Loop_RR"), TEXT("MH_M_Relaxed_Crouch_Loop_RL"), TEXT("MH_M_Neutral_Crouch_Loop_RL"), TEXT("MH_MM_Unarmed_Crouch_Walk_Right")});
		Unarmed.CrouchWalk[3] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_BR"), TEXT("MH_M_Neutral_Crouch_Loop_BR")});
		Unarmed.CrouchWalk[4] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_B"), TEXT("MH_M_Neutral_Crouch_Loop_B"), TEXT("MH_MM_Unarmed_Crouch_Walk_Bwd")});
		Unarmed.CrouchWalk[5] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_BL"), TEXT("MH_M_Neutral_Crouch_Loop_BL")});
		Unarmed.CrouchWalk[6] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_LL"), TEXT("MH_M_Neutral_Crouch_Loop_LL"), TEXT("MH_M_Relaxed_Crouch_Loop_LR"), TEXT("MH_M_Neutral_Crouch_Loop_LR"), TEXT("MH_MM_Unarmed_Crouch_Walk_Left")});
		Unarmed.CrouchWalk[7] = FindFirst({TEXT("MH_M_Relaxed_Crouch_Loop_FL"), TEXT("MH_M_Neutral_Crouch_Loop_FL")});

		Unarmed.Sprint[0] = FindFirst({TEXT("MH_M_Neutral_Sprint_Loop_F"), TEXT("MH_M_Relaxed_Sprint_Loop_F")});
		Unarmed.Sprint[1] = FindFirst({TEXT("MH_M_Neutral_Sprint_Loop_FR"), TEXT("MH_M_Relaxed_Sprint_Loop_FR")});
		Unarmed.Sprint[7] = FindFirst({TEXT("MH_M_Neutral_Sprint_Loop_FL"), TEXT("MH_M_Relaxed_Sprint_Loop_FL")});
		FillMissingDiagonalsFromCardinals(Unarmed.CrouchWalk);
	}

	// --- 1. Pistol & 2. Rifle (Retargeted Epic Lyra MH_MM_* / MH_MF_* -> Legacy Mannequin) ---
	const auto BindWeaponStance = [&FindFirst, &FillMissingDiagonalsFromCardinals, &ResolveClipByName, bPreferMetaHuman](
		FStanceClips& TargetSet,
		const TCHAR* WeaponName,
		const bool bPreferFemaleAds)
	{
		const auto FindDirClip = [&ResolveClipByName, bPreferMetaHuman, WeaponName](const TCHAR* GaitTag, const TCHAR* DirName) -> const UAnimSequence*
		{
			const FName Candidates[3] = {
				FName(*FString::Printf(TEXT("MH_MM_%s_%s_%s"), WeaponName, GaitTag, DirName)),
				FName(*FString::Printf(TEXT("MH_MF_%s_%s_%s"), WeaponName, GaitTag, DirName)),
				FName(*FString::Printf(TEXT("MF_%s_%s_%s"), WeaponName, GaitTag, DirName)),
			};
			if (bPreferMetaHuman)
			{
				for (const FName Cand : Candidates)
				{
					if (const UAnimSequence* Hit = ResolveClipByName(Cand))
					{
						return Hit;
					}
				}
			}
			else
			{
				if (const UAnimSequence* Hit = ResolveClipByName(Candidates[2]))
				{
					return Hit;
				}
			}
			return nullptr;
		};

		for (int32 Way = 0; Way < 8; ++Way)
		{
			TargetSet.Walk[Way] = FindDirClip(TEXT("Walk"), DirectionNames[Way]);
			TargetSet.Jog[Way] = FindDirClip(TEXT("Jog"), DirectionNames[Way]);
			TargetSet.CrouchWalk[Way] = FindDirClip(TEXT("Crouch_Walk"), DirectionNames[Way]);
		}
		FillMissingDiagonalsFromCardinals(TargetSet.Walk);
		FillMissingDiagonalsFromCardinals(TargetSet.Jog);
		FillMissingDiagonalsFromCardinals(TargetSet.CrouchWalk);

		const FString MmAds = FString::Printf(TEXT("MH_MM_%s_Idle_ADS"), WeaponName);
		const FString MfAds = FString::Printf(TEXT("MH_MF_%s_Idle_ADS"), WeaponName);
		const FString LegacyAds = FString::Printf(TEXT("MF_%s_Idle_ADS"), WeaponName);
		TargetSet.Idle = bPreferFemaleAds
			? FindFirst({*MfAds, *MmAds, *LegacyAds})
			: FindFirst({*MmAds, *MfAds, *LegacyAds});

		const FString MmHip = FString::Printf(TEXT("MH_MM_%s_Idle_Hipfire"), WeaponName);
		const FString MfHip = FString::Printf(TEXT("MH_MF_%s_Idle_Hipfire"), WeaponName);
		TargetSet.IdleHipfire = FindFirst({*MmHip, *MfHip, *MmAds, *MfAds, *LegacyAds});

		const FString CrouchHip = FString::Printf(TEXT("MH_MM_%s_Crouch_Idle_Hipfire"), WeaponName);
		const FString CrouchStd = FString::Printf(TEXT("MH_MM_%s_Crouch_Idle"), WeaponName);
		const FString CrouchOvr = FString::Printf(TEXT("MH_MM_%s_Crouch_OverridePose"), WeaponName);
		TargetSet.CrouchIdle = FindFirst({*CrouchHip, *CrouchStd, *CrouchOvr, TEXT("MH_M_Neutral_Crouch_Loop_F"), TEXT("MH_M_Neutral_Crouch_Idle_Loop")});

		const FString MhFall = FString::Printf(TEXT("MH_MM_%s_Jump_Fall_Loop"), WeaponName);
		const FString LegacyFall = FString::Printf(TEXT("MM_%s_Jump_Fall_Loop"), WeaponName);
		TargetSet.Fall = FindFirst({*MhFall, *LegacyFall});

		const FString AoPrefixPrimary = bPreferFemaleAds
			? FString::Printf(TEXT("MH_MF_%s_Idle_ADS_AO_"), WeaponName)
			: FString::Printf(TEXT("MH_MM_%s_Idle_ADS_AO_"), WeaponName);
		const FString AoPrefixAlt = bPreferFemaleAds
			? FString::Printf(TEXT("MH_MM_%s_Idle_ADS_AO_"), WeaponName)
			: FString::Printf(TEXT("MH_MF_%s_Idle_ADS_AO_"), WeaponName);
		const FString LegacyAoPrefix = bPreferFemaleAds
			? FString::Printf(TEXT("MF_%s_Idle_ADS_AO_"), WeaponName)
			: FString::Printf(TEXT("MM_%s_Idle_ADS_AO_"), WeaponName);

		// Full 9-point 2D AimOffset grids: [Yaw: 0=Left, 1=Center, 2=Right][Pitch: 0=Down, 1=Center, 2=Up]
		const FString CrouchAoPrefix = FString::Printf(TEXT("MH_MM_%s_Crouch_Idle_AO_"), WeaponName);
		const FString HipfireAoPrefix = FString::Printf(TEXT("MH_MM_%s_Idle_Hipfire_AO_"), WeaponName);
		static const TCHAR* AoSuffixGrid[3][3] = {
			{TEXT("LD"), TEXT("LC"), TEXT("LU")},
			{TEXT("CD"), TEXT("CC"), TEXT("CU")},
			{TEXT("RD"), TEXT("RC"), TEXT("RU")},
		};
		for (int32 YawIdx = 0; YawIdx < 3; ++YawIdx)
		{
			for (int32 PitchIdx = 0; PitchIdx < 3; ++PitchIdx)
			{
				const TCHAR* Suffix = AoSuffixGrid[YawIdx][PitchIdx];
				const FString Ao1 = AoPrefixPrimary + Suffix;
				const FString Ao2 = AoPrefixAlt + Suffix;
				const FString Ao3 = LegacyAoPrefix + Suffix;
				TargetSet.AimGrid[YawIdx][PitchIdx] = FindFirst({*Ao1, *Ao2, *Ao3});

				const FString CrouchAo = CrouchAoPrefix + Suffix;
				TargetSet.CrouchAimGrid[YawIdx][PitchIdx] = FindFirst({*CrouchAo});

				const FString HipfireAo = HipfireAoPrefix + Suffix;
				TargetSet.HipfireAimGrid[YawIdx][PitchIdx] = FindFirst({*HipfireAo});
			}
		}
		TargetSet.AimDown = TargetSet.AimGrid[1][0];
		TargetSet.AimLevel = TargetSet.AimGrid[1][1];
		TargetSet.AimUp = TargetSet.AimGrid[1][2];

		const FString MhFire = FString::Printf(TEXT("MH_MM_%s_Fire"), WeaponName);
		const FString LegacyFire = FString::Printf(TEXT("MM_%s_Fire"), WeaponName);
		const FString MhDryFire = FString::Printf(TEXT("MH_MM_%s_DryFire"), WeaponName);
		const FString MhDryFireAdd = FString::Printf(TEXT("MH_MM_%s_DryFire_Additive"), WeaponName);
		const FString MhReload = FString::Printf(TEXT("MH_MM_%s_Reload"), WeaponName);
		const FString MhEquip = FString::Printf(TEXT("MH_MM_%s_Equip"), WeaponName);
		const FString MhUnequip = FString::Printf(TEXT("MH_MM_%s_Unequip"), WeaponName);
		const FString MhUnequipAlt = FString::Printf(TEXT("MH_MF_%s_Unequip"), WeaponName);
		const FString MhMelee = FString::Printf(TEXT("MH_MM_%s_Melee"), WeaponName);
		TargetSet.Fire = FindFirst({*MhFire, *LegacyFire});
		TargetSet.DryFire = FindFirst({*MhDryFire, *MhDryFireAdd});
		TargetSet.Reload = FindFirst({*MhReload});
		TargetSet.Equip = FindFirst({*MhEquip});
		TargetSet.Unequip = FindFirst({*MhUnequip, *MhUnequipAlt});
		TargetSet.Melee = FindFirst({*MhMelee});
	};

	BindWeaponStance(Clips[1], TEXT("Pistol"), /*bPreferFemaleAds=*/false);
	BindWeaponStance(Clips[2], TEXT("Rifle"), /*bPreferFemaleAds=*/false);

	// --- 2B. Verified Lyra Directional Death Clips (MH_MM_Death_* on MetaHumans, MM_Death_* on Mannequins) ---
	{
		const auto AddDirectionalDeath = [this, &FindFirst](const int32 QuadrantIdx, const TCHAR* MhName, const TCHAR* LegacyName)
		{
			if (const UAnimSequence* ClipPtr = FindFirst({MhName, LegacyName}))
			{
				DirectionalDeathClips[QuadrantIdx].AddUnique(ClipPtr);
				DeathClips.AddUnique(ClipPtr);
			}
		};
		AddDirectionalDeath(0, TEXT("MH_MM_Death_Front_01"), TEXT("MM_Death_Front_01"));
		AddDirectionalDeath(0, TEXT("MH_MM_Death_Front_02"), TEXT("MM_Death_Front_02"));
		AddDirectionalDeath(0, TEXT("MH_MM_Death_Front_03"), TEXT("MM_Death_Front_03"));
		AddDirectionalDeath(1, TEXT("MH_MM_Death_Back_01"),  TEXT("MM_Death_Back_01"));
		AddDirectionalDeath(2, TEXT("MH_MM_Death_Left_01"),  TEXT("MM_Death_Left_01"));
		AddDirectionalDeath(3, TEXT("MH_MM_Death_Right_01"), TEXT("MM_Death_Right_01"));
	}

	// --- 3. Retargeted Epic GASP Bench Sit, Seated/Standing Social Gestures & Unarmed CQC Strikes ---
	if (bPreferMetaHuman)
	{
		BenchSitIdleClip = FindFirst({
			TEXT("MH_M_interaction_bench_idle_loop"),
			TEXT("MH_int_sit_bench_sit_idle_loop")});
		PilotSitClip = FindFirst({TEXT("MH_int_sit_bench_sit_into_fwd")});
		PilotRiseClip = FindFirst({TEXT("MH_int_sit_bench_sit_out_stand")});
		if (SpaceBench::Enabled())
		{
			BenchLeftClip = FindFirst({TEXT("MH_int_sit_bench_sit_into_L_90")});
			BenchRightClip = FindFirst({TEXT("MH_int_sit_bench_sit_into_R_90")});
		}
		BenchSitConvoLClip = FindFirst({
			TEXT("MH_int_sit_bench_sit_convo_L"),
			TEXT("MH_M_interaction_bench_idle_loop"),
			TEXT("MH_int_sit_bench_sit_idle_loop")});
		BenchSitConvoRClip = FindFirst({
			TEXT("MH_int_sit_bench_sit_convo_R"),
			TEXT("MH_M_interaction_bench_idle_loop"),
			TEXT("MH_int_sit_bench_sit_idle_loop")});
		StandingConvoAgreeClip = FindFirst({TEXT("MH_LookAtPOI_test_relaxed_gesture_agree_v2")});
		StandingConvoDisagreeClip = FindFirst({TEXT("MH_LookAtPOI_test_relaxed_gesture_disagree_v2")});
		StandingConvoExplainClip = FindFirst({TEXT("MH_LookAtPOI_test_relaxed_gesture_come_on_in")});
		CqcStrikePrimaryClip = FindFirst({
			TEXT("MH_M_relaxed_ragdoll_shove_stand_F_A"),
			TEXT("MH_M_relaxed_ragdoll_shove_stand_F_A_"),
			TEXT("MH_M_relaxed_takedown_stand_F_A"),
			TEXT("MH_M_relaxed_takedown_stand_F_A_"),
			TEXT("MH_MM_Rifle_Melee")});
		CqcStrikeSecondaryClip = FindFirst({
			TEXT("MH_M_relaxed_takedown_stand_L_A"),
			TEXT("MH_M_relaxed_takedown_stand_L_A_"),
			TEXT("MH_M_relaxed_ragdoll_shove_stand_L_A"),
			TEXT("MH_M_relaxed_ragdoll_shove_stand_L_A_"),
			TEXT("MH_MM_Pistol_Melee")});

		// Load all 13 directional HitReact clips into [Quadrant: 0=Front,1=Back,2=Left,3=Right][Severity: 0=Lgt,1=Med,2=Hvy].
		const auto AddIfValid = [](TArray<const UAnimSequence*>& OutList, const UAnimSequence* ClipPtr)
		{
			if (ClipPtr != nullptr)
			{
				OutList.AddUnique(ClipPtr);
			}
		};
		const auto AddDirectionalHitReact = [this, &FindFirst, &AddIfValid](const int32 QuadrantIdx, const int32 SeverityIdx, const TCHAR* ClipName)
		{
			if (const UAnimSequence* ClipPtr = FindFirst({ClipName}))
			{
				AddIfValid(DirectionalHitReacts[QuadrantIdx][SeverityIdx], ClipPtr);
				AddIfValid(HitReactClips, ClipPtr);
			}
		};
		// Front (7 clips: 4 Light, 2 Med, 1 Heavy)
		AddDirectionalHitReact(0, 0, TEXT("MH_MM_HitReact_Front_Lgt_01"));
		AddDirectionalHitReact(0, 0, TEXT("MH_MM_HitReact_Front_Lgt_02"));
		AddDirectionalHitReact(0, 0, TEXT("MH_MM_HitReact_Front_Lgt_03"));
		AddDirectionalHitReact(0, 0, TEXT("MH_MM_HitReact_Front_Lgt_04"));
		AddDirectionalHitReact(0, 1, TEXT("MH_MM_HitReact_Front_Med_01"));
		AddDirectionalHitReact(0, 1, TEXT("MH_MM_HitReact_Front_Med_02"));
		AddDirectionalHitReact(0, 2, TEXT("MH_MM_HitReact_Front_Hvy_01"));
		// Back (2 clips: 1 Light, 1 Med)
		AddDirectionalHitReact(1, 0, TEXT("MH_MM_HitReact_Back_Lgt_01"));
		AddDirectionalHitReact(1, 1, TEXT("MH_MM_HitReact_Back_Med_01"));
		// Left (2 clips: 1 Light, 1 Med)
		AddDirectionalHitReact(2, 0, TEXT("MH_MM_HitReact_Left_Lgt_01"));
		AddDirectionalHitReact(2, 1, TEXT("MH_MM_HitReact_Left_Med_01"));
		// Right (2 clips: 1 Light, 1 Med)
		AddDirectionalHitReact(3, 0, TEXT("MH_MM_HitReact_Right_Lgt_01"));
		AddDirectionalHitReact(3, 1, TEXT("MH_MM_HitReact_Right_Med_01"));

		// Anti-sync standing idle breaks, armed idle fidgets, and seated bench twitches.
		AddIfValid(StandingIdleBreakClips, FindFirst({TEXT("MH_M_Relaxed_Stand_Idle_Break_v01")}));
		AddIfValid(StandingIdleBreakClips, FindFirst({TEXT("MH_M_Relaxed_Stand_Idle_Break_v02")}));
		AddIfValid(StandingIdleBreakClips, FindFirst({TEXT("MH_M_Relaxed_Stand_Idle_Break_v03")}));
		AddIfValid(StandingIdleBreakClips, FindFirst({TEXT("MH_MM_Unarmed_IdleBreak_Scan")}));
		AddIfValid(StandingIdleBreakClips, FindFirst({TEXT("MH_MM_Unarmed_IdleBreak_Fidget")}));

		PistolIdleBreakClip = FindFirst({TEXT("MH_MF_Pistol_IdleBreak_Scan")});
		RifleIdleBreakClip = FindFirst({TEXT("MH_Mf_Rifle_IdleBreak_Fidget"), TEXT("MH_MF_Rifle_IdleBreak_Fidget")});

		AddIfValid(BenchSitTwitchClips, FindFirst({TEXT("MH_int_sit_bench_sit_idle_twitch_v1")}));
		AddIfValid(BenchSitTwitchClips, FindFirst({TEXT("MH_int_sit_bench_sit_idle_twitch_v2")}));
		AddIfValid(BenchSitTwitchClips, FindFirst({TEXT("MH_int_sit_bench_sit_idle_twitch_v3")}));

		static bool bLoggedMetaHumanLibrary = false;
		if (!bLoggedMetaHumanLibrary)
		{
			bLoggedMetaHumanLibrary = true;
			const auto ClipNameOrNone = [](const UAnimSequence* ClipPtr) -> FString
			{
				return ClipPtr ? ClipPtr->GetName() : FString(TEXT("NONE"));
			};
			UE_LOG(LogTemp, Display,
				TEXT("[SpaceAnimInstance] MetaHuman GASP/Lyra library loaded: %d compatible clips (%d indexed in Retargeted) (idle=%s, walk=%s, jog=%s, rifle=%s, pistol=%s, bench=%s, crouch=%s, cqc=%s)"),
				BoundUniqueClips.Num(),
				RetargetedIndexedCount,
				*ClipNameOrNone(Clips[0].Idle),
				*ClipNameOrNone(Clips[0].Walk[0]),
				*ClipNameOrNone(Clips[0].Jog[0]),
				*ClipNameOrNone(Clips[2].IdleHipfire ? Clips[2].IdleHipfire : Clips[2].Idle),
				*ClipNameOrNone(Clips[1].IdleHipfire ? Clips[1].IdleHipfire : Clips[1].Idle),
				*ClipNameOrNone(BenchSitIdleClip),
				*ClipNameOrNone(Clips[2].CrouchIdle ? Clips[2].CrouchIdle : Clips[0].CrouchIdle),
				*ClipNameOrNone(CqcStrikePrimaryClip));
		}
	}
}

void USpaceAnimInstance::Fire()
{
	FireTime = 0.f;
}

void USpaceAnimInstance::DryFire()
{
	DryFireTime = 0.f;
}

void USpaceAnimInstance::SetExplicitLeftHandIKTarget(
	const FVector& InTargetWorld,
	const FRotator& InRotWorld,
	const float InAlpha)
{
	LeftHandIKTargetWorld = InTargetWorld;
	LeftHandIKRotationWorld = InRotWorld;
	LeftHandIKAlpha = FMath::Clamp(InAlpha, 0.0f, 1.0f);
	bExplicitLeftHandIKSetThisFrame = true;
	bLastFrameUsedBridgeLeftHandIK = false;
}

UAnimSequence* USpaceAnimInstance::ResolveTraversalClip(const FString& AssetPath)
{
	if (AssetPath.IsEmpty())
	{
		return nullptr;
	}

	const FName PathKey(*AssetPath);
	if (const TObjectPtr<UAnimSequence>* CachedPtr = TraversalClipCache.Find(PathKey))
	{
		return CachedPtr->Get();
	}

	FString ShortAssetName = AssetPath;
	int32 LastSlashIdx = INDEX_NONE;
	if (AssetPath.FindLastChar(TEXT('/'), LastSlashIdx))
	{
		ShortAssetName = AssetPath.Mid(LastSlashIdx + 1);
	}
	int32 DotIdx = INDEX_NONE;
	if (ShortAssetName.FindChar(TEXT('.'), DotIdx))
	{
		ShortAssetName = ShortAssetName.Left(DotIdx);
	}

	if (!ShortAssetName.IsEmpty())
	{
		if (const TObjectPtr<UAnimSequence>* LibraryHit = Library.Find(FName(*ShortAssetName)))
		{
			if (UAnimSequence* FoundInLib = LibraryHit->Get())
			{
				TraversalClipCache.Add(PathKey, FoundInLib);
				return FoundInLib;
			}
		}
	}

	if (AttemptedTraversalClipPaths.Contains(PathKey))
	{
		return nullptr;
	}
	AttemptedTraversalClipPaths.Add(PathKey);

	FString PackagePath = AssetPath;
	FString ObjectPath = AssetPath;
	int32 PkgDotIdx = INDEX_NONE;
	if (AssetPath.FindChar(TEXT('.'), PkgDotIdx))
	{
		PackagePath = AssetPath.Left(PkgDotIdx);
	}
	else if (!ShortAssetName.IsEmpty())
	{
		ObjectPath = AssetPath + TEXT(".") + ShortAssetName;
	}

	if (!FPackageName::DoesPackageExist(PackagePath))
	{
		return nullptr;
	}

	UAnimSequence* LoadedSeq = FindObject<UAnimSequence>(nullptr, *ObjectPath);
	if (!LoadedSeq)
	{
		LoadedSeq = LoadObject<UAnimSequence>(nullptr, *ObjectPath, nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
	if (!IsValid(LoadedSeq))
	{
		return nullptr;
	}

	const USkeletalMesh* OwnerMeshPtr = nullptr;
	const USkeleton* OwnerSkelPtr = nullptr;
	if (const USkeletalMeshComponent* OuterSkelComp = Cast<USkeletalMeshComponent>(GetOuter()))
	{
		OwnerMeshPtr = OuterSkelComp->GetSkeletalMeshAsset();
		OwnerSkelPtr = OwnerMeshPtr ? OwnerMeshPtr->GetSkeleton() : nullptr;
	}
	if (!IsClipCompatibleWithOwner(LoadedSeq, OwnerMeshPtr, OwnerSkelPtr))
	{
		return nullptr;
	}

	TraversalClipCache.Add(PathKey, LoadedSeq);
	return LoadedSeq;
}

void USpaceAnimInstance::SetDivisionCoverSnapshot(const FSpaceCoverAnimSnapshot& Snapshot)
{
	DivisionCoverSnapshot = Snapshot;
	bDivisionCoverSnapshotActive = (Snapshot.CoverState != ESpaceCoverState::Exposed);
	bBpDivisionCoverActive = bDivisionCoverSnapshotActive;
	BpDivisionCoverState = Snapshot.CoverState;
	BpDivisionCoverFacingShoulder = Snapshot.FacingShoulder;

	if (!bDivisionCoverSnapshotActive)
	{
		BpDivisionCoverPeekAlpha = 0.0f;
		BpDivisionCoverCrouchAlpha = 0.0f;
		BpDivisionCoverBlindFireAlpha = 0.0f;
		bBpDivisionBackFlushToWall = false;
		return;
	}

	BpDivisionCoverPeekAlpha = FMath::Clamp(Snapshot.PeekAlpha, 0.0f, 1.0f);
	BpDivisionCoverCrouchAlpha = FMath::Clamp(Snapshot.CrouchAlpha, 0.0f, 1.0f);
	BpDivisionCoverBlindFireAlpha = FMath::Clamp(Snapshot.BlindFireAlpha, 0.0f, 1.0f);
	bBpDivisionBackFlushToWall = Snapshot.bBackFlushToWall;
}

void USpaceAnimInstance::SetTraversalSnapshot(const FSpaceTraversalAnimSnapshot& Snapshot)
{
	TraversalSnapshot = Snapshot;
	bBpTraversalActive = Snapshot.bActive;
	BpTraversalAction = Snapshot.Action;
	BpTraversalClipPath = Snapshot.ActiveClipPath;
	BpTraversalNormalizedTime = FMath::Clamp(Snapshot.NormalizedProgress, 0.0f, 1.0f);
	BpTraversalWarpAlpha = FMath::Clamp(Snapshot.WarpAlpha, 0.0f, 1.0f);
	BpTraversalHandPlantWorldCm = Snapshot.HandPlantWorldTargetCm;
	BpTraversalLeftHandPlantWorldCm = Snapshot.LeftHandPlantWorldCm;
	BpTraversalRightHandPlantWorldCm = Snapshot.RightHandPlantWorldCm;
	BpTraversalHandPlantIKAlpha = FMath::Clamp(Snapshot.HandPlantIKAlpha, 0.0f, 1.0f);

	if (!Snapshot.bActive || Snapshot.ActiveClipPath.IsEmpty())
	{
		ActiveTraversalClip = nullptr;
		CachedTraversalClipPath.Reset();
		return;
	}

	if (CachedTraversalClipPath != Snapshot.ActiveClipPath || !IsValid(ActiveTraversalClip))
	{
		CachedTraversalClipPath = Snapshot.ActiveClipPath;
		ActiveTraversalClip = ResolveTraversalClip(Snapshot.ActiveClipPath);
	}
}

void USpaceAnimInstance::SetShipErgonomicPose(const FSpaceShipErgonomicPoseTarget& PoseTarget)
{
	ShipErgonomicPose = PoseTarget;
	bShipErgonomicPoseActive = (PoseTarget.Mode != ESpaceShipStationAnimMode::None);
	bBpShipErgonomicActive = bShipErgonomicPoseActive;
	BpShipStationMode = PoseTarget.Mode;

	if (!bShipErgonomicPoseActive)
	{
		BpShipRightHandTargetCm = FVector::ZeroVector;
		BpShipRightHandRot = FRotator::ZeroRotator;
		BpShipRightHandWeight = 0.0f;
		BpShipLeftHandTargetCm = FVector::ZeroVector;
		BpShipLeftHandRot = FRotator::ZeroRotator;
		BpShipLeftHandWeight = 0.0f;
		BpShipLeftFootTargetCm = FVector::ZeroVector;
		BpShipLeftFootRot = FRotator::ZeroRotator;
		BpShipLeftFootWeight = 0.0f;
		BpShipRightFootTargetCm = FVector::ZeroVector;
		BpShipRightFootRot = FRotator::ZeroRotator;
		BpShipRightFootWeight = 0.0f;
		BpShipHeadLookTargetCm = FVector::ZeroVector;
		BpShipSpineBreathPitchDeg = 0.0f;
		BpShipSpineCounterLeanRollDeg = 0.0f;
		BpShipLeftHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		BpShipRightHandGripPreset = ESpaceErgonomicFingerGripPreset::Neutral;
		return;
	}

	BpShipRightHandTargetCm = PoseTarget.RightHandTarget.LocationCm;
	BpShipRightHandRot = PoseTarget.RightHandTarget.Rotation;
	BpShipRightHandWeight = FMath::Clamp(PoseTarget.RightHandTarget.Weight, 0.0f, 1.0f);
	BpShipLeftHandTargetCm = PoseTarget.LeftHandTarget.LocationCm;
	BpShipLeftHandRot = PoseTarget.LeftHandTarget.Rotation;
	BpShipLeftHandWeight = FMath::Clamp(PoseTarget.LeftHandTarget.Weight, 0.0f, 1.0f);
	BpShipLeftFootTargetCm = PoseTarget.LeftFootTarget.LocationCm;
	BpShipLeftFootRot = PoseTarget.LeftFootTarget.Rotation;
	BpShipLeftFootWeight = FMath::Clamp(PoseTarget.LeftFootTarget.Weight, 0.0f, 1.0f);
	BpShipRightFootTargetCm = PoseTarget.RightFootTarget.LocationCm;
	BpShipRightFootRot = PoseTarget.RightFootTarget.Rotation;
	BpShipRightFootWeight = FMath::Clamp(PoseTarget.RightFootTarget.Weight, 0.0f, 1.0f);
	BpShipHeadLookTargetCm = PoseTarget.HeadLookTarget;
	BpShipSpineBreathPitchDeg = PoseTarget.SpineBreathPitchDeg;
	BpShipSpineCounterLeanRollDeg = PoseTarget.SpineCounterLeanRollDeg;
	BpShipLeftHandGripPreset = PoseTarget.LeftHandGripPreset;
	BpShipRightHandGripPreset = PoseTarget.RightHandGripPreset;
}

void USpaceAnimInstance::UpdatePlanetUpFootLockTraces(const float InDeltaSeconds, const FVector& SafePlanetUp)
{
	const float DeltaSeconds = FMath::Clamp(InDeltaSeconds, 0.0f, 0.05f);
	const bool bRunFootTraces = bBpEnableFootLock && !bInAir && !Bridge.bInSmartObjectSlot;
	if (!bRunFootTraces)
	{
		BpLeftFootOffsetCm = FMath::FInterpTo(BpLeftFootOffsetCm, 0.f, DeltaSeconds, 12.f);
		BpRightFootOffsetCm = FMath::FInterpTo(BpRightFootOffsetCm, 0.f, DeltaSeconds, 12.f);
		LeftFootGroundNormalWorld = FMath::VInterpTo(LeftFootGroundNormalWorld, SafePlanetUp, DeltaSeconds, 12.f).GetSafeNormal(UE_SMALL_NUMBER, SafePlanetUp);
		RightFootGroundNormalWorld = FMath::VInterpTo(RightFootGroundNormalWorld, SafePlanetUp, DeltaSeconds, 12.f).GetSafeNormal(UE_SMALL_NUMBER, SafePlanetUp);
		return;
	}

	const USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(GetOuter());
	UWorld* TraceWorld = SkelComp ? SkelComp->GetWorld() : nullptr;
	if (!TraceWorld || !SkelComp)
	{
		BpLeftFootOffsetCm = 0.f;
		BpRightFootOffsetCm = 0.f;
		LeftFootGroundNormalWorld = SafePlanetUp;
		RightFootGroundNormalWorld = SafePlanetUp;
		return;
	}

	const AActor* OwnerActor = SkelComp->GetOwner();
	const FVector CompOriginWorld = SkelComp->GetComponentLocation();
	FCollisionQueryParams QueryParams(FName(TEXT("SpaceMetaHumanFootLock")), false, OwnerActor);
	const FCollisionShape FootSoleSphere = FCollisionShape::MakeSphere(FootSoleSweepRadiusCm);
	const auto TraceOneFoot = [&](const FName FootSocket, float& InOutOffsetCm, FVector& InOutGroundNormalWorld)
	{
		if (!SkelComp->DoesSocketExist(FootSocket))
		{
			InOutOffsetCm = FMath::FInterpTo(InOutOffsetCm, 0.f, DeltaSeconds, 12.f);
			InOutGroundNormalWorld = FMath::VInterpTo(InOutGroundNormalWorld, SafePlanetUp, DeltaSeconds, 12.f).GetSafeNormal(UE_SMALL_NUMBER, SafePlanetUp);
			return;
		}
		const FVector FootWorldCm = SkelComp->GetSocketLocation(FootSocket);
		// Project foot XY onto the character's component root plane (Z=0 in Body Component Space) so flat ground
		// yields exact 0.0 cm offset instead of pulling ankles down into the floor by anatomical ankle height!
		const FVector FootOnRootPlaneCm = FootWorldCm - SafePlanetUp * FVector::DotProduct(FootWorldCm - CompOriginWorld, SafePlanetUp);
		const FVector StartCm = FootOnRootPlaneCm + SafePlanetUp * FootTraceUpCm;
		const FVector EndCm = FootOnRootPlaneCm - SafePlanetUp * FootTraceDownCm;
		FHitResult Hit;
		float TargetOffsetCm = 0.f;
		FVector TargetNormalWorld = SafePlanetUp;
		// Use a 7.5 cm radius (~15 cm foot sole diameter) sphere sweep so open-grid steel catwalks, rebar grates,
		// and deck seams bridge cleanly instead of letting a 0-radius ray fall through gaps into a -22 cm pelvis drop.
		if (TraceWorld->SweepSingleByChannel(Hit, StartCm, EndCm, FQuat::Identity, ECC_Visibility, FootSoleSphere, QueryParams)
			&& !Hit.bStartPenetrating)
		{
			const FVector HitNorm = Hit.ImpactNormal.GetSafeNormal(UE_SMALL_NUMBER, SafePlanetUp);
			if (FVector::DotProduct(HitNorm, SafePlanetUp) >= MinFootWalkableNormalDot)
			{
				const double SignedDeltaCm = FVector::DotProduct(Hit.ImpactPoint - CompOriginWorld, SafePlanetUp);
				if (SignedDeltaCm < -static_cast<double>(FootLedgeDropGuardCm))
				{
					// Foot hanging off a ledge or over a large opening (> 16 cm below capsule ground plane):
					// smoothly fade foot offset back toward 0.0 cm rather than slamming the pelvis into a crouch.
					const double DropFadeAlpha = FMath::Clamp(
						(-SignedDeltaCm - static_cast<double>(FootLedgeDropGuardCm)) / 8.0,
						0.0,
						1.0);
					TargetOffsetCm = static_cast<float>(FMath::Lerp(
						-static_cast<double>(FootLedgeDropGuardCm),
						0.0,
						DropFadeAlpha));
				}
				else
				{
					TargetOffsetCm = FMath::Clamp(static_cast<float>(SignedDeltaCm), -MaxFootOffsetCm, MaxFootOffsetCm);
				}
				TargetNormalWorld = HitNorm;
			}
		}
		InOutOffsetCm = FMath::FInterpTo(InOutOffsetCm, TargetOffsetCm, DeltaSeconds, 14.f);
		InOutGroundNormalWorld = FMath::VInterpTo(InOutGroundNormalWorld, TargetNormalWorld, DeltaSeconds, 12.f).GetSafeNormal(UE_SMALL_NUMBER, SafePlanetUp);
	};

	static const FName LeftFootBone(TEXT("foot_l"));
	static const FName RightFootBone(TEXT("foot_r"));
	TraceOneFoot(LeftFootBone, BpLeftFootOffsetCm, LeftFootGroundNormalWorld);
	TraceOneFoot(RightFootBone, BpRightFootOffsetCm, RightFootGroundNormalWorld);
}

void USpaceAnimInstance::NativeUpdateAnimation(const float DeltaSeconds)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceMotion);
	Super::NativeUpdateAnimation(DeltaSeconds);

	// --- Phase B Seam A & VS2 Combat State Synchronization (computed first so frame-0 mocap clips stay lockstep) ---
	const FVector SafePlanetUp = Bridge.PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	bBpMetaHumanActive = Bridge.bMetaHumanPipelineActive;
	BpPlanetUpWorld = SafePlanetUp;

	// Verified Lyra Directional Death playback (non-looping, holds final fallen pose on the ground).
	if (!bIsDead)
	{
		bWasDeadLastFrame = false;
		ActiveDeathClip = nullptr;
		BpDeathClipName = NAME_None;
	}
	else
	{
		if (!bWasDeadLastFrame || ActiveDeathClip == nullptr)
		{
			bWasDeadLastFrame = true;
			const double AbsX = FMath::Abs(DeathDirLocal.X);
			const double AbsY = FMath::Abs(DeathDirLocal.Y);
			const int32 QuadrantIdx = (AbsX >= AbsY)
				? ((DeathDirLocal.X >= 0.0) ? 0 : 1)   // 0=Front, 1=Back
				: ((DeathDirLocal.Y >= 0.0) ? 3 : 2);  // 3=Right, 2=Left
			const uint32 AbsSeed = static_cast<uint32>(DeathSeed >= 0 ? DeathSeed : -DeathSeed);
			if (!DirectionalDeathClips[QuadrantIdx].IsEmpty())
			{
				ActiveDeathClip = DirectionalDeathClips[QuadrantIdx][static_cast<int32>(AbsSeed % static_cast<uint32>(DirectionalDeathClips[QuadrantIdx].Num()))];
			}
			else if (!DeathClips.IsEmpty())
			{
				ActiveDeathClip = DeathClips[static_cast<int32>(AbsSeed % static_cast<uint32>(DeathClips.Num()))];
			}
			BpDeathClipName = ActiveDeathClip ? ActiveDeathClip->GetFName() : NAME_None;
		}
		if (ActiveDeathClip != nullptr)
		{
			const float DeathLen = FMath::Max(ActiveDeathClip->GetPlayLength(), 0.05f);
			const float ClampedDeathTime = FMath::Clamp(DeathElapsedSec, 0.0f, FMath::Max(DeathLen - 0.01f, 0.0f));
			BaseSamples.Reset();
			BaseSamples.Add({ActiveDeathClip, ClampedDeathTime, 1.0f});
			AdditiveSamples.Reset();
			UpperBodySample = FSample();
			IdleBreakSample = FSample();
			UpperBodyWeaponIKSuppressAlpha = 1.0f;
			ActiveMotionMatchingDatabase = nullptr;
			bBpMotionMatchingActive = false;
			bBpEnableFootLock = false;
			bDivisionCoverSnapshotActive = false;
			bBpDivisionCoverActive = false;
			bShipErgonomicPoseActive = false;
			bBpShipErgonomicActive = false;
			LeftHandIKAlpha = 0.0f;
			BpHandIKAlpha = 0.0f;
			BpWeaponForegripIKAlpha = 0.0f;
			BpLeftHandIKWeight = 0.0f;
			BpRightHandIKWeight = 0.0f;
			BpGroundSpeedCmPerSec = 0.0f;
			BpUpperBodyOverlayClipName = NAME_None;
			BpUpperBodyOverlayWeight = 0.0f;
			return;
		}
	}

	// Division Tactical Cover bridge sync (strictly no-op when inactive / CoverState == Exposed so
	// existing combat_showcase & anim_gym behavior remains 100% untouched).
	if (bDivisionCoverSnapshotActive)
	{
		if (!DivisionCoverSnapshot.WallNormalWorld.IsNearlyZero(1.0e-4))
		{
			Bridge.CoverNormalWorld = DivisionCoverSnapshot.WallNormalWorld;
		}
		Bridge.CoverPeekWorldCm = DivisionCoverSnapshot.PeekTargetWorldCm;
		Bridge.CoverPeekMode = DivisionCoverSnapshot.LegacyBridgePeekMode;

		const ESpaceCoverState DivState = DivisionCoverSnapshot.CoverState;
		const bool bDivSettledInCover = (DivState == ESpaceCoverState::CoverIdle
			|| DivState == ESpaceCoverState::CoverMoveAlongEdge
			|| DivState == ESpaceCoverState::CoverPeekOverTop
			|| DivState == ESpaceCoverState::CoverPeekLeftCorner
			|| DivState == ESpaceCoverState::CoverPeekRightCorner
			|| DivState == ESpaceCoverState::CoverBlindFire
			|| DivState == ESpaceCoverState::CoverReloading);
		if (bDivSettledInCover)
		{
			if (DivisionCoverSnapshot.CoverHeight == ESpaceCoverHeight::Low)
			{
				Bridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverLow;
			}
			else if (DivisionCoverSnapshot.CoverHeight == ESpaceCoverHeight::High)
			{
				Bridge.LayerSpec.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
			}
		}
	}

	CachedCombatEval = ComputeCombatOverlayWeights(Bridge);
	BpCoverNormalTangentWorld = ProjectCoverNormalToTangentPlane(Bridge.CoverNormalWorld, SafePlanetUp);
	BpCoverPeekWorldCm = Bridge.CoverPeekWorldCm;
	BpCoverPeekMode = static_cast<int32>(Bridge.CoverPeekMode);
	bBpWeaponPistol = Bridge.bWeaponPistol;
	BpAimOffsetYawDeg = CachedCombatEval.ClampedAimYawDeg;
	BpAimOffsetPitchDeg = CachedCombatEval.ClampedAimPitchDeg;
	BpWeaponForegripIKAlpha = CachedCombatEval.LeftHandIKWeight;
	BpSpine02BlendWeight = CachedCombatEval.Spine02BlendWeight;
	BpClavicleBlendWeight = CachedCombatEval.ClavicleBlendWeight;
	BpRightHandIKWeight = CachedCombatEval.RightHandIKWeight;
	BpLeftHandIKWeight = CachedCombatEval.LeftHandIKWeight;
	BpCoverCapsuleHalfHeightCm = CachedCombatEval.CapsuleHalfHeightCm;

	// Monotonic RecoilPulseId trigger -> peak 2.4 cm / 3.2 deg kick on trigger frame, smooth 0.16 s decay.
	float EffectiveRecoilDt = DeltaSeconds;
	if (Bridge.RecoilPulseId != LastProcessedRecoilPulseId)
	{
		LastProcessedRecoilPulseId = Bridge.RecoilPulseId;
		RecoilRecoveryTimerSec = RifleRecoilRecoverySec;
		EffectiveRecoilDt = 0.0f;
		Fire();
	}
	StepRecoilRecovery(RecoilRecoveryTimerSec, EffectiveRecoilDt, BpRecoilKickbackCm, BpRecoilPitchDeg, RifleRecoilRecoverySec);
	BpRecoilPulseCount = static_cast<int32>(LastProcessedRecoilPulseId & 0x7FFFFFFFu);

	// Monotonic MeleeActionId trigger -> CQC strike pulse tracking & montage slot sync.
	float EffectiveMeleeDt = DeltaSeconds;
	if (Bridge.MeleeActionId != LastProcessedMeleeActionId)
	{
		LastProcessedMeleeActionId = Bridge.MeleeActionId;
		MeleeStrikeTimerSec = 0.48f;
		EffectiveMeleeDt = 0.0f;
	}
	StepMeleeStrikePulse(MeleeStrikeTimerSec, EffectiveMeleeDt, BpMeleeStrikeAlpha, 0.48f);
	BpMeleeActionCount = static_cast<int32>(LastProcessedMeleeActionId & 0x7FFFFFFFu);
	const bool bWantPeek = (CachedCombatEval.bIsLowCover || CachedCombatEval.bIsHighCover)
		&& (Bridge.CoverPeekMode != 0)
		&& !(CachedCombatEval.bIsHighCover && Bridge.CoverPeekMode == 1);

	if (!Bridge.ActiveCombatMontageSlot.IsNone())
	{
		BpActiveCombatMontageSlot = Bridge.ActiveCombatMontageSlot;
	}
	else if (BpMeleeStrikeAlpha > 0.0f)
	{
		BpActiveCombatMontageSlot = FName(TEXT("UpperBody.MeleeStrike"));
	}
	else if (BpRecoilKickbackCm > 0.01f)
	{
		BpActiveCombatMontageSlot = FName(TEXT("UpperBody.AdditiveRecoil"));
	}
	else if (bWantPeek)
	{
		BpActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
	}
	else
	{
		BpActiveCombatMontageSlot = NAME_None;
	}

	SmoothedCoverPeekAlpha = FMath::FInterpTo(SmoothedCoverPeekAlpha, bWantPeek ? 1.0f : 0.0f, DeltaSeconds, 12.0f);
	SmoothedCoverPeekOffsetLocalCm = FMath::VInterpTo(SmoothedCoverPeekOffsetLocalCm, CachedCombatEval.CoverPeekOffsetLocalM * 100.0, DeltaSeconds, 12.0f);
	SmoothedCoverPelvisDropCm = FMath::FInterpTo(SmoothedCoverPelvisDropCm, CachedCombatEval.CoverPelvisDropCm, DeltaSeconds, 10.0f);
	if (bDivisionCoverSnapshotActive)
	{
		const float DivPeekTarget = FMath::Clamp(
			FMath::Max(DivisionCoverSnapshot.PeekAlpha, DivisionCoverSnapshot.BlindFireAlpha),
			0.0f,
			1.0f);
		const float DivCrouchTarget = FMath::Clamp(DivisionCoverSnapshot.CrouchAlpha, 0.0f, 1.0f);
		const float DivDropTargetCm = FMath::Max(
			DivisionCoverSnapshot.PelvisDropCm,
			CachedCombatEval.CoverPelvisDropCm * DivCrouchTarget);
		SmoothedCoverPeekAlpha = FMath::FInterpTo(SmoothedCoverPeekAlpha, DivPeekTarget, DeltaSeconds, 14.0f);
		SmoothedCoverPelvisDropCm = FMath::FInterpTo(SmoothedCoverPelvisDropCm, DivDropTargetCm, DeltaSeconds, 12.0f);
		BpCoverCapsuleHalfHeightCm = DivisionCoverSnapshot.CapsuleHalfHeightCm;
	}
	BpCoverPeekBlendAlpha = SmoothedCoverPeekAlpha;
	BpCoverPeekOffsetLocalCm = SmoothedCoverPeekOffsetLocalCm;

	// Resolve effective stance from Bridge combat overlay when MetaHuman pipeline is active.
	ESpaceStance EffectiveStance = Stance;
	if (Bridge.bMetaHumanPipelineActive)
	{
		const ESpaceLocomotionOverlay ActiveOverlay = Bridge.LayerSpec.Overlay;
		if (ActiveOverlay == ESpaceLocomotionOverlay::ArmedPatrolRifleLow
			|| ActiveOverlay == ESpaceLocomotionOverlay::ArmedAimRifle
			|| ((ActiveOverlay == ESpaceLocomotionOverlay::CombatCoverLow
				|| ActiveOverlay == ESpaceLocomotionOverlay::CombatCoverHigh)
				&& (Stance != ESpaceStance::Unarmed || Bridge.bWeaponPistol)))
		{
			EffectiveStance = (Bridge.bWeaponPistol || Stance == ESpaceStance::Pistol)
				? ESpaceStance::Pistol
				: ESpaceStance::Rifle;
		}
		else if (ActiveOverlay == ESpaceLocomotionOverlay::HandToHandGuard)
		{
			EffectiveStance = ESpaceStance::Unarmed;
		}
	}
	EffectiveStanceCached = EffectiveStance;

	FSpaceAnimProxy* PilotProxy = nullptr;
	FVector2D StrideVelocity = GroundVelocity;
	if (bIsPlayerControlled && SpacePlayerStride::Enabled())
	{
		FSpaceAnimProxy& Proxy = GetProxyOnGameThread<FSpaceAnimProxy>();
		if (Proxy.ReadPilotTravel(*this,DeltaSeconds,SafePlanetUp)) { PilotProxy = &Proxy; }
		StrideVelocity=GroundVelocity;
	}
	else if (!bIsPlayerControlled && Bridge.bMetaHumanPipelineActive && SpaceResidentStride::Enabled())
	{
		FSpaceAnimProxy& Proxy = GetProxyOnGameThread<FSpaceAnimProxy>();
		if (Proxy.ReadResidentTravel(*this,DeltaSeconds,StrideVelocity)) { PilotProxy=&Proxy; }
	}
	const FStanceClips& Set = Clips[static_cast<int32>(EffectiveStance)];
	const float Speed = static_cast<float>(StrideVelocity.Size());

	if (Speed > 0.3f)
	{
		Direction = FMath::Atan2(static_cast<float>(StrideVelocity.Y), static_cast<float>(StrideVelocity.X));
	}
	MoveBlend = FMath::FInterpTo(MoveBlend, FMath::Clamp(Speed / WalkFull, 0.f, 1.f), DeltaSeconds, 10.f);
	AirBlend = FMath::FInterpTo(AirBlend, bInAir ? 1.f : 0.f, DeltaSeconds, 9.f);
	float JogShare = FMath::Clamp((Speed - JogStart) / (JogFull - JogStart), 0.f, 1.f);

	const bool bWantsLowPose = Bridge.bMetaHumanPipelineActive
		&& Bridge.LayerSpec.Overlay == ESpaceLocomotionOverlay::CombatCoverLow;
	LowBlend = FMath::FInterpConstantTo(LowBlend, bWantsLowPose ? 1.f : 0.f, DeltaSeconds, 3.6f);
	if (bInAir || (Bridge.bInSmartObjectSlot && !bWantsLowPose)) { LowBlend = 0.f; }
	const float LowShare = FMath::SmoothStep(0.f, 1.f, LowBlend);
	float SprintShare = Set.Sprint[0] ? FMath::SmoothStep(4.1f, 5.65f, Speed)
		* (1.f - FMath::SmoothStep(.52f, .785f, FMath::Abs(Direction))) : 0.f;

	static const bool bPriorGaitBlend = FParse::Param(FCommandLine::Get(), TEXT("PriorGaitBlend"));
	if (PilotProxy && !bPriorGaitBlend)
	{
		auto& Travel = PilotProxy->PilotTravel;
		Travel.Blend.Advance(Travel.Frame.Dt,Speed*100.,JogShare,SprintShare,
			!bInAir && LowShare < .01f && !Bridge.bInSmartObjectSlot);
		JogShare = static_cast<float>(Travel.Blend.Jog.Value);
		SprintShare = static_cast<float>(Travel.Blend.Sprint.Value);
	}

	FGaitLane WalkLane(Set.Walk, Direction, WalkClipSpeed * 100.);
	double ResidentShare=0.;
	if (PilotProxy && !bIsPlayerControlled && PilotProxy->ResidentWalk.LongStep)
	{
		const auto& Travel=PilotProxy->PilotTravel;
		const bool bGrade=Travel.Footing.Surface.Valid || FMath::Abs(Travel.Grade.Blend)>.05;
		const double Mix=PilotProxy->ResidentWalk.Advance(DeltaSeconds,bGrade);
		if (Mix>.0001)
		{
			ResidentShare=WalkLane.VaryForward(Set.Walk[0],Library.FindRef(ResidentWalkTake()).Get(),Mix,Direction);
		}
	}
	const FGaitLane RunLane(Set.Jog, Direction, JogClipSpeed * 100.);
	const FGaitLane SprintLane(Set.Sprint, Direction, 635.);
	const FGaitLane LowLane(Set.CrouchWalk, Direction, 155.);
	const double UprightTravel = FMath::Lerp(WalkLane.Mix.Distance,
		FMath::Lerp(RunLane.Mix.Distance, SprintLane.Mix.Distance, SprintShare), JogShare);
	double StrideTravel = FMath::Lerp(UprightTravel, LowLane.Mix.Distance, LowShare);
	const UAnimSequence* GradeWalk = nullptr;
	const UAnimSequence* GradeRun = nullptr;
	if (PilotProxy && PilotProxy->SmartParams.Ground && LowShare<.001f && AirBlend<.03f)
	{
		const auto& Travel = PilotProxy->PilotTravel;
		if (Travel.Grade.Blend!=0.)
		{
			const bool bUp = Travel.Grade.Blend>0.;
			GradeWalk = Library.FindRef(PilotGradeTake(bUp,false)).Get();
			GradeRun = Library.FindRef(PilotGradeTake(bUp,true)).Get();
			if (GradeWalk && GradeRun)
			{
				StrideTravel = Travel.Grade.Stride(StrideTravel,Travel.Footing.Surface);
			}
		}
	}
	const UAnimSequence* TransitionClip = nullptr;
	float TransitionShare = 0.f;
	if (!bInAir && (!Bridge.bInSmartObjectSlot || bWantsLowPose))
	{
		// A short shuffle blends the stride with idle, reducing travel
		// through the same factor. Use actual tangent speed on moving decks.
		const double StepDt = PilotProxy ? PilotProxy->PilotTravel.Frame.Dt : DeltaSeconds;
		const double TravelSpeed = PilotProxy ? PilotProxy->PilotTravel.Frame.Travel/StepDt : Speed*100.;
		StrideStep = SpaceGait::Advance(StrideStep, TravelSpeed, StrideTravel * FMath::Max(.60f, MoveBlend), StepDt);
		if (PilotProxy && LowShare < .001f && AirBlend < .03f)
		{
			auto& Pilot = PilotProxy->PilotTravel;
			double Phase = StrideStep;
			const auto Sample = Pilot.State.Advance(Pilot.Frame,StrideTravel,Phase);
			if (Sample.Take != SpacePlayerStride::ETake::None)
			{
				TransitionClip = Library.FindRef(PilotStrideTake(Sample.Take)).Get();
			}
			if (TransitionClip && Sample.Time <= TransitionClip->GetPlayLength())
			{
				TransitionShare = static_cast<float>(Sample.Weight);
				StrideStep = Phase + SpaceResidentStride::FWalk::LaunchBias(Sample,Pilot.State.Distance,ResidentShare);
				PilotProxy->SmartParams.Transition = Sample;
			}
			else if (Sample.Take == SpacePlayerStride::ETake::None)
			{
				PilotProxy->SmartParams.Transition = Sample;
			}
		}
	}
	OverlayClipTime = FMath::Fmod(OverlayClipTime + FMath::Max(DeltaSeconds, 0.0f), 3600.f);
	if (Set.Idle)
	{
		IdleTime = FMath::Fmod(IdleTime + DeltaSeconds, FMath::Max(Set.Idle->GetPlayLength(), 0.05f));
	}
	if (Set.Fall)
	{
		FallTime = FMath::Fmod(FallTime + DeltaSeconds, FMath::Max(Set.Fall->GetPlayLength(), 0.05f));
	}

	const auto WrapClipTime = [](const UAnimSequence* ClipPtr, const float InClockSec) -> float
	{
		return ClipPtr ? FMath::Fmod(InClockSec, FMath::Max(ClipPtr->GetPlayLength(), 0.05f)) : 0.f;
	};

	BaseSamples.Reset();
	IdleBreakSample = FSample();
	const FSample PreviousUpper = UpperBodySample;
	UpperBodySample = FSample();
	UpperBodyWeaponIKSuppressAlpha = 0.0f;
	bHasSeatedMocapBase = false;
	bHasCrouchMocapBase = false;
	bHasMeleeMocapBase = false;
	bHasArmedMocapBase = false;

	const bool bIsSeatedSlot = Bridge.bMetaHumanPipelineActive
		&& Bridge.bInSmartObjectSlot
		&& (Bridge.bHasSeatHipTarget || IsSeatedSlotKind(Bridge.ActiveSlotKind))
		&& Bridge.ActiveSlotKind != SpaceNpcSlotIds::SitFloorCushion();

	const bool bSocialSeatedSlot = bIsSeatedSlot
		&& Bridge.ActiveSlotKind != SpaceNpcSlotIds::SitPilotHelm()
		&& Bridge.ActiveSlotKind != SpaceNpcSlotIds::SitEngineeringChair()
		&& Bridge.ActiveSlotKind != FName(TEXT("sit_turret_gunner"));

	const bool bEffectivePlayingUnequip = bPlayingUnequip;
	const float EffectiveUnequipNormT = UnequipNormalizedTime;
	// Seamless Reload-to-Foregrip blend: keep left-hand foregrip IK fully suppressed during mag-out / pouch / mag-in
	// (t in [0.0, 0.80]), then smoothly release suppression (1.0 -> 0.0 over t in [0.80, 0.98]) so the left hand
	// glides right back onto the sculpted angled foregrip as the reload finishes.
	float ReloadSuppressAlpha = 0.0f;
	if (bPlayingReload)
	{
		const float ReloadNormT = FMath::Clamp(ReloadNormalizedTime, 0.0f, 1.0f);
		if (ReloadNormT <= 0.80f)
		{
			ReloadSuppressAlpha = 1.0f;
		}
		else
		{
			const float ReleaseT = FMath::Clamp((ReloadNormT - 0.80f) / 0.18f, 0.0f, 1.0f);
			ReloadSuppressAlpha = 1.0f - FMath::SmoothStep(0.0f, 1.0f, ReleaseT);
		}
	}
	const float EquipOrUnequipSuppressAlpha = (bPlayingEquip || bEffectivePlayingUnequip) ? 1.0f : 0.0f;
	const float EffectiveWeaponIKSuppressAlpha = FMath::Max(ReloadSuppressAlpha, EquipOrUnequipSuppressAlpha);
	const bool bFullySuppressWeaponForegripIK = (EffectiveWeaponIKSuppressAlpha >= 0.99f);
	if (EffectiveWeaponIKSuppressAlpha > 0.01f)
	{
		UpperBodyWeaponIKSuppressAlpha = EffectiveWeaponIKSuppressAlpha;
		const float ForegripRemainScale = FMath::Clamp(1.0f - EffectiveWeaponIKSuppressAlpha, 0.0f, 1.0f);
		BpWeaponForegripIKAlpha *= ForegripRemainScale;
		BpLeftHandIKWeight *= ForegripRemainScale;
	}

	// AAA Upgrade 3D: Periodic anti-sync standing idle-break & seated bench-twitch scheduler.
	// Suppressed for the live player character and active ship stations so the player NEVER runs
	// autonomous NPC look-around / fidget routines on foot or while piloting a ship!
	{
		const float SafeBreakDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
		const bool bCanIdleBreak = Bridge.bMetaHumanPipelineActive
			&& !Bridge.bSpeakingToPlayer && !Bridge.bInStreetTalk
			&& !bIsPlayerControlled
			&& !bShipErgonomicPoseActive
			&& !bInAir
			&& MoveBlend < 0.08f
			&& !Bridge.bIsSpeaking
			&& !bPlayingReload
			&& !bPlayingEquip
			&& !bEffectivePlayingUnequip
			&& !bConversingGesture
			&& FireTime < 0.0f
			&& DryFireTime < 0.0f
			&& BpMeleeStrikeAlpha <= 0.01f
			&& !CachedCombatEval.bIsLowCover
			&& !CachedCombatEval.bIsHighCover
			&& !CachedCombatEval.bIsHandToHandGuard
			&& !CachedCombatEval.bIsCrateCarry
			&& (bSocialSeatedSlot || !Bridge.bInSmartObjectSlot);

		if (!bCanIdleBreak || (ActiveIdleBreakClip != nullptr && bIdleBreakWasSeated != bSocialSeatedSlot))
		{
			ActiveIdleBreakClip = nullptr;
			IdleBreakElapsedSec = 0.0f;
		}
		else if (ActiveIdleBreakClip != nullptr)
		{
			IdleBreakElapsedSec += SafeBreakDt;
			const float BreakLen = FMath::Max(ActiveIdleBreakClip->GetPlayLength(), 0.25f);
			if (IdleBreakElapsedSec >= BreakLen)
			{
				ActiveIdleBreakClip = nullptr;
				IdleBreakElapsedSec = 0.0f;
			}
			else
			{
				const float FadeIn = FMath::Clamp(IdleBreakElapsedSec / 0.25f, 0.0f, 1.0f);
				const float FadeOut = FMath::Clamp((BreakLen - IdleBreakElapsedSec) / 0.30f, 0.0f, 1.0f);
				const float BreakWeight = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut));
				IdleBreakSample = {ActiveIdleBreakClip, IdleBreakElapsedSec, BreakWeight};
			}
		}
		else
		{
			NextIdleBreakCooldownSec -= SafeBreakDt;
			if (NextIdleBreakCooldownSec <= 0.0f)
			{
				const UAnimSequence* ChosenBreak = nullptr;
				if (bSocialSeatedSlot && !BenchSitTwitchClips.IsEmpty())
				{
					ChosenBreak = BenchSitTwitchClips[IdleBreakCursor % BenchSitTwitchClips.Num()];
				}
				else if (!bIsSeatedSlot)
				{
					if (EffectiveStance == ESpaceStance::Pistol && PistolIdleBreakClip != nullptr)
					{
						ChosenBreak = PistolIdleBreakClip;
					}
					else if (EffectiveStance == ESpaceStance::Rifle && RifleIdleBreakClip != nullptr)
					{
						ChosenBreak = RifleIdleBreakClip;
					}
					else if (EffectiveStance == ESpaceStance::Unarmed && !StandingIdleBreakClips.IsEmpty())
					{
						ChosenBreak = StandingIdleBreakClips[IdleBreakCursor % StandingIdleBreakClips.Num()];
					}
				}

				if (ChosenBreak != nullptr)
				{
					ActiveIdleBreakClip = ChosenBreak;
					IdleBreakElapsedSec = 0.0f;
					bIdleBreakWasSeated = bSocialSeatedSlot;
					++IdleBreakCursor;
				}
				NextIdleBreakCooldownSec = FMath::FRandRange(9.0f, 19.0f);
			}
		}
	}

	// 1. Real Epic GASP Seated Bench / Chair / Lounge Mocap Base
	if (bIsSeatedSlot && BenchSitIdleClip != nullptr)
	{
		const UAnimSequence* SeatedClip = BenchSitIdleClip;
		// A voiced exchange owns a single timed overlay. Switching the hips
		// and spine to a second, independently looping copy made the entire
		// sitter lurch with every change of speaking turn.
		if (Bridge.bIsSpeaking && bSocialSeatedSlot && !Bridge.bSpeakingToPlayer && !Bridge.bInStreetTalk)
		{
			if (Bridge.Gesture == ESpaceConversationGesture::PointArgumentAngry || Bridge.Gesture == ESpaceConversationGesture::ExplainHands)
			{
				SeatedClip = BenchSitConvoRClip ? BenchSitConvoRClip : BenchSitIdleClip;
			}
			else
			{
				SeatedClip = BenchSitConvoLClip ? BenchSitConvoLClip : BenchSitIdleClip;
			}
		}
		if (Bench.Active && !bShipErgonomicPoseActive && HasPilotChairClips()
			&& (Bench.Contact<1. || Bench.Weight>0.))
		{
			// Blend the standing end to ordinary idle and the seated end to
			// the ongoing bench loop. They have different root heights.
			const bool bLow = Bench.Contact>.5;
			const UAnimSequence* Rest = bLow ? SeatedClip : Set.Idle ? Set.Idle : Clips[0].Idle;
			const float Share = Rest ? static_cast<float>(Bench.Weight) : 1.f;
			if (Share<1.f) { BaseSamples.Add({Rest,WrapClipTime(Rest,OverlayClipTime),1.f-Share}); }
			if (Share>0.f)
			{
				const UAnimSequence* Into = Bench.Entry==SpaceBench::EEntry::Left && BenchLeftClip ? BenchLeftClip
					: Bench.Entry==SpaceBench::EEntry::Right && BenchRightClip ? BenchRightClip : PilotSitClip;
				BaseSamples.Add({Bench.Rising ? PilotRiseClip : Into,static_cast<float>(Bench.ClipSeconds),Share});
			}
			bHasSeatedMocapBase = true;
		}
		else if (bSocialSeatedSlot && IdleBreakSample.Clip != nullptr && IdleBreakSample.Weight > 0.01f && !Bridge.bIsSpeaking)
		{
			const float KeepSeat = FMath::Clamp(1.0f - IdleBreakSample.Weight, 0.0f, 1.0f);
			if (KeepSeat > 0.01f)
			{
				BaseSamples.Add({SeatedClip, WrapClipTime(SeatedClip, OverlayClipTime), KeepSeat});
			}
			BaseSamples.Add({IdleBreakSample.Clip, IdleBreakSample.Time, IdleBreakSample.Weight});
		}
		else
		{
			// For active ship stations (especially player pilot), sample BenchSitIdleClip at a crisp
			// steady frame (0.0s) so the park-bench casual head-turning loop NEVER animates the pilot!
			const float SeatedSampleTime = (bShipErgonomicPoseActive && bIsPlayerControlled)
				? 0.0f
				: WrapClipTime(SeatedClip, bShipErgonomicPoseActive && PilotChair.bPassenger
					? static_cast<float>(SpaceDayTrip::ReadingTime(OverlayClipTime)) : OverlayClipTime);
			const float Boarding = bShipErgonomicPoseActive && HasPilotChairClips()
				? FMath::Clamp(PilotChair.Weight, 0.f, 1.f) : 0.f;
			if (Boarding < 1.f) { BaseSamples.Add({SeatedClip, SeatedSampleTime, 1.f-Boarding}); }
			if (Boarding > 0.f)
			{
				BaseSamples.Add({PilotChair.bRising ? PilotRiseClip : PilotSitClip, PilotChair.Seconds, Boarding});
			}
		}
		bHasSeatedMocapBase = true;
	}
	// Lower the body continuously through entry and exit. Each idle
	// crouch is a much deeper squat than its corresponding moving pose.
	else if (Bridge.bMetaHumanPipelineActive && LowShare > .0001f)
	{
		const UAnimSequence* LowIdle = Set.CrouchIdle ? Set.CrouchIdle : Clips[0].CrouchIdle;
		if (LowIdle)
		{
			const float Peek = (Bridge.CoverPeekMode == 1) ? FMath::Clamp(SmoothedCoverPeekAlpha, 0.f, 1.f) : 0.f;
			const UAnimSequence* HighIdle = Set.Idle ? Set.Idle : Clips[0].Idle;
			const float Crouched = HighIdle ? LowShare * (1.f-Peek) : 1.f;
			const float TravelWeight = LowLane.A ? MoveBlend : 0.f;
			const float Rest = Crouched * (1.f-TravelWeight);
			if (Rest > .0001f) { BaseSamples.Add({LowIdle, WrapClipTime(LowIdle, OverlayClipTime), Rest}); }
			LowLane.Add(BaseSamples, StrideStep, Crouched * TravelWeight);
			if (HighIdle && Crouched < .9999f)
			{
				const float UprightMove = Peek > .01f ? 0.f : MoveBlend;
				BaseSamples.Add({HighIdle, WrapClipTime(HighIdle, OverlayClipTime), (1.f-Crouched)*(1.f-UprightMove)});
				WalkLane.Add(BaseSamples, StrideStep, (1.f-Crouched)*UprightMove);
			}
			bHasCrouchMocapBase = Peek < .5f;
			bHasArmedMocapBase = EffectiveStance != ESpaceStance::Unarmed;
		}
	}
	// 3. Hand-to-Hand CQC Strike Mocap Base — retired per art direction in favor of gun combat.
	//    (Enum values and CqcStrike* clip members remain intact for ABI compatibility.)

	// 4. Standard GASP / Lyra 8-Way Locomotion, Armed Patrol/ADS & Standing Conversation Mocap
	if (BaseSamples.IsEmpty())
	{
		const float Grounded = 1.f - AirBlend;
		const UAnimSequence* ActiveIdle = Set.Idle;
		if (Bridge.bMetaHumanPipelineActive)
		{
			if (Bridge.LayerSpec.Overlay == ESpaceLocomotionOverlay::ArmedPatrolRifleLow && Set.IdleHipfire != nullptr)
			{
				ActiveIdle = Set.IdleHipfire;
			}
			else if (EffectiveStance == ESpaceStance::Unarmed
				&& Bridge.bIsSpeaking
				&& !Bridge.bSpeakingToPlayer && !Bridge.bInStreetTalk
				&& !Bridge.bInSmartObjectSlot
				&& MoveBlend < 0.15f)
			{
				if (Bridge.Gesture == ESpaceConversationGesture::NodAgree && StandingConvoAgreeClip)
				{
					ActiveIdle = StandingConvoAgreeClip;
				}
				else if ((Bridge.Gesture == ESpaceConversationGesture::CrossArmsDefensive || Bridge.Gesture == ESpaceConversationGesture::PointArgumentAngry)
					&& StandingConvoDisagreeClip)
				{
					ActiveIdle = StandingConvoDisagreeClip;
				}
				else if (StandingConvoExplainClip)
				{
					ActiveIdle = StandingConvoExplainClip;
				}
			}
		}

		if (ActiveIdle)
		{
			const float IdleBaseWeight = Grounded * (1.f - MoveBlend);
			if (IdleBreakSample.Clip != nullptr && IdleBreakSample.Weight > 0.01f && !bIsSeatedSlot && IdleBaseWeight > 0.01f)
			{
				const float BreakShare = IdleBaseWeight * IdleBreakSample.Weight;
				const float BaseShare = IdleBaseWeight * (1.f - IdleBreakSample.Weight);
				if (BaseShare > 0.005f)
				{
					BaseSamples.Add({ActiveIdle, WrapClipTime(ActiveIdle, OverlayClipTime), BaseShare});
				}
				BaseSamples.Add({IdleBreakSample.Clip, IdleBreakSample.Time, BreakShare});
			}
			else
			{
				BaseSamples.Add({ActiveIdle, WrapClipTime(ActiveIdle, OverlayClipTime), IdleBaseWeight});
			}
		}
		WalkLane.Add(BaseSamples, StrideStep, Grounded * MoveBlend * (1.f - JogShare));
		RunLane.Add(BaseSamples, StrideStep, Grounded * MoveBlend * JogShare * (1.f - SprintShare));
		SprintLane.Add(BaseSamples, StrideStep, Grounded * MoveBlend * JogShare * SprintShare);
		if (Set.Fall)
		{
			BaseSamples.Add({Set.Fall, FallTime, AirBlend});
		}
		else if (ActiveIdle)
		{
			BaseSamples.Add({ActiveIdle, WrapClipTime(ActiveIdle, OverlayClipTime), AirBlend});
		}
		if (Bridge.bMetaHumanPipelineActive && EffectiveStance != ESpaceStance::Unarmed && !BaseSamples.IsEmpty())
		{
			bHasArmedMocapBase = true;
		}
		if (GradeWalk && GradeRun)
		{
			auto& Travel = PilotProxy->PilotTravel;
			const bool bUp = Travel.Grade.Blend>0.;
			const float Share = static_cast<float>(FMath::Abs(Travel.Grade.Blend));
			for (FSample& Part : BaseSamples) { Part.Weight *= 1.f-Share; }
			const auto AddGrade = [&](const UAnimSequence* Clip, double Lead, double Weight)
			{
				if (Weight<=.0001) { return; }
				const double Time = SpaceGait::FCycle{4,StrideTravel,Lead,0.}.NormalTime(StrideStep);
				BaseSamples.Add({Clip,static_cast<float>(Time*Clip->GetPlayLength()),static_cast<float>(Weight)});
			};
			// Align each four-stride loop at maximum left toe lead.
			AddGrade(GradeWalk,bUp ? .17592 : -.01853,Share*(1.-Travel.Grade.RunShare));
			AddGrade(GradeRun,bUp ? .00479 : -.17177,Share*Travel.Grade.RunShare);
			Travel.Footing.Source = Travel.Grade;
			Travel.Footing.Source.Blend *= 1.-TransitionShare;
		}
		if (TransitionShare > 0.f)
		{
			if (TransitionShare >= .9999f) { BaseSamples.Reset(); }
			else { for (FSample& Part : BaseSamples) { Part.Weight *= 1.f - TransitionShare; } }
			BaseSamples.Add({TransitionClip,static_cast<float>(PilotProxy->SmartParams.Transition.Time),TransitionShare});
		}
	}

	// A manual crouch has an authored descent and rise. The two loops
	// on either side remain available for instant interruption on input.
	bool bPilotPosture=false;
	if (bIsPlayerControlled && Bridge.bMetaHumanPipelineActive && SpacePlayerCrouch::Enabled())
	{
		auto& Proxy=GetProxyOnGameThread<FSpaceAnimProxy>();
		const auto* Walker=Cast<ASpaceCharacter>(GetOwningActor());
		const bool Low=Walker && Walker->IsManualCrouching();
		const bool Eligible=Walker && bWantsLowPose==Low && !Bridge.bInSmartObjectSlot && !bInAir
			&& !bShipErgonomicPoseActive && !TraversalSnapshot.bActive && !bHasSeatedMocapBase
			&& Bridge.HeldPropId.IsNone() && !Ride.bOn && !FieldKit.Active && Bridge.ScannerGrip<.001f
			&& Panel.Touch.Weight<.001
			&& EffectiveStance==ESpaceStance::Unarmed && !CachedCombatEval.bIsCrateCarry
			&& !bHasMeleeMocapBase && !IsDeathPoseActive() && Set.CrouchIdle && Set.Idle;
		const auto Posture=Proxy.Crouch.Advance(DeltaSeconds,Low,Eligible,Speed*100.);
		if (Posture.Active())
		{
			const auto* Action=Library.FindRef(PilotCrouchTake(Posture.Lowering)).Get();
			if (Action && Action->GetPlayLength()>=Posture.Time)
			{
				const float Mix=static_cast<float>(Posture.Clip);
				for (auto& Sample : BaseSamples) { Sample.Weight*=1.f-Mix; }
				if (Mix>.0001f) { BaseSamples.Add({Action,static_cast<float>(Posture.Time),Mix}); }
				Proxy.SmartParams.Posture=Posture;
				bPilotPosture=true;
				bHasCrouchMocapBase|=Low;
			}
		}
	}

	// AAA Upgrade 3A: Upper-Body Bone-Masked Overlay selection
	// (Directional HitReact > Reload > Unequip/Holster > Equip > DryFire > Conversing Gesture).
	// Layers cleanly over spine_01 upward on both standing locomotion AND crouched cover (`bHasCrouchMocapBase`).
	{
		const FStanceClips& WeaponClipSet = (EffectiveStance != ESpaceStance::Unarmed)
			? Set
			: (Bridge.bWeaponPistol ? Clips[1] : Clips[2]);

		const FVector EffectiveHitDirLocal = HitReactDirLocal;
		const int32 EffectiveHitSeverity = FMath::Clamp(HitReactSeverity, 0, 2);
		const float EffectiveHitWeightScale = FMath::Clamp(HitReactWeightScale, 0.0f, 1.0f);

		if (HitReactPulseId != LastProcessedHitReactPulseId)
		{
			LastProcessedHitReactPulseId = HitReactPulseId;
			const uint32 AbsPulse = static_cast<uint32>(HitReactPulseId >= 0 ? HitReactPulseId : -HitReactPulseId);
			const double AbsX = FMath::Abs(EffectiveHitDirLocal.X);
			const double AbsY = FMath::Abs(EffectiveHitDirLocal.Y);
			const int32 QuadrantIdx = (AbsX >= AbsY)
				? ((EffectiveHitDirLocal.X >= 0.0) ? 0 : 1)   // 0=Front, 1=Back
				: ((EffectiveHitDirLocal.Y >= 0.0) ? 3 : 2);  // 3=Right, 2=Left

			const UAnimSequence* ChosenHitClip = nullptr;
			// Prefer exact Quadrant + Severity; step down severity within the same quadrant to preserve directionality.
			for (int32 TrySev = EffectiveHitSeverity; TrySev >= 0 && ChosenHitClip == nullptr; --TrySev)
			{
				const TArray<const UAnimSequence*>& Bucket = DirectionalHitReacts[QuadrantIdx][TrySev];
				if (!Bucket.IsEmpty())
				{
					ChosenHitClip = Bucket[static_cast<int32>(AbsPulse % static_cast<uint32>(Bucket.Num()))];
				}
			}
			// If a quadrant has only higher severity clips, step up within the same quadrant.
			for (int32 TrySev = EffectiveHitSeverity + 1; TrySev < 3 && ChosenHitClip == nullptr; ++TrySev)
			{
				const TArray<const UAnimSequence*>& Bucket = DirectionalHitReacts[QuadrantIdx][TrySev];
				if (!Bucket.IsEmpty())
				{
					ChosenHitClip = Bucket[static_cast<int32>(AbsPulse % static_cast<uint32>(Bucket.Num()))];
				}
			}
			if (ChosenHitClip == nullptr && !HitReactClips.IsEmpty())
			{
				ChosenHitClip = HitReactClips[static_cast<int32>(AbsPulse % static_cast<uint32>(HitReactClips.Num()))];
			}
			if (ChosenHitClip != nullptr)
			{
				ActiveHitReactClip = ChosenHitClip;
				HitReactElapsedSec = 0.0f;
			}
		}

		bool bUpperResolved = false;
		if (ActiveHitReactClip != nullptr)
		{
			HitReactElapsedSec += FMath::Max(DeltaSeconds, 0.0f);
			const float HitLen = FMath::Max(ActiveHitReactClip->GetPlayLength(), 0.20f);
			if (HitReactElapsedSec < HitLen)
			{
				const float FadeIn = FMath::Clamp(HitReactElapsedSec / 0.06f, 0.0f, 1.0f);
				const float FadeOut = FMath::Clamp((HitLen - HitReactElapsedSec) / 0.14f, 0.0f, 1.0f);
				const float HitW = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut)) * EffectiveHitWeightScale;
				UpperBodySample = {ActiveHitReactClip, HitReactElapsedSec, HitW};
				bUpperResolved = true;
			}
			else
			{
				ActiveHitReactClip = nullptr;
				HitReactElapsedSec = 0.0f;
			}
		}

		if (!bUpperResolved && bPlayingReload && WeaponClipSet.Reload != nullptr)
		{
			const float NormT = FMath::Clamp(ReloadNormalizedTime, 0.0f, 1.0f);
			const float FadeIn = FMath::Clamp(NormT / 0.08f, 0.0f, 1.0f);
			const float FadeOut = FMath::Clamp((1.0f - NormT) / 0.12f, 0.0f, 1.0f);
			const float ReloadW = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut));
			UpperBodySample = {WeaponClipSet.Reload, NormT * FMath::Max(WeaponClipSet.Reload->GetPlayLength(), 0.05f), ReloadW};
			UpperBodyWeaponIKSuppressAlpha = ReloadSuppressAlpha;
			bUpperResolved = true;
		}
		else if (!bUpperResolved && bEffectivePlayingUnequip)
		{
			// Prefer dedicated MH_MM_<Weapon>_Unequip; if absent on disk yet, gracefully reverse-evaluate Equip at (1.0 - NormT).
			const bool bHasDedicatedUnequip = (WeaponClipSet.Unequip != nullptr);
			const UAnimSequence* UnequipClip = bHasDedicatedUnequip ? WeaponClipSet.Unequip : WeaponClipSet.Equip;
			if (UnequipClip != nullptr)
			{
				const float NormT = FMath::Clamp(EffectiveUnequipNormT, 0.0f, 1.0f);
				const float FadeIn = FMath::Clamp(NormT / 0.08f, 0.0f, 1.0f);
				const float FadeOut = FMath::Clamp((1.0f - NormT) / 0.12f, 0.0f, 1.0f);
				const float UnequipW = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut));
				const float SampleNormT = bHasDedicatedUnequip ? NormT : (1.0f - NormT);
				UpperBodySample = {UnequipClip, SampleNormT * FMath::Max(UnequipClip->GetPlayLength(), 0.05f), UnequipW};
				UpperBodyWeaponIKSuppressAlpha = 1.0f;
				bUpperResolved = true;
			}
		}
		else if (!bUpperResolved && bPlayingEquip && WeaponClipSet.Equip != nullptr)
		{
			const float NormT = FMath::Clamp(EquipNormalizedTime, 0.0f, 1.0f);
			const float FadeIn = FMath::Clamp(NormT / 0.08f, 0.0f, 1.0f);
			const float FadeOut = FMath::Clamp((1.0f - NormT) / 0.12f, 0.0f, 1.0f);
			const float EquipW = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut));
			UpperBodySample = {WeaponClipSet.Equip, NormT * FMath::Max(WeaponClipSet.Equip->GetPlayLength(), 0.05f), EquipW};
			UpperBodyWeaponIKSuppressAlpha = 1.0f;
			bUpperResolved = true;
		}
		else if (!bUpperResolved && DryFireTime >= 0.f && Set.DryFire != nullptr && !Set.DryFire->IsValidAdditive())
		{
			const float DryLen = FMath::Max(Set.DryFire->GetPlayLength(), 0.12f);
			if (DryFireTime < DryLen)
			{
				const float FadeIn = FMath::Clamp(DryFireTime / 0.04f, 0.0f, 1.0f);
				const float FadeOut = FMath::Clamp((DryLen - DryFireTime) / 0.08f, 0.0f, 1.0f);
				const float DryW = FMath::SmoothStep(0.0f, 1.0f, FMath::Min(FadeIn, FadeOut));
				UpperBodySample = {Set.DryFire, DryFireTime, DryW};
				bUpperResolved = true;
			}
		}

		const bool bWantConvoGestureLayer = !bUpperResolved
			&& Bridge.bMetaHumanPipelineActive
			&& EffectiveStance == ESpaceStance::Unarmed
			&& !CachedCombatEval.bIsCrateCarry
			&& (bConversingGesture || (Bridge.bIsSpeaking && !Bridge.bInSmartObjectSlot && MoveBlend >= 0.15f));

		const auto& DeliveryCue = Bridge.SpeechCue;
		const bool bCanGesture = !bUpperResolved && DeliveryCue.bHandsFree && !bIsPlayerControlled
			&& !bInAir && !bShipErgonomicPoseActive && Bridge.bMetaHumanPipelineActive
			&& EffectiveStance == ESpaceStance::Unarmed && !CachedCombatEval.bIsCrateCarry;
		UpperBodyGestureBlend = DeliveryCue.bConversation ? 0.f :
			FMath::FInterpTo(UpperBodyGestureBlend, bWantConvoGestureLayer ? 1.0f : 0.0f, FMath::Max(DeltaSeconds, 0.0f), 7.0f);
		if (DeliveryCue.bConversation && bCanGesture)
		{
			// Sample the actual accent of the take on a stressed vowel.
			// The speech clock owns both attack and release, including cutoffs.
			const bool bOppose = Bridge.Mood == ESpaceConversationMood::Defensive || Bridge.Mood == ESpaceConversationMood::Angry;
			const bool bExplain = Bridge.Gesture == ESpaceConversationGesture::ExplainHands || (bOppose && DeliveryCue.bAnswer);
			static const bool bVariedReply = !FParse::Param(FCommandLine::Get(), TEXT("LegacyReplyArms"));
			const auto Stroke = SpaceSpeech::Stroke(DeliveryCue, bIsSeatedSlot, bExplain,
				bOppose && !DeliveryCue.bAnswer, bVariedReply);
			if (Stroke.Weight > .001f)
			{
				const UAnimSequence* Take = nullptr;
				switch (Stroke.Take)
				{
					case SpaceSpeech::ETake::Agree: Take = StandingConvoAgreeClip; break;
					case SpaceSpeech::ETake::Disagree: Take = StandingConvoDisagreeClip; break;
					case SpaceSpeech::ETake::BenchL: Take = BenchSitConvoLClip; break;
					case SpaceSpeech::ETake::BenchR: Take = BenchSitConvoRClip; break;
				}
				// Some trimmed packages map a missing social take to the resting loop.
				if (Take && Take != BenchSitIdleClip && Stroke.Time < Take->GetPlayLength())
				{
					UpperBodySample = {Take, Stroke.Time, Stroke.Weight, true, Stroke.Hands, Stroke.Lift, Stroke.Sweep};
				}
			}
		}
		else if (!bUpperResolved && UpperBodyGestureBlend > 0.01f)
		{
			const UAnimSequence* GestureClip = nullptr;
			if (bIsSeatedSlot)
			{
				GestureClip = (Bridge.Gesture == ESpaceConversationGesture::PointArgumentAngry || Bridge.Gesture == ESpaceConversationGesture::ExplainHands)
					? (BenchSitConvoRClip ? BenchSitConvoRClip : BenchSitConvoLClip)
					: (BenchSitConvoLClip ? BenchSitConvoLClip : BenchSitConvoRClip);
			}
			else if (Bridge.Gesture == ESpaceConversationGesture::NodAgree && StandingConvoAgreeClip != nullptr)
			{
				GestureClip = StandingConvoAgreeClip;
			}
			else if ((Bridge.Gesture == ESpaceConversationGesture::CrossArmsDefensive || Bridge.Gesture == ESpaceConversationGesture::PointArgumentAngry)
				&& StandingConvoDisagreeClip != nullptr)
			{
				GestureClip = StandingConvoDisagreeClip;
			}
			else
			{
				GestureClip = StandingConvoExplainClip ? StandingConvoExplainClip : StandingConvoAgreeClip;
			}

			if (GestureClip != nullptr)
			{
				if (Bridge.bSpeakingToPlayer || Bridge.bInStreetTalk)
				{
					// Use the upper body only, one onset per response. The clip eases
					// out before the last frame, without restarting on consonants.
					const auto& Cue = Bridge.SpeechCue;
					const float End = FMath::Max(.01f, GestureClip->GetPlayLength() - .01f);
					const float Time = FMath::Min(End, Cue.HandTime * FMath::Clamp(End / FMath::Max(.01f, Cue.HandDuration), .74f, 1.f));
					const float Range = bIsSeatedSlot ? .54f : .86f;
					UpperBodySample = {GestureClip, Time, Range * UpperBodyGestureBlend * Cue.HandStrength, true};
				}
				else
				{
					UpperBodySample = {GestureClip, WrapClipTime(GestureClip, OverlayClipTime), UpperBodyGestureBlend};
				}
			}
		}

		if (bCanGesture && (!UpperBodySample.Clip || UpperBodySample.Hands != SpaceSpeech::EHands::Legacy)
			&& (DeliveryCue.bConversation || PreviousUpper.Hands != SpaceSpeech::EHands::Legacy)
			&& SpaceSpeech::FitsPosture(PreviousUpper.Hands, bIsSeatedSlot))
		{
			SpaceSpeech::Transition(UpperBodySample, PreviousUpper, DeltaSeconds);
		}
		BpUpperBodyOverlayClipName = UpperBodySample.Clip ? UpperBodySample.Clip->GetFName() : NAME_None;
		BpUpperBodyOverlayWeight = UpperBodySample.Weight;
	}

	// AAA Upgrade 3B: Context-Aware 9-Point 2D Yaw x Pitch Bilinear AimOffset
	// (CrouchAimGrid when crouched, HipfireAimGrid during lowered-gun patrol, AimGrid for ADS; graceful 3-point fallback).
	AdditiveSamples.Reset();
	const bool bHasCrouchAimGrid = (Set.CrouchAimGrid[0][1] != nullptr && Set.CrouchAimGrid[1][1] != nullptr && Set.CrouchAimGrid[2][1] != nullptr);
	const bool bHasHipfireAimGrid = (Set.HipfireAimGrid[0][1] != nullptr && Set.HipfireAimGrid[1][1] != nullptr && Set.HipfireAimGrid[2][1] != nullptr);
	const bool bHasAdsAimGrid = (Set.AimGrid[0][1] != nullptr && Set.AimGrid[1][1] != nullptr && Set.AimGrid[2][1] != nullptr);

	const bool bUseCrouchAimGrid = (bHasCrouchMocapBase || Bridge.LayerSpec.Overlay == ESpaceLocomotionOverlay::CombatCoverLow) && bHasCrouchAimGrid;
	const bool bUseHipfireAimGrid = !bUseCrouchAimGrid
		&& (Bridge.LayerSpec.Overlay == ESpaceLocomotionOverlay::ArmedPatrolRifleLow)
		&& bHasHipfireAimGrid;
	const bool bHas9WayAimGrid = bUseCrouchAimGrid || bUseHipfireAimGrid || bHasAdsAimGrid;

	const float EffectiveAimPitchDeg = (FMath::Abs(CachedCombatEval.ClampedAimPitchDeg) > 0.01f)
		? CachedCombatEval.ClampedAimPitchDeg
		: FMath::RadiansToDegrees(AimPitchRad);
	const float EffectiveAimYawDeg = CachedCombatEval.ClampedAimYawDeg;

	if (bHas9WayAimGrid)
	{
		const float NormYaw = FMath::Clamp(EffectiveAimYawDeg / AimOffsetYawLimitDeg, -1.0f, 1.0f);
		const float NormPitch = FMath::Clamp(EffectiveAimPitchDeg / 60.0f, -1.0f, 1.0f);

		const int32 Y0 = (NormYaw < 0.0f) ? 0 : 1;
		const int32 Y1 = Y0 + 1;
		const float AlphaY = (NormYaw < 0.0f) ? (NormYaw + 1.0f) : NormYaw;

		const int32 P0 = (NormPitch < 0.0f) ? 0 : 1;
		const int32 P1 = P0 + 1;
		const float AlphaP = (NormPitch < 0.0f) ? (NormPitch + 1.0f) : NormPitch;

		const auto FetchAimCell = [&Set, bUseCrouchAimGrid, bUseHipfireAimGrid](const int32 YawIdx, const int32 PitchIdx) -> const UAnimSequence*
		{
			const UAnimSequence* const (*ActiveGrid)[3] = bUseCrouchAimGrid
				? Set.CrouchAimGrid
				: (bUseHipfireAimGrid ? Set.HipfireAimGrid : Set.AimGrid);
			if (ActiveGrid[YawIdx][PitchIdx] != nullptr) { return ActiveGrid[YawIdx][PitchIdx]; }
			if (ActiveGrid[1][PitchIdx] != nullptr) { return ActiveGrid[1][PitchIdx]; }
			return ActiveGrid[1][1];
		};

		const UAnimSequence* CornerClips[4] = {
			FetchAimCell(Y0, P0),
			FetchAimCell(Y1, P0),
			FetchAimCell(Y0, P1),
			FetchAimCell(Y1, P1),
		};
		const float CornerWeights[4] = {
			(1.0f - AlphaY) * (1.0f - AlphaP),
			AlphaY * (1.0f - AlphaP),
			(1.0f - AlphaY) * AlphaP,
			AlphaY * AlphaP,
		};

		for (int32 CornerIdx = 0; CornerIdx < 4; ++CornerIdx)
		{
			if (CornerClips[CornerIdx] == nullptr || CornerWeights[CornerIdx] <= 1.0e-3f)
			{
				continue;
			}
			bool bMerged = false;
			for (FSample& Existing : AdditiveSamples)
			{
				if (Existing.Clip == CornerClips[CornerIdx])
				{
					Existing.Weight += CornerWeights[CornerIdx];
					bMerged = true;
					break;
				}
			}
			if (!bMerged)
			{
				AdditiveSamples.Add({CornerClips[CornerIdx], 0.f, CornerWeights[CornerIdx]});
			}
		}
	}
	else
	{
		const float Up = FMath::Clamp(AimPitchRad / AimRangeRad, -1.f, 1.f);
		if (Up > 0.f && Set.AimUp)
		{
			AdditiveSamples.Add({Set.AimUp, 0.f, Up});
		}
		else if (Up < 0.f && Set.AimDown)
		{
			AdditiveSamples.Add({Set.AimDown, 0.f, -Up});
		}
		if (Set.AimLevel)
		{
			AdditiveSamples.Add({Set.AimLevel, 0.f, 1.f - FMath::Abs(Up)});
		}
	}
	if (FireTime >= 0.f && Set.Fire)
	{
		FireTime += DeltaSeconds;
		if (FireTime < Set.Fire->GetPlayLength())
		{
			AdditiveSamples.Add({Set.Fire, FireTime, 1.f});
		}
		else
		{
			FireTime = -1.f;
		}
	}
	if (DryFireTime >= 0.f)
	{
		if (Set.DryFire != nullptr)
		{
			DryFireTime += DeltaSeconds;
			const float DryLen = FMath::Max(Set.DryFire->GetPlayLength(), 0.12f);
			if (DryFireTime < DryLen)
			{
				if (Set.DryFire->IsValidAdditive())
				{
					AdditiveSamples.Add({Set.DryFire, DryFireTime, 1.f});
				}
			}
			else
			{
				DryFireTime = -1.f;
			}
		}
		else
		{
			DryFireTime = -1.f;
		}
	}

	const FVector2D CurrentVelLocalCm = StrideVelocity * 100.0;
	BpGroundSpeedCmPerSec = static_cast<float>(CurrentVelLocalCm.Size());
	BpGroundDirectionDeg = FMath::RadiansToDegrees(Direction);
	BpOverlayName = OverlayToName(Bridge.LayerSpec.Overlay);
	bBpInSmartObjectSlot = Bridge.bInSmartObjectSlot;
	BpActiveSlotKind = Bridge.ActiveSlotKind;
	BpSeatHipTargetWorldCm = Bridge.SeatHipTargetWorldCm;
	bBpHasSeatHipTarget = Bridge.bHasSeatHipTarget;
	BpLeftHandIKWorldCm = Bridge.LeftHandIKWorldCm;
	BpRightHandIKWorldCm = Bridge.RightHandIKWorldCm;
	BpHandIKAlpha = FMath::Clamp(Bridge.HandIKAlpha, 0.0f, 1.0f);

	// AAA Upgrade 2A: Calibrated Two-Hand Left-Hand IK Pipeline (explicit showcase vs live Bridge tracking).
	// Preserves calibrated targets+rotations written directly by showcases/gameplay while keeping live
	// ASpaceCharacter / ASpaceNpc targets & alphas updating EVERY frame (never stuck at 0 or frozen on Frame 1!).
	const bool bExternalTargetModified = !LeftHandIKTargetWorld.Equals(LastBridgeSyncedLeftHandTargetWorld, 0.05);
	const bool bExternalAlphaModified = !FMath::IsNearlyEqual(LeftHandIKAlpha, LastBridgeSyncedLeftHandAlpha, 1.0e-4f);
	const bool bExternalCallerOwnsLeftHandIK = bExplicitLeftHandIKSetThisFrame
		|| (!bLastFrameUsedBridgeLeftHandIK && !LeftHandIKTargetWorld.IsNearlyZero(1.0))
		|| (bLastFrameUsedBridgeLeftHandIK && (bExternalTargetModified || bExternalAlphaModified));

	if (bFullySuppressWeaponForegripIK)
	{
		// Upper-Body Suppression Guard: reload (t <= 0.80) / equip / unequip strictly suppress LeftHandIKAlpha to 0.0f
		// so off-hand mag-swaps and holster reaches are never pulled back onto the weapon foregrip.
		// Over reload t in [0.80, 0.98], target tracking resumes and ForegripAllow smoothly blends 0.0 -> 1.0!
		LeftHandIKAlpha = 0.0f;
		BpWeaponForegripIKAlpha = 0.0f;
		BpLeftHandIKWeight = 0.0f;
		bLastFrameUsedBridgeLeftHandIK = false;
	}
	else if (bExternalCallerOwnsLeftHandIK)
	{
		bLastFrameUsedBridgeLeftHandIK = false;
		LeftHandIKAlpha = FMath::Clamp(LeftHandIKAlpha, 0.0f, 1.0f);
	}
	else
	{
		bLastFrameUsedBridgeLeftHandIK = true;
		const bool bHasBridgeTarget = !Bridge.LeftHandIKWorldCm.IsNearlyZero(1.0);
		const float BridgeHandAlpha = FMath::Clamp(Bridge.HandIKAlpha, 0.0f, 1.0f);
		const float BridgeForegripAlpha = FMath::Clamp(Bridge.WeaponForegripIKAlpha, 0.0f, 1.0f);
		if (bHasBridgeTarget)
		{
			LeftHandIKTargetWorld = Bridge.LeftHandIKWorldCm;
			LeftHandIKRotationWorld = FRotator::ZeroRotator;
			const float DerivedAlpha = FMath::Max3(
				BridgeHandAlpha,
				BridgeForegripAlpha,
				CachedCombatEval.bUseTwoHandGrip ? CachedCombatEval.LeftHandIKWeight : 0.0f);
			LeftHandIKAlpha = FMath::Clamp(DerivedAlpha, 0.0f, 1.0f);
		}
		else
		{
			LeftHandIKTargetWorld = FVector::ZeroVector;
			LeftHandIKRotationWorld = FRotator::ZeroRotator;
			LeftHandIKAlpha = (BridgeForegripAlpha > 0.05f) ? BridgeForegripAlpha : 0.0f;
		}
		LastBridgeSyncedLeftHandTargetWorld = LeftHandIKTargetWorld;
		LastBridgeSyncedLeftHandAlpha = LeftHandIKAlpha;
	}
	bExplicitLeftHandIKSetThisFrame = false;

	// Compute / maintain exact seated pelvis Z target (cm) for ALL seated Smart-Object props (including floor cushions,
	// dining/cafe chairs, diner booths, benches, and high barstools) so pelvis rests flush on seat_z + 8.5 cm!
	const bool bAnySeatedSmartSlot = Bridge.bInSmartObjectSlot
		&& (Bridge.bHasSeatHipTarget || IsSeatedSlotKind(Bridge.ActiveSlotKind));
	if (!bIsSeatedSlot && !bAnySeatedSmartSlot)
	{
		SeatPelvisOffsetZ = 0.0f;
		bHasTargetSeatedPelvisZ = false;
		TargetSeatedPelvisZCm = 0.0f;
		TargetSeatSurfaceZCm = 0.0f;
	}
	else if (!bShipErgonomicPoseActive && bAnySeatedSmartSlot && Bridge.bHasSeatHipTarget)
	{
		bHasTargetSeatedPelvisZ = false;
		if (const USkeletalMeshComponent* SeatSkelComp = Cast<USkeletalMeshComponent>(GetOuter()))
		{
			const FVector LocalSeatCm = SeatSkelComp->GetComponentTransform().InverseTransformPosition(Bridge.SeatHipTargetWorldCm);
			const bool bIsFloorCushionSlot = (Bridge.ActiveSlotKind == SpaceNpcSlotIds::SitFloorCushion());
			if (bIsFloorCushionSlot)
			{
				// Cross-legged desert cushion: pelvis sits ~10.0 cm above cushion surface.
				if (FMath::IsFinite(LocalSeatCm.Z) && LocalSeatCm.Z >= 4.0 && LocalSeatCm.Z <= 48.0)
				{
					TargetSeatSurfaceZCm = static_cast<float>(LocalSeatCm.Z);
					TargetSeatedPelvisZCm = FMath::Clamp(static_cast<float>(LocalSeatCm.Z + 10.0), 16.0f, 56.0f);
					bHasTargetSeatedPelvisZ = true;
					SeatPelvisOffsetZ = FMath::Clamp(TargetSeatedPelvisZCm - 26.0f, -14.0f, 18.0f);
				}
			}
			else if (FMath::IsFinite(LocalSeatCm.Z) && LocalSeatCm.Z >= 18.0 && LocalSeatCm.Z <= 95.0)
			{
				// Canonical m_med_nrw sit-bone thickness = 8.5 cm above seat cushion top.
				// Exact target pelvis Z handles low lounges (~41 cm), chairs/booths/benches (~46..52 cm),
				// and high cantina/noodle barstools (~68..78 cm) with +/- 1 cm precision!
				TargetSeatSurfaceZCm = static_cast<float>(LocalSeatCm.Z);
				TargetSeatedPelvisZCm = FMath::Clamp(static_cast<float>(LocalSeatCm.Z + 8.5), 32.0f, 94.0f);
				bHasTargetSeatedPelvisZ = true;
				SeatPelvisOffsetZ = FMath::Clamp(TargetSeatedPelvisZCm - 52.0f, -18.0f, 34.0f);
			}
		}
	}
	else
	{
		bHasTargetSeatedPelvisZ = false;
		SeatPelvisOffsetZ = FMath::Clamp(SeatPelvisOffsetZ, -30.0f, 35.0f);
	}
	BpLookAtWorldCm = Bridge.LookAtWorldCm;
	bBpHasLookAtTarget = Bridge.bHasLookAtTarget;
	if (bShipErgonomicPoseActive)
	{
		if (ShipErgonomicPose.bIsWorldSpace)
		{
			if (ShipErgonomicPose.LeftHandTarget.Weight > 0.01f)
			{
				BpLeftHandIKWorldCm = ShipErgonomicPose.LeftHandTarget.LocationCm;
				LeftHandIKTargetWorld = ShipErgonomicPose.LeftHandTarget.LocationCm;
				LeftHandIKRotationWorld = ShipErgonomicPose.LeftHandTarget.Rotation;
				LeftHandIKAlpha = FMath::Clamp(ShipErgonomicPose.LeftHandTarget.Weight, 0.0f, 1.0f);
			}
			if (ShipErgonomicPose.RightHandTarget.Weight > 0.01f)
			{
				BpRightHandIKWorldCm = ShipErgonomicPose.RightHandTarget.LocationCm;
			}
			BpHandIKAlpha = FMath::Clamp(
				FMath::Max(ShipErgonomicPose.LeftHandTarget.Weight, ShipErgonomicPose.RightHandTarget.Weight),
				0.0f,
				1.0f);
			if (!bIsPlayerControlled)
			{
				Bridge.LookAtWorldCm = ShipErgonomicPose.HeadLookTarget;
				Bridge.bHasLookAtTarget = true;
				BpLookAtWorldCm = ShipErgonomicPose.HeadLookTarget;
				bBpHasLookAtTarget = true;
			}
			else
			{
				// Player pilot head gaze tracks explicit cockpit freelook ONLY (zero autonomous look-around!).
				Bridge.bHasLookAtTarget = false;
				bBpHasLookAtTarget = false;
			}
		}
		else if (!bIsPlayerControlled)
		{
			BpLookAtWorldCm = ShipErgonomicPose.HeadLookTarget;
			bBpHasLookAtTarget = true;
		}
		else
		{
			Bridge.bHasLookAtTarget = false;
			bBpHasLookAtTarget = false;
		}
	}
	BpMoodName = FSpaceConversationDirector::MoodToName(Bridge.Mood);
	BpGestureName = GestureToName(Bridge.Gesture);
	bBpIsSpeaking = Bridge.bIsSpeaking;
	bBpEnableFootLock = Bridge.bMetaHumanPipelineActive
		&& Bridge.LayerSpec.bAllowFootLockIK
		&& !bInAir
		&& !TraversalSnapshot.bActive
		&& !bShipErgonomicPoseActive;

	// Resolve character-local Planet-Up tangent velocity cleanly whether driven by GroundVelocity
	// (ASpaceCharacter / ASpaceNpc), Bridge.DesiredGroundVelLocalCm (showcase-staged NPCs),
	// or live actor world velocity projected onto SafePlanetUp.
	FVector2D EffectiveVelLocalCm = CurrentVelLocalCm;
	if (EffectiveVelLocalCm.IsNearlyZero(1.0) && !Bridge.DesiredGroundVelLocalCm.IsNearlyZero(1.0))
	{
		EffectiveVelLocalCm = Bridge.DesiredGroundVelLocalCm;
	}
	else if (EffectiveVelLocalCm.IsNearlyZero(1.0) && !Bridge.bInSmartObjectSlot)
	{
		if (const USkeletalMeshComponent* VelSkelComp = Cast<USkeletalMeshComponent>(GetOuter()))
		{
			if (const AActor* VelOwnerActor = VelSkelComp->GetOwner())
			{
				const FVector WorldVelCm = VelOwnerActor->GetVelocity();
				if (!WorldVelCm.IsNearlyZero(1.0))
				{
					EffectiveVelLocalCm = ProjectVelocityToPlanetTangent(
						WorldVelCm, VelOwnerActor->GetActorForwardVector(), SafePlanetUp);
				}
			}
		}
	}

	const FVector2D EffectiveDesiredVelLocalCm = !Bridge.DesiredGroundVelLocalCm.IsNearlyZero(1.0)
		? Bridge.DesiredGroundVelLocalCm
		: EffectiveVelLocalCm;
	const float EffectiveCurrentSpeedCm = static_cast<float>(EffectiveVelLocalCm.Size());
	const float MotionMatchRoutingSpeedCm = FMath::Max(
		EffectiveCurrentSpeedCm,
		static_cast<float>(EffectiveDesiredVelLocalCm.Size()));

	BuildLocalTangentTrajectory(
		EffectiveVelLocalCm,
		EffectiveDesiredVelLocalCm,
		Bridge.FacingYawDeltaRad,
		BpTrajectoryPositionsCm,
		BpTrajectoryYawRad);

	// Update native UE 5.8 PoseSearch Motion Matching trajectory & routed database cache (zero per-frame disk I/O).
	CachedDesiredVelLocalCm = EffectiveDesiredVelLocalCm;
	CachedMotionMatchingTrajectory = BuildTangentTrajectory(
		CachedDesiredVelLocalCm,
		Bridge.FacingYawDeltaRad,
		EffectiveCurrentSpeedCm);

	ActiveMotionMatchingDatabase = nullptr;
	if (Bridge.bMetaHumanPipelineActive && !TraversalSnapshot.bActive && !bShipErgonomicPoseActive)
	{
		EnsureMotionMatchingDatabasesLoaded();
		const FString TargetDbPath = SelectMotionMatchingDatabasePath(Bridge, EffectiveStance, MotionMatchRoutingSpeedCm);
		if (!TargetDbPath.IsEmpty())
		{
			if (const TObjectPtr<UPoseSearchDatabase>* FoundDb = PoseSearchDatabases.Find(FName(*TargetDbPath)))
			{
				UPoseSearchDatabase* CandidateDb = FoundDb->Get();
				if (IsValid(CandidateDb) && IsValid(CandidateDb->Schema.Get()) && CandidateDb->GetNumAnimationAssets() > 0)
				{
					bool bIndexReady = true;
#if WITH_EDITOR
					bIndexReady = (UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
						CandidateDb,
						UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest)
						== UE::PoseSearch::EAsyncBuildIndexResult::Success);
#endif
					if (bIndexReady)
					{
						ActiveMotionMatchingDatabase = CandidateDb;
					}
				}
			}
		}
	}
	else
	{
		bBpMotionMatchingActive = false;
	}

	const float SafeLookDt = FMath::Clamp(DeltaSeconds, 0.0f, 0.05f);
	if (PilotProxy && !bIsPlayerControlled &&
		PilotProxy->ResidentSurvey.Support!=SpaceResidentStride::ESupport::Sweep)
	{
		// Valid current-pose geometry replaces both previous-frame sweeps.
		BpLeftFootOffsetCm=BpRightFootOffsetCm=0.f;
		LeftFootGroundNormalWorld=RightFootGroundNormalWorld=SafePlanetUp;
	}
	else { UpdatePlanetUpFootLockTraces(SafeLookDt, SafePlanetUp); }

	if (Bridge.bMetaHumanPipelineActive && bShipErgonomicPoseActive && !bIsPlayerControlled && !ShipErgonomicPose.bIsWorldSpace)
	{
		const FVector LocalGazeDelta = ShipErgonomicPose.HeadLookTarget - ShipErgonomicPose.HeadAnchorCm;
		if (!LocalGazeDelta.IsNearlyZero(1.0e-3))
		{
			const double HorizLocalCm = FMath::Sqrt(LocalGazeDelta.X * LocalGazeDelta.X + LocalGazeDelta.Y * LocalGazeDelta.Y);
			const float ShipYawRad = FMath::Clamp(
				static_cast<float>(FMath::Atan2(LocalGazeDelta.Y, LocalGazeDelta.X)),
				-MaxLookAtRad,
				MaxLookAtRad);
			const float ShipPitchRad = FMath::Clamp(
				static_cast<float>(FMath::Atan2(LocalGazeDelta.Z, FMath::Max(HorizLocalCm, 1.0))),
				-MaxLookAtRad,
				MaxLookAtRad);
			DampedLookYawRad = FMath::FInterpTo(DampedLookYawRad, ShipYawRad, SafeLookDt, 6.0f);
			DampedLookPitchRad = FMath::FInterpTo(DampedLookPitchRad, ShipPitchRad, SafeLookDt, 6.0f);
		}
	}
	else if (Bridge.bMetaHumanPipelineActive && Bridge.bHasLookAtTarget)
	{
		const USkeletalMeshComponent* OwnerSkelComp = Cast<USkeletalMeshComponent>(GetOuter());
		if (const AActor* OwnerActor = OwnerSkelComp ? OwnerSkelComp->GetOwner() : nullptr)
		{
			float TargetYawRad = 0.0f;
			float TargetPitchRad = 0.0f;
			FVector Origin = OwnerActor->GetActorLocation();
			FVector Front = OwnerActor->GetActorForwardVector();
			if (Bridge.Attention > 0.f && OwnerSkelComp->GetBoneIndex(TEXT("head")) != INDEX_NONE)
			{
				const FVector Skull = OwnerSkelComp->GetSocketLocation(TEXT("head"));
				const double Height = (Skull-Origin).Dot(SafePlanetUp);
				if (!Skull.ContainsNaN() && Height > -44. && Height < 128. &&
					FVector::DistSquared(Skull,Origin) < 146.*146.)
				{
					// ComputeClampedLookAtAngles adds 68 cm for a standing
					// capsule. Cancel that offset for a sampled seated skull.
					Front = OwnerSkelComp->GetRightVector();
					Origin = Skull - SafePlanetUp * 64.;
				}
			}
			ComputeClampedLookAtAngles(
				Origin,
				Front,
				SafePlanetUp,
				Bridge.LookAtWorldCm,
				TargetYawRad,
				TargetPitchRad);
			DampedLookYawRad = FMath::FInterpTo(DampedLookYawRad, TargetYawRad, SafeLookDt, 6.0f);
			DampedLookPitchRad = FMath::FInterpTo(DampedLookPitchRad, TargetPitchRad, SafeLookDt, 6.0f);
		}
	}
	else
	{
		const float FallbackYaw = FMath::Clamp(HeadYawRad, -MaxLookAtRad, MaxLookAtRad);
		const float FallbackPitch = FMath::Clamp(HeadPitchRad, -MaxLookAtRad, MaxLookAtRad);
		DampedLookYawRad = FMath::FInterpTo(DampedLookYawRad, FallbackYaw, SafeLookDt, 6.0f);
		DampedLookPitchRad = FMath::FInterpTo(DampedLookPitchRad, FallbackPitch, SafeLookDt, 6.0f);
	}
	if (bPilotPosture)
	{
		auto& Proxy=GetProxyOnGameThread<FSpaceAnimProxy>();
		Proxy.PublishPilotPose(*this);
		Proxy.SmartParams.bBlendingGaits=true;
	}
	else if (PilotProxy) { PilotProxy->PublishPilotPose(*this); }
	else if ((bShipErgonomicPoseActive && PilotChair.bPassenger) || (Bench.Active && Bridge.bInSmartObjectSlot))
	{
		// Match the current chair clock and look target even when the
		// previous frame was still walking down the aisle.
		GetProxyOnGameThread<FSpaceAnimProxy>().PublishPilotPose(*this);
	}
}
