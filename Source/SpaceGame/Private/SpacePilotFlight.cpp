#include "SpacePilotFlight.h"

#include "SpaceFlightModel.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::pilot
{
	using planet::clampd;
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::lerpd;
	using planet::saturate;
	using planet::smoothstep;

	namespace
	{
		Vec3d UnitOr(const Vec3d& Vector, const Vec3d& Fallback)
		{
			const double N = length(Vector);
			return N > 1.e-8 ? Vector * (1. / N) : Fallback;
		}

		Vec3d Rejected(const Vec3d& Vector, const Vec3d& Normal)
		{
			return Vector - Normal * dot(Vector, Normal);
		}

		Vec3d Tangent(const Vec3d& Vertical, const Vec3d& Preference)
		{
			const Vec3d Along = Rejected(Preference, Vertical);
			const Vec3d Axis = std::abs(Vertical.z) < .875 ? Vec3d(0., 0., 1.) : Vec3d(1., 0., 0.);
			return UnitOr(Along, planet::normalized(cross(Vertical, Axis)));
		}

		Vec3d ClearGround(const Vec3d& Direction, const Vec3d& Fallback, const Vec3d& Velocity,
			const Sky& Air, const double Speed, const double Dt, Controls& Stick)
		{
			const double DownMps = std::max(0., -dot(Velocity, Air.Vertical));
			const double Cushion = 58. + std::min(65., .16 * Speed);
			const double Gap = std::min(Air.GroundM, Air.AheadM);
			// Budget a full change of pitch for a descent. Distant terrain
			// takes effect before the immediate altimeter reads it.
			const double Pullout = DownMps * (1.15 + .0016 * DownMps);
			const double Risk = 1. - smoothstep(Cushion - 35., Cushion + 105., Gap - Pullout);
			Stick.Climb = lerpd(Stick.Climb, Risk, -std::expm1(-Dt * (Risk > Stick.Climb ? 11. : 2.8)));
			const double Steepest = saturate((Gap - Cushion) / std::max(210., Speed * 2.65));
			const double Floor = lerpd(-Steepest, .89, Stick.Climb);
			if (dot(Direction, Air.Vertical) >= Floor)
			{
				return Direction;
			}
			const Vec3d Along = UnitOr(Rejected(Direction, Air.Vertical), Tangent(Air.Vertical, Fallback));
			return Along * std::sqrt(1. - Floor * Floor) + Air.Vertical * Floor;
		}

		void Steer(const double Dt, const Sky& Air, const Order& Goal, const Vec3d& Way, const double Speed,
			Controls& Stick, Motion& Craft)
		{
			const double Wind = saturate(Air.Density);
			const double Pace = smoothstep(16., 136., Speed);
			// Remove last frame's bank before transporting the wings through a
			// change of heading. This preserves a free choice of up in vacuum.
			const Vec3d Forward = Craft.Forward;
			const Vec3d Reference = Rotate(Craft.Up, Forward * Stick.BankRad);
			const Vec3d Arc = cross(Forward, Way);
			const double Cos = clampd(dot(Forward, Way), -1., 1.);
			const double Gap = std::atan2(length(Arc), Cos);
			const double Talent = Goal.Hauling ? .69 : .89 + .099 * Goal.Skill;
			const double Agility = Talent * (Goal.Evasive ? 1.47 : 1.);
			const double Rate = 1.13 * Agility * (1. - .14 * Wind * smoothstep(200., 465., Speed));
			// A directly astern destination is underdetermined. Continue an
			// existing turn, or gently yaw about the ship's local upright.
			const Vec3d Axis = UnitOr(Arc, UnitOr(Stick.TurnRadSec, Reference));
			const Vec3d GoalRate = Axis * std::min(Gap * 4.7, Rate);
			const double Damping = Goal.Hauling ? 8.2 : 14.8;
			const Vec3d Change = (GoalRate - Stick.TurnRadSec) * -std::expm1(-Damping * Dt);
			Stick.TurnRadSec = Stick.TurnRadSec + Change;
			const Vec3d Rotation = GoalRate * Dt - Change * (1. / Damping);
			Craft.Forward = planet::normalized(Rotate(Forward, Rotation));
			const Vec3d MovedUp = planet::normalized(Rejected(Rotate(Reference, Rotation), Craft.Forward));
			Stick.TurnRadSec = Rejected(Stick.TurnRadSec, Craft.Forward);

			// Correct the horizon only near a world, fading it at the vertical
			// to avoid a half-roll when a pilot passes straight through zenith.
			const Vec3d SkyUp = Rejected(Air.Vertical, Craft.Forward);
			const double Level = std::max(Wind, 1. - smoothstep(850., 4600., Air.GroundM))
				* smoothstep(.08, .59, length(SkyUp));
			const Vec3d Flat = UnitOr(SkyUp, MovedUp);
			const double Error = std::atan2(dot(Craft.Forward, cross(MovedUp, Flat)), dot(MovedUp, Flat));
			// Upside down on purpose, nobody rights the ship until the roll is flown.
			const double WasRolling = Stick.RollRadSec;
			Stick.RollRadSec += (clampd(Goal.RollRadSec, -7., 7.) - Stick.RollRadSec) * -std::expm1(-9. * Dt);
			if (Goal.RollRadSec == 0. && std::abs(Stick.RollRadSec) < 1.e-5) { Stick.RollRadSec = 0.; }
			const double Roll = .5 * (WasRolling + Stick.RollRadSec) * Dt;
			const double Hands = 1. - smoothstep(.15, 1.1, std::abs(Stick.RollRadSec));
			const double Correction = clampd(Error * 2.4, -1.25, 1.25) * Level * Hands * Dt;
			const double Lateral = dot(Stick.TurnRadSec, MovedUp);
			const double BankLimit = Goal.Hauling ? .64 : lerpd(.49, 1.13, Wind);
			const double Bank = std::tanh(Lateral * (Goal.Hauling ? 1.75 : 2.16)) * BankLimit * Pace;
			const double ChangeRoll = (Bank - Stick.BankRad) * -std::expm1(-(Goal.Hauling ? 2.8 : 4.7) * Dt);
			Stick.BankRad += clampd(ChangeRoll, -2.26 * Dt, 2.26 * Dt);
			Craft.Up = Rotate(MovedUp, Craft.Forward * (Correction + Roll - Stick.BankRad));
		}

		Vec3d Limited(const Vec3d& V, const double Max)
		{
			const double Size = length(V);
			return Size > Max ? V * (Max / Size) : V;
		}

		Vec3d Advance(const double Dt, const Sky& Air, const Order& Goal, Controls& Stick, Motion& Craft,
			const Vec3d& Unspent, const Vec3d& Shared)
		{
			const Vec3d Original = Craft.VelocityMps;
			const double Speed = length(Original);
			const double Density = saturate(Air.Density);
			const double Ordered = std::max(Goal.SpeedMps, 0.);
			const Vec3d Separate = Goal.Separation * (1. / std::max(1., length(Goal.Separation)));
			const Vec3d Path = UnitOr(Goal.Direction + Separate * 1.32, Craft.Forward);
			// A courier crabs into a crosswind to hold its route over the
			// ground. Let a gust displace it while the nose comes round.
			// Slow hover and wing position holds have independent thrusters.
			const double Exposure = Goal.Joining ? 0. : smoothstep(12., 75., Ordered) * (Goal.Hauling ? .49 : .67);
			const Vec3d WindMps = Air.WindMps * Exposure;
			const Vec3d Heading = UnitOr(Path - Rejected(WindMps, Path) * (1. / std::max(60., Ordered)), Path);
			const Vec3d Way = ClearGround(Heading, Craft.Forward, Original, Air, std::max(Speed, Ordered), Dt, Stick);
			Steer(Dt, Air, Goal, Way, Speed, Stick, Craft);

			// A tighter pass costs speed in dense air. The wings also remove
			// slip more quickly, while the same turn in vacuum leaves a longer
			// inertial arc. Formation holds can steer with side thrusters.
			const double MaxOverGround = 79. + .48 * std::max(Air.GroundM, 0.);
			const double Limit = lerpd(Ordered, std::min(Ordered, MaxOverGround), Density);
			const double Bleed = Density * (.23 * std::abs(Stick.BankRad) + .065 * smoothstep(280., 510., Ordered));
			const double Loose = Goal.Joining ? 0. : saturate(Goal.Drift) * (1. - saturate(Density * 8.));
			const Vec3d Powered = Craft.Forward * (Limit * (1. - Bleed)) + WindMps;
			const Vec3d TargetVelocity = Goal.Joining ? Goal.MatchMps - Unspent : Powered * (1. - Loose) + Goal.DriftMps * Loose;
			const Vec3d Error = TargetVelocity - Original;
			const Vec3d Thrust = Craft.Forward * dot(Error, Craft.Forward);
			const double Response = Goal.Joining ? 3.55 : Goal.Hauling ? 1.26 : 1.69;
			Vec3d Velocity = Original + Thrust * -std::expm1(-Response * Dt)
				+ (Error - Thrust) * -std::expm1(-(Response + 1.8 * Density) * Dt);
			Velocity = Velocity + Shared + Separate * (156. * Dt);
			if (Air.GroundM < 1200. || Stick.Climb > .01)
			{
				// Reserve upward authority for an unexpected crest, a suddenly
				// descending formation leader or a steep dive toward the ground.
				const double Vertical = dot(Velocity, Air.Vertical);
				const double SinkLimit = std::sqrt(288. * std::max(Air.GroundM - 37., 0.));
				const double Climb = Stick.Climb * std::min(std::max(Ordered, 29.), 105.);
				const double Rise = std::max(0., Climb - Vertical) * Stick.Climb * -std::expm1(-4.4 * Dt);
				Velocity = Velocity + Air.Vertical * std::max(Rise, -SinkLimit - Vertical);
			}
			Craft.VelocityMps = Velocity;
			return (Original + Velocity) * (.5 * Dt);
		}
	}

	WingTarget Wing::Follow(const double Time, const double Dt, const double Density, const Vec3d& LeaderMps,
		const Vec3d& ToLeaderM, const Vec3d& SlotM)
	{
		const double Seconds = MotionSeconds(Dt);
		const bool Continuous = std::abs(Time - Dt - LastTime) < .00001 && length(SlotM - LastSlotM) < Seconds * 450. + 2.;
		const Vec3d Delta = Continuous ? LeaderMps - LastVelocityMps : Vec3d();
		// Sample a rolling reference point as well as the leader's centre.
		// The reaction lag keeps wingmen from mirroring a roll rigidly.
		SlotDriftMps = Continuous
			? SlotDriftMps + (Limited((SlotM - LastSlotM) * (1./Seconds), 82.) - SlotDriftMps) * -std::expm1(-6.1 * Seconds)
			: Vec3d();
		LastVelocityMps = LeaderMps;
		LastSlotM = SlotM;
		LastTime = Time;
		WingTarget Target;
		// Remove the leader's motion this frame before computing station
		// error. At 4 km/s one frame otherwise represents an entire slot.
		Target.ErrorM = ToLeaderM + SlotM - (LeaderMps - Delta*.5 + SlotDriftMps) * Seconds;
		const double Distance = length(Target.ErrorM);
		const double Close = 1. - smoothstep(40., 330., Distance);
		const double Pressure = smoothstep(.05, .74, Density);
		// Match most of the leader's acceleration. Cap this assistance for
		// manoeuvres in atmosphere, discontinuous moves and engine surges.
		const double Accel = lerpd(15400., 196., Pressure);
		Target.SharedDeltaMps = Limited(Delta, Accel * Seconds) * lerpd(.984, .76, Pressure);
		const Vec3d Chase = Limited(Target.ErrorM * (.8 + Close * .53), 600.);
		Target.VelocityMps = LeaderMps + Chase + SlotDriftMps * (.81 * Close);
		return Target;
	}

	Vec3d Fly(const double Dt, const Sky& Air, const Order& Goal, Controls& Stick, Motion& Craft)
	{
		if (Dt <= 0.)
		{
			return {};
		}
		// A screenshot or shader stall can be hundreds of ms. Integrate
		// exactly as much of that frame as the player ship did.
		const double Seconds = MotionSeconds(Dt);
		const int Steps = std::max(1, static_cast<int>(std::ceil(Seconds * 90.)));
		const double H = Seconds / Steps;
		Vec3d Travel;
		Sky Local = Air;
		const Vec3d Shared = Goal.Joining ? Goal.SharedDeltaMps * (1. / Steps) : Vec3d();
		for (int I = 0; I < Steps; ++I)
		{
			const Vec3d StepM = Advance(H, Local, Goal, Stick, Craft, Shared * (Steps-I), Shared);
			Travel = Travel + StepM;
			const double Lift = dot(StepM, Air.Vertical);
			Local.GroundM += Lift;
			Local.AheadM += Lift;
		}
		return Travel;
	}

	Vec3d MakeRoom(const Vec3d& Forward, const Vec3d& Up, const Vec3d& OtherM, const Vec3d& RelativeMps, const double RadiusM)
	{
		const double RangeSq = dot(OtherM, OtherM);
		const double Closing = -dot(OtherM, RelativeMps);
		if (RadiusM <= 0. || (Closing <= 0. && RangeSq > RadiusM * RadiusM))
		{
			return {};
		}
		const double Time = clampd(Closing / std::max(dot(RelativeMps, RelativeMps), 1.), 0., 1.4);
		const Vec3d Near = OtherM + RelativeMps * Time;
		const double Room = RadiusM * 1.38;
		const double Urgency = (1. - smoothstep(Room * .40, Room, length(Near))) * (1. - smoothstep(.4, 1.4, Time));
		if (Urgency < .001)
		{
			return {};
		}
		const Vec3d Miss = Rejected(-Near, Forward);
		const Vec3d Right = UnitOr(cross(Up, Forward), Tangent(Forward, Up));
		return (length(Miss) < .04 * RadiusM ? Right : planet::normalized(Miss)) * Urgency;
	}

	void Approach::Begin(const Vec3d& OffsetM, const Vec3d& Vertical, const Vec3d& Fallback)
	{
		StartM = OffsetM;
		Up = planet::normalized(Vertical);
		Heading = Tangent(Up, UnitOr(Rejected(-StartM, Up), Fallback));
		Duration = clampd(length(OffsetM) * .0069 + 2.5, 9., 100.);
	}

	VtolPose Approach::At(const double TimeSec) const
	{
		VtolPose Out;
		const double T = saturate(TimeSec / std::max(Duration, .01));
		const double HeightM = dot(StartM, Up);
		const Vec3d Side = StartM - Up * HeightM;
		const double Remain = 1. - T;
		const double Landed = TimeSec - Duration;
		const double Leave = std::max(0., Landed - 14.);
		// Horizontal motion stops first. Reduce the final vertical descent
		// to less than a metre per second before the gear takes the weight.
		const double Flare = HeightM * Remain * Remain * Remain * (1. + 3. * T)
			+ std::min(.95 * Duration, .5 * HeightM) * Remain * T * T;
		const auto Distance = [](const double Time, const double Accel, const double Limit)
		{
			const double Pushing = std::min(Time, Limit / Accel);
			return Accel * Pushing * (Time - Pushing * .5);
		};
		const double Rise = Distance(Leave, 24., 295.);
		const double Away = Distance(std::max(0., Leave - 3.1), 21., 218.);
		Out.OnGroundSec = Landed >= 0. ? Landed : -1.;
		Out.StrokeM = Landed >= 0. ? 1.19 * Landed * std::exp(-9.5 * Landed) : 0.;
		Out.PositionM = Side * (1. - smoothstep(0., .84, T))
			+ Up * (Flare + Rise - Out.StrokeM) + Heading * Away;
		const double Tilt = -.19 * smoothstep(0., .3, T) * (1. - smoothstep(.54, .86, T))
			+ .36 * smoothstep(1.3, 5., Leave);
		Out.Forward = Heading * std::cos(Tilt) + Up * std::sin(Tilt);
		Out.Up = Up * std::cos(Tilt) - Heading * std::sin(Tilt);
		Out.Gear = smoothstep(.62, .84, T) * (1. - smoothstep(1.15, 5.8, Leave));
		Out.Ramp = smoothstep(.55, 3.95, Landed) * (1. - smoothstep(10.2, 13.68, Landed));
		return Out;
	}
}

