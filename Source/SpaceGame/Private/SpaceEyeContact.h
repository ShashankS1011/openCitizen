#pragma once

#include "SpaceAttention.h"

#include <algorithm>
#include <cmath>

namespace SpaceEyeContact
{
	// Signed radians in the head frame. Positive yaw looks to actor right.
	struct FAngles
	{
		float Yaw = 0.f;
		float Pitch = 0.f;
	};

	inline FAngles Angles(double X, double Y, double Z)
	{
		return {static_cast<float>(std::atan2(-X,Y)),
			static_cast<float>(std::atan2(Z,std::sqrt(X*X + Y*Y)))};
	}

	// Reference pupils are displaced from the forward axis differently on
	// every head. Correct most of this displacement, retaining some of the
	// difference between the modelled optical axis and the line of sight.
	inline FAngles OpticalOffset(double X, double Y, double Z)
	{
		const double Length2 = X*X + Y*Y + Z*Z;
		if (!(Y > .6 && Length2 > .64 && Length2 < 3.25)) { return {}; }
		const auto Axis = Angles(X,Y,Z);
		return {std::clamp(.93f * Axis.Yaw, -.11f, .11f),
			std::clamp(.82f * Axis.Pitch, -.14f, .14f)};
	}

	// Convergence is different on each side for an off-centre partner.
	// Keep a common binocular fixation through a saccade. Do not converge
	// so hard that the eyes cross when a hand briefly covers the face.
	inline FAngles Relative(FAngles Eye, FAngles Mid, FAngles Optical)
	{
		return {std::clamp(Eye.Yaw - Mid.Yaw, -.058f, .058f) - Optical.Yaw,
			std::clamp(Eye.Pitch - Mid.Pitch, -.023f, .023f) - Optical.Pitch};
	}

	struct FPair
	{
		FAngles Left;
		FAngles Right;
	};

	struct FControl
	{
		float Side = 0.f; // signed raw DNA control
		float Vertical = 0.f;

		float Up() const { return std::max(Vertical,0.f); }
		float Down() const { return std::max(-Vertical,0.f); }
	};

	inline FControl Encode(bool Left, FAngles Mid, FAngles Offset)
	{
		// Means of FACIAL_[LR]_Eye rotations in the 16 assembled crowd
		// rigs. A full raw control turns 37.6 degrees inward, 42.3 outward,
		// 29.75 upward, or 39.9 downward. Preserve the visible iris margin.
		const float Yaw = std::clamp(Mid.Yaw + Offset.Yaw, -.455f, .455f);
		const float Pitch = std::clamp(Mid.Pitch + Offset.Pitch, -.376f, .346f);
		const bool Inward = Left == (Yaw > 0.f);
		return {Yaw / (Inward ? .656f : .738f), Pitch / (Pitch > 0.f ? .519f : .696f)};
	}

	struct FControls
	{
		FControl Left;
		FControl Right;
		float Lid = 0.f;

		float Up() const { return .5f * (Left.Up() + Right.Up()); }
		float Down() const { return .5f * (Left.Down() + Right.Down()); }
	};

	struct FContact
	{
		FPair Correction;
		float Weight = 0.f;

		void Follow(bool HasTarget, FPair Delta, float Dt)
		{
			if (HasTarget) { Correction = Delta; }
			const float Alpha = 1.f - std::exp(-19.f * std::clamp(Dt, 0.f, .09f));
			Weight += ((HasTarget ? 1.f : 0.f) - Weight) * Alpha;
			if (!HasTarget && Weight < .001f) { Weight = 0.f; }
		}

		FControls Pose(float Yaw, float Pitch, float Convergence, float Blink) const
		{
			const auto Base = SpaceAttention::EyePose(Yaw,Pitch,Convergence,Blink);
			const FControls Free{{Base.Left,Base.Up-Base.Down},{Base.Right,Base.Up-Base.Down},Base.LidRaise-Base.LidDrop};
			if (Weight <= 0.f) { return Free; }
			const auto Mix = [this](float A, float B) { return A + (B-A)*Weight; };
			const auto Blend = [&](FControl A, FControl B) -> FControl
			{
				return {Mix(A.Side,B.Side), Mix(A.Vertical,B.Vertical)};
			};
			FControls Gaze;
			Gaze.Left = Blend(Free.Left,Encode(true,{Yaw,Pitch},Correction.Left));
			Gaze.Right = Blend(Free.Right,Encode(false,{Yaw,Pitch},Correction.Right));
			// The rig itself rotates the upper lid with the iris. Only add
			// the residual and keep the blink fully in charge of closure.
			Gaze.Lid = Mix(Free.Lid, (.15f*Gaze.Up() - .035f*Gaze.Down()) * (1.f-Blink));
			return Gaze;
		}
	};
}
