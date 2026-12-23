#pragma once

#include "SpaceSite.h"
#include "SpaceStreetRhythm.h"

class ASpaceShip;
struct FSpacePaint;

/** One of the hands walks over to another for a word, and goes back to what they were doing. One such at a time. */
struct FSpaceCrewTalk
{
	/** Every so often while the watch is quiet: who goes to whom, and the duties that take them there. */
	void Plan(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Standing, TMap<ASpaceNpc*, ASpaceNpc::FDuty>& Given, bool bQuiet);
	/** Each frame: the turns of it. */
	void Step(const ASpaceShip& Ship, double Dt);
	void End(double Rest);
	bool Active() const { return Topic != INDEX_NONE; }
	bool Speaking() const { return Active() && bFacing; }
	const ASpaceNpc* Who(const int32 Side) const { return Pair[Side].Get(); }
	void Draw(const FSpacePaint& Paint, float Width, const FVector& EarCm) const;

private:
	int32 Choose(const ASpaceShip& Ship, const ASpaceNpc& Comes, const ASpaceNpc& Stays) const;
	TWeakObjectPtr<ASpaceNpc> Pair[2];
	SpaceStreet::FTurn Turn;
	FVector SpotM = FVector::ZeroVector;  // where the one who comes will stand
	FVector HereM = FVector::ZeroVector;  // where the other already does
	ASpaceNpc::FDuty Stay;                // what the other was at
	bool bFacing = false;
	int32 Topic = INDEX_NONE;
	uint32 Heard = 0;
	double Next = 0., GiveUp = 0.;
};
