#pragma once

#include "CoreMinimal.h"
#include "SpaceBench.h"

struct FSpaceSmartObjectClaim;

namespace SpaceBench
{
	bool Enabled();
	FSample AnimatedPose(const FState& Motion);
	bool Begin(FState& Motion,const FSpaceSmartObjectClaim& Slot,const AActor& Walker,
		const FVector& Up,double HalfHeight,double Scale,double ExitAboveEntry,bool SideTakes);
	/** For somebody who was sitting there from the start: the motion they get up by. */
	bool Settle(FState& Motion,const FSpaceSmartObjectClaim& Slot,const FVector& Up,double Scale);
	FVector FloorAt(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark);
	FVector Facing(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark);
}
