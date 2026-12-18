#pragma once

#include <algorithm>
#include <cmath>

namespace SpacePortraits
{
	// A cornea at conversation distance reflects an 8.5 cm source into less
	// than a pixel at the normal input resolution. Doubling the radius spreads
	// that reflection. At roughness .075, UE's sphere GGX normalization drops
	// to about .30 of its old peak. Restore it without adding diffuse energy.
	inline constexpr float GlintRadiusCm = 17.f;
	inline constexpr float GlintGain = 3.35f;
	inline double GlintElevationOffset(double Elevation, bool Low)
	{
		return Low ? std::clamp(.54 * Elevation, .11, .32) - Elevation : .145;
	}

	inline double SkyFillKey(double SunKey, double Sky, double Room, double Day)
	{
		// A sunny forehead can still have deep shadows beneath the brows.
		// Keep some of the visible sky in the fill even in direct light.
		return SunKey * (1. - .28 * Sky * (1. - Room) * Day);
	}

	inline double SkyWeight(double RaySide, double SunSide)
	{
		// Emphasise open directions on the cheek opposite the sun. Each
		// hemisphere sample remains positive and closed directions stay out.
		return 1. - .85 * RaySide * SunSide;
	}

	// In a daylit bay the room practicals already light the cheeks. Move
	// the broad fill towards the visible opening. Keep the separate small
	// reflection at its original direction and strength.
	inline double IndoorWeight(double Room, double Sky, double Day, double SunKey)
	{
		const auto Ease = [](double T)
		{
			const double X = std::clamp(T, 0., 1.);
			return X * X * (3. - 2. * X);
		};
		return Ease((Room - .40) / .40) * Ease((.75 - Sky) / .50)
			* Ease((Day - .05) / .35) * Ease((.45 - SunKey) / .45);
	}

	inline double IndoorYaw(double Azimuth, double Weight)
	{
		// Do not swing the light across the nose when the aperture is
		// centred, or move a source already grazing the cheek any farther.
		return Weight * std::clamp(8. * Azimuth, -1., 1.) * std::clamp(1. - std::abs(Azimuth), 0., .36);
	}

	// In a shaded service bay the exposure has already adapted to the
	// practicals. Leave the glint at the original strength and retain a
	// soft directional gradient on the eyes, nose and far cheek.
	inline double IndoorGain(double Weight, double Enclosed = .205)
	{
		return std::lerp(1., std::clamp(Enclosed,0.,1.), std::clamp(Weight,0.,1.));
	}

	// Station exposure opens several stops under cover. Compensate
	// the face light independently, keeping parcel racks and seats readable.
	// A guest in an open bay still needs the full strength light.
	inline double DeckGain(double Room)
	{
		const double T = std::clamp((Room - .3) / .56, 0., 1.);
		return std::lerp(1., .205, T*T*(3.-2.*T));
	}

	// The pilot's baked stroma is very dark. Only its iris texture
	// multiplier changes. The pupil, sclera and tear line stay separate.
	inline float IrisGain(bool Pilot, float Variation, float Exposure = .84f)
	{
		const float Chroma = 1.115f + .085f * std::clamp(Variation,-1.f,1.f);
		return Pilot ? Chroma * std::exp2(std::clamp(Exposure,-.5f,1.35f)) : Chroma;
	}

	// MetaHuman's Pupil Dilation is an artistic control, not a linear
	// diameter. Stay in the 0.85–1.20 editor interval, including on the
	// brightest landing pads. The baseline also applies to a face which
	// has just streamed in or left the active conversation.
	inline float PupilControl(float Authored, double Exposure, float Bias=0.f)
	{
		const double Series = 1.039 + .36*(double(Authored)-.95) + .427*(Exposure-1.);
		return std::clamp(static_cast<float>(Series) + Bias, .85f, 1.20f);
	}

	// Baked amber irises can carry a unit multiplier while brown eyes
	// have only one tenth. Compress the upper end in linear colour so
	// the iris retains its hue and does not reach the white of the eye.
	inline float IrisShoulder(float Luma)
	{
		return 1.f/(1.f+1.613f*std::max(0.f,Luma-.155f));
	}

	// A small offset after baking retains the original pore, lip and
	// crease variation. A softer specular lobe avoids a second bright
	// patch on the forehead in hard outdoor light.
	inline float SkinRoughness(float SeedOffset)
	{
		return .043f + .36f*std::clamp(SeedOffset,-.055f,.055f);
	}

	inline constexpr float BlinkDuration = .177f;

	inline float EvaluateBlinkEnvelope(float Elapsed, float Step, float Previous, bool Legacy)
	{
		if (Elapsed <= 0.f || Elapsed >= BlinkDuration) { return 0.f; }
		constexpr float Close = .35f;
		if (!Legacy)
		{
			// Brief lid contact. At 24 Hz a strictly sampled curve can miss
			// the peak entirely. Use the frame nearest contact, with a
			// fallback for a longer than expected frame during closure.
			const float Until = Close * BlinkDuration - Elapsed;
			if (Until >= -.008f && Until <= .008f) { return 1.f; }
			if (Until > 0.f && (Previous == 1.f || Until <= .5f * Step)) { return 1.f; }
			if (Until < 0.f && -Until < Step && Previous < 1.f) { return 1.f; }
		}
		const float U = Elapsed / BlinkDuration;
		if (U < Close)
		{
			const float T = U / Close;
			return 1.f - (1.f - T) * (1.f - T);
		}
		const float T = (U - Close) / (1.f - Close);
		return 1.f - T * T * (3.f - 2.f * T);
	}

	inline float BlinkOffset(float Blink, float Asymmetry, bool Legacy)
	{
		// One lid can lead the other but both meet at full closure.
		return Legacy ? Asymmetry : Asymmetry * std::min(1.f, 4.f * (1.f - Blink));
	}

	struct FExpression
	{
		float Warmth = 0.f;
		float Attention = 0.f;

		void Update(float Response, bool Relaxed, bool Cheerful, bool Dialogue, bool Focused,
			float Brow, float Listening, float Intake, float Weight)
		{
			const float Greeting = Dialogue && Cheerful ? Weight : 0.f;
			// Stressed words engage the upper lids. During quiet focus, let
			// the same intake that moves the nostrils lift them very slightly.
			float Target = 0.f;
			if (Relaxed && Dialogue)
			{
				Target = Weight * (.067f + .051f * float(Cheerful) + .074f * Brow + .019f * Listening);
			}
			else if (Relaxed && Focused)
			{
				Target = Weight * (.034f + .63f * std::min(.032f, Intake));
			}
			Warmth += Response * (Greeting - Warmth);
			Attention += Response * (Target - Attention);
		}

		float Lift(float Blink, float Up, float Down) const
		{
			const float Open = 1.f - Blink;
			return Attention * Open * Open * (1.f - .55f * Up) * std::max(0.f, 1.f - 1.6f * Down);
		}

		float SmileScale(float Brow, float Listening) const
		{
			// Ease the sustained grin between accents so the lips can articulate.
			return 1.f - Warmth * (.24f - .14f * Brow - .04f * Listening);
		}
	};
}
