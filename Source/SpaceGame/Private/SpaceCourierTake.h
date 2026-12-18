#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;

/** A single journey using the same prompts, directions and walking
 * controls as the player. No repositioning after the initial spawn. */
struct FSpaceCourierTake
{
	void Start(ASpaceNpc* From);
	void Visit(ASpaceGameMode& Realm, ASpaceCharacter& Walker, const FString& Folder, double Dt);
	bool Finished() const { return Step == EStep::Paid || Step == EStep::Failed; }
	bool Report(FString& Note) const;

private:
	enum class EStep : uint8 { Sender, Ask, Accept, Leave, Walk, Deliver, Paid, Failed };
	EStep Step = EStep::Sender;
	TWeakObjectPtr<ASpaceNpc> Contact;
	FVector LastFeet = FVector::ZeroVector;
	FVector Checkpoint = FVector::ZeroVector;
	FVector LastTurn = FVector::ZeroVector;
	FString Error;
	double Age = 0.;
	double Stationary = 0.;
	double DistanceCm = 0.;
	double LargestStepCm = 0.;
	double MissingGuide = 0.;
	int32 Turns = 0;
	int32 Credits = 0;
	bool bOnPath = false;
	bool bSavedTurn = false;
};
