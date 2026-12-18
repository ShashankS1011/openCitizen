#pragma once

#include "CoreMinimal.h"
#include "SpaceGuestStay.h"
#include "SpaceItems.h"

// The guest receipt and the stored property are intentionally separate.
// There can be one active room, and one unclaimed bag in each branch.
namespace SpaceGuestStorage
{
	using FLockers = TMap<int32,FSpaceInventory>;
	void Write(const FSpaceGuestStay& Stay, const FLockers& Bags, const TSharedRef<FJsonObject>& Root);
	void Read(FSpaceGuestStay& Stay, FLockers& Bags, const TSharedPtr<FJsonObject>& Root);
}

