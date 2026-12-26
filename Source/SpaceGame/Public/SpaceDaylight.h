#pragma once

#include <algorithm>
#include <cmath>

namespace SpaceDaylight
{
	// The atmosphere's reference pole may still be sunlit after the star
	// has set at the camera. Limit the energy reaching the local cloud,
	// reflection and indirect passes on the dark side. Keep transmittance
	// and the sun disk entirely in Unreal's hands while the star is visible.
	inline double SurfaceSunGain(double ToSunDotUp, double AltM, double RadiusM, bool HasAtmosphere)
	{
		if (!HasAtmosphere || !(RadiusM > 0.) || !std::isfinite(RadiusM) ||
			!std::isfinite(AltM) || !std::isfinite(ToSunDotUp) || AltM >= 42000. || ToSunDotUp >= 0.)
		{
			return 1.;
		}
		constexpr double Degrees = 57.29577951308232;
		// The horizon dips below the local tangent as the pilot climbs.
		const double Dip = std::acos(RadiusM / (RadiusM + std::max(0., AltM)));
		const double Depth = -(std::asin(std::max(-1., ToSunDotUp)) + Dip) * Degrees;
		if (Depth <= .3) { return 1.; }
		const auto Smooth = [](double T)
		{
			const double X = std::clamp(T, 0., 1.);
			return X*X*(3.-2.*X);
		};
		// Blend in exposure stops, leaving about 0.3 lux under a clear
		// midnight sky. Return to a single full-strength star for the wide
		// orbital view in the same band in which cloud shadows fade away.
		const double Stops = 7.5*Smooth((Depth-.3)/4.7) + 10.85*Smooth((Depth-.3)/11.7);
		const double Local = Smooth((42000.-AltM)/24000.);
		return std::exp2(-Stops * Local);
	}

	// The hand-tinted inscattering term in height fog emits constant
	// radiance even when there is no direct sun. Keep residual skylight
	// into twilight, separate from the attenuation of the air itself.
	inline double MistLight(double SunGain)
	{
		return std::isfinite(SunGain) ? std::cbrt(std::clamp(SunGain, 0., 1.)) : 1.;
	}

	inline bool RefreshSun(float Current, float Desired, bool Clear)
	{
		// A fixed 165-lux dead band can trap the sun at twilight intensity
		// through a whole rainy night. Scale that tolerance with the light.
		const float Tolerance = Clear ? 0.f : std::clamp(.0025f * Desired, .00001f, 165.f);
		return std::abs(Current-Desired) > Tolerance;
	}

	// UE 5.8 approximates the Lumen card sun at the planet's +Z pole, even with
	// per-pixel transmittance on opaque geometry. Only raise that approximation
	// towards a higher local sun, and restore the previous floor outside daylight.
	inline float GroundSunMinimum(float Inherited, float Current, bool Eligible,
		double PoleDeg, double LocalDeg, double AltM)
	{
		const double Base = std::max(PoleDeg, double(Inherited));
		if (!Eligible || !std::isfinite(PoleDeg) || !std::isfinite(LocalDeg) || !std::isfinite(AltM)
			|| LocalDeg <= std::max(0., Base) || AltM >= 42000.)
		{
			return Inherited;
		}
		const auto Ease = [](double U)
		{
			const double X = std::clamp(U, 0., 1.);
			return X*X*(3.-2.*X);
		};
		// Don't bring back the sun at night. Follow cloud-shadow range on ascent.
		const double Weight = Ease(LocalDeg / 1.5) * Ease((42000. - AltM) / 24000.);
		// Blend a bounded air-mass proxy 1/(angle + 10), since an equal
		// change of angle near the horizon changes far more transmitted light.
		const double Rise = LocalDeg - Base;
		const double Span = std::max(5., Base + 10.);
		const double Target = Base + Rise * Weight * Span / (Span + Rise * (1. - Weight));
		// Setting the component dirties its render state. Hold small motions
		// in that same metric, allowing a little more error on orbital ascent.
		const double Scale = std::max(5., Target + 10.);
		const double Tolerance = (AltM > 18000. ? .0006 : .0003) * Scale * Scale;
		const double Applied = std::max(PoleDeg, double(Current));
		return std::abs(Target - Applied) <= Tolerance ? Current : static_cast<float>(Target);
	}

	// Sky access is continuous even while walking between adjacent bays.
	// A market canopy has a ceiling but open sides. Reserve the strongest
	// attenuation for a fully enclosed compartment.
	inline double Enclosure(bool Overhead, bool InFootprint, int ClosedSides, int Sides)
	{
		const double Wall = std::clamp(double(ClosedSides) / std::max(1, Sides), 0., 1.);
		const double Roof = Overhead ? 1. : InFootprint ? .52 : 0.;
		return .12 * Roof + (.145 + .735 * Roof) * Wall * Wall;
	}

	// Has the eye been set down somewhere else, or is it only travelling? Aboard a fast ship every frame is a long step. So a step counts as a jump
	// only if it does not go on from the one before. After a real jump the next, small step is none.
	struct EyeTravel
	{
		double X = 0., Y = 0., Z = 0.; // cm a second
		bool Jumped(double StepX, double StepY, double StepZ, double Dt)
		{
			const double S = std::max(Dt, 1.e-4);
			const double Step = std::sqrt(StepX*StepX + StepY*StepY + StepZ*StepZ);
			const double Due = S * std::sqrt(X*X + Y*Y + Z*Z);
			const double Off = std::sqrt((StepX-X*S)*(StepX-X*S) + (StepY-Y*S)*(StepY-Y*S) + (StepZ-Z*S)*(StepZ-Z*S));
			X = StepX / S; Y = StepY / S; Z = StepZ / S;
			return Step > 500. && Off > 500. + .5 * Due;
		}
	};

	// What was found overhead a moment ago still counts for two seconds, then fades within one.
	inline void HoldRoof(double& Held, double& For, double Found, double Dt)
	{
		if (Found >= Held - .02) { Held = Found; For = 0.; return; }
		For += Dt;
		if (For > 2.) { Held = std::max(Found, Held - Dt); }
	}

	// An occupied 36 x 27 m assembly hall is wider than the normal
	// 13.7 m wall probes. Adapt through the open door over a walking
	// distance. The portico, steps and the upper dome remain outside.
	inline double ChamberDepth(double X, double Y, double Z)
	{
		const auto Feather = [](double T)
		{
			const double U = std::clamp(T,0.,1.);
			return U*U*(3.-2.*U);
		};
		if (!std::isfinite(X) || !std::isfinite(Y) || !std::isfinite(Z)) { return 0.; }
		const double Entry = Feather((Y-.4)/7.8);
		const double Flank = Feather((18.-std::abs(X))/1.35);
		const double Wall = Feather((31.-Y)/1.6);
		const double Floor = Feather((Z-6.)/.92);
		const double Roof = Feather((18.9-Z)/1.64);
		return std::min({Entry,Flank,Wall,Floor,Roof});
	}

	// In a hangar or transfer concourse some wall rays can travel 14 m
	// without hitting anything. Verify both deck and roof before granting
	// indoor adaptation. Passing under an exterior ring must not change it.
	inline double DeckEnclosure(double SideProbes, bool Roof, bool Deck)
	{
		if (!Roof || !Deck) { return SideProbes; }
		return std::max(SideProbes, .72 + .28 * SideProbes);
	}

	inline double SkyAttenuation(double Enclosed)
	{
		return Enclosed * Enclosed;
	}

	// Light reaching the front of an upright face falls away when the
	// light is high or behind the person. The zenith can still light the crown.
	inline double KeyOnFace(double FacingSun)
	{
		const double U = std::clamp((FacingSun + .14) / .89, 0., 1.);
		return U * U * (3. - 2. * U);
	}

	// A sunlit person seen against a shaded arcade can get lost in the
	// brightest part of the film curve. Use the existing visible face
	// probe for a partial spot reading. Fall off well before the edge of
	// the screen and leave side-lit faces and distant crowds alone.
	inline double StreetFace(double Key, double Center, double TowardEye, double RangeCm)
	{
		const auto Ease = [](double V)
		{
			const double T = std::clamp(V, 0., 1.);
			return T*T*(3.-2.*T);
		};
		return .56 * Ease((Key-.51)/.47) * Ease((Center-.812)/.126)
			* Ease((TowardEye-.06)/.53) * Ease((466.-RangeCm)/148.);
	}

	// A passer-by or a glance across the shop should not pump exposure.
	// Integrate the reading independently of the render rate, then let the
	// regular portrait meter take over as a conversation starts.
	inline double SettleStreetFace(double Reading, double Target, double Dt)
	{
		const double Rate = Target>Reading ? 2.58 : 4.3;
		return std::lerp(Reading, Target, -std::expm1(-Rate*std::max(0.,Dt)));
	}

	// Direct light through a cloud column. The engine's cloud map
	// supplies the local shadows. This sets the broader light loss
	// below a front and adapts the eye without changing sealed interiors.
	struct ShowerLight
	{
		double Veil;
		double Sun;
		double Sky;
		double EyeEV;
	};

	inline ShowerLight BelowCloud(double Fall)
	{
		const double U = std::clamp((Fall-.047) / .89, 0., 1.);
		const double Veil = U * U * (3.-2.*U);
		return {Veil, 1.-.694*Veil, 1.+.426*Veil, 1.32*Veil};
	}

	// How much of a downpour it is: then the storm above lets no sun through to the rain and the haze under it.
	inline double UnderStorm(double Fall)
	{
		const double U = std::clamp((Fall-.42) / .46, 0., 1.);
		return U * U * (3.-2.*U);
	}

	// Open colonnades and canopies keep a view of the sky even when
	// the sun cannot reach the street. Match the eye to the darker
	// ground in these places. Protect windows, sealed rooms and direct
	// portrait keys from following this adjustment.
	struct ShadeResponse
	{
		double Stops;
		double ShadowLift;
		double HighlightRoll;
	};

	inline ShadeResponse OpenShade(double SkyObstruction, double SunOcclusion,
		double Enclosed, double Day, double CloudVeil, double PortraitKey)
	{
		const double Obstructed = std::clamp(SkyObstruction, 0., 1.);
		const double Shade = std::clamp(SunOcclusion, 0., 1.);
		const double Rain = std::clamp(CloudVeil, 0., 1.);
		const double Open = 1. - std::clamp(Enclosed, 0., 1.);
		const double Adapt = std::clamp(Day, 0., 1.) * Open * (1. - std::clamp(PortraitKey, 0., 1.));
		const double Shelter = (.35 + .65*Obstructed)*Shade;
		const double Diffuse = Rain*(.06 + .82*Obstructed);
		const double Value = Adapt * (Shelter*(1.-.64*Rain) + Diffuse);
		return {1.12*Value, .149*Value, .097*Value};
	}

	// The radial altitude includes plateau height. A camera at a verified
	// nearby city can be metres above its street but kilometres above datum.
	inline bool NearStreet(double RadialM, bool LocalCity, double AboveSiteM)
	{
		return RadialM<600. || (LocalCity && std::abs(AboveSiteM)<600.);
	}

	// Distant masonry can warrant local shadow compression, but an
	// outdoor view across the road should retain the daylight EV floor.
	inline double StreetWeight(double RangeCm, bool Close)
	{
		const double U=std::clamp(Close ? (1800.-RangeCm)/600. : (6400.-RangeCm)/850.,0.,1.);
		return U*U*(3.-2.*U);
	}

	// A shaded shop can occupy the view from a sunlit pavement. Treat a
	// small facade as a local low-end adjustment. Only relax the EV floor
	// when the frame is nearly filled by shade, with no bright window or
	// portrait key. Preserve already adapted rooms and evening light.
	struct FrontReading
	{
		double LowerEV;
		double ShadowLift;
	};
	inline FrontReading FrontMeter(double ShadowArea, double Room, double Window, double Day,
		double Cloud, double Portrait, double FloorEV, double IndoorEV, double CloseArea=1.)
	{
		const auto Ease=[](double T){ T=std::clamp(T,0.,1.); return T*T*(3.-2.*T); };
		const double Street=std::clamp(Day,0.,1.) * (1.-Ease(Portrait/.43)) *
			(1.-Ease((Room-.58)/.25)) * (1.-.40*std::clamp(Cloud,0.,1.));
		const double Dominant=Ease((std::min(ShadowArea,CloseArea)-.62)/.32)*(1.-Ease((Window-.015)/.21));
		const double Limit=std::max(0.,FloorEV-IndoorEV);
		return {std::min(1.27*Street*Dominant,Limit),.295*Street*Ease((ShadowArea-.14)/.53)};
	}

	// At an intersection the camera can see a bright pavement across the
	// bottom and a shaded building in the upper half. The area meter already
	// measures these walls out to 64 m. Keep the same full-frame exposure
	// and change only the low-frequency contrast of the darker region.
	inline double FacadeContrast(double ShadowArea, double Room, double Passenger, double Sunlit,
		double Day, double Current)
	{
		const auto Ease=[](double X){ X=std::clamp(X,0.,1.); return X*X*(3.-2.*X); };
		const double Weight = Ease((ShadowArea-.055)/.37) * (1.-Ease((Room-.09)/.39))
			* (1.-Ease(Passenger/.28)) * (1.-Ease(Sunlit/.32)) * Ease(Day/.62);
		return Current - std::max(0.,Current-.585)*Weight;
	}

	// A low, broad daylight fill over the pale waterfront. The extents are in
	// Meridian NEXT metres. Fade across the shore and above the skyline so
	// descending to the port does not switch lighting at a streaming radius.
	inline double HarbourSky(double X, double Y, double Height, double Veil)
	{
		if (!std::isfinite(X) || !std::isfinite(Y) || !std::isfinite(Height) || !std::isfinite(Veil)) { return 1.; }
		const auto Ease=[](double U){ U=std::clamp(U,0.,1.); return U*U*(3.-2.*U); };
		const double Across=Ease((5150.-std::abs(X))/1100.);
		const double Inland=Ease((2900.-std::abs(Y-970.))/1100.);
		const double Low=Ease((1850.-std::abs(Height))/1480.);
		return 1.+(.54+.30*Ease(Veil))*Across*Inland*Low;
	}

	// How far one is in the streets of Port Meridian, in the site's metres: all of it to 3.8 km from its middle, nothing from 4.8 km on, and
	// nothing from the air, where the land round the city is seen as well.
	inline double MeridianStreets(double X, double Y, double Height)
	{
		if (!std::isfinite(X) || !std::isfinite(Y) || !std::isfinite(Height)) { return 0.; }
		const auto Ease=[](double U){ U=std::clamp(U,0.,1.); return U*U*(3.-2.*U); };
		return Ease((4800.-std::hypot(X,Y))/1000.) * Ease((900.-std::abs(Height))/600.);
	}

	// The same fill for every other place under a sky. With none, whatever stood in shade by day was close to black:
	// a third of a parked ship, and people behind a wall. Harbour is what HarbourSky gives; where that has a say
	// (it is above 1) it decides, and past the shore this takes over without a step.
	inline double GroundSky(double Harbour)
	{
		if (!std::isfinite(Harbour)) { return 1.7; }
		const double Share = std::clamp((Harbour-1.)/.54, 0., 1.);
		return 1.7 + (Harbour-1.7)*Share;
	}

	// The two gains above lift the shade under a clear blue sky. The same on a sky full of white cloud lit the wood below brighter than the sun
	// does, and all its colour went. So they go as clouds draw over; Least is what a closed sky keeps of them.
	inline double UnderCloud(double Overhead, double Least)
	{
		if (!std::isfinite(Overhead) || !std::isfinite(Least)) { return 1.; }
		const double U = std::clamp((Overhead-.06)/.62, 0., 1.);
		return 1. + (std::clamp(Least,.05,1.)-1.)*U*U*(3.-2.*U);
	}

	// Diagnostic scale on the native captured sky. Vary it with the planet
	// and lighting state, never with the direction the camera is looking.
	inline double SkyGain(double Trial, double Day, double Height, bool Atmosphere)
	{
		if (!Atmosphere || !std::isfinite(Trial) || !std::isfinite(Height)) { return 1.; }
		const auto Ease=[](double X){ X=std::clamp(X,0.,1.); return X*X*(3.-2.*X); };
		return 1. + (std::clamp(Trial,1.,4.)-1.)*Ease(Day/.76)*Ease((12000.-Height)/8400.);
	}

	// A full planet subtends less than half the image. The black sky can
	// dominate an average meter even when the cloud tops are in full sun.
	// Compensate only while looking toward a daylit planet of appreciable size.
	inline double DiscMeter(double AltitudeM, double RadiusM, double CosAim, double CosPhase)
	{
		if (RadiusM <= 0. || AltitudeM <= 0.) { return 0.; }
		const auto Ramp = [](double T) { T = std::clamp(T,0.,1.); return T*T*(3.-2.*T); };
		const double Range = AltitudeM / RadiusM;
		const double Apparent = 1. / (1. + Range);
		const double Full = Ramp((Range-.44)/1.04) * Ramp((Apparent-.018)/.097);
		const double Framed = Ramp((CosAim-.60)/.34);
		return Full * Framed * Ramp((CosPhase+.62)/1.07);
	}

	// Keep the real surface while the planet occupies a significant part
	// of the sky. Replacing a globe at a fixed 500 km could swap the whole
	// horizon. Retain it a little longer on departure so orbital corrections
	// do not repeatedly replace the atmosphere and terrain.
	inline double TerrainRangeM(double RadiusM, bool Leaving)
	{
		return std::clamp(RadiusM*(Leaving ? 12. : 10.),500000.,7200000.);
	}

	// A nearby planet can fill the lower half of a flight window even
	// though the centre ray misses its surface. Measure against the
	// tangent cone and evaluate sunlight just inside the visible limb.
	// CosPhase is up dot sun, CosAim is view dot nadir, TowardSun is
	// view dot sun. At dawn the horizon may be lit well before nadir.
	inline double LimbMeter(double AltitudeM, double RadiusM, double CosAim, double CosPhase, double TowardSun)
	{
		if (AltitudeM <= 26000. || RadiusM<=0. || AltitudeM>=1.32*RadiusM) { return 0.; }
		const auto Ramp = [](double T) { T=std::clamp(T,0.,1.); return T*T*(3.-2.*T); };
		const double Range=AltitudeM/RadiusM;
		const double Size=1./(1.+Range);
		const double Horizon=std::sqrt(1.-Size*Size);
		// Difference from the horizon in approximately vertical radians.
		const double Offset=(CosAim-Horizon)/Size;
		const double Framed=Ramp((Offset+.327)/.296) * (1.-Ramp((Offset-.106)/.214));
		if (Framed<=0.) { return 0.; }
		const double Above=Ramp((AltitudeM-26000.)/49500.) * (1.-Ramp((Range-.61)/.71));
		const double Along=std::clamp((TowardSun+CosAim*CosPhase) /
			std::sqrt(std::max(.0001,1.-CosAim*CosAim)),-1.,1.);
		// Project a sample on the near side of the limb. Keeping a fixed
		// fraction of the tangent angle avoids the infinite slope at contact.
		const double Arc=.58*std::acos(Size);
		const double Light=CosPhase*std::cos(Arc)+Along*std::sin(Arc);
		return Framed*Above*Ramp((Light+.21)/.555);
	}

	// A cabin is enclosed even when most of the view through its forward
	// pane is deep space. Prevent the station's adapted eye from turning
	// faint scatter in the star field into a luminous curtain at departure.
	// CosForward is measured in the moving coach, not in station axes.
	inline double CabinPane(double CosForward, double AltitudeM)
	{
		const auto Ramp = [](double T) { T = std::clamp(T,0.,1.); return T*T*(3.-2.*T); };
		return Ramp((CosForward-.34)/.48)*Ramp((AltitudeM-12000.)/25800.);
	}
	inline double CabinFloor(double BaseEV, double Pane)
	{
		return BaseEV + std::clamp(Pane,0.,1.)*std::max(0.,11.84-BaseEV);
	}

	// A deck or a wall can hide reflected planet light even if a
	// skylight is open. The remaining diffuse contribution is a few lux.
	inline double HullTransmission(double Occlusion, double Enclosed)
	{
		const double Attenuation = std::max(.99 * Occlusion, .69 * Enclosed * Enclosed);
		return 1. - std::clamp(Attenuation,0.,.99);
	}

	// Relative to the iris diameter authored for each face. The light
	// here comes from the hemisphere tests, independent of camera gain.
	inline double ApertureTarget(double Sky, double Room, double Day, double Key, bool Prior = false)
	{
		const double Broad = .52 * Sky + .48 * (1. - Room);
		const double Illumination = std::clamp(Day * (.8 * Broad + .45 * Key), 0., 1.);
		// In full daylight expose more of the iris texture. The dark
		// endpoint remains unchanged for interiors and evening light.
		return 1.10 - .26 * std::sqrt(Illumination) - (Prior ? 0. : .119 * Illumination);
	}

	// A pupil contracts faster than it dilates. Exponential integration
	// allows the lighting probes to run at a fixed low rate.
	inline double AdaptAperture(double Previous, double Target, double Seconds)
	{
		const double Tau = Target < Previous ? .24 : .83;
		return std::lerp(Previous, Target, 1. - std::exp(-std::max(0., Seconds) / Tau));
	}

	// A single broad lobe for secondary light that the screen-space part
	// of the GI approximation loses when a nearby person fills the frame.
	// Units are cd for a 1.5 m wide source at 1.45 m, about 2–5 klx in shade.
	inline double Bounce(double SkyOpen, double Ambient, double Day, double Key)
	{
		const double Room = std::clamp(Ambient, 0., 1.);
		const double Open = .5 * (SkyOpen + (1. - Room));
		// At a counter the viewer can already be adapted to the room.
		// Keep a weak practical reflection on the eyes, but shed the
		// outdoor fill as walls occlude the hemisphere. Preserve fill
		// under open awnings and when metering a sunlit subject.
		const double Enclosed = Room * Room * (3. - 2. * Room);
		const double Shade = 1. - .86 * Enclosed;
		const double Diffuse = std::lerp(1450., 12600., Open) * std::lerp(Shade, .09, Key);
		return std::lerp(125., std::max(125., Diffuse), Day);
	}

	// Down-facing area light in a streamed shop. For a Lambertian source,
	// illuminance along its axis scales as flux/(pi * drop^2). Cap the
	// pool a little above standing eye level using the *built* soffit
	// height. A high atrium can keep its full output. A compact stall
	// with a low ceiling or a second task light needs considerably less.
	inline double CeilingFlux(double RatedLm, double HeightM, double AreaM2, bool Task, bool Service)
	{
		const double Drop = std::max(.75, HeightM - 1.56);
		const double Reach = std::clamp(std::sqrt(std::max(0., AreaM2)) / 13., .54, 1.);
		const double Peak = (Service ? 1340. : 2470.) * Reach * (Task ? .79 : 1.);
		return std::clamp(Peak * 3.14159265359 * Drop * Drop, std::min(3500., RatedLm), RatedLm);
	}

	struct WindowResponse
	{
		double FloorEV;
		double Bias;
		double Compress;
		double ShadowLift;
	};

	// Respect a view of sunlit masonry or sky through a window. A tiny
	// opening, a dark closed room, and a camera entirely outside all keep
	// the normal exposure. A second, lower contrast limit applies only to
	// the coarse layers of the highlight and shadow detail.
	inline WindowResponse DayWindow(double FloorEV, double OpenEV, double Room, double Visible,
		double Day, double Haze, double Portrait)
	{
		const auto Unit = [](double X) { return std::clamp(X,0.,1.); };
		const double Coverage = Unit((Visible-.035)/.48);
		const double Attenuation = (1.-.58*Unit(Portrait))*(1.-.64*Unit(Haze));
		const double Strength = Coverage*(2.-Coverage)*Unit((Room-.115)*3.7)*Unit(Day)*Attenuation;
		const double Prefer = std::max(FloorEV,OpenEV-.75+.54*Coverage);
		return {std::min(15.55,std::lerp(FloorEV,Prefer,.81*Strength)),
			-.41*Strength,.152*Strength,.082*Strength};
	}

	// In a long hall the sky can be visible between the columns even
	// though only one or two of the opening rays get through. Preserve
	// the local contrast of the hall when looking away from the door.
	inline WindowResponse HallOpening(WindowResponse Reading,double Hall,double Open,double Day)
	{
		const double T=std::clamp((Open-.015)/.092,0.,1.);
		const double Mix=std::clamp(Hall,0.,1.)*std::clamp(Day,0.,1.)*T*T*(3.-2.*T);
		Reading.Compress+=.119*Mix;
		Reading.ShadowLift+=.092*Mix;
		return Reading;
	}

	// A lane between houses at noon: the whole picture in shade, and the least brightness still that of the open square, so people were black.
	// The eye may open past it, as far as the picture asks. Gap: how many stops the picture stays below middle grey. Measured: 1.7 to 3.5 in the
	// sun, in a wood and in a cabin, 5 to 7 in dark lanes. A soft start, then as much as is missing. Under a roof less: a hall is evenly lit.
	inline double DarkStreet(double Gap, double Room, double Most)
	{
		if (!std::isfinite(Gap) || !std::isfinite(Room)) { return 0.; }
		const double Over = std::max(0., Gap - 3.3 - 1.5*std::clamp(Room,0.,1.));
		return std::min(std::max(0.,Most), Over < 2. ? .25*Over*Over : Over - 1.);
	}

	struct StreetEye
	{
		double Gap = 0., Opened = 0., Since = 0.;
		bool Settled = false;

		// Opens within two seconds and closes within half a one. The picture is measured over a second and a half, so that a turn of the head past a sunny
		// gap does not pump; only a far brighter one (out into the sun) counts at once, a far darker one soon. After a jump shut until the light has come to rest.
		void Look(double Now, double Room, double Most, double Share, double Dt, bool Jumped)
		{
			if (!std::isfinite(Now) || !(Dt > 0.)) { return; }
			if (Jumped) { Gap = Now; Opened = Since = 0.; Settled = false; }
			Since += Dt;
			const double U = std::clamp(Now < Gap ? (Gap-Now-1.6)/1.2 : (Now-Gap-.5)/1.2, 0., 1.);
			Gap += (Now-Gap) * -std::expm1(-Dt*(.7+(Now < Gap ? 7.3 : 2.8)*U*U*(3.-2.*U)));
			Settled = Settled || (Since > 1.5 && std::abs(Now-Gap) < .12) || Since > 12.;
			const double Want = Settled ? DarkStreet(Gap, Room, Most) * std::clamp(Share,0.,1.) : 0.;
			Opened += (Want-Opened) * -std::expm1(-Dt*(Want > Opened ? 2. : 5.));
		}
	};

	// Adapt daylit interiors less than a totally sealed room when openings
	// occupy a large solid angle, while lifting short stretches of shade.
	inline double MinEV(double Outdoor, double Indoor, double Enclosed, double Day, double SunOnFace)
	{
		const double SideLight = std::clamp(1. - Enclosed, 0., 1.);
		const double Ambient = std::lerp(Outdoor, Indoor, std::pow(Enclosed, 1.32));
		const double Lit = Outdoor + .68 + 1.22 * SunOnFace;
		const double Room = std::lerp(Ambient, Lit, Day * SideLight * SideLight);
		const double Portrait = std::lerp(Room, Lit, Day * SunOnFace);
		// Always keep the lower bound below the calibrated EV ceiling.
		return std::min(15.55, Portrait);
	}
}
