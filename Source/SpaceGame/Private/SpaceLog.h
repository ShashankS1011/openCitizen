#pragma once

#include "CoreMinimal.h"

class ASpaceGameMode;
struct FSpaceMenuPage;

/**
 * What used to be a banner across the view. Everything the game has to report is kept here and read in the pad (I, Log).
 * Only two things reach the view: the answer to a key just pressed, small and beside the hand, and what the ship says aloud.
 */
namespace SpaceLog
{
	/** Files a line. If it answers what the player has just done it is also shown for a moment (see Answer). */
	void Note(const ASpaceGameMode& Game, const FString& Words);
	/** Files a line that cannot wait: the ship says it over her speakers, if the player is aboard to hear it. */
	void Alarm(ASpaceGameMode& Game, const FString& Words);

	/** The last answer, and how much of it is still to be seen (1 to 0). Told: the same for one given while a menu was open. */
	FString Answer(double& OutFresh);
	FString Told();
	/** Records that the player has just done something that may be answered. */
	void Acted(const UWorld& World);

	/** Old capitals into a sentence: "RAIDER DESTROYED: SALVAGE +180 cr" to "Raider destroyed: salvage +180 cr". Names keep theirs. */
	FString Sentence(const FString& Words, const ASpaceGameMode* Game = nullptr);
	void Page(FSpaceMenuPage& Page, const ASpaceGameMode& Game);
	int32 Num();
}
