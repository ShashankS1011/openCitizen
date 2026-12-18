#pragma once

// The Rain House has adjacent switchbacks. The western landing changes
// level in opposite directions on each flight. Metres in the water shop.
#include <algorithm>
#include <cmath>

namespace RainStair
{
	inline constexpr double First=7.279;
	inline constexpr double Last=10.667;
	inline constexpr double Run=.308;
	inline constexpr double Turn=11.469;
	inline constexpr double Ground=-3.325;
	inline constexpr double Middle=.10;
	inline constexpr double Roof=3.70;
	inline constexpr double LowerY=16.23;
	inline constexpr double UpperY=12.37;
	inline constexpr double Lane=.87;
	inline constexpr double Width=1.591;
	inline constexpr int Count=11;

	inline bool Passage(double X,double Y,double Z)
	{
		if (!(X>6.317 && X<12.537 && Z>=Ground-.31 && Z<Roof+.319)) { return false; }
		if (Y<14.32) { return Y>10.343 && Z>-.142; } // Not the drawing room below the roof flight.
		return Y<18.193 && Z<.417; // Not the cooling court above the lower flight.
	}

	struct Flight
	{
		const bool Lower,Outbound;
		const double Center,Near,Far,Height;
		Flight(double Y)
			:Lower(Y>=14.32),Outbound((Y>(Lower ? LowerY : UpperY))==Lower),
			Center((Lower ? LowerY : UpperY)+(Lower==Outbound ? Lane : -Lane)),
			Near(Lower ? Ground : Middle),Far(Lower ? Middle : Roof),Height((Far-Near)/(2.*Count))
		{}
		double Begin() const { return Outbound ? Near : Far; }
		double Half() const { return (Near+Far)*.5; }
		bool Tread(double X,double Y) const
		{
			return X>=First-.391 && X<=Last+.244 && std::abs(Center-Y)<.784;
		}
		double Foot(double X,double Radius) const
		{
			const double Position=Outbound ? X-First : Last-X;
			double Rise=0.;
			for (int I=0;I<Count;++I)
			{
				const double D=std::max(0.,Run*I-Position);
				if (D>Radius) { break; }
				Rise=std::max(Rise,Height*(I+1)-Radius+std::sqrt(std::max(0.,Radius*Radius-D*D)));
			}
			return (Outbound ? Near : Half())+Rise;
		}
	};

	struct Point { double X,Y,Z; };
	struct Route
	{
		Point Via[4]{};
		int Size=0;
		void Add(double X,double Y,double Z) { Via[Size++]={X,Y,Z}; }
	};

	inline Route Exit(double X,double Y,double Z)
	{
		Route Path;
		if (!Passage(X,Y,Z)) { return Path; }
		const Flight Leg(Y);
		// Before the first tread, both lanes are on the same slab.
		// A visitor crossing sideways here stays on their actual floor.
		if (X<First+.04 && std::abs(Z-Leg.Begin())>.49)
		{
			const double Deck=std::abs(Z-Leg.Near)<std::abs(Z-Leg.Far) ? Leg.Near : Leg.Far;
			Path.Add(5.826,Y,Deck);
			return Path;
		}
		if (X>Last+.036) { Path.Add(Turn,Leg.Center,Leg.Half()); }
		if (X>First) { Path.Add(First,Leg.Center,Leg.Begin()); }
		Path.Add(5.826,Leg.Center,Leg.Begin());
		// Don't stand on the strip where someone leaves the final tread.
		if (Leg.Lower && Leg.Outbound) { Path.Add(5.512,16.123,Ground); }
		else if (Leg.Begin()==Middle) { Path.Add(5.791,13.908,Middle); }
		else { Path.Add(5.828,10.533,Roof); }
		return Path;
	}
}

