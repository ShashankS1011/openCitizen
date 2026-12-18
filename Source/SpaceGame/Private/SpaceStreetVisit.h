#pragma once

#include <algorithm>
#include <array>
#include <cmath>

namespace StreetVisit
{
	enum class EDesk { None, Library, Tea, Dispatch };
	enum class EUse { None, Cross, Bell, Paper, Print, Tin, Wheel, Send, Pigeon, Post };
	enum class EIssue { None, Asked, Bundle, Printing, Bound };
	enum class ELetter { Cradle, Ascending, Landed, Read };
	enum class ETea { None, Asked, Tagged, Tasted };

	inline double Smooth(double T)
	{
		T=std::clamp(T,.0,1.);
		return T*T*(3.-2.*T);
	}

	// A single visit, independent of credits, luggage and the gallery card.
	// Holding an old interaction key cannot start a second press cycle.
	struct FSession
	{
		EIssue Page=EIssue::None;
		ELetter Letter=ELetter::Cradle;
		ETea Tasting=ETea::None;
		int Bin=0, Aroma=-1;
		double Lower=0., Slide=0., Dial=0., Held=0., Show=0., Wrong=0.;
		std::array<double,3> Tins{};
		bool bOrder=false, bAddress=false, bSent=false;
		unsigned Serial=0;
		int Miss=0;

		void Clear()
		{
			const auto Old=Serial;
			*this=FSession{};
			Serial=Old+1;
		}
		void Ask(EDesk Desk)
		{
			if (Desk==EDesk::Library && Page==EIssue::None) { Page=EIssue::Asked; ++Serial; }
			if (Desk==EDesk::Tea && Tasting==ETea::None) { Tasting=ETea::Asked; ++Serial; }
			if (Desk==EDesk::Dispatch && !bOrder) { bOrder=true; ++Serial; }
		}
		bool Pickup()
		{
			if (Page!=EIssue::Asked && Page!=EIssue::None) { return false; }
			Page=EIssue::Bundle;
			++Serial;
			return true;
		}
		bool Print()
		{
			if (Page==EIssue::Bound) { Show=Show>.0 ? .0 : 17.; return true; }
			if (Page!=EIssue::Bundle) { return false; }
			Page=EIssue::Printing;
			Lower=.0;
			++Serial;
			return true;
		}
		bool Taste(int Id)
		{
			if (Id<0 || Id>=3) { return false; }
			Aroma=Id;
			Held=7.;
			if (Tasting!=ETea::Tasted) { Tasting=ETea::Tagged; }
			++Serial;
			return true;
		}
		bool Present()
		{
			if (Tasting!=ETea::Tagged) { return false; }
			Tasting=Aroma==1 ? ETea::Tasted : ETea::Asked;
			++Serial;
			return Aroma==1;
		}
		bool Turn()
		{
			if (Letter!=ELetter::Cradle || Dial>0.) { return false; }
			Bin=(Bin+1)%3;
			Dial=.51;
			Wrong=.0;
			++Serial;
			return true;
		}
		bool Launch()
		{
			if (Letter!=ELetter::Cradle || Dial>0.) { return false; }
			bOrder=true;
			if (Bin!=2)
			{
				if (Wrong<=.0) { ++Miss; }
				Wrong=1.61;
				return false;
			}
			Letter=ELetter::Ascending;
			Slide=.0;
			++Serial;
			return true;
		}
		bool Read()
		{
			if (Letter!=ELetter::Landed) { return false; }
			Letter=ELetter::Read;
			++Serial;
			return true;
		}
		bool Dispatch()
		{
			if (Letter!=ELetter::Read || bSent) { return false; }
			bSent=true;
			++Serial;
			return true;
		}
		double Depth() const
		{
			return Page==EIssue::Printing ? .27*Smooth(std::min(Lower,2.1-Lower)/.82) : .0;
		}
		double WheelAngle() const { return (Bin-Smooth(Dial/.51))*120.; }
		double HandleAngle() const { return 73.*Smooth(std::min(Slide,.941-Slide)/.37); }

		void Tick(double Dt)
		{
			if (!(Dt>0.)) { return; }
			Show=std::max(.0,Show-Dt);
			Dial=std::max(.0,Dial-Dt);
			Held=std::max(.0,Held-Dt);
			Wrong=std::max(.0,Wrong-Dt);
			for (int K=0; K<3; ++K)
			{
				const double Goal=Aroma==K && Held>.0 ? 1. : .0;
				Tins[K]=std::clamp(Goal,Tins[K]-Dt*1.97,Tins[K]+Dt*1.97);
			}
			if (Page==EIssue::Printing)
			{
				Lower+=Dt;
				if (Lower>=2.1) { Page=EIssue::Bound; Show=17.; ++Serial; }
			}
			if (Letter==ELetter::Ascending)
			{
				Slide+=Dt;
				if (Slide>=5.241) { Letter=ELetter::Landed; ++Serial; }
			}
		}
	};

	// Arc length through the two glass elbows. Rotation follows the
	// tangent throughout the bend so the seal stays inside the carrier.
	struct FCase
	{
		double Y,Z,Tilt;
	};
	inline FCase CaseAt(double Seconds)
	{
		constexpr double R=.968;
		constexpr double Arc=1.5707963267948966*R;
		constexpr double Top=7.162;
		constexpr double Length=1.523+Arc*2.+Top+1.483;
		const double T=(Seconds-.548)/4.693;
		double S=Length*Smooth(T);
		if (S<1.523) { return {5.119,1.616+S,.0}; }
		S-=1.523;
		if (S<Arc) { return {4.151+R*std::cos(S/R),3.139+R*std::sin(S/R),90.*S/Arc}; }
		S-=Arc;
		if (S<Top) { return {4.151-S,4.107,90.}; }
		S-=Top;
		if (S<Arc) { return {-3.011-R*std::sin(S/R),3.139+R*std::cos(S/R),90.+90.*S/Arc}; }
		return {-3.979,3.139-(S-Arc),180.};
	}
}
