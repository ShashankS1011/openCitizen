#pragma once

#include "CoreMinimal.h"

class AActor;
class ASpaceNpc;
class UStaticMesh;
class UStaticMeshComponent;
class UWorld;

/**
 * Things that lie and fly about in a fight: a thrown charge with its light going faster and faster, and a weapon somebody has let go of.
 * Both belong to nobody once they are out of the hand. The battle steps them.
 */
namespace SpaceFightCharge
{
	constexpr double Fuse = 3.1, ReachCm = 520.;

	/** One goes into a hand. The number is how it is known until it goes off; 0 if there is no making one. */
	int32 Take(ASpaceNpc& By);
	/** Out of the hand, so as to come down at a place. */
	void Throw(int32 Id, const FVector& ToCm, const FVector& Up, double GravityCm, double Loft);
	/** Never thrown after all. */
	void PutAway(int32 Id);

	/** Whether a throw from one place to another would get there, and how high it has to go for that. */
	bool CanReach(UWorld& World, const FVector& FromCm, const FVector& ToCm, const FVector& Up, double GravityCm, double& Loft);

	struct FNear { int32 Id = 0; FVector AtCm = FVector::ZeroVector; double Left = 0., Since = 0.; };
	/** The nearest that is out of its hand and has not gone off, from which this place is not already sheltered. */
	bool Nearest(UWorld& World, const FVector& HeadCm, double WithinCm, FNear& Out);

	/** A weapon let go of. It drops with what way it had, and lies where it comes down until somebody picks it up or it is forgotten. */
	AActor* Drop(UWorld& World, const UStaticMeshComponent& Held, const FVector& VelocityCm, const FVector& Up, double GravityCm);

	void Step(UWorld& World, double Dt);
	/** For a test: how many have gone off. */
	int32 GoneOff();
	/** Whatever was dropped and lies about is taken away: between two scenes of a film. */
	void Sweep();
}
