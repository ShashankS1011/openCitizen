#pragma once

// The freight hall has one time clock and three physically separate release
// panels. This small state machine also drives the lamps and tenders. Only
// EResult::Paid authorises the caller to book the fee.
namespace SpaceFreight
{
	inline constexpr int Ports = 3;
	inline constexpr int Clock = 3;
	inline constexpr int Fee = 35;
	inline constexpr double Flight = 18.;
	inline constexpr double Rest = 24.;

	enum class EResult : unsigned char
	{
		Unavailable, Started, Manifest, WrongBay, Released, Paid, StandBy
	};

	struct FShift
	{
		int FirstOrder = 0;
		int Completed = 0;
		int Sent = 0;
		int Mistakes = 0;
		bool bOnShift = false;
		double RestLeft = 0.;
		double AlertLeft = 0.;
		double SinceRelease[Ports] = {Flight, Flight, Flight};

		constexpr int Cargo(int Slot) const
		{
			const int Code = (FirstOrder + Completed) % 6;
			return ((Code % Ports) + Slot * (Code % 2 ? 2 : 1)) % Ports;
		}
		constexpr int Expected() const { return bOnShift ? Cargo(Sent) : -1; }
		constexpr double Busy() const
		{
			double Left = RestLeft;
			for (double Age : SinceRelease)
			{
				if (Flight - Age > Left) { Left = Flight - Age; }
			}
			return Left;
		}
		constexpr void Cancel()
		{
			// A cancelled list cannot be inherited by a new pilot. Tenders
			// already outside still have to redock before a fresh list.
			Sent = Mistakes = 0;
			bOnShift = false;
			RestLeft = AlertLeft = 0.;
		}
		constexpr void Step(double Seconds, bool bSamePilot)
		{
			if (!bSamePilot) { Cancel(); }
			if (Seconds <= 0.) { return; }
			RestLeft = RestLeft > Seconds ? RestLeft - Seconds : 0.;
			AlertLeft = AlertLeft > Seconds ? AlertLeft - Seconds : 0.;
			for (double& Age : SinceRelease)
			{
				Age = Age + Seconds < Flight ? Age + Seconds : Flight;
			}
		}
		constexpr EResult Use(int Panel)
		{
			if (Panel < 0 || Panel > Clock) { return EResult::Unavailable; }
			if (!bOnShift)
			{
				if (Busy() > 0.) { return EResult::StandBy; }
				if (Panel != Clock) { return EResult::Unavailable; }
				Sent = Mistakes = 0;
				bOnShift = true;
				AlertLeft = 0.;
				return EResult::Started;
			}
			if (Panel == Clock) { return EResult::Manifest; }
			if (Panel != Expected())
			{
				++Mistakes;
				AlertLeft = 2.6;
				return EResult::WrongBay;
			}
			AlertLeft = 0.;
			SinceRelease[Panel] = 0.;
			if (++Sent < Ports) { return EResult::Released; }
			++Completed;
			bOnShift = false;
			RestLeft = Rest;
			return EResult::Paid;
		}
	};
}
