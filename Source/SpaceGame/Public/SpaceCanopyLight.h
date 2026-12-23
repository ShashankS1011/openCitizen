#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <cmath>

// Daylight that enters a flight deck through its glazing. The hull is one
// dense mesh, which leaves the indirect solution nothing to gather inside.
// A soft area source just within the windscreen stands in for the sky and
// for the sun's first bounce from the coaming, floor and suits.
namespace wyvern::canopy
{
	struct Light
	{
		double Lumens = 0.;
		planet::Vec3d Tint{1.,1.,1.};
	};

	inline double Ease(double A,double B,double X)
	{
		const double T=std::clamp((X-A)/(B-A),0.,1.);
		return T*T*(3.-2.*T);
	}

	/** Up: sine of the sun's elevation. Sun: unit direction to it in ship axes, X forward and Z up.
	 *  Air: one at the ground and zero in space. Shaded: a planet or a station stands in between. */
	inline Light Through(double Up,const planet::Vec3d& Sun,double Air,bool Shaded=false)
	{
		const double Day=Ease(-.11,.34,Up);
		const double Sky=62000.*std::clamp(Air,0.,1.)*Day;
		// The windscreen leans aft, so high and forward sunlight reaches the deck.
		const double Facing=std::max(0.,Sun.x*.52+Sun.z*.854);
		const double Lit=Air>.01 ? Ease(-.02,.09,Up) : 1.;
		const double Bounce=Shaded ? 0. : 54000.*Facing*Lit;
		const double Low=(1.-Ease(.04,.36,Up))*std::clamp(Air,0.,1.);
		Light Out;
		Out.Lumens=Sky+Bounce;
		if (Out.Lumens<1.) { Out.Lumens=0.; return Out; }
		const planet::Vec3d Blue{.70,.85,1.},Warm{1.,.93-.24*Low,.83-.44*Low};
		Out.Tint=(Blue*Sky+Warm*Bounce)*(1./(Sky+Bounce));
		return Out;
	}

	/** What sunlit ground around a parked ship sends up under it, in lux at the belly. The pad under the ship
	 *  is in its shadow, so this comes in low from all sides: a few percent of the sun and a little of the sky. */
	inline Light Belly(double Up,double Air,bool Shaded=false)
	{
		Light Out;
		const double Near=std::clamp(Air,0.,1.);
		const double Sky=1100.*Near*Ease(-.11,.34,Up);
		const double Ground=Shaded ? 0. : 6200.*std::max(0.,Up);
		Out.Lumens=Sky+Ground;
		if (Out.Lumens<1.) { Out.Lumens=0.; return Out; }
		const double Low=(1.-Ease(.04,.36,Up))*Near;
		const planet::Vec3d Blue{.80,.90,1.},Warm{1.,.95-.22*Low,.87-.42*Low};
		Out.Tint=(Blue*Sky+Warm*Ground)*(1./Out.Lumens);
		return Out;
	}

	/** The same through the open ramp in the tail. It sees the lower half of the sky and the sunlit ground behind the ship.
	 *  Open: 0 with the ramp shut, 1 with it down. */
	inline Light Doorway(double Up,const planet::Vec3d& Sun,double Air,double Open,bool Shaded=false)
	{
		Light Out;
		const double Near=std::clamp(Air,0.,1.),Gap=Ease(.04,.8,Open);
		const double Sky=31000.*Near*Ease(-.11,.34,Up)*Gap;
		const double Ground=Shaded ? 0. : 26000.*Near*std::max(0.,Up)*Gap;
		// Straight in from behind: what the deck and the walls near the sill send on.
		const double Straight=Shaded ? 0. : 52000.*std::max(0.,-Sun.x)*(Air>.01 ? Ease(-.02,.09,Up) : 1.)*Gap;
		Out.Lumens=Sky+Ground+Straight;
		if (Out.Lumens<1.) { Out.Lumens=0.; return Out; }
		const double Low=(1.-Ease(.04,.36,Up))*Near;
		const planet::Vec3d Blue{.74,.87,1.},Warm{1.,.93-.24*Low,.83-.44*Low};
		Out.Tint=(Blue*Sky+Warm*(Ground+Straight))*(1./Out.Lumens);
		return Out;
	}
}
