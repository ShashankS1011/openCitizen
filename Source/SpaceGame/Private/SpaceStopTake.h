#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceSite;

/** Opt-in AutoQA takes of the player letting go of the keys, with the distance and the time to standing in the log ("[stop]"). 810: out of a walk, a jog and
 * a sprint. 811: out of a sprint or a jog, and a tenth of a second later they want something else. 812: a sprint towards an edge, and towards a wall.
 * 813: a sprint in first person, and what the view does. 816: the same with a walk, looking down at their own legs.
 * 817: with a rifle in first person: aimed at the stop, fired, a fresh magazine. "[gun]": how far the hand is off the grip and the barrel off the look, frame by frame. */
struct FSpaceStopTake
{
	static bool Is(const int32 Id) { return (Id >= 810 && Id <= 813) || Id == 816 || Id == 817; }
	static bool FirstPerson(const int32 Id) { return Id == 813 || Id == 816 || Id == 817; }
	void Begin(int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front);
	/** Where they start, and facing which way. */
	FVector Start() const { return Base.TransformPosition(FVector(0., -650., Stage == 812 ? High : 0.)); }
	FVector Way() const { return Base.GetUnitAxis(EAxis::Y); }
	void Step(ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt);
	bool Finish(FString& Note) const;
	void End();

private:
	void Weigh(ASpaceCharacter& Walker);
	static constexpr double High = 130.;
	TWeakObjectPtr<AActor> Set;
	FTransform Base = FTransform::Identity; // X towards the camera, they go along Y
	int32 Stage = 0, Leg = 0, Phase = 0, Done = 0;
	double Clock = 0., Turned = 0., From = 0., Speed = 0., Asked = 0., Low = 0., Top = 0., Eye = 0., Bowed = 0.;
	bool bRuled = false;
	FVector Grip = FVector::ZeroVector; // where the rifle sits in the hand while it hangs
	double Off = 0., Aimed = 0., Barrel = 0.; int32 OffFrames = 0;
	FString Row;
	FString Said;
};
