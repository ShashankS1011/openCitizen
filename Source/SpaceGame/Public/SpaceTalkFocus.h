#pragma once

#include <algorithm>

// Angular hysteresis keeps a moving person selected between animation frames.
// The caller must still check occlusion, reach and the current interaction state.
namespace SpaceTalkFocus
{
	constexpr double ReachCm = 300.0;
	constexpr double Miss = 10.0;

	constexpr double Cost(double DistanceCm, double Cosine, bool WasSelected)
	{
		if (DistanceCm <= 0. || DistanceCm > ReachCm) { return Miss; }
		// Acquire within 17 degrees. At arm's length the head moves through
		// more of the screen, so allow 23 degrees for close or tracked people.
		if (Cosine < ((WasSelected || DistanceCm < 125.) ? .9205 : .9563)) { return Miss; }
		return 1. - Cosine + DistanceCm * .000035 - (WasSelected ? .009 : 0.);
	}

	// A crouch puts the eyes 52 cm lower. Only offer it on a
	// close, steep look down where that stance improves eye contact.
	constexpr bool AtSeat(double HorizontalCm, double DropCm)
	{
		return HorizontalCm >= 27. && HorizontalCm <= 126. &&
			DropCm >= 34. && DropCm <= 78. && DropCm > .38 * HorizontalCm;
	}

	// Thin-lens focus for conversations. For a fixed face crop the
	// focal length changes with distance. Limit an infinity highlight to
	// a small fraction of the image across the usable lens range. Open
	// smoothly with the view blend and stop down to cover both hands as
	// a drink crosses the counter.
	struct FLens
	{
		static constexpr double SensorMm = 36.;
		static constexpr double SpanCm(double Distance, double Pass)
		{
			return std::clamp(.81*Distance, 111., 158.) + 31.*Pass;
		}
		// A free speaker needs enough room below the eyes for a raised
		// hand to clear the caption. Hold one framing through all turns.
		static constexpr double SpeakingSpanCm(double Distance)
		{
			return std::clamp(.91*Distance, 136., 179.);
		}
		static constexpr double SpeakingDrop = .116;
		// Some speakers need a moment to finish a step or free their hands.
		// During the opening move we can choose the final composition outright.
		// Later, ease once into that composition and hold it across replays,
		// pauses, hand changes and interrupted lines.
		static constexpr double AdvanceHands(double Prior, bool Free, double Opening, double Seconds)
		{
			if (Prior <= 0.)
			{
				if (!Free) { return 0.; }
				if (Opening < .42) { return 1.; }
			}
			return std::min(1., Prior + std::clamp(Seconds, 0., .06)/.31);
		}
		static constexpr double HandShare(double Phase)
		{
			return Phase*Phase*(3. - 2.*Phase);
		}
		struct FSpeakingFrame
		{
			double SpanCm;
			double Side;
			double Drop;
			float LimitDeg;
		};

		// At arm's length the wrist is much closer to the lens than the
		// eyes. Allow room for both hands and cap the framing offsets to
		// the width we can actually see at the lens limit (2*tan(43°)).
		static constexpr FSpeakingFrame SpeakingFrame(double Distance, bool CloseHands)
		{
			const double Width = SpeakingSpanCm(Distance);
			if (!CloseHands || Distance >= 143.) { return {Width, .147, SpeakingDrop, 78.f}; }
			const double T = std::clamp((143. - Distance) / 47., 0., 1.);
			const double Close = T * T * (3. - 2. * T);
			return {std::min(Width + 14. * Close, 1.865 * Distance),
				.147 - .013 * Close, SpeakingDrop + .007 * Close, 86.f};
		}

		// Blend optical power along the camera axis. A linear blend of
		// distances stays focused on the far face too long as a drink
		// crosses into the near field. No visible cup keeps the eyes sharp.
		static constexpr double Pull(double EyesCm, double DrinkCm, double Pass)
		{
			const double Face = std::max(30., EyesCm);
			if (DrinkCm < 27. || DrinkCm > 460.) { return Face; }
			const double Share = std::clamp(Pass, 0., 1.);
			return 1. / ((1. - Share)/Face + Share/std::max(30., DrinkCm));
		}
		static constexpr double FStop(double FocusCm, double TanHalfFov, double Blend, double Pass)
		{
			const double LensMm = .5 * SensorMm / std::max(.12, TanHalfFov);
			const double Iris = LensMm*LensMm / (std::max(120., 10.*FocusCm-LensMm) * SensorMm * .007);
			const double Portrait = std::clamp(Iris, 3.2, 10.);
			const double Open = std::clamp(Blend, 0., 1.);
			const double N = Portrait + (14. - Portrait)*std::clamp(Pass, 0., 1.);
			return 1. / ((1.-Open)/32. + Open/N);
		}
	};

	// Repeatedly glancing at a passer-by should not freeze their schedule.
	struct FGreeting
	{
		double Held = 0.;
		double Cooldown = 0.;

		bool Step(double Dt, bool bLookedAt)
		{
			Cooldown = Cooldown > Dt ? Cooldown - Dt : 0.;
			if (!bLookedAt || Cooldown > 0.)
			{
				if (Held >= .18) { Cooldown = 2.5; }
				Held = 0.;
				return false;
			}
			Held += Dt;
			if (Held > 1.55)
			{
				Held = 0.;
				Cooldown = 6.;
				return false;
			}
			return Held >= .18;
		}
	};
}

