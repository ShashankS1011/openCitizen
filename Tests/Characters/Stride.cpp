#include "SpaceGait.h"
#include "SpaceDaylight.h"
#include "SpaceTalkFocus.h"
#include "SpaceAttention.h"
#include "SpaceRespiration.h"

#include <cassert>
#include <cmath>
#include <limits>

// Exercise the same temporal states used by the worker-thread pose solver
// and the conversation focus pass, at both crowd and player tick rates.
int main()
{
	using namespace SpaceGait;
	constexpr double Epsilon = 1.e-6;
	for (int Framerate : {12,20,24,30,45,60,90,120})
	{
		SpaceRespiration::FCycle Pilot, Other;
		const double Step = 1./Framerate;
		Pilot.Advance(Step,0.,101u);
		Other.Advance(Step,0.,907u);
		assert(Pilot.Phase!=Other.Phase);
		double High = 0., Low = 1.;
		int Turns = 0;
		for (int I = 0; I < 23*Framerate; ++I)
		{
			const double Start = Pilot.Phase;
			Pilot.Advance(Step,655.,101u);
			Other.Advance(Step,910.,907u,false);
			assert(Other.Load==0. && Other.Pose.Jaw==0.f);
			assert(Pilot.Phase>=0. && Pilot.Phase<1.);
			assert(Pilot.Rate>.2 && Pilot.Rate<.60);
			assert(Pilot.Pose.Jaw>=0.f && Pilot.Pose.Jaw<.162f);
			assert(Pilot.Pose.Nostril>=0.f && Pilot.Pose.Nostril<.268f);
			assert(Pilot.Pose.LidPress>=0.f && Pilot.Pose.LidPress<.108f);
			assert(std::abs(Pilot.Pose.ShoulderCm)<.47f);
			assert(std::abs(Pilot.Pose.ChestDeg)<1.18f);
			if (I>6*Framerate)
			{
				Turns += int(Start > Pilot.Phase);
				High = std::max(High,Pilot.Air);
				Low = std::min(Low,Pilot.Air);
			}
		}
		assert(High>.993 && Low<.008 && Turns>=8 && Turns<=11);
		assert(Pilot.Load>.99);
		for (int I=0; I<8*Framerate; ++I) { Pilot.Advance(Step,0.,101u); }
		assert(std::abs(Pilot.Load-std::exp(-.105*8.))<.0001 && Pilot.Pose.Jaw>.01f);
		for (int I=0; I<33*Framerate; ++I) { Pilot.Advance(Step,95.,101u); }
		assert(Pilot.Load<.02 && Pilot.Pose.Jaw==0.f);
		Pilot.Advance(std::numeric_limits<double>::quiet_NaN(),450.,101u);
		Pilot.Advance(Step,std::numeric_limits<double>::quiet_NaN(),101u);
		assert(std::isfinite(Pilot.Phase) && std::isfinite(Pilot.Pose.ChestDeg));
	}
	using FLens = SpaceTalkFocus::FLens;
	assert(FLens::Pull(162.,0.,.8) == 162.);
	assert(FLens::Pull(162.,-1.,1.) == 162.);
	assert(FLens::Pull(162.,58.,0.) == 162.);
	assert(std::abs(FLens::Pull(162.,58.,1.) - 58.) < .00001);
	assert(std::abs(FLens::Pull(180.,60.,.5) - 90.) < .00001);
	assert(FLens::Pull(15.,33.,0.) == 30.);
	for (double Distance = 60.; Distance <= 460.; Distance += 5.)
	{
		const double HalfAngleTan = std::clamp(FLens::SpanCm(Distance, 0.)*.5 / Distance, .231, .81);
		const double Focal = .5*FLens::SensorMm / HalfAngleTan;
		const double Focus = Distance-7.4;
		const double N = FLens::FStop(Focus, HalfAngleTan, 1., 0.);
		assert(N >= 3.19 && N <= 10.01);
		assert(FLens::FStop(Focus, HalfAngleTan, 0., 0.) == 32.);
		assert(FLens::FStop(Focus, HalfAngleTan, 1., 1.) >= N);
		const double InfinityPx = 1920.*Focal*Focal / (N*(10.*Focus-Focal)*FLens::SensorMm);
		assert(InfinityPx <= 13.5);
		// Lips at 3cm in front stay inside a single output pixel.
		assert(InfinityPx * 3./(Focus-3.) < 1.);
	}
	for (const double Hz : {12.,18.,24.,30.,60.,90.,144.})
	{
		FContact State;
		const double Dt = 1./Hz;
		assert(State.Update(Dt,9.,0.,200.,0.) == 0. && !State.bPlanted);
		assert(State.Update(Dt,.4,0.,200.,-65.) == 0. && State.bJustLanded);
		for (int i=1; i < static_cast<int>(Hz*.28); ++i)
		{
			const double Travel = Dt*i*40.;
			const double W = State.Update(Dt,1.1,Travel,200.,0.);
			assert(W == 1. && !State.bJustLanded && State.bPlanted);
			assert(std::abs(Travel - W*Travel) < Epsilon);
		}
		const double Fade = State.Update(Dt,4.,2.,200.,40.);
		assert(Fade > .1 && Fade < 1.);
		assert(State.Update(Dt,8.,3.,200.,82.) == 0. && !State.bPlanted);

		// A measured sprint left a 6.4 cm correction one sample before
		// toe-off. The residual must die with time, independent of cadence.
		FToeRelease Release;
		assert(Release.Advance(Dt,true,true,1.,6.4)==0.);
		double Last=1.;
		for (int i=0; i<Hz*.21; ++i)
		{
			const double Weight=Release.Advance(Dt,true,false,0.,0.);
			assert(Weight<=Last && Weight>=0.);
			if (!i) { assert(Weight>.06 && Weight<1.); }
			if ((i+1)*Dt>=.10) { assert(Weight<.05); }
			Last=Weight;
		}
		assert(!Release.Bearing && Release.Y==0.);
		Release.Advance(Dt,true,true,21.,-24.);
		assert(std::abs(std::hypot(Release.X,Release.Y)-8.)<Epsilon);
		assert(Release.Advance(Dt,true,true,0.,0.)==0. && Release.X==0.);
		assert(Release.Advance(Dt,false,false,0.,0.)==0. && !Release.Bearing);
		Release.Advance(Dt,true,true,0.,6.4);
		assert(Release.Advance(.2,true,false,0.,0.)==0. && !Release.Bearing);
		for (const double Rate : {156.,335.,650.})
		{
			double Previous=0.;
			for (int J=-64; J<=240; ++J)
			{
				const double Gap=J*.05;
				const double Desired=std::max(Gap,LevelClearance(6.,Rate,Gap));
				assert(Desired>=Gap && Desired>=2.3 && Desired>=Previous-Epsilon);
				if (J>-64) { assert(Desired<Previous+.05001); }
				if (Gap>=5.5) { assert(Desired==Gap); }
				Previous=Desired;
			}
		}
		assert(LevelClearance(0.,156.,0.)==0.);

		// Authored low crossover, then a stationary landing. A quick
		// shuffle must clear the deck even at the crowd update rate.
		FClearance Arc;
		assert(Arc.Advance(Dt, Dt*25., 220.) == 0.);
		for (int i=0; i<Hz*.17; ++i)
		{
			const double C = Arc.Advance(Dt, 352.*Dt, 190.);
			assert(C <= 8.2 && C > 0.);
			assert(SoleCorrection(27., 15., C) == 0.);
			assert(std::abs(SoleCorrection(8., 2.44, C)-C) < Epsilon);
		}
		assert(Arc.Cm > 5.6);
		for (int i=0; i<Hz*.20; ++i) { Arc.Advance(Dt, 0., 120.); }
		assert(Arc.Cm == 0.);
		assert(Arc.Advance(Dt, 200., 140.) == 0.);
		assert(Arc.Advance(.11, 4., 140.) == 0.);

		FTransfer Step;
		for (int i=0; i<Hz; ++i) { Step.Advance(Dt, 0.); }
		assert(!Step.Active && !Step.Moving);
		Step.Advance(Dt, 150.);
		assert(Step.Active && Step.Moving && Step.JustBegan);
		Step.Swing = 1;
		assert(Step.Step(0).Hold == 1. && Step.Step(0).Lift == 0.);
		double Air = 0.;
		for (int i=0; i<Hz; ++i)
		{
			Air = std::max(Air, Step.Step(1).Lift);
			Step.Advance(Dt, 150.);
		}
		assert(!Step.Active && Air > 5.);
		Step.Advance(Dt, 0.);
		Step.Swing = 0;
		assert(Step.Active && Step.JustBegan && !Step.Moving);
		for (int i=0; i<Hz; ++i)
		{
			const auto A = Step.Step(0), B = Step.Step(1);
			assert(A.Hold >= 0. && A.Hold <= 1. && B.Hold >= 0. && B.Hold <= 1.);
			assert(A.Lift * B.Lift < Epsilon);
			assert(B.Hold >= A.Hold);
			Step.Advance(Dt, 0.);
		}
		assert(!Step.Active && !Step.Moving);
		Step.Advance(Dt, 78.);
		Step.Advance(.5, 400.);
		assert(!Step.Active && Step.Swing == -1);

		SpaceTalkFocus::FGreeting Hello;
		assert(!Hello.Step(Dt,true));
		const int Frames = static_cast<int>(Hz*.39);
		for (int i=0; i<Frames; ++i) { Hello.Step(Dt,true); }
		assert(Hello.Step(Dt,true));
		assert(!Hello.Step(Dt,false));
		for (int i=0; i<Frames; ++i) { assert(!Hello.Step(Dt,true)); }
		Hello = {};
		for (int i=0; i<2*Hz; ++i) { Hello.Step(Dt,true); }
		assert(Hello.Cooldown>0. && !Hello.Step(Dt,true));
	}
	constexpr double Pi = 3.141592653589793;
	const FCycle Forward{4,245.8,-.051,0.};
	const FCycle Right{2,172.2,.26,.5*Pi};
	const FCycle Back{3,151.,.31,Pi};
	for (auto Clip : {Forward, Right, Back})
	{
		for (int i=0; i<120; ++i)
		{
			const double T = i*.1;
			const double Time = Clip.NormalTime(T);
			assert(Time >= 0. && Time < 1.);
			assert(std::abs(Time-Clip.NormalTime(T+12.)) < Epsilon);
			const double Difference = Time*Clip.Count - Clip.Lead - T;
			assert(std::abs(Difference - std::round(Difference)) < Epsilon);
		}
	}
	for (int Degrees=-180; Degrees<=180; ++Degrees)
	{
		const double Dir = Degrees*Pi/180.;
		const double Corner = std::floor(Dir/(Pi*.5)) * Pi*.5;
		const FCycle A{4,246.,0.,Corner};
		const FCycle B{2,177.,0.,Corner+.5*Pi};
		const auto Arc = Interpolate(A,B,Dir);
		const double AX = (1.-Arc.WeightB)*A.Distance*std::cos(A.Heading);
		const double AY = (1.-Arc.WeightB)*A.Distance*std::sin(A.Heading);
		const double X = AX + Arc.WeightB*B.Distance*std::cos(B.Heading);
		const double Y = AY + Arc.WeightB*B.Distance*std::sin(B.Heading);
		assert(std::abs(X-Arc.Distance*std::cos(Dir)) < Epsilon);
		assert(std::abs(Y-Arc.Distance*std::sin(Dir)) < Epsilon);
	}
	for (int Hz : {12, 20, 30, 60, 120, 144})
	{
		double Step = 0.;
		for (int i=0; i<Hz*20; ++i) { Step = Advance(Step,300.,190.,1./Hz); }
		assert(std::abs(Step - std::fmod(6000./190.,12.)) < Epsilon);
	}
	assert(Advance(7.,140.,0.,.02) == 7.);
	assert(std::abs(Forward.Speed(2.9) - 339.034482759)<Epsilon);
	for (const double Height : {-8., -1., 1., 2.44, 3., 11., 32.})
	{
		const double AdvanceZ = SoleCorrection(9., Height);
		assert(Height + AdvanceZ >= 2.44 - Epsilon);
		if (Height >= 2.44) { assert(AdvanceZ == 0.); }
		assert(SoleCorrection(Height, 5.) >= std::min(15.,7.85-Height)-Epsilon);
	}
	FContact Leg;
	Leg.Update(.02,0.,0.,50.,0.);
	assert(Leg.Update(.02,0.,745.,50.,0.)==0. && !Leg.bPlanted);
	Leg.Update(.02,0.,0.,50.,0.);
	assert(Leg.Update(.24,0.,0.,50.,0.)==0. && !Leg.bPlanted);
	Leg.Update(.02,0.,0.,50.,0.);
	assert(Leg.Update(.02,std::numeric_limits<double>::quiet_NaN(),1.,0.,0.)==0. && !Leg.bPlanted);
	assert(PlaybackRate(400.,400.) == 1.);
	assert(PlaybackRate(100.,0.) == 1.);
	assert(PlaybackRate(600.,175.) < 1.5);
	assert(PlaybackRate(21.,270.) > .55);
	for (double Hz : {12., 24., 30., 48., 60., 93., 120., 144.})
	{
		for (double TurnRate : {-2.52, -1., -.32, .34, 1.15, 2.52})
		{
			FTurn Pivot;
			int LeftSteps = 0, RightSteps = 0;
			for (int i=0; i<7*Hz; ++i)
			{
				const double Yaw = (i < 2*Hz ? TurnRate : i<4*Hz ? -TurnRate : 0.)/Hz;
				const FTurn LastTurn = Pivot;
				Pivot.Advance(1./Hz, Yaw);
				assert(Pivot.Lift[0] * Pivot.Lift[1] == 0.);
				if (Pivot.Lift[0] > 4.) { ++LeftSteps; }
				if (Pivot.Lift[1] > 4.) { ++RightSteps; }
				for (int Foot=0;Foot<2;++Foot)
				{
					assert(std::abs(Pivot.Yaw[Foot]) < 1.45);
					if (LastTurn.Lift[Foot]<.001 && Pivot.Lift[Foot]<.001)
					{
						assert(std::abs(Pivot.Yaw[Foot]-LastTurn.Yaw[Foot]+Yaw)<.00001);
					}
				}
			}
			assert(LeftSteps && RightSteps);
			assert(Pivot.Swing == -1 && std::abs(Pivot.SideCm) < .001);
			assert(std::abs(Pivot.Yaw[0]) < .16 && std::abs(Pivot.Yaw[1]) < .16);
			Pivot.Advance(.025,1.7);
			assert(!Pivot.bTurning);
		}
	}
	using namespace SpaceDaylight;
	// Bright sky closes the iris quickly. It reopens more gradually
	// under the same roof, even if camera autoexposure changes.
	const double Sunlit = ApertureTarget(1.,0.,1.,1.);
	const double Indoors = ApertureTarget(0.,1.,1.,0.);
	assert(Sunlit > .71 && Sunlit < .73 && Indoors == 1.1);
	assert(std::abs(ApertureTarget(1.,0.,1.,1.,true)-.84)<1.e-8);
	for (int i=1;i<=128;++i)
	{
		const double Day=i/128.;
		assert(ApertureTarget(.75,.02,Day,.49) < ApertureTarget(.75,.02,Day-1./128.,.49));
		assert(ApertureTarget(.75,.02,Day,.49) <= ApertureTarget(.75,.02,Day,.49,true));
	}
	assert(ApertureTarget(1.,0.,0.,0.) == Indoors);
	assert(ApertureTarget(.5,.5,1.,0.) > Sunlit);
	assert(1.-AdaptAperture(1.,Sunlit,.3) > AdaptAperture(1.,Indoors,.3)-1.);
	for (double Target : {Sunlit, Indoors})
	{
		double Eye = 1.;
		for (int j=0; j<10; ++j) { Eye = AdaptAperture(Eye, Target, .2); }
		assert(Eye >= Sunlit && Eye <= Indoors);
		assert(std::abs(AdaptAperture(1.,Target,2.)-Eye) < Epsilon);
	}
	for (int i=0; i<=20; ++i)
	{
		const double u = i/20.;
		assert(OpenShade(u,1.,1.,1.,1.,0.).Stops == 0.);
		assert(OpenShade(u,1.,0.,0.,1.,0.).Stops == 0.);
		assert(OpenShade(u,1.,0.,1.,1.,1.).Stops == 0.);
		assert(OpenShade(u,0.,0.,1.,0.,0.).Stops == 0.);
		const auto Shaded = OpenShade(u,1.,.26,1.,.7,.04);
		assert(Shaded.Stops >= .18 && Shaded.Stops <= 1.4);
		assert(Shaded.ShadowLift > Shaded.HighlightRoll && Shaded.ShadowLift <= .20);
		if (i > 0) assert(Shaded.Stops > OpenShade(u-.05,1.,.26,1.,.7,.04).Stops);
	}
	const auto Dry = BelowCloud(0.);
	assert(Dry.Sun == 1. && Dry.Sky == 1. && Dry.EyeEV == 0.);
	for (int J = 0; J <= 100; ++J)
	{
		const auto Light = BelowCloud(.01 * J);
		assert(BelowCloud(.01 * J-.01).Sun >= Light.Sun);
		assert(Light.Sun >= .30 && Light.Sun <= 1. && Light.Sky <= 1.43);
		assert(Light.EyeEV >= 0. && Light.EyeEV <= 1.32);
		assert(std::abs(MinEV(12.6-Light.EyeEV,6.2,1.,1.,0.) - 6.2) < 1.e-5);
	}
	assert(BelowCloud(.93).Sun < .32 && BelowCloud(.93).EyeEV > 1.31);
	assert(KeyOnFace(-1.) == 0. && KeyOnFace(1.) == 1.);
	assert(KeyOnFace(0.) < .12 && KeyOnFace(.6) > .8);
	for (double t : {0., .25, .5, .75, 1.})
	{
		assert(Bounce(t,1.-t,0.,0.) == 125.);
		assert(Bounce(t,1.-t,1.,1.) < Bounce(t,1.-t,1.,0.));
		assert(Bounce(t,1.-t,1.,0.) <= 12600.);
		assert(Bounce(t,1.-t,1.,0.) >= 200.);
		for (int Step=1; Step<=100; ++Step)
		{
			const double Key = .01*Step;
			assert(Bounce(t,1.-t,1.,Key) <= Bounce(t,1.-t,1.,Key-.01)+1.e-6);
		}
	}
	assert(Bounce(0.,1.,1.,0.) < 220.);
	// The bakery and clinic ceiling bays are roughly 3.5 m above
	// ground. Simpler stalls and second light sources reduce peak flux.
	double Bakery = CeilingFlux(81200.,3.5,203.,false,true);
	double Clinic = CeilingFlux(89600.,3.57,236.,false,true);
	assert(Bakery > 13200. && Bakery < 16400. && Clinic > Bakery && Clinic < 17500.);
	assert(CeilingFlux(81200.,3.5,203.,true,true) < Bakery);
	assert(CeilingFlux(81200.,3.5,36.,false,true) < Bakery);
	assert(CeilingFlux(81200.,3.5,203.,false,false) > Bakery);
	assert(CeilingFlux(81200.,7.5,400.,false,false) == 81200.);
	assert(CeilingFlux(2350.,2.7,12.,true,true) == 2350.);
	assert(Bounce(0.,.89,1.,0.) < 400.);
	assert(Bounce(1.,.12,1.,0.) > 11000.);
	assert(Bounce(1.,0.,1.,0.) == 12600.);
	assert(Enclosure(false,false,0,8) == 0.);
	assert(Enclosure(true,false,0,8) < .18);
	assert(Enclosure(true,false,8,8) == 1.);
	for (int i=0;i<=8;++i)
	{
		double H = Enclosure(true,true,i,8);
		assert(SkyAttenuation(H) <= H);
		assert(MinEV(12.6,6.2,H,1.,1.) > MinEV(12.6,6.2,H,1.,0.));
		if (i) { assert(H > Enclosure(true,true,i-1,8)); }
	}
	assert(std::abs(MinEV(12.6,6.2,1.,1.,0.) - 6.2) < 1.e-5);
	assert(std::abs(MinEV(2.2,6.2,0.,0.,0.) - 2.2) < 1.e-5);
	for (int i = 0; i <= 8; ++i)
	{
		const double Room = Enclosure(true,false,i,8);
		assert(DeckEnclosure(Room,false,true)==Room);
		assert(DeckEnclosure(Room,true,false)==Room);
		const double Dock = DeckEnclosure(Room,true,true);
		assert(Dock>=Room && Dock<=1.);
		assert(MinEV(11.8,6.2,Dock,0.,0.)<8.1);
	}
	assert(HullTransmission(0.,0.) == 1.);
	assert(HullTransmission(1.,1.) < .011);
	assert(HullTransmission(1.,0.) < .011);
	assert(HullTransmission(.60,.26) > .4 && HullTransmission(.6,.26) < .42);
	assert(DiscMeter(1280000.,640000.,1.,.645) == 1.);
	assert(DiscMeter(360000.,640000.,.94,.55) < .05);
	assert(DiscMeter(1280000.,640000.,.56,.645) == 0.);
	assert(DiscMeter(1280000.,640000.,1.,-.82) == 0.);
	assert(DiscMeter(1280000.,640000.,1.,-.12) < .5);
	assert(DiscMeter(42000000.,640000.,1.,.645) == 0.);
	assert(DiscMeter(1300.,640000.,1.,.94) == 0.);
	using namespace SpaceTalkFocus;
	assert(AtSeat(62.,47.));
	assert(!AtSeat(62.,18.));
	assert(!AtSeat(167.,50.));
	assert(!AtSeat(119.,36.));
	assert(!AtSeat(62.,100.));
	assert(!AtSeat(72.,-41.));
	assert(Cost(305.,1.,false)==Miss);
	assert(Cost(0.,1.,false)==Miss);
	assert(Cost(165.,.946,false)==Miss);
	assert(Cost(165.,.946,true)<Miss);
	assert(Cost(105.,.946,false)<Miss);
	assert(Cost(110.,-.98,true)==Miss);
	assert(Cost(250.,.99,true)<Cost(245.,.99,false));
	assert(Cost(250.,1.,false)<Cost(180.,.97,true));
	// Several on-foot and crowd tick rates should all allow direct eye
	// contact, respect walls and briefly release a persistent visitor.
	for (double Hz : {12.,30.,90.,144.})
	{
		SpaceAttention::FEncounter Notice;
		int SightTests = 0;
		bool Clear = false;
		auto Visible = [&](){ ++SightTests; return Clear; };
		const double Dt = 1./Hz;
		assert(!Notice.Update(Dt,100.,-.48,true,true,521u,Visible));
		assert(!Notice.Update(Dt,840.,.99,true,true,521u,Visible));
		assert(!Notice.Update(Dt,290.,.99,false,false,521u,Visible));
		assert(SightTests == 0);
		for (int i=0; i<Hz; ++i) { assert(!Notice.Update(Dt,183.,.98,false,true,521u,Visible)); }
		assert(SightTests <= 3);
		Clear = true;
		int Looking = 0;
		bool Entered = false, Released = false, Returned = false;
		for (int i=0; i<Hz*11.; ++i)
		{
			if (Notice.Update(Dt,308.,.86,true,true,521u,Visible))
			{
				Entered = true;
				if (Released) { Returned = true; }
				++Looking;
			}
			else if (Entered) { Released = true; }
		}
		assert(Returned && Looking > Hz*5.5 && Looking < Hz*10.);
		assert(SightTests < 46);
		assert(!Notice.Update(Dt,130.,-.13,true,true,521u,Visible));
	}
	for (float Arc : {-.84f,-.3f,0.f,.3f,.84f})
	{
		const auto Eye = SpaceAttention::EyePose(Arc,Arc,.033f,0.f);
		assert(Eye.Left >= Eye.Right && Eye.Left < .84f && Eye.Right > -.84f);
		assert(Eye.Up*Eye.Down == 0.f && Eye.LidRaise*Eye.LidDrop == 0.f);
		assert((Eye.LidRaise > 0.f) == (Arc > 0.f));
		assert((Eye.LidDrop > 0.f) == (Arc < 0.f));
		const auto Closed = SpaceAttention::EyePose(Arc,Arc,.033f,1.f);
		assert(Closed.LidDrop == 0.f && Closed.LidRaise == 0.f);
	}
	return 0;
}
