#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <array>
#include <cmath>

// Local metres on a Wyvern's parking stand. The pad is flat, normal +Z.
// Site navigation brings staff to the pad. This last stretch accounts for
// the actual ship now covering what used to be an empty walkable surface.
namespace wyvern::preflight
{
	using planet::Vec3d;
	enum class Station { PortPanel, HoldLeft, HoldRight };
	constexpr Vec3d Place(const Station At)
	{
		return At==Station::PortPanel ? Vec3d{4.97,-3.92,0.}
			: Vec3d{-11.29,At==Station::HoldLeft ? -2.13 : 2.13,0.};
	}
	constexpr Vec3d LookAt(const Station At)
	{
		return At==Station::PortPanel ? Vec3d{3.25,-2.88, .15} :
			Vec3d{-7.32,At==Station::HoldLeft ? -1.09 : 1.09,1.26};
	}

	struct Obstacle { double MinX, MaxX, MinY, MaxY; };
	// The rectangles include extra clearance for a capsule and ordinary
	// waypoint rounding. Keep this path clear when the ramp is moving.
	constexpr std::array<Obstacle,4> KeepOut = {{
		{-10.63, 4.66, -6.43, 6.43},   // nacelles, legs and lift doors
		{-7.06, 2.34, -11.51, 11.51}, // outer wings
		{1.81, 14.25, -2.87, 2.87},   // flight deck and nose leg
		{-12.14,-8.22,-1.69, 1.69},   // full ramp travel
	}};

	// Once the helm is occupied the apron crew give the lift wells extra
	// room, including at the side hatch and both sides of the aft ramp.
	constexpr std::array<Obstacle,4> Running = {{
		{-11.87, 7.13, -8.64, 8.64},
		{-7.73, 3.17, -11.92, 11.92},
		{1.81, 14.25, -3.26, 3.26},
		{-12.67,-8.22,-3.38, 3.38},
	}};

	// Marshal people off a slowly approaching ship's deck while there is
	// time to walk out. Reject overflights, neighbouring stands, downward
	// views of a different deck and ships already climbing clear.
	inline bool OnFinal(double VerticalM, double ClimbMps, double SlideSqMps, double Alignment)
	{
		return VerticalM >= -.48 && VerticalM < 17. &&
			ClimbMps < 2.4 && SlideSqMps < 6.*6. && Alignment > .988;
	}

	inline bool ClearLine(const Vec3d& A, const Vec3d& B, const bool Hot = false)
	{
		const auto Clip = [](const double Point, const double Delta, const double Lo, const double Hi,
			double& First, double& Last)
		{
			if (std::abs(Delta) < 1.e-7) { return Point >= Lo && Point <= Hi; }
			const double U = (Lo-Point)/Delta;
			const double V = (Hi-Point)/Delta;
			First = std::max(First,std::min(U,V));
			Last = std::min(Last,std::max(U,V));
			return First <= Last;
		};
		for (const Obstacle& Box : Hot ? Running : KeepOut)
		{
			double First = .0;
			double Last = 1.;
			if (Clip(A.x,B.x-A.x,Box.MinX,Box.MaxX,First,Last)
				&& Clip(A.y,B.y-A.y,Box.MinY,Box.MaxY,First,Last)) { return false; }
		}
		return true;
	}

	struct Walk
	{
		static constexpr int Max = 2 + static_cast<int>(KeepOut.size())*4;
		std::array<Vec3d, Max> Via{};
		int Count = 0;
		double Length = 0.;
	};

	inline Walk Passage(Vec3d Start, Vec3d End, const bool Hot)
	{
		Start.z = 0.;
		End.z = 0.;
		Walk Path;
		if (ClearLine(Start,End,Hot))
		{
			Path.Via[0] = End;
			Path.Count = 1;
			Path.Length = planet::length(End-Start);
			return Path;
		}
		if (!ClearLine(Start,Start,Hot) || !ClearLine(End,End,Hot)) { return Path; }
		// At most eighteen vertices, including start and goal. A clear
		// corner gets a 46 cm margin for the turn before the next leg.
		std::array<Vec3d,Walk::Max> Nodes = { Start, End };
		int Used = 2;
		for (const Obstacle& Box : Hot ? Running : KeepOut)
		{
			for (const double X : {Box.MinX-.46,Box.MaxX+.46})
			{
				for (const double Y : {Box.MinY-.46,Box.MaxY+.46})
				{
					const Vec3d P{X,Y,.0};
					if (ClearLine(P,P,Hot)) { Nodes[Used++]=P; }
				}
			}
		}
		std::array<double, Walk::Max> Cost;
		std::array<int, Walk::Max> Prev{};
		std::array<bool, Walk::Max> Done{};
		Cost.fill(1.e30);
		Cost[0] = 0.;
		for (;;)
		{
			int Current = -1;
			for (int I=0; I<Used; ++I)
			{
				if (!Done[I] && Cost[I]<1.e29 && (Current<0 || Cost[I]<Cost[Current])) { Current=I; }
			}
			if (Current<0) { return Path; }
			if (Current==1) { break; }
			Done[Current] = true;
			for (int I=1; I<Used; ++I)
			{
				if (I==Current || Done[I]) { continue; }
				const double Next = Cost[Current]+planet::length(Nodes[I]-Nodes[Current]);
				if (Next < Cost[I] && ClearLine(Nodes[Current],Nodes[I],Hot)) { Cost[I]=Next; Prev[I]=Current; }
			}
		}
		Path.Length=Cost[1];
		for (int I=1; I; I=Prev[I]) { Path.Via[Path.Count++]=Nodes[I]; }
		std::reverse(Path.Via.begin(),Path.Via.begin()+Path.Count);
		return Path;
	}

	inline Walk Route(const Vec3d& Start, const Station At) { return Passage(Start,Place(At),false); }

	// A worker already beside a service panel can leave the active area
	// without cutting across the deployed gear. People who were underneath
	// when the hull arrived leave by the nearest clear edge, on foot.
	inline Vec3d Exit(const Vec3d& From, const Vec3d& Prefer, const bool Hot)
	{
		const bool Outside = ClearLine(From,From);
		double Cheapest = 1.e30;
		Vec3d Best;
		std::array<double,1+2*KeepOut.size()> Xs{From.x}, Ys{From.y};
		int Slot=1;
		for (const Obstacle& Box : Hot ? Running : KeepOut)
		{
			Xs[Slot]=Box.MinX-.71;
			Ys[Slot++]=Box.MinY-.71;
			Xs[Slot]=Box.MaxX+.71;
			Ys[Slot++]=Box.MaxY+.71;
		}
		for (const double X : Xs)
		{
			for (const double Y : Ys)
			{
				const Vec3d P{X,Y,0.};
				if (!ClearLine(P,P,Hot) || (Outside && !ClearLine(From,P))) { continue; }
				const double Score = planet::length(P-From)+planet::length(P-Prefer)*.13;
				if (Score<Cheapest) { Cheapest=Score; Best=P; }
			}
		}
		return Best;
	}

	// Find a clear approach from a workshop on the same flat apron. A
	// moving truck, bollard or newly placed cargo can cover a graph edge.
	// Each candidate must be swept all the way to its endpoint. No point
	// is accepted on the far side of a blocked path. Distance is in metres.
	template<class Sweep>
	Walk CrossApron(const Vec3d& Start, const Vec3d& End, Sweep&& Clearance)
	{
		struct Corner { Vec3d Point; double Length, Rank; int Prev; };
		constexpr int Visits = 14;
		constexpr int Max = 1+6*Visits;
		std::array<Corner,Max> Open{};
		Open[0]={Start,0.,planet::length(End-Start),-1};
		int Count=1;
		for (int Attempt=0; Attempt<Visits; ++Attempt)
		{
			int Best=-1;
			for (int I=0; I<Count; ++I)
			{
				if (Open[I].Rank>=0. && (Best<0 || Open[I].Rank<Open[Best].Rank)) { Best=I; }
			}
			if (Best<0) { break; }
			Open[Best].Rank=-1.;
			const Vec3d Here=Open[Best].Point;
			const double Span=planet::length(End-Here);
			const double Reach=Clearance(Here,End);
			if (Reach>=Span)
			{
				Walk Path;
				Path.Length=Open[Best].Length+Span;
				Path.Via[Path.Count++]=End;
				for (int I=Best; I>0; I=Open[I].Prev) { Path.Via[Path.Count++]=Open[I].Point; }
				std::reverse(Path.Via.begin(),Path.Via.begin()+Path.Count);
				return Path;
			}
			if (Span<.52) { continue; }
			const Vec3d Ahead=(End-Here)*(1./Span);
			const Vec3d Side{-Ahead.y,Ahead.x,0.};
			const Vec3d Centre=Here+Ahead*(Reach-.88);
			for (double Offset : {1.24,-1.24,2.74,-2.74,5.6,-5.6})
			{
				const Vec3d Via=Centre+Side*Offset;
				const double Travel=planet::length(Via-Here);
				const double Length=Open[Best].Length+Travel;
				const double ToGo=planet::length(End-Via);
				if (Length+ToGo>planet::length(End-Start)+19. || !ClearLine(Here,Via)) { continue; }
				bool Known=false;
				for (int I=0; I<Count; ++I)
				{
					if (planet::length(Via-Open[I].Point)<.57) { Known=true; break; }
				}
				if (Known || Clearance(Here,Via)<Travel) { continue; }
				Open[Count++]={Via,Length,Length+1.19*ToGo,Best};
			}
		}
		return {};
	}

	enum class Step { EnRoute, Ready, Reading, Report, Leave };
	struct Visit
	{
		Step Now = Step::EnRoute;
		double ReadingSec = .0;
		double WaitingSec = .0;
		bool Passed = false;

		// Test both lamp circuits with the cover down. Interrupting the
		// read resets the timer and closing after a report ends the visit.
		Step Tick(const double Dt, bool InPosition, bool Open, bool Green, bool Talking)
		{
			if (!Talking) { WaitingSec += Dt; }
			switch (Now)
			{
			case Step::EnRoute:
				if (InPosition) { Now=Step::Ready; WaitingSec=.0; }
				else if (WaitingSec>186.) { Now=Step::Leave; }
				break;
			case Step::Ready:
				if (!InPosition || WaitingSec>82.) { Now=Step::Leave; }
				else if (Open) { Now=Step::Reading; }
				break;
			case Step::Reading:
				if (!InPosition) { Now=Step::Leave; }
				else if (!Open) { ReadingSec=.0; Now=Step::Ready; }
				else if ((ReadingSec+=Dt)>=3.25) { Now=Step::Report; WaitingSec=.0; Passed=Green; }
				break;
			case Step::Report:
				Passed = Green;
				if (!InPosition || !Open || WaitingSec>48.) { Now=Step::Leave; }
				break;
			case Step::Leave: break;
			}
			return Now;
		}
		int TestLamp() const
		{
			return Now==Step::Reading ? static_cast<int>(ReadingSec*3.4)%2 : -1;
		}
	};
}
