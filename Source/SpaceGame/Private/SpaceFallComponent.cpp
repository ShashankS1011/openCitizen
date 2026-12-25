#include "SpaceFallComponent.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/PhysicalAnimationComponent.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/BodySetup.h"
#include "SpaceBodyShape.h"
#include "SpaceBodyTape.h"
#include "SpaceFightCost.h"

namespace
{
	const FName Pelvis(TEXT("pelvis"));
	const FName Chest(TEXT("spine_04"));

	double Unit(const int32 Seed) { return FMath::Frac(FMath::Sin(Seed*12.9898)*43758.5453); }

	int32 FallingNow = 0;
}

USpaceFallComponent::USpaceFallComponent() { PrimaryComponentTick.bCanEverTick = false; }

FVector USpaceFallComponent::HipsCm() const
{
	const USkeletalMeshComponent* Who = Body.Get();
	return Who ? Who->GetSocketLocation(Pelvis) : FVector::ZeroVector;
}

void USpaceFallComponent::Begin(USkeletalMeshComponent* InBody, UStaticMeshComponent* Held, const FVector& Way, const double Shove, const double InGravityCm)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFall"));
	Body = InBody;
	ShotWay = Way.GetSafeNormal();
	ShotShove = FMath::Clamp(Shove, 0., 1.);
	GravityCm = InGravityCm;
	Clock = 0.;
	bNever = bPrior || !InBody || !InBody->GetPhysicsAsset() || InBody->GetBoneIndex(Pelvis) == INDEX_NONE;
	if (bNever)
	{
		if (!bPrior && InBody) { UE_LOG(LogTemp, Display, TEXT("[fall] %s has no physics body or no pelvis: the clip only"), *GetNameSafe(InBody->GetSkeletalMeshAsset())); }
		return;
	}
	// The bodies follow the clip from now on, so that they are already where they should be when it lets go.
	InBody->SetCollisionObjectType(ECC_PhysicsBody);
	InBody->SetCollisionResponseToAllChannels(ECR_Ignore);
	InBody->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	InBody->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	InBody->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
	InBody->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	InBody->SetEnableGravity(false); // (a world is round: see Step)
	if (Held && Held->IsVisible() && Held->GetStaticMesh())
	{
		// The hand opens: the weapon goes on with what the hand was doing.
		Held->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		const int32 Seed = static_cast<int32>(GetOwner()->GetUniqueID());
		Drop.Thing = Held;
		Drop.Velocity = ShotWay*(60.+70.*Unit(Seed));
		Drop.Spin = FVector(Unit(Seed+1)-.5, Unit(Seed+2)-.5, Unit(Seed+3)-.5)*7.;
	}
	// Shot sitting, kneeling or bent low: nothing stands them up first. They slump from just where they are.
	const FVector Up = GetOwner()->GetActorUpVector();
	if (FVector::DotProduct(HipsCm()-InBody->GetComponentLocation(), Up) < 66.*InBody->GetComponentScale().Z && NearEnough() && GroundBelow(Up))
	{
		InBody->UpdateKinematicBonesToAnim(InBody->GetComponentSpaceTransforms(), ETeleportType::TeleportPhysics, false, EAllowKinematicDeferral::DisallowDeferral);
		Hold = .015;
		LetGo(Up);
	}
}

int32 USpaceFallComponent::Falling() { return FallingNow; }

void USpaceFallComponent::BeginFilmed(USkeletalMeshComponent* InBody, const FVector& Way, const double Shove, const double InGravityCm, const double After)
{
	Body = InBody;
	bFilmed = true;
	LetAt = After;
	ShotWay = Way.GetSafeNormal();
	ShotShove = FMath::Clamp(Shove, 0., 1.);
	GravityCm = InGravityCm;
	Clock = 0.;
	bNever = !InBody || !InBody->GetPhysicsAsset() || InBody->GetBoneIndex(Pelvis) == INDEX_NONE;
	if (bNever) { return; }
	HadResponses = InBody->GetCollisionResponseToChannels();
	HadChannel = InBody->GetCollisionObjectType();
	HadCollision = InBody->GetCollisionEnabled();
	bHadGravity = InBody->IsGravityEnabled();
	HadMode = InBody->PhysicsTransformUpdateMode;
	InBody->SetCollisionObjectType(ECC_PhysicsBody);
	InBody->SetCollisionResponseToAllChannels(ECR_Ignore);
	InBody->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	InBody->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	InBody->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
	InBody->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	InBody->SetEnableGravity(false);
	static bool bTold = false;
	if (!bTold)
	{
		// (Whether the arms of this body know of its legs at all.)
		bTold = true;
		const UPhysicsAsset* Asset = InBody->GetPhysicsAsset();
		FString Off;
		for (const TCHAR* Arm : {TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("hand_l"), TEXT("hand_r")}) for (const TCHAR* Leg : {TEXT("thigh_l"), TEXT("thigh_r"), TEXT("calf_l"), TEXT("calf_r"), TEXT("pelvis"), TEXT("spine_02"), TEXT("spine_04")})
		{
			const int32 A = Asset->FindBodyIndex(FName(Arm)), B = Asset->FindBodyIndex(FName(Leg));
			if (A == INDEX_NONE || B == INDEX_NONE || !Asset->IsCollisionEnabled(A, B)) { Off += FString::Printf(TEXT(" %s/%s%s"), Arm, Leg, A == INDEX_NONE || B == INDEX_NONE ? TEXT(" (no body)") : TEXT("")); }
		}
		UE_LOG(LogTemp, Display, TEXT("[falls] %s, %d bodies; pairs that pass through one another:%s"), *Asset->GetName(), Asset->SkeletalBodySetups.Num(), Off.IsEmpty() ? TEXT(" none") : *Off);
	}
}

/** From the shock of it to nothing in a second or so. The arms go last: they are what they try to catch themselves with. */
void USpaceFallComponent::Weaken()
{
	USkeletalMeshComponent* Who = Body.Get();
	if (!Muscles || !Who) { return; }
	const double Rest = 1.-FMath::SmoothStep(.10, .95, LooseFor), Arms = 1.-FMath::SmoothStep(.45, 1.35, LooseFor);
	FPhysicalAnimationData Pull;
	Pull.bIsLocalSimulation = true;
	const auto Pulls = [&Pull](const double Much) { Pull.OrientationStrength = static_cast<float>(900.*FMath::Max(Much, .01)); Pull.AngularVelocityStrength = static_cast<float>(70.*FMath::Max(FMath::Sqrt(Much), .06)); };
	Pulls(Rest*Hold);
	Muscles->ApplyPhysicalAnimationSettingsBelow(Pelvis, Pull, true);
	Pulls(Arms*Hold);
	Muscles->ApplyPhysicalAnimationSettingsBelow(FName(TEXT("upperarm_l")), Pull, true);
	Muscles->ApplyPhysicalAnimationSettingsBelow(FName(TEXT("upperarm_r")), Pull, true);
}

/** What is drawn, for whoever checks it: the clip that goes on underneath is not. */
void USpaceFallComponent::Tape(const double Dt) const
{
	const USkeletalMeshComponent* Who = Body.Get();
	if (!SpaceBodyTape::On() || !Who || !Who->GetSkeletalMeshAsset()) { return; }
	static const TArray<FName> Names = [] { TArray<FName> All; for (int32 B = 0; B < SpaceBody::Count; ++B) { All.Add(FName(SpaceBody::BoneName(B))); } return All; }();
	SpaceBody::FPose Pose;
	for (int32 I = 0; I < SpaceBody::Count; ++I)
	{
		if (Who->GetBoneIndex(Names[I]) == INDEX_NONE) { Pose.B[I] = Pose.B[SpaceBody::Above(I)]; continue; }
		const FTransform X = Who->GetSocketTransform(Names[I], RTS_Component);
		const FQuat Q = X.GetRotation(); const FVector P = X.GetTranslation();
		Pose.B[I] = {{Q.X, Q.Y, Q.Z, Q.W}, {P.X, P.Y, P.Z}};
	}
	SpaceBody::FInput In;
	In.Dt = static_cast<float>(Dt);
	In.bOther = 1;
	const FVector At = Who->GetComponentLocation(), From = At-SpaceBodyTape::Origin(At);
	const FQuat Q = Who->GetComponentQuat();
	for (int32 I = 0; I < 3; ++I) { In.World[I] = static_cast<float>(From[I]); }
	In.WorldTurn[0] = float(Q.X); In.WorldTurn[1] = float(Q.Y); In.WorldTurn[2] = float(Q.Z); In.WorldTurn[3] = float(Q.W);
	// (By the clothes they wear, as everywhere else: under the name of the bare body the check could not draw them.)
	const USkeletalMesh* Worn = Who->GetSkeletalMeshAsset();
	TArray<USceneComponent*> Parts; Who->GetChildrenComponents(true, Parts);
	for (const USceneComponent* Part : Parts)
	{
		const USkeletalMeshComponent* Each = Cast<USkeletalMeshComponent>(Part);
		const USkeletalMesh* Asset = Each ? Each->GetSkeletalMeshAsset() : nullptr;
		if (Asset && (Asset->GetName().StartsWith(TEXT("SKM_Orbital_")) || Asset->GetName().StartsWith(TEXT("SK_StreetWear_")))) { Worn = Asset; break; }
	}
	SpaceBodyTape::Put(GetOwner()->GetUniqueID(), Worn->GetName(), TEXT("falls loose|0||||"), In, Pose, Pose, 1);
}

void USpaceFallComponent::Release(TArray<FTransform>& OutLocal)
{
	USkeletalMeshComponent* Who = Body.Get();
	OutLocal.Reset();
	if (!Who || !bLoose) { bNever = true; return; }
	const FReferenceSkeleton& Rig = Who->GetSkeletalMeshAsset()->GetRefSkeleton();
	const TArray<FTransform>& Drawn = Who->GetComponentSpaceTransforms();
	for (int32 I = 0; I < Drawn.Num(); ++I)
	{
		const int32 Above = Rig.GetParentIndex(I);
		OutLocal.Add(Above == INDEX_NONE ? Drawn[I] : Drawn[I].GetRelativeTransform(Drawn[Above]));
	}
	if (Muscles) { Muscles->DestroyComponent(); Muscles = nullptr; }
	CloseRoom(0.);
	Who->SetAllBodiesSimulatePhysics(false);
	Who->SetAllBodiesPhysicsBlendWeight(0.f);
	Who->PhysicsTransformUpdateMode = HadMode;
	Who->SetCollisionObjectType(HadChannel);
	Who->SetCollisionResponseToChannels(HadResponses);
	Who->SetCollisionEnabled(HadCollision);
	Who->SetEnableGravity(bHadGravity);
	for (const auto& Each : HadGroups) { if (Each.Key.IsValid()) { Each.Key->SetTickGroup(Each.Value); } }
	HadGroups.Reset();
	--FallingNow;
	bLoose = false;
	bNever = true;
}

bool USpaceFallComponent::NearEnough() const
{
	const APlayerController* Eyes = GetWorld()->GetFirstPlayerController();
	if (!Eyes) { return false; }
	FVector Eye = FVector::ZeroVector;
	FRotator Turn;
	Eyes->GetPlayerViewPoint(Eye, Turn);
	return FVector::Dist(Eye, HipsCm()) <= 7000.;
}

bool USpaceFallComponent::GroundBelow(const FVector& Up) const
{
	const FVector Hips = HipsCm();
	FCollisionQueryParams Query(FName(TEXT("Fall")), false, GetOwner());
	FHitResult Hit;
	// (What the body itself will be stopped by, not what the eye sees.)
	return GetWorld()->LineTraceSingleByChannel(Hit, Hips, Hips-Up*260., ECC_PhysicsBody, Query) && !Hit.bStartPenetrating;
}

// Folded up on the way over the hip, knees and back are bent further than the joints of the physics asset go. Physics set that right in one step: hips, back and
// both legs were 45 to 88 degrees elsewhere in the frame it took them. So each joint is given the room it needs, and that closes within a second.
void USpaceFallComponent::MakeRoom()
{
	Rooms.Reset();
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFoldedJoints"));
	USkeletalMeshComponent* Who = Body.Get();
	double Worst = 0.; FName Which;
	for (int32 I = 0; I < Who->Constraints.Num(); ++I)
	{
		FConstraintInstance* Each = Who->Constraints[I];
		if (!Each || Who->GetBoneIndex(Each->GetChildBoneName()) == INDEX_NONE || Who->GetBoneIndex(Each->GetParentBoneName()) == INDEX_NONE) { continue; }
		// (Child in parent, first the turn about its own length and then the swing: as the solver measures it.)
		const FQuat Child = Who->GetSocketQuaternion(Each->GetChildBoneName())*Each->GetRefFrame(EConstraintFrame::Frame1).GetRotation();
		const FQuat Parent = Who->GetSocketQuaternion(Each->GetParentBoneName())*Each->GetRefFrame(EConstraintFrame::Frame2).GetRotation();
		FQuat Swing, Twist;
		FQuat Bent = Parent.Inverse()*Child; Bent.EnforceShortestArcWith(FQuat::Identity);
		Bent.ToSwingTwist(FVector::ForwardVector, Swing, Twist);
		Swing.EnforceShortestArcWith(FQuat::Identity); Twist.EnforceShortestArcWith(FQuat::Identity);
		const double Is[3] = {FMath::Abs(FMath::RadiansToDegrees(4.*FMath::Atan2(Swing.Z, 1.+Swing.W))), FMath::Abs(FMath::RadiansToDegrees(4.*FMath::Atan2(Swing.Y, 1.+Swing.W))), FMath::Abs(FMath::RadiansToDegrees(2.*FMath::Atan2(Twist.X, Twist.W)))};
		const uint8 Motion[3] = {uint8(Each->GetAngularSwing1Motion()), uint8(Each->GetAngularSwing2Motion()), uint8(Each->GetAngularTwistMotion())};
		const double Limit[3] = {Each->GetAngularSwing1Limit(), Each->GetAngularSwing2Limit(), Each->GetAngularTwistLimit()};
		FRoom Room; Room.Joint = I;
		double Own[3], Part[3];
		for (int32 A = 0; A < 3; ++A)
		{
			const bool bFree = Motion[A] == uint8(ACM_Free);
			Own[A] = Motion[A] == uint8(ACM_Locked) ? 0. : Limit[A];
			Part[A] = bFree ? 0. : Is[A]/FMath::Max(Own[A], 1.);
			Room.Own[A] = Limit[A]; Room.Motion[A] = Motion[A];
		}
		// (Both swings share one oval.)
		const bool bSwung = FMath::Square(Part[0])+FMath::Square(Part[1]) > 1., bTwisted = Part[2] > 1.;
		if (!bSwung && !bTwisted) { continue; }
		for (int32 A = 0; A < 3; ++A)
		{
			const bool bNeeds = A < 2 ? bSwung : bTwisted;
			Room.Wide[A] = !bNeeds ? Own[A] : FMath::Min(FMath::Max(Own[A], A < 2 ? Is[A]*1.45+3. : Is[A]+5.), 175.);
			if (bNeeds && Motion[A] != uint8(ACM_Free) && Is[A]-Own[A] > Worst) { Worst = Is[A]-Own[A]; Which = Each->GetChildBoneName(); }
		}
		Rooms.Add(Room);
	}
	UE_LOG(LogTemp, Display, TEXT("[falls] person %u let go: %d joints bent further than they go, most by %.0f degrees (%s), frame %llu"), GetOwner()->GetUniqueID(), Rooms.Num(), Worst, *Which.ToString(), static_cast<uint64>(GFrameCounter));
	if (bPrior) { Rooms.Reset(); }
	CloseRoom(1.);
}

/** Left: how much of the room is left, 1 as they were let go, 0 the joints as they are in the asset. */
void USpaceFallComponent::CloseRoom(const double Left)
{
	USkeletalMeshComponent* Who = Body.Get();
	for (const FRoom& Room : Rooms)
	{
		FConstraintInstance* Each = Who && Who->Constraints.IsValidIndex(Room.Joint) ? Who->Constraints[Room.Joint] : nullptr;
		if (!Each) { continue; }
		const auto Motion = [&](const int32 A) { const auto Own = static_cast<EAngularConstraintMotion>(Room.Motion[A]); return Own == ACM_Free || Left <= 0. ? Own : ACM_Limited; };
		const auto Limit = [&](const int32 A) { return static_cast<float>(Left <= 0. ? Room.Own[A] : FMath::Max(FMath::Lerp(Room.Motion[A] == uint8(ACM_Locked) ? 0. : Room.Own[A], Room.Wide[A], Left), 1.)); };
		Each->SetAngularSwing1Limit(Motion(0), Limit(0));
		Each->SetAngularSwing2Limit(Motion(1), Limit(1));
		Each->SetAngularTwistLimit(Motion(2), Limit(2));
	}
	if (Left <= 0.) { Rooms.Reset(); }
}

void USpaceFallComponent::LetGo(const FVector& Up)
{
	USkeletalMeshComponent* Who = Body.Get();
	Muscles = NewObject<UPhysicalAnimationComponent>(GetOwner());
	Muscles->RegisterComponent();
	Muscles->SetSkeletalMeshComponent(Who);
	// The joints are set in the asset for a body of the common build, and these have bones of their own lengths: arms and legs grew by up to six centimetres
	// each in the frame physics took them, and shrank again when it let go. So each joint goes where this body has it.
	static const bool bPriorBones = FParse::Param(FCommandLine::Get(), TEXT("PriorFallBones"));
	if (!bPriorBones)
	{
		const double Size = Who->GetComponentScale().X;
		for (FConstraintInstance* Each : Who->Constraints)
		{
			if (!Each || Who->GetBoneIndex(Each->GetChildBoneName()) == INDEX_NONE || Who->GetBoneIndex(Each->GetParentBoneName()) == INDEX_NONE) { continue; }
			const FTransform Child = Who->GetSocketTransform(Each->GetChildBoneName(), RTS_Component), Parent = Who->GetSocketTransform(Each->GetParentBoneName(), RTS_Component);
			const FVector At = Child.TransformPositionNoScale(Each->GetRefFrame(EConstraintFrame::Frame1).GetLocation());
			Each->SetRefPosition(EConstraintFrame::Frame2, Parent.InverseTransformPositionNoScale(At)*Size);
		}
	}
	MakeRoom();
	static const bool bPriorRoot = FParse::Param(FCommandLine::Get(), TEXT("PriorRootFall"));
	if (bPriorRoot)
	{
		Who->SetAllBodiesSimulatePhysics(true);
		Who->SetAllBodiesPhysicsBlendWeight(1.f);
	}
	else
	{
		// Only from the hips down the chain. The skeleton has a body at its root too, between the feet, that touches
		// nothing: let go, it fell through the ground for ever and took the whole component with it, 300 m in nine seconds.
		// The dead never came to rest, and went out of sight once what they are drawn by was too far from where they lay.
		Who->PhysicsTransformUpdateMode = EPhysicsTransformUpdateMode::ComponentTransformIsKinematic;
		Who->SetAllBodiesBelowSimulatePhysics(Pelvis, true, true);
		Who->SetAllBodiesBelowPhysicsBlendWeight(Pelvis, 1.f, false, true);
	}
	// Any springs the asset has of its own in the joints would hold a limb out for good.
	Who->SetAllMotorsAngularPositionDrive(false, false);
	Who->SetAllMotorsAngularVelocityDrive(false, false);
	FPhysicalAnimationData Pull;
	Pull.bIsLocalSimulation = true;
	Pull.OrientationStrength = 900.f;
	Pull.AngularVelocityStrength = 70.f;
	Muscles->ApplyPhysicalAnimationSettingsBelow(Pelvis, Pull, false);
	Muscles->SetStrengthMultiplyer(static_cast<float>(Hold));
	for (FBodyInstance* Each : Who->Bodies)
	{
		if (!Each || !Each->IsInstanceSimulatingPhysics()) { continue; }
		Each->LinearDamping = .08f;
		Each->AngularDamping = 1.6f;
		Each->UpdateDampingProperties();
		Each->SetMaxDepenetrationVelocity(150.f);
		// (Thrown by a charge, a leg spun half a turn about its own length in one frame while the hips under it hardly moved.)
		static const bool bPriorSpin = FParse::Param(FCommandLine::Get(), TEXT("PriorLimbSpin"));
		if (!bPriorSpin) { Each->SetMaxAngularVelocityInRadians(13.f, false); }
		Each->SetUseCCD(true);
		const UBodySetupCore* Setup = Each->BodySetup.Get();
		const FVector* Was = Setup ? Speed.Find(Setup->BoneName) : nullptr;
		if (Was) { Each->SetLinearVelocity(Was->GetClampedToMaxSize(450.), false); }
	}
	if (bFilmed) { ++FallingNow; Weaken(); Muscles->SetStrengthMultiplyer(1.f); }
	// (Filmed, they have the shove already.)
	Who->AddImpulse((ShotWay+Up*.12)*((70.+170.*ShotShove)*(bFilmed ? .25 : 1.)), Chest, true);
	// What is worn, the face and the hair go by the body's final pose, which physics now has the last word on.
	TInlineComponentArray<USkeletalMeshComponent*> Worn(GetOwner());
	for (USkeletalMeshComponent* Each : Worn)
	{
		if (Each != Who && !Each->LeaderPoseComponent.IsValid())
		{
			if (bFilmed) { HadGroups.Add({Each, Each->PrimaryComponentTick.TickGroup}); }
			Each->SetTickGroup(TG_PostPhysics);
		}
	}
	FellFromCm = FVector::DotProduct(HipsCm(), Up);
	bLoose = true;
}

bool USpaceFallComponent::LayArmsDown(const FVector& Up) const
{
	// An arm can come to balance on its elbow or its shoulder. Nobody's does: it tips over, away from the body.
	static const FName Hands[] = {FName(TEXT("hand_l")), FName(TEXT("hand_r"))};
	static const FName Fores[] = {FName(TEXT("lowerarm_l")), FName(TEXT("lowerarm_r"))};
	static const FName Uppers[] = {FName(TEXT("upperarm_l")), FName(TEXT("upperarm_r"))};
	USkeletalMeshComponent* Who = Body.Get();
	if (!Who) { return true; }
	const FVector Across = Who->GetSocketLocation(Uppers[0]) - Who->GetSocketLocation(Uppers[1]);
	bool bDown = true;
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FVector Shoulder = Who->GetSocketLocation(Uppers[Side]), Elbow = Who->GetSocketLocation(Fores[Side]), Hand = Who->GetSocketLocation(Hands[Side]);
		const FVector Fore = (Hand-Elbow).GetSafeNormal(), Whole = (Hand-Shoulder).GetSafeNormal();
		const double Raised = FMath::Max(FVector::DotProduct(Fore, Up), FVector::DotProduct(Whole, Up));
		if (Raised < .62) { continue; }
		bDown = false;
		const FVector Flat = (Across-Up*FVector::DotProduct(Across, Up)).GetSafeNormal()*(Side == 0 ? 1. : -1.);
		for (const FName Part : {Fores[Side], Hands[Side]})
		{
			FBodyInstance* Each = Who->GetBodyInstance(Part);
			if (Each && Each->IsInstanceSimulatingPhysics()) { Each->AddForce((Flat*.8-Up*.6)*700., true, true); }
		}
	}
	return bDown;
}

void USpaceFallComponent::OpenOut(const FVector& Up) const
{
	// The clips end bent double, and a body let go like that can come to rest with its head under its hips. A real one
	// is thrown open as it lands: chest one way, knees the other, along the ground, for as long as it is folded.
	static const FName Chests[] = {FName(TEXT("spine_04")), FName(TEXT("spine_05")), FName(TEXT("head"))};
	static const FName Shins[] = {FName(TEXT("calf_l")), FName(TEXT("calf_r"))};
	USkeletalMeshComponent* Who = Body.Get();
	if (!Who) { return; }
	const FVector Hips = HipsCm();
	const FVector Trunk = Who->GetSocketLocation(Chests[1])-Hips;
	const FVector Knees = .5*(Who->GetSocketLocation(Shins[0])+Who->GetSocketLocation(Shins[1]))-Hips;
	const double Shut = FMath::SmoothStep(-.35, .35, FVector::DotProduct(Trunk.GetSafeNormal(), Knees.GetSafeNormal()));
	if (Shut < .02) { return; }
	const FVector Along = FVector::VectorPlaneProject(Trunk-Knees, Up).GetSafeNormal();
	const double Fade = 1.-FMath::SmoothStep(1.3, 2.4, LooseFor);
	const auto Push = [&](const FName Part, const FVector& Way)
	{
		FBodyInstance* Each = Who->GetBodyInstance(Part);
		if (Each && Each->IsInstanceSimulatingPhysics()) { Each->AddForce(Way*(620.*Shut*Fade), true, true); }
	};
	for (const FName Part : Chests) { Push(Part, Along); }
	for (const FName Part : Shins) { Push(Part, -Along); }
}

void USpaceFallComponent::Step(const double Dt, const FVector& Up)
{
	const FSpaceFightCost::FScope Timed(FSpaceFightCost::Falls);
	StepDrop(Dt, Up);
	USkeletalMeshComponent* Who = Body.Get();
	if (bNever || !Who || Dt <= 0.) { return; }
	if (bAtRest)
	{
		if (TapeFor > 0.) { TapeFor -= Dt; Tape(Dt); }
		// Something has stirred them: they weigh what they did, and settle again. (Going to sleep takes a frame or two.)
		StirredFor = Who->IsAnyRigidBodyAwake() ? StirredFor+Dt : 0.;
		if (StirredFor < .15) { return; }
		bAtRest = false;
		StirredFor = StillFor = 0.;
		LooseFor = 1.3;
		FellFromCm = FVector::DotProduct(HipsCm(), Up);
	}
	Clock += Dt;
	if (!bLoose)
	{
		// How fast every part of them is going, for when the clip lets go.
		for (const FBodyInstance* Each : Who->Bodies)
		{
			const UBodySetupCore* Setup = Each ? Each->BodySetup.Get() : nullptr;
			if (!Setup) { continue; }
			const FVector Now = Who->GetSocketLocation(Setup->BoneName);
			if (const FVector* Was = Last.Find(Setup->BoneName))
			{
				FVector& Rate = Speed.FindOrAdd(Setup->BoneName);
				Rate = FMath::Lerp(Rate, (Now-*Was)/Dt, FMath::Min(Dt*30., 1.));
			}
			Last.Add(Setup->BoneName, Now);
		}
		const double Height = FVector::DotProduct(HipsCm()-Who->GetComponentLocation(), Up);
		StoodCm = FMath::Max(StoodCm, Height);
		// The knees have gone, or it has been long enough.
		if (bFilmed ? bAtOnce || Clock > LetAt : Clock > (bAtOnce ? .03 : .12) && (bAtOnce || Height < .84*StoodCm || Clock > .55))
		{
			// Too far off to tell, or nothing there for a body to rest on: the clip has the rest of it.
			if (!NearEnough() || !GroundBelow(Up)) { bNever = true; Who->SetCollisionEnabled(ECollisionEnabled::NoCollision); return; }
			LetGo(Up);
		}
		return;
	}
	LooseFor += Dt;
	if (Rooms.Num()) { CloseRoom(1.-FMath::SmoothStep(.05, 1., LooseFor)); }
	if (bFilmed) { Weaken(); Tape(Dt); }
	else if (Muscles)
	{
		// Going limp: from the shock of it to nothing before they land. Any longer holds them in the clip's last pose.
		const double Tone = 1.-FMath::SmoothStep(.06, .70, LooseFor);
		Muscles->SetStrengthMultiplyer(static_cast<float>(FMath::Max(Tone*Hold, .004)));
	}
	Who->AddForceToAllBodiesBelow(-Up*GravityCm, NAME_None, true, true);
	if (LooseFor > .2 && LooseFor < 2.4) { OpenOut(Up); }
	const bool bArmsDown = LooseFor < .8 || LooseFor > 6. || LayArmsDown(Up);
	double Most = 0.;
	for (const FBodyInstance* Each : Who->Bodies)
	{
		if (Each && Each->IsInstanceSimulatingPhysics()) { Most = FMath::Max(Most, Each->GetUnrealWorldVelocity().Size()); }
	}
	StillFor = Most < 14. ? StillFor+Dt : 0.;
	if (bFilmed) { const FBodyInstance* Hip = Who->GetBodyInstance(Pelvis); const FBodyInstance* Top = Who->GetBodyInstance(Chest); SlowFor = Hip && Top && Hip->GetUnrealWorldVelocity().Size() < 32. && Top->GetUnrealWorldVelocity().Size() < 45. ? SlowFor+Dt : 0.; }
	const double Fell = FellFromCm-FVector::DotProduct(HipsCm(), Up);
	if ((StillFor > .7 && LooseFor > 1. && bArmsDown) || (LooseFor > 9. && Most < 60.) || LooseFor > 30. || Fell > 3000.)
	{
		// Lying still. Nothing pulls on them any more, so nothing stirs them.
		bAtRest = true;
		if (bFilmed) { bFilmed = false; TapeFor = 1.; --FallingNow; } // (dead: they lie there for good)
		for (FBodyInstance* Each : Who->Bodies)
		{
			if (Each && Each->IsInstanceSimulatingPhysics())
			{
				Each->SetLinearVelocity(FVector::ZeroVector, false);
				Each->SetAngularVelocityInRadians(FVector::ZeroVector, false);
			}
		}
		if (Muscles) { Muscles->DestroyComponent(); Muscles = nullptr; }
		static const bool bPriorRest = FParse::Param(FCommandLine::Get(), TEXT("PriorDeadRest"));
		if (!bPriorRest)
		{
			// What they are drawn by is reckoned from where they lie now, with room to spare: asleep, nothing reckons it again.
			TInlineComponentArray<USkeletalMeshComponent*> Worn(GetOwner());
			for (USkeletalMeshComponent* Each : Worn) { Each->SetBoundsScale(2.5f); Each->UpdateBounds(); Each->MarkRenderTransformDirty(); }
		}
		Who->PutAllRigidBodiesToSleep();
	}
}

void USpaceFallComponent::Abandon()
{
	// What they were drawn with is being taken away.
	bNever = true;
	if (bFilmed && bLoose) { --FallingNow; bFilmed = false; }
	Drop.Thing.Reset();
	if (Muscles) { Muscles->DestroyComponent(); Muscles = nullptr; }
	if (USkeletalMeshComponent* Who = Body.Get())
	{
		if (bLoose) { Who->SetAllBodiesSimulatePhysics(false); }
		Who->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void USpaceFallComponent::StepDrop(const double Dt, const FVector& Up) { StepThing(Drop, Dt, Up, GravityCm, GetOwner()); }

void USpaceFallComponent::StepThing(FDrop& Drop, const double Dt, const FVector& Up, const double GravityCm, const AActor* Ignore)
{
	UStaticMeshComponent* Thing = Drop.Thing.Get();
	if (!Thing || !Thing->GetStaticMesh() || Drop.bDown || Dt <= 0.) { return; }
	Drop.Age += Dt;
	const FBox Box = Thing->GetStaticMesh()->GetBoundingBox();
	const FTransform Now = Thing->GetComponentTransform();
	const FVector Middle = Now.TransformPosition(Box.GetCenter());
	Drop.Velocity -= Up*(GravityCm*Dt);
	const FVector Next = Middle+Drop.Velocity*Dt;
	// The thinnest way through it is the way it ends up lying.
	const FVector Half = Box.GetExtent()*Now.GetScale3D().GetAbs();
	const int32 Thin = Half.X < Half.Y && Half.X < Half.Z ? 0 : Half.Y < Half.Z ? 1 : 2;
	const FVector Axis(Thin == 0, Thin == 1, Thin == 2);
	FCollisionQueryParams Query(FName(TEXT("Drop")), true, Ignore);
	FHitResult Hit;
	const double Under = Half[Thin];
	const bool bFloor = Thing->GetWorld()->LineTraceSingleByChannel(Hit, Middle+Up*20., Next-Up*(Under+1.), ECC_Visibility, Query);
	FQuat Turn = Now.GetRotation();
	FVector At = Next;
	if (bFloor && FVector::DotProduct(Hit.ImpactNormal, Up) > .35)
	{
		At = Hit.ImpactPoint+Hit.ImpactNormal*Under;
		const double Into = FVector::DotProduct(Drop.Velocity, Hit.ImpactNormal);
		const FVector Side = Turn.RotateVector(Axis), Wanted = FVector::DotProduct(Side, Hit.ImpactNormal) >= 0. ? Hit.ImpactNormal : -Hit.ImpactNormal;
		const FQuat Lay = FQuat::FindBetweenNormals(Side, Wanted);
		if (Into < -90. && Drop.Bounces < 3)
		{
			++Drop.Bounces;
			Drop.Velocity = (Drop.Velocity-Hit.ImpactNormal*Into)*.55-Hit.ImpactNormal*(Into*.24);
			// Whichever end came down first throws it over toward flat.
			FVector About; double Angle;
			Lay.ToAxisAndAngle(About, Angle);
			Drop.Spin = Drop.Spin*.35+About*(FMath::Min(Angle, 1.6)*7.);
			At += Hit.ImpactNormal*.5;
		}
		else
		{
			Drop.Velocity = FVector::VectorPlaneProject(Drop.Velocity, Hit.ImpactNormal)*FMath::Exp(-7.*Dt);
			Drop.Spin *= FMath::Exp(-14.*Dt);
			Turn = FQuat::Slerp(FQuat::Identity, Lay, FMath::Min(Dt*13., 1.))*Turn;
			Drop.bDown = Lay.GetAngle() < .015 && Drop.Velocity.Size() < 5.;
		}
	}
	const double Rate = Drop.Spin.Size();
	if (Rate > 1.e-3) { Turn = FQuat(Drop.Spin/Rate, Rate*Dt)*Turn; }
	Turn.Normalize();
	Thing->SetWorldLocationAndRotation(At-Turn.RotateVector(Box.GetCenter()*Now.GetScale3D()), Turn);
	if (Drop.Age > 12.) { Drop.bDown = true; }
}
