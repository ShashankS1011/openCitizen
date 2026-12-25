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
 * from where people are a plain figure to where they get a body in full. 814, 815: the same for eight, women and men, on foot, standing,
 * and with something to carry. */
struct FSpaceBodyTake
{
	static bool Is(const int32 Id) { return (Id >= 800 && Id <= 809) || Id == 814 || Id == 815; }
	/** -StandClose: only one person in 803, from two metres, for 48 s: eyes, lids and head. */
	static bool Close();
	static bool Row(); // -StandRow: eight who have nothing to do, side by side
	/** -TwoFaces: two people in 803 from a metre and a half, one of them of the cheerful kind: by themselves for half of the time, then somebody beside the
	 * lens talks with them, then alone again. The sun is on their faces; -FaceShade: behind them. */
	static bool Faces();
	void Begin(int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front);
	void Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt, double Duration);
	bool Finish(FString& Note) const;
	void Talks(double Time, double Dt, double Duration);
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
	double SayAt = 0., Told = 0.;
	int32 Said = 0;
	FVector Aside = FVector::ZeroVector; // (-StandClose: where the one who is filmed has got to)
	FVector Heads[2] = {FVector::ZeroVector, FVector::ZeroVector}; // -TwoFaces: both, as the lens has to hold them
};
