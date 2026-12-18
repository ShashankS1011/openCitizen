#pragma once

#include <array>
#include <atomic>
#include <cstdint>

// Off-line test and realtime playback use exactly the same synthesizer.
// No engine objects or paths to the game thread are needed to render samples.
namespace spaceflight::sound
{
	constexpr int SampleRate = 48000;
	constexpr int Voices = 2;
	constexpr int LiftCount = 4;
	enum class Caution { Clear, Low, PullUp };
	struct Spot
	{
		float Gain = 0.f;
		float Pan = 0.f;
	};

	// Acoustic perspective in the Wyvern. The aft opening is attenuated
	// by intervening bulkheads before reaching the listener's room.
	struct Enclosure
	{
		Spot Intake;
		Spot Equipment;
		Spot Door;
		float Opening = 0.f;
		float Supply = 0.f;
		float Voice = 0.f;
		float AlarmVolume = 0.f;
		Caution Warning = Caution::Clear;
		bool Fitted = false;
		bool Riding = false;
	};
	struct FlyBy
	{
		float Gain = 0.f;
		float Pan = 0.f;
		float Pitch = 1.f;
	};
	struct Mix
	{
		float Drive = 0.f;
		float Power = 0.f;
		float Load = 0.f;
		float Boost = 0.f;
		float Pressure = 0.f;
		float Sheath = 0.f;
		float Crossing = 0.f;
		float Exchanger = 0.f;
		float Servos = 0.f;
		float Expansion = 0.f;
		float Stress = 0.f;
		float Skid = 0.f;
		float Gear = 0.f;
		float Contact = 0.f;
		float Warp = 0.f;
		float Vent = 0.f;
		float Gain = 0.f;
		float Pan = 0.f;
		float Cabin = 0.f;
		float Rain = 0.f;
		float Demist = 0.f;
		float SeatMotor = 0.f;
		float Shutters = 0.f;
		float Deck = 0.f;
		float Lift[LiftCount] = {};
		Spot Intake, Equipment, Door;
		float Room = 0.f;
		float Glass = 0.f;
		float Opening = 0.f;
		float RoomAir = 1.f;
		float Voice = 0.f;
		float AlarmVolume = 0.f;
		Caution Warning = Caution::Clear;
		FlyBy Nearby[Voices];
	};
	struct Input
	{
		double Power = 0.;
		double Spool = 0.;
		double Load = 0.;
		double Boost = 0.;
		double FlowMps = 0.;
		double Sheath = 0.;
		double Crossing = 0.;  // pulse on an accelerating Mach transition
		double Exchanger = 0.; // pump demand plus retained heat
		double Servos = 0.;    // measured radiator and inlet travel
		double Expansion = 0.; // pressure-dependent exhaust timbre
		double Slip = 0.;
		double Incidence = 0.;
		double Density = 0.;
		double Turbulence = 0.;
		double Gear = 0.;
		double StrokeM = 0.;
		double Warp = 0.;
		double ListenerM = 0.;
		double CameraPan = 0.;
		double Cabin = 0.;
		double Rain = 0.;   // liquid striking the local glazing
		double Demist = 0.; // heater circulation demand
		double SeatMotor = 0.; // spindle / runner speed
		double Shutters = 0.;
		double Wash = 0.;
		double Lift[LiftCount] = {};
		Enclosure Room;
		bool Flying = false;
		bool Braking = false;
		bool Venting = false;
	};

	Mix Resolve(const Input& State);
	FlyBy Passing(double RangeM, double ApproachMps, double AirSpeedMps, double Pan, double Air, double Cabin);

	// One writer, one reader. Never wait for a game frame from the audio
	// callback. At most one fresh copy is read at the start of each block.
	class Mailbox
	{
	public:
		bool Publish(const Mix& Value);
		bool ReadLatest(Mix& Out);
	private:
		static constexpr unsigned Capacity = 8;
		std::array<Mix, Capacity> Values{};
		std::atomic<unsigned> Head{0};
		std::atomic<unsigned> Tail{0};
	};

	class Synth
	{
	public:
		// Interleaved stereo 16-bit samples, Frames per channel.
		void Render(const Mix& Controls, std::int16_t* Out, int Frames);
	private:
		struct Osc
		{
			float T = 0.f;
			float Step(float Hz);
		};
		struct Band
		{
			float Low = 0.f;
			float Mid = 0.f;
			float Step(float Sample, float Hz, float Damping);
		};
		struct Pole
		{
			float Y = 0.f;
			float Step(float Sample, float Rate);
		};
		static constexpr int WallSamples=1280;
		struct Side
		{
			std::uint32_t Seed;
			Osc Axle, Fan, Jet;
			Band Body, MixAir, Growl, Edge, Whistle;
			Band Compression, Tile;
			Band Glazing, Rib, Bezel, Spray, Circulator;
			Band AirReturn, ConverterHum, Seal, Bearings;
			Pole Gust, Muffler, Filter, Rumble, Hipass, Dc;
			Pole BehindGlass, Liner;
			std::array<float, WallSamples> Wall = {};
			float Noise();
			explicit Side(std::uint32_t InSeed) : Seed(InSeed) {}
		};
		struct Traveller
		{
			Osc Spool;
			Band Low, High;
		};
		struct Well
		{
			Osc Hub;
			Band Duct;
			Pole Torque;
		};
		struct Drive
		{
			Osc Rotor, Battery, Charge, Transient, Phaser, BallScrew;
			Osc Impeller, Converter, Roller;
			Osc IntakeRoll, Hydraulic, Circulation;
			Band Strut, Bearing, Coolant;
			Side Sides[2] = {Side(0x9d36f47bu), Side(0x63473e8du)};
			Traveller Other[Voices];
			Well Hoist[LiftCount];
			Band Reflected, Shutter;
			Pole Torque, Flutter, Ring, Axial, FlutterPitch;
			Band Pickup, Impact, Carriage;
		};
		struct Alerter
		{
			Caution Last = Caution::Clear;
			Caution Note = Caution::Clear;
			int Age = 0;
			int Cooldown = 0;
			int Repeat = 0;
			float Level = 0.f;
			Osc Bell, Tone;
			float Step(Caution Signal,float Volume);
		};
		Alerter Chime;
		Drive Engine;
		Mix Current;
		bool bRoomPrimed = false;
		int WriteSample = 0;
		float Chamber = 1.f;
		float Gate = 0.f;
		float LastLoad = 0.f;
		float LastBeat = 0.f;
		float RingEnergy = 0.f;
	};
}
