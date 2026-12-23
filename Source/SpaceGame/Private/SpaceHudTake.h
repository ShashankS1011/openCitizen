#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;

/**
 * AutoQA takes of the view on foot: the same fifteen seconds in four places (a street, a dark cabin, the ship's hold, a sunlit field).
 * Nothing to say; something to use; someone speaking; a gun drawn, aimed, fired and emptied; shot from one side; paid.
 */
struct FSpaceHudTake
{
	static constexpr int32 Street = 785, Cabin = 786, Hold = 787, Field = 788;
	static bool Is(int32 Id) { return Id >= Street && Id <= Field; }

	void Start() { *this = FSpaceHudTake(); }
	void Step(int32 Id, ASpaceGameMode& Game, ASpaceCharacter& Walker, ASpaceNpc* Person, const FString& ShotDir, double Time, double Dt);
	bool Finish(int32 Id, FString& Note);

private:
	int32 Still = 0, Deed = 0;
	int32 Least = 99;
	double Pitch = 0.;
	bool bPrompt = false, bSighted = false, bGentle = false; // gentle: aboard, where a whole magazine does harm
};
