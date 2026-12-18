#include "SpaceFieldSurvey.h"

#include <cstdio>
#include <cstdlib>
#include <limits>

namespace
{
	using namespace spaceflight;
	using namespace spaceflight::field;

	int Checks = 0;
	void Require(bool Good, const char* Why)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"Field survey: %s\n",Why); std::abort(); }
	}

	void Planes()
	{
		for (int I=-90; I<=90; ++I)
		{
			const double Angle = I*.1;
			const double Grade = std::tan(Angle*planet::kPi/180.);
			for (int J=0; J<36; ++J)
			{
				const double Bearing = J*planet::kPi/18.;
				const auto Map = Measure([&](double X, double Y)
				{
					return Surface{-110. + Grade*(X*std::cos(Bearing)+Y*std::sin(Bearing))};
				});
				Require(Map.Live, "surface measured below datum");
				Require(std::abs(Map.SlopeDeg-std::abs(Angle))<1.e-8,"grade independent of approach bearing");
				if (std::abs(Angle)>6.35)
				{
					Require(Map.Site == Status::Slope, "steep approach");
					Require(!Map.Clear(Nose) && !Map.Clear(Port) && !Map.Clear(Starboard), "highlight bad contacts");
				}
				else
				{
					Require(!Map.Blocked() && std::abs(Map.ToeM)<.0001, "all three shoes and ramp agree on a plane");
					for (int K=0; K<Points; ++K) { Require(Map.Clear(K), "no false contact"); }
				}
			}
		}
	}

	Survey PointObstacle(int I, Surface Rise)
	{
		return Measure([&](double X, double Y)
		{
			return Sounding[I].x==X && Sounding[I].y==Y ? Rise : Surface{};
		});
	}

	void SiteConditions()
	{
		for (int I : {Port,Starboard,Nose,Middle,Ramp,LToe,RToe})
		{
			const auto Wet = PointObstacle(I, {0.,true,false});
			Require(Wet.Blocked() && Wet.Site==Status::Water && !Wet.Clear(I),"water at foot or ramp");
		}
		for (int I : {Bow,LFore,RFore,LWing,RWing,LEngine,REngine,LBelly,RBelly,Middle})
		{
			const auto Stone = PointObstacle(I, {1.45,false,true});
			Require(Stone.Site==Status::Rock && !Stone.Clear(I),"obstruction under hull");
		}
		for (int I : {Ramp,LToe,RToe})
		{
			for (double Step : {-1.,1.})
			{
				const auto Lip = PointObstacle(I, {Step,false,false});
				Require(Lip.Site==Status::RampGap && !Lip.Clear(Ramp),"ramp edge or twist");
			}
		}
		const auto Bridge = PointObstacle(Nose, {.41,false,true});
		Require(Bridge.Site==Status::Broken, "partial deck under leg");
		const auto Deck = Measure([](double,double) { return Surface{30.,false,true}; });
		Require(!Deck.Blocked() && Deck.Solid, "unbroken deck");
		const auto Invalid = PointObstacle(Ramp, {std::numeric_limits<double>::quiet_NaN(),false,false});
		Require(!Invalid.Live, "missing reading never shown");
	}

	void Motion()
	{
		auto Data = Measure([](double,double) { return Surface{.0}; });
		Data.Move({},.0,.0,false,false);
		Require(Data.Message==Status::Gear,"legs travelling");
		Data.Move({1.6,1.6,-.7},.0,.0,true,false);
		Require(Data.Message==Status::Drift,"diagonal drift");
		Data.Move({.0,.0,-4.4},.0,.0,true,false);
		Require(Data.Message==Status::Sink,"sink rate");
		Data.Move({},.128,.105,true,false);
		Require(Data.Message==Status::Level,"pitch and roll");
		Data.Move({},.0,.0,true,false);
		Require(Data.Message==Status::Clear,"steady hover");
		Data.Move({},.0,.0,true,true);
		Require(Data.Message==Status::Down,"landed");
		Data=PointObstacle(Ramp,{-.7,false,false});
		Data.Move({3.,3.,-.3},.0,.0,true,true);
		Require(Data.Message==Status::RampGap,"site risk persists after touchdown");
		Require(Needed(28.,14.,-5.,true,false,false,.0),"manual approach");
		Require(Needed(.0,.0,.0,true,false,true,4.),"landing confirmation");
		Require(!Needed(.0,.0,.0,true,false,true,6.),"release to STS");
		Require(!Needed(4.,11.,8.,true,false,false,.0),"departure");
		Require(!Needed(12.,4.,-2.,true,true,false,.0),"prepared berth");
		Require(!Needed(71.,34.,-.2,true,false,false,.0),"fast overflight");
		Require(!Needed(71.,8.,-.2,false,false,false,.0),"gear up");
		Require(!Needed(222.,8.,-.2,true,false,false,.0),"out of range");
	}
}

int main()
{
	Planes();
	SiteConditions();
	Motion();
	std::printf("Field survey %d checks\n",Checks);
}
