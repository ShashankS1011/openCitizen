#pragma once

#include "CoreMinimal.h"

class ASpaceNpc;
class UMaterialInstanceDynamic;
class USkeletalMesh;

/** Nobody may see how a painted figure of the crowd is exchanged for the body in full, or the other way round. The full body stands there whole from
 * the first frame; the painted figure stays on it for a moment, in the same pose, and dissolves. Only with -SoftChangeOver; without it from one frame to the next. */
namespace SpaceChangeOver
{
	struct FKept { TWeakObjectPtr<USkeletalMesh> Shape; TStrongObjectPtr<UMaterialInstanceDynamic> Paint; };
	/** Before the painted figure goes: what it looked like. */
	FKept Keep(const ASpaceNpc& Who);
	/** After the full body has been put together. */
	void Dissolve(ASpaceNpc& Who, const FKept& Kept);
	/** Each frame somebody in the picture is due to become a painted figure: true once it lies whole over the full body, which may then go. */
	bool Covered(ASpaceNpc& Who, const FString& Region);
	/** The painted figure has taken over, or nobody is looking. */
	void Drop(const ASpaceNpc& Who);
}
