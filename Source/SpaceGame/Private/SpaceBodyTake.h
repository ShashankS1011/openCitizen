#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceNpc;
class ASpaceSite;

/** Opt-in AutoQA takes of how people carry their own weight, from the side and near enough for feet. 800: walking, stopping, turning, setting off.
 * 801: running with a rifle, and out of breath after it (the second of them posed only every few frames, as people further off are).
 * 802: two on the same line towards each other, and somebody standing in the way. 803: standing about with nothing to do. 805: by a route, round a corner, to a stop, and right about. 804: three steps up, a ramp down and back again, by the way people
 * are sent on their errands: one turns straight round at the ends, the other goes round a square corner. 806, 807: six at a time cross a square, each in a
 * manner of their own. 808: three in the street, by the way passers-by are sent: setting off, round a corner, to a stop. 809: two come nearer,
 * from where people are a plain figure to where they get a body in full. */
struct FSpaceBodyTake
{
	static bool Is(const int32 Id) { return Id >= 800 && Id <= 809; }
	void Begin(int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front);
	void Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt, double Duration);
	bool Finish(FString& Note) const;
	void End();

private:
	struct FPlayer
	{
		TWeakObjectPtr<ASpaceNpc> Who;
		bool bPlaced = false;
		double Along = 0., Way = 1., Rest = 0., Against = 0.;
		int32 Next = 0;
	};
	TArray<FPlayer> Company;
	TWeakObjectPtr<AActor> Set;
	FTransform Base = FTransform::Identity; // X towards the camera, they go along Y
	int32 Stage = 0, Rows = 0, Stops = 0;
};
