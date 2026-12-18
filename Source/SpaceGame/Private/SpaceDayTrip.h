#pragma once

#include <algorithm>
#include <cmath>

// One return trip with a neighbour. World-space route finding and the
// moving chair stay with their owners. This part deals with permission,
// interruptions and the difference between landing and returning home.
namespace SpaceDayTrip
{
bool UsePassengerPose();

// The cushion anchor is the top of the rotating seat pan. The capsule
// sits 14 cm ahead of it for bolster clearance. Seat the pelvis slightly
// behind the capsule with the same sit-bone height as the social chairs.
constexpr double PelvisForwardCm = 12.5;
constexpr double PelvisAboveCm = 8.5;
constexpr double ReaderPitchDeg = 4.;

// Rest a wrist on the near thigh. The arm pad is behind the elbow in
// this station. A reach back to that pad intersects the upright handle.
// Ship-local coordinates, unmirrored lateral distance, centimetres.
struct FReaderArm
{
	double Forward, Side, Up;
	double ArchForward, ArchSide, ArchUp;
	double PoleForward, PoleSide;
};

inline FReaderArm ReaderArm(double Open, double Reach)
{
	const double Lift = 4.*Reach*(1.-Reach);
	return {29.9+.6*Open,17.8-1.8*Open,69.1-2.1*Open,
		-3.*Lift,7.*Lift,5.*Lift,.16-.52*Reach,.61-.13*Reach};
}

// Use the quiet opening of the bench idle under the active gaze layer.
// The middle of the take contains a 58 degree look behind the passenger.
inline double ReadingTime(double Clock)
{
	return 1.74 - 1.24*std::cos(.61*Clock);
}

// Raise the elbow first. Two waves decelerate before the wrist settles.
// Yaw and wrist deviations are radians. The last third of a second
// returns control to the current standing clip.
struct FWave
{
	double Blend, Extension, Arc, Wrist, Dip;
	static double Ease(double Value)
	{
		const double X = std::clamp(Value,0.,1.);
		return X*X*(3.-2.*X);
	}
	static FWave At(double Remaining)
	{
		const double T = 2.15-Remaining;
		const double Lift = Ease(T/.46)*Ease(Remaining/.57);
		const double Hand = Ease((T-.09)/.49)*Ease((Remaining-.08)/.45);
		const double Phase = std::clamp((T-.35)/1.35,0.,1.);
		const double Swing = 12.56637061436*(Phase*1.145-.145*Phase*Phase);
		const double Aperture = Ease((T-.29)/.32)*Ease((Remaining-.455)/.38);
		const double Offset = Aperture*std::sin(Swing);
		return {Lift,Hand,Offset,.105 + .325*Aperture*std::sin(Swing-.48),.7*std::abs(Offset)};
	}
};

enum class ELeg : unsigned char
{
	ToPad, Waiting, Boarding, Sitting, InSeat, Rising, Alighting, Home
};

enum class EBeat : unsigned char
{
	None, Hello, ComeIn, ClearPath, TurnBack, Ready, Airborne, HighUp, Stars,
	OtherPort, Return, Goodbye, GiveWay
};

struct FWindow
{
	// Distance to this step in cm. Last is true only at the end of the
	// current leg, not every intermediate turn.
	double Distance = 1.e6;
	double AltitudeM = 0.;
	bool Last = false;
	bool HomePad = false;
	bool Landed = true;
	bool Ramp = false;
	bool PilotInside = false;
	bool Blocked = false;
	bool Seated = false;
	bool Standing = false;
	bool Speaking = false;
	bool InAisle = false;
};

struct FTrip
{
	ELeg Leg = ELeg::ToPad;
	double Seconds = 0.;
	double LastWord = 100.;
	double Wait = 0.;
	double Speed = 0.;
	double HighestM = 0.;
	double SecondsAloft = 0.;
	double GroundSeconds = 0.;
	double WaveTime = 0.;
	bool TookOff = false;
	bool Agreed = false;
	bool Leave = false;
	bool Asked = false;
	bool SaidLift = false;
	bool SaidHigh = false;
	bool SaidStars = false;
	bool SaidPort = false;
	bool SaidThanks = false;
	bool Yielding = false;

	void Enter(ELeg Next)
	{
		Leg = Next;
		Seconds = Wait = Speed = WaveTime = 0.;
		Yielding = false;
	}

	bool OnDeck() const { return Leg >= ELeg::Boarding && Leg <= ELeg::Alighting; }
	bool CanRecall() const { return Leg < ELeg::Rising; }
	bool RoundTrip() const { return TookOff && SecondsAloft >= 5.; }

	// No chair transition here. Initiating either animation can fail if
	// another user is moving through the aisle, and must be retried.
	EBeat Tick(const FWindow& V, double Dt)
	{
		const double T = std::clamp(Dt,0.,.25);
		Seconds += T;
		LastWord += T;
		WaveTime = std::max(0., WaveTime-T);
		const bool End = V.Last && V.Distance < 4.;
		const bool Talk = !V.Speaking && LastWord >= 4.;
		auto Word = [this](EBeat Beat)
		{
			LastWord = 0.;
			return Beat;
		};
		if (Leg == ELeg::InSeat)
		{
			if (V.Landed) { GroundSeconds += T; }
			else
			{
				SecondsAloft += T;
				GroundSeconds = 0.;
				TookOff |= SecondsAloft > .9;
				HighestM = std::max(HighestM, V.AltitudeM);
			}
			if (V.Seated && V.Landed && V.HomePad && V.Ramp && (Leave || (TookOff && GroundSeconds >= 1.8)))
			{
				if (!SaidThanks && RoundTrip() && !V.Speaking)
				{
					SaidThanks = true;
					return Word(EBeat::Return);
				}
				if (!V.Speaking) { return EBeat::Goodbye; }
			}
			if (!Talk) { return EBeat::None; }
			if (!V.Landed && TookOff)
			{
				if (!SaidStars && V.AltitudeM >= 45000.)
				{
					SaidLift = SaidHigh = SaidStars = true;
					return Word(EBeat::Stars);
				}
				if (!SaidHigh && V.AltitudeM >= 2200.)
				{
					SaidLift = SaidHigh = true;
					return Word(EBeat::HighUp);
				}
				if (!SaidLift && SecondsAloft >= 3.)
				{
					SaidLift = true;
					return Word(EBeat::Airborne);
				}
			}
			if (!SaidPort && TookOff && V.Landed && !V.HomePad && GroundSeconds >= 2. && V.Ramp)
			{
				SaidPort = true;
				return Word(EBeat::OtherPort);
			}
			return EBeat::None;
		}
		if (Leg == ELeg::Sitting)
		{
			if (!V.Seated) { return EBeat::None; }
			Enter(ELeg::InSeat);
			return Leave ? EBeat::None : Word(EBeat::Ready);
		}
		if (Leg == ELeg::Rising)
		{
			if (V.Standing) { Enter(ELeg::Alighting); }
			return EBeat::None;
		}
		if (Leg == ELeg::ToPad && End)
		{
			Enter(ELeg::Waiting);
			WaveTime = 2.15;
			return Word(EBeat::Hello);
		}
		if (Leg == ELeg::Waiting)
		{
			if (Leave || Seconds > 115.) { return EBeat::TurnBack; }
			if (Seconds > 2.2 && (Agreed || V.PilotInside) && V.Ramp && !V.Speaking)
			{
				Enter(ELeg::Boarding);
				return EBeat::ComeIn;
			}
			if (!Asked && Seconds > 15. && Talk)
			{
				Asked = true;
				return Word(EBeat::ClearPath);
			}
			return EBeat::None;
		}
		if (Leg == ELeg::ToPad && (Leave || Seconds > 145.)) { return EBeat::TurnBack; }
		if (Leg == ELeg::Boarding && Leave) { return EBeat::TurnBack; }
		if (V.Blocked)
		{
			Wait += T;
			Speed = 0.;
			if (Wait > 1.8 && !Yielding && Talk)
			{
				Yielding = true;
				return Word(EBeat::GiveWay);
			}
			if (Wait > 22. && (Leg == ELeg::ToPad || Leg == ELeg::Boarding)) { return EBeat::TurnBack; }
			return EBeat::None;
		}
		Wait = 0.;
		Yielding = false;
		const double Max = V.InAisle ? 78. : OnDeck() ? 109. : 147.;
		const double Target = End ? 0. : V.Last ? std::min(Max,std::sqrt(std::max(0.,365.*V.Distance))) : Max;
		Speed += std::clamp(Target-Speed, -T*300., T*226.);
		return EBeat::None;
	}
};
}

