#include "SpacePad.h"

#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

namespace
{
	using namespace SpacePad;

	void Sticks()
	{
		for (int I = 0; I < 360; ++I)
		{
			const double Angle = I*.017453292519943295;
			const double X = std::cos(Angle), Y = std::sin(Angle);
			double Last = 0.;
			for (int J = 0; J <= 125; ++J)
			{
				const double Radius = .01*J;
				const FStick Stick{X*Radius,Y*Radius};
				const auto V = Stick.Response(.19,.38);
				const double Length = V.Size2();
				assert(Length + 1.e-10 >= Last && Length <= 1.00000001);
				assert(std::abs(X*V.Y-Y*V.X) < 1.e-10);
				if (J < 19) { assert(Length == 0.); }
				if (J >= 100) { assert(Length > .999999); }
				Last = Length;
			}
		}
		const FStick Broken{std::numeric_limits<double>::quiet_NaN(),1.};
		assert(Broken.Response(.19,.38).Size2() == 0.);
	}

	void Context()
	{
		FReader Reader;
		FInput Keys;
		Keys.Walk = {.4,.7};
		Keys.Look = {-.32,.52};
		Keys.South = true;
		FResult A = Reader.Read(Keys,ESurface::World,.027);
		assert(A.Active && A.Use && !A.Menu && A.Walk.X > 0. && A.Walk.Y > A.Walk.X);
		assert(A.Look.X < 0. && A.Look.Y > 0.);
		struct FCommands
		{
			double Forward = 0., Right = 0., YawRad = 0., PitchRad = 0.;
			bool bUse = false;
		};
		FCommands Walk;
		A.ApplyTo(Walk,.027,1.,false);
		assert(Walk.bUse && Walk.Forward == A.Walk.Y && Walk.Right == A.Walk.X);
		assert(Walk.YawRad < 0. && Walk.PitchRad > 0.);
		FCommands Mixed;
		Mixed.Forward = -1.;
		A.ApplyTo(Mixed,.9,2.,true);
		assert(Mixed.Forward == -1. && Mixed.Right == 0.);
		assert(Mixed.PitchRad == -.14*A.Look.Y && Mixed.YawRad == .14*A.Look.X);
		// The same deflection cannot move a selection, even on a slow opening.
		Keys.South = false;
		for (int I = 0; I < 40; ++I)
		{
			A = Reader.Read(Keys,ESurface::Menu,I == 1 ? .92 : .043);
			assert(A.Entered == (I == 0) && A.Menu && !A.Active && !A.Use);
			assert(A.Walk.Size2() == 0. && A.Look.Size2() == 0.);
		}
		Keys.Walk = {};
		Reader.Read(Keys,ESurface::Menu,.04);
		Keys.Walk = {0.,-.91};
		assert(Reader.Read(Keys,ESurface::Menu,.04).Action == EAction::Down);
		Keys.South = true;
		A = Reader.Read(Keys,ESurface::Menu,.04);
		assert(!A.Use && A.Menu && A.Action == EAction::Choose);
		FCommands After;
		A.ApplyTo(After,.04,1.,false);
		assert(!After.bUse && After.Forward == 0. && After.PitchRad == 0.);
		Keys.South = false;
		for (int I = 0; I < 48; ++I)
		{
			A = Reader.Read(Keys,ESurface::World,.03);
			assert(!A.Active && !A.Use && A.Walk.Size2() == 0. && A.Look.Size2() == 0.);
		}
		// The two sticks re-arm independently.
		Keys.Look = {.085,-.102};
		Reader.Read(Keys,ESurface::World,.03);
		Keys.Look = {0.,1.};
		A = Reader.Read(Keys,ESurface::World,.03);
		assert(A.Look.Y > 1.9 && A.Walk.Size2() == 0.);
		Keys.Walk = {};
		Reader.Read(Keys,ESurface::World,.03);
		Keys.Walk = {1.,1.};
		assert(Reader.Read(Keys,ESurface::World,.03).Walk.Size2() > .99);
		Keys.South = Keys.East = Keys.Up = true;
		A = Reader.Read(Keys,ESurface::ShuttleCard,.04);
		assert(!A.Active && !A.Use && !A.Menu && A.Action == EAction::Idle);
	}

	void Menu()
	{
		FReader Reader;
		const auto Press = [&](FInput In) { return Reader.Read(In,ESurface::Menu,.033).Action; };
		assert(Press({.South=true}) == EAction::Choose);
		assert(Press({.East=true}) == EAction::Back);
		assert(Press({.West=true}) == EAction::Replay);
		assert(Press({.North=true}) == EAction::History);
		assert(Press({.LB=true}) == EAction::Previous && Press({.RB=true}) == EAction::Next);
		assert(Press({.South=true,.East=true,.Down=true}) == EAction::Back);
		assert(Press({}) == EAction::Idle);
		assert(Press({.South=true,.West=true,.Right=true}) == EAction::Replay);
		assert(Press({}) == EAction::Idle);
		assert(Press({.Up=true}) == EAction::Up);
		assert(Press({.Down=true}) == EAction::Down);
		// Swinging into the horizontal from a held scroll cannot trade.
		for (int I = 0; I < 120; ++I) { assert(Press({.Right=true}) == EAction::Idle); }
		Reader.ChangedPage();
		assert(Press({.Up=true}) == EAction::Idle);
		Press({});
		assert(Press({.Left=true}) == EAction::Left);
		for (int I = 0; I < 120; ++I) { assert(Press({.Left=true}) == EAction::Idle); }
		Press({});
		assert(Press({.Walk={.72,.70}}) == EAction::Up);
		Press({});
		assert(Press({.Walk={.54,.18}}) == EAction::Idle);
		assert(Press({.Walk={.65,.18}}) == EAction::Right);
		assert(Press({.Walk={.36,.18}}) == EAction::Idle);
		assert(Press({.Walk={.73,.18}}) == EAction::Idle);
		assert(Reader.Read({.Start=true},ESurface::World,.02).Action == EAction::Pause);
		assert(Reader.Read({.Select=true},ESurface::World,.02).Action == EAction::Ledger);
	}

	void Repeat()
	{
		for (int Hz : {12,24,30,60,120,240})
		{
			FReader Reader;
			FInput Push;
			Push.Down = true;
			int Moves = 0;
			for (int I = 0; I < Hz*3; ++I)
			{
				const auto Nav = Reader.Read(Push,ESurface::Menu,1./Hz);
				assert(Nav.Action == EAction::Idle || Nav.Action == EAction::Down);
				if (Nav.Action == EAction::Down) { ++Moves; }
				if (I < Hz*.385) { assert(Moves == 1); }
			}
			assert(Moves >= 24 && Moves <= 26);
			// A blocking load may advance one row and must never apply a backlog.
			Reader.Read(Push,ESurface::Menu,2.);
			for (int I = 0; I < 3; ++I)
			{
				assert(Reader.Read(Push,ESurface::Menu,.009).Action == EAction::Idle);
			}
		}
	}
}

int main()
{
	Sticks();
	Context();
	Menu();
	Repeat();
	std::puts("Controller movement, surface transitions, repeat and transaction guards passed");
}
