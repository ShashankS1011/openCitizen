#include "SpaceDaylight.h"
#include <cassert>
#include <cmath>
#include <algorithm>
#include <limits>

static void CheckLocalSun()
{
	using namespace SpaceDaylight;
	constexpr double Radius = 620000.;
	const auto Gain = [](double Angle, double Altitude=0.)
	{
		return SurfaceSunGain(std::sin(Angle*.017453292519943295),Altitude,Radius,true);
	};
	assert(Gain(33.73)==1. && Gain(0.)==1. && Gain(-.25)==1.);
	assert(Gain(-24.,14.)*100000.>.29 && Gain(-24.,14.)*100000.<.31);
	assert(Gain(-24.,-100.)==Gain(-24.,0.));
	assert(Gain(-5.,4000.)==1. && Gain(-5.,0.)<.01);
	assert(Gain(-90.,42000.)==1. && Gain(-90.,400000.)==1.);
	assert(SurfaceSunGain(-1.,0.,Radius,false)==1.);
	assert(SurfaceSunGain(-1.,0.,0.,true)==1.);
	assert(SurfaceSunGain(std::numeric_limits<double>::quiet_NaN(),0.,Radius,true)==1.);
	// Both the terminator and a launch through the night side should be
	// monotone, including after the sun is physically above the horizon.
	for (double Alt : {0.,30.,3000.,18000.,30000.,42000.})
	{
		double Previous = Gain(0.,Alt);
		for (int I=1; I<=9000; ++I)
		{
			const double G = Gain(-.01*I, Alt);
			assert(G<=Previous && G>.000002 && Previous/G<1.032);
			Previous = G;
		}
	}
	for (double Angle : {-2.,-10.,-24.,-89.})
	{
		double Previous = Gain(Angle);
		for (int H=1; H<43000; ++H)
		{
			const double G = Gain(Angle,H);
			assert(G>=Previous && G<=1. && (H<1000 || G/Previous<1.018));
			Previous=G;
		}
	}
	assert(MistLight(Gain(10.,0.))==1. && MistLight(Gain(-24.,42000.))==1.);
	assert(MistLight(Gain(-24.,0.))>.01 && MistLight(Gain(-24.,0.))<.02);
	assert(MistLight(Gain(-5.,0.))>MistLight(Gain(-12.,0.)));
	assert(MistLight(-.05)==0. && MistLight(1.3)==1.);
	assert(MistLight(std::numeric_limits<double>::infinity())==1.);
	assert(RefreshSun(65.,.097f,false));
	assert(RefreshSun(.11f,.097f,false));
	assert(!RefreshSun(.09701f,.097f,false));
	assert(!RefreshSun(99900.f,100000.f,false));
	assert(RefreshSun(99900.f,100000.f,true));
}

static void CheckGroundSun()
{
	using SpaceDaylight::GroundSunMinimum;
	// The sun is below global +Z's horizon in Meridian, but high above the
	// library. Walking to the steps should not rebuild the atmosphere.
	constexpr float Native=-90.f;
	constexpr double Pole=-4.289;
	const float Library=GroundSunMinimum(Native,Native,true,Pole,41.946,14.);
	assert(Library==41.946f);
	assert(GroundSunMinimum(Native,Library,true,Pole,41.888,5.75)==Library);
	assert(GroundSunMinimum(Native,Library,true,Pole,45.405,180.)==45.405f);
	const float Mos=GroundSunMinimum(Native,Library,true,3.525,53.444,1601.);
	assert(Mos==53.444f);

	// Release the override on a body change or at night. Preserve any
	// inherited minimum, including a floor above the local sunrise.
	assert(GroundSunMinimum(Native,Mos,false,-4.258,16.246,6326.)==Native);
	assert(GroundSunMinimum(Native,Library,true,Pole,-1.,0.)==Native);
	assert(GroundSunMinimum(Native,Mos,true,3.525,2.,0.)==Native);
	assert(GroundSunMinimum(8.f,Library,true,Pole,6.,0.)==8.f);
	assert(GroundSunMinimum(8.f,Library,true,Pole,std::numeric_limits<double>::quiet_NaN(),0.)==8.f);
	const float Dawn=GroundSunMinimum(Native,Native,true,Pole,.75,0.);
	assert(Dawn>Pole && Dawn<.75f);

	// Exercise the stateful ascent, measuring the effective light angle
	// after the engine takes the maximum of its polar angle and the floor.
	float Floor=Library;
	for (int Alt=18000; Alt<=42000; Alt+=100)
	{
		const float Next=GroundSunMinimum(Native,Floor,true,Pole,41.946,Alt);
		assert(Next<=Floor && Next>=Native);
		if (Alt==30000) { assert(Next>Pole && Next<Library); }
		assert(std::max(Pole,double(Floor))-std::max(Pole,double(Next))<2.);
		Floor=Next;
	}
	assert(Floor==Native);
}

int main()
{
	using namespace SpaceDaylight;
	CheckGroundSun();
	CheckLocalSun();
	// Only the enclosed hall, no undercroft, roof walk or garden.
	for (const double X : {-29.,-18.,18.,29.}) { assert(ChamberDepth(X,10.,8.)==0.); }
	for (const double Y : {-3.5,.1,31.,40.}) { assert(ChamberDepth(0.,Y,8.)==0.); }
	for (const double Z : {-2.,6.,18.9,42.}) { assert(ChamberDepth(0.,9.,Z)==0.); }
	assert(ChamberDepth(0.,9.61,7.93)==1.);
	assert(ChamberDepth(-12.,16.984,8.)==1.);
	assert(ChamberDepth(0.,24.081,9.26)==1.);
	double Prev=0.;
	for (int N=0; N<=90; ++N)
	{
		const double Next=ChamberDepth(0.,N*.1,7.91);
		assert(Next>=Prev && Next-Prev<.02);
		Prev=Next;
	}
	assert(ChamberDepth(0.,std::numeric_limits<double>::infinity(),8.)==0.);
	// The occupied assembly chamber must still read by daylight when
	// facing a portal. Night, closed walls and exterior views are unchanged.
	const auto Court=DayWindow(6.41,11.66,.967,.11*.85,1.,0.,0.);
	const auto Guarded=HallOpening(Court,1.,.11*.85,1.);
	assert(Court.FloorEV>7.1 && Court.FloorEV<7.85 && Guarded.FloorEV==Court.FloorEV);
	assert(Guarded.ShadowLift>Court.ShadowLift+.055 && Guarded.Compress>Court.Compress+.08);
	assert(HallOpening(Court,0.,.1,1.).Compress==Court.Compress);
	assert(HallOpening(Court,1.,.0,1.).ShadowLift==Court.ShadowLift);
	assert(HallOpening(Court,1.,.1,0.).Compress==Court.Compress);
	const double ClearQuay=HarbourSky(213.27,214.47,8.,0.);
	const double Overcast=HarbourSky(-349.,808.,25.,1.);
	assert(ClearQuay>1.5 && ClearQuay<1.6 && Overcast>1.8 && Overcast<1.9);
	assert(HarbourSky(0.,-2000.,40.,.4)==1. && HarbourSky(5320.,1240.,268.,.8)==1.);
	assert(HarbourSky(-260.,840.,1851.,.1)==1. && HarbourSky(-260.,840.,-1980.,.2)==1.);
	assert(SkyGain(Overcast,0.,20.,true)==1.);
	assert(HarbourSky(0.,std::numeric_limits<double>::infinity(),0.,1.)==1.);
	for (int I=0; I<6200; ++I)
	{
		const auto Step=HarbourSky(I,310.,I*.31,.84)-HarbourSky(I+1.,310.,(I+1.)*.31,.84);
		assert(Step>=0. && Step<.002);
	}
	// A bright intersection with the library across the street. Midday
	// sidewalks stay on the same exposure. A room, a portrait and night
	// retain their original contrast.
	assert(FacadeContrast(.465,0.,0.,0.,1.,.872)==.585);
	assert(FacadeContrast(.465,0.,0.,0.,1.,.37)==.37);
	assert(FacadeContrast(.465,1.,0.,0.,1.,.87)==.87);
	assert(FacadeContrast(.465,0.,.6,0.,1.,.87)==.87);
	assert(FacadeContrast(.465,0.,0.,.5,1.,.87)==.87);
	assert(FacadeContrast(.465,0.,0.,0.,0.,.87)==.87);
	assert(FacadeContrast(.00,0.,0.,0.,1.,1.)==1.);
	assert(SkyGain(2.,1.,12.,true)==2. && SkyGain(1.,1.,12.,true)==1.);
	assert(SkyGain(2.,1.,7800.,true)==1.5 && SkyGain(2.,1.,12000.,true)==1.);
	assert(SkyGain(2.,0.,12.,true)==1. && SkyGain(2.,1.,12.,false)==1.);
	assert(SkyGain(std::numeric_limits<double>::infinity(),1.,12.,true)==1.);
	// The port of Mos Karris sits 1.6 km above Kharis datum. Neither
	// nearby high flight nor a peak in the wilderness is a shop front.
	assert(NearStreet(1617.,true,16.));
	assert(!NearStreet(1617.,false,16.));
	assert(!NearStreet(2210.,true,609.));
	assert(NearStreet(215.,false,215.));
	assert(StreetWeight(1200.,true)==1. && StreetWeight(1800.,true)==0.);
	assert(StreetWeight(1500.,true)==.5 && StreetWeight(5975.,false)==.5);
	assert(StreetWeight(5550.,false)==1. && StreetWeight(6400.,false)==0.);
	const auto Avenue=FrontMeter(.54,.01,0.,1.,0.,0.,11.82,6.2,.08);
	assert(Avenue.LowerEV==0. && Avenue.ShadowLift>.23);
	const auto Sign=FrontMeter(.96,.01,0.,1.,0.,0.,11.82,6.2,.97);
	assert(Sign.LowerEV>1.2);
	const auto Booth=FrontMeter(1.,.55,0.,1.,0.,0.,10.2,6.2);
	assert(Booth.LowerEV>1. && Booth.ShadowLift>.27);
	for (const auto Guard : {
		FrontMeter(0.,.03,0.,1.,0.,0.,11.7,6.2), FrontMeter(1.,.9,0.,1.,0.,0.,8.,6.2),
		FrontMeter(1.,.1,0.,1.,0.,.55,12.,6.2), FrontMeter(1.,.1,0.,0.,0.,0.,4.,6.2)})
	{
		assert(Guard.LowerEV==0. && Guard.ShadowLift==0.);
	}
	assert(FrontMeter(1.,.1,.33,1.,0.,0.,11.,6.2).LowerEV==0.);
	assert(FrontMeter(.53,.1,.0,1.,0.,0.,11.,6.2).LowerEV==0.);
	assert(FrontMeter(.53,.1,.0,1.,0.,0.,11.,6.2).ShadowLift>.2);
	for (double Room: {0.,.12,.34,.54,.69,.83,1.})
	{
		FrontReading Last{};
		for (int I=0;I<=1000;++I)
		{
			const auto S=FrontMeter(.001*I,Room,0.,1.,0.,0.,6.9,6.2);
			assert(S.ShadowLift>=Last.ShadowLift && S.LowerEV>=Last.LowerEV);
			assert(S.ShadowLift-Last.ShadowLift<.001 && S.LowerEV-Last.LowerEV<.007);
			assert(S.ShadowLift<=.295 && 6.9-S.LowerEV>=6.2);
			Last=S;
		}
	}
	const double Market=StreetFace(.961,.949,.90,238.);
	assert(Market>.54 && Market<=.56);
	assert(StreetFace(.48,1.,1.,100.)==0.);
	assert(StreetFace(1.,.71,1.,133.)==0.);
	assert(StreetFace(1.,.97,-.1,160.)==0.);
	assert(StreetFace(1.,1.,1.,480.)==0.);
	const double DaylightLift=MinEV(12.4,6.2,.02,1.,Market)-MinEV(12.4,6.2,.02,1.,0.);
	assert(DaylightLift>.60 && DaylightLift<.78);
	for (int Hz : {15,24,30,48,60,120,240})
	{
		double Reading=0.;
		for (int I=0; I<Hz; ++I)
		{
			Reading=SettleStreetFace(Reading,Market,1./Hz);
			if (I+1<=Hz/10) { assert(Reading<.13); }
		}
		assert(std::abs(Reading-Market*(1.-std::exp(-2.58)))<1.e-8);
		assert(Reading>.49 && Reading<Market);
		for (int I=0; I<Hz; ++I) { Reading=SettleStreetFace(Reading,0.,1./Hz); }
		assert(Reading<.008 && Reading>0.);
	}
	for (int I=0; I<500; ++I)
	{
		assert(StreetFace(.86,.945,.8,I)>=StreetFace(.86,.945,.8,I+1));
		assert(StreetFace(1.,I*.002,.8,208.)<=StreetFace(1.,(I+1)*.002,.8,208.));
	}
	for (int I=0; I<=20; ++I)
	{
		const double Enclosed=I/20.;
		for (double Day : {0., .5, 1.})
		{
			for (double Key : {0.,.3,1.})
			{
				const double Outdoor=Day*11.4+1.;
				const double Floor=MinEV(Outdoor,6.2,Enclosed,Day,Key);
				double Last=Floor;
				for (int V=0; V<101; ++V)
				{
					const double Window = V*.01;
					const auto Main=DayWindow(Floor,Outdoor,Enclosed,Window,Day,0.,Key);
					assert(std::isfinite(Main.FloorEV));
					assert(Main.FloorEV>=Last-1.e-6 && Main.FloorEV<=15.55);
					assert(Main.Bias<=0. && Main.Bias>=-.41);
					assert(Main.Compress>=0. && Main.Compress<=.152);
					assert(Main.ShadowLift<=.082);
					Last=Main.FloorEV;
					if (V<=3 || I<3 || !Day)
					{
						assert(Main.Bias==0. && Main.FloorEV==Floor);
					}
					const auto Wet=DayWindow(Floor,Outdoor,Enclosed,Window,Day,.8,Key);
					const auto Face=DayWindow(Floor,Outdoor,Enclosed,Window,Day,0.,1.);
					assert(Wet.FloorEV<=Main.FloorEV && Face.FloorEV<=Main.FloorEV);
				}
			}
		}
	}
	// Geometry of the dawn pass over Arden and sunlit rift over Kharis.
	// Range is measured above the reference ellipsoid. The detailed
	// world must own the entire atmospheric pass and full-disc poses.
	for (const double R : {150000.,174000.,210000.,380000.,510000.,640000.})
	{
		assert(TerrainRangeM(R,false)>R*2.43);
		assert(TerrainRangeM(R,true)>TerrainRangeM(R,false));
		assert(TerrainRangeM(R,true)+R<8400000.);
		assert(R/(TerrainRangeM(R,false)+R)<.10);
	}
	const double Kharis=.791/std::hypot(1.,.791);
	const double Arden=.817/std::hypot(1.,.817);
	assert(LimbMeter(117000.,640000.,Arden,.023,.687)>.96);
	assert(LimbMeter(141000.,380000.,Kharis,.59,-.20)>.83);
	assert(LimbMeter(141000.,380000.,Kharis,-.82,.15)==0.);
	assert(LimbMeter(141000.,380000.,-.32,.59,.2)==0.);
	assert(LimbMeter(17000.,640000.,Arden,.7,.12)==0.);
	assert(LimbMeter(141000.,0.,Kharis,.59,.2)==0.);
	assert(LimbMeter(1280000.,640000.,1.,.7,.12)==0.);
	assert(LimbMeter(360000.,640000.,.965,.55,.1)<.036);
	for (const double Radius : {380000.,640000.,1900000.})
	{
		for (double Alt=0.; Alt<Radius*1.38; Alt+=9917.)
		{
			double Last=0.;
			for (int I=-1000; I<=1000; ++I)
			{
				const double Cos=.001*I;
				const double Value=LimbMeter(Alt,Radius,Cos,.75,-.75*Cos);
				assert(Value>=0. && Value<=1.);
				assert(std::abs(Value-Last)<.019);
				Last=Value;
			}
		}
	}
	assert(CabinPane(1.,9000.)==0.);
	assert(CabinPane(0.,195000.)==0.);
	assert(CabinPane(-1.,195000.)==0.);
	assert(CabinPane(.91,195000.)==1.);
	assert(CabinFloor(6.2,1.)==11.84);
	assert(CabinFloor(13.4,1.)==13.4);
	for (int i=0;i<1000;++i)
	{
		const double dot=.001*i;
		const double a=CabinPane(dot,241230.);
		const double b=CabinPane(dot+.001,241230.);
		assert(0.<=a && a<=b && b<=1.);
		assert(CabinFloor(6.2,b)-CabinFloor(6.2,a)<.018);
	}
	const double Arcade=Enclosure(true,true,6,8);
	const double Floor=MinEV(12.2,6.2,Arcade,1.,0.);
	const auto Open=DayWindow(Floor,12.2,Arcade,.58,1.,0.,0.);
	assert(Open.FloorEV>Floor+1. && Open.FloorEV<12.2 && Open.Compress>.11);
}
