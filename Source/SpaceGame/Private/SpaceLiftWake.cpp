#include "SpaceLiftWake.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::lift
{
	namespace
	{
		double Sat(double Value) { return std::clamp(Value, 0., 1.); }
		double Fade(double A, double B, double Value)
		{
			const double U = Sat((Value-A)/(B-A));
			return U*U*(3.-2.*U);
		}
		double Follow(double Old, double Target, double Dt, double Rate)
		{
			const double Next = Target + (Old-Target)*std::exp(-Rate*Dt);
			return std::abs(Next-Target) < .0001 ? Target : Next;
		}
		Vec3d Flat(const Vec3d& V, const Vec3d& Up)
		{
			return V-Up*dot(V,Up);
		}
		struct Contact
		{
			Vec3d Floor;
			Vec3d Planar;
			double Cosine;
			double Travel;
		};
		Contact Strike(const Flight& In, const Bell& Jet, int I)
		{
			const Vec3d Leg = In.Vector(Pivot[I]);
			const Vec3d Down = In.Vector(Jet.DrawDirection());
			const Vec3d& N = In.Vertical;
			const double Fall = std::max(.01, In.Height+dot(Leg,N));
			const double Cosine = -dot(Down,N);
			const double Travel = Fall/std::max(.5,Cosine);
			const Vec3d Offset = Flat(Leg+Down*Travel,N);
			return {In.Centre+Offset-N*In.Height,Offset,Cosine,Travel};
		}
		Vec3d Tip(int I, bool Wingtips)
		{
			if (Wingtips) { return {-8.24, I ? 11.021 : -11.021, 1.256}; }
			return {-7.703, I ? 10.784 : -10.784, 1.193};
		}
	}

	Vec3d Bell::DrawDirection() const
	{
		// The nozzle rotates about the lateral axle before its outer roll joint.
		const double Z = std::cos(Pitch);
		return {-std::sin(Pitch), std::sin(Roll)*Z, -Z*std::cos(Roll)};
	}

	double Motion::Unit()
	{
		Noise ^= Noise << 13;
		Noise ^= Noise >> 17;
		Noise ^= Noise << 5;
		return (Noise & 0xffffu) / 65535.;
	}

	void Motion::MoveDrives(const double Dt, const Flight& In, const double Speed)
	{
		const double Ahead = dot(Acceleration,In.Forward);
		const double Side = dot(Acceleration,In.Right);
		const double Rise = dot(Acceleration,In.Up);
		const double Lift = In.Assisted ? (1.-Fade(41.,96.,Speed)) * Fade(.008,.32,In.Density) : 0.;
		const double Climb = Fade(1.,18.,Rise);
		const double Lowered = In.Gear*Fade(230.,95.,Speed);
		const double Stop = In.Braking ? Fade(4.,27.,Speed) : 0.;
		const double Demand = std::max({Lift*.69, Lowered*.48, Climb, Stop*.72});
		const double Requested = In.Landed ? 0. : Sat(Demand + std::clamp(Rise*.015,-.25,.21))*Sat(In.Spool);
		GroundSec = In.Landed ? GroundSec+Dt : 0.;
		const bool Prepare = In.Landed && In.Ready && GroundSec > .12;
		const bool Need = In.Spool > .05 && (Prepare || Requested > .065);
		KeepOpen = Need ? .49 : std::max(0., KeepOpen-Dt);
		Servo = Sat(Servo + Dt*(KeepOpen > 0. ? 2.83 : -1.64));
		Aperture = Fade(0.,1.,Servo);
		const double Active = Requested * Fade(.71,.95,Aperture);
		const double Tilt = Active > .023 ? 1. : 0.;
		const double Brake = In.Braking ? -.24*Fade(3.,23.,Speed) : 0.;
		for (int I=0; I<Wells; ++I)
		{
			Bell& Jet = Jets[I];
			// Share translation, unload the inside pair slightly in a bank.
			const double Row = I < 2 ? 1. : -1.;
			const double CornerSide = (I%2) ? 1. : -1.;
			const double Bias = std::clamp((CornerSide*Side + Row*Ahead)*.0025,-.116,.116);
			const double Pitch = std::clamp(Ahead*.019+Brake,-.366,.366);
			const double Roll = std::clamp(-Side*.015,-.209,.209);
			Jet.Pitch = Follow(Jet.Pitch, Pitch*Tilt, Dt, 16.);
			Jet.Roll = Follow(Jet.Roll, Roll*Tilt, Dt, 16.);
			Jet.Thrust = Follow(Jet.Thrust, Sat(Active*(1.-Bias)), Dt, In.Landed ? 15. : 11.);
		}

		const double Down = dot(In.Up,In.Vertical);
		const double Ground = Fade(23.,2.75,In.Height) * Fade(.38,.94,Down) * Fade(95.,32.,Speed);
		double Carry = Fade(.003,.72,In.Density);
		switch (In.Surface)
		{
		case Medium::None: Carry=0.; break;
		case Medium::Pad: Carry*=.143; break;
		case Medium::Silt: Carry*=.64; break;
		case Medium::Rock: Carry=std::max(Carry*.64,.114); break;
		case Medium::Spray:
		case Medium::Snow: Carry=std::min(1.,Carry*1.24); break;
		default: break;
		}
		Wash = Follow(Wash, Active*Carry*Ground, Dt, 12.);

		// A damp, fast turn leaves two short vortices. Do not draw persistent
		// trails in straight cruise, a roll at rest, or free flight in vacuum.
		const Vec3d Air = In.Velocity-In.Wind;
		const double Lateral = length(Flat(Acceleration,normalized(Air)));
		const double Pull = std::max(Fade(5.,34.,Lateral), .75*Fade(.32,.88,std::abs(dot(In.Right,In.Vertical))));
		const double Pressure = Fade(63.,142.,Speed)*Fade(.12,.91,In.Density);
		const double Cloud = In.Landed ? 0. : Pull*Pressure*(.35+.65*Sat(In.Humidity));
		Condensation = Follow(Condensation, Cloud, Dt, Cloud>Condensation ? 11. : 5.);
	}

	void Motion::Evolve(Particle& P)
	{
		const double U = Sat(P.AgeSec/P.Seconds);
		const bool TrailOnly = P.Shape.Kind==Medium::Vapour;
		const double Slow = 1.-std::exp(-P.AgeSec*(TrailOnly ? 6.3 : 2.27));
		P.Shape.At = P.Start+P.Initial*Slow+P.Drift*P.AgeSec+P.Rise*(U*(1.-U));
		P.Shape.Width = P.Width+Slow*P.Scatter;
		P.Shape.Alpha = P.Strength*Fade(1.,.096,U)*(TrailOnly ? 1. : Fade(0.,.18,U));
		P.Shape.Age = U;
	}

	void Motion::Spray(const double Dt, const Flight& In, const double Speed)
	{
		if (Wash < .021 || In.Surface==Medium::None || In.Height >= 26. || Speed >= 110.) { return; }
		SprayPhase += Dt*(13.+55.*Wash);
		// The exhaust strikes the contact plane at a slight angle and then
		// fans away from the hull. Keep the dust in world space after takeoff.
		while (SprayPhase >= 1.)
		{
			SprayPhase -= 1.;
			const int I = Corner;
			Corner = (Corner + 1) % Wells;
			if (Count >= MaxMist) { continue; }
			const Vec3d& N = In.Vertical;
			const Contact Hit = Strike(In,Jets[I],I);
			const Vec3d Base = Hit.Floor;
			const Vec3d Out = normalized(Hit.Planar);
			const double Angle = (Unit()-.5)*3.72;
			const Vec3d Scatter = Out*std::cos(Angle)+cross(N,Out)*std::sin(Angle);
			const bool Drops = In.Surface==Medium::Spray;
			const bool Dry = In.Surface==Medium::Rock || In.Surface==Medium::Sand;
			Particle& P = Mist[Count++];
			P.Shape.Kind = In.Surface;
			P.Shape.Phase = Unit();
			P.Start = Base + Scatter*(.33+Unit()) + N*(.22+Unit()*.49);
			P.Initial = Scatter*(2.3+Unit()*4.96+Wash*1.91);
			P.Drift = Flat(In.Wind,N)*.42 + Flat(In.Velocity,N)*.073;
			P.Rise = N*(Drops ? 2.+4.3*Unit() : .79+3.45*Unit());
			P.Width = .49+Unit()*.863;
			P.Scatter = (Dry ? 3.14 : 2.7)+Unit()*2.25;
			P.Shape.Span = Scatter * (P.Width+P.Scatter)*(.88+.621*Unit());
			P.Strength = (.39+.36*Unit())*std::sqrt(Wash);
			P.Seconds = (Drops ? .49 : Dry ? .831 : .659)*(.77+Unit()*.64);
			P.AgeSec = Dt*Unit();
			Evolve(P);
		}
	}

	void Motion::Trail(const double Dt, const Flight& In)
	{
		if (Condensation < .034 || In.Density <= .08 || In.Landed) { TrailPhase = 0.; return; }
		constexpr double Period = 1./35.;
		TrailPhase += Dt;
		while (TrailPhase >= Period)
		{
			TrailPhase -= Period;
			for (int I=0; I<2 && Count<MaxMist; ++I)
			{
				const Vec3d End = In.Point(Tip(I,In.Wingtips));
				const Vec3d V = (End-LastWing[I])*(1./Dt);
				const double Age = TrailPhase+.5*Period;
				Particle& P = Mist[Count++];
				P.Shape.Kind = Medium::Vapour;
				P.Shape.Phase = Unit();
				P.Shape.Span = (V-In.Wind)*(2.04*Period);
				P.Start = End-V*Age;
				P.Initial = In.Up*(Unit()*.294-.24) + In.Right*(I ? -.35 : .35);
				P.Drift = In.Wind;
				P.Rise = -In.Up*.38;
				P.Width = .195+.373*Condensation;
				P.Scatter = .52+.49*Unit();
				P.Strength = (.36+.246*Unit())*Condensation;
				P.Seconds = .225+.32*Condensation+.058*Unit();
				P.AgeSec = Age;
				Evolve(P);
			}
		}
	}

	GroundField Motion::Footprint(const Flight& In) const
	{
		if (In.Landed || In.Height>=23. || In.Height<.0 || In.Density<.02 || In.Spool<.03
			|| In.Surface==Medium::None || In.Surface==Medium::Spray || In.Surface==Medium::Pad
			|| In.Surface==Medium::Vapour || Aperture<.38) { return {}; }
		const double Air = Fade(.02,.85,In.Density)*Fade(87.,27.,length(In.Velocity-In.Wind));
		if (Air<.012) { return {}; }
		GroundField Field;
		Field.Centre = In.Centre;
		Field.Up = In.Vertical;
		Field.Wind = In.Wind;
		double Peak = 0.;
		for (int I=0; I<Wells; ++I)
		{
			const auto Hit = Strike(In,Jets[I],I);
			Field.Jets[I] = Hit.Floor;
			// Each bell carries a different load in a turn. Ground effect
			// decays with the path length from that bell and the incidence.
			const double Wind = Air*Fade(.5,.93,Hit.Cosine)*Fade(23.,2.8,Hit.Travel);
			Field.Strength[I] = Sat(1.38*Jets[I].Thrust*Wind);
			Peak = std::max(Peak,Field.Strength[I]);
		}
		if (Peak<.012) { return {}; }
		Field.RadiusM = 7.15+.24*std::clamp(In.Height-1.5,.0,18.);
		return Field;
	}

	void Motion::Step(double Dt, const Flight& In)
	{
		if (!std::isfinite(Dt) || Dt<=0.) { return; }
		Dt = std::clamp(Dt,.0001,.125);
		const double Speed = length(In.Velocity-In.Wind);
		const bool Continuous = Warm && length(In.Centre-LastPosition) <= (Speed+length(LastVelocity))*Dt + 17.;
		if (!Continuous)
		{
			Count = 0;
			SprayPhase = TrailPhase = Wash = Condensation = 0.;
			Acceleration = {};
			for (int I=0; I<2; ++I) { LastWing[I] = In.Point(Tip(I,In.Wingtips)); }
		}
		else
		{
			const Vec3d Target = (In.Velocity-LastVelocity)*(1./Dt);
			Acceleration = Acceleration + (Target-Acceleration)*(1.-std::exp(-Dt*10.8));
		}
		MoveDrives(Dt, In, Speed);
		if (!In.Particles || (In.Density < .0001 && In.Surface!=Medium::Rock)) { Count = 0; }
		else
		{
			for (int I=Count-1; I>=0; --I)
			{
				Particle& P = Mist[I];
				P.AgeSec+=Dt;
				if (P.AgeSec >= P.Seconds)
				{
					P = Mist[--Count];
					continue;
				}
				Evolve(P);
			}
			Spray(Dt,In,Speed);
			if (Continuous) { Trail(Dt,In); }
		}
		LastVelocity = In.Velocity;
		LastPosition = In.Centre;
		for (int I=0; I<2; ++I) { LastWing[I]=In.Point(Tip(I,In.Wingtips)); }
		Warm = true;
	}
}

