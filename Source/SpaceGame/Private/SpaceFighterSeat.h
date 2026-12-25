#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceShipErgonomicAnim.h"
#include "SpaceShrike.h"
#include "SpaceWyvernHelm.h"

// How a pilot sits in the rebuilt ships. Their cockpits were drawn round the eye in the ship's report, but the game put the eye 34 cm further
// forward, the hips 12 cm off the backrest and the hands on air, a span inboard of the grips. Metres from the floor under the seat, starboard is +Y.
namespace fighter::seat
{
	/** The hips against the pad; the head then comes just behind the eye. */
	constexpr double BodyForward = .02;

	/** The gaze at rest, degrees: level, the lower edge of the displays lay outside the picture. */
	constexpr double RestPitch = -6.;

	inline bool Fits(const FString& HullPackage)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFighterSeat"));
		return !bPrior && shrike::IsFresh(HullPackage);
	}

	/** Whether the hands are laid on the grips of this hull. */
	inline bool Moulded(const FString& HullPackage)
	{
		return Fits(HullPackage) && HullPackage.Contains(TEXT("/Third/"));
	}

	/** Wrist and palm on the grip: the hand frames of the moulding (SpaceWyvernHelm.h) at STICK, STICK_YAW and LEVER of fighter3_nest.py. */
	inline FTransform Hold(const bool bRight, const FString& HullPackage)
	{
		const wyvern::helm::HandFrame& Fit = wyvern::helm::Grip(bRight);
		const FVector Along(Fit.Along.x, Fit.Along.y, Fit.Along.z), Across(Fit.Across.x, Fit.Across.y, Fit.Across.z), Wrist(Fit.WristCm.x, Fit.WristCm.y, Fit.WristCm.z);
		const FQuat Palm = FRotationMatrix::MakeFromXY(Along, Across).ToQuat();
		// (The older stick and throttle of shrike_cockpit.py stand wider apart.)
		const FVector Older = shrike::LargeGlass(HullPackage) ? FVector::ZeroVector : bRight ? FVector(5.9, 8.5, .1) : FVector(-2.5, -7.8, -1.7);
		if (!bRight)
		{
			return FTransform(Palm, Wrist - FVector(700., -34., 66.3) + FVector(16., -43.5, 55.94) + Older);
		}
		const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(20.));
		return FTransform(Turn * Palm, Turn.RotateVector(Wrist - FVector(704., 34., 69.8)) + FVector(23.1, 44., 57.5) + Older);
	}

	/** Lays both hands on the grips. `Touch`: where a finger wants to be on a display, world cm, with the direction the glass faces. */
	struct FTouch { bool bOn = false; FVector At = FVector::ZeroVector, Out = FVector::ForwardVector; };

	inline void Match(FSpaceShipErgonomicPoseTarget& Pose, const FString& HullPackage, const FTransform& Station, const FTouch (&Touch)[2])
	{
		Pose.bPalmFrames = true;
		Pose.LeftThumbPress = Pose.RightThumbPress = 0.f;      // (fingers curled as fitted, thumbs resting)
		for (int32 Slot = 0; Slot < 2; ++Slot)
		{
			const bool bRight = Slot == 1;
			FSpaceErgonomicEffectorTarget& Hand = bRight ? Pose.RightHandTarget : Pose.LeftHandTarget;
			const FTransform Rest = Hold(bRight, HullPackage) * Station;
			Hand.LocationCm = Rest.GetLocation();
			Hand.Rotation = Rest.Rotator();
			const double Reach = bRight ? Pose.RightMfdReachAlpha : Pose.LeftMfdReachAlpha;
			if (Reach <= 0. || !Touch[Slot].bOn) { continue; }
			// The finger comes from the shoulder and a little square to the glass; the arm goes round the grip, not through it.
			const FVector Shoulder = Station.TransformPosition(FVector(-8., bRight ? 15. : -15., 106.));
			const FVector Point = ((Touch[Slot].At - Shoulder).GetSafeNormal() * .54 - Touch[Slot].Out * .46).GetSafeNormal();
			const FVector Up = Station.GetUnitAxis(EAxis::Z);
			const FQuat Aim = FRotationMatrix::MakeFromXZ(Point, Up).ToQuat();
			const planet::Vec3d Span = wyvern::helm::ContactFromWristCm(bRight);
			const FVector Wrist = Touch[Slot].At - Aim.RotateVector(FVector(Span.x, Span.y, Span.z));
			Hand.LocationCm = FMath::Lerp(Rest.GetLocation(), Wrist, Reach) + (Up * 5.2 + Station.GetUnitAxis(EAxis::Y) * (bRight ? 1.4 : -1.4)) * (4. * Reach * (1. - Reach));
			Hand.Rotation = FQuat::Slerp(Rest.GetRotation(), Aim, Reach).Rotator();
		}
	}
}
