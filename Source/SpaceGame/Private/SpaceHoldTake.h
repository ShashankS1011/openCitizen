#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceNpc;
class ASpaceShip;

/** Opt-in AutoQA takes of how a weapon sits in the hands, and of the seated pilot.
 * Every number is read from the finished pose that is drawn, not from the solver. */
struct FSpaceHoldTake
{
	static constexpr int32 First = 700;
	static constexpr int32 Last = 709;
	static bool IsScenario(int32 Id) { return Id >= First && Id <= Last; }
	static bool FirstPerson(int32 Id) { return Id == 707 || Id == 709; }
	/** A guard with a rifle: on watch, then in a fight with the player. */
	static bool IsGuard(int32 Id) { return Id == 710 || Id == 711; }
	static bool IsCockpit(int32 Id) { return Id == 720 || Id == 721; }

	void Start(int32 Scenario, const FVector& Floor, const FVector& Forward, const FVector& Up);
	void Step(int32 Scenario, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
		double Time, double Dt, double Duration);
	void StepGuard(int32 Scenario, ASpaceNpc& Guard, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
		double Time, double Dt, double Duration);
	bool Finish(int32 Scenario, const FString& ShotDir, FString& Note);

	/** Pilot joints and both displays against the first-person view, in ship metres. */
	static void ReportCockpit(ASpaceShip& Ship, ASpaceCharacter& Pilot, const FString& ShotDir, int32 Id, FString& Note);

private:
	void HoldClock(bool bHold);

	FTransform Base = FTransform::Identity;
	FString Csv;
	int32 Frames = 0;
	int32 HeldFrames = 0;
	int32 StillNumber = 0;
	int32 Action = 0;
	double PeakGripCm = 0.;
	double SumGripCm = 0.;
	double PeakAimDeg = 0.;
	double SumAimDeg = 0.;
	int32 AimFrames = 0;
	int32 OneHanded = 0;  // of a guard at ease, the rifle carried in one hand on purpose: how long, and how near it came to pointing at the player
	double LeastOffDeg = 180., FightFor = 0.;
	int32 GripFrames = 0; // of a guard: both hands meant to be on the weapon
	double HandsFor = 0., SightsFor = 0.; // seconds since the hands, and the sights, last had other work
	bool bSawReload = false;
	double PeakWristTwist = 0., PeakWristBend = 0., HoldWristBend = 0.;   // of the supporting hand while a magazine is changed
	bool bClockHeld = false;
	bool bWasFixed = false;
	bool bWasFixedRate = false;
	float PreviousRate = 0.f;
	double PreviousStep = 0.;
};
