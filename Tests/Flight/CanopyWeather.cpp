#include "SpaceCanopyWeather.h"
#include "SpaceWyvernHelm.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace spaceflight::canopy;

namespace
{
	int Tests = 0;
	void Check(bool Good)
	{
		assert(Good);
		++Tests;
	}

	void Advance(Pane& Glass, const Conditions& Air, int Seconds, int Hz)
	{
		for (int I=0; I<Seconds*Hz; ++I)
		{
			Glass.Tick(1./Hz,Air);
			for (double A : {Glass.Water,Glass.Rime,Glass.Impact,Glass.Heat})
			{
				Check(A>=0. && A<=1.);
			}
			Check(length(Glass.Flow)<1.55);
			for (double M : {Glass.Track.x,Glass.Track.y,Glass.Track.z})
			{
				Check(M>=0. && M<Pane::RepeatM);
			}
		}
	}

	double Delta(double A,double B)
	{
		return std::remainder(A-B,Pane::RepeatM);
	}

	void WindshieldControls(int Hz)
	{
		namespace H = wyvern::helm;
		for (const auto Key : {H::Tint,H::Demist})
		{
			for (const bool Repeat : {false,true})
			{
				const double Total=H::WindowStroke::Duration(Key);
				double Remaining=Total-(Repeat ? .094 : 0.);
				double Fraction=0.;
				double Peak=0.;
				int Changes=0;
				while (Remaining>0.)
				{
					const double Previous = Remaining;
					Remaining = std::max(0.,Remaining-1./Hz);
					const double Travel=H::PressCm(Key,Remaining);
					const double T=Total-Remaining;
					const double Dial=H::WindowStroke::Fraction(Remaining);
					Check(Travel>=0. && Travel<=.42001);
					Check(Dial>=Fraction && Dial<=1.);
					Check(std::abs(H::WindowStroke::WristRoll(Remaining,-180.))<=32.);
					Fraction = Dial;
					Peak = std::max(Peak,Travel);
					if (H::WindowStroke::Closes(Key,Previous,Remaining))
					{
						Check(T>=.25 && T<=H::WindowStroke::Close(Key)+1./Hz+.0001);
						Check(Key==H::Tint ? Dial>=.56 && Travel==0. : Travel>.23);
						++Changes;
					}
				}
				Check(Changes==1);
				Check(Key==H::Tint ? Fraction==1. && Peak==0. : Peak>.32);
				Check(H::PressCm(Key,0.)==0.);
				Check(!H::WindowStroke::Closes(H::Start,Total,0.));
				Check(H::WindowStroke::Closes(Key,Total,0.));
			}
		}
	}

	void Windshield(int Hz)
	{
		SunFilter Panel;
		Conditions Air;
		Air.Powered = true;
		Air.Column = 1.;
		const auto Expose = [&](double Seconds, Vec3d Star, double Drop=0., double Cloud=0.)
		{
			const int Steps = std::max(1,static_cast<int>(std::round(Seconds*Hz)));
			for (int I=0; I<Steps; ++I)
			{
				Panel.Tick(Seconds/Steps,Air,planet::normalized(Star),Drop,Cloud);
				Check(Panel.Tint>=0. && Panel.Tint<=1. && Panel.Beam>=0. && Panel.Beam<=1.);
			}
			return Panel.Tint;
		};
		Check(Panel.Mode==FilterMode::Automatic && Panel.DialDeg()==0.);
		const Vec3d Forward{1.,0.,.21};
		const Vec3d Side{0.,1.,.4};
		Check(Expose(.24,Forward)>.73 && Panel.Tint<.75);
		Check(Expose(1.,Forward)>.998 && Panel.Beam==1.);
		Check(Expose(.24,Side)>.71);
		Check(Expose(4.,Side)<.19);
		Check(Expose(3.,Forward,0.,1.)<.3 && Panel.Beam<.07);
		Air.Covered = true;
		Check(Expose(6.,Forward)==0. && Panel.Beam==0.);
		Air.Covered = false;
		Air.Column = 0.;
		// A below-horizontal star is hidden on the ground and visible
		// above the limb in orbit. Rolling changes the horizon in local axes.
		Check(Expose(3.,{1.,0.,-.1})==0. && Panel.Beam==0.);
		Check(Expose(3.,{1.,0.,-.1},.2,1.)>.83 && Panel.Beam==1.);
		Air.Vertical = {0.,0.,-1.};
		Check(Expose(6.,Forward)==0. && Panel.Beam==0.);
		Panel.Advance();
		Check(Panel.Mode==FilterMode::Shade && Panel.DialDeg()==90.);
		Check(Expose(2.,Side)==1.);
		Air.Powered = false;
		Check(Expose(3.,Forward)==0. && Panel.Mode==FilterMode::Shade);
		Air.Powered = true;
		Check(Expose(2.,Forward)==1.);
		Air.Vertical = {0.,0.,1.};
		Panel.Advance();
		Check(Panel.Mode==FilterMode::Clear && Panel.DialDeg()==-90.);
		Check(Expose(3.,Forward)==0. && Panel.Beam==1.);
		Panel.Advance();
		Check(Panel.Mode==FilterMode::Automatic && Expose(2.,Forward)>.83);
	}

	Pane Sortie(int Hz)
	{
		Pane Glass;
		Conditions Air;
		Air.Powered = true;
		Air.Shower = Air.Column = 1.;
		Air.Covered = true;
		Advance(Glass,Air,4,Hz);
		Check(Glass.Water==0. && Glass.Impact==0.);
		Air.Covered = false;
		Advance(Glass,Air,4,Hz);
		Check(Glass.Water>.84 && Glass.Rime==0.);
		Check(Glass.Flow.y<-.1 && Glass.Impact>.75);
		Check(Glass.Track.y>Pane::RepeatM-.44);
		const double Start = Glass.Track.y;
		Air.Wind = {-132.,25.,0.};
		Advance(Glass,Air,3,Hz);
		Check(Glass.Water>.72 && Glass.Water<.79);
		Check(Glass.Flow.y>.64 && Glass.Flow.x>.14 && Glass.Flow.z<0.);
		Check(Delta(Glass.Track.y,Start)>1.77);
		Check(Glass.Track.y<2.);
		Check(Glass.Impact>.98);
		Air.Shower = 0.;
		Advance(Glass,Air,6,Hz);
		Check(Glass.Water<.04 && Glass.Impact<.001);
		Air.Shower = 1.;
		Air.Solid = 1.;
		Air.Wind = {};
		Advance(Glass,Air,8,Hz);
		Check(Glass.Rime>.84 && Glass.Water<.16 && Glass.Impact<.002);
		const double Film = Glass.Water;
		Glass.SetHeater(true,Air.Powered);
		Advance(Glass,Air,1,Hz);
		Check(Glass.Heater && Glass.Heat>.56 && Glass.Heat<.6);
		Check(Glass.Rime<.65 && Glass.Water>Film);
		Advance(Glass,Air,4,Hz);
		Check(Glass.Heater && Glass.Heat>.98);
		Check(Glass.Rime<.018 && Glass.Water<.27);
		Air.Powered = false;
		Advance(Glass,Air,14,Hz);
		Check(!Glass.Heater && Glass.Heat<.02 && Glass.Rime>.75);
		Glass.SetHeater(true,Air.Powered);
		Check(!Glass.Heater);
		Air.Powered = true;
		Air.Covered = true;
		Advance(Glass,Air,1,Hz);
		Check(!Glass.Heater && Glass.Rime>.54);
		Air.Column = 0.;
		Air.Covered = false;
		Air.Wind = {-2200.,0.,0.};
		Advance(Glass,Air,5,Hz);
		Check(Glass.Rime==0. && Glass.Water==0. && Glass.Impact<.0001);
		return Glass;
	}
}

int main()
{
	const Pane Baseline = Sortie(120);
	for (int Rate : {10,15,20,30,45,60,144,240})
	{
		WindshieldControls(Rate);
		Windshield(Rate);
		const Pane This = Sortie(Rate);
		Check(std::abs(Delta(This.Track.x,Baseline.Track.x))<.003);
		Check(std::abs(Delta(This.Track.y,Baseline.Track.y))<.012);
		Check(std::abs(Delta(This.Track.z,Baseline.Track.z))<.026);
	}
	Pane Glass;
	Conditions Air;
	Air.Column = 1.;
	Air.Shower = 1.;
	Air.Vertical = {0.,1.,0.};
	Advance(Glass,Air,4,30);
	Check(Glass.Flow.x<-.19 && std::abs(Glass.Flow.y)<.001);
	// Travel past the wrap boundary on the forward pane and both sloping
	// shoulders. The moving droplet lattice repeats every 256 metres.
	Air.Wind = {-207.,0.,0.};
	Advance(Glass,Air,690,10);
	Check(Glass.Track.y>32. && Glass.Track.y<59.);
	Air.Wind = {};
	Air.Vertical = {0.,0.,1.};
	Air.Shower = .27;
	Air.Solid = .36;
	Advance(Glass,Air,14,60);
	Check(Glass.Water>.38 && Glass.Water<.67 && Glass.Rime>.16 && Glass.Rime<.43);
	Glass.SetHeater(true,true);
	Glass.SetHeater(false,true);
	Advance(Glass,Air,1,30);
	Check(!Glass.Heater && Glass.Heat==0.);
	std::printf("Canopy passed %d checks across 10–240 Hz\n", Tests);
}
