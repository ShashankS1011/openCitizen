#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// A passing glance has an onset, a hold and a refractory period. Keep the
// phase on the resident so two people at a counter don't turn in unison.
// Occlusion checks only run for a visitor in the front cone and within reach.
namespace SpaceAttention
{
	bool WalkingTurns();

	// The path sets a short visual lead. Only the acceleration that
	// survives the pavement solver can bank the body into the curve.
	struct FRounding
	{
		double Preview=0., Bank=0., Shoulders=0.;
		double LastForward=0., LastSide=0.;
		bool Measured=false;

		static double Ahead(double Distance,double Turn,double Speed)
		{
			if (Speed<42. || std::abs(Turn)<.135 || std::abs(Turn)>2.10) { return 0.; }
			const double Reach=std::clamp(.92*Speed,88.,165.);
			const double T=std::clamp((Reach-Distance)/(.56*Reach),0.,1.);
			return .224*std::clamp(Turn,-1.51,1.51)*T*T*(3.-2.*T);
		}

		void Advance(double Dt,double Yaw,double Forward,double Side)
		{
			if (!(Dt>1.e-4 && Dt<.24 && std::abs(Yaw)<.68 && std::isfinite(Forward+Side+Preview)))
			{
				*this={};
				return;
			}
			// Compare both velocities in today's tangent basis. Turning
			// to watch a passerby without bending the path adds no bank.
			const double Prior=LastSide*std::cos(Yaw)-LastForward*std::sin(Yaw);
			const double Across=Measured ? (Side-Prior)/Dt : 0.;
			const double Pace=std::clamp((Forward-22.)/58.,0.,1.)
				* std::clamp((260.-Forward)/45.,0.,1.);
			const double Lean=-std::clamp(.26*std::atan2(Across,981.),-.086,.086)*Pace;
			const double Turn=std::clamp(.162*Preview+.027*Yaw/Dt,-.098,.098)*Pace;
			const double Response=1.-std::exp(-12.*Dt);
			Bank+=std::clamp((Lean-Bank)*Response,-.51*Dt,.51*Dt);
			Shoulders+=std::clamp((Turn-Shoulders)*Response,-.64*Dt,.64*Dt);
			LastForward=Forward;
			LastSide=Side;
			Measured=true;
		}

		bool Active() const { return std::abs(Bank)+std::abs(Shoulders)>.001; }
	};

	// A quick check of the pedestrian who is closing on the same corner.
	// Use the existing avoidance scan, keep one subject and release them
	// before they pass the shoulder. A visitor or conversation takes priority.
	struct FPassing
	{
		double Remaining=0., Cooldown=0., Sight=0.;
		std::uint32_t Subject=0, Count=0;

		double Score(std::uint32_t Who,double Range,double Ahead,double Closing,std::uint32_t Seed) const
		{
			const bool Watching=Remaining>0.;
			const double Reach=184.+((Seed*0x9e3779b9u)>>26);
			if (!(Range>53. && Ahead>Range*(Watching ? .26 : .56))) { return 0.; }
			if (Watching) { return Who==Subject && Range<260. ? 1. : 0.; }
			if (Cooldown>0. || Range>Reach || Closing<51.) { return 0.; }
			return std::min(Closing,285.)/Range;
		}

		template<class TVisible>
		bool Advance(double Dt,std::uint32_t Seed,bool Available,std::uint32_t Who,TVisible CanSee)
		{
			if (!(Dt>0. && Dt<.24)) { *this={}; return false; }
			Cooldown=std::max(0.,Cooldown-Dt);
			Remaining=std::max(0.,Remaining-Dt);
			Sight-=Dt;
			if (!Available || (Remaining>0. && Subject!=Who))
			{
				Remaining=0.;
				return false;
			}
			if (Remaining<=0. && Cooldown>0.) { return false; }
			if (Remaining<=0. || Sight<=0.)
			{
				if (!CanSee())
				{
					Remaining=0.;
					Cooldown=.41;
					return false;
				}
				Sight=.163;
			}
			if (Remaining<=0.)
			{
				const std::uint32_t Code=(Seed^(++Count*0x9e3779b9u))*0x85ebca6bu;
				Subject=Who;
				Remaining=.32+.22*((Code>>4)&255u)/255.;
				Cooldown=Remaining+2.2+1.47*((Code>>16)&255u)/255.;
			}
			return true;
		}
	};

	struct FEncounter
	{
		float Remaining = 0.f;
		float Cooldown = 0.f;
		float VisibilityTimer = 0.f;
		std::uint32_t Cycle = 0;

		template<class TVisible>
		bool Update(double Dt, double DistanceCm, double Cosine, bool Service,
			bool Acknowledged, std::uint32_t Seed, TVisible CanSee)
		{
			const float Step = static_cast<float>(std::clamp(Dt, 0., .25));
			Remaining = std::max(0.f,Remaining-Step);
			Cooldown = std::max(0.f,Cooldown-Step);
			VisibilityTimer -= Step;
			const double Limit = Service ? 448. : (Acknowledged ? 340. : 214.);
			const bool Holding = Remaining > 0.f;
			if (DistanceCm > Limit + (Holding ? 53. : 0.) || Cosine < (Holding ? .19 : .47))
			{
				Remaining = 0.f;
				VisibilityTimer = 0.f;
				if (DistanceCm > 640.) { Cooldown = 0.f; }
				return false;
			}
			if (!Holding && Cooldown > 0.f) { return false; }
			if (VisibilityTimer <= 0.f)
			{
				if (!CanSee())
				{
					Remaining = 0.f;
					Cooldown = .37f;
					return false;
				}
				VisibilityTimer = .27f;
			}
			if (!Holding)
			{
				const std::uint32_t Mixed = (Seed ^ (++Cycle * 0x9e3779b9u))*0x85ebca6bu;
				const float Interest = static_cast<float>((Mixed>>12)&1023u)/1023.f;
				const float Pause = static_cast<float>((Mixed>>2)&1023u)/1023.f;
				Remaining = Service ? 2.7f+1.55f*Interest : .54f+.87f*Interest+(Acknowledged ? .43f : 0.f);
				Cooldown = Remaining + (Service ? .85f+1.45f*Pause : 2.85f+3.1f*Pause);
			}
			return true;
		}
	};

	// A passer-by's eyes and head can answer a small change in bearing.
	// Larger turns need time to get a foot clear. Use the relative angle
	// around the local up axis so turning through 180 degrees is unambiguous.
	struct FAddress
	{
		double Rate = 0., Delay = 0., SinceWalking = 1.;
		bool Engaged = false, Returning = false, Turning = false;

		bool Advance(double Dt,double Bearing,double Speed,bool Addressed,std::uint32_t Seed,double& Delta)
		{
			Delta=0.;
			if (!(Dt>0. && std::isfinite(Dt+Bearing+Speed)) || Speed>=13.)
			{
				*this={};
				SinceWalking=0.;
				return false;
			}
			const double Time=std::min(.09,Dt);
			if (std::abs(Bearing)>2.85 && std::abs(Rate)>.10 && Rate*Bearing<0.)
			{
				Bearing=std::copysign(6.283185307179586-std::abs(Bearing),Rate);
			}
			SinceWalking+=Time;
			const double Tone=double((Seed*0x9e3779b9u)>>24)/255.;
			if (Addressed!=Engaged)
			{
				Engaged=Addressed;
				Returning=!Addressed;
				Turning=false;
				// Let the eyes find the visitor first. Give a walker a
				// chance to land the second foot before pivoting.
				Delay=Engaged ? std::max(.068+.057*Tone,.244-SinceWalking) : .137+.16*Tone;
			}
			if (!Engaged && !Returning) { return false; }
			if (Delay>0.)
			{
				Delay-=Time;
				Rate=0.;
				return true;
			}
			const double Stance=Engaged ? .088+.081*Tone : 0.;
			const double Error=std::max(0.,std::abs(Bearing)-Stance);
			if (Error>(Engaged ? .246 : .013)) { Turning=true; }
			if (!Turning || Error<.003)
			{
				if (Returning) { Returning=false; }
				Rate=0.;
				Turning=false;
				return true;
			}
			const double Direction=Bearing<0. ? -1. : 1.;
			// Limit acceleration at both ends of the step and respect
			// momentum if the listener changes direction mid-turn.
			const double Accel=8.7+2.7*Tone;
			const double Top=2.03+.30*Tone;
			double Left=Time;
			while (Left>1.e-7)
			{
				const double Step=std::min(1./90.,Left);
				const double ToGo=std::max(0.,Error-Delta*Direction);
				const double Desired=Direction*std::min(Top,std::sqrt(1.65*Accel*ToGo));
				const double Next=std::clamp(Desired,Rate-Accel*Step,Rate+Accel*Step);
				Delta+=.5*Step*(Rate+Next);
				Rate=Next;
				Left-=Step;
				if (Delta*Direction>=Error)
				{
					Delta=Direction*Error;
					Rate=0.;
					Turning=false;
					break;
				}
			}
			return true;
		}
	};

	// A direct conversation alternates between the two eyes. Look briefly
	// at a speaking partner's mouth on their turn. The existing authored
	// glance-away track and the blink / saccade controller still run.
	struct FFixation
	{
		std::uint32_t Count=0;
		double Remaining=0., Lateral=0., Height=0.;
		bool Spoke=false, WasPartner=false;

		void Advance(double Dt,std::uint32_t Seed,bool Engaged,bool Speaking,bool PartnerSpeaking)
		{
			if (!Engaged || !(Dt>0. && std::isfinite(Dt))) { *this={}; return; }
			Remaining-=std::min(Dt,.18);
			const bool GainedTurn=Speaking && !Spoke;
			const bool Listening=PartnerSpeaking && !WasPartner;
			Spoke=Speaking;
			WasPartner=PartnerSpeaking;
			if (Remaining>0. && !GainedTurn && !Listening) { return; }
			const std::uint32_t Code=((++Count*0x9e3779b9u)^Seed)*0x85ebca6bu;
			const double Dwell=((Code>>10)&255u)/255.;
			if (!Speaking && PartnerSpeaking && Height>-.8 && (Listening || (Code&3u)==1u))
			{
				Height=-5.7;
				Lateral*=.19;
				Remaining=.22+.23*Dwell;
				return;
			}
			const double Side=(Lateral==0. ? ((Code>>23)&1u) : Lateral<0.) ? 1. : -1.;
			Lateral=Side*(1.38+1.18*((Code>>3)&127u)/127.);
			Height=-.31+.55*((Code>>19)&31u)/31.;
			Remaining=(Speaking ? .93 : .64)+1.19*Dwell;
		}
	};

	struct FWeight
	{
		double Side=0., Forward=0., Down=0.; // mesh cm
		double Turn=0., Counter=0.;        // chest radians

		bool Loaded() const { return std::abs(Side)+std::abs(Forward)+Down>.015; }
	};

	// A resting actor settles over one hip and shifts legs between turns.
	// The foot IK offsets the legs against this translation. Hands that
	// belong to a counter, seat, tool or other interaction are excluded.
	struct FStance
	{
		FWeight Pose;
		double Target=0., Current=0., Slope=0., Delay=0., SinceStep=0.;
		std::uint32_t Count=0;
		bool Spoke=false;

		void Advance(double Dt,std::uint32_t Seed,bool Free,bool Engaged,bool Speaking,
			bool Direct,bool Right,double Bearing,double Turning,double Lean)
		{
			if (!(Dt>0. && std::isfinite(Dt+Bearing+Turning+Lean))) { *this={}; return; }
			const double Step=std::min(Dt,.09);
			const bool Still=Free && std::abs(Turning)<.36;
			SinceStep=Still ? SinceStep+Step : 0.;
			const bool Onset=Speaking && !Spoke;
			Spoke=Speaking;
			if (Still)
			{
				Delay-=Step;
				if (Delay<=0. || (Onset && Direct))
				{
					const auto Code=((++Count*0x85ebca6bu)^Seed)*0x9e3779b9u;
					const double Side=Onset && Direct ? (Right ? 1. : -1.)
						: Target==0. ? (Code&0x800u ? 1. : -1.) : (Target>0. ? -1. : 1.);
					Target=Side*(.54+.46*double((Code>>15)&255u)/255.);
					Delay=3.6+double((Code>>23)&511u)/106.;
				}
			}
			const double Ease=std::clamp((SinceStep-.24)/.63,0.,1.);
			const double Weight=Ease*Ease*(3.-2.*Ease);
			const double Aim=Target*Weight;
			// Critically damped transfer, independent of rendering rate.
			const double Rate=Still ? 5.4 : 20.;
			const double Hold=std::exp(-Rate*Step);
			const double X=Current-Aim;
			const double V=Slope+Rate*X;
			Current=Aim+(X+Step*V)*Hold;
			Slope=(Slope-Step*Rate*V)*Hold;
			const double Tilt=std::clamp(Lean,-.09,.09);
			const double Forward=Weight*(Engaged ? .96-7.2*Tilt : .12);
			const double Turn=Engaged ? .17*std::clamp(Bearing,-.72,.72)*Weight : 0.;
			Pose.Side=2.48*Current;
			Pose.Forward+=(Forward-Pose.Forward)*(1.-std::exp((Still ? -5.4 : -14.)*Step));
			// Preserve the extra reach required by the long idle steps.
			Pose.Down=1.02*std::abs(Current)+.245*Pose.Forward;
			Pose.Turn+=(Turn-Pose.Turn)*(1.-std::exp(-9.*Step));
			Pose.Counter=-.021*Current;
		}
	};

	struct FEyes
	{
		float Left;
		float Right;
		float Up;
		float Down;
		float LidRaise;
		float LidDrop;
	};

	inline FEyes EyePose(float Yaw, float Pitch, float Convergence, float Blink)
	{
		// Let a vertical saccade carry the eyelid. Never fight the closing
		// phase of a blink. Preserve the sclera margin at glancing angles.
		const float Open = 1.f-std::clamp(Blink,0.f,1.f);
		const float Inward = std::clamp(Convergence,0.f,.054f);
		const float Side = std::clamp(Yaw,-.414f,.414f);
		const float Rise = std::clamp(Pitch/.436f,0.f,.75f);
		const float Drop = std::clamp(-Pitch/.436f,0.f,.84f);
		return {(Side+Inward)/.565f,(Side-Inward)/.565f,Rise,Drop,.27f*Rise*Open,.265f*Drop*Open};
	}
}

