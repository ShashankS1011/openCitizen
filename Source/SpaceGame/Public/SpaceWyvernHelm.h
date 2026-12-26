#pragma once

#include "PlanetTypes.h"

#include <cmath>

// Physical control positions from wyvern_helm.py, in centimetres local to
// each live display. +X is out of the glass, +Y left and +Z up.
namespace wyvern::helm
{
	enum Button : int
	{
		None = -1,
		Start,
		Limit,
		Assist,
		Gear,
		Cabin,
		Ramp,
		Tint,
		Demist,
		Count
	};

	// The displays of the armoured ship (wyvern2_dash.py, LARGE), measured on the glass they replace. Its centre lies further out
	// and lower, and the switches below keep their distance from it; the two window controls moved out by Pod.
	struct Glass
	{
		static constexpr double WideCm = 42.4, HighCm = 27.5, OutCm = 2.4, DownCm = 2.75, PodCm = 6.;
		static inline bool bLarge = false;
	};

	constexpr bool Rotary(const int Index) { return Index == Limit || Index == Cabin || Index == Tint; }
	constexpr int Display(const int Index) { return Index >= Tint ? Index - Tint : Index / 3; }
	constexpr bool WindowControl(int Index) { return Index==Tint || Index==Demist; }

	// The glove reaches the glass in a quarter second. Keep the pad of
	// the finger there briefly so a contact is visible at low frame rates.
	struct TouchStroke
	{
		static constexpr double Duration = .387;
		static constexpr double Contact = .257;
		static bool Closes(double Before,double Remaining)
		{
			return Before>Duration-Contact && Remaining<=Duration-Contact;
		}
	};

	// The selector moves only after the 250 ms reach to the windscreen
	// controls. The thermal key moves straight in, closes its contact,
	// then comes back out under the finger. Both use the same clock as
	// their respective arm so even a long frame crosses one detent.
	struct WindowStroke
	{
		static constexpr double Duration(int Key) { return Key==Tint ? .537 : .459; }
		static constexpr double Close(int Key) { return Key==Tint ? .357 : .294; }
		static bool Closes(int Key, double Before, double Remaining)
		{
			const double Threshold = Duration(Key)-Close(Key);
			return WindowControl(Key) && Before>Threshold && Remaining<=Threshold;
		}
		static double Fraction(double Remaining)
		{
			return planet::smoothstep(.248,.447,Duration(Tint)-Remaining);
		}
		static double KeyTravel(double Remaining)
		{
			const double T=Duration(Demist)-Remaining;
			return .42*planet::smoothstep(.234,.310,T)*(1.-planet::smoothstep(.359,.439,T));
		}
		static double WristRoll(double Remaining,double Degrees)
		{
			return (.5-Fraction(Remaining))*planet::clampd(.58*Degrees,-64.,64.);
		}
	};

	// Contact frames for the two independent mouldings in
	// build_wyvern_grips.py. +Y points to starboard and coordinates
	// are in cm. Curl angles are relative to the reference hand.
	struct HandFrame
	{
		planet::Vec3d WristCm;
		planet::Vec3d Along;
		planet::Vec3d Across;
		planet::Vec3d KeyCm;
		double StrokeCm;
		float Curl[5][3];
	};

	inline constexpr HandFrame Quadrant = {
		{700.12,-35.674,87.406}, {.9799,.1049,-.1698}, {-.0936,.9929,.0732},
		{707.3,-28.4,80.37}, .21,
		{{-38.f,12.1f,15.2f},{35.6f,42.3f,21.8f},{46.4f,36.8f,20.f},{43.2f,38.9f,24.1f},{32.4f,32.5f,22.6f}}
	};

	inline constexpr HandFrame Column = {
		{694.906,38.486,84.31}, {.995,-.044,.0898}, {.083,-.1377,-.987},
		{702.8,32.6,89.24}, .17,
		{{-2.7f,8.3f,1.1f},{26.2f,42.1f,22.8f},{39.2f,39.5f,20.f},{38.1f,47.9f,22.2f},{30.7f,43.4f,21.6f}}
	};

	inline constexpr const HandFrame& Grip(const bool RightHand) { return RightHand ? Column : Quadrant; }

	// Centre of a small contact patch on the glove, measured from
	// thumb_03 along its last segment, palm direction and normal.
	inline constexpr planet::Vec3d ThumbPatchCm(const bool RightHand)
	{
		return RightHand ? planet::Vec3d(.83,.35,-1.32) : planet::Vec3d(2.27,-.84,1.45);
	}

	inline float ThumbCurl(const HandFrame& Hand, const int Joint, const float Contact)
	{
		return Hand.Curl[0][Joint] + Contact * (Joint == 0 ? 2.25f : .5f);
	}

	inline double KeyPress(const double Previous, const double Goal, const double Dt)
	{
		const double Target = planet::clampd(Goal,0.,1.);
		if (Previous < 0. || Dt <= 0. || std::abs(Target-Previous) < .002)
		{
			return Target;
		}
		// Spring-loaded thumb cap. Its travel and the extra flexion of
		// the thumb share this response even at a low frame rate.
		return Target+(Previous-Target)*std::exp(-Dt*30.);
	}

	// Reach in anatomical palm axes. The seated skeleton measures 17.65 cm
	// from wrist to index pad. Leave the outer skin of the fingertip
	// touching the glass as the last joint aligns with the contact.
	constexpr planet::Vec3d ContactFromWristCm(const bool RightHand)
	{
		return {17.57, RightHand ? -2.25 : 2.25, -1.};
	}

	inline planet::Vec3d SocketCm(const int Index)
	{
		// Window controls are on two outboard tabs below the sill.
		// Match the physical carriers in build_wyvern_shade.
		if (Index >= Tint)
		{
			const double Side = Glass::bLarge ? 24.3+Glass::PodCm-Glass::OutCm : 24.3;
			return {2.7,Index==Tint ? Side : -Side,Glass::bLarge ? 6.7+Glass::DownCm : 6.7};
		}
		const double OffsetCm = 11.6 - (Index % 3) * 10.8;
		return {0., Display(Index) == 0 ? OffsetCm : -OffsetCm, -17.4};
	}

	inline planet::Vec3d ContactCm(const int Index)
	{
		planet::Vec3d Centre = SocketCm(Index);
		Centre.x += Index==Tint ? 2.2 : Index==Demist ? 1.6 : Rotary(Index) ? 2.45 : 1.5;
		return Centre;
	}

	inline int Pick(const int Screen, const planet::Vec3d& EyeCm, const planet::Vec3d& Ray, double& NearestCm)
	{
		int Hit = None;
		if (Screen < 0 || Screen >= 2 || Ray.x >= -.0001)
		{
			return Hit;
		}
		for (int Key = Start; Key < Count; ++Key)
		{
			if (Display(Key)!=Screen) { continue; }
			const planet::Vec3d Face = ContactCm(Key);
			const double Along = (Face.x - EyeCm.x) / Ray.x;
			if (Along <= 0. || Along >= NearestCm)
			{
				continue;
			}
			const planet::Vec3d D = EyeCm + Ray * Along - Face;
			if (Rotary(Key) ? D.y*D.y + D.z*D.z <= 10.24
				: Key==Demist ? std::abs(D.y)<=3. && std::abs(D.z)<=2.6
				: std::abs(D.y) <= 3.85 && D.z > -2.2 && D.z < 3.5)
			{
				Hit = Key;
				NearestCm = Along;
			}
		}
		return Hit;
	}

	// A quick detent, held briefly at the apex of the finger's reach.
	inline double PressCm(const double RemainingSec)
	{
		const double T = planet::clampd((.18 - RemainingSec) / .068, 0., 1.)
			* planet::clampd(RemainingSec / .065, 0., 1.);
		return .42 * T*T * (3. - 2.*T);
	}

	inline double PressCm(int Key,double RemainingSec)
	{
		if (Key==Tint) { return 0.; }
		if (Key==Demist) { return WindowStroke::KeyTravel(RemainingSec); }
		return PressCm(RemainingSec);
	}
}

