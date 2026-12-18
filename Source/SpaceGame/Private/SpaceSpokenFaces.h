#pragma once

#include <algorithm>

// Small per-actor state. Game time stops on pause. No voice, actor or animation
// pointers survive a turn, and no callbacks run on animation worker threads.
namespace SpaceSpokenFaces
{
	bool Enabled();

	// Match the existing subtitle-only fallback (roughly 61 ms/character).
	// The chat leader schedules both speakers. Animate only the actual speaker.
	inline double LineEnd(double Now, int Characters)
	{
		return Now + std::clamp(.061 * Characters, .68, 4.5);
	}

	struct FRelease
	{
		static constexpr float Seconds = .14f;
		float Age = Seconds;
		float Open = 0.f, Upper = 0.f, Lower = 0.f;
		float Raise = 0.f, Depress = 0.f, Wide = 0.f;

		// Keep the actual final, co-articulated shape. A bilabial closure
		// must stay shut even if the jaw was just leaving an open vowel.
		void Record(float Jaw, float Up, float Down, float Lift, float Drop, float Stretch, float Seal)
		{
			Age = 0.f;
			const float Free = 1.f - std::clamp(Seal, 0.f, 1.f);
			Open = Free*Jaw;
			Upper = Free*Up;
			Lower = Free*Down;
			Raise = Free*Lift;
			Depress = Free*std::max(0.f, Drop);
			Wide = Free*Stretch;
		}

		// Let the lips settle over a short closing motion. No oscillator or
		// tongue reactivation. The normal breath and expression layer follows.
		void Settle(float Dt, float& Jaw, float& Up, float& Down, float& Lift, float& Drop, float& Stretch)
		{
			Age = std::clamp(Age + Dt, 0.f, Seconds);
			const float U = 1.f - Age / Seconds;
			const float A = U*U*(3.f - 2.f*U);
			Jaw = A*Open;
			Up = A*Upper;
			Down = A*Lower;
			Lift = A*Raise;
			Drop = A*Depress;
			Stretch = A*Wide;
		}
	};
}
