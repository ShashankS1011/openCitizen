#pragma once

#include <algorithm>
#include <cmath>

// The controller belongs to one surface for the entire frame, even if
// making a choice closes the menu or immediately starts a new conversation.
namespace SpacePad
{
	enum class ESurface : unsigned char { World, Menu, ShuttleCard };
	enum class EAction : unsigned char
	{
		Idle, Up, Down, Left, Right, Choose, Back, Replay, History, Previous, Next, Ledger, Pause
	};

	struct FStick
	{
		double X = 0.;
		double Y = 0.;
		double Size2() const { return X*X + Y*Y; }

		// A radial dead zone preserves direction when easing into a walk
		// or making a small correction to centre someone's face.
		FStick Response(double Dead, double Curve) const
		{
			const double R = std::sqrt(Size2());
			if (!(R > Dead) || !std::isfinite(R)) { return {}; }
			const double T = (std::min(1.,R) - Dead)/(1. - Dead);
			const double Scale = T * (1. - Curve + Curve*T) / R;
			return {X*Scale,Y*Scale};
		}
	};

	struct FInput
	{
		FStick Walk;
		FStick Look;
		// Edges for buttons that can take an action. The D-pad also
		// reports held directions so a list can be scrolled.
		bool South = false, East = false, West = false, North = false;
		bool LB = false, RB = false, Start = false, Select = false;
		bool Up = false, Down = false, Left = false, Right = false;
	};

	struct FResult
	{
		FStick Walk;
		FStick Look; // radians per second
		EAction Action = EAction::Idle;
		bool Use = false;
		bool Menu = false;
		bool Entered = false;
		bool Active = false;

		template<class FCommands>
		void ApplyTo(FCommands& Commands, double Seconds, double LookSpeed, bool InvertLook) const
		{
			if (Menu) { return; }
			if (Commands.Forward == 0. && Commands.Right == 0.)
			{
				Commands.Forward = Walk.Y;
				Commands.Right = Walk.X;
			}
			const double Step = std::clamp(Seconds,0.,.07) * LookSpeed;
			Commands.YawRad += Step * Look.X;
			Commands.PitchRad += Step * (InvertLook ? -Look.Y : Look.Y);
			Commands.bUse |= Use;
		}
	};

	class FReader
	{
		static constexpr double MoveDead = .19;
		static constexpr double LookDead = .16;
		static constexpr double Release = .30;
		static constexpr double Press = .55;
		bool WaitWalk = false;
		bool WaitLook = false;
		bool WaitNav = false;
		bool InMenu = false;
		EAction Held = EAction::Idle;
		double Remaining = 0.;

		EAction Navigate(const FInput& Input, double Seconds)
		{
			const bool Digital = Input.Up || Input.Down || Input.Left || Input.Right;
			const double X = Digital ? int(Input.Right)-int(Input.Left) : Input.Walk.X;
			const double Y = Digital ? int(Input.Up)-int(Input.Down) : Input.Walk.Y;
			const double H = std::abs(X), V = std::abs(Y);
			if (!std::isfinite(H) || !std::isfinite(V) || std::max(H,V) < Release)
			{
				Held = EAction::Idle;
				WaitNav = false;
				return EAction::Idle;
			}
			if (WaitNav) { return EAction::Idle; }
			if (Held == EAction::Idle)
			{
				if (std::max(H,V) < Press) { return EAction::Idle; }
				// Left/right can buy or sell. Require a deliberate tilt,
				// never repeat, and do not drift into a sale while scrolling.
				if (H > V * 1.35)
				{
					WaitNav = true;
					return X > 0. ? EAction::Right : EAction::Left;
				}
				if (V < Press) { return EAction::Idle; }
				Held = Y > 0. ? EAction::Up : EAction::Down;
				Remaining = .385;
				return Held;
			}
			if (V < Release || H > V * 1.35) { return EAction::Idle; }
			const auto Current = Y > 0. ? EAction::Up : EAction::Down;
			if (Current != Held)
			{
				if (V < Press) { return EAction::Idle; }
				Held = Current;
				Remaining = .385;
				return Held;
			}
			Remaining -= std::clamp(Seconds,0.,.125);
			if (Remaining > 0.) { return EAction::Idle; }
			Remaining = std::max(.035,Remaining+.108);
			return Held;
		}

	public:
		void ChangedPage()
		{
			if (Held != EAction::Idle) { WaitNav = true; }
			Held = EAction::Idle;
		}

		FResult Read(const FInput& Input, ESurface Surface, double Seconds)
		{
			FResult Out;
			Out.Menu = Surface == ESurface::Menu;
			Out.Entered = Out.Menu && !InMenu;
			InMenu = Out.Menu;
			const bool Moving = Input.Walk.Size2() > MoveDead*MoveDead;
			const bool Turning = Input.Look.Size2() > LookDead*LookDead;
			if (!Moving) { WaitWalk = false; }
			if (!Turning) { WaitLook = false; }
			if (Surface != ESurface::World)
			{
				WaitWalk = Moving;
				WaitLook = Turning;
			}
			if (!Out.Menu)
			{
				Held = EAction::Idle;
				WaitNav = Moving;
				if (Surface == ESurface::ShuttleCard) { return Out; }
				if (Input.Start) { Out.Action = EAction::Pause; }
				else if (Input.Select) { Out.Action = EAction::Ledger; }
				else
				{
					Out.Use = Input.South;
					if (!WaitWalk) { Out.Walk = Input.Walk.Response(MoveDead,.38); }
					if (!WaitLook)
					{
						const auto Look = Input.Look.Response(LookDead,.78);
						Out.Look = {2.52*Look.X,1.92*Look.Y};
					}
				}
				Out.Active = Out.Use || Out.Walk.Size2() > 0. || Out.Look.Size2() > 0.;
			}
			else
			{
				const auto Nav = Navigate(Input,Seconds);
				if (Input.East || Input.Start || Input.Select) { Out.Action = EAction::Back; }
				else if (Input.North) { Out.Action = EAction::History; }
				else if (Input.West) { Out.Action = EAction::Replay; }
				else if (Input.LB != Input.RB) { Out.Action = Input.LB ? EAction::Previous : EAction::Next; }
				else if (Input.South) { Out.Action = EAction::Choose; }
				else { Out.Action = Nav; }
				if (Out.Action != Nav) { ChangedPage(); }
			}
			Out.Active |= Out.Action != EAction::Idle;
			return Out;
		}
	};
}
