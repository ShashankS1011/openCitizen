#pragma once

#include "SpaceCanopyWeather.h"
#include "SpaceLiftWake.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::finish
{
	struct Exposure
	{
		canopy::Conditions Air;
		lift::Medium Ground = lift::Medium::None;
		double Downwash = 0.;
		double Heat = 0.;
	};

	// Fractions of a representative patch of exterior paint. The material
	// distributes these amounts over small ledges, rivulets and hot edges.
	// These are transient visual properties of this vessel, not damage.
	struct Surface
	{
		double Water = 0.;
		double Dust = 0.;
		double Snow = 0.;
		double Heat = 0.;

		void Tick(const double Dt, const Exposure& In)
		{
			if (!(Dt > 0.) || !std::isfinite(Dt)) { return; }
			const double Seconds = std::min(.4,Dt);
			const auto Sat = [](double X) { return std::clamp(X,0.,1.); };
			const auto Settle = [Seconds](double Old, double Deposit, double Loss)
			{
				// Exact solution for a fixed interval, with slower accumulation
				// on material that is already covered.
				const double Rate = Deposit+Loss;
				if (Rate<1.e-9) { return Old; }
				return Old+(Deposit/Rate-Old)*(1.-std::exp(-Seconds*Rate));
			};
			const auto& Air = In.Air;
			const double Column = Sat(Air.Column);
			const double Falling = Air.Covered || Column<.0001 ? 0. : Sat(Air.Shower);
			const double Frozen = Falling*Sat(Air.Solid);
			double Rain = Falling-Frozen;
			double Flakes = Frozen*Sat(Air.Vertical.z);
			double Sediment = 0.;
			const double Wash = Sat(In.Downwash);
			using Kind = lift::Medium;
			switch (In.Ground)
			{
			case Kind::Sand: Sediment = .61*Wash; break;
			case Kind::Silt: Sediment = .36*Wash; break;
			case Kind::Rock: Sediment = .22*Wash; break;
			case Kind::Spray: Rain += .72*Wash; break;
			case Kind::Snow: Flakes += .28*Wash; break;
			default: break;
			}
			const double Pressure = Sat(Column*planet::dot(Air.Wind,Air.Wind)/15900.);
			const double Burn = Sat(In.Heat);
			const double Vacuum = 1.-Sat(Column*19.);
			Heat = Settle(Heat,.285*Burn,.007+.18*Rain);
			const double Thaw = .47*Rain+1.79*Burn;
			Water = Settle(Water,.83*Rain+.45*Thaw*Snow,
				.033+.88*Pressure+2.18*Burn+.53*Vacuum+.364*Flakes);
			Snow = Settle(Snow,.271*Flakes,.005+1.04*Pressure+Thaw+.195*Vacuum+.27*(1.-Sat(Air.Vertical.z)));
			Dust = Settle(Dust,Sediment*(1.-.84*Sat(Rain)),
				.58*Rain+.054*Water+.018*Pressure+.015*Flakes);
		}
	};
}

