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

namespace
{
	const FName Pelvis(TEXT("pelvis"));
	const FName Chest(TEXT("spine_04"));

	double Unit(const int32 Seed) { return FMath::Frac(FMath::Sin(Seed*12.9898)*43758.5453); }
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

void USpaceFallComponent::LetGo(const FVector& Up)
{
	USkeletalMeshComponent* Who = Body.Get();
	Muscles = NewObject<UPhysicalAnimationComponent>(GetOwner());
	Muscles->RegisterComponent();
	Muscles->SetSkeletalMeshComponent(Who);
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
		Each->SetUseCCD(true);
		const UBodySetupCore* Setup = Each->BodySetup.Get();
		const FVector* Was = Setup ? Speed.Find(Setup->BoneName) : nullptr;
		if (Was) { Each->SetLinearVelocity(Was->GetClampedToMaxSize(450.), false); }
	}
	Who->AddImpulse((ShotWay+Up*.12)*(70.+170.*ShotShove), Chest, true);
	// What is worn, the face and the hair go by the body's final pose, which physics now has the last word on.
	TInlineComponentArray<USkeletalMeshComponent*> Worn(GetOwner());
	for (USkeletalMeshComponent* Each : Worn)
	{
		if (Each != Who && !Each->LeaderPoseComponent.IsValid()) { Each->SetTickGroup(TG_PostPhysics); }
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
	StepDrop(Dt, Up);
	USkeletalMeshComponent* Who = Body.Get();
	if (bNever || !Who || Dt <= 0.) { return; }
	if (bAtRest)
	{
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
		if (Clock > (bAtOnce ? .03 : .12) && (bAtOnce || Height < .84*StoodCm || Clock > .55))
		{
			// Too far off to tell, or nothing there for a body to rest on: the clip has the rest of it.
			if (!NearEnough() || !GroundBelow(Up)) { bNever = true; Who->SetCollisionEnabled(ECollisionEnabled::NoCollision); return; }
			LetGo(Up);
		}
		return;
	}
	LooseFor += Dt;
	if (Muscles)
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
	const double Fell = FellFromCm-FVector::DotProduct(HipsCm(), Up);
	if ((StillFor > .7 && LooseFor > 1. && bArmsDown) || (LooseFor > 9. && Most < 60.) || LooseFor > 30. || Fell > 3000.)
	{
		// Lying still. Nothing pulls on them any more, so nothing stirs them.
		bAtRest = true;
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
