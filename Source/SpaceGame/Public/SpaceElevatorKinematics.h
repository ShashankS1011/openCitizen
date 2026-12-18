#pragma once

#include "CoreMinimal.h"

/**
 * Shared Track A1 / Track E1+E2 physicalized elevator kinematics kernel.
 *
 * Implements a strictly monotonic, C^2 jerk-limited cubic-velocity S-curve travel profile
 * paired with a 6-phase interlocked door & cabin state machine (80 ms outer-door clutch lead
 * on close, 60 ms inner-door clutch lead on open, and a subtle damped visual brake-settle).
 *
 * Pure double-precision math with zero UObject coupling, shared identically by ASpaceSite
 * (city & outpost shafts) and ASpaceShip (multi-deck V7 ship lifts).
 */
enum class ESpaceElevatorPhase : uint8
{
	IdleOpen = 0,
	DoorsClosing,
	DepartLock,
	Moving,
	ArriveSettle,
	DoorsOpening,
};

namespace SpaceElevatorKinematics
{
	/** Closed-form C^2 jerk-limited S-curve motion profile parameters. */
	struct SPACEGAME_API FProfileParams
	{
		double DistCm = 0.0;
		double SpeedCmPerSec = 320.0;
		double AccelCmPerSec2 = 400.0;
		double RampTimeSec = 0.0;
		double RampDistCm = 0.0;
		double CruiseTimeSec = 0.0;
		double TravelDurationSec = 0.0;
		bool bReachesCruise = false;
	};

	/** Tunable timings for the 6-phase interlocked elevator state machine. */
	struct SPACEGAME_API FFsmConfig
	{
		double DoorCloseSec = 0.65;
		double DepartLockSec = 0.12;
		double ArriveSettleSec = 0.14;
		double DoorOpenSec = 0.70;
		double CloseClutchLagSec = 0.08;
		double OpenClutchLagSec = 0.06;
	};

	/** Single-frame outputs produced by FFsmState::Step(). */
	struct SPACEGAME_API FFsmStepResult
	{
		bool bDepartLocked = false;
		bool bArrivedAtFloor = false;
		bool bDoorsStartedOpening = false;
		bool bCycleCompleted = false;
		double ZLocalCm = 0.0;
		double VisualSettleZCm = 0.0;
		double NormalizedSpeed = 0.0;
		double InnerDoorAlpha = 1.0;
		double OuterDoorAlpha = 1.0;
		double TravelProgress01 = 0.0;
	};

	/** Quintic C^2 smoothstep u -> 10u^3 - 15u^4 + 6u^5 clamped to [0, 1]. */
	SPACEGAME_API double QuinticSmoothStep(double Alpha);

	/** Computes exact closed-form C^2 jerk-limited S-curve profile parameters for DistCm at nominal SpeedCmPerSec. */
	SPACEGAME_API FProfileParams ComputeSCurveProfile(double DistCm, double SpeedCmPerSec);

	/** Strictly monotonic distance traveled [0, Profile.DistCm] at ElapsedSec with zero start/end velocity & acceleration. */
	SPACEGAME_API double EvaluateSCurveDistanceCm(const FProfileParams& Profile, double ElapsedSec);

	/** Instantaneous speed in cm/s (0 at t=0 and t=TravelDurationSec). */
	SPACEGAME_API double EvaluateSCurveVelocityCmPerSec(const FProfileParams& Profile, double ElapsedSec);

	/** Normalized speed in [0, 1] relative to nominal cruise speed (ideal for traction motor audio pitch). */
	SPACEGAME_API double EvaluateSCurveNormalizedSpeed(const FProfileParams& Profile, double ElapsedSec);

	/** Instantaneous acceleration in cm/s^2 (0 at t=0 and t=TravelDurationSec; C^2 smooth!). */
	SPACEGAME_API double EvaluateSCurveAccelCmPerSec2(const FProfileParams& Profile, double ElapsedSec);

	/** Visual-only damped-cosine brake settle offset in cm (<= 0.22 cm peak, 0 at start & end of settle). */
	SPACEGAME_API double EvaluateArriveSettleOffsetCm(double SettleElapsedSec, double SettleDurationSec, double TravelDirSign);

	/** Evaluates synchronized inner cab and outer shaft door open alphas [0=closed, 1=open] with mechanical clutch offset. */
	SPACEGAME_API void EvaluateDoorClutchAlphas(
		ESpaceElevatorPhase Phase,
		double PhaseElapsedSec,
		const FFsmConfig& Config,
		double& OutInnerAlpha,
		double& OutOuterAlpha);

	/** Complete stateful 6-phase elevator kinematics controller. */
	struct SPACEGAME_API FFsmState
	{
		ESpaceElevatorPhase Phase = ESpaceElevatorPhase::IdleOpen;
		double PhaseElapsedSec = 0.0;
		double StartZCm = 0.0;
		double GoalZCm = 0.0;
		double CurrentZCm = 0.0;
		double InnerDoorAlpha = 1.0;
		double OuterDoorAlpha = 1.0;
		double TravelProgress01 = 0.0;
		double NormalizedSpeed = 0.0;
		FProfileParams Profile;

		/** Resets the controller docked and open at ZCm. */
		void ResetAt(double ZCm);

		/** Begins a full 6-phase trip from InStartZCm to InGoalZCm at InSpeedCmPerSec. */
		void StartTrip(double InStartZCm, double InGoalZCm, double InSpeedCmPerSec);

		/** Re-opens doors smoothly if a rider crosses the doorway while DoorsClosing (anti-pinch safety). */
		bool TriggerAntiPinchReopen(const FFsmConfig& Config = FFsmConfig());

		/** True whenever the shaft is actively executing any non-idle phase. */
		bool IsActive() const { return Phase != ESpaceElevatorPhase::IdleOpen; }

		/** True only during vertical cab motion. */
		bool IsMovingVertically() const { return Phase == ESpaceElevatorPhase::Moving; }

		/** Total deterministic cycle duration including door close, lock, C^2 travel, settle, and door open. */
		double TotalCycleDurationSec(const FFsmConfig& Config = FFsmConfig()) const;

		/** Advances the 6-phase state machine by DeltaSeconds. */
		FFsmStepResult Step(double DeltaSeconds, const FFsmConfig& Config = FFsmConfig());
	};
}
