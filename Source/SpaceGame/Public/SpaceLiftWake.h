#pragma once

#include "PlanetTypes.h"
#include <array>
#include <cstdint>

// Pure, camera-independent response of the Wyvern's lift drives and the
// disturbed air around them. Positions in world metres, actuator pivots in
// ship metres. The host supplies one surface sample beneath the fuselage.
namespace spaceflight::lift
{
	using planet::Vec3d;

	constexpr int Wells = 4;
	constexpr Vec3d Pivot[Wells] = {{1.035,-4.062,.383}, {1.035,4.062,.383},
		{-5.812,-4.062,.331}, {-5.812,4.062,.331}};
	constexpr double DoorTravel = .573;
	constexpr double Lip = .204;
	enum class Medium { None, Rock, Sand, Silt, Snow, Spray, Pad, Vapour };

	struct Flight
	{
		Vec3d Centre, Velocity, Wind;
		Vec3d Forward{1., 0., 0.}, Right{0., 1., 0.}, Up{0., 0., 1.};
		Vec3d Vertical{0., 0., 1.}; // local ground normal
		double Height = 1.e9;      // fuselage origin to contact plane in metres
		double Density = 0.;
		double Humidity = 0.;
		double Spool = 0.;
		double Gear = 0.;
		Medium Surface = Medium::None;
		bool Assisted = true;
		bool Braking = false;
		bool Landed = false;
		bool Ready = false;       // crew has closed the ramp for departure
		bool Wingtips = false;
		bool Particles = false;

		Vec3d Vector(const Vec3d& Local) const { return Forward*Local.x + Right*Local.y + Up*Local.z; }
		Vec3d Point(const Vec3d& Local) const { return Centre + Vector(Local); }
	};

	struct Bell
	{
		double Pitch = 0.;
		double Roll = 0.;
		double Thrust = 0.;
		Vec3d DrawDirection() const;
	};

	struct Eddy
	{
		Medium Kind = Medium::None;
		Vec3d At, Span;
		double Width = 0.;
		double Alpha = 0.;
		double Age = 0.;
		double Phase = 0.;
	};

	// A compact sample of the four air jets striking the same tangent
	// plane used for dust. Live even when translucent mist is disabled.
	struct GroundField
	{
		Vec3d Centre, Up, Wind;
		Vec3d Jets[Wells];
		double Strength[Wells]{};
		double RadiusM = 0.;
		bool Active() const { return RadiusM>0.; }
	};

	struct Motion
	{
		static constexpr int MaxMist = 72;
		struct Particle
		{
			Eddy Shape;
			Vec3d Start, Initial, Drift, Rise;
			double Seconds = 0.;
			double AgeSec = 0.;
			double Width = 0.;
			double Scatter = 0.;
			double Strength = 0.;
		};

		Bell Jets[Wells];
		double Aperture = 0.;      // shutter travel after actuator easing
		double Wash = 0.;
		double Condensation = 0.;
		int Count = 0;
		std::array<Particle, MaxMist> Mist{};

		void Step(double Dt, const Flight& In);
		GroundField Footprint(const Flight& In) const;

	private:
		double Unit();
		void Spray(double Dt, const Flight& In, double Speed);
		void Trail(double Dt, const Flight& In);
		void Evolve(Particle& P);
		void MoveDrives(double Dt, const Flight& In, double Speed);
		std::uint32_t Noise = 0x42e74bb3u;
		double SprayPhase = 0.;
		double TrailPhase = 0.;
		double Servo = 0.;
		double GroundSec = 0.;
		double KeepOpen = 0.;
		int Corner = 0;
		bool Warm = false;
		Vec3d LastPosition, LastVelocity, LastWing[2], Acceleration;
	};
}

