#include "SpacePanelTouch.h"
#include "SpacePanelAim.h"
#include <cassert>
#include <cstdio>
#include <limits>

using namespace SpacePanelTouch;

int main()
{
	for (int Floors=1; Floors<=32; ++Floors)
	for (int Here=-1; Here<=Floors; ++Here)
	for (int Current=0; Current<Floors; ++Current)
	for (bool Moving : {false, true})
	{
		const bool Valid=Here>=0 && Here<Floors;
		const int Call=SpacePanelAim::CallTarget(Floors,Here,Current,Moving,true);
		const int Shared=SpacePanelAim::CallTarget(Floors,Here,Current,Moving,false);
		assert(Call==(Valid && !Moving && Current!=Here ? Here : -1));
		assert(Shared>=0 && Shared<Floors);
		if (!Valid) { assert(Shared==0); }
		else if (Moving || Here!=Current || Floors==1) { assert(Shared==Here); }
		else { assert(Shared==(Here+1==Floors ? 0 : Here+1)); }
	}
	static_assert(SpacePanelAim::CallTarget(0,0,0,false,false)==-1);
	// PublicPlaces Wellhouse, four levels. A 265 cm shaft clamps the
	// 220 cm opening to 82% of its width. Check the full shutter sweep,
	// brass crossbars, upper sign, wooden post and both standing spaces.
	using FPlate=SpacePanelAim::FWellhouseLanding;
	constexpr double Inside=FPlate::Across-.5*FPlate::Width-FPlate::Border;
	constexpr double Outside=FPlate::Across+.5*FPlate::Width+FPlate::Border;
	constexpr double Back=FPlate::Out-FPlate::Lip-FPlate::Depth;
	static_assert(Inside>109.5 && Outside<148.3);
	static_assert(Back<151.3 && FPlate::Out-FPlate::Lip>158.05);
	static_assert(Back>121.9+22.+4.5);
	static_assert(FPlate::Height+.5*FPlate::Tall+FPlate::Border<242.6-3.3);
	static_assert(FPlate::Height-.5*FPlate::Tall-FPlate::Border>14.4+3.3);
	static_assert(242.3+FPlate::Across-25.+34.<397.5); // lobby wall
	static_assert(68.9+8.+34.<121.9-3.5); // inside the car
	for (int I=0; I<=100; ++I)
	{
		const double Alpha=I*.01;
		const double Half=265.*.82*.5-1.5;
		const double Width=Half*(1.-.89*Alpha);
		const double Centre=Half-.5*Width+8.*Alpha;
		assert(Centre+.5*Width<Inside);
	}
	// Actual targets and the standing take's shoulder offsets. Repeat
	// with small errors in reticle alignment and the idle weight shift.
	for (const bool Cabin : {false,true})
	for (double Side=-2.; Side<=2.; Side+=.5)
	for (double Height=-2.; Height<=2.; Height+=.5)
	{
		const double X=53., Y=Cabin ? -17.6 : 25.+.07*FPlate::Width;
		const double Z=138.+(Cabin ? .196*62. : -.114*FPlate::Tall);
		const double Yaw=std::atan2(Y,X);
		double Best=1.e6;
		bool UsedRight=false;
		for (const bool Right : {true,false})
		{
			const double Forward=Right ? -1. : 1., Across=Right ? 12.7 : -12.6;
			const FArm Arm{{X-Forward*std::cos(Yaw)+Across*std::sin(Yaw),
				Y-Forward*std::sin(Yaw)-Across*std::cos(Yaw)+Side,Z-135.+Height},54.,1.};
			const auto Prepare=Fit(Arm,{.5,.5,1.,0.,0.,Right});
			const auto Press=Fit(Arm,{.5,.5,1.,1.,1.,Right});
			if (Prepare.CanTouch() && Press.CanTouch() && Press.Cost<Best)
			{
				Best=Press.Cost;
				UsedRight=Right;
			}
		}
		assert(Best<1.e5 && UsedRight!=Cabin);
	}
	double Worst = 0., Minimum = 100.;
	int Eligible = 0;
	for (const bool Right : {true,false})
	{
		const FSample Ready{.5,.6,1.,0.,0.,Right}, Press{.5,.6,1.,1.,1.,Right};
		// Include the reach boundary, different body proportions and keys
		// on both sides of the shoulder, at chest and eye heights.
		for (double X=31.; X<78.; X+=1.)
		for (double Y=-38.; Y<=38.; Y+=2.)
		for (double Z=-38.; Z<=32.; Z+=2.)
		for (double Size : {.90,1.,1.10})
		{
			const FArm Arm{{X,Y,Z},54.*Size,Size};
			const FFit Contact = Fit(Arm,Press);
			if (!Contact.CanTouch() || !Fit(Arm,Ready).CanTouch()) { continue; }
			++Eligible;
			for (int N=0; N<=10; ++N)
			{
				const FSample Pose{.5,.6,1.,N*.1,N==10 ? 1. : 0.,Right};
				const FFit Plan = Fit(Arm,Pose);
				assert(Plan.Distance < Arm.Length*.97 && Plan.Distance > 11.);
				assert(Plan.ToWrist.X > 8. && std::abs(Plan.Skin)<.15);
				Worst = std::max(Worst,Plan.Distance/Arm.Length);
				Minimum = std::min(Minimum,Plan.Distance);
			}
		}
		assert(!Fit({{153.,0.,-4.},54.,1.},Press).CanTouch());
		assert(!Fit({{-60.,0.,-4.},54.,1.},Press).CanTouch());
		assert(!Fit({{51.,47.,2.},54.,1.},Press).CanTouch());
		assert(!Fit({{51.,1.,53.},54.,1.},Press).CanTouch());
		assert(Fit({{53.,0.,-3.},54.,1.},Press).CanTouch());
	}

	for (double Hz : {12., 19., 24., 30., 60., 120., 240.})
	for (const bool Right : {true,false})
	for (int Trigger=0; Trigger<24; ++Trigger)
	{
		FStroke Stroke;
		assert(!Stroke.Active() && Stroke.Sample().Weight==0.);
		Stroke.Begin(Right,.29,.43);
		Stroke.Tick(std::numeric_limits<double>::quiet_NaN());
		assert(Stroke.Age==0.);
		bool Repeat = false, First = false, Last = false;
		double Elapsed = 0.;
		for (int Frame=1; Stroke.Active(); ++Frame)
		{
			assert(Frame<550);
			if (!Repeat && Elapsed>=Trigger*.024)
			{
				Stroke.Again(.48,.26);
				Stroke.Again(.61,.59);
				Repeat=true;
			}
			const double Dt = Frame==7 ? .175 : 1./Hz;
			Elapsed+=std::min(.075,Dt);
			Stroke.Tick(Dt);
			const auto Cue = Stroke.Sample();
			assert(Cue.Right==Right && Cue.Weight>=0. && Cue.Weight<=1.);
			assert(Cue.Reach>=0. && Cue.Reach<=1. && Cue.Press>=0. && Cue.Press<=1.);
			if (Cue.Press>.84)
			{
				assert(Cue.Weight>.99 && Cue.Reach>.99);
				First |= std::abs(Cue.U-.29)<.001 && std::abs(Cue.V-.43)<.001;
				Last |= std::abs(Cue.U-.61)<.001 && std::abs(Cue.V-.59)<.001;
			}
			if (Frame%4==2)
			{
				auto Interrupted=Stroke;
				Interrupted.Withdraw();
				auto Before=Cue.Weight;
				for (int I=0; I<60; ++I)
				{
					Interrupted.Tick(1./Hz);
					const auto During=Interrupted.Sample();
					assert(During.Weight<=Before+1.e-8);
					Before=During.Weight;
				}
				assert(!Interrupted.Active() && Interrupted.Sample().Weight==0.);
			}
		}
		assert(Repeat && First && Last && Stroke.Sample().Weight==0.);
	}
	assert(Eligible>210000);
	std::printf("Panel touch %d reachable targets, %.3f peak reach fraction, %.2f cm shortest span\n",
		Eligible,Worst,Minimum);
}
