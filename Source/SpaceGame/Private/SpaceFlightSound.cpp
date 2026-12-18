#include "SpaceFlightSound.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::sound
{
	namespace
	{
		constexpr float InvSample = 1.f / SampleRate;
		constexpr float Turn = 6.28318530718f;
		float Unit(const double X) { return std::isfinite(X) ? static_cast<float>(std::clamp(X, 0., 1.)) : 0.f; }
		float Bipolar(const double X) { return std::isfinite(X) ? static_cast<float>(std::clamp(X, -1., 1.)) : 0.f; }

		inline float Move(float& A, const float Goal, const float Rate)
		{
			A += Rate * (Goal - A);
			// Avoid subnormal feedback tails when flight systems are shut down.
			if (std::abs(A) < 1.e-16f) { A = 0.f; }
			return A;
		}

		// Parabolic oscillator with a correction term. Phase stays continuous
		// across a throttle cut, a callback boundary and a camera change.
		inline float Wave(float Cycle)
		{
			Cycle -= std::floor(Cycle + .5f);
			const float Y = Cycle * (8.f - 16.f * std::abs(Cycle));
			return Y * (.775f + .225f * std::abs(Y));
		}
		inline float Fade(const float Value) { return Value * (1.f - .5f * std::abs(Value)); }
	}

	Mix Resolve(const Input& State)
	{
		Mix Out;
		const double Range = std::isfinite(State.ListenerM) ? std::clamp(State.ListenerM, 0., 170.) : 170.;
		const double Airspeed = std::clamp(State.FlowMps, 0., 2100.);
		const double Flow = Airspeed*std::sqrt(Unit(State.Density)) / 159.;
		const double Rush = State.Flying ? Flow*Flow / (.55 + Flow*Flow) : 0.;
		Out.Power = Unit(State.Power);
		Out.Drive = Unit(State.Spool);
		Out.Load = State.Flying ? Unit(.095 + .905 * State.Load) : 0.f;
		Out.Boost = State.Flying ? Unit(State.Boost) : 0.f;
		Out.Pressure = Unit(Rush);
		Out.Sheath = State.Flying && State.Density>0. ? Unit(State.Sheath)*Out.Pressure : 0.f;
		Out.Skid = Bipolar(State.Slip*2.7) * Out.Pressure;
		Out.Gear = Unit(State.Gear) * Out.Pressure;
		Out.Stress = Unit(Rush * (.08 + std::abs(State.Slip)*.71 + std::abs(State.Incidence)*1.9
			+ Unit(State.Turbulence)*.63 + (State.Braking ? .58 : 0.)));
		Out.Contact = Unit(State.StrokeM/.053);
		Out.Vent = State.Venting ? 1.f : 0.f;
		Out.Warp = Unit(State.Warp);
		Out.Cabin = Unit(State.Cabin);
		Out.Rain = Unit(State.Rain)*Out.Cabin;
		Out.Demist = Unit(State.Demist)*Out.Cabin;
		Out.SeatMotor = Unit(State.SeatMotor)*Out.Cabin;
		// Inside a compartment the structure carries sound even in
		// vacuum. An observer outside needs a transmitting atmosphere.
		const float Carry = std::max(Out.Cabin,Unit(State.Density*1.8));
		const float Coupled = State.Room.Riding ? std::max(Carry,.50f) : Carry;
		Out.Crossing = State.Flying && State.Density>0. ? Unit(State.Crossing)*Out.Pressure : 0.f;
		Out.Exchanger = Unit(State.Exchanger)*Coupled*Out.Power;
		Out.Servos = Unit(State.Servos)*Coupled*Out.Power;
		Out.Expansion = State.Flying ? Unit(State.Expansion)*Out.Drive : 0.f;
		Out.Shutters = Unit(State.Shutters)*Out.Drive*Carry;
		Out.Deck = Unit(std::sqrt(Unit(State.Wash)) * 2.24)*Unit(State.Density*1.7);
		for (int I=0; I<LiftCount; ++I) { Out.Lift[I] = Unit(State.Lift[I])*Carry*Out.Drive; }
		// The walk-around mix falls off quickly outside the ship.
		Out.Gain = Unit(1. - Range/170.) / (1.f + static_cast<float>(Range*Range / 480.));
		Out.Pan = Bipolar(State.CameraPan) * Unit(Range/9.);
		Out.Glass = Out.Cabin;
		if (State.Room.Fitted)
		{
			const Enclosure& Frame = State.Room;
			const float Air = std::sqrt(Unit(State.Density));
			// The pilot retains structure-borne sound in chase view. A
			// bystander outside the ship in vacuum hears no airborne motor.
			if (!Frame.Riding) { Out.Gain *= std::max(Out.Cabin,Air); }
			Out.Room = Out.Cabin;
			Out.Opening = Unit(Frame.Opening);
			Out.RoomAir = 1.f - Out.Opening*(1.f-Unit(State.Density));
			Out.Glass = Frame.Riding ? Out.Cabin+(1.f-Out.Cabin)*.64f*(1.f-Air)
				: Out.Cabin*(1.f-.82f*Out.Opening*Air);
			const auto Source = [&](Spot Sound,float Level)
			{
				return Spot{Unit(Sound.Gain)*Level*Out.Room,Bipolar(Sound.Pan)};
			};
			Out.Intake = Source(Frame.Intake,Out.Power*Unit(Frame.Supply));
			Out.Equipment = Source(Frame.Equipment,Out.Power);
			Out.Door = Source(Frame.Door,1.f);
			Out.Voice = Unit(Frame.Voice);
			if (Frame.Riding && Out.Power>.02f && Out.Cabin>.05f)
			{
				Out.AlarmVolume=Unit(Frame.AlarmVolume)*Out.Cabin;
				Out.Warning=Frame.Warning;
			}
		}
		return Out;
	}

	FlyBy Passing(const double RangeM, const double ApproachMps, const double AirSpeedMps,
		const double Pan, const double Air, const double Cabin)
	{
		FlyBy Result;
		if (!std::isfinite(RangeM) || !std::isfinite(AirSpeedMps) || !std::isfinite(ApproachMps)
			|| RangeM >= 620. || AirSpeedMps <= 1.) { return Result; }
		const double D = std::max(1., RangeM);
		const double Speed = Unit(AirSpeedMps/148.);
		const double Airborne = std::sqrt(Unit(Air));
		const double Closing = std::clamp(ApproachMps, -420., 420.);
		// Faint contact return in the cockpit in vacuum. Outside the ship,
		// only the pressure wave of an actual atmosphere carries sound.
		const double Medium = Airborne * (1. - .47*Unit(Cabin)) + (1.-Airborne) * .117*Unit(Cabin);
		Result.Gain = Unit((.17+.59*Speed) * Medium * (1.-D/620.) / (1.+D*D/7290.));
		Result.Pan = Bipolar(Pan);
		Result.Pitch = static_cast<float>((.838+.218*Speed) * std::exp(Closing*.00148));
		return Result;
	}

	bool Mailbox::Publish(const Mix& Value)
	{
		const unsigned Write = Head.load(std::memory_order_relaxed);
		const unsigned Next = (Write+1)%Capacity;
		if (Next == Tail.load(std::memory_order_acquire)) { return false; }
		Values[Write] = Value;
		Head.store(Next, std::memory_order_release);
		return true;
	}

	bool Mailbox::ReadLatest(Mix& Out)
	{
		const unsigned End = Head.load(std::memory_order_acquire);
		if (End == Tail.load(std::memory_order_relaxed)) { return false; }
		Out = Values[(End+Capacity-1)%Capacity];
		Tail.store(End, std::memory_order_release);
		return true;
	}

	inline float Synth::Osc::Step(const float Hz)
	{
		T += Hz*InvSample;
		T -= T >= 1.f ? 1.f : 0.f;
		return Wave(T);
	}
	inline float Synth::Band::Step(const float Sample, const float Hz, const float Damping)
	{
		const float K = Hz*(Turn * InvSample);
		Low += K * Mid;
		Mid += K * (Sample - Low - Damping * Mid);
		return Mid;
	}
	inline float Synth::Pole::Step(const float Sample, const float Rate)
	{
		return Move(Y, Sample, Rate);
	}
	inline float Synth::Side::Noise()
	{
		Seed ^= Seed << 13;
		Seed ^= Seed >> 17;
		Seed ^= Seed << 5;
		return static_cast<float>(Seed & 0x00ffffffu)*(2.f/16777216.f) - 1.f;
	}

	// One soft bell on first approach. A short climbing pair replaces
	// it on a critical descent. Cooldown prevents boundary chatter and
	// the flight computer goes silent when the pilot starts recovering.
	float Synth::Alerter::Step(const Caution Signal,const float Volume)
	{
		if (Cooldown>0) { --Cooldown; }
		if (Repeat>0) { --Repeat; }
		const bool Red=Signal==Caution::PullUp;
		const bool Start=(Red && Repeat==0)
			|| (Signal==Caution::Low && Last==Caution::Clear && Cooldown==0);
		Last=Signal;
		if (Start)
		{
			Note=Signal;
			Age=0;
			Cooldown=SampleRate*5;
			if (Red) { Repeat=SampleRate*17/10; }
		}
		if (Note==Caution::Clear) { return 0.f; }
		const bool Pair=Note==Caution::PullUp;
		constexpr int Between=SampleRate*171/1000;
		const bool High=Pair && Age>=Between;
		const int Since=High ? Age-Between : Age;
		const int Duration=SampleRate*(Pair ? 135 : 160)/1000;
		const bool Audible=Signal==Note && Since<Duration;
		const float Aim=Audible ? Volume*Unit((Duration-Since)*.00036f) : 0.f;
		Move(Level,Aim,Aim>Level ? .0065f : .0043f);
		const float Root=High ? 739.99f : Pair ? 554.37f : 440.f;
		const float Pitch=Root*(1.f+.016f*Unit(1.-Since*.0012));
		const float ToneA=Tone.Step(Pitch);
		const float ToneB=Bell.Step(Pitch*1.501f);
		const float Result=Level*(ToneA+.243f*ToneB+.098f*Wave(Tone.T*2.f))*(Pair ? .047f : .026f);
		++Age;
		if ((Signal!=Note || Age>Duration+(Pair ? Between : 0)) && Level<.0001f)
		{
			Note=Caution::Clear;
			Level=0.f;
		}
		return Result;
	}

	void Synth::Render(const Mix& Controls, std::int16_t* Out, const int Frames)
	{
		if (!Out || Frames < 1) { return; }
		auto& E = Engine;
		if (!bRoomPrimed)
		{
			Chamber=Controls.RoomAir;
			Current.RoomAir=Controls.RoomAir;
			Gate=Current.Opening=Controls.Opening;
			bRoomPrimed=true;
		}
		for (int i = 0; i < Frames; ++i)
		{
			const float Drive = Move(Current.Drive, Controls.Drive, .00015f);
			const float Power = Move(Current.Power, Controls.Power, .000305f);
			const float Thrust = Move(Current.Load, Controls.Load, .00072f);
			const float Burn = Move(Current.Boost, Controls.Boost, .000475f);
			const float Flow = Move(Current.Pressure, Controls.Pressure, .000275f);
			const float Sheath = Move(Current.Sheath, Controls.Sheath, .00038f);
			const float Crossing = Move(Current.Crossing, Controls.Crossing,
				Controls.Crossing>Current.Crossing ? .00352f : .00077f);
			const float Pump = Move(Current.Exchanger, Controls.Exchanger, .000173f);
			const float Servos = Move(Current.Servos, Controls.Servos, .00047f);
			const float Expansion = Move(Current.Expansion, Controls.Expansion, .000123f);
			const float Load = Move(Current.Stress, Controls.Stress, .00045f);
			const float Slip = Move(Current.Skid, Controls.Skid, .00068f);
			const float Legs = Move(Current.Gear, Controls.Gear, .00031f);
			const float Warp = Move(Current.Warp, Controls.Warp, .00026f);
			const float Vent = Move(Current.Vent, Controls.Vent, .00032f);
			const float Gain = Move(Current.Gain, Controls.Gain, .00039f);
			const float Pan = Move(Current.Pan, Controls.Pan, .00061f);
			const float Glass = Move(Current.Glass, Controls.Glass, .00024f);
			const float Cabin = Move(Current.Room, Controls.Room, .00019f);
			const float Voice = Move(Current.Voice, Controls.Voice, Controls.Voice>Current.Voice ? .00138f : .000062f);
			const float Notice = Chime.Step(Controls.Warning,Controls.AlarmVolume);
			const float Rain = Move(Current.Rain, Controls.Rain, .00041f);
			const float Demist = Move(Current.Demist, Controls.Demist, .000155f);
			const float Chair = Move(Current.SeatMotor, Controls.SeatMotor, .000716f);
			const float Beat = Move(Current.Contact, Controls.Contact, .0035f);
			const float Impact = std::max(0.f, Beat - LastBeat);
			const float Knock = E.Impact.Step(E.Sides[0].Noise(), 64.f, .30f) * Impact;
			Move(LastBeat, Beat, .00033f);

			// Twin inlet turbines follow the command before the heavy cores.
			// At power reduction a decaying pressure differential bleeds off.
			const float DriveWant = Drive * (.14f + Thrust*.64f + Burn*.38f);
			const float Torque = E.Torque.Step(DriveWant, E.Torque.Y < DriveWant ? .000123f : .000065f);
			const float Fall = std::max(0.f, LastLoad - DriveWant);
			const float Rise = std::max(0.f, DriveWant - LastLoad);
			Move(LastLoad, DriveWant, .000094f);
			const float Ripple = E.Flutter.Step(E.Sides[1].Noise(), .000933f);
			const float Waver = E.FlutterPitch.Step(E.Sides[0].Noise(), .00053f);
			const float Speed = 23.f + 4.f*Drive + Torque*31.f + Warp*27.f;
			const float Carrier = E.Rotor.Step(Speed * (1.f + Ripple*.14f));
			const float Surge = .82f + Carrier*.143f + E.Phaser.Step(8.2f + 6.f*Torque)*.046f;
			const float Mod = (.12f + DriveWant*.96f) * Surge * Drive;
			const float Battery = E.Battery.Step(87.4f + 33.f*Power + 17.f*Waver);
			const float Heat = E.Charge.Step(131.f + 240.f*Burn + 473.f*Warp + Waver*96.f);
			const float CommonNoise = E.Sides[0].Noise();
			// A pressure change excites the two intake walls together. The
			// charge dissipates in the flight model, including through a
			// variable-length audio callback or a momentary frame stall.
			float Compression = 0.f;
			if (Crossing>.00001f)
			{
				const float Ring = E.IntakeRoll.Step(36.f+51.f*Crossing+16.f*Waver);
				const float Thud = E.Strut.Step(CommonNoise,92.f+27.f*Crossing,.37f);
				Compression = Crossing*(Ring*.124f+Thud*.73f+Wave(2.f*E.IntakeRoll.T+.071f)*.028f);
			}
			// The folded radiator is silent at its end stop. A hot loop can
			// continue to circulate for a few seconds after setting down.
			float PumpBus = 0.f;
			if (Pump>.00001f)
			{
				const float Cavitation = E.Coolant.Step(CommonNoise,253.f+239.f*Pump+83.f*Waver,.72f);
				const float DriveTone = E.Circulation.Step(81.f+57.f*Pump+7.f*Ripple);
				PumpBus = Pump*(DriveTone*.0197f+Wave(3.f*E.Circulation.T+.093f*DriveTone)*.007f+Cavitation*.094f);
			}
			if (Servos>.00001f)
			{
				const float Screw = E.Hydraulic.Step(92.f+123.f*Servos+14.f*Ripple);
				const float Motor = E.Bearing.Step(CommonNoise,475.f+183.f*Servos,.53f);
				PumpBus += Servos*(Screw*.011f+Wave(4.f*E.Hydraulic.T+.03f*Screw)*.006f+Motor*.073f);
			}
			// Two pairs of slightly detuned lift drives, driven independently
			// by the same bank and pitch load split as the visible bells.
			// Higher harmonics arrive before shaft speed on a rapid input.
			const float Shutters = Move(Current.Shutters, Controls.Shutters, .00051f);
			const float Deck = Move(Current.Deck, Controls.Deck, .00039f);
			const float Traverse = Shutters*(1.f-Shutters)*4.f;
			float LiftBus[2] = {};
			float LiftLevel = 0.f;
			for (int I=0; I<LiftCount; ++I)
			{
				Well& W = E.Hoist[I];
				const float Force = Move(Current.Lift[I], Controls.Lift[I], .000633f);
				const float Spin = W.Torque.Step(Force, Force > W.Torque.Y ? .000154f : .000085f);
				if (Force+Spin+Shutters < .00001f) { continue; }
				const float Motor = Shutters*.109f + Force*.64f + Spin*.27f;
				const float Change = std::abs(Force-Spin);
				const float Freq = (35.f+2.7f*I) + Spin*(41.f+1.15f*I) + Shutters*25.f + 11.f*Waver;
				const float Blade = W.Hub.Step(Freq);
				const float Rib = Wave(W.Hub.T*4.f + .124f*Blade + 1.89f*Ripple);
				const float Whir = Wave(W.Hub.T*9.f + .166f*Rib + 1.67f*Waver);
				const float Rush = W.Duct.Step(E.Sides[I%2].Noise(), 342.f + Spin*320.f + 18.f*I, .67f);
				const float Vocal = Blade*.011f + Rib*(.0086f+.014f*Change) + Whir*(.0051f+.017f*Change);
				const float Corners = Motor*(Vocal + (.094f+.037f*Blade)*Rush) + Whir*Traverse*.009f;
				LiftBus[I%2] += Corners;
				LiftLevel += Force*.25f;
			}
			const float Bounce = E.Reflected.Step(CommonNoise, 78.f+17.f*LiftLevel, .42f);
			const float Slide = E.Shutter.Step(CommonNoise, 310.f+Traverse*356.f, .67f);
			const float Field = Bounce*(.57f*Deck*LiftLevel) + Slide*(.049f*Traverse);
			float Runner = 0.f;
			if (Chair > .00001f)
			{
				const float Shaft = E.BallScrew.Step(74.f + 104.f*Chair + 5.f*Waver);
				const float Track = E.Carriage.Step(CommonNoise, 256.f + 173.f*Chair, .53f);
				const float Mesh = Wave(3.f*E.BallScrew.T + .08f*Shaft + .143f*Ripple);
				Runner = Chair*(.014f*Shaft+.009f*Mesh+.117f*Track);
			}
			const float Under = E.Pickup.Step(CommonNoise, 59.f + Torque*19.f, .46f);
			const float Nutation = Wave(E.Rotor.T*3.f + .18f*Battery + Waver);
			const float Core = (Under*1.22f + Carrier*.041f + Wave(E.Rotor.T*2.f+Ripple)*.026f + Nutation*.012f)*Mod
				+ (Battery*.0028f + Under*.063f)*Power + Knock*1.95f;
			// Hard banking produces a short, low structural resonance. No
			// atmospheric vibration survives the transition into free space.
			const float Deflection = std::abs(Load - E.Ring.Step(Load, .000057f));
			Move(RingEnergy, Deflection, Deflection > RingEnergy ? .00029f : .000076f);
			const float Strain = E.Transient.Step(83.f + 56.f*Load + 86.f*Ripple);
			const float Push = E.Axial.Step(Flow + .28f*Legs, .00019f);
			const float Snap = .019f * RingEnergy * (Strain + Wave(E.Transient.T*3.f+.1f));
			const float Air = (Push + .62f*Load) * (.92f + 3.3f*Ripple);
			const float Exhaust = std::min(1.f, Fall*1.3f + Vent*.7f + Burn*.45f);
			float Outside[2] = {};
			for (int v = 0; v < Voices; ++v)
			{
				FlyBy& State = Current.Nearby[v];
				const FlyBy& Target = Controls.Nearby[v];
				const float OutGain = Move(State.Gain, Target.Gain, .00052f);
				const float SidePan = Move(State.Pan, Target.Pan, .00059f);
				const float Pitch = Move(State.Pitch, Target.Pitch, .00052f);
				if (OutGain < .00001f) { continue; }
				auto& Other = E.Other[v];
				const float N = E.Sides[v].Noise();
				const float Driven = Other.Spool.Step((77.f + 12.f*v) * Pitch);
				const float Sonic = Other.Low.Step(N, 167.f*Pitch, .58f) * 1.04f
					+ Other.High.Step(N, 625.f*Pitch, .43f) * .287f;
				const float Swirl = Wave(Other.Spool.T*4.f + Waver + Driven*.07f);
				const float Sound = (Sonic * (.947f + .168f*Driven)
					+ Driven*.086f + Wave(Other.Spool.T*2.f+Ripple)*.062f + Swirl*.041f
					+ Wave(Other.Spool.T*7.f+Swirl*.119f)*.021f) * OutGain;
				Outside[0] += Sound*(1.f-.88f*SidePan);
				Outside[1] += Sound*(1.f+.88f*SidePan);
			}

			// Low-speed circulation and power conversion are attached to
			// the room. Opening an aft passage reveals the outside progressively.
			// Only a change of pressure or seal position excites the valve.
			const float Return = Move(Current.Intake.Gain,Controls.Intake.Gain,.000122f);
			const float Cabinet = Move(Current.Equipment.Gain,Controls.Equipment.Gain,.000195f);
			const float SlideGain = Move(Current.Door.Gain,Controls.Door.Gain,.00049f);
			const float VentSide = Move(Current.Intake.Pan,Controls.Intake.Pan,.00057f);
			const float BaySide = Move(Current.Equipment.Pan,Controls.Equipment.Pan,.00057f);
			const float DoorSide = Move(Current.Door.Pan,Controls.Door.Pan,.00057f);
			const float Passage = Move(Current.Opening,Controls.Opening,.00023f);
			const float TargetAir = Move(Current.RoomAir,Controls.RoomAir,.00027f);
			Move(Chamber,TargetAir,.000033f);
			Move(Gate,Passage,.000086f);
			const float Valve = (std::abs(Chamber-TargetAir)*.92f+std::abs(Passage-Gate)*.41f)*Cabin;
			float FanBus=0.f, FieldBus=0.f, Roller=0.f;
			if (Cabin>.0001f)
			{
				const float Blades=E.Impeller.Step(49.f+Return*8.7f+1.7f*Waver);
				const float Eddies=Wave(3.f*E.Impeller.T+.083f*Blades+.91f*Ripple);
				const float DC=E.Converter.Step(112.2f+Cabinet*4.f+2.7f*Ripple);
				Roller=E.Roller.Step(192.f+SlideGain*173.f+15.f*Waver);
				FanBus=Return*(Blades*.0027f+Eddies*.0023f);
				FieldBus=Cabinet*(DC*.0033f+Wave(E.Converter.T*3.f+.16f*DC)*.0017f);
			}

			for (int ear = 0; ear < 2; ++ear)
			{
				const float Sign = ear == 0 ? -1.f : 1.f;
				Side& S = E.Sides[ear];
				const float Drift = S.Gust.Step(S.Noise(), .000413f);
				const float Intake = S.Noise();
				const float Strip = S.Noise();
				const float Axle = S.Axle.Step(Speed * (2.487f + Sign*.0159f + Drift*.19f));
				const float Fan = S.Fan.Step(156.f + 213.f*Torque + 94.f*Warp + 129.f*Drift + Sign*2.65f);
				const float Jet = S.Jet.Step(430.f + (287.f+75.f*Expansion)*Torque + Burn*242.f + 186.f*Warp + 184.f*Waver + Sign*4.4f);
				const float Bass = S.Body.Step(Intake, 111.f + 30.f*Torque, .81f);
				const float Roar = S.Growl.Step(.73f*Intake + .32f*CommonNoise,
					218.f + (186.f*Torque + 106.f*Burn + 80.f*Warp) * (1.f + Drift), .685f);
				const float Wake = S.MixAir.Step(Strip, 244.f + Flow*207.f + Legs*121.f + Drift*750.f, 1.03f);
				const float Edge = S.Edge.Step(Strip, 1390.f + Drift*970.f + 1040.f*Burn + 1140.f*Warp, .93f);
				const float Whistle = S.Whistle.Step(Intake, 710.f+431.f*Torque+562.f*Burn+143.f*Sign*Slip, .146f);
				const float Pulse = .889f + .154f*Axle + .072f*Fan + 1.63f*Drift;
				const float Jets = (Rise*.19f + Burn*.44f + Thrust*.23f + .062f) * Drive;
				const float Body = (Bass*.86f + Roar*.59f + Axle*.013f) * Pulse * Mod;
				const float Inlet = Wave(S.Fan.T*2.f + .136f*Fan + .085f*Axle + Ripple);
				const float Blade = Wave(S.Jet.T + .13f*Fan + Ripple);
				const float Windup = (Fall+Rise*.72f+Drive*(1.f-Drive)*1.23f);
				const float Ducts = (Fan*.012f + Blade*.011f + Whistle*.039f + Edge*.131f) * Jets
					+ (Fan*.017f + Inlet*.007f) * (Torque*.84f + Windup)
					+ (Jet*.013f + Inlet*.009f) * Windup;
				const float Venting = (Edge*.123f + Wake*.19f)*Exhaust + Rise*.043f*Heat
					+ Fall*(Jet*.016f + Fan*.021f);
				const float Airframe = Snap + Air*(1.f - Sign*Slip*.42f)
					* (.46f*Wake + .42f*Bass + .069f*Edge + .071f*Legs*Whistle);
				const float Tunnel = Warp*(.058f*Heat + .113f*Edge + .37f*Roar + .057f*Jet*Fan);
				const float Lift = Field + LiftBus[ear] + LiftBus[1-ear]*.42f;
				float Shock=0.f;
				if (Sheath>.0001f)
				{
					// A low, mostly shared compression wave with faster
					// travelling crackle at each end of the canopy arch.
					const float Slow = S.Compression.Step(.87f*CommonNoise+.43f*Strip,
						69.f+45.f*Sheath+31.f*Drift,.58f);
					const float Grain = S.Tile.Step(Strip,1133.f+1035.f*Sheath+935.f*Drift,.76f);
					const float Flutter = std::clamp(.72f+Drift*6.1f+.29f*Axle+.19f*Fan,.18f,1.38f);
					Shock = Sheath*(.64f*Slow+.32f*Roar+.17f*Wake+Grain*.088f*Flutter*Flutter)
						*(1.f-.28f*Sign*Slip);
				}
				const float Change = Compression + Crossing*(.33f*Wake+.058f*Edge)+PumpBus;
				const float Own = Core + Body + Airframe + Ducts + Venting + Tunnel + Lift + Shock + Change;
				const float Rumble = S.Rumble.Step(Own, .025f);
				const float Muffled = S.Muffler.Step(Own*.64f + Rumble*.36f, .193f);
				const float Inside = Own + (Muffled*.712f - Own) * Glass;
				const float Bleed = S.BehindGlass.Step(Outside[ear],.117f);
				const float Pass = Outside[ear]+(Bleed*.78f-Outside[ear])*Glass;
				float RoomBus=0.f;
				if (Cabin>.0001f)
				{
					const float Draw=S.AirReturn.Step(Strip,314.f+Return*134.f+Drift*705.f,.67f);
					const float Coil=S.ConverterHum.Step(Intake,204.f+Cabinet*52.f+125.f*Drift,.53f);
					const float Seal=S.Seal.Step(Strip,1268.f+Drift*740.f+Sign*109.f,.93f);
					const float Latch=S.Bearings.Step(Intake,330.f+SlideGain*283.f,.68f);
					const float Grid=(Cabinet*Coil*.047f+FieldBus)*(1.f+Sign*BaySide*.74f);
					const float Breathing=(FanBus+Return*(Draw*.046f+Seal*.0093f))*(1.f+Sign*VentSide*.69f)*Chamber;
					const float Open=(SlideGain*(Roller*.009f+Latch*.096f)+Valve*(Seal*.094f+Draw*.071f))
						*(1.f+Sign*DoorSide*.68f);
					RoomBus=Breathing+Grid+Open;
				}
				// Independent drops strike the two shoulders of the windscreen.
				// A broad film hiss underlies the sparse brighter attacks. The
				// glass and its supporting rib ring at different frequencies.
				float Wet = 0.f;
				if (Rain+Demist>.00001f)
				{
					const float Size = .5f+.5f*Strip;
					const float Hit = Intake>1.f-Rain*(.022f+.013f*Flow) ? Size*Size : 0.f;
					const float Heavy = Intake<Rain*.0028f-1.f ? .48f+.52f*Size : 0.f;
					const float Pane = S.Glazing.Step(Hit,1935.f+Drift*4200.f+Sign*187.f,.42f);
					const float Frame = S.Rib.Step(Hit+Heavy,786.f+Drift*1360.f+Sign*90.f,.29f);
					const float EdgeSeal = S.Bezel.Step(Heavy+.29f*Hit,268.f+Drift*827.f+Sign*23.f,.221f);
					const float Scatter = S.Spray.Step(Strip,3710.f+Drift*2802.f+Sign*166.f,.56f);
					const float FanDuct = S.Circulator.Step(Strip,372.f+Demist*401.f,.48f);
					Wet = Pane*.183f+Frame*.242f+EdgeSeal*.381f+Rain*(Scatter*.009f+Edge*.022f+Wake*.026f)
						+ Demist*(FanDuct*.024f+Edge*.006f);
				}
				// An early side-wall reflection, then a softer cross-cabin
				// return. There is no feedback path into an old sound.
				const auto Delayed=[&](int Lag){ return (WriteSample+WallSamples-Lag)%WallSamples; };
				const float Walls=S.Wall[Delayed(347+ear*64)]*.10f + E.Sides[1-ear].Wall[Delayed(1031-ear*147)]*.055f;
				const float Dry=Inside+Wet+Runner+RoomBus;
				S.Wall[WriteSample]=S.Liner.Step((Dry+.22f*Pass)*Cabin,.16f);
				const float Direct=(Dry+Walls*Cabin)*Gain*(1.f+.845f*Sign*Pan)+Pass;
				// Let a line of dialogue or an intercom call take priority.
				const float Mixdown=Direct*(1.f-.606f*Voice)+Notice*(1.f-.64f*Voice)*Gain;
				const float Cut = S.Filter.Step(Mixdown, .515f);
				const float High = Cut - S.Hipass.Step(Cut, .00196f);
				// Smooth limiting. Leave headroom for impacts, latches and voice.
				const float Safe = std::clamp(High*.912f, -.98f, .98f);
				const float Soft = Fade(Safe);
				Out[i*2+ear] = static_cast<std::int16_t>(std::clamp(Soft - S.Dc.Step(Soft, .00248f), -.5f, .5f) * 32767.f);
			}
			WriteSample=WriteSample==WallSamples-1 ? 0 : WriteSample+1;
		}
	}
}
