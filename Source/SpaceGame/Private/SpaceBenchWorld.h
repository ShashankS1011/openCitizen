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
	FVector FloorAt(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark);
	FVector Facing(const FSpaceSmartObjectClaim& Slot,const FVector& Up,const FMark& Mark);
}
