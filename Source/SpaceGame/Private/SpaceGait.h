#pragma once

#include <algorithm>
#include <cmath>

// Frame-rate independent part of the stance solver. Distances in centimetres,
// velocities in centimetres per second. Contact is driven by the authored pose,
// not the already corrected foot, so a planting correction cannot sustain itself.
namespace SpaceGait
{
	// A sequence can contain several strides. A stride begins at the
	// maximum forward separation of the left toe along that clip's path.
	struct FCycle
	{
		int Count = 1;
		double Distance = 160.;
		double Lead = 0.;
		double Heading = 0.;

		double NormalTime(double Step) const
		{
			const double T = (Step + Lead) / std::max(1, Count);
			return T - std::floor(T);
		}

		double Speed(double Duration) const
		{
			return Duration > .01 ? Distance * Count / Duration : 0.;
		}
	};

	struct FArc
	{
		double WeightB;
		double Distance;
	};

	// Distance, as well as heading, determines the share of each gait.
	// Cancel cross-track velocity, then use the projected travel for timing.
	inline FArc Interpolate(const FCycle& A, const FCycle& B, double Direction)
	{
		const double SideA = std::max(0., std::sin(Direction - A.Heading)) * A.Distance;
		const double SideB = std::max(0., std::sin(B.Heading - Direction)) * B.Distance;
		const double Share = SideA+SideB > 1.e-5 ? SideA/(SideA+SideB) : 0.;
		const double AlongA = std::cos(Direction - A.Heading) * A.Distance;
		const double AlongB = std::cos(Direction - B.Heading) * B.Distance;
		return { Share, std::max(40., AlongA + Share * (AlongB - AlongA)) };
	}

	inline double Advance(double Step, double Speed, double Length, double Dt)
	{
		if (!(Dt > 0. && Speed > 0. && Length > 0.) || !std::isfinite(Speed)) { return Step; }
		// The library's clips contain one, two, three or four strides. All
		// remain continuous when the shared clock wraps at their LCM.
		return std::fmod(Step + std::min(Dt,.10) * std::min(Speed/Length, 3.2), 12.);
	}

	// Keep angles in the moving support's tangent frame. A planted foot
	// holds its heading. Only a raised foot can acquire a new heading.
	struct FTurn
	{
		double Yaw[2] = {};
		double Lift[2] = {};
		double Roll[2] = {};
		double SideCm = 0.;
		double DownCm = 0.;
		double Rate = 0.;
		double Duration = .26;
		double Clock = 0.;
		double Start = 0.;
		double Goal = 0.;
		int Swing = -1;
		int Last = -1;
		bool bTurning = false;
		double Astray[2] = {}; // how much a foot wants to step for where it stands, beside its heading (counted like an angle)
		double Wide = 0.;      // 0 for a turn of the foot alone, 1 for a long step
		bool bQuick = false;   // keeps up with a body that is thrown round (a guard who hears something), not only with one that turns to look
		double Placed = 0.;    // how far the raised foot has come to its new place
		double Gives = 0.;     // so much the hips give before a foot has to follow, in a small turn (SpaceBodyLittle.h)

		static double Ease(double T)
		{
			T = std::clamp(T, 0., 1.);
			return T*T*T*(10. + T*(-15. + 6.*T));
		}

		void Advance(double Dt, double Delta)
		{
			if (!(Dt > 0. && Dt < .102) || !std::isfinite(Delta) || std::abs(Delta) > (bQuick ? .9 : .57))
			{
				const bool bWas = bQuick; const double Gave = Gives; *this = FTurn{}; bQuick = bWas; Gives = Gave;
				return;
			}
			const double Fastest = bQuick ? 11. : 3.5, Most = bQuick ? 1.25 : .79;
			Rate += (std::clamp(Delta / Dt, -Fastest, Fastest) - Rate) * (1. - std::exp(-16. * Dt));
			for (double& Rel : Yaw) { Rel -= Delta; }
			// Accumulate even very slow panning. Defer repositioning until
			// the new stance is far enough from the supporting leg.
			bTurning |= std::abs(Yaw[0]) + std::abs(Yaw[1]) > .022;
			if (!bTurning) { return; }
			if (Swing < 0)
			{
				const int Lead = Rate > 0. ? 1 : 0;
				const double A = std::abs(Yaw[0])+Astray[0], B = std::abs(Yaw[1])+Astray[1];
				const int Next = std::abs(A-B) > .055 ? (A > B ? 0 : 1) : (Last < 0 ? Lead : 1-Last);
				const bool bChanging = std::abs(Rate) > .36;
				if (std::max(A, B) >= std::max(Gives, bChanging ? .071 : .158))
				{
					Swing = Next;
					Clock = Placed = 0.;
					Duration = std::clamp(.332 - std::abs(Rate)*.049, bQuick ? .135 : .177, .304);
					Duration = Astray[Next] > 0. ? std::max(Duration, std::min(.42, .2 + .4*Astray[Next])) : Duration;
					Wide = std::min(1., 2.*Astray[Next]);
					Start = Yaw[Swing];
					Goal = std::clamp(Rate*Duration*1.42, -Most, Most);
				}
			}
			else
			{
				Start -= Delta;
				Goal -= Delta;
			}
			double Transfer = 0., Dip = 0.;
			if (Swing >= 0)
			{
				Clock += Dt;
				const double T = std::min(1., Clock/Duration);
				const double Arc = std::sin(3.141592653589793 * T);
				if (T < .69)
				{
					// Adapt the destination early in the swing. The last
					// third is ballistic to keep contact quiet at touchdown.
					const double Forecast = std::clamp(Rate * Duration * (1.46 - T), -Most-.06, Most+.06);
					Goal += (Forecast - Goal) * (1. - std::exp(-19. * Dt));
				}
				const double Effort = std::clamp(std::abs(Goal - Start), .19, 1.);
				Lift[Swing] = Arc * Arc * (4.6 + 3.4 * Effort);
				Roll[Swing] = .17 * Arc * Arc * (1. - 2.*T);
				Placed = Ease((T-.16+.06*Wide)/(.68+.12*Wide)); // (a long step needs all the time there is)
				Yaw[Swing] = Start + (Goal - Start)*Placed;
				Transfer = (Swing == 1 ? 1. : -1.) * (1.8 + 1.8*Effort) * Arc;
				Dip = .68 + 1.3 * (1. - Arc);
				if (T >= 1.)
				{
					Lift[Swing] = Roll[Swing] = 0.;
					Last = Swing;
					Swing = -1;
				}
			}
			else { Last = -1; }
			if (bQuick)
			{
				// (A standing foot goes round on its ball once the hip has nothing left to give.)
				for (int I = 0; I < 2; ++I)
				{
					const double Over = std::abs(Yaw[I]) - .87;
					if (I != Swing && Over > 0.) { Yaw[I] -= (Yaw[I] > 0. ? 1. : -1.) * std::min(Over * (1. - std::exp(-24.*Dt)), 13.*Dt); }
				}
			}
			SideCm += (Transfer-SideCm) * (1. - std::exp(-22.*Dt));
			DownCm += (Dip-DownCm) * (1. - std::exp(-18.*Dt));
		}
	};

	// Weight transfer at a gait boundary. The swing foot comes off the
	// ground before translating. Its partner remains loaded until landing.
	// During braking there is time to take a second balancing step.
	struct FTransfer
	{
		double Phase = 0.;
		double Rest = 0.;
		bool Moving = false;
		bool JustBegan = false;
		bool Active = false;
		int Swing = -1;
		struct FStep { double Hold; double Lift; double Rock; };

		void Advance(double Dt, double Speed)
		{
			JustBegan = false;
			if (!(Dt > 0. && Dt < .102) || !std::isfinite(Speed) || Speed > 940.)
			{
				*this = {};
				return;
			}
			if (!Moving && Speed > 32.)
			{
				Moving = true;
				JustBegan = Active = Rest > .085;
				Swing = -1;
				Rest = Phase = 0.;
			}
			else if (Moving && Speed < 21.)
			{
				Moving = false;
				JustBegan = Active = true;
				Phase = 0.;
				Swing = -1;
			}
			if (!Moving) { Rest += Dt; }
			if (!Active) { return; }
			const double Duration = Moving ? std::clamp(.246 - .00031 * Speed, .12, .24) : .207;
			Phase += Dt / Duration;
			if (Phase > (Moving ? 1.48 : 2.14)) { Active = false; }
		}

		FStep Step(int Foot) const
		{
			if (!Active) { return {0.,0.,0.}; }
			if (Swing < 0) { return {1.,0.,0.}; }
			const bool First = Foot == Swing;
			const double Raw = First ? Phase : Moving ? (Phase - .73) / .75 : (Phase - 1.04) / 1.10;
			const double T = std::clamp(Raw, 0., 1.);
			const double H = 1. - FTurn::Ease((T - .09) / .83);
			const double Arch = 16. * T*T * (1.-T)*(1.-T);
			return { H, Arch * (First ? 8.6 : 6.3), Arch * (.15 - .26*T) };
		}
	};

	// During a reversal two perfectly good mocap clips can cancel each
	// other's knee lift. A foot travelling quickly across the support
	// still needs clearance even if the blended toe is at ground level.
	// Never infer swing from a moving ship, a teleport or an idle shuffle.
	struct FClearance
	{
		double Cm = 0.;

		double Advance(double Dt, double Distance, double Speed)
		{
			if (!(Dt > 0. && Dt < .102 && Distance >= 0. && Distance <= 180.
				&& Speed >= 0. && Speed <= 940.) || Distance > Dt * 2800.)
			{
				*this = {};
				return 0.;
			}
			const double Travel = Distance / Dt;
			const double Begin = std::max(36., .28 * Speed);
			const double Full = std::max(154., 1.06 * Speed);
			const double Swing = FTurn::Ease((Travel - Begin) / (Full - Begin));
			const double Target = Swing * (5.8 + 2.4 * FTurn::Ease((Speed - 100.) / 340.));
			const double Rate = Target > Cm ? 34. : 31.;
			Cm += (Target-Cm) * (1.-std::exp(-Rate*Dt));
			if (Cm < .04) { Cm = 0.; }
			return Cm;
		}
	};

	// A planted boot can carry a few centimetres of horizontal correction
	// into toe-off. At sprint speed, lift can cross all of the contact
	// thresholds in a single sample. Ease only that residual offset back
	// to zero. Never filter the captured stride or delay a new footfall.
	struct FToeRelease
	{
		double X = 0., Y = 0., Age = 0.;
		bool Bearing = false;

		double Advance(double Dt, bool Level, bool Planted, double HoldX, double HoldY)
		{
			if (!Level || !(Dt>0. && Dt<.102))
			{
				*this={};
				return 0.;
			}
			if (Planted)
			{
				const double Limit=8./std::max(8.,std::hypot(HoldX,HoldY));
				X=HoldX*Limit;
				Y=HoldY*Limit;
				Bearing=true;
				Age=0.;
				return 0.;
			}
			if (!Bearing) { return 0.; }
			Age+=Dt;
			if (Age>=.15) { *this={}; return 0.; }
			const double Time=Age*49.;
			return (1.+Time)*std::exp(-Time);
		}

		// What held the boot on its print is let go over the swing, not in the two frames in which it unloads: there it was more than the
		// boot's own way forward, and it hung in the air for a moment on every other step. (Full: how firmly the print still holds.)
		// Where the correction is to be now goes to GoalX and GoalY.
		bool Let(double Dt, bool Level, double Full, double Speed, double HoldX, double HoldY, double& GoalX, double& GoalY)
		{
			if (!Level || !(Dt>0. && Dt<.102)) { *this={}; return false; }
			if (Full>=.98)
			{
				const double Limit=16./std::max(16.,std::hypot(HoldX,HoldY));
				X=HoldX*Limit; Y=HoldY*Limit; Bearing=true; Age=0.;
				return false;
			}
			if (!Bearing) { return false; }
			Age+=Dt;
			const double Time=Age*(14.+.03*std::clamp(Speed,0.,650.));
			if (Time>7.) { *this={}; return false; }
			const double Left=(1.+Time)*std::exp(-Time);
			GoalX=X*Left; GoalY=Y*Left;
			return true;
		}
	};

	// On level ground a walking boot needs enough room for the toe box.
	// Raising an already airborne boot by the stair margin also flexes
	// the knee hard just before the heel lands. Soften the max where
	// the authored arc crosses the requested clearance.
	inline double LevelClearance(double Cm, double Speed, double Gap)
	{
		const double Minimum=Cm*(.57-.18*FTurn::Ease((Speed-156.)/380.));
		const double Width=std::min(1.65,Minimum*.66);
		if (Width<.01) { return Minimum; }
		const double Overlap=std::max(0.,Width-std::abs(Gap-Minimum));
		return Overlap>0. ? std::max(Gap,Minimum)+Overlap*Overlap/(4.*Width) : Minimum;
	}

	// Centimetres above the contact plane for the two joint centres.
	// The ground offset, including moving platforms, is added after this.
	inline double SoleCorrection(double Ankle, double Ball, double Clearance = 0.)
	{
		return std::clamp(std::max(7.85 - Ankle, 2.44 - Ball) + Clearance, 0., 15.);
	}

	// Changing the speed cap can switch from full walk to full run in
	// one display frame. The loops share a phase but their foot and pelvis
	// positions still differ. Apply the same eased weights to displacement
	// and pose, using the closed-form critically damped step in seconds.
	struct FStrideBlend
	{
		struct FWeight
		{
			double Value = 0.;
			double Velocity = 0.;

			void Advance(double Goal, double Dt, bool Track)
			{
				Goal = std::clamp(Goal,0.,1.);
				if (!Track) { Value=Goal; Velocity=0.; return; }
				constexpr double Omega = 33.;
				const double Decay = std::exp(-Omega * Dt);
				const double Error = Value - Goal;
				const double Term = (Velocity + Omega*Error) * Dt;
				Value = std::clamp(Goal + (Error+Term)*Decay,0.,1.);
				Velocity = (Velocity - Omega*Term)*Decay;
				if (std::abs(Value-Goal)<.0008 && std::abs(Velocity)<.04)
				{
					Value=Goal;
					Velocity=0.;
				}
			}
		};
		FWeight Jog;
		FWeight Sprint;
		bool Travelling = false;

		void Advance(double Dt, double Speed, double Run, double Fast, bool Level)
		{
			const bool Next = Level && Speed>108. && Speed<940. && Dt>0. && Dt<.102;
			Jog.Advance(Run,Dt,Travelling && Next);
			Sprint.Advance(Fast,Dt,Travelling && Next);
			Travelling = Next;
		}
	};

	struct FContact
	{
		double Age = 0.;
		double RelaxFor = 0.;
		double Full = 0.; // the last correction strength
		bool bPlanted = false;
		bool bJustLanded = false;

		// Returns the correction strength. A new contact caches the current
		// toe position. A moving base carries that position along in its space.
		double Update(double Dt, double Lift, double Error, double Speed, double RiseRate, double TravelRate=0.)
		{
			const double Weight = Hold(Dt, Lift, Error, Speed, RiseRate, TravelRate);
			Full = bJustLanded ? 1. : Weight; // (as it lands there is nothing to correct yet)
			return Weight;
		}

	private:
		double Hold(double Dt, double Lift, double Error, double Speed, double RiseRate, double TravelRate)
		{
			bJustLanded = false;
			if (!(Dt > 0. && Dt < .102) || !std::isfinite(Lift) || !std::isfinite(Error)
				|| !std::isfinite(Speed) || !std::isfinite(RiseRate) || !std::isfinite(TravelRate) || Error > 48.)
			{
				*this = FContact{};
				return 0.;
			}
			RelaxFor = std::max(0., RelaxFor - Dt);
			if (!bPlanted)
			{
				// A low swing can skim the support at over 5 m/s. Contact
				// requires a slow ball relative to the deck as well as height.
				const double CatchSpeed = std::clamp(15. + .71*Speed, 61., 266.);
				if (RelaxFor <= 0. && Lift <= 2.1 && RiseRate < 28. && TravelRate <= CatchSpeed)
				{
					Age = 0.;
					bJustLanded = bPlanted = true;
				}
				return 0.;
			}
			// Standing time is not part of the first moving stance.
			Age = Speed < 8. ? 0. : Age + Dt;
			// Hold through heel-off and release as the ball of the foot rises.
			// Large spacing errors are bled out before the knee hyperextends.
			const double MaxHold = Speed < 10. ? 30. : std::clamp(114. / Speed, .23, .87);
			const double End = std::max({(Lift - 2.65) / 4.8, (Error - 12.) / 9.,
				(Age - MaxHold) / .095, (RiseRate - 52.) / 95.});
			if (End >= 1.)
			{
				bPlanted = false;
				RelaxFor = .056;
				return 0.;
			}
			const double T = std::max(0., End);
			return 1. - T*T*(3. - 2.*T);
		}
	};

	inline double PlaybackRate(double Speed, double Reference)
	{
		if (!(Reference > 1. && Speed > 5.)) { return 1.; }
		return std::clamp(Speed / Reference, .58, 1.45);
	}
}

