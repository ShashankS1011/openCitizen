#pragma once

#include "SpaceFlightModel.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace spaceflight::entry
{
	// Dimensionless leading-edge thermal response. The incident heating
	// rate follows sqrt(density)*airspeed^3 with the forward projected
	// area of the bow. This deliberately has no effect on the reactor,
	// flight controls or the ship's structural rating.
	struct Thermal
	{
		double Density = 0.;
		double AirspeedMps = 0.;
		double PressureKPa = 0.;
		double Incidence = 0.; // signed wake deflection, +Z above the nose
		double Slip = 0.;      // signed wake deflection, +Y starboard
		double Flux = 0.;
		double Sheath = 0.;
		double Skin = 0.;
		double Buffet = 0.;

		static double Ramp(double Lo, double Hi, double V)
		{
			const double K = std::clamp((V-Lo)/(Hi-Lo),0.,1.);
			return K*K*(3.-2.*K);
		}

		void Step(double Dt, double LocalDensity, const Vec3d& AirVelocityMps)
		{
			Dt = MotionSeconds(Dt);
			Density = std::clamp(LocalDensity,0.,2.);
			AirspeedMps = planet::length(AirVelocityMps);
			PressureKPa = .0006125*Density*AirspeedMps*AirspeedMps;
			const double Axial = AirVelocityMps.x / std::max(1.,AirspeedMps);
			const double Projection = Ramp(.18,.93,Axial);
			const double Speed = AirspeedMps/2450.;
			Flux = std::sqrt(Density)*Speed*Speed*Speed*Projection;

			// Ionised gas follows the flow quickly. A heated ceramic edge
			// still shows after the pilot closes the throttle or exits.
			const double Gas = Ramp(.095,.995,Flux)*Ramp(1200.,2250.,AirspeedMps);
			const double Warm = Ramp(.04,1.22,Flux)*Ramp(1020.,2020.,AirspeedMps);
			const double CoolRate = .138+.16*std::sqrt(Density);
			Skin += (Warm-Skin) * (1.-std::exp(-Dt*(Warm>Skin ? .45 : CoolRate)));
			Sheath += (Gas-Sheath) * (1.-std::exp(-Dt*(Gas>Sheath ? 7.4 : 10.8)));
			if (Density<=0. || Axial<=0. || AirspeedMps<800.) { Sheath = 0.; }
			if (Skin<.0001 && Warm<=0.) { Skin = 0.; }
			if (Sheath<.0001 && Gas<=0.) { Sheath = 0.; }

			const double Follow = 1.-std::exp(-Dt*9.);
			const double Scale = -Projection/std::max(AirVelocityMps.x,550.);
			Incidence += (std::clamp(Scale*AirVelocityMps.z,-.32,.32)-Incidence)*Follow;
			Slip += (std::clamp(Scale*AirVelocityMps.y,-.32,.32)-Slip)*Follow;
			const double Angle = Ramp(.03,.32,std::abs(Incidence)+std::abs(Slip));
			Buffet = Sheath*(.24+.49*Ramp(90.,1000.,PressureKPa)+.27*Angle);
		}

		bool Visible() const { return Sheath>.012 || Skin>.045; }
	};

	// Metre-scale stations sampled from the closed Wyvern airframe.
	// Retain distinct shoulders, nacelle fronts and the clipped wingtips.
	// The nose wake stays shallow and ends forward of the windscreen.
	struct Station
	{
		double Front, Beam, Centre, HalfHeight, Wake;
	};

	inline constexpr Station Edge[] = {
		{14.09, 0.,   .279,.178, 3.24},
		{14.03, .27,  .282,.188, 3.25},
		{13.84, .50,  .295,.169, 3.16},
		{13.22, .81,  .297,.182, 3.18},
		{12.58, 1.10, .295,.171, 3.28},
		{12.19, 1.35, .291,.191, 3.38},
		{11.93, 1.50, .287,.184, 3.60},
		{11.44, 1.62, .290,.201, 3.73},
		{10.92, 1.75, .301,.180, 4.03},
		{10.28, 1.82, .373,.202, 4.33},
		{ 9.13, 1.89, .464,.220, 4.40},
		{ 8.28, 1.97, .537,.220, 4.45},
		{ 7.12, 2.11, .594,.235, 4.58},
		{ 6.22, 2.25, .698,.241, 4.88},
		{ 5.44, 2.41, .815,.284, 5.28},
		{ 4.68, 2.59, .954,.263, 5.62},
		{ 4.19, 2.76,1.258,.284, 5.86},
		{ 3.89, 2.94,1.463,.348, 6.02},
		{ 3.92, 3.17,1.531,.519, 6.53},
		{ 3.93, 3.54,1.589,.567, 6.87},
		{ 3.91, 3.84,1.610,.571, 7.12},
		{ 3.72, 4.11,1.681,.515, 7.29},
		{ 3.31, 4.35,1.640,.601, 7.37},
		{ 3.22, 4.60,1.554,.629, 7.36},
		{ 3.09, 4.85,1.412,.348, 7.21},
		{ 2.33, 5.13,1.408,.283, 6.97},
		{ 1.63, 5.36,1.589,.246, 6.79},
		{ 1.22, 5.75,1.557,.228, 6.36},
		{  .81, 6.20,1.498,.218, 6.09},
		{  .28, 6.80,1.411,.214, 5.91},
		{ -.28, 7.40,1.317,.191, 5.82},
		{ -.86, 8.00,1.225,.173, 5.74},
		{-1.43, 8.60,1.141,.158, 5.81},
		{-2.02, 9.20,1.045,.141, 6.08},
		{-2.61, 9.80, .958,.133, 6.36},
		{-3.11,10.30, .886,.155, 6.76},
		{-3.57,10.61, .844,.261, 7.19},
		{-3.91,10.83, .934,.376, 7.56},
		{-4.20,11.03,1.037,.445, 7.78},
		{-4.83,11.18,1.186,.491, 8.06},
		{-5.31,11.32,1.311,.544, 8.19}
	};

	inline constexpr double Stream[] = {
		-1.,-.731,-.502,-.319,-.203,-.121,-.077,-.047,-.024,-.009,0.,
		.009,.024,.047,.077,.121,.203,.319,.502,.731,1.
	};
	constexpr int HalfSpan = int(sizeof(Edge)/sizeof(Station))-1;
	constexpr int Sections = 2*HalfSpan+1;
	constexpr int Chords = int(sizeof(Stream)/sizeof(double));

	// Cambered leading edge and forked winglets. These sections share the
	// span stations and stream coordinates with the original wing, which
	// keeps the effect on one surface with the same draw budget.
	inline constexpr Station SweptWing[] = {
		{ 3.09, 4.85,1.529,.471, 7.21},
		{ 2.55, 5.13,1.535,.448, 6.97},
		{ 2.25, 5.36,1.491,.421, 6.79},
		{ 1.75, 5.75,1.440,.374, 6.36},
		{ 1.18, 6.20,1.385,.338, 6.09},
		{  .52, 6.80,1.307,.309, 5.91},
		{ -.09, 7.40,1.239,.284, 5.82},
		{ -.71, 8.00,1.153,.263, 5.74},
		{-1.29, 8.60,1.061,.245, 5.81},
		{-1.85, 9.20, .976,.223, 6.08},
		{-2.37, 9.80, .894,.192, 6.36},
		{-2.83,10.30, .812,.196, 6.76},
		{-3.29,10.61, .819,.465, 7.19},
		{-3.54,10.83, .811,.714, 7.56},
		{-3.99,11.03,1.138,.827, 7.78},
		{-4.57,11.18,1.241,.711, 8.06},
		{-5.31,11.32,1.311,.584, 8.19}
	};
	constexpr int FoilStart = HalfSpan+1-int(sizeof(SweptWing)/sizeof(Station));
	static_assert(SweptWing[0].Beam == Edge[FoilStart].Beam);

	// Same span coordinates, sampled at the new chines, the lip of
	// the two offset inlets and the arc of the load-bearing shoulder.
	inline constexpr Station Intake[] = {
		{ 7.12, 2.11, .557,.312, 4.58},
		{ 6.38, 2.25, .665,.466, 4.88},
		{ 5.85, 2.41, .783,.761, 5.28},
		{ 5.33, 2.59,1.077,.851, 5.62},
		{ 5.44, 2.76,1.320,.654, 5.86},
		{ 5.46, 2.94,1.333,.704, 6.02},
		{ 5.42, 3.17,1.344,.734, 6.53},
		{ 5.32, 3.54,1.349,.756, 6.87},
		{ 5.23, 3.84,1.337,.761, 7.12},
		{ 5.16, 4.11,1.325,.764, 7.29},
		{ 5.10, 4.35,1.320,.760, 7.37},
		{ 5.03, 4.60,1.309,.764, 7.36},
		{ 4.91, 4.85,1.349,.657, 7.21},
		{ 3.84, 5.13,1.593,.481, 6.97},
		{ 3.42, 5.36,1.504,.471, 6.79},
		{ 2.64, 5.75,1.434,.445, 6.36},
		{ 1.78, 6.20,1.374,.383, 6.09},
		{  .78, 6.80,1.280,.319, 5.91}
	};
	constexpr int LipStart = 12;
	constexpr int LipCount = int(sizeof(Intake)/sizeof(Station));
	static_assert(Intake[0].Beam == Edge[LipStart].Beam && Intake[LipCount-1].Beam == Edge[LipStart+LipCount-1].Beam);

	constexpr const Station& Profile(int Index, bool Swept, bool WithIntakes=false)
	{
		if (WithIntakes && Index>=LipStart && Index<LipStart+LipCount) { return Intake[Index-LipStart]; }
		return Swept && Index>=FoilStart ? SweptWing[Index-FoilStart] : Edge[Index];
	}

	inline Vec3d Point(const Thermal& Heat, int Row, double U, bool Swept = false, bool WithIntakes=false)
	{
		const Station& S = Profile(std::abs(Row),Swept,WithIntakes);
		const double Side = Row<0 ? -1. : 1.;
		const double Top = U<0. ? -1. : 1.;
		const double T = std::abs(U);
		const double Curve = std::min(1.,T/.121);
		const double Angle = Curve * 1.570796326795;
		const double Tail = std::max(0.,(T-.121)/.879);
		const double Outer = Thermal::Ramp(.91,1.84,S.Beam);
		const double Tip = Thermal::Ramp(8.4,11.3,S.Beam);
		const double Reach = .025+.19*Heat.Sheath;
		const double ArcM = .85*S.HalfHeight+Reach;
		const double Aft = Tail*S.Wake;
		// Keep the split flow on its own side of the cabin while it
		// passes the heavily swept nose. The broad wakes aft of the
		// intakes can bend farther with sideslip and incidence.
		const double Bend = Aft*(.042+.47*Thermal::Ramp(1.8,3.28,S.Beam));
		const double Plume = Tail*(.07+Outer*(.74+.73*Tip))*Heat.Sheath;
		const double X = S.Front+Reach+ArcM*(std::cos(Angle)-1.)-Aft;
		const double Y = Side*(S.Beam+Outer*(.29*Reach+.34*Tail+.81*Tip*Tail))+Bend*Heat.Slip;
		// The crest aft of the inlet sits above the wing. Wrap the upper
		// sheet over this crest and the lower wake under the new keel.
		const double Contour = !WithIntakes ? 0. : Top>0.
			? .54*Thermal::Ramp(2.1,2.69,S.Beam)*(1.-Thermal::Ramp(4.32,6.33,S.Beam))*Thermal::Ramp(0.,.367,Tail)
			: .65*Thermal::Ramp(.91,1.71,S.Beam)*(1.-Thermal::Ramp(2.41,2.81,S.Beam))*Thermal::Ramp(.04,.46,Tail);
		const double Z = S.Centre+Top*((S.HalfHeight+Reach)*std::sin(Angle)+Plume+Contour)+Bend*Heat.Incidence;
		return {X,Y,Z};
	}
}
