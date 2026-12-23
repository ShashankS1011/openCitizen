#include "SpaceSite.h"

#include "SpaceDailyLife.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceShip.h"
#include "SpaceMetaHuman.h"

// A crate is carried in two hands. At a counter both hands are wanted for something else, and it used to swing
// from one of them like an empty box. They set it down beside them, and take it up again when they go.

namespace
{
	bool IsCrate(const FName Prop)
	{
		static const FName Small(TEXT("prop_cargo_crate_small")), Large(TEXT("prop_cargo_crate"));
		return Prop == Small || Prop == Large;
	}

	constexpr double SetDownSeconds = .55;
}

bool ASpaceNpc::FindCargoRest(const FName Prop, FTransform& Out) const
{
	FSpaceHeldPropMountSpec Spec;
	if (!GetWorld() || !Body || !SpaceMetaHuman::FindHeldPropMountSpec(Prop, Spec)) { return false; }
	FName Socket;
	const FVector Size = SpaceMetaHuman::ResolveHeldPropAttachment(Body, Spec, Socket).GetScale3D();
	const FVector Side = FVector::CrossProduct(Up, Facing).GetSafeNormal();
	FCollisionQueryParams Query(FName(TEXT("NpcSetDown")), false, this);
	const auto Flat = [&](const FVector& From, const double Drop, FVector& At)
	{
		// Room for the whole of it, on one level.
		double Low = 1.e9, High = -1.e9;
		for (const FVector2D Foot : {FVector2D(0., 0.), FVector2D(12., 19.), FVector2D(12., -19.), FVector2D(-12., 19.), FVector2D(-12., -19.)})
		{
			FHitResult Hit;
			const FVector Top = From + Facing*Foot.X + Side*Foot.Y;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, Top, Top - Up*Drop, ECC_Visibility, Query) || Hit.bStartPenetrating
				|| FVector::DotProduct(Hit.ImpactNormal, Up) < .97) { return false; }
			const double Z = FVector::DotProduct(Hit.ImpactPoint - FloorAt, Up);
			Low = FMath::Min(Low, Z);
			High = FMath::Max(High, Z);
			if (Foot.IsZero()) { At = Hit.ImpactPoint; }
		}
		return High - Low < 1.5;
	};
	FVector At;
	bool bFound = false;
	// On the counter to one side of where the hands go, or else on the floor by their feet.
	if (ActiveSmartClaim.bHasHandIK)
	{
		for (const double Along : {52., -52., 66., -66.})
		{
			if (Flat(ActiveSmartClaim.HandIKTargetWorldCm + Side*Along + Up*42., 62., At)) { bFound = true; break; }
		}
	}
	for (const double Along : {54., -54.})
	{
		if (!bFound) { bFound = Flat(FloorAt + Side*Along + Facing*6. + Up*60., 80., At); }
	}
	if (!bFound) { return false; }
	// (The stack is long along its own Y and stands on its origin.)
	const FQuat Turned = FQuat(Up, .09) * FRotationMatrix::MakeFromZX(Up, Facing).ToQuat();
	Out = FTransform(Turned, At + Up*.2, Size);
	return true;
}

void ASpaceNpc::RestCargo(FName& Held, const bool bAtPlace, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCargoRest"));
	if (bPrior || !bIsMetaHumanBody) { return; }
	const bool bCrate = IsCrate(Held);
	const bool bPut = bCrate && bAtPlace && ActiveSmartClaim.SlotKindMask != ESpaceSmartSlotKind::StandCratePickupDrop;
	if (!bPut) { bNoCargoRest = false; }
	if (RestingId.IsNone())
	{
		if (!bPut || bNoCargoRest) { return; }
		if (!FindCargoRest(Held, RestingAt)) { bNoCargoRest = true; return; }
		RestingId = Held;
		RestingShare = 0.;
		RestingAlone = 0.;
	}
	UStaticMeshComponent* Set = RestingProp.Get();
	if (!bCrate)
	{
		// They have run off, or gone on to other work: it stays where it was put for as long as anyone is near enough to miss it.
		RestingAlone += Dt;
		if (RestingShare < 1. || RestingAlone > 40. || FSpaceDailyLife::SeenCm(*this) > 6000. || FVector::Dist(FloorAt, RestingAt.GetLocation()) > 3000.)
		{
			RestingId = NAME_None;
			if (Set) { Set->SetVisibility(false); }
		}
		return;
	}
	RestingShare = FMath::Clamp(RestingShare + (bPut ? Dt : -Dt)/SetDownSeconds, 0., 1.);
	if (!bPut && (RestingShare <= 0. || FVector::Dist(FloorAt, RestingAt.GetLocation()) > 260.))
	{
		RestingId = NAME_None;
		if (Set) { Set->SetVisibility(false); }
		return;
	}
	const bool bDown = RestingShare >= 1.;
	if (bDown && !Set)
	{
		FSpaceHeldPropMountSpec Spec;
		UStaticMesh* Mesh = SpaceMetaHuman::FindHeldPropMountSpec(RestingId, Spec) && Spec.MeshPath ? LoadObject<UStaticMesh>(nullptr, Spec.MeshPath) : nullptr;
		if (Mesh)
		{
			Set = NewObject<UStaticMeshComponent>(this);
			Set->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Set->SetCanEverAffectNavigation(false);
			Set->SetUsingAbsoluteLocation(true);
			Set->SetUsingAbsoluteRotation(true);
			Set->SetUsingAbsoluteScale(true);
			Set->SetupAttachment(GetRootComponent());
			Set->SetStaticMesh(Mesh);
			Set->RegisterComponent();
			Set->SetWorldTransform(RestingAt);
			AddInstanceComponent(Set);
			RestingProp = Set;
		}
	}
	if (Set)
	{
		if (bDown && !Set->IsVisible()) { Set->SetWorldTransform(RestingAt); }
		Set->SetVisibility(bDown);
	}
	if (bDown && Set) { Held = NAME_None; }
}

void ASpaceNpc::MoveCargo()
{
	if (RestingId.IsNone() || RestingShare <= 0. || RestingShare >= 1. || !HeldPropMeshComp || !HeldPropMeshComp->IsVisible() || !Body
		|| ActiveHeldPropId != RestingId) { return; }
	// Between the hands and the place for it. The left hand goes with it, by its own grip.
	const FTransform Hand = Body->GetSocketTransform(ActiveHeldPropAttachSocket);
	const FTransform Carried = HeldPropMeshComp->GetRelativeTransform()*Hand;
	const double Share = FMath::SmoothStep(0., 1., RestingShare);
	FTransform At;
	At.SetLocation(FMath::Lerp(Carried.GetLocation(), RestingAt.GetLocation(), Share) + Up*(9.*FMath::Sin(UE_DOUBLE_PI*Share)));
	At.SetRotation(FQuat::Slerp(Carried.GetRotation(), RestingAt.GetRotation(), Share));
	At.SetScale3D(Carried.GetScale3D());
	HeldPropMeshComp->SetRelativeTransform(At.GetRelativeTransform(Hand));
}

void ASpaceNpc::SetBerth(ASpaceShip* Ship)
{
	if (Berth == Ship) { return; }
	// They stand on her deck: placed after she has moved, or they trail her by a frame in flight.
	if (Berth) { RemoveTickPrerequisiteActor(Berth); }
	Berth = Ship;
	if (Ship) { AddTickPrerequisiteActor(Ship); }
}
