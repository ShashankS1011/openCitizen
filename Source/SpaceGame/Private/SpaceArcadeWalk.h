#pragma once

#include "SpaceArcadeAddresses.h"
#include <cmath>
#include <iterator>

namespace ArcadeWalk
{
	using namespace ArcadeRoute;
	inline constexpr int Branches[]={6422,6422,6422,6422,6422,6422,6422,6422,6422,467,6422,6422,182,136,467,10408};
	enum class EAct
	{
		Walk, Call, Lift, Transfer, Ledger, Seat, Trainer, Model, Parcel, Locker, Claim, Proof,
		Reserve, Cancel, ReturnVisit, Directions, Accept, Stamp, Mail, Deliver
	};

	// The next marker is measured at the new landing, not interpolated back
	// through the shaft or across the transit gap. Car checks the ride itself.
	inline constexpr bool Discontinuity(EAct Previous)
	{
		return Previous==EAct::Transfer || Previous==EAct::Lift;
	}

	// Release the walk modifier on long, straight stretches of boulevard.
	// Ease off in advance of the next corner. Hold walking speed by doors,
	// on approaches to the till and on both staircases.
	inline constexpr bool Boulevard(double SpanCm,double Grade,double GapCm,double HeadingCos,double Elapsed)
	{
		return SpanCm>850. && Grade>-.082 && Grade<.082 && GapCm>344. && HeadingCos>.969 && Elapsed>.46;
	}

	struct Frame
	{
		Point Origin;
		double YawDeg;

		Point InSite(Point Local) const
		{
			const double T=YawDeg*3.141592653589793/180.;
			return {Origin.X+Local.X*std::cos(T)-Local.Y*std::sin(T),
				Origin.Y+Local.X*std::sin(T)+Local.Y*std::cos(T),Origin.Z+Local.Z};
		}
	};

	// Kept independent of rendering so native tests can traverse the same
	// corners, stairs, checkout lanes and reader faces as the playable take.
	template<class Emit>
	void Plan(int Id,bool bCrew,bool bMember,Frame Hall,Frame Hotel,Emit Send)
	{
		auto Mark=[&](Point Foot,Point Aim,double Hold,const char* Tag,EAct Task=EAct::Walk,int Side=0)
		{
			Send(Foot,Aim,Hold,Tag,Task,Side);
		};
		auto Via=[&](Point A) { Mark(A,Point{},0.,""); };
		auto Look=[&](Point X,Point Y,const char* Tag,double Time=1.321) { Mark(X,Y,Time,Tag); };
		if (Id==256)
		{
			Look(Lantern[0],Lantern[1]+Point(.0,.0,2.144),"post");
			Via(Lantern[1]);
			Look(Lantern[2],{-749.6564,-109.3287,21.166},"lift_sign");
			Via(Lantern[3]);
			Via(Lantern[4]);
			Look(Lantern[5],{-744.8534,-105.0637,21.224},"orbits");
			Via(Lantern[6]); Via(Lantern[7]); Via(Lantern[8]); Via(Lantern[9]);
			Mark({-741.9688,-100.4196,18.672},{-743.8577,-100.8748,20.164},.76,"landing",EAct::Call);
			Mark({-745.3646,-101.238,18.672},{-740.3453,-100.0284,20.167},.692,"down",EAct::Lift);
			Via({-745.3646,-101.238,2.832});
			Look(Spice[0],{-732.8606,-96.0233,5.269},"spice",1.964);
			return;
		}
		if (Id==257)
		{
			Look(Spice[0],{-732.8606,-96.0233,5.269},"concourse");
			Via(Spice[1]); Via(Spice[2]);
			Look(Spice[3],{-712.6038,-94.8907,5.323},"pier");
			Via(Spice[4]); Via(Spice[5]);
			Look(Spice[6],{-685.7038,-84.6656,3.927},"departure");
			Via(Spice[7]);
			Mark(Spice[8],{-671.843,-87.973,2.772},1.155,"ferry",EAct::Transfer);
			Look(Ferry[0],{212.3654,156.1862,4.226},"landing",2.047);
			return;
		}
		if (Id==258)
		{
			Look(Ferry[0],{212.3654,156.1862,4.226},"guest");
			Look(Ferry[1],{188.3639,149.9032,4.248},"bridge");
			Via(Ferry[2]); Via(Ferry[3]); Via(Ferry[16]); Via(Ferry[17]); Via(Ferry[18]);
			Via(Ferry[31]);
			Look(Ferry[32],{185.5266,175.9897,8.896},"corner");
			Via(Crown[1]); Via(Crown[2]);
			Look(Crown[3],{174.091,210.219,8.901},"waterfront");
			Via(Crown[4]); Via(Crown[5]); Via(Crown[6]);
			Look(Crown[7],Hotel.InSite({.0,-7.121,4.38}),"hotel");
			Via(Crown[8]); Via(Crown[9]);
			Mark(Crown[10],Hotel.InSite({-.611,-.935,1.18}),1.477,"bell",EAct::Ledger);
			Look(Crown[10],Hotel.InSite({1.39,-.236,1.768}),"reception");
			return;
		}

		auto At=[&](double X,double Y,double Z=.0){return Hall.InSite({X,Y,Z});};
		auto Door=[&](){Look(At(.0,-9.8),At(.0,1.421,5.201),"arcade");};
		auto Stairs=[&](int Side)
		{
			Via(At(Side*1.35,-6.225)); Via(At(Side*1.35,-4.2));
			Via(At(Side*1.35,1.8,4.4)); Via(At(Side*1.35,3.17,4.4));
			Via(At(Side*4.348,3.362,4.4));
		};
		auto Store=[&](int Side)
		{
			Via(At(.0,-8.861));
			Look(At(Side*8.041,-9.106),At(Side*10.79,-7.246,2.414),"window");
			Via(At(Side*8.041,-4.761)); Via(At(Side*8.041,-3.338));
		};
		auto Sales=[&](EAct Task,int Side,const char* Tag)
		{
			Mark(At(Side*10.174,-3.338),At(Side*12.086,-3.338,1.601),1.383,Tag,bCrew ? Task : EAct::Walk,Side);
		};
		auto Purchase=[&](int Side)
		{
			Sales(EAct::Reserve,Side,"price");
			Mark(At(Side*10.24,-5.022),At(Side*11.18,-5.022,1.066),1.202,
				"pickup",bCrew ? EAct::Parcel : EAct::Walk,Side);
			Sales(EAct::ReturnVisit,Side,"return");
		};
		auto ToMiddle=[&](int Side)
		{
			Via(At(Side*8.041,-3.338)); Via(At(Side*8.041,-9.106)); Via(At(.0,-8.861));
		};
		auto Print=[&](int Side,bool bSecond=false)
		{
			const Point Case=At(Side*12.936,1.143,5.963);
			Via(At(Side*8.042,3.362,4.4));
			Look(At(Side*11.664,3.362,4.4),Case,bSecond ? "other_press" : "press");
			Mark(At(Side*11.664,1.143,4.4),Case,1.517,bSecond ? "second_case" : "keepsake",EAct::Proof,Side);
		};
		auto Tea=[&]()
		{
			Via(At(8.042,3.362,4.4));
			Look(At(11.566,3.362,4.4),At(10.638,6.334,5.151),"chairs");
			Mark(At(11.566,6.374,4.4),At(12.626,6.374,4.907),1.031,"tea",EAct::Seat);
			Look(At(11.566,6.374,4.4),At(10.483,6.437,5.288),"bouquet");
		};
		if (Id==259)
		{
			Look(Express[0],Hotel.InSite({.0,-6.,2.11}),"departure");
			Via(Express[1]); Via(Express[2]);
			Look(Express[3],{149.731,230.567,8.516},"uptown");
			Mark(Express[4],{149.731,230.678,7.817},1.344,"express",EAct::Transfer);
			Look(Metro[0],{493.641,1728.257,36.881},"high_line",2.057);
			Via(Metro[1]); Via(Metro[2]); Via(Metro[3]); Via(Metro[4]);
			Look(Metro[5],At(.0,-4.721,6.375),"avenue");
			Look(Metro[6],At(.0,-6.712,7.225),"front",2.118);
			for (int J=7;J<12;++J) { Via(Metro[J]); }
			Door(); Store(-1);
			Look(At(-8.041,-3.338),At(-11.986,-3.338,1.548),"atelier",2.066);
			return;
		}
		if (Id==267)
		{
			Look(Tern[18],Hotel.InSite({.0,-7.991,2.14}),"checkout");
			for (int J=17;J>0;--J)
			{
				if (J==14) { Look(Tern[J],Tern[12]+Point(.0,.0,1.62),"back_lane"); }
				else if (J==10) { Look(Tern[J],Tern[8]+Point(.0,.0,1.678),"crossing"); }
				else if (J==6)
				{
					Look(Freight[0],{435.261,1729.27,42.372},"post_office",2.06);
					Mark(Freight[1],{430.473,1727.84,37.481},1.71,"dispatch",bCrew ? EAct::Mail : EAct::Walk);
					Mark(Freight[2],{436.,1726.895,37.278},1.27,"locker",EAct::Locker);
					Via(Freight[1]);
					if (bMember)
					{
						// Walk the package receipt back up to Tern House. No
						// scene reset or inventory injection between desks.
						for (int K=6;K<18;++K) { Via(Tern[K]); }
						Mark(Tern[18],Hotel.InSite({-.611,-.935,1.18}),1.341,"baggage",EAct::Claim);
						for (int K=17;K>6;--K) { Via(Tern[K]); }
					}
					Look(Tern[J],At(.0,-5.244,6.487),"clock");
				}
				else { Via(Tern[J]); }
			}
			Door(); Store(-1);
			if (bMember) { Sales(EAct::Stamp,-1,"discount"); }
			Purchase(-1); ToMiddle(-1);
			for (int J=12;J>0;--J)
			{
				if (J==6) { Look(Metro[J],Metro[5]+Point(.0,.0,1.61),"avenue"); }
				else { Via(Metro[J]); }
			}
			Mark(Metro[0],{495.923,1716.041,35.06},1.23,"home",EAct::Transfer);
			Look(Home[0],Home[2]+Point(.0,.0,1.853),"arrival",1.876);
			for (int J=1;J<8;++J) { Via(Home[J]); }
			Look(Home[8],{135.104,251.459,8.215},"harbour");
			return;
		}

		if (Id>=268)
		{
			auto ApproachStreet=[&](const auto& Path)
			{
				const int End=int(std::size(Path))-1;
				Look(Path[0],Path[1]+Point(.0,.0,1.726),"street");
				for (int J=1;J<End;++J)
				{
					if (J==End-2) { Look(Path[J],At(.0,-4.831,6.457),"district"); }
					else { Via(Path[J]); }
				}
			};
			if (Id==268) { ApproachStreet(Gate182); }
			else if (Id==269) { ApproachStreet(Gate136); }
			else if (Id==270) { ApproachStreet(Gate467); }
			else { ApproachStreet(Gate10408); }
			const int Side=(Id==268 || Id==271) ? -1 : 1;
			Door(); Store(Side); Purchase(Side);
			if (Id==270 || Id==271)
			{
				ToMiddle(Side); Stairs(-Side);
				Print(-Side);
				Via(At(-Side*11.664,3.362,4.4)); Via(At(-Side*8.042,3.362,4.4));
				Look(At(-Side*8.042,-3.143,4.4),At(-Side*10.761,-1.512,5.321),"studio",1.871);
			}
			else
			{
				Via(At(Side*8.041,-3.338)); Via(At(Side*8.041,2.651));
				Look(At(Side*8.041,4.994),At(Side*11.072,6.876,1.265),"storeroom");
				Via(At(Side*8.041,2.651));
				Via(At(Side*4.044,2.651)); Via(At(Side*4.044,-6.716)); Via(At(.0,-8.747));
				Store(-Side); Sales(EAct::Directions,-Side,"other");
				ToMiddle(-Side); Stairs(Side);
				Print(Side);
				Via(At(Side*11.664,3.362,4.4)); Via(At(Side*8.042,3.362,4.4));
				Via(At(Side*4.348,3.362,4.4));
				Look(At(.0,3.362,4.4),At(-Side*5.5,6.831,5.972),"plate");
				Via(At(-Side*4.348,3.362,4.4)); Print(-Side,true);
			}
			return;
		}
		Look(At(.0,-11.38,-.03),At(.0,-5.31,4.15),"under_clock");
		Door();
		if (Id==260)
		{
			Store(-1);
			Sales(EAct::Reserve,-1,"hold");
			Look(At(-10.24,-5.022),At(-11.18,-5.022,1.066),"wrapped");
			Sales(EAct::Cancel,-1,"return");
			return;
		}
		if (Id==261) { Store(1); Purchase(1); return; }
		if (Id==262)
		{
			Store(-1); Sales(EAct::Reserve,-1,"price"); ToMiddle(-1);
			Via(At(.0,-9.8));
			Look(At(.0,-11.38,-.03),At(-9.811,-7.864,2.185),"outside");
			Via(At(.0,-9.8));
			Store(-1); Sales(EAct::Directions,-1,"unclaimed");
			return;
		}
		if (Id==263)
		{
			Stairs(1);
			Print(1); Via(At(11.664,3.362,4.4));
			Tea();
			return;
		}
		if (Id==266 && bCrew)
		{
			Store(-1); Sales(EAct::Accept,-1,"watchmaker"); ToMiddle(-1);
		}
		Stairs(-1);
		if (Id==265 || Id==266)
		{
			Via(At(-8.042,3.362,4.4)); Via(At(-8.042,-2.93,4.4));
			Mark(At(-10.799,-2.93,4.4),At(-10.799,-.988,5.787),1.558,"regulator",EAct::Trainer);
			Via(At(-8.042,-2.93,4.4));
			if (Id==265) { Print(-1); return; }
			Via(At(-8.042,3.362,4.4));
		}
		Via(At(-4.51,3.14,4.4));
		Look(At(-4.549,6.636,4.4),At(2.331,6.636,9.824),"ridge");
		Via(At(-3.37,6.636,4.4)); Via(At(3.37,6.636,8.5));
		Look(At(4.605,6.636,8.5),At(9.541,6.538,9.777),"rail");
		Via(At(4.605,4.484,8.5)); Via(At(9.541,4.484,8.5));
		Mark(At(9.541,5.151,8.5),At(9.541,6.292,9.585),1.466,"model",EAct::Model);
		Via(At(9.541,4.484,8.5)); Via(At(4.605,4.484,8.5));
		if (Id==264)
		{
			Via(At(4.605,1.113,8.5)); Via(At(4.605,-.41,8.5));
			Look(At(-3.69,-.41,8.5),At(7.42,-.416,10.807),"glazing");
			Look(At(-7.131,-.41,8.5),At(-9.716,2.146,9.891),"garden",1.886);
			return;
		}
		Via(At(4.605,6.636,8.5)); Via(At(3.37,6.636,8.5)); Via(At(-3.37,6.636,4.4));
		Via(At(-4.549,6.636,4.4)); Via(At(-4.51,3.14,4.4));
		Via(At(-1.35,3.17,4.4)); Via(At(-1.35,1.8,4.4)); Via(At(-1.35,-4.2)); Via(At(-1.35,-6.225));
		Via(Tern[0]);
		for (int J=1;J<18;++J)
		{
			if (J==4) { Look(Tern[J],{435.4568,1712.8084,39.052},"left"); }
			else if (J==8) { Look(Tern[J],{410.437,1740.781,39.521},"through"); }
			else if (J==14) { Look(Tern[J],Hotel.InSite({.0,-5.331,3.732}),"tern"); }
			else { Via(Tern[J]); }
		}
		Mark(Tern[18],Hotel.InSite(bCrew ? Point(.0,.111,1.551) : Point(-.611,-.935,1.18)),
			1.412,"desk",EAct::Deliver);
		Look(Tern[18],Hotel.InSite({.0,.111,1.41}),"stamp");
	}
}
