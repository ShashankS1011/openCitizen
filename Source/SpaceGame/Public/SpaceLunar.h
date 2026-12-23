#pragma once

#include <algorithm>
#include <cmath>

namespace SpaceLunar
{
	// Art direction for the Arden atmosphere. These are contributions
	// before metering, with the city return limited to its local volume.
	constexpr double HarbourStops = 2.25;
	constexpr double HarbourMist = .12;
	constexpr double FullMoonLux = 12.;
	constexpr double StarStops = 8.5;

	inline double Ramp(double X, double A, double B)
	{
		const double T = std::clamp((X-A)/(B-A),0.,1.);
		return T*T*(3.-2.*T);
	}

	// Flux of a diffuse sphere as seen from the ground. Dot is between
	// the lunar surface-to-viewer and surface-to-sun directions.
	inline double Phase(double Dot)
	{
		constexpr double Pi = 3.141592653589793;
		const double X = std::clamp(Dot,-1.,1.);
		return std::clamp((std::sqrt(std::max(0.,1.-X*X)) + (Pi-std::acos(X))*X)/Pi,0.,1.);
	}

	// The dome is authored for cameras metering sunlit terrain. At sea
	// level an adapted eye would otherwise see the diffuse star field
	// as an illuminated wall. Restore its original energy above the air.
	inline double DomeScale(double SunUp, double AltM, double Stops)
	{
		if (!std::isfinite(SunUp) || !std::isfinite(AltM) || !std::isfinite(Stops)) { return 1.; }
		const double Surface = 1. - Ramp(AltM, 1200., 40000.);
		const double Night = 1. - Ramp(SunUp, -.08, .05);
		return std::exp2(-std::clamp(Stops, 0., 24.) * Surface * Night);
	}

	// Position in Meridian's site frame, in metres. Keep the return from
	// clouds and wet streets local to the lit harbour and fade out at sea.
	inline double Harbour(double X, double Y, double Z, double Veil)
	{
		if (!std::isfinite(X) || !std::isfinite(Y) || !std::isfinite(Z) || !std::isfinite(Veil)) { return 0.; }
		const double Quays = 1. - Ramp(std::abs(X), 3550., 6060.);
		const double Shore = 1. - Ramp(std::abs(Y - 970.), 1560., 3700.);
		const double Layer = 1. - Ramp(std::abs(Z), 460., 2100.);
		return Quays * Shore * Layer * (.53 + .47 * std::clamp(Veil, 0., 1.));
	}

	struct FSky
	{
		double Lux = 0.;
		double Shade = 0.;
		double Night = 0.;
	};

	inline FSky Sample(double SunUp, double MoonUp, double AngleCos, double AltM, double Weather, double FullMoon)
	{
		if (!(std::isfinite(SunUp) && std::isfinite(MoonUp) && std::isfinite(AngleCos) &&
			std::isfinite(AltM) && std::isfinite(Weather) && std::isfinite(FullMoon))) { return {}; }
		const double Local = 1.-Ramp(AltM, 750., 9000.);
		const double Dark = Local * (1.-Ramp(SunUp, -.085, .03));
		const double AboveHorizon = Ramp(MoonUp, .0, .18);
		const double ClearSky = 1.-.92*std::clamp(Weather,0.,1.);
		const double Scale = Dark*AboveHorizon*Phase(AngleCos)*ClearSky;
		return {std::clamp(FullMoon,0.,60.) * Scale, Local * (1.-Ramp(SunUp, -.138, -.025)), Dark};
	}
}
