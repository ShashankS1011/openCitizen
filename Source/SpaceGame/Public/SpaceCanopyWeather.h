#pragma once

#include "PlanetTypes.h"

// Local cockpit weather, independent of frame rate and camera. Input vectors
// are relative to the airframe (+X nose, +Y starboard, +Z dorsal).
namespace spaceflight::canopy
{
	using planet::Vec3d;

	struct Conditions
	{
		Vec3d Wind;          // wind minus ship velocity, in m/s
		Vec3d Vertical{0.,0.,1.};
		double Column = 0.;  // 0 in vacuum
		double Shower = 0.;  // precipitation at the actual cockpit altitude
		double Solid = 0.;   // fraction arriving frozen
		bool Covered = false;
		bool Powered = false;
	};

	struct Pane
	{
		// Coordinate channels match the sloped front and shoulder glazing
		// in wyvern_canopy_material.py. A half-Z factor on the shoulder
		// panes requires two complete 256 m shader periods before wrapping.
		static constexpr double RepeatM = 512.;
		Vec3d Flow, Track;       // velocity and integrated runoff in pane metres
		double Water = 0.;
		double Rime = 0.;
		double Heat = 0.;         // stored warmth, distinct from switch state
		double Impact = 0.;       // liquid strikes on the glass, used by audio
		bool Heater = false;

		void Tick(double Dt, const Conditions& Air);
		void SetHeater(bool Want, bool Power) { Heater = Want && Power; }
	};

	enum class FilterMode { Automatic, Shade, Clear };

	// Mechanical detent and actual electrochromic glass response are
	// separate. The upper gauge follows the film, even through a blackout.
	struct SunFilter
	{
		FilterMode Mode = FilterMode::Automatic;
		double Tint = 0.;
		double Beam = 0.;

		void Advance();
		void Tick(double Dt, const Conditions& Air, const Vec3d& ToSun, double HorizonDrop, double Cloud);
		double DialDeg() const;
	};
}
