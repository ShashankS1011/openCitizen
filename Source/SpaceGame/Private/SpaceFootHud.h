#pragma once

#include "CoreMinimal.h"

class APlayerController;
class ASpaceBike;
class ASpaceCharacter;
class ASpaceGameMode;
struct FSpacePaint;

/**
 * What is seen over the view on foot. Nothing is boxed and nothing stays: each part comes up when it has something to say,
 * and goes. An untouched walk down a street shows the street. (-PriorFootHud: as it was, boxes and banner.)
 */
namespace SpaceFootHud
{
	bool Prior();
	void Draw(const FSpacePaint& Paint, float W, const APlayerController& Player, const ASpaceCharacter& Walker, const ASpaceGameMode& Game);
	void DrawBike(const FSpacePaint& Paint, float W, const ASpaceBike& Bike);
	/** Money and the hold, top right, for a few seconds after either has changed. */
	void DrawPurse(const FSpacePaint& Paint, float W, const ASpaceGameMode& Game);

	/** An errand's next step, top left: comes up when it changes or when the player stands and thinks. Picture draws its emblem round a middle. */
	void Errand(const FSpacePaint& Paint, const ASpaceCharacter& Walker, const FString& Title, const FString& Step, bool bLit, bool bStays,
		TFunctionRef<void(float X, float Y)> Picture, float* OutAlpha = nullptr);
	inline constexpr float ErrandX = 64.f, ErrandY = 58.f;

	/** Where to go: a mark on the place, how far; its name when it is near the middle of the view. */
	void Waypoint(const FSpacePaint& Paint, float W, float X, float Y, const FString& Name, const FString& Far, const FString& Way, bool bTurn);

	/** Told by the shot and by the wound, for the marks round the sight. */
	void Struck(bool bFatal);
	void Hurt(const FVector& FromCm);
	/** The player has come round after being shot down: the view opens from black. */
	void Woke();
}
