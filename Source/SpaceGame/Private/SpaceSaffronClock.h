#pragma once

// The station and noodle counter each have one clock. The two intermediate
// gates sit on the stairs and over the tramway, avoiding the street below.
namespace SpaceSaffron
{
	inline constexpr double Limit = 40.;
	inline constexpr double Landing = -361.08;
	inline constexpr double ClerkX = -350.824;
	inline constexpr double ClerkY = 784.412;
	inline constexpr double CounterX = -352.312;
	inline constexpr double CounterY = 784.36;

	struct FFoot
	{
		double X, Y, Z;

		constexpr double DistanceSquared(FFoot B) const
		{
			const double U = B.X-X, V = B.Y-Y, W = B.Z-Z;
			return U*U+V*V+W*W;
		}
		constexpr bool InMarket() const
		{
			return X >= -399. && X <= -330. && Y >= 708. && Y <= 795. && Z >= 16. && Z < 31.;
		}
		constexpr bool OnStairs() const
		{
			return X > Landing-1.946 && X < Landing+1.946 && Y >= 730. && Y <= 733.9
				&& Z >= 18.04 && Z <= 21.48;
		}
		constexpr bool OnBridge() const
		{
			return X > Landing-2.51 && X < Landing+2.51 && Y >= 756. && Y <= 761.84
				&& Z >= 26.03 && Z <= 27.91;
		}
		constexpr bool AtCounter() const
		{
			// Crossing the service mat stops the clock. Collecting a drink
			// should not depend on how fast somebody can point and click.
			return X >= -353.643 && X < -350.37 && Y > 782.006 && Y < 784.424
				&& Z > 23.34 && Z < 24.164;
		}
	};

	enum class EStep : unsigned char { Ready, Lower, Upper, Sprint, Finished, Collected, Late };
	struct FClock
	{
		EStep State = EStep::Ready;
		double Started = 0.;
		double PreviousTime = 0.;
		double Elapsed = 0.;
		FFoot Previous{};
		constexpr bool Active() const
		{
			return State == EStep::Lower || State == EStep::Upper || State == EStep::Sprint;
		}
		constexpr void Reset()
		{
			*this = {};
		}
		constexpr void Start(double Now, FFoot Here)
		{
			if (!Here.InMarket()) { Reset(); return; }
			State = EStep::Lower;
			PreviousTime = Started = Now;
			Elapsed = 0.;
			Previous = Here;
		}
		constexpr bool Collect()
		{
			if (State != EStep::Finished) { return false; }
			State = EStep::Collected;
			return true;
		}
		constexpr void Step(double Now, FFoot Here, bool SameRunner)
		{
			if (State == EStep::Ready) { return; }
			const double Dt = Now-PreviousTime;
			// Allow a full jump and movement correction in addition to a
			// sprint, but reject an instant relocation within this district.
			const double Reach = Dt*13.5+1.67;
			if (!SameRunner || Dt < 0. || !Here.InMarket() || Previous.DistanceSquared(Here) > Reach*Reach)
			{
				Reset();
				return;
			}
			PreviousTime = Now;
			Previous = Here;
			if (!Active()) { return; }
			Elapsed = Now-Started;
			if (Elapsed > Limit) { State = EStep::Late; return; }
			switch (State)
			{
			case EStep::Lower:
				if (Here.OnStairs()) { State = EStep::Upper; }
				break;
			case EStep::Upper:
				if (Here.OnBridge()) { State = EStep::Sprint; }
				break;
			case EStep::Sprint:
				if (Here.AtCounter()) { State = EStep::Finished; }
				break;
			default:
				break;
			}
		}
	};
}

