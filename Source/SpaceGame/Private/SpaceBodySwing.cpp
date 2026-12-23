#include "SpaceBodySwing.h"

#include "Components/SkeletalMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceSite.h"

void SpaceBodySwing::Hangs(const ASpaceNpc& Who, USceneComponent& Part, const FTransform& Right, SpaceBody::FHang& State, const double Long, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorBagSwing"));
	const USceneComponent* Body = Part.GetAttachParent();
	if (bPrior || !Body || Long < 8.) { return; }
	const auto Of = [](const FVector& V) { return SpaceBody::FV{V.X, V.Y, V.Z}; };
	const FTransform Hand = Body->GetSocketTransform(Part.GetAttachSocketName());
	const FVector Up = Who.GetActorUpVector(), Grip = Right.TransformPositionNoScale(FVector(0., 0., Long)), At = Hand.TransformPositionNoScale(Grip);
	// (On a deck under way the hand is as fast as the ship: there only what the arm does counts.)
	const FVector From = Who.ShipAboard() || Who.OnFlightDeck() ? Who.GetActorLocation() : FVector::ZeroVector;
	const FVector Out = FVector::VectorPlaneProject(At-Who.GetActorLocation(), Up).GetSafeNormal(UE_SMALL_NUMBER, Who.GetActorForwardVector());
	const bool bBoth = FVector::DistSquared(Body->GetSocketLocation(TEXT("hand_l")), Body->GetSocketLocation(TEXT("hand_r"))) < 28.*28.; // (before them, from one hand to the other)
	const double High = FVector::DotProduct(At-Who.FloorPoint(), Up);
	State.Go(Of(At-From), Of(Up), Of(Out), Long, (bBoth ? .15 : 1.)*FMath::SmoothStep(Long+3., Long+16., High), Dt);
	const FQuat Is = Hand.GetRotation()*Right.GetRotation();
	const FQuat Now = Hand.GetRotation().Inverse()*FQuat::FindBetweenNormals(Is.GetAxisZ(), -FVector(State.Way.X, State.Way.Y, State.Way.Z))*Is;
	Part.SetRelativeLocationAndRotation(Grip-Now.RotateVector(FVector(0., 0., Long)), Now);
}
