#pragma once

#include "SpaceRefreshment.h"

// Sundial worktop coordinates in centimetres. X is the server's right, Y
// points towards the guest and Z is measured from the stone. The origin
// is the authored bartender hand target, 3.3 cm in from the inside edge.
namespace SpaceCounterService
{
	using SpaceRefreshment::EDrink;
	constexpr double Pi = 3.141592653589793;
	constexpr double PickupAt = 2.04;
	constexpr double ClearAt = 2.86;
	constexpr int Count = 3;

	struct FMark
	{
		double X = 0.;
		double Y = 0.;
		double Z = 0.;
	};

	struct FPose
	{
		bool Active = false;
		double Clock = 0.;
		double Attention = 0.;
		double Scrub = 0.;
		double Press = 0.;
		double Reach = 0.;
		double LookDown = 0.;
		double Turn = 0.;
		double Pass = -1.;
		int Choice = -1;
		FMark Cups[Count] = {};
		FMark Linen;
		FMark Fingertips;
	};

	constexpr int Index(EDrink Drink)
	{
		return Drink == EDrink::Roast ? 0 : Drink == EDrink::Spice ? 1 : Drink == EDrink::Tea ? 2 : -1;
	}

	constexpr FMark Shelf(int i) { return {10.6 + 10.9*i, 8.35, 0.}; }
	// Pass beside the raised coaster at (0, 54.6). Leave a few cm to
	// the rounded outer edge, which is 73.9 cm from the marker.
	constexpr FMark Edge = {14.4, 66.5, 0.};

	inline double Ease(double x)
	{
		x = std::clamp(x, 0., 1.);
		return x*x*(3.-2.*x);
	}

	inline double Interval(double t, double a, double b) { return Ease((t-a)/(b-a)); }
	inline double Pulse(double t, double a, double b, double c, double d)
	{
		return Interval(t,a,b)*(1.-Interval(t,c,d));
	}

	inline FMark Mix(FMark a, FMark b, double u)
	{
		return {std::lerp(a.X,b.X,u), std::lerp(a.Y,b.Y,u), std::lerp(a.Z,b.Z,u)};
	}

	// The fingers press the back of the cup, travelling with it until
	// release. A first straight push clears the other two cups. After
	// release the vessel coasts to a stop under constant friction. Match
	// velocity at both joins to keep the hand from snapping forward.
	inline FMark Pour(int i, double t)
	{
		constexpr double Start = .71, Release = 1.08, Stop = 1.88;
		constexpr double Leave = 24., Speed = 2.*(Edge.Y-Leave)/(Stop-Release);
		const FMark Home = Shelf(i);
		const double r = std::clamp((t-Start)/(Release-Start),0.,1.);
		const double s = std::clamp(t-Release,0.,Stop-Release);
		const double dy = Leave-Home.Y;
		const double y = Home.Y + dy*r*r*(3.-2.*r) + Speed*(Release-Start)*r*r*(r-1.)
			+ Speed*s*(1.-.5*s/(Stop-Release));
		return {std::lerp(Home.X, Edge.X, (y-Home.Y)/(Edge.Y-Home.Y)), y, 0.};
	}

	// The guest stands just clear of the lip and takes the cup with their
	// right hand. Walk through the movement component with a short eased
	// braking distance. A player who backs off keeps the paid drink packed.
	constexpr FMark Guest = {16.,47.,0.}; // relative to the cup
	constexpr double EndStep = 1.74;
	inline double StepAmount(double age, double remainingCm)
	{
		if (age < 0. || age >= EndStep || remainingCm <= 1.7 || remainingCm > 192.) { return 0.; }
		return Interval(age, .035, .26)*std::clamp(remainingCm/27.,0.,1.);
	}

	inline double Take(double elapsed)
	{
		return Pulse(elapsed, 1.32, PickupAt-.07, PickupAt+.045, ClearAt);
	}

	inline void Perform(FPose& out, double dt, uint32_t seed, bool visitor, int order, double elapsed)
	{
		const bool wipe = (seed & 1u) == 0u;
		const double period = wipe ? 10.46 : 12.33;
		if (!out.Active)
		{
			out.Active = true;
			out.Clock = std::fmod(.3277*(seed%197u),period);
		}
		const bool serving = order >= 0 && order < Count && elapsed >= 0. && elapsed < ClearAt;
		out.Pass = serving ? elapsed : -1.;
		out.Choice = serving ? order : -1;
		const double delta = std::clamp(dt,0.,.16);
		out.Attention = std::lerp(out.Attention,(visitor || serving) ? 1. : 0.,1.-std::exp(-delta*6.));
		out.Clock = std::fmod(out.Clock + delta*(1.-out.Attention)*(.94+.012*(seed%9u)),period);
		const double t = out.Clock;
		// The galleria polishes in ellipses. At the panorama bar the
		// second host checks each cup, then squares the folded linen.
		const double cloth = wipe ? Pulse(t,.42,1.31,5.89,6.87) : Pulse(t,6.82,7.45,8.95,9.84);
		const double inspect = wipe ? Pulse(t,7.38,7.95,8.75,9.68) : Pulse(t,.79,1.62,5.41,6.49);
		const double roll = t*(wipe ? 4.94 : 3.15);
		out.Scrub = cloth;
		out.Linen = {-19.5 + cloth*6.2*std::cos(roll), 11.8 + cloth*5.65*std::sin(roll), 1.46};
		out.Turn = .09*std::sin(roll+.43)*cloth;
		for (int i = 0; i < Count; ++i) { out.Cups[i] = Shelf(i); }

		const double check = inspect*(1.-out.Attention);
		const double sweep = wipe ? 0. : 10.9*(Interval(t,1.8,2.39)+Interval(t,3.53,4.24)-1.);
		out.Fingertips = {20.5 + check*(1.+sweep), 1.4 + check*2.05, 2.2 + check*(5.1+.51*std::sin(t*3.))};
		out.Press = check;
		out.Reach = 0.;
		out.LookDown = (.74*cloth+.82*inspect)*(1.-out.Attention);
		if (serving)
		{
			const double grasp = Pulse(elapsed,.04,.41,1.15,1.78);
			out.Reach = Pulse(elapsed,.28,1.16,1.25,1.94);
			out.Press = std::lerp(check,1.,grasp);
			out.Cups[order] = Pour(order,elapsed);
			const FMark hand = Pour(order,std::min(elapsed,1.10));
			const FMark point{hand.X, hand.Y-4.68, 5.69};
			out.Fingertips = Mix(out.Fingertips,point,grasp);
			out.Fingertips.Z += 2.05*(std::sin(Pi*Interval(elapsed,.03,.43))
				+ std::sin(Pi*Interval(elapsed,1.14,1.79)));
			out.LookDown = .87*Pulse(elapsed,0.,.28,1.15,1.79);
		}
	}
}

