#pragma once

// Tern House uses the same dog-leg on all three storeys. Dimensions in
// metres, in the same frame as guesthouse/structure.py. This describes
// only the public circulation strip. The engine still tests the solid
// mesh, including walls, balustrades, each tread and the turning landing.
#include <algorithm>
#include <cmath>

namespace TernStair
{
	inline constexpr double First=6.403;
	inline constexpr double Return=8.564;
	inline constexpr double Rise=.17;
	inline constexpr double Run=.303;
	inline constexpr double Level=4.08;
	inline constexpr double Foot=3.616;
	inline constexpr double Head=7.252;
	inline constexpr double Landing=7.943;
	inline constexpr double Hall=2.482;
	inline constexpr int Count=12;

	inline bool Passage(double X,double Y,double Z)
	{
		return X>=4.926 && X<=9.695 && Y>=1.553 && Y<=8.734 && Z>=-.275 && Z<=12.537;
	}

	inline bool OnFlight(double X,double Y,double Z)
	{
		return Passage(X,Y,Z) && std::min(std::abs(First-X),std::abs(Return-X))<1.023
			&& Y>Foot-.381 && Y<Head+.321 && (X<(First+Return)*.5 ? Z<10.67 : Z>1.639);
	}

	// Expected sole height for a walking capsule on rectangular treads.
	// At the foot its rounded toe reaches the next rise well before the
	// centre crosses it. Report this independently of the ramp deviation.
	inline double Support(double X,double Y,double Z,double Radius)
	{
		const bool Inward=X<(First+Return)*.5;
		const double S=Inward ? Y-Foot : Head-Y;
		const double Ramp=std::clamp(S*Rise/Run,0.,.5*Level);
		const double Lower=Inward ? 0. : .5*Level;
		const int Storey=std::clamp(int(std::round((Z-Lower-Ramp)/Level)),0,2);
		double H=0.;
		for (int I=0; I<Count; ++I)
		{
			const double D=std::max(0.,Run*I-S);
			if (D>Radius) { break; }
			H=std::max(H,Rise*(I+1)-Radius+std::sqrt(std::max(0.,Radius*Radius-D*D)));
		}
		return Storey*Level+Lower+H;
	}

	struct Point { double X,Y,Z; };
	struct Route
	{
		Point Via[4]{};
		int Used=0;
		void Add(double X,double Y,double Z) { Via[Used++]={X,Y,Z}; }
	};

	// A failed errand must finish clear of the stair. Move to the nearest
	// unobstructed flight and walk it all the way to the public gallery.
	// The legs are consumed by the usual collision-tested pedestrian step.
	inline Route Exit(double X,double Y,double Z)
	{
		Route Path;
		if (!Passage(X,Y,Z)) { return Path; }
		const bool Inward=X<(First+Return)*.5;
		const double Axis=Inward ? First : Return;
		const double Deck=Y>Foot && (Inward ? Z<10.67 : Z>1.639) ? (Inward ? 0. : Level) + Level*std::clamp(
			std::round((Z-(Inward ? (Y-Foot) : (Head-Y))*Rise/Run-(Inward ? 0. : .5*Level))/Level),0.,2.)
			: Level*std::clamp(std::round(Z/Level),0.,3.);
		if (Y>Head+.039)
		{
			const double Mid=Deck+(Inward ? 1. : -1.)*.5*Level;
			Path.Add(Axis,Landing,Mid);
		}
		if (Y>Foot) { Path.Add(Axis,Foot,Deck); }
		if (Y>Foot-.32 || X>5.48) { Path.Add(Axis,Hall,Deck); }
		// Stand on the open gallery rather than in either room doorway.
		Path.Add(3.688,3.182,Deck);
		return Path;
	}

	// A 2.10 m flight leaves room for one person on either side. Approach
	// the nearer handrail, keeping clear of the far side and the centre.
	inline double Sidestep(double X,double FloorY,double Along,double Height,double Input,double Dt)
	{
		if (!(Dt>0. && Input>.16 && FloorY>=Foot-.55 && FloorY<=Head+.16 && Along>-.11 && Along<1.98
			&& std::abs(Height)<1.16)) { return 0.; }
		const double Delta=X-(X<(First+Return)*.5 ? First : Return);
		if (std::abs(Delta)>=.699) { return 0.; }
		const double Distance=.709-std::abs(Delta);
		return (Delta>.014 ? 1. : -1.) * std::min(1.41,Distance/std::max(.038,Dt));
	}
}
