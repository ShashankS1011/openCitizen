#pragma once

#include "CoreMinimal.h"

class FSceneViewExtensionBase;
class UWorld;

/** One photograph of the player's view, taken before HUD composition.
 *  The renderer ignores offscreen scene captures and any other viewport. */
struct FSpaceFlightPrint
{
	struct FResult
	{
		TArray64<uint8> Jpeg;
		FIntPoint Size = FIntPoint::ZeroValue;
		TAtomic<bool> Complete{false};
	};
	TSharedPtr<FResult, ESPMode::ThreadSafe> Result;
	TSharedPtr<FSceneViewExtensionBase, ESPMode::ThreadSafe> Camera;
	bool Start(UWorld& World);
};
