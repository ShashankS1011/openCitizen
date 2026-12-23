#pragma once

#include "PlanetTypes.h"
#include "SpacePilotChair.h"
#include "SpaceWyvernHelm.h"

#include <algorithm>
#include <cmath>

// Wyvern P01. Position and view share the actual seat clock. Separating
// contacts from the animation take lets the operator climb in from either
// side of the aisle without sliding planted hands with the pelvis.
// Chair positions are in ship metres. Control geometry uses centimetres.
namespace wyvern::transfer
{
	using planet::Vec3d;
	using chair::Ease;
	constexpr double Rad = .017453292519943295;
	constexpr double SitS = 4.03;
	constexpr double RiseS = 3.85;
	constexpr double LeaveStops = .82;

	struct Knot { double Time,Value; };

	// C1 shape-preserving interpolation. Stops at a change of direction,
	// keeps moving through intermediate targets, never overshoots a stop.
	inline double Slope(double A,double B)
	{
		return A*B<=0. ? 0. : 2.*A*B/(A+B);
	}

	template<std::size_t N>
	inline double Track(const Knot (&Keys)[N],double T)
	{
		if (T<=Keys[0].Time) { return Keys[0].Value; }
		if (T>=Keys[N-1].Time) { return Keys[N-1].Value; }
		std::size_t I=1;
		while (T>Keys[I].Time) { ++I; }
		const auto& A=Keys[I-1];
		const auto& B=Keys[I];
		const double Dt=B.Time-A.Time;
		const double U=(T-A.Time)/Dt;
		const double V=1.-U;
		const double Speed=(B.Value-A.Value)/Dt;
		const double M=I>1 ? Slope(Speed,(A.Value-Keys[I-2].Value)/(A.Time-Keys[I-2].Time)) : 0.;
		const double K=I+1<N ? Slope(Speed,(Keys[I+1].Value-B.Value)/(Keys[I+1].Time-B.Time)) : 0.;
		return A.Value*V*V*(1.+2.*U)+B.Value*U*U*(1.+2.*V)+Dt*U*V*(M*V-K*U);
	}

	inline Vec3d Horizontal(double YawDeg)
	{
		return {std::cos(YawDeg*Rad),std::sin(YawDeg*Rad),0.};
	}

	inline Vec3d Rotate(const Vec3d& Point,double YawDeg)
	{
		const auto F=Horizontal(YawDeg);
		return {F.x*Point.x-F.y*Point.y,F.y*Point.x+F.x*Point.y,Point.z};
	}

	inline double Span(double Start,double Finish,double Time)
	{
		return std::clamp((Time-Start)/(Finish-Start),0.,1.);
	}

	// Play the existing synchronized sit / stand and runner takes, with
	// an extra beat for the operator to catch and release the paddles.
	inline double SeatTime(double Seconds,bool Rising)
	{
		if (Rising)
		{
			return .09*Span(.55,LeaveStops,Seconds)+.785*Span(LeaveStops,1.62,Seconds)
				+1.06*Span(1.62,2.74,Seconds)+1.045*Span(2.74,RiseS,Seconds);
		}
		return 1.305*Span(0.,1.52,Seconds)+1.06*Span(1.52,2.68,Seconds)
			+.785*Span(2.68,3.48,Seconds)+.09*Span(3.48,SitS,Seconds);
	}

	enum Side : int { Left, Right, Both };
	struct Hold
	{
		double Brace = 0.;
		double Touch = 0.;
		double Grip = 1.;
		double Close = 1.;
		double Pedal = 1.;
	};

	struct View
	{
		double Yaw = 0.;
		double Pitch = chair::RestPitch;
		double Roll = 0.;
		double Widen = 0.;
		double ForwardM = .14;
		double RightM = 0.;
		double DipM = 0.;
	};

	struct Frame
	{
		chair::Pose Seat;
		Hold Arm[Both];
		View Look;
		double Time = 0.;
		double FootClock = 0.;
		bool Rising = false;
	};

	inline View Look(double T,bool Rising)
	{
		// Lead with the port hand on approach. Watch the starboard hand
		// return to its support when getting up. Keep the two glances on
		// opposite sides of straight ahead to avoid a full camera turn.
		constexpr Knot InYaw[] = {{0.,0.},{.24,17.},{.68,83.},{.95,102.},{1.39,109.},
			{1.61,100.},{1.95,58.},{2.25,4.},{2.53,-38.},{2.78,-56.},{3.21,-51.},{3.51,-47.},{3.83,-14.},{SitS,0.}};
		constexpr Knot InPitch[] = {{0.,0.},{.25,-13.},{.69,-47.},{1.21,-74.},{1.63,-79.},
			{1.87,-77.},{2.41,-79.},{2.87,-79.},{3.36,-75.},{3.55,-65.},{3.87,-16.8},{SitS,chair::RestPitch}};
		constexpr Knot OutYaw[] = {{0.,0.},{.24,15.},{.54,47.},{.98,61.},
			{1.59,64.},{1.91,98.},{2.22,151.},{2.58,189.},{2.83,199.},{3.30,194.},{RiseS,195.}};
		constexpr Knot OutPitch[] = {{0.,chair::RestPitch},{.28,-36.},{.56,-65.},{1.05,-78.},{1.54,-77.},
			{2.,-75.},{2.59,-44.},{2.94,-18.},{3.27,-12.},{RiseS,0.}};
		View Eye;
		Eye.Yaw=Rising ? Track(OutYaw,T) : Track(InYaw,T);
		Eye.Pitch=Rising ? Track(OutPitch,T) : Track(InPitch,T);
		const double Down=Ease(8.,53.,-Eye.Pitch);
		const double Seated=Rising ? 1.-Ease(2.75,3.73,T) : Ease(.42,1.61,T);
		Eye.Roll=(Rising ? -1. : 1.)*1.12*Down;
		Eye.Widen=5.8*Down;
		Eye.ForwardM=.09+(chair::EyeAhead-.09)*Seated-.088*Down;
		Eye.RightM=(Rising ? 1. : -1.)*.027*Down;
		Eye.DipM=.028*Down+.026*(Rising ? chair::Pulse(2.89,3.72,T) : chair::Pulse(.6,1.41,T));
		return Eye;
	}

	inline Frame Sample(double Seconds,bool Rising)
	{
		Frame F;
		const double T=std::clamp(Seconds,0.,Rising ? RiseS : SitS);
		F.Time=T;
		F.Rising=Rising;
		F.FootClock=SeatTime(T,Rising);
		F.Seat=chair::Sample(F.FootClock,Rising);
		F.Look=Look(T,Rising);
		F.Seat.EyeYaw=F.Look.Yaw;
		F.Seat.EyePitch=F.Look.Pitch;
		F.Seat.EyeDip=F.Look.DipM;
		for (int I=0; I<Both; ++I)
		{
			auto& Hand=F.Arm[I];
			if (Rising)
			{
				const double Start=T-(I==Right ? .083 : 0.);
				Hand.Grip=1.-Ease(.191,.642,Start);
				Hand.Close=1.-Ease(.137,.307,Start);
				Hand.Brace=1.-Ease(2.978,3.331,T+(I==Right ? .108 : 0.));
				Hand.Touch=Ease(.618,.736,Start)*(1.-Ease(2.89,3.046,T+(I==Right ? .11 : 0.)));
				Hand.Pedal=1.-Ease(.19,.73,Start);
			}
			else
			{
				const double Start=T-(I==Left ? .104 : 0.);
				Hand.Brace=Ease(.532,1.228,T-(I==Right ? .098 : 0.));
				Hand.Touch=Ease(1.239,1.412,T-(I==Right ? .098 : 0.))*(1.-Ease(2.683,2.868,Start));
				Hand.Grip=Ease(2.795,3.512,Start);
				Hand.Close=Ease(3.389,3.608,Start);
				Hand.Pedal=Ease(2.858,3.479,Start);
			}
			F.Seat.Grasp[I]=Hand.Grip;
		}
		F.Seat.Hands=std::min(F.Arm[Left].Brace,F.Arm[Right].Brace);
		F.Seat.Pedals=std::max(F.Arm[Left].Pedal,F.Arm[Right].Pedal);
		return F;
	}

	// Rejoin the take at its first hand support. In particular, a pilot
	// looking far to port must have time to look across the cockpit.
	// Interpolating a large, fixed quaternion correction on top of the
	// original swing would superimpose both angular velocities.
	struct Approach
	{
		double Yaw=0., Pitch=0., Roll=0.;
		double Meet=1.075;
		double Extra=0.;
		double Blend=0.;
		bool Rising=false;

		static double Entrance(double Angle) { return 100.+std::remainder(Angle-100.,360.); }

		void Begin(double FromYaw,double FromPitch,double FromRoll,bool Out)
		{
			Rising=Out;
			Yaw=Out ? FromYaw : Entrance(FromYaw);
			Pitch=FromPitch;
			Roll=FromRoll;
			Meet=Out ? .74 : 1.075;
			const auto Goal=Look(Meet,Out);
			const double Length=std::hypot(Yaw-Goal.Yaw,Pitch-Goal.Pitch);
			const double Offset=std::hypot(Yaw,Pitch-(Out ? chair::RestPitch : 0.));
			Blend=Ease(0.,35.,Offset);
			Extra=std::max(0.,Length/131.-Meet)*Blend;
		}

		double Duration() const { return (Rising ? RiseS : SitS)+Extra; }

		double Clock(double Elapsed) const
		{
			const double DurationS=Meet+Extra;
			if (Extra<=0. || Elapsed>=DurationS) { return Elapsed-Extra; }
			const double U=Span(0.,DurationS,Elapsed);
			// Match the authored animation rate at the join. A longer
			// initial turn starts a little more slowly.
			const double R=Meet/DurationS;
			return Meet*U-Extra*U*U*(1.-U)
				-Meet*(1.-R)*U*(1.-U)*(1.-U);
		}

		Frame At(double Elapsed) const
		{
			auto F=Sample(Clock(Elapsed),Rising);
			const double End=Meet+Extra;
			if (Elapsed>=End) { return F; }
			const double U=Span(0.,End,Elapsed);
			const double V=1.-U;
			const double Fade=V*V*(1.+2.*U);
			const auto Goal=Look(Meet,Rising);
			const auto After=Look(Meet+.0001,Rising);
			const auto Join=[=,this](double From,double Initial,double Take,double Target,double Following)
			{
				const double SlopeAtEnd=(Following-Target)*10000.;
				const double Direct=Target+Fade*(From-Target)-End*U*U*V*SlopeAtEnd;
				const double Small=Take+Fade*(From-Initial);
				return Small+(Direct-Small)*Blend;
			};
			auto& Gaze=F.Look;
			Gaze.Yaw=Join(Yaw,0.,Gaze.Yaw,Goal.Yaw,After.Yaw);
			Gaze.Pitch=Join(Pitch,Rising ? chair::RestPitch : 0.,Gaze.Pitch,Goal.Pitch,After.Pitch);
			Gaze.Roll+=Roll*Fade;
			F.Seat.EyePitch=Gaze.Pitch;
			F.Seat.EyeYaw=Gaze.Yaw;
			return F;
		}
	};

	inline double ReturnSeconds(double YawRad,double PitchRad)
	{
		return std::clamp(std::hypot(YawRad,PitchRad)/3.18,.356,.964);
	}

	// Measured from the fitted pilot glove and the two padded supports.
	// Angle vectors are expressed in the seat spindle's frame.
	constexpr double SwitchTravelCm=.78;
	constexpr double SwitchUpCm=70.78;
	constexpr double SwitchForwardCm=10.74;
	constexpr double SwitchAcrossCm=34.15;
	constexpr float CushionCurl[5][3] = {
		{-17.f,1.f,4.f},{.41f,1.f,0.f},{.1f,2.f,.4f},{1.3f,1.f,.1f},{5.7f,5.f,1.4f}
	};

	// Allow for the extra finger padding on the flight suit. Keep
	// the joint over the knuckle a little more open than the bare
	// hand fit. The thumb must remain on its original key centre.
	inline float GloveAllowance(bool Starboard,int Finger)
	{
		constexpr float Degrees[Both][5]={{0.f,-6.f,-5.4f,-5.5f,-4.2f},
			{0.f,-7.2f,-5.7f,-6.4f,-5.9f}};
		return Degrees[Starboard ? Right : Left][Finger];
	}

	// The column opens to starboard, the throttle opens upward.
	// Provide room for the tips to pass around the ends before
	// wrapping them underneath the bars.
	inline Vec3d OpenGripCm(bool Starboard,double Closed)
	{
		const double Clear=1.-Ease(.147,.995,Closed);
		return (Starboard ? Vec3d(1.1,6.7,1.3) : Vec3d(1.2,.57,3.4))*Clear;
	}

	struct Reach
	{
		double Open;
		double Point;
		double Wrist;
		Vec3d ClearanceCm;
	};

	inline Reach Panel(bool Starboard,double Blend)
	{
		const double U=std::clamp(Blend,0.,1.);
		const double Clear=Ease(.0,.317,U);
		const double Aim=Ease(.311,.982,U);
		const double Wrist=1.189*U*U/(U+.189);
		return {Clear,Aim,Wrist,OpenGripCm(Starboard,0.)*(Clear*(1.-Ease(.29,.826,U)))};
	}

	// Reuse the travel profile of the panel. At 250 ms the hand
	// reaches the cap, the switch closes as the plunger bottoms.
	struct Stroke
	{
		static constexpr double Duration=.372;
		static constexpr double Contact=.259;
		static constexpr double Retap=.094;
		static constexpr double Retract=.25;
		static bool Closes(double Before,double Dt)
		{
			return Before>Duration-Contact && Before-std::max(0.,Dt)<=Duration-Contact;
		}
		static double DisplacementCm(int Key,double Remaining)
		{
			if (helm::WindowControl(Key)) { return helm::PressCm(Key,Remaining); }
			// Wait for the last centimetre of reach. The legacy key
			// started descending while the finger was still in space.
			return .42*Ease(Contact-.034,Contact,Duration-Remaining)*Ease(.0,.058,Remaining);
		}
	};

	struct Palm
	{
		Vec3d WristCm;
		Vec3d Along;
		Vec3d Across;
		Vec3d ReachCm;
	};

	inline Palm Support(const Hold& H,bool Starboard)
	{
		const double S=Starboard ? 1. : -1.;
		const double Free=1.-H.Touch;
		const double Cross=4.*H.Grip*(1.-H.Grip);
		const double Settle=4.*H.Brace*(1.-H.Brace);
		const Vec3d Around=OpenGripCm(Starboard,H.Close)*Ease(.51,.822,H.Grip);
		return {{-4.4+5.3*Settle,34.6*S,76.115+.32*Free+13.4*Settle},
			{1.,-.131*S,-.0134+.029*Free-.18*Settle},{0.,1.,0.},
			// Swing outside the ribs. An inward path takes the elbow
			// through the seat and inverts its bend as the wrist lifts.
			Around+Vec3d(2.*Cross,S*4.8*Cross,13.8*Cross)};
	}

	inline double Armrest(const Hold& H)
	{
		return Ease(.32,.8,H.Brace)*(1.-Ease(.05,.91,H.Grip));
	}

	// The captured bench has no seat back. It allows a much deeper
	// fold and reclines through P01's padded bolsters after the dip.
	// Limit the shoulder line in the pilot's own vertical plane. The
	// three spine joints turn about 6 cm above the pelvis on average.
	// Once seated the back rests on the pad, which leans 14 degrees aft.
	inline double SpineCorrection(double ForwardCm,double UpCm,double Seated=0.)
	{
		if (UpCm<14.) { return 0.; }
		const double Angle=std::atan2(ForwardCm,UpCm)/Rad;
		const double Braced=6.+5.*std::tanh((Angle-8.)/11.);
		const double Rested=-14.+2.*std::tanh(Angle/11.);
		const double On=std::clamp(Seated,0.,1.);
		return std::clamp(1.145*(Angle-(Braced+(Rested-Braced)*On)),-26.,52.+22.*On)*Rad;
	}

	struct Start
	{
		Vec3d PivotM{5.15,.22,.88};
		Vec3d HeelsM[Both]{{5.15,.08,.09},{5.15,.36,.09}};
		double Facing=0.;
		double CameraM=.73;
		double AheadM=.113;
	};

	struct Body
	{
		Vec3d PivotM;
		double Facing;
	};

	inline double KneeBendM(const Frame& F)
	{
		// At each planted step let the hips absorb the difference
		// between stride length and a straight leg. Release as the
		// weight comes onto the cushion.
		constexpr Knot Dip[]={{0.,0.},{.103,.021},{.206,.043},{.372,.024},{.494,.015},
			{.656,.033},{.776,.029},{.881,.017},{.969,.019},{1.15,0.}};
		return F.Rising ? 0. : Track(Dip,F.Time);
	}

	// The incoming stride can be longer than the take if the pilot
	// activated P01 near the opposite jamb. Use the actual thigh,
	// calf and heel positions to give way through the hips until the
	// knee can bend. The animated weight shift remains intact.
	inline double Stance(bool Rising,double Seconds,double Sitting)
	{
		const double Age=Rising ? 2.5-Seconds : Seconds-25./30.;
		return Ease(0.,.173,Age)*(1.-std::clamp(Sitting,0.,1.));
	}

	inline double SinkCm(double VerticalCm,double LateralSqCm,double LengthCm)
	{
		if (LengthCm<20. || VerticalCm<15.) { return 0.; }
		const double Reach=LengthCm*.992;
		const double Required=VerticalCm-std::sqrt(std::max(0.,Reach*Reach-LateralSqCm));
		// Round the transition to a fully planted foot across 8 mm.
		const double Band=std::clamp(Required+.4,0.,.8);
		return std::min(6.7,std::max(0.,Required-.4)+Band*Band/1.6);
	}

	inline Body Operator(const Frame& F,const Start& From,double HeightM)
	{
		const auto& P=F.Seat;
		const Vec3d Hip=Vec3d(P.X,P.Y,HeightM)+Horizontal(P.Yaw)*P.BodyForward;
		if (F.Rising || F.Time>=1.52) { return {Hip,P.BodyYaw}; }
		// The take begins 1.021 m behind the seated root. Warp that
		// trajectory between the operator's actual position and cushion
		// without shunting sideways to an imaginary starting point.
		const double Recline=(chair::SeatedForward-chair::BenchForward)*P.Sitting;
		const double Step=std::clamp((P.BodyForward-Recline-chair::BenchForward)/1.021,0.,1.);
		const Vec3d End=Vec3d(P.X,P.Y,HeightM)+Horizontal(P.Yaw)*(chair::BenchForward+Recline);
		const Vec3d Root=End+(From.PivotM-End)*Step;
		const double Correction=(10.9+From.Facing)*std::clamp((169.-P.BodyYaw)/179.9,0.,1.);
		// A diagonal approach from port needs a longer turn than the
		// forward capture. Keep the neck within reach of the shoulders.
		const double Direct=P.BodyYaw+Correction;
		const double Turn=From.Facing+(169.-From.Facing)*Ease(.0,1.076,F.Time);
		const double Wide=Ease(.0,32.,-From.Facing)+Ease(160.,220.,From.Facing);
		const double Yaw=Direct+(Turn-Direct)*Wide;
		const double Neck=F.Look.Yaw-Yaw;
		const double Over=std::max(0.,std::abs(Neck)-67.);
		const double Follow=Over*Over/(Over+5.)*Ease(.0,.27,F.Time)*(1.-Ease(1.03,1.28,F.Time));
		return {Root-Vec3d(0.,0.,KneeBendM(F)),Yaw+std::copysign(Follow,Neck)};
	}

	inline Vec3d EyeM(const Frame& F,const Body& B,const Start& From,double CockpitM)
	{
		const auto& View=F.Look;
		const double Height=B.PivotM.z+From.CameraM+.68*KneeBendM(F)+(F.Rising ? .03 : .0);
		const double Z=Height+(CockpitM-Height)*F.Seat.Sitting-View.DipM;
		const double X=View.ForwardM+(From.AheadM-.09)*(1.-F.Seat.Sitting);
		// See the release past the near shoulder. Keep the eyes out of
		// the open neck of the suit as the pilot dips toward the armrest.
		const double Lean=Ease(21.,68.,-View.Pitch)*Ease(.09,.92,F.Seat.Sitting);
		const double Side=F.Rising ? 1. : -1.;
		const Vec3d Natural=Rotate({X,View.RightM,0.},View.Yaw);
		const Vec3d Over=Rotate({.251,.184*Side,.042},B.Facing);
		Vec3d Eye=Natural+(Over-Natural)*Lean;
		if (!F.Rising)
		{
			// As the gaze turns towards the left release, keep the
			// eye ahead of the shoulders, not behind the suit collar.
			const double Lead=Ease(.216,.658,F.Time)*(1.-Ease(1.074,1.5,F.Time));
			Eye=Eye+(Rotate({.268,-.155,.019},B.Facing)-Eye)*Lead;
		}
		return Vec3d(B.PivotM.x,B.PivotM.y,Z)+Eye;
	}

	// A deeper glance than normal panel reading admits both forearms
	// into view. The shoulder look towards P02 stays on its own track.
	constexpr double LowPitchRad=-1.405;
	inline double Glance(double PitchRad,double Shoulder)
	{
		return Ease(.974,1.382,-PitchRad)*(1.-std::clamp(Shoulder,0.,1.));
	}

	inline Vec3d ShiftCm(double PitchRad,double Shoulder,double YawRad=0.)
	{
		// Lead the turned head over the chosen hand. Leave the
		// normal panel sightline still for accurate switch selection.
		return Vec3d(8.3,10.6*std::sin(YawRad),1.8)*Glance(PitchRad,Shoulder);
	}

	// Brace against the brow when looking down at the switch rails.
	// A hard stop would otherwise translate the pilot's eye farther
	// than a button radius in the final few frames before contact.
	// Keep a hint of acceleration, and all of it at the horizon or P02.
	inline double BracedHeadScale(double PitchRad,double YawRad,double Shoulder)
	{
		const double Down=Ease(.172,.382,-PitchRad)*(1.-Ease(1.071,1.35,std::abs(YawRad)));
		return 1.-.86*Down*(1.-std::clamp(Shoulder,0.,1.));
	}

	// Spring-centred controls with a little inertia. The pilot moves
	// the stick before the hull rotates. The simulator remains the
	// only source of the actual ship dynamics.
	struct Axis
	{
		double Position = 0.;
		double Speed = 0.;

		void Advance(double Demand,double Dt,double Rate)
		{
			const double Request=std::clamp(Demand,-1.,1.);
			if (Dt<=0.) { return; }
			const double Drift=Position-Request;
			const double A=Speed+Rate*Drift;
			const double k=std::exp(-Rate*Dt);
			const double Next=Request+(Drift+A*Dt)*k;
			Position=std::clamp(Next,-1.,1.);
			Speed=Position==Next ? (Speed-Rate*A*Dt)*k : 0.;
			if (std::abs(Position-Request)<.0008 && std::abs(Speed)<.015)
			{
				Position=Request;
				Speed=0.;
			}
		}
	};

	struct Controls
	{
		Axis Pitch,Bank,Yaw;
		void Step(const Vec3d& Command,const Vec3d& Response,double Dt)
		{
			const auto Rate=Command*.85+Response*.15;
			Pitch.Advance(Rate.y,Dt,40.);
			Bank.Advance(Rate.x+.19*Rate.z,Dt,39.);
			Yaw.Advance(Rate.z,Dt,33.);
		}
	};

	struct Shoe
	{
		Vec3d AnkleCm;
		double Facing;
		double Pitch;
	};

	constexpr double SoleCm=8.31;
	constexpr double DeckCm=9.05;
	constexpr double BoardXCm=730.1;
	constexpr double BoardYCm=16.;
	constexpr double BoardZCm=14.;
	constexpr double TravelCm=4.7;

	// The padded stops follow the actual command. Return the ankle,
	// not the shoe bottom, for the existing two-bone leg solver.
	inline Shoe Rudder(bool Starboard,double Demand)
	{
		const double S=Starboard ? 1. : -1.;
		const double A=S*std::clamp(Demand,-1.,1.);
		return {{BoardXCm+TravelCm*A,BoardYCm*S,BoardZCm-.81*A},0.,13.86-3.62*A};
	}

	inline Shoe Stride(const Shoe& From,const Shoe& To,double Time,double Lo,double Hi,
		const Vec3d& ArcCm,double RollDeg)
	{
		const double Phase=Span(Lo,Hi,Time);
		const double U=Ease(.055,.945,Phase);
		const double Lift=16.*Phase*Phase*(1.-Phase)*(1.-Phase);
		return {From.AnkleCm+(To.AnkleCm-From.AnkleCm)*U+ArcCm*Lift,
			From.Facing+(To.Facing-From.Facing)*U,From.Pitch+(To.Pitch-From.Pitch)*U+RollDeg*Lift};
	}

	inline Shoe Foot(const Frame& F,const Start& From,bool Starboard,double RudderCommand)
	{
		const int I=Starboard ? Right : Left;
		const double S=Starboard ? 1. : -1.;
		const auto& P=F.Seat;
		const Vec3d PivotCm(P.X*100.,P.Y*100.,0.);
		const Shoe Tucked{PivotCm+Rotate({34.2,S*12.5,17.5},P.Yaw),P.Yaw,-8.};
		const double T=F.Time-(F.Rising ? .31 : 0.);
		if (F.Rising && T>=2.43)
		{
			const Shoe Floor{{Starboard ? 546. : 571.,Starboard ? 42. : 62.,DeckCm},169.,0.};
			const Shoe Heel=Stride(Tucked,Floor,T,2.43,Starboard ? 2.876 : 2.81,{0.,0.,4.1},4.);
			const Shoe Finish{{Starboard ? 550. : 531.,Starboard ? 47. : 72.,DeckCm},195.,0.};
			return Stride(Heel,Finish,T,Starboard ? 3.19 : 3.088,3.515,
				{0.,0.,Starboard ? .48 : 6.3},Starboard ? .2 : -7.);
		}
		if (!F.Rising && T<=1.52)
		{
			const Shoe Initial{From.HeelsM[I]*100.,From.Facing,0.};
			const Shoe Plant{PivotCm+Rotate({41.,S*11.77,DeckCm},P.Yaw),P.Yaw,0.};
			// Follow a tight turn, not a straight march. Keep one heel
			// down between strides. Clear both feet before the swivel.
			const Vec3d End=PivotCm+Rotate({14.,0.,0.},P.Yaw);
			const Vec3d Root=From.PivotM*100.;
			const auto Centre=Root+(End-Root)*(Starboard ? .493 : .839);
			const Shoe Step{{Centre.x+(Starboard ? -9.8 : 4.6),Centre.y+(Starboard ? 5.4 : 12.3),DeckCm},
				Starboard ? 76.+.54*From.Facing : 135.+.17*From.Facing,0.};
			Shoe Heel=Stride(Initial,Step,T,Starboard ? .0 : .153,Starboard ? .327 : .726,
				{Starboard ? 3. : 10.1,Starboard ? 3.4 : -4.2,8.7},-5.8);
			Heel=Stride(Heel,Plant,T,Starboard ? .636 : .96,Starboard ? 1.035 : 1.207,
				{0.,Starboard ? -4. : 2.7,Starboard ? 6.7 : 3.3},-3.);
			return Stride(Heel,Tucked,T,Starboard ? 1.142 : 1.197,1.507,{0.,0.,1.6},3.);
		}
		return Stride(Tucked,Rudder(Starboard,RudderCommand),F.Arm[I].Pedal,0.,1.,{0.,0.,7.8},-2.1);
	}
}
