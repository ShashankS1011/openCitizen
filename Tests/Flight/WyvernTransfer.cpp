// Exercise the production P01 trajectories at and between rendered frames.
// All poses are in ship space. The GLB's actual support and board meshes
// have a separate intersection test in Tools/tests/test_wyvern_transfer.py.
#include "SpaceWyvernTransfer.h"
#include "SpaceWyvernFaceplate.h"

#include <cstdio>
#include <cstdlib>

using namespace wyvern::transfer;

namespace
{
	int Checks = 0;
	double StartT = 0.;

	void Expect(bool OK,const char* What)
	{
		if (!OK)
		{
			std::fprintf(stderr,"P01 at %.5f seconds: %s\n",StartT,What);
			std::exit(1);
		}
		++Checks;
	}

	bool Near(double X,double Y,double Eps=1.e-6) { return std::abs(X-Y)<Eps; }

	void Latch(bool Out)
	{
		const Frame Deck=Sample(Out ? RiseS : 0.,Out);
		const Frame Helm=Sample(Out ? 0. : SitS,Out);
		const Start From;
		const auto B=Operator(Helm,From,.88);
		const auto Eye=EyeM(Helm,B,From,1.32);
		Expect(Near(B.Facing,0.) && Near(B.PivotM.x,6.80) && Near(B.PivotM.y,0.),"hip over cushion");
		Expect(Near(Eye.x,6.73) && Near(Eye.y,0.) && Near(Eye.z,1.32),"eye meets first-person camera");
		Expect(Near(Helm.Look.Yaw,0.) && Near(Helm.Look.Pitch,wyvern::chair::RestPitch) && Near(Helm.Look.Roll,0.),"level view");
		Expect(Near(Deck.FootClock,Out ? wyvern::chair::RiseSeconds : 0.),"aisle time");
		Expect(Near(Helm.FootClock,Out ? 0. : wyvern::chair::SitSeconds),"helm time");
		Expect(Near(Deck.Seat.Yaw,169.) && Near(Deck.Seat.Drive,0.),"door detent");
		Expect(Near(Deck.Look.Yaw,Out ? 195. : 0.),"face door");
		Expect(Near(Deck.Look.Pitch,0.) && Near(Deck.Look.Roll,0.),"upright");
		Expect(Near(Deck.Look.Yaw,Operator(Deck,From,.88).Facing),"body faces view");
		for (int I=0; I<Both; ++I)
		{
			const Hold& Arm=Helm.Arm[I];
			Expect(Arm.Brace==1. && Arm.Touch==0. && Arm.Close==1. && Arm.Grip==1. && Arm.Pedal==1.,"controls live");
			const Hold& Free=Deck.Arm[I];
			Expect(Free.Brace==0. && Free.Touch==0. && Free.Close==0. && Free.Grip==0. && Free.Pedal==0.,"release pilot");
			const auto Boot=Foot(Helm,From,I==Right,0.);
			Expect(Near(Boot.AnkleCm.x,BoardXCm) && Near(Boot.Pitch,13.86),"heel on footboard");
		}
	}

	bool InView(const View& Look,const Vec3d& Eye,const Vec3d& Point)
	{
		const auto Ray=Point-Eye;
		const double A=Look.Pitch*Rad;
		const auto Heading=Horizontal(Look.Yaw);
		const auto Vector=Heading*std::cos(A)+Vec3d(0.,0.,std::sin(A));
		const auto Y=Horizontal(Look.Yaw+90.);
		const auto Z=cross(Vector,Y);
		const double H=dot(Ray,Vector)*std::tan(Rad*(84.+Look.Widen)*.5);
		return std::abs(dot(Ray,Y))<H && std::abs(dot(Ray,Z))<H*9./16.;
	}

	struct Result
	{
		double Neck=0.,LookSpeed=0.,RootSpeed=0.,FootSpeed=0.,Reach=0.,BraceSeconds=0.,Adjusted=0.;
	};

	Result Exercise(bool Out,const Start& From,double Rate)
	{
		const double Duration=Out ? RiseS : SitS;
		const double Irregular[]={.012,.024,.083,.016,.031,.029,.017,.02,.045};
		auto Prev=Sample(0.,Out);
		auto Last=Operator(Prev,From,.88);
		if (!Out)
		{
			Expect(length(Last.PivotM-From.PivotM)<1.e-6 && Near(Last.Facing,From.Facing),"begin from the actual pilot");
		}
		Result R;
		int Down[Both]={};
		int Up[Both]={};
		for (int N=0; Prev.Time<Duration; ++N)
		{
			const double H=Rate>0. ? 1./Rate : Irregular[N%9];
			const auto F=Sample(Prev.Time+H,Out);
			StartT=F.Time;
			const auto& P=F.Seat;
			const auto B=Operator(F,From,.88);
			const auto Eye=EyeM(F,B,From,1.32);
			Expect(P.ClipSeconds>=Prev.Seat.ClipSeconds-1.e-8 && P.ClipSeconds<=3.51,"forward-moving take");
			Expect(F.FootClock>=Prev.FootClock,"drive clock");
			Expect(P.Drive>=0. && P.Drive<=1. && P.ClipWeight>=0. && P.ClipWeight<=1.,"anim weights");
			const bool Turning=P.Yaw>.00001 && P.Yaw<168.99999;
			const double Rail=Out ? F.FootClock : wyvern::chair::SitSeconds-F.FootClock;
			Expect(Near(P.X,6.72-.533*Ease(.09,.64,Rail)) && Near(P.Y,.424*Ease(.475,.875,Rail)),"runner stays on rail");
			R.Neck=std::max(R.Neck,std::abs(F.Look.Yaw-B.Facing));
			R.LookSpeed=std::max({R.LookSpeed,std::abs(F.Look.Yaw-Prev.Look.Yaw)/H,std::abs(F.Look.Pitch-Prev.Look.Pitch)/H});
			R.RootSpeed=std::max(R.RootSpeed,length(B.PivotM-Last.PivotM)/H);
			for (int I=0; I<Both; ++I)
			{
				const auto& Arm=F.Arm[I];
				if (Arm.Touch>=.76 && Prev.Arm[I].Touch<.76) { ++Down[I]; }
				if (Arm.Touch<.76 && Prev.Arm[I].Touch>=.76) { ++Up[I]; }
				Expect(Arm.Touch<=Arm.Brace+1.e-6,"paddle until release");
				Expect(Arm.Touch>=0. && Arm.Touch<=1. && Arm.Grip>=0. && Arm.Grip<=1.,"hand contact weights");
				if (P.Yaw>.00001)
				{
					Expect(Arm.Close==0. && Arm.Grip==0. && Arm.Pedal==0.,"release controls before turn");
				}
				const auto Heel=Foot(F,From,I==Right,0.);
				const auto OldHeel=Foot(Prev,From,I==Right,0.);
				const double S=I==Right ? 1. : -1.;
				R.FootSpeed=std::max(R.FootSpeed,length(Heel.AnkleCm-OldHeel.AnkleCm)*.01/H);
				const auto Hip=B.PivotM+Rotate({.017*P.Sitting,S*.096,-.298*P.Sitting},B.Facing);
				const auto Leg=Hip*100.-Heel.AnkleCm;
				const double Flex=SinkCm(Leg.z,Leg.x*Leg.x+Leg.y*Leg.y,79.6)*Stance(Out,P.ClipSeconds,P.Sitting);
				R.Reach=std::max(R.Reach,length(Leg)*.01);
				R.Adjusted=std::max(R.Adjusted,length(Leg-Vec3d(0.,0.,Flex))*.01);
				Expect(Heel.AnkleCm.z>=8.4,"heel above deck");
				if (Turning)
				{
					Expect(Arm.Brace==1. && Arm.Touch>.994 && P.Sitting>.994,"support on both armrests during pivot");
					Expect(std::hypot(Heel.AnkleCm.x-P.X*100.,Heel.AnkleCm.y-P.Y*100.)<37.,"heels tucked on pivot");
					Expect(Near(Heel.Facing,P.Yaw),"feet follow chair");
				}
				if (I==(Out ? Right : Left) && Arm.Brace>.99 && Arm.Grip<.05)
				{
					const auto Button=Vec3d(P.X,P.Y,0.)+Rotate({SwitchForwardCm*.01,S*SwitchAcrossCm*.01,
						(SwitchUpCm-SwitchTravelCm*Arm.Touch)*.01},P.Yaw);
					if (InView(F.Look,Eye,Button)) { R.BraceSeconds+=F.Time-Prev.Time; }
				}
			}
			Last=B;
			Prev=F;
		}
		for (int I=0; I<Both; ++I) { Expect(Down[I]==1 && Up[I]==1,"one release click per armrest"); }
		return R;
	}


	void Recenter()
	{
		double Fastest=0.,Neck=0.;
		for (const bool Out : {false,true})
		{
			for (int Az=-180; Az<=180; Az+=5)
			{
				for (int El=-80; El<=80; El+=10)
				{
					Approach A;
					A.Begin(Az,El,0.,Out);
					Start From;
					From.Facing=Approach::Entrance(Az);
					auto Prev=A.At(0.);
					Expect(std::abs(std::remainder(Prev.Look.Yaw-Az,360.))<1.e-6 && Near(Prev.Look.Pitch,El),
						"begin with the pilot's actual gaze");
					const auto End=A.At(A.Duration());
					Expect(Near(End.Time,Out ? RiseS : SitS),"rejoin at detent");
					Expect(Near(End.Look.Yaw,Out ? 195. : 0.) && Near(End.Look.Pitch,Out ? 0. : wyvern::chair::RestPitch),"ordinary handoff");
					for (double T=.01; T<A.Meet+A.Extra+.31; T+=.01)
					{
						StartT=T;
						const auto F=A.At(T);
						const auto B=Operator(F,From,.88);
						const double Delta=std::hypot((F.Look.Yaw-Prev.Look.Yaw)*std::cos(.5*Rad*(F.Look.Pitch+Prev.Look.Pitch)),
							F.Look.Pitch-Prev.Look.Pitch);
						Expect(F.Time>=Prev.Time && F.Time-Prev.Time<.01001,"no reversal or overspeed");
						Fastest=std::max(Fastest,Delta*100.);
						if (!Out) { Neck=std::max(Neck,std::abs(F.Look.Yaw-B.Facing)); }
						Prev=F;
					}
					const double Back=ReturnSeconds(Az*Rad,El*Rad);
					Expect(Back>=.356 && Back<=.964,"bounded look release");
				}
			}
		}
		Expect(Fastest<203. && Neck<72.,"no alignment snap at extreme angles");
		std::printf("P01 from 2,482 look directions: %.1f deg/s peak, %.1f deg torso to gaze\n",Fastest,Neck);
	}

	void Repeated(bool Held,double Fps)
	{
		double Remaining=Stroke::Duration-(Held ? Stroke::Retap : 0.);
		double Time=0.;
		const double Expected=Stroke::Contact-(Held ? Stroke::Retap : 0.);
		int Count=0;
		const double H=1./Fps;
		while (Remaining>-.12)
		{
			StartT=Time;
			if (Stroke::Closes(Remaining,H))
			{
				Expect(Time<=Expected+1.e-9 && Time+H>=Expected-1.e-9,"edge coincides with contact");
				++Count;
			}
			Remaining-=H;
			Time+=H;
		}
		Expect(Count==1,"a switch closes exactly once");
	}

	void Inputs(double Fps)
	{
		StartT=0.;
		Controls Stick;
		Stick.Step({-1.,1.,1.},{0.,0.,0.},0.);
		Expect(Stick.Pitch.Position==0. && Stick.Yaw.Position==0.,"paused control");
		const double Dt=1./Fps;
		for (int N=1; N<=static_cast<int>(std::ceil(.74*Fps)); ++N)
		{
			const auto Old=Stick;
			Stick.Step({1.,-1.,1.},{0.,0.,0.},Dt);
			const double Time=N*Dt;
			StartT=Time;
			const double Reference=.85*(1.-(1.+33.*Time)*std::exp(-33.*Time));
			Expect(Near(Stick.Yaw.Position,Reference,.00081),"closed-form spring response");
			Expect(Old.Yaw.Position<=Stick.Yaw.Position && Stick.Yaw.Position<=.85001,"no yaw chatter");
			Expect(Old.Bank.Position<=Stick.Bank.Position && Stick.Bank.Position<=1.,"bank monotonic");
			Expect(Old.Pitch.Position>=Stick.Pitch.Position && Stick.Pitch.Position>=-.85001,"pitch monotonic");
		}
		Expect(Near(Stick.Yaw.Position,.85) && Near(Stick.Pitch.Position,-.85) && Near(Stick.Bank.Position,1.),"demand before body");
		for (int I=0; I<3; ++I)
		{
			const double D=I==0 ? -1. : (I==1 ? 1. : 0.);
			for (int N=1; N<=static_cast<int>(std::ceil(.75*Fps)); ++N)
			{
				Stick.Step({D,D,D},{D,D,D},Dt);
				const auto LeftPlate=Rudder(false,Stick.Yaw.Position);
				const auto RightPlate=Rudder(true,Stick.Yaw.Position);
				const auto Centre=(LeftPlate.AnkleCm+RightPlate.AnkleCm)*.5;
				Expect(Near(Centre.x,BoardXCm) && Near(Centre.y,0.) && Near(Centre.z,BoardZCm),"paired rudder motion");
				Expect(Near(LeftPlate.Pitch+RightPlate.Pitch,27.72),"paired rudder angle");
				Expect(std::abs(RightPlate.AnkleCm.x-BoardXCm)<TravelCm+.001,"pressure limit");
			}
			Expect(Near(Stick.Yaw.Position,D) && Near(Stick.Pitch.Position,D) && Near(Stick.Bank.Position,D),"full reversal");
		}
		Repeated(true,Fps);
		Repeated(false,Fps);
	}

	void Dial(double Fps)
	{
		using namespace wyvern::faceplate;
		Expect(Near(Degrees(.1),-120.) && Near(Degrees(.55),0.) && Near(Degrees(1.),120.),"governor arc");
		const double Dt=1./Fps;
		Wheel W;
		for (const int Sign : {-1,1})
		{
			const double Target=Sign*120.;
			W.Step(Sign,-Target);
			const int Repeat=static_cast<int>(std::ceil(.35*Fps));
			for (int I=0; I<static_cast<int>(std::ceil(1.35*Fps)); ++I)
			{
				if (I==Repeat) { W.Step(Sign,W.CapDeg); }
				const double Prior=W.CapDeg;
				W.Advance(Dt,Target);
				Expect((W.CapDeg-Prior)*Sign>=0. && std::abs(W.CapDeg-Prior)<=.076+Dt*Wheel::PeakRate,"bounded dial rate");
				Expect(std::abs(W.TwistDeg)<=26.001 && W.PadCm>=0. && W.PadCm<=.931,"finger pad and wrist within range");
				if (W.Age<=Wheel::ReachS) { Expect(Near(W.CapDeg,-Target),"reach before moving the cap"); }
			}
			Expect(!W.Active && !W.Settling() && W.CapDeg==Target,"multi-step dial and hand settle");
			// Lose focus or leave the seat while reaching. No residual
			// twist on the column, including when grabbed during release.
			for (const double Cancel : {.036,.18,.288,.46})
			{
				W.Step(-Sign,Target);
				while (W.Active && W.Age<Cancel) { W.Advance(Dt,-Target); }
				W.Stop();
				W.Advance(Dt,-Target);
				const double Pad=W.PadCm;
				const double Wrist=W.TwistDeg;
				W.Step(Sign,W.CapDeg);
				W.Advance(0.,Target);
				Expect(Near(Pad,W.PadCm) && Near(Wrist,W.TwistDeg),"continuous re-grasp");
				W.Stop();
				const double Cap=W.CapDeg;
				for (int I=0; I<=static_cast<int>(std::ceil(Wheel::ReleaseS*Fps)); ++I) { W.Advance(Dt,Target); }
				Expect(W.CapDeg==Cap && !W.Active && !W.Settling(),"cancel during reach, turn or recovery");
			}
		}
	}

	void Bracing()
	{
		namespace Key=wyvern::helm;
		const Vec3d Eye(700.,0.,132.);
		int Misses=0;
		for (int K=Key::Start; K<=Key::Ramp; ++K)
		{
			const int Screen=Key::Display(K);
			const double Side=Screen ? 23. : -23.;
			const Vec3d At(732.,Side,107.);
			const Vec3d X=planet::normalized(Vec3d(-66.,-Side,25.));
			const Vec3d Y=planet::normalized(cross(Vec3d(0.,0.,1.),X));
			const auto Z=cross(X,Y);
			const auto Local=[&](const Vec3d& V) { return Vec3d(dot(V,X),dot(V,Y),dot(V,Z)); };
			const auto Contact=Key::ContactCm(K);
			const auto Aim=At+X*Contact.x+Y*Contact.y+Z*Contact.z-Eye;
			const double Pitch=std::atan2(Aim.z,std::hypot(Aim.x,Aim.y));
			const double Yaw=std::atan2(Aim.y,Aim.x);
			const double Brace=BracedHeadScale(Pitch,Yaw,0.);
			const auto Direction=planet::normalized(Local(Aim));
			const auto Hit=[&](const Vec3d& Shift)
			{
				double Far=150.;
				return Key::Pick(Screen,Local(Eye+Shift-At),Direction,Far);
			};
			if (Hit({4.34,0.,0.})!=K) { ++Misses; }
			for (const double A : {-4.5,0.,4.5})
			for (const double B : {-1.5,0.,1.5})
			for (const double C : {-1.5,0.,1.5})
			{
				Expect(Hit(Vec3d(A,B,C)*Brace)==K,"button centre remains selectable under acceleration");
			}
		}
		Expect(Misses>0,"test covers the actual hard-braking miss");
		Expect(BracedHeadScale(-.14,.35,0.)==1. && BracedHeadScale(-.6,1.7,0.)==1.
			&& BracedHeadScale(-.6,.7,1.)==1.,"acceleration preserved on horizon and navigator glance");
	}

	void Grip()
	{
		Expect(Glance(-.973,0.)==0. && Glance(LowPitchRad,1.)==0.,"panel read and P02 unaffected");
		const auto Shift=ShiftCm(LowPitchRad,0.);
		Expect(Near(Shift.x,8.3) && Shift.y==0. && Near(Shift.z,1.8),"look down from above both arms");
		Expect(ShiftCm(LowPitchRad,0.,-.82).y< -7.3 && ShiftCm(LowPitchRad,0.,.82).y>7.3,
			"look past the collar towards either wrist");
		Expect(length(ShiftCm(-.968,0.,.68))==0. && length(ShiftCm(LowPitchRad,1.,-1.91))==0.,
			"keep switch aim and navigator glance fixed");
		Expect(SpineCorrection(12.,0.)==0.,"ignore missing shoulder span");
		for (const auto Lean : {-21.,-19.,-15.,0.,17.,32.,49.,56.})
		{
			const double Tilt=SpineCorrection(47.*std::sin(Lean*Rad),47.*std::cos(Lean*Rad));
			const double Supported=Lean-.862*Tilt/Rad;
			Expect(Supported>=.5 && Supported<=11.8,"keep shoulders forward of the backrest and behind the eye");
			const double Rest=SpineCorrection(47.*std::sin(Lean*Rad),47.*std::cos(Lean*Rad),1.);
			const double Back=Lean-.862*Rest/Rad;
			Expect(Back<=0. && Back>=-18.5,"seated shoulders rest on the reclined pad");
		}
		Expect(!Stroke::Closes(Stroke::Duration,-1.) && Stroke::Closes(Stroke::Duration,.47),"hitch and pause");
		const auto Cabin=wyvern::helm::Cabin;
		Expect(Near(Stroke::DisplacementCm(Cabin,Stroke::Duration-.224),0.),"key still until contact");
		Expect(Near(Stroke::DisplacementCm(Cabin,Stroke::Duration-Stroke::Contact),.42),"key bottoms on detent");
		Expect(Near(Stroke::DisplacementCm(Cabin,0.),0.),"key returns to rest");
		Expect(Near(Stroke::DisplacementCm(wyvern::helm::Tint,.111),0.),"shade dial turns in its socket");
		for (const bool Starboard : {false,true})
		{
			const auto Open=OpenGripCm(Starboard,0.);
			Expect(Starboard ? Open.y>6.6 : Open.z>3.3,"clear outer grip");
			Expect(length(OpenGripCm(Starboard,1.))==0.,"close around grip");
			double Last=0.;
			for (int I=0; I<=100; ++I)
			{
				const auto Stage=Panel(Starboard,I*.01);
				Expect(Stage.Wrist>=Last && Stage.Wrist<=1.00001,"forward-moving wrist");
				if (I==0 || I==100) { Expect(length(Stage.ClearanceCm)<.00001,"endpoints unmodified"); }
				if (I==30) { Expect(Stage.Open>.98 && Stage.Point==0.,"open palm before pointing"); }
				if (I==100) { Expect(Near(Stage.Point,1.) && Near(Stage.Wrist,1.),"actual panel contact"); }
				Last=Stage.Wrist;
			}
		}
	}
}

int main()
{
	Grip();
	Bracing();
	Recenter();
	for (const bool Out : {false,true})
	{
		Latch(Out);
		for (const double Rate : {0.,15.,24.,30.,45.,60.,90.,120.,240.,1000.})
		{
			const auto R=Exercise(Out,Start{},Rate);
			Expect(R.Neck<72. && R.LookSpeed<194.,"no neck snaps");
			Expect(R.RootSpeed<1.58 && R.FootSpeed<3.25,"no stride pops");
			Expect(R.Reach<.806,"ordinary pilot reach");
			Expect(R.Adjusted<(Out ? .7995 : .792),"no long step under load");
			Expect(R.BraceSeconds>1.53,"see the working paddle");
			if (Rate==1000.)
			{
				std::printf("P01 %s: peak neck %.2f deg, look %.2f deg/s, stride %.2f m/s, "
					"leg %.3fm, support visible %.3fs\n",Out ? "rise" : "sit",R.Neck,R.LookSpeed,
					R.RootSpeed,R.Adjusted,R.BraceSeconds);
			}
			if (!Out && Rate>0.) { Inputs(Rate); Dial(Rate); }
		}
	}
	Result Peak;
	for (const double X : {5.03,5.15,5.54,5.84})
	{
		for (const double Y : {-.24,.0,.22,.67})
		{
			for (const double A : {-20.,0.,24.})
			{
				Start Offset;
				Offset.PivotM={X,Y,.88};
				Offset.Facing=A;
				for (int I=0; I<Both; ++I) { Offset.HeelsM[I]=Offset.PivotM+Rotate({0.,I==Right ? .14 : -.14,-.79},A); }
				const auto R=Exercise(false,Offset,120.);
				Peak.Neck=std::max(Peak.Neck,R.Neck);
				Peak.RootSpeed=std::max(Peak.RootSpeed,R.RootSpeed);
				Peak.FootSpeed=std::max(Peak.FootSpeed,R.FootSpeed);
				Peak.Reach=std::max(Peak.Reach,R.Reach);
				Peak.Adjusted=std::max(Peak.Adjusted,R.Adjusted);
			}
		}
	}
	Expect(Peak.Neck<75. && Peak.RootSpeed<1.8 && Peak.FootSpeed<3.85,"off-centre approach");
	Expect(Peak.Adjusted<.793 && Peak.Reach-Peak.Adjusted>.04,"off-centre runner support");
	std::printf("Aisle reach %.3fm, with weight transfer %.3fm\n",Peak.Reach,Peak.Adjusted);
	std::printf("Wyvern transfer: %d checks\n",Checks);
	return 0;
}
