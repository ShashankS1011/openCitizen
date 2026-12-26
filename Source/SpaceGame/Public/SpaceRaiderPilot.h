#pragma once

#include "CoreMinimal.h"

class UPoseableMeshComponent;
class UStaticMeshComponent;
enum class ESpaceFaction : uint8;
struct FSpaceShipClass;

// Whoever flies somebody else's ship: the distant figure of a pilot of that side, posed once in the seat, who looks at what
// they are after. No animation runs, so a sky full of fighters costs a few skinned figures near the eye and nothing else.
struct FSpaceRaiderPilot
{
	/** -PriorRaiderPilot: empty seats behind dark glass. */
	static bool Wanted();
	void Seat(UStaticMeshComponent& Hull, const FSpaceShipClass& Kind, ESpaceFaction Side, int32 Seed);
	void Look(const AActor* At, double Dt);
	void Clear();

private:
	TWeakObjectPtr<UPoseableMeshComponent> Figure;
	FTransform Head;
	FVector2D Turn = FVector2D::ZeroVector;
	double Clock = 0.;
};
