#pragma once

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>

/**
 * Footsteps: when a foot lands, read off the finished pose, and the mixing of the sounds into one stereo voice.
 * Centimetres and seconds. Nothing here knows the engine.
 */
namespace SpaceFootfall
{
	enum class EGround : std::uint8_t { Stone, Metal, Wood, Earth, Loose, Count };

	/** One foot. It lands when it has swung and is suddenly slow again near the height it stands at. */
	class FFoot
	{
	public:
		/** At: the ball of the foot in the frame of whatever it walks on; High: its height above the person's own floor. How hard it lands, 0 if it does not: 1 is an easy walk. */
		double Step(const double Dt, const double X, const double Y, const double Z, const double High)
		{
			const double DX = X-Was[0], DY = Y-Was[1], DZ = Z-Was[2];
			Was = {X, Y, Z};
			if (!bKnown || Dt <= 0. || Dt > .3) { bKnown = true; bUp = false; Rest = High; return 0.; }
			const double Pace = std::sqrt(DX*DX+DY*DY+DZ*DZ)/Dt;
			if (Pace > 1800.) { bUp = false; return 0.; } // (put somewhere else)
			// (What height it stands at creeps up on a ramp or stair, and is found at once lower down.)
			Rest = std::min(High, Rest+4.*Dt); Since += Dt;
			if (!bUp)
			{
				if (Pace > 62.) { bUp = true; Air = 0.; Top = Pace; }
				return 0.;
			}
			Air += Dt; Top = std::max(Top, Pace);
			if (Pace > std::max(38., .34*Top)) { return 0.; }
			// (Slow in the air, as the foot passes the other leg: not down yet.)
			if (High > Rest+5.5) { return 0.; }
			bUp = false;
			if (Air < .07 || Top < 85. || Since < .24) { return 0.; }
			Since = 0.;
			return std::clamp(Top/380., .18, 1.9);
		}
		void Forget() { bKnown = false; }

	private:
		std::array<double, 3> Was{};
		double Rest = 0., Air = 0., Top = 0., Since = 9.;
		bool bKnown = false, bUp = false;
	};

	constexpr int Rate = 24000, Variants = 5;

	struct FHit
	{
		EGround Ground = EGround::Stone;
		std::uint8_t Variant = 0;
		float Left = 0.f, Right = 0.f; // how loud in each ear
		float Pitch = 1.f;
		float Dull = 0.f;              // 0 clear, towards 1 muffled: far off, or behind a wall
		float After = 0.f;             // seconds
	};

	struct FClip { const float* Samples = nullptr; int Count = 0; };

	/** Hits come in on the game's thread and are mixed on the sound's. */
	class FMixer
	{
	public:
		std::array<std::array<FClip, Variants>, static_cast<std::size_t>(EGround::Count)> Clips{};

		bool Push(const FHit& Hit)
		{
			const unsigned H = Head.load(std::memory_order_relaxed), N = (H+1)%Box.size();
			if (N == Tail.load(std::memory_order_acquire)) { return false; }
			Box[H] = Hit; Head.store(N, std::memory_order_release);
			return true;
		}

		void Render(std::int16_t* Out, const int Frames)
		{
			for (unsigned T = Tail.load(std::memory_order_relaxed); T != Head.load(std::memory_order_acquire); T = (T+1)%Box.size(), Tail.store(T, std::memory_order_release))
			{
				FVoice* Into = nullptr;
				for (FVoice& V : Voices) { if (!V.Clip.Samples) { Into = &V; break; } }
				if (!Into) { continue; }
				const FHit& Hit = Box[T];
				*Into = {Clips[static_cast<std::size_t>(Hit.Ground)][Hit.Variant%Variants], -static_cast<double>(Hit.After)*Rate, Hit.Pitch, Hit.Left, Hit.Right, 1.f-.93f*std::clamp(Hit.Dull, 0.f, 1.f), 0.f};
			}
			std::array<float, 512> L, R;
			for (int Done = 0; Done < Frames;)
			{
				const int Now = std::min<int>(Frames-Done, static_cast<int>(L.size()));
				std::fill_n(L.begin(), Now, 0.f); std::fill_n(R.begin(), Now, 0.f);
				for (FVoice& V : Voices)
				{
					if (!V.Clip.Samples) { continue; }
					for (int I = 0; I < Now; ++I, V.At += V.At < 0. ? 1. : V.Pitch)
					{
						if (V.At < 0.) { continue; }
						const int S = static_cast<int>(V.At);
						if (S+1 >= V.Clip.Count) { V.Clip = {}; break; }
						const float F = static_cast<float>(V.At-S), W = V.Clip.Samples[S]*(1.f-F)+V.Clip.Samples[S+1]*F;
						V.Low += V.Open*(W-V.Low);
						L[I] += V.Low*V.Left; R[I] += V.Low*V.Right;
					}
				}
				// (Several at once are rounded off, not cut.)
				const auto Soft = [](const float V) { return static_cast<std::int16_t>(std::tanh(V)*32000.f); };
				for (int I = 0; I < Now; ++I) { Out[2*(Done+I)] = Soft(L[I]); Out[2*(Done+I)+1] = Soft(R[I]); }
				Done += Now;
			}
		}

	private:
		struct FVoice { FClip Clip; double At = 0.; float Pitch = 1.f, Left = 0.f, Right = 0.f, Open = 1.f, Low = 0.f; };
		std::array<FVoice, 40> Voices{};
		std::array<FHit, 64> Box{};
		std::atomic<unsigned> Head{0}, Tail{0};
	};
}
