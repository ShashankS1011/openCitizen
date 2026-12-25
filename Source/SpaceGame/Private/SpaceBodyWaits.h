#pragma once

#include "CoreMinimal.h"

class UAnimSequence;
struct FSpaceDailyPose;

/** How people stand who have nothing to do: as somebody really stood who waited. Sixteen rings of 19 to 44 s, each of two or three stands that go over into
 * one another by a step or a shift of weight (100STYLE and CMU motion capture, Tools/qa/body/captured), and one stand of 45 s from the engine's MetaHuman plugin that
 * was filmed together with its face, and three listeners for those in company. Those with folded arms or hands in their pockets keep their own stand (SpaceWalks.h). Opt-in for now: -CaptureActs.
 * (-PriorCapturedWaits: not even then. -OnlyWait=<n>: everybody the same one, for films; 16 is the one with the face.) */
namespace SpaceWaits
{
	constexpr int32 Own = 16, Count = 23;
	bool On();
	/** One that nobody near by has just now, and another one than last time. INDEX_NONE if there is none in the game. */
	int32 Choose(uint32 Id, uint32 Seed, const FVector& AtCm, double Now, int32 Last, bool bCompany);
	/** Whether it does for somebody who is with somebody (then the chest may not turn away from them), or by themselves. */
	bool Fits(int32 Wait, bool bCompany);
	/** What they do now is done with the arms and the head alone: then hips, legs and back wait on under it. Not at a table, a wall or a load, on a knee or
	 * leaning, nor where the act has a clip of its own. (-PriorWaitUnder: whatever the hands did, the whole body went back to one and the same loop, and
	 * in a crowd of people with something in their hands nobody was ever seen waiting.) */
	bool Under(const FSpaceDailyPose& Does, bool bTalks = false);
	/** They stand plainly just now: a good moment to go over into something else. */
	bool Plain(int32 Wait, float At);
	/** They are still at it (others near by take another one). */
	void Here(uint32 Id, int32 Wait, const FVector& AtCm, double Now);
	const UAnimSequence* Clip(int32 Wait);
	/** A second at which its person stands plainly and looks ahead: there somebody comes in who has just stopped. */
	float Enter(int32 Wait, uint32 Draw);
	/** Nobody in time with a neighbour who has the same one. */
	float Rate(uint32 Seed);

	/** The face that was filmed with the last of them, laid over what the face does by itself (share 0 to 1). Eyes: where it looked and when it blinked as
	 * well, and not only its brows, cheeks and mouth; that fits no other body, whose head turns elsewhere. Mirrored: left for right. */
	void Face(TArray<TPair<FName, float>>& Curves, double Seconds, float Share, bool bEyes, bool bMirrored);
	bool HasFace();
}
