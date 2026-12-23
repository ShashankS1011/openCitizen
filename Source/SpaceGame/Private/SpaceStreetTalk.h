#pragma once

#include "CoreMinimal.h"
#include "SpaceStreetRhythm.h"

class ASpaceNpc;
class ASpaceCharacter;
class FSpaceFactions;

/** Who is speaking and what they say, in one line low on the screen. */
void SpaceStreetCaption(const struct FSpacePaint& Paint, float Width, const FString& Who, const FString& Words, double Opacity, float Top = 826.f);

// At most one foreground exchange is mixed near the player. Neither
// participant nor the room they belong to is kept alive by a conversation.
struct FSpaceStreetTalk
{
	TWeakObjectPtr<ASpaceNpc> Pair[2];
	TWeakObjectPtr<ASpaceNpc> Recent[2];
	SpaceStreet::FTurn Turn;
	int32 Topic = INDEX_NONE;
	int32 RecentTopic = INDEX_NONE;
	double FindIn = 1.5;
	double CheckIn = 0.;
	double Recall = 0.;
	double QuietTime = 0.;
	double Distance = 0.;
	uint32 Serial = 0;
	uint32 HeardMask = 0;
	bool bClear = true;

	bool Active() const { return Topic != INDEX_NONE; }
	void End(bool bRemember);
	bool Find(ASpaceCharacter& Guest, const FSpaceFactions& Politics, int32 Day);
	void Step(ASpaceCharacter& Guest, const FSpaceFactions& Politics, int32 Day, float Dt);
};
