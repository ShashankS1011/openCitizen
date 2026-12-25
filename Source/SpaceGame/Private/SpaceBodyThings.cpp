#include "SpaceBodyThings.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceDailyLife.h"
#include "SpaceSite.h"

namespace
{
	TUniquePtr<FArchive> Things;
	struct FFocus { FVector At; uint64 Frame; bool bBack; };
	TMap<uint32, FFocus> About;
	int64 Looked = 0, Touched = 0, Reached = 0;

	FString NameOf(const UPrimitiveComponent& Part)
	{
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(&Part);
		return (Mesh && Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetName() : FString::Printf(TEXT("%s %s"), *GetNameSafe(Part.GetOwner() ? Part.GetOwner()->GetClass() : nullptr), *Part.GetName())).Replace(TEXT(","), TEXT(";"));
	}
}

void SpaceBodyThings::Stage(const int Id)
{
	Close();
	FString Folder;
	if (FParse::Value(FCommandLine::Get(), TEXT("AutoQAShotDir="), Folder)) { Things.Reset(IFileManager::Get().CreateFileWriter(*(Folder / FString::Printf(TEXT("bodythings_%d.csv"), Id)))); }
}

void SpaceBodyThings::Focus(const ASpaceNpc& Who, const FVector& AtCm, const bool bBack)
{
	check(IsInGameThread());
	if (Things) { About.Add(Who.GetUniqueID(), {AtCm, GFrameCounter, bBack}); }
}

void SpaceBodyThings::Close()
{
	About.Reset();
	if (Things)
	{
		// (Nothing found is only good news if something was looked at.)
		UE_LOG(LogTemp, Display, TEXT("body things: %lld limbs looked at, %lld touched something, %lld reached into it"), Looked, Touched, Reached);
		Things->Close(); Things.Reset();
	}
	Looked = Touched = Reached = 0;
}

void SpaceBodyThings::Write(UWorld& World)
{
	if (!Things) { return; }
	// (The middle of each limb only, and not quite to its ends: what flesh and cloth touch, and what a joint rests on, is no fault.)
	struct FLimb { const TCHAR* Words; FName A, B; double From, To; };
	static const FLimb Limbs[] = {
		{TEXT("left upper arm"), TEXT("upperarm_l"), TEXT("lowerarm_l"), .15, .9}, {TEXT("left forearm"), TEXT("lowerarm_l"), TEXT("hand_l"), .1, .85},
		{TEXT("right upper arm"), TEXT("upperarm_r"), TEXT("lowerarm_r"), .15, .9}, {TEXT("right forearm"), TEXT("lowerarm_r"), TEXT("hand_r"), .1, .85},
		{TEXT("left thigh"), TEXT("thigh_l"), TEXT("calf_l"), .15, .9}, {TEXT("left calf"), TEXT("calf_l"), TEXT("foot_l"), .15, .8},
		{TEXT("right thigh"), TEXT("thigh_r"), TEXT("calf_r"), .15, .9}, {TEXT("right calf"), TEXT("calf_r"), TEXT("foot_r"), .15, .8},
		{TEXT("trunk"), TEXT("spine_01"), TEXT("spine_05"), 0., 1.}, {TEXT("head"), TEXT("neck_02"), TEXT("head"), .5, 1.4}};
	constexpr double Core = 2.;
	const uint64 Frame = GFrameCounter-1; // (what the bones say now was worked out for the frame before)
	FString Out;
	for (TActorIterator<ASpaceNpc> It(&World); It; ++It)
	{
		const USkeletalMeshComponent* Body = nullptr;
		TInlineComponentArray<USkeletalMeshComponent*> Skins(*It);
		for (const USkeletalMeshComponent* Skin : Skins) { if (Cast<USpaceAnimInstance>(Skin->GetAnimInstance())) { Body = Skin; break; } }
		if (!Body || It->IsHidden() || !Body->WasRecentlyRendered(.2f) || Body->GetBoneIndex(Limbs[0].A) == INDEX_NONE) { continue; }
		FCollisionQueryParams Query(FName(TEXT("BodyThings")), false, *It);
		for (const FLimb& Limb : Limbs)
		{
			const FVector P = Body->GetSocketLocation(Limb.A), Q = Body->GetSocketLocation(Limb.B), A = FMath::Lerp(P, Q, Limb.From), B = FMath::Lerp(P, Q, Limb.To);
			const double Half = .5*FVector::Dist(A, B)+Core;
			if (Half < Core+.5) { continue; }
			const FQuat Along = FRotationMatrix::MakeFromZ(B-A).ToQuat();
			const FCollisionShape Shape = FCollisionShape::MakeCapsule(Core, Half);
			TArray<FOverlapResult> Hits;
			World.OverlapMultiByChannel(Hits, .5*(A+B), Along, ECC_Visibility, Shape, Query);
			++Looked;
			double Deepest = 0.; const UPrimitiveComponent* In = nullptr;
			for (const FOverlapResult& Hit : Hits)
			{
				UPrimitiveComponent* Part = Hit.GetComponent();
				if (!Part || !Hit.bBlockingHit || Part->IsA<USkeletalMeshComponent>() || Cast<APawn>(Part->GetOwner()) || Cast<ASpaceNpc>(Part->GetOwner()) || Part->IsAttachedTo(Body)) { continue; }
				++Touched;
				FMTDResult Way;
				const double Deep = Part->ComputePenetration(Way, Shape, .5*(A+B), Along) ? Way.Distance : Core+.1;
				if (Deep > Deepest) { Deepest = Deep; In = Part; }
			}
			// (U: a shape that is only there for traces, such as the block under a table. Nobody sees a shin in it; the check leaves it out.)
			if (Deepest > Core && In) { ++Reached; Out += FString::Printf(TEXT("%s,%llu,%u,%s,%.1f,%s\n"), In->IsVisible() && !In->bHiddenInGame ? TEXT("T") : TEXT("U"), Frame, It->GetUniqueID(), Limb.Words, Deepest-Core, *NameOf(*In)); }
		}
		if (!It->IsSeated() && !It->ShipAboard())
		{
			// From the hips straight down; people are no ground for anybody.
			const FVector Up = It->GetActorUpVector(), Hips = Body->GetSocketLocation(TEXT("pelvis"));
			double Lowest = 1.e6;
			for (const TCHAR* Bone : {TEXT("ball_l"), TEXT("ball_r"), TEXT("foot_l"), TEXT("foot_r"), TEXT("calf_l"), TEXT("calf_r"), TEXT("pelvis"), TEXT("spine_05"), TEXT("head"), TEXT("hand_l"), TEXT("hand_r")}) { Lowest = FMath::Min(Lowest, (Body->GetSocketLocation(Bone)-Hips).Dot(Up)); }
			FCollisionResponseParams Ground;
			Ground.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
			FHitResult Hit;
			const bool bUnder = World.LineTraceSingleByChannel(Hit, Hips, Hips-Up*2000., ECC_Visibility, Query, Ground);
			// (Less than nothing: sunk into it. No ground anywhere below says more about the ground than about them.)
			const double Gap = bUnder ? Lowest+Hit.Distance : 0.;
			if (Gap > 25. || (Gap < -6. && Gap > -40.)) { Out += FString::Printf(TEXT("A,%llu,%u,%.0f\n"), Frame, It->GetUniqueID(), Gap); }
		}
		const FTransform Own = Body->GetComponentTransform();
		// (In a line they face the one before them, not what the line is for.)
		const bool bInLine = It->DailyLife() && World.GetTimeSeconds() < It->DailyLife()->InLineTill;
		if (const FFocus* Focus = About.Find(It->GetUniqueID()); !bInLine && Focus && Focus->Frame+2 > GFrameCounter)
		{
			const FVector To = Own.InverseTransformPosition(Focus->At);
			Out += FString::Printf(TEXT("F,%llu,%u,%.1f,%.1f,%.1f,%s\n"), Frame, It->GetUniqueID(), To.X, To.Y, To.Z, Focus->bBack ? TEXT("back") : TEXT("front"));
		}
		TArray<USceneComponent*> Kids; Body->GetChildrenComponents(true, Kids);
		for (const USceneComponent* Kid : Kids)
		{
			const UStaticMeshComponent* Thing = Cast<UStaticMeshComponent>(Kid);
			if (!Thing || !Thing->IsVisible() || !Thing->GetStaticMesh()) { continue; }
			const FBox Box = Thing->GetStaticMesh()->GetBoundingBox(); const FTransform At = Thing->GetComponentTransform().GetRelativeTransform(Own);
			const FVector Size = Box.GetExtent()*At.GetScale3D().GetAbs();
			if (Size.GetMax() < 11. || Size.GetMin() < 3.) { continue; } // (a cup, a rifle, a strap)
			const FVector Mid = At.TransformPosition(Box.GetCenter()); const FQuat Turn = At.GetRotation();
			Out += FString::Printf(TEXT("L,%llu,%u,%s,%.1f,%.1f,%.1f,%.4f,%.4f,%.4f,%.4f,%.1f,%.1f,%.1f\n"), Frame, It->GetUniqueID(), *NameOf(*Thing), Mid.X, Mid.Y, Mid.Z, Turn.X, Turn.Y, Turn.Z, Turn.W, Size.X, Size.Y, Size.Z);
		}
	}
	const auto Plain = StringCast<ANSICHAR>(*Out);
	if (Plain.Length()) { Things->Serialize(const_cast<ANSICHAR*>(Plain.Get()), Plain.Length()); }
}
