#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <cmath>

// Cockpit and chase framing for the Wyvern. Work in ship metres so the
// offsets are stable far from the engine origin. The orbit pivots around
// the aircraft but the lens follows its projected silhouette. A high or
// broadside view otherwise aims beyond the airframe and loses a wing.
namespace wyvern::view
{
	using planet::Vec3d;

	// Support points of the exterior hull, reflected on both sides.
	// Include the deployed heat exchanger and the canted wing tips.
	// The ramp and the extended shoes have their own travel below.
	inline constexpr Vec3d Skin[] = {
		{-8.46,11.10,1.94}, {14.04,.26,.28}, {-10.72,5.96,4.47},
		{-3.76,10.82,.26}, {-7.65,10.87,.08}, {-4.79,11.07,1.90},
		{5.14,.25,2.81}, {-10.69,7.61,3.14}, {4.90,4.72,1.90},
		{-8.75,5.99,4.52}, {-10.61,6.84,4.31}, {-3.67,10.91,1.},
		{-4.50,11.19,.96}, {-11.44,1.28,1.35}, {13.85,.52,.33},
		{1.13,4.09,-.72}, {-7.67,4.97,-.31}
	};

	template<typename F>
	inline void Visit(double Gear,double Ramp,F&& Read)
	{
		for (double Sign : {-1.,1.})
		{
			for (const Vec3d& P : Skin) { Read({P.x,P.y*Sign,P.z}); }
			Read({7.9,.32*Sign,-.31-1.37*Gear});
			Read({-2.87,3.55*Sign,-.48-1.20*Gear});
			Read({-1.60,3.55*Sign,-.48-1.20*Gear});
			Read({-10.19-1.25*Ramp,1.28*Sign,-.15-1.50*Ramp});
		}
	}

	// Releasing look starts at zero angular speed. The ratio between
	// exact samples of a critically damped return avoids a snap near
	// the nose and yields the same trajectory at any frame rate.
	inline double ReturnFactor(double Time,double Dt)
	{
		constexpr double Speed = 8.75;
		const double Advance=Speed*Dt;
		return (1.+Advance/(1.+Time*Speed))*std::exp(-Advance);
	}

	inline double Settle(double Seconds)
	{
		return 1.-planet::smoothstep(-.056,.287,Seconds);
	}

	// A sweep against a raised pad can stop much closer than the radius
	// of the hull. Shortening the entire boom to that point puts the lens
	// inside the ship, and forcing the radius clips through the pad.
	// Instead, solve height against decks and roofs, keeping the bearing.
	// Solve horizontal range against a wall, keeping the height. The two
	// corrections commute at a square corner. Re-sweep each candidate.
	// All distances here are relative to the boom pivot, in local metres.
	inline Vec3d Slide(const Vec3d& Requested,const Vec3d& Contact,const Vec3d& Inward)
	{
		const double Margin=std::min(.038,-planet::dot(Inward,Contact));
		if (Margin<=0.) { return Contact; }
		const double Need=Margin+planet::dot(Inward,Contact-Requested);
		if (Need<=0.) { return Contact; }
		Vec3d Next=Requested;
		if (std::abs(Inward.z)>.71)
		{
			Next.z+=Need/Inward.z;
		}
		else
		{
			const double Radial=Requested.x*Inward.x+Requested.y*Inward.y;
			if (Radial>=-Need) { return Contact; }
			const double Scale=1.+Need/Radial;
			Next.x*=Scale;
			Next.y*=Scale;
		}
		const double Cap=planet::length(Requested);
		const double Length=planet::length(Next);
		return Length>Cap ? Next*(Cap/Length) : Next;
	}

	struct Frame
	{
		Vec3d Eye;
		Vec3d Focus;
		double Swing = 0.;
		double RetreatM = 0.;
	};

	inline Frame Solve(const Vec3d& RequestedM,const Vec3d& MiddleM,const Vec3d& LeadM,
		double BackX,double RollRad,double Degrees,double Aspect,double Gear,double Ramp)
	{
		const double Swing=planet::smoothstep(.001,.204,1.+BackX);
		const double Shape=std::clamp(Aspect,1.,3.65);
		const double HF=std::tan(std::clamp(Degrees,52.,116.)*.008726646259971647);
		// Allow for a constrained horizontal or vertical field of view.
		const double Tangent=HF*std::min(1.,Shape*9./16.);
		const double S=std::sin(RollRad);
		const double C=std::cos(RollRad);
		Frame Out{RequestedM,MiddleM+LeadM*(1.-Swing),Swing,0.};
		Vec3d F,R,U;
		const auto Axes=[&]()
		{
			F=planet::normalized(Out.Focus-RequestedM);
			const auto Right=planet::normalized(planet::cross({0.,0.,1.},F));
			R=Right*C+planet::cross(F,Right)*S;
			U=planet::cross(F,R);
		};
		Axes();
		if (Swing>0.)
		{
			double Left=1.e6,Right=-1.e6,Bottom=1.e6,Top=-1.e6;
			Visit(Gear,Ramp,[&](Vec3d P)
			{
				const auto Q=P-RequestedM;
				const double Reciprocal=1./std::max(1.,planet::dot(Q,F));
				const double X=planet::dot(Q,R)*Reciprocal;
				const double Y=planet::dot(Q,U)*Reciprocal;
				Left=std::min(Left,X);
				Right=std::max(Right,X);
				Bottom=std::min(Bottom,Y);
				Top=std::max(Top,Y);
			});
			const auto Offset=R*(Left+Right)+U*(Bottom+Top);
			Out.Focus=Out.Focus+Offset*(.41*Swing*planet::length(Out.Focus-RequestedM));
			Axes();
		}
		// Move away only enough to keep the closest extremity within
		// the lens. The real actor still sweeps for walls and deck edges.
		const double Limit=1./(.843*Tangent);
		Visit(Gear,Ramp,[&](Vec3d P)
		{
			const auto Q=P-RequestedM;
			const double Width=std::abs(planet::dot(Q,R));
			const double Height=std::abs(planet::dot(Q,U))*Shape;
			const double Extra=std::max(Width,Height)*Limit-planet::dot(Q,F);
			Out.RetreatM=std::max(Out.RetreatM,Extra);
		});
		Out.Eye=RequestedM-F*Out.RetreatM;
		return Out;
	}
}
