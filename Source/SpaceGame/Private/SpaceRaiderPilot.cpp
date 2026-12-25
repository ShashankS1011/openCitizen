#include "SpaceRaiderPilot.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceFactions.h"
#include "SpaceMetaHuman.h"
#include "SpaceShipSystems.h"

namespace
{
	constexpr float SeenCm = 30000.f;      // (at 300 m a head is three pixels)

	// The figure in the axes of the ship: X ahead, Y to starboard, Z up, with the pose built up from the hips.
	struct FPoser
	{
		UPoseableMeshComponent& Figure;
		FTransform ToShip;

		FTransform Bone(const TCHAR* Name) const { return Figure.GetBoneTransformByName(FName(Name), EBoneSpaces::ComponentSpace)*ToShip; }
		FVector At(const TCHAR* Name) const { return Bone(Name).GetLocation(); }
		void Put(const TCHAR* Name, const FTransform& InShip) const { Figure.SetBoneTransformByName(FName(Name), InShip.GetRelativeTransform(ToShip), EBoneSpaces::ComponentSpace); }
		void Rotate(const TCHAR* Name, const FQuat& By) const
		{
			FTransform It = Bone(Name);
			It.SetRotation((By*It.GetRotation()).GetNormalized());
			Put(Name, It);
		}
		void Aim(const TCHAR* Name, const TCHAR* Child, const FVector& Way) const
		{
			Rotate(Name, FQuat::FindBetweenNormals((At(Child)-At(Name)).GetSafeNormal(), Way.GetSafeNormal()));
		}
		void Reach(const TCHAR* Upper, const TCHAR* Lower, const TCHAR* Hand, const FVector& To, const FVector& Out) const
		{
			const FVector From = At(Upper);
			const double A = FVector::Dist(From, At(Lower)), B = FVector::Dist(At(Lower), At(Hand));
			const FVector Way = (To-From).GetSafeNormal();
			const double D = FMath::Clamp(FVector::Dist(From, To), FMath::Abs(A-B)+1., A+B-1.);
			const double Along = (D*D+A*A-B*B)/(2.*D), Off = FMath::Sqrt(FMath::Max(A*A-Along*Along, 0.));
			Aim(Upper, Lower, Way*Along+(Out-Way*(Out|Way)).GetSafeNormal()*Off);
			Aim(Lower, Hand, From+Way*D-At(Lower));
		}
	};
}

bool FSpaceRaiderPilot::Wanted()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRaiderPilot"));
	return !bPrior;
}

void FSpaceRaiderPilot::Clear()
{
	if (Figure.IsValid()) { Figure->DestroyComponent(); }
	Figure.Reset();
}

void FSpaceRaiderPilot::Seat(UStaticMeshComponent& Hull, const FSpaceShipClass& Kind, const ESpaceFaction Side, const int32 Seed)
{
	Clear();
	if (!Wanted() || !Hull.GetOwner()) { return; }
	// (The same clothes as the pilots of the passing traffic.)
	const FString Role = Side == ESpaceFaction::Concord ? TEXT("officer") : Side == ESpaceFaction::Freeholders || Side == ESpaceFaction::Kites ? TEXT("smuggler") : TEXT("pilot");
	const FString Package = SpaceMetaHuman::StreetFigure(Role, Seed, FString());
	USkeletalMesh* Mesh = Package.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *(Package+TEXT(".")+FPackageName::GetShortName(Package)));
	if (!Mesh) { return; }
	UPoseableMeshComponent* Pilot = NewObject<UPoseableMeshComponent>(Hull.GetOwner());
	Pilot->SetupAttachment(&Hull);
	Pilot->SetMobility(EComponentMobility::Movable);
	Pilot->SetSkinnedAssetAndUpdate(Mesh);
	Pilot->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pilot->SetGenerateOverlapEvents(false);
	Pilot->SetCanEverAffectNavigation(false);
	Pilot->SetCastShadow(false);
	Pilot->SetCullDistance(SeenCm);
	Pilot->RegisterComponent();
	SpaceMetaHuman::PaintStreetFigure(Pilot->CreateDynamicMaterialInstance(0), Role, Seed, FString());
	Figure = Pilot;

	// The meshes face their own +Y.
	const double Size = SpaceMetaHuman::BodyScale(Role, Seed);
	FPoser Pose{*Pilot, FTransform(FRotator(0., -90., 0.), FVector::ZeroVector, FVector(Size))};
	const FVector Ahead(1., 0., 0.), Right(0., 1., 0.), Up(0., 0., 1.);
	Pose.Rotate(TEXT("pelvis"), FQuat(Right, FMath::DegreesToRadians(-11.)));
	Pose.Rotate(TEXT("neck_01"), FQuat(Right, FMath::DegreesToRadians(9.)));
	Pose.ToShip.AddToTranslation(Kind.SeatM*100.+Up*52.-Pose.At(TEXT("pelvis")));
	for (const double S : {-1., 1.})
	{
		const bool bRight = S > 0.;
		const auto Of = [bRight](const TCHAR* Name) { return FString(Name)+(bRight ? TEXT("_r") : TEXT("_l")); };
		Pose.Aim(*Of(TEXT("thigh")), *Of(TEXT("calf")), Ahead*.95+Right*S*.13+Up*.16);
		Pose.Aim(*Of(TEXT("calf")), *Of(TEXT("foot")), Ahead*.42-Up*.90);
		Pose.Aim(*Of(TEXT("foot")), *Of(TEXT("ball")), Ahead*.95+Up*.10);
		Pose.Reach(*Of(TEXT("upperarm")), *Of(TEXT("lowerarm")), *Of(TEXT("hand")), Kind.SeatM*100.+FVector(bRight ? 40. : 36., S*27., 73.), Right*S*.55-Up*.8);
		// The fingers close round the grip.
		for (const TCHAR* Finger : {TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky")})
		{
			for (const TCHAR* Joint : {TEXT("_01"), TEXT("_02"), TEXT("_03")})
			{
				Pose.Rotate(*Of(*(FString(Finger)+Joint)), FQuat((Right*.7-Up*S*.7).GetSafeNormal(), FMath::DegreesToRadians(38.)));
			}
		}
	}
	Pilot->SetRelativeTransform(Pose.ToShip);
	Head = Pose.Bone(TEXT("head"));
	Turn = FVector2D::ZeroVector;
}

void FSpaceRaiderPilot::Look(const AActor* At, const double Dt)
{
	UPoseableMeshComponent* Pilot = Figure.Get();
	Clock -= Dt;
	if (!Pilot || Clock > 0.) { return; }
	constexpr double Step = .05;
	Clock = Step;
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(Pilot, 0);
	if (!Eye || FVector::DistSquared(Eye->GetCameraLocation(), Pilot->GetComponentLocation()) > FMath::Square(15000.)) { return; }
	FVector2D Want = FVector2D::ZeroVector;
	if (At)
	{
		const FTransform Ship = Pilot->GetAttachParent() ? Pilot->GetAttachParent()->GetComponentTransform() : FTransform::Identity;
		const FVector Way = Ship.InverseTransformVectorNoScale(At->GetActorLocation()-Pilot->GetComponentLocation()).GetSafeNormal();
		const double Yaw = FMath::Atan2(Way.Y, Way.X), Pitch = FMath::Asin(FMath::Clamp(Way.Z, -1., 1.));
		// (What is behind them they look for ahead: nobody flies with their head on their shoulder.)
		if (FMath::Abs(Yaw) < 2.2) { Want = FVector2D(FMath::Clamp(Yaw, -1.05, 1.05), FMath::Clamp(Pitch, -.35, .70)); }
	}
	const FVector2D Next = FMath::Vector2DInterpTo(Turn, Want, Step, 4.);
	if ((Next-Turn).SizeSquared() < 1.e-7) { return; }
	Turn = Next;
	FTransform It = Head;
	It.SetRotation((FQuat(FVector::UpVector, Turn.X)*FQuat(FVector::RightVector, -Turn.Y)*Head.GetRotation()).GetNormalized());
	Pilot->SetBoneTransformByName(TEXT("head"), It.GetRelativeTransform(Pilot->GetRelativeTransform()), EBoneSpaces::ComponentSpace);
}
