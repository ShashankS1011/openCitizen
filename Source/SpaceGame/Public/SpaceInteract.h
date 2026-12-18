#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "SpaceInteract.generated.h"

class ASpaceCharacter;

UINTERFACE()
class USpaceInteractable : public UInterface
{
	GENERATED_BODY()
};

/**
 * Something the player can use by looking at it from arm's reach and pressing F.
 *
 * Any actor that implements this is found by the player's own search (see
 * ASpaceCharacter::FindFocus): no registration, no trigger volumes. While it is in focus the
 * screen shows "F" and the words InteractPrompt returns; pressing F calls Interact.
 */
class SPACEGAME_API ISpaceInteractable
{
	GENERATED_BODY()

public:
	/** What using this would do, for the prompt: "Pick up crate". Empty when it cannot be used right now. */
	virtual FString InteractPrompt(const ASpaceCharacter& By) const = 0;

	virtual void Interact(ASpaceCharacter& By) = 0;
};
