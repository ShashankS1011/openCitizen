#include "SpaceWyvernFreight.h"
#include "SpaceWyvernDeckLight.h"

#include <cassert>
#include <cstdio>
#include <numeric>

using namespace wyvern::cabin;

namespace deck = wyvern::deck;

// A ceiling lamp as SpaceWyvernCabin.cpp mounts it: the first ship takes the first nine as they stand,
// the armoured one all twenty with her own gain, tint and broader cones.
static int Lamps(const bool Calm) { return Calm ? deck::Count : deck::Feet; }
static deck::Fixture Lit(const int i, const bool Calm)
{
	auto Lamp = deck::Strip[i];
	if (Calm)
	{
		Lamp.Lumens *= deck::CalmGain[i];
		Lamp.Tint = deck::CalmTint;
		if (i < deck::Pilot) { Lamp.OuterDeg = deck::CalmOuterDeg; Lamp.InnerDeg = deck::CalmInnerDeg; }
	}
	return Lamp;
}

// Direct component of the short cabin fixtures at a matte sample.
// The game adds the Lumen result, material response, shadows and the
// individually switched task lights. Those are checked in the cabin run.
static double Direct(const bool Calm, planet::Vec3d AtCm, planet::Vec3d Normal)
{
	double Out = 0.;
	for (int i = 0; i < Lamps(Calm); ++i)
	{
		const auto Lamp = Lit(i, Calm);
		const auto Gap = AtCm-Lamp.At;
		const double D = planet::length(Gap);
		if (D > Lamp.ReachCm || D <= .01) { continue; }
		const auto Direction = Gap*(1./D);
		double C = std::max(0., -planet::dot(Direction,Normal));
		double Omega = 4.*planet::kPi;
		if (Lamp.OuterDeg > 0.f)
		{
			const double Inner = std::cos(Lamp.InnerDeg*planet::kPi/180.);
			const double Outer = std::cos(Lamp.OuterDeg*planet::kPi/180.);
			const double Axis = planet::dot(Direction,planet::normalized(Lamp.Target-Lamp.At));
			const double Edge = std::clamp((Axis-Outer)/(Inner-Outer),0.,1.);
			C *= Edge*Edge;
			Omega = 2.*planet::kPi*(1.-Outer);
		}
		const double Fade = 1.-std::pow(D/Lamp.ReachCm,4.);
		const double Tint = (Lamp.Tint.x+Lamp.Tint.y+Lamp.Tint.z)/3.;
		Out += 10000.*Lamp.Lumens*Tint*C*Fade*Fade/(Omega*D*D);
	}
	return Out;
}

int main()
{
	int Checks = 0;
	auto Require = [&Checks](const bool Condition)
	{
		assert(Condition);
		++Checks;
	};
	for (const bool Calm : {false, true})
	{
		int Spots = 0;
		double Volume = 0.;
		double Lumens = 0.;
		for (int i = 0; i < Lamps(Calm); ++i)
		{
			const auto Lamp = Lit(i, Calm);
			if (Lamp.OuterDeg > 0.f)
			{
				// Only the two low lamps behind the seats shine upwards: weak, and aft, away from the windscreen.
				if (i == deck::SeatsPort || i == deck::SeatsStbd) { Require(Lamp.Target.z>Lamp.At.z && Lamp.Target.x<Lamp.At.x-40. && Lamp.Lumens<7000.f); }
				else { Require(Lamp.Target.z<Lamp.At.z); }
				Require(Lamp.InnerDeg < Lamp.OuterDeg);
				Require(planet::length(Lamp.Target-Lamp.At)<Lamp.ReachCm);
				++Spots;
			}
			Volume += std::pow(Lamp.ReachCm,3.);
			Lumens += Lamp.Lumens;
		}
		Require(Spots == (Calm ? 18 : 7) && Lumens < (Calm ? 2750000. : 340000.));
		// Bound overlapping influence volumes, conservatively treating spots
		// as full spheres. Four 11.5 m cabin lights and one 6 m pilot before.
		Require(Volume<.08*(4.*std::pow(1150.,3.)+std::pow(600.,3.)));
		double Low = 1.e9;
		double High = 0.;
		for (double X=-650.; X<=660.; X+=5.)
		{
			for (double Y : {-50.,0.,50.})
			{
				const double Aisle = Direct(Calm,{X,Y,3.},{0.,0.,1.});
				Require(Aisle>(Calm ? 1000. : 200.) && Aisle<(Calm ? 22000. : 3350.));
				if (Y==0.)
				{
					Low=std::min(Low,Aisle);
					High=std::max(High,Aisle);
				}
			}
		}
		Require(High>Low*3. && Low>(Calm ? 1300. : 470.));
		Require(Direct(Calm,{57.3,113.4,143.2},{0.,-1.,0.})>325.);
		Require(Direct(Calm,{-403.9,-94.5,163.4},{0.,1.,0.})>1300.);
		Require(Direct(Calm,{570.,-76.,131.},{1.,0.,0.})>1400.);
		Require(Direct(Calm,{686.,0.,134.},{0.,0.,1.})>5700.);
		// Every crate in the rack shows its face.
		for (int i = 0; i < CaseCount; ++i) { Require(Direct(Calm,{ShelfX(i),-69.7,ShelfZ(i)},{0.,1.,0.})>(Calm ? 3000. : 500.)); }
	}
	// What the armoured cabin adds round the cockpit leaves the windscreen black.
	for (const int i : {deck::SeatsBack, deck::SeatsPort, deck::SeatsStbd}) { Require(Lit(i,true).Target.x < Lit(i,true).At.x-40.); }
	for (int Dry = 0; Dry <= 7; ++Dry)
	{
		for (int Cold = 0; Cold <= 7; ++Cold)
		{
			for (int Soft = 0; Soft <= 7; ++Soft)
			{
				Loading L;
				L.Include(Freight::Dry, Dry * 1000.);
				L.Include(Freight::Cold, Cold * 1000.);
				L.Include(Freight::Supply, Soft * 20.);
				L.Include(Freight::Empty, 8.);
				L.Include(Freight::Dry, -1.);
				const Tray Rack = L.Arrange(12000.);
				const double Mass = (Dry + Cold)*1000. + Soft*20.;
				const int FamiliesUsed = (Dry > 0) + (Cold > 0) + (Soft > 0);
				const int Expected = std::clamp(static_cast<int>(std::ceil(Mass / 2000.)), FamiliesUsed, CaseCount);
				Require(L.Total() == Mass);
				Require(std::count(Rack.begin(), Rack.end(), Freight::Empty) == CaseCount - Expected);
				for (int i = 0; i < Families; ++i)
				{
					const auto N = std::count(Rack.begin(), Rack.end(), static_cast<Freight>(i));
					Require((N == 0) == (L.Kg[i] == 0.));
				}
				if (Expected <= 3) { Require(Rack[3] == Freight::Empty && Rack[4] == Freight::Empty && Rack[5] == Freight::Empty); }
			}
		}
	}
	const planet::Vec3d Eye(-338., 6., 154.);
	for (int i = 0; i < CaseCount; ++i)
	{
		const auto HitCase = Reach(Eye, planet::Vec3d{ShelfX(i), -69.7, ShelfZ(i)} - Eye, 0., 0.);
		Require(HitCase.Which == Control::TrayLatch && HitCase.Bay == i);
	}
	Require(Reach(Eye, {88.8,-106.,6.2}, 0., 0.).Which == Control::Ramp);
	Require(Reach(Eye, {9.4,-111.,.8}, 0., 0.).Which == Control::Scan);
	Require(Reach(Eye, {-65.9,-100.5,9.4}, 0., 0.).Which == Control::Miss);
	Require(Reach({-110., -250., 150.}, {-151., 153., 8.}, 0., 0.).Which == Control::Miss);
	Require(Reach({DeskX,0.,154.}, {0.,113.,-61.}, 0., 1.).Which == Control::Desk);
	Require(Reach({DeskX,0.,154.}, {0.,113.,-61.}, 1., 1.).Which == Control::Tools);
	Require(Reach({DeskX,0.,154.}, {0.,90.,-82.}, 1., 1.).Which == Control::Desk);
	Require(Reach({DeskX,0.,154.}, {0.,114.,-12.}, 1., 1.).Which == Control::Miss);
	Require(DeskIsClear({DeskX,22.,88.},34.));
	Require(!DeskIsClear({DeskX,33.,88.},34.));
	Require(DeskIsClear({DeskX+96.,90.,88.},34.));
	Require(Reach({350.,0.,154.}, {1.,92.,-5.}, 1., 1.).Which == Control::Reading);
	Require(Reach({350.,0.,154.}, {1.,92.,-25.}, 1., 1.).Which == Control::Shade);
	Require(Reach({250.,0.,154.}, {0.,111.,-53.}, 1., 1.).Which == Control::Miss);
	Require(Reach({250.,0.,154.}, {0.,111.,-53.}, 1., 0.).Which == Control::Shade);
	Require(Reach({250.,0.,154.}, {-47.,91.,-136.}, 1., 0.).Which == Control::Drawer);
	for (int i = 0; i<DrawerCount; ++i)
	{
		const auto Front = DrawerCentre(i,0.);
		const auto Handle = Reach({Front.x,-5.,164.},{0.,96.,-145.7},1.,1.);
		Require(Handle.Which == Control::Drawer && Handle.Bay == i);
		Require(DrawerIsClear(i,{Front.x,-5.,96.},34.));
		Require(!DrawerIsClear(i,{Front.x,46.8,96.},34.));
		Require(!DrawerIsClear(i,{Front.x+52.,46.8,96.},34.));
		Require(DrawerIsClear(i,{Front.x+81.,65.,96.},34.));
		Require(DrawerIsClear(i,{Front.x,0.,96.},40.));
		for (int Hz : {20,30,48,60,90,144})
		{
			Motion Slide{true,0.};
			double Last = Front.y;
			for (int j=0; j<2*Hz; ++j)
			{
				if (j==Hz)
				{
					Require(Slide.Fraction == 1. && std::abs(Last - 75.6) < .001);
					Slide.Open = false;
				}
				Slide.Step(1./Hz,.42);
				const auto Centre = DrawerCentre(i,Slide.Ease());
				Require(Centre.x == Front.x && Centre.z == Front.z);
				Require(Slide.Open ? Centre.y<=Last : Centre.y>=Last);
				Require(Centre.y-6.65 > 68.6 && Centre.y <= Front.y);
				Last = Centre.y;
			}
			Require(Last==95. && Slide.Fraction==0.);
		}
	}
	Motion Shade{true,0.};
	for (int i = 0; i <= 300; ++i)
	{
		const double Last = Shade.Fraction;
		if (i == 65 || i == 180) { Shade.Open = false; }
		if (i == 84) { Shade.Open = true; }
		Shade.Step(1./60., 1.33);
		Require(Shade.Fraction >= 0. && Shade.Fraction <= 1. && std::abs(Shade.Fraction - Last) < .014);
		for (int j = 1; j < LeafCount; ++j)
		{
			const auto A = ShadeCentre(j-1, Shade.Ease());
			const auto B = ShadeCentre(j, Shade.Ease());
			Require(A.z > B.z && A.z - B.z < 35.3 && A.y - B.y > 2.7);
			Require(A.z < 171. && B.z >= 65.);
		}
	}
	Require(Shade.Fraction == 0.);
	std::printf("%d Wyvern freight and cabin checks passed\n", Checks);
}
