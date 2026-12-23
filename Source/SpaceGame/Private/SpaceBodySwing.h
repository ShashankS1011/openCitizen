#pragma once

#include "CoreMinimal.h"
#include "SpaceBodyHang.h"

class ASpaceNpc;
class USceneComponent;

/** A bag or a tool box on the arm of somebody hangs from the hand and swings (SpaceBodyHang.h). -PriorBagSwing: fixed to the hand. */
namespace SpaceBodySwing
{
	/**
	 * Part: attached to the hand bone. Right: how it lies in that hand when it hangs straight (SpaceDailyProps::InHand). Long: from the grip to its
	 * bottom, cm.
	 */
	void Hangs(const ASpaceNpc& Who, USceneComponent& Part, const FTransform& Right, SpaceBody::FHang& State, double Long, double Dt);
}
