#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <array>
#include <cmath>

// The waist-height rack holds six transfer cases from the full manifest.
// Bay numbers, front planes and hinge positions match build_wyvern_cabin.py.
// Distances are centimetres in Unreal ship space (+X forward, +Y starboard).
namespace wyvern::cabin
{
	constexpr int CaseCount = 6;
	constexpr int LeafCount = 4;
	constexpr int DrawerCount = 2;
	constexpr double ShelfX(int Bay) { return -425.4 + 87.4*(Bay%3); }
	constexpr double ShelfZ(int Bay) { return 42.7 + 50.3*(Bay/3); }

	enum class Freight : int { Dry, Cold, Supply, Empty };
	constexpr int Families = static_cast<int>(Freight::Empty);
	using Tray = std::array<Freight, CaseCount>;

	struct Loading
	{
		double Kg[Families] = {};
		void Include(const Freight Type, const double MassKg)
		{
			if (Type != Freight::Empty && std::isfinite(MassKg) && MassKg > 0.)
			{
				Kg[static_cast<int>(Type)] += MassKg;
			}
		}
		double Total() const { return Kg[0] + Kg[1] + Kg[2]; }

		// Reserve a case for each family in use. Remaining positions go to
		// the most underrepresented cargo by weight. Keep the bottom shelf
		// loaded first, heavy cases close to the middle of the rack.
		Tray Arrange(const double CapacityKg) const
		{
			Tray Result;
			Result.fill(Freight::Empty);
			const double TotalKg = Total();
			if (TotalKg <= 0.) { return Result; }
			const double Fill = CapacityKg > 0. ? std::min(TotalKg / CapacityKg, 1.) : 1.;
			const int Requested = static_cast<int>(std::ceil(Fill * CaseCount));
			const int Occupied = (Kg[0] > 0.) + (Kg[1] > 0.) + (Kg[2] > 0.);
			const int Count = std::max(Occupied, Requested);
			constexpr int Order[CaseCount] = {1, 0, 2, 4, 5, 3};
			int Assigned[Families] = {};
			for (int i = 0; i < Count; ++i)
			{
				int Winner = -1;
				double Best = -100.;
				for (int j = 0; j < Families; ++j)
				{
					if (Kg[j] == 0. || (i < Occupied && Assigned[j] > 0)) { continue; }
					const double Need = (Kg[j] / TotalKg) * Count - Assigned[j];
					if (Need > Best)
					{
						Best = Need;
						Winner = j;
					}
				}
				if (Winner >= 0)
				{
					Result[Order[i]] = static_cast<Freight>(Winner);
					++Assigned[Winner];
				}
			}
			return Result;
		}
	};

	struct Motion
	{
		bool Open = false;
		double Fraction = 0.;
		bool Step(const double Dt, const double TravelSec)
		{
			const double Last = Fraction;
			Fraction = std::clamp(Last + (Open ? 1. : -1.) * std::max(0., Dt) / TravelSec, 0., 1.);
			return Last != Fraction;
		}
		double Ease() const { return Fraction * Fraction * (3. - 2.*Fraction); }
	};

	// The bottom leaf picks up the next as each pair of catches meets.
	// No scale changes or gaps between leaves, including on a reversal.
	inline planet::Vec3d ShadeCentre(const int Leaf, const double Ease)
	{
		const double Stowed = 170.2 - 2.5*Leaf;
		const double Closed = 169. - 34.5*Leaf;
		return {255., 120.3 - 2.84*Leaf, std::min(Stowed, Closed + 97.2*Ease)};
	}

	constexpr double DeskX = 57.3;
	constexpr double DeskY = 107.2;
	constexpr double DeskZ = 72.4;
	constexpr double DrawerTravelCm = 19.4;
	constexpr planet::Vec3d DrawerCentre(const int Index, const double Ease)
	{
		return {203.+104.*Index,95.-DrawerTravelCm*Ease,18.3};
	}
	inline bool DrawerIsClear(const int Index, const planet::Vec3d& Walker, const double RadiusCm)
	{
		const auto Face = DrawerCentre(Index,1.);
		const double Dx = std::max(0.,std::abs(Walker.x-Face.x)-37.);
		const double Dy = std::max(0.,Face.y-7.-Walker.y);
		return Dx*Dx+Dy*Dy > (RadiusCm+3.)*(RadiusCm+3.);
	}
	inline bool DeskIsClear(const planet::Vec3d& Walker, const double RadiusCm)
	{
		const double Dx = std::max(0., std::abs(Walker.x - DeskX) - 42.);
		const double Dy = std::max(0., DeskY - 42. - Walker.y);
		return Dx*Dx + Dy*Dy > (RadiusCm+3.) * (RadiusCm+3.);
	}

	enum class Control : int { Miss, TrayLatch, Scan, Ramp, Desk, Tools, Reading, Shade, Drawer };
	struct Hit
	{
		Control Which = Control::Miss;
		int Bay = -1;
	};

	inline Hit Reach(const planet::Vec3d& Eye, const planet::Vec3d& Aim, const double DeskEase, const double ShadeEase)
	{
		const planet::Vec3d D = planet::normalized(Aim);
		if (std::abs(Eye.y) > 118. || Eye.z > 219. || Eye.z < 36.) { return {}; }
		const auto Hits = [&](const double X, const double Y, const double Z, const double Rx, const double Rz)
		{
			if (std::abs(D.y) < .01) { return false; }
			const double T = (Y - Eye.y) / D.y;
			return T > 0. && T < 235. && std::abs(Eye.x + T*D.x - X) <= Rx && std::abs(Eye.z + T*D.z - Z) <= Rz;
		};
		// Keep controls local to the accessible side of each bulkhead.
		if (Eye.x < -95. && Eye.x > -541. && D.y < 0.)
		{
			if (Hits(-249.2,-100.,160.2,31.,17.)) { return {Control::Ramp}; }
			if (Hits(-328.6,-105.,154.8,16.,24.)) { return {Control::Scan}; }
			for (int i = 0; i < CaseCount; ++i)
			{
				if (Hits(ShelfX(i), -69.7, ShelfZ(i), 43.4, 25.)) { return {Control::TrayLatch, i}; }
			}
		}
		if (Eye.x > -50. && Eye.x < 446.)
		{
			if (D.y > 0.)
			{
				if (Hits(350.8,93.,148.2,9.,9.6)) { return {Control::Reading}; }
				if (Hits(350.8,93.,128.6,9.,9.6)) { return {Control::Shade}; }
				for (int i=0; i<DrawerCount; ++i)
				{
					const auto Face = DrawerCentre(i,0.);
					if (Hits(Face.x,Face.y-4.,Face.z,37.,11.)) { return {Control::Drawer,i}; }
				}
				const double Bottom = ShadeCentre(LeafCount - 1, ShadeEase).z - 17.7;
				if (Hits(255.,111.,(Bottom+184.)*.5,88.,(184.-Bottom)*.5)) { return {Control::Shade}; }
			}
			// Cast against the moving slab in hinge coordinates. The reverse
			// face becomes the work surface with the desk held horizontal.
			const double Angle = 1.5707963267948966 * DeskEase;
			const double S = std::sin(Angle);
			const double C = std::cos(Angle);
			const double Plane = C*D.y + S*D.z;
			if (std::abs(Plane) > .02)
			{
				const double T = (C*(DeskY-Eye.y) + S*(DeskZ-Eye.z)) / Plane;
				const planet::Vec3d P = Eye + D*T;
				const double Elev = C*(P.z-DeskZ) - S*(P.y-DeskY);
				if (T > 0. && T < 235. && std::abs(P.x - DeskX) < 43. && Elev >= -3. && Elev <= 43.)
				{
					return {Control::Desk};
				}
			}
			if (DeskEase > .86 && D.y > 0. && Hits(DeskX,113.,93.,43.,20.)) { return {Control::Tools}; }
		}
		return {};
	}
}
