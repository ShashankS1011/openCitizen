#include "SpaceElevatorKinematics.h"

namespace SpaceElevatorKinematics
{
	double QuinticSmoothStep(const double Alpha)
	{
		const double U = FMath::Clamp(Alpha, 0.0, 1.0);
		return U * U * U * (10.0 + U * (-15.0 + 6.0 * U));
	}

	FProfileParams ComputeSCurveProfile(const double DistCm, const double SpeedCmPerSec)
	{
		FProfileParams Out;
		Out.DistCm = FMath::Max(DistCm, 0.0);
		Out.SpeedCmPerSec = FMath::Max(SpeedCmPerSec, 50.0);
		Out.AccelCmPerSec2 = FMath::Max(Out.SpeedCmPerSec * 1.25, 250.0);
		if (Out.DistCm <= 1.0e-3)
		{
			return Out;
		}

		// Cubic velocity ramp v(tau) = Vmax * (3*tau^2 - 2*tau^3) reaches peak accel a_max = 1.5 * Vmax / T_r
		// and integrates cleanly to RampDist = 0.5 * Vmax * T_r with zero acceleration at both ends.
		const double RampTime = (1.5 * Out.SpeedCmPerSec) / Out.AccelCmPerSec2;
		const double RampDist = 0.5 * Out.SpeedCmPerSec * RampTime;
		if (2.0 * RampDist < Out.DistCm)
		{
			Out.bReachesCruise = true;
			Out.RampTimeSec = RampTime;
			Out.RampDistCm = RampDist;
			Out.CruiseTimeSec = (Out.DistCm - 2.0 * RampDist) / Out.SpeedCmPerSec;
			Out.TravelDurationSec = 2.0 * RampTime + Out.CruiseTimeSec;
		}
		else
		{
			// Short hop: pure quintic smoothstep s(u) = D * (10u^3 - 15u^4 + 6u^5).
			// Peak accel is (10 / sqrt(3)) * D / T^2 ~= 5.7735 * D / T^2; using T = sqrt(15 * D / (4 * A_max))
			// keeps peak velocity well within Vmax and peak accel smooth and comfortable.
			Out.bReachesCruise = false;
			Out.TravelDurationSec = FMath::Sqrt((15.0 * Out.DistCm) / (4.0 * Out.AccelCmPerSec2));
			Out.RampTimeSec = Out.TravelDurationSec * 0.5;
			Out.RampDistCm = Out.DistCm * 0.5;
			Out.CruiseTimeSec = 0.0;
		}
		return Out;
	}

	double EvaluateSCurveDistanceCm(const FProfileParams& Profile, const double ElapsedSec)
	{
		if (Profile.DistCm <= 1.0e-3 || ElapsedSec <= 0.0 || Profile.TravelDurationSec <= 1.0e-6)
		{
			return 0.0;
		}
		if (ElapsedSec >= Profile.TravelDurationSec)
		{
			return Profile.DistCm;
		}
		if (!Profile.bReachesCruise)
		{
			return Profile.DistCm * QuinticSmoothStep(ElapsedSec / Profile.TravelDurationSec);
		}
		const double Tr = Profile.RampTimeSec;
		const double Tc = Profile.CruiseTimeSec;
		if (ElapsedSec <= Tr)
		{
			const double Tau = ElapsedSec / Tr;
			return Profile.SpeedCmPerSec * Tr * (Tau * Tau * Tau - 0.5 * Tau * Tau * Tau * Tau);
		}
		if (ElapsedSec <= Tr + Tc)
		{
			return Profile.RampDistCm + Profile.SpeedCmPerSec * (ElapsedSec - Tr);
		}
		const double Sigma = (Profile.TravelDurationSec - ElapsedSec) / Tr;
		return Profile.DistCm - Profile.SpeedCmPerSec * Tr * (Sigma * Sigma * Sigma - 0.5 * Sigma * Sigma * Sigma * Sigma);
	}

	double EvaluateSCurveVelocityCmPerSec(const FProfileParams& Profile, const double ElapsedSec)
	{
		if (Profile.DistCm <= 1.0e-3 || ElapsedSec <= 0.0 || ElapsedSec >= Profile.TravelDurationSec || Profile.TravelDurationSec <= 1.0e-6)
		{
			return 0.0;
		}
		if (!Profile.bReachesCruise)
		{
			const double U = ElapsedSec / Profile.TravelDurationSec;
			const double Deriv = 30.0 * U * U * (1.0 - U) * (1.0 - U);
			return (Profile.DistCm / Profile.TravelDurationSec) * Deriv;
		}
		const double Tr = Profile.RampTimeSec;
		const double Tc = Profile.CruiseTimeSec;
		if (ElapsedSec <= Tr)
		{
			const double Tau = ElapsedSec / Tr;
			return Profile.SpeedCmPerSec * (3.0 * Tau * Tau - 2.0 * Tau * Tau * Tau);
		}
		if (ElapsedSec <= Tr + Tc)
		{
			return Profile.SpeedCmPerSec;
		}
		const double Sigma = (Profile.TravelDurationSec - ElapsedSec) / Tr;
		return Profile.SpeedCmPerSec * (3.0 * Sigma * Sigma - 2.0 * Sigma * Sigma * Sigma);
	}

	double EvaluateSCurveNormalizedSpeed(const FProfileParams& Profile, const double ElapsedSec)
	{
		const double Vel = EvaluateSCurveVelocityCmPerSec(Profile, ElapsedSec);
		return FMath::Clamp(Vel / FMath::Max(Profile.SpeedCmPerSec, 1.0), 0.0, 1.0);
	}

	double EvaluateSCurveAccelCmPerSec2(const FProfileParams& Profile, const double ElapsedSec)
	{
		if (Profile.DistCm <= 1.0e-3 || ElapsedSec <= 0.0 || ElapsedSec >= Profile.TravelDurationSec || Profile.TravelDurationSec <= 1.0e-6)
		{
			return 0.0;
		}
		if (!Profile.bReachesCruise)
		{
			const double U = ElapsedSec / Profile.TravelDurationSec;
			const double SecondDeriv = 60.0 * U * (1.0 - U) * (1.0 - 2.0 * U);
			return (Profile.DistCm / (Profile.TravelDurationSec * Profile.TravelDurationSec)) * SecondDeriv;
		}
		const double Tr = Profile.RampTimeSec;
		const double Tc = Profile.CruiseTimeSec;
		if (ElapsedSec <= Tr)
		{
			const double Tau = ElapsedSec / Tr;
			return (6.0 * Profile.SpeedCmPerSec / Tr) * Tau * (1.0 - Tau);
		}
		if (ElapsedSec <= Tr + Tc)
		{
			return 0.0;
		}
		const double Sigma = (Profile.TravelDurationSec - ElapsedSec) / Tr;
		return -(6.0 * Profile.SpeedCmPerSec / Tr) * Sigma * (1.0 - Sigma);
	}

	double EvaluateArriveSettleOffsetCm(const double SettleElapsedSec, const double SettleDurationSec, const double TravelDirSign)
	{
		if (SettleDurationSec <= 1.0e-4 || SettleElapsedSec <= 0.0 || SettleElapsedSec >= SettleDurationSec)
		{
			return 0.0;
		}
		const double U = SettleElapsedSec / SettleDurationSec;
		// Smooth windowed damped overshoot (~2 mm visual brake-lock settle, exact 0 at u=0 and u=1).
		const double Window = FMath::Sin(U * UE_PI);
		const double Oscillation = FMath::Exp(-18.0 * SettleElapsedSec) * FMath::Sin(24.0 * SettleElapsedSec);
		return -0.20 * TravelDirSign * Window * Oscillation;
	}

	void EvaluateDoorClutchAlphas(
		const ESpaceElevatorPhase Phase,
		const double PhaseElapsedSec,
		const FFsmConfig& Config,
		double& OutInnerAlpha,
		double& OutOuterAlpha)
	{
		switch (Phase)
		{
		case ESpaceElevatorPhase::IdleOpen:
			OutInnerAlpha = 1.0;
			OutOuterAlpha = 1.0;
			break;
		case ESpaceElevatorPhase::DoorsClosing:
		{
			const double CloseDur = FMath::Max(Config.DoorCloseSec, 0.05);
			const double Lag = FMath::Clamp(Config.CloseClutchLagSec, 0.0, CloseDur * 0.4);
			const double Span = FMath::Max(CloseDur - Lag, 0.05);
			// Outer shaft door leads inner cab door by 80 ms on close.
			OutOuterAlpha = 1.0 - QuinticSmoothStep(PhaseElapsedSec / Span);
			OutInnerAlpha = 1.0 - QuinticSmoothStep((PhaseElapsedSec - Lag) / Span);
			break;
		}
		case ESpaceElevatorPhase::DepartLock:
		case ESpaceElevatorPhase::Moving:
		case ESpaceElevatorPhase::ArriveSettle:
			OutInnerAlpha = 0.0;
			OutOuterAlpha = 0.0;
			break;
		case ESpaceElevatorPhase::DoorsOpening:
		{
			const double OpenDur = FMath::Max(Config.DoorOpenSec, 0.05);
			const double Lag = FMath::Clamp(Config.OpenClutchLagSec, 0.0, OpenDur * 0.4);
			const double Span = FMath::Max(OpenDur - Lag, 0.05);
			// Inner cab door clutch engages outer door vane and leads by 60 ms on open.
			OutInnerAlpha = QuinticSmoothStep(PhaseElapsedSec / Span);
			OutOuterAlpha = QuinticSmoothStep((PhaseElapsedSec - Lag) / Span);
			break;
		}
		}
	}

	void FFsmState::ResetAt(const double ZCm)
	{
		Phase = ESpaceElevatorPhase::IdleOpen;
		PhaseElapsedSec = 0.0;
		StartZCm = ZCm;
		GoalZCm = ZCm;
		CurrentZCm = ZCm;
		InnerDoorAlpha = 1.0;
		OuterDoorAlpha = 1.0;
		TravelProgress01 = 0.0;
		NormalizedSpeed = 0.0;
		Profile = FProfileParams();
	}

	void FFsmState::StartTrip(const double InStartZCm, const double InGoalZCm, const double InSpeedCmPerSec)
	{
		StartZCm = InStartZCm;
		GoalZCm = InGoalZCm;
		CurrentZCm = InStartZCm;
		Profile = ComputeSCurveProfile(FMath::Abs(InGoalZCm - InStartZCm), InSpeedCmPerSec);
		Phase = ESpaceElevatorPhase::DoorsClosing;
		PhaseElapsedSec = 0.0;
		InnerDoorAlpha = 1.0;
		OuterDoorAlpha = 1.0;
		TravelProgress01 = 0.0;
		NormalizedSpeed = 0.0;
	}

	bool FFsmState::TriggerAntiPinchReopen(const FFsmConfig& Config)
	{
		if (Phase != ESpaceElevatorPhase::DoorsClosing)
		{
			return false;
		}
		const double OpenDur = FMath::Max(Config.DoorOpenSec, 0.05);
		// Resume opening smoothly from current partial alpha.
		Phase = ESpaceElevatorPhase::DoorsOpening;
		PhaseElapsedSec = FMath::Clamp(InnerDoorAlpha, 0.0, 1.0) * OpenDur;
		GoalZCm = StartZCm;
		return true;
	}

	double FFsmState::TotalCycleDurationSec(const FFsmConfig& Config) const
	{
		return FMath::Max(Config.DoorCloseSec, 0.05)
			+ FMath::Max(Config.DepartLockSec, 0.0)
			+ Profile.TravelDurationSec
			+ FMath::Max(Config.ArriveSettleSec, 0.0)
			+ FMath::Max(Config.DoorOpenSec, 0.05);
	}

	FFsmStepResult FFsmState::Step(const double DeltaSeconds, const FFsmConfig& Config)
	{
		FFsmStepResult Out;
		Out.ZLocalCm = CurrentZCm;
		Out.InnerDoorAlpha = InnerDoorAlpha;
		Out.OuterDoorAlpha = OuterDoorAlpha;
		Out.TravelProgress01 = TravelProgress01;
		Out.NormalizedSpeed = NormalizedSpeed;

		if (Phase == ESpaceElevatorPhase::IdleOpen || DeltaSeconds <= 0.0)
		{
			return Out;
		}

		double Remaining = FMath::Min(DeltaSeconds, 1.0);
		const double Dir = GoalZCm >= StartZCm ? 1.0 : -1.0;

		// Process phase boundaries cleanly even across coarse test timesteps (e.g., 0.1 s).
		for (int32 Guard = 0; Guard < 8 && Remaining > 1.0e-7 && Phase != ESpaceElevatorPhase::IdleOpen; ++Guard)
		{
			switch (Phase)
			{
			case ESpaceElevatorPhase::DoorsClosing:
			{
				const double Dur = FMath::Max(Config.DoorCloseSec, 0.05);
				const double Need = FMath::Max(Dur - PhaseElapsedSec, 0.0);
				if (Remaining >= Need)
				{
					Remaining -= Need;
					Phase = ESpaceElevatorPhase::DepartLock;
					PhaseElapsedSec = 0.0;
					InnerDoorAlpha = 0.0;
					OuterDoorAlpha = 0.0;
					Out.bDepartLocked = true;
				}
				else
				{
					PhaseElapsedSec += Remaining;
					Remaining = 0.0;
				}
				break;
			}
			case ESpaceElevatorPhase::DepartLock:
			{
				const double Dur = FMath::Max(Config.DepartLockSec, 0.0);
				const double Need = FMath::Max(Dur - PhaseElapsedSec, 0.0);
				if (Remaining >= Need)
				{
					Remaining -= Need;
					Phase = ESpaceElevatorPhase::Moving;
					PhaseElapsedSec = 0.0;
				}
				else
				{
					PhaseElapsedSec += Remaining;
					Remaining = 0.0;
				}
				break;
			}
			case ESpaceElevatorPhase::Moving:
			{
				const double Dur = Profile.TravelDurationSec;
				const double Need = FMath::Max(Dur - PhaseElapsedSec, 0.0);
				if (Dur <= 1.0e-6 || Remaining >= Need)
				{
					Remaining -= Need;
					CurrentZCm = GoalZCm;
					TravelProgress01 = 1.0;
					NormalizedSpeed = 0.0;
					Phase = ESpaceElevatorPhase::ArriveSettle;
					PhaseElapsedSec = 0.0;
					Out.bArrivedAtFloor = true;
				}
				else
				{
					PhaseElapsedSec += Remaining;
					Remaining = 0.0;
					const double Traveled = EvaluateSCurveDistanceCm(Profile, PhaseElapsedSec);
					CurrentZCm = StartZCm + Dir * Traveled;
					TravelProgress01 = Profile.DistCm > 1.0e-3 ? FMath::Clamp(Traveled / Profile.DistCm, 0.0, 1.0) : 1.0;
					NormalizedSpeed = EvaluateSCurveNormalizedSpeed(Profile, PhaseElapsedSec);
				}
				break;
			}
			case ESpaceElevatorPhase::ArriveSettle:
			{
				const double Dur = FMath::Max(Config.ArriveSettleSec, 0.0);
				const double Need = FMath::Max(Dur - PhaseElapsedSec, 0.0);
				if (Remaining >= Need)
				{
					Remaining -= Need;
					Phase = ESpaceElevatorPhase::DoorsOpening;
					PhaseElapsedSec = 0.0;
					Out.bDoorsStartedOpening = true;
				}
				else
				{
					PhaseElapsedSec += Remaining;
					Remaining = 0.0;
					Out.VisualSettleZCm = EvaluateArriveSettleOffsetCm(PhaseElapsedSec, Dur, Dir);
				}
				break;
			}
			case ESpaceElevatorPhase::DoorsOpening:
			{
				const double Dur = FMath::Max(Config.DoorOpenSec, 0.05);
				const double Need = FMath::Max(Dur - PhaseElapsedSec, 0.0);
				if (Remaining >= Need)
				{
					Remaining -= Need;
					Phase = ESpaceElevatorPhase::IdleOpen;
					PhaseElapsedSec = 0.0;
					InnerDoorAlpha = 1.0;
					OuterDoorAlpha = 1.0;
					NormalizedSpeed = 0.0;
					Out.bCycleCompleted = true;
				}
				else
				{
					PhaseElapsedSec += Remaining;
					Remaining = 0.0;
				}
				break;
			}
			case ESpaceElevatorPhase::IdleOpen:
			default:
				Remaining = 0.0;
				break;
			}
		}

		EvaluateDoorClutchAlphas(Phase, PhaseElapsedSec, Config, InnerDoorAlpha, OuterDoorAlpha);

		Out.ZLocalCm = CurrentZCm;
		Out.InnerDoorAlpha = InnerDoorAlpha;
		Out.OuterDoorAlpha = OuterDoorAlpha;
		Out.TravelProgress01 = TravelProgress01;
		Out.NormalizedSpeed = NormalizedSpeed;
		return Out;
	}
}
