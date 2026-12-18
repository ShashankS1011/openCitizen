#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "SpaceHUD.generated.h"

/**
 * What is drawn over the view on foot: a dot where shots go, the prompt for whatever can be
 * used ("F  Pick up crate"), and the three things that can be held with the current one lit.
 */
UCLASS()
class SPACEGAME_API ASpaceHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	/** The pilot's instruments: the head-up display and the map (see SpaceInstruments). */
	void DrawShip(const class ASpaceShip& Ship);
	/** Whatever belongs to the pawn being played: on foot, the bike, or the ship. */
	void DrawPawn();
};
