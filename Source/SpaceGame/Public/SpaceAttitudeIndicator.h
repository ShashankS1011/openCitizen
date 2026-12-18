#pragma once

#include "SpaceAtmosphericEntry.h"
#include "SpaceTerrainAwareness.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::instrument
{
	// A pilot looks forward along +X but sees the near (-X) hemisphere
	// of the globe. Roll around the spindle, then invert pitch on the card.
	struct Gauge
	{
		static constexpr double MountRad = 23.65 * planet::kPi / 180.;
		static constexpr double MaxSlip = 15. * planet::kPi / 180.;
		double BankRad = 0.;
		double PitchRad = 0.;
		double Drift = 0.;
		double DriftVelocity = 0.;
		bool Initial = true;

		static double Wrap(double Rad)
		{
			return std::remainder(Rad, 2.*planet::kPi);
		}

		void Read(double Seconds, const Vec3d& LocalUp, double SpeedMps, double SlipRad, bool Landed)
		{
			const double Dt = MotionSeconds(Seconds);
			const double Projection = LocalUp.y*LocalUp.y + LocalUp.z*LocalUp.z;
			PitchRad = std::atan2(LocalUp.x, std::sqrt(Projection));
			// Keep the last roll as the ship crosses the local vertical.
			// A gimbal with a finite slew also handles a full loop smoothly.
			if (Projection > .0036)
			{
				const double Goal = std::atan2(-LocalUp.y,LocalUp.z);
				BankRad = Initial ? Goal : Wrap(BankRad + std::clamp(Wrap(Goal-BankRad),-8.*Dt,8.*Dt));
			}
			// The transverse track registers drift to either side of the
			// nose. It measures air-relative slip on a wing, inertial slip
			// in vacuum and returns to centre when the pilot parks.
			const double Target = Landed ? 0. : planet::smoothstep(3.,19.,SpeedMps) * std::clamp(SlipRad/MaxSlip,-1.,1.);
			if (Initial) { Drift = Target; }
			Initial = false;
			constexpr double Spring = 17.;
			const double Offset = Drift - Target;
			const double Relative = DriftVelocity + Spring*Offset;
			const double Decay = std::exp(-Spring*Dt);
			Drift = std::clamp(Target + (Offset + Relative*Dt)*Decay,-1.,1.);
			DriftVelocity = (DriftVelocity - Spring*Relative*Dt)*Decay;
		}

		Vec3d BallCm() const
		{
			return {-6.50, 3.8*Drift, -9.4 + .32*Drift*Drift};
		}
	};

	enum class Signal { Dark, Standby, Green, Cyan, Amber, Red };

	struct Windows
	{
		Signal Hold, Terrain, Gear, Heat;

		static Windows Read(bool Power, bool HoldSpeed, bool GearDown, bool GearUp,
			const profile::Trace& Ground, const entry::Thermal& Skin)
		{
			if (!Power) { return {}; }
			return {
				HoldSpeed ? Signal::Cyan : Signal::Standby,
				Ground.Live && Ground.Warning == profile::Alert::PullUp ? Signal::Red
					: Ground.Live && Ground.Warning == profile::Alert::Terrain ? Signal::Amber : Signal::Standby,
				GearDown ? Signal::Green : GearUp ? Signal::Standby : Signal::Amber,
				Skin.Sheath > .14 ? Signal::Amber : Skin.Skin > .08 ? Signal::Cyan : Signal::Standby
			};
		}

		bool operator==(const Windows&) const = default;
	};
}
