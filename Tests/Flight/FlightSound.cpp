#include "SpaceFlightSound.h"
#include <chrono>

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

using namespace spaceflight::sound;

namespace
{
	int N = 0;
	void Require(bool OK, const char* Label)
	{
		if (!OK) { std::fprintf(stderr, "failed: %s\n", Label); std::abort(); }
		++N;
	}
	struct Level
	{
		double Left = 0.;
		double Right = 0.;
		double Peak = 0.;
		double Mean = 0.;
		double Treble = 0.;
		double Amplitude() const { return .5*(Left+Right); }
	};

	Level Listen(const char* Label, const Mix& M)
	{
		Synth Voice;
		std::vector<std::int16_t> Data(SampleRate*2);
		Voice.Render(M, Data.data(), SampleRate);
		Voice.Render(M, Data.data(), SampleRate);
		Level Out;
		double Last = 0.;
		for (int i = 0; i < SampleRate; ++i)
		{
			const double L = Data[i*2] / 32768.;
			const double R = Data[i*2+1] / 32768.;
			Out.Left += L*L;
			Out.Right += R*R;
			Out.Peak = std::max({Out.Peak, std::abs(L), std::abs(R)});
			Out.Mean += L + R;
			Out.Treble += (L-Last)*(L-Last);
			Last = L;
		}
		Out.Left = std::sqrt(Out.Left/SampleRate);
		Out.Right = std::sqrt(Out.Right/SampleRate);
		Out.Treble = std::sqrt(Out.Treble/SampleRate);
		Out.Mean *= .5/SampleRate;
		Require(Out.Peak < .501, "headroom");
		std::printf("%-20s RMS=(%5.1f %5.1f dB) peak=%.4f edge=%.6f dc=%.7f\n",Label,
			20.*std::log10(Out.Left+1.e-8), 20.*std::log10(Out.Right+1.e-8),Out.Peak,Out.Treble,Out.Mean);
		Require(std::abs(Out.Mean) < .0006, "no DC");
		return Out;
	}

	Input Cruise()
	{
		Input State;
		State.Power = 1.;
		State.Spool = 1.;
		State.Flying = true;
		State.Load = .65;
		State.FlowMps = 140.;
		State.Density = 1.;
		State.Turbulence = .34;
		return State;
	}

	void Write(const std::vector<std::int16_t>& Data, const char* Path)
	{
		FILE* Stream = std::fopen(Path,"wb");
		Require(Stream != nullptr,"open audio file");
		const auto Field = [Stream](const unsigned V, int Len)
		{
			for (int i = 0; i < Len; ++i) { std::fputc(static_cast<int>((V >> (i*8)) & 255u), Stream); }
		};
		const unsigned Bytes = static_cast<unsigned>(Data.size()*2);
		std::fwrite("RIFF",1,4,Stream);
		Field(Bytes+36,4);
		std::fwrite("WAVEfmt ",1,8,Stream);
		Field(16,4); Field(1,2); Field(2,2);
		Field(SampleRate,4); Field(SampleRate*4,4); Field(4,2); Field(16,2);
		std::fwrite("data",1,4,Stream); Field(Bytes,4);
		for (const auto S : Data) { Field(static_cast<std::uint16_t>(S),2); }
		Require(std::fclose(Stream)==0,"save audio file");
	}

	double Ease(const double T, const double Start, const double End)
	{
		const double U = std::clamp((T-Start)/(End-Start),0.,1.);
		return U*U*(3.-2.*U);
	}

	void CabinDemo(const char* Path)
	{
		constexpr int Frames=SampleRate/60;
		constexpr int Length=17;
		std::vector<std::int16_t> Data(SampleRate*2*Length);
		Synth Voice;
		for (int I=0; I<Length*60; ++I)
		{
			const double T=I/60.;
			Input A;
			A.Power=Ease(T,.3,.9)-Ease(T,15.6,16.1);
			A.Spool=.32*(Ease(T,7.1,7.9)-Ease(T,11.,11.9));
			A.Density=Ease(T,6.6,7.5);
			A.Cabin=1.;
			A.Room.Fitted=true;
			A.Room.Supply=1.f;
			A.Room.Opening=static_cast<float>(1.-Ease(T,.75,2.16));
			const float Turn=static_cast<float>(1.-2.*Ease(T,3.,4.1)+1.42*Ease(T,8.,9.9));
			A.Room.Equipment={static_cast<float>(.18+.82*(Ease(T,2.,3.5)-Ease(T,7.5,8.5))),Turn};
			A.Room.Intake={.84f,-Turn};
			A.Room.Door={static_cast<float>(Ease(T,5.83,6.13)-Ease(T,6.13,6.45)),.73f};
			A.Room.Voice=T>9.3 && T<10.96 ? 1.f : 0.f;
			A.Room.Riding=T>=11.;
			A.Room.Warning=T<11.7 || T>15.1 ? Caution::Clear : T<12.86 ? Caution::Low : Caution::PullUp;
			A.Room.AlarmVolume=1.f;
			Voice.Render(Resolve(A),Data.data()+I*2*Frames,Frames);
		}
		Write(Data,Path);
	}

	void CheckInstrumentAudio()
	{
		using Signal=Caution;
		Input Room;
		Room.Room.Fitted=true;
		Room.Power=1.;
		Room.Cabin=1.;
		Room.Room.Supply=1.f;
		Room.Room.Intake={1.f,-.85f};
		const auto Left=Listen("Port duct",Resolve(Room));
		Room.Room.Intake.Pan=.85f;
		const auto Right=Listen("Stbd duct",Resolve(Room));
		Require(Left.Left>Left.Right*1.37 && Right.Right>Right.Left*1.37,"positional air return follows camera");
		Room.Room.Supply=0.f;
		const auto Cut=Listen("Life support off",Resolve(Room));
		Require(Cut.Amplitude()<Left.Amplitude()*.6,"supply controls circulation");
		Room.Room.Equipment={1.f,-.91f};
		const auto Service=Listen("Engineering",Resolve(Room));
		Require(Service.Left>Service.Right*1.34,"power unit on port side");
		Room.Room.Voice=1.f;
		Require(Listen("Conversation",Resolve(Room)).Amplitude()<Service.Amplitude()*.44,"voice priority");
		Room.Room.Door={1.f,.83f};
		Room.Room.Voice=0.f;
		const auto Slide=Listen("Door",Resolve(Room));
		Require(Slide.Right>Service.Right*2.,"nearby door motor");
		Room.Cabin=0.;
		Room.Spool=1.;
		Require(Listen("Outside vacuum",Resolve(Room)).Peak==0.,"no exterior combustion sound in vacuum");
		Room.Room.Riding=true;
		Require(Listen("Chase vacuum",Resolve(Room)).Amplitude()>.001,"structure in chase view");
		Room.Room.Warning=Signal::PullUp;
		Room.Room.AlarmVolume=1.f;
		Require(Resolve(Room).Warning==Signal::Clear,"no glass cue in chase");
		Room.Cabin=1.;
		Require(Resolve(Room).Warning==Signal::PullUp,"cockpit warning");
		Room.Power=0.;
		Require(Resolve(Room).Warning==Signal::Clear,"instruments dark");

		Synth Siren;
		constexpr int Quantum=SampleRate/100;
		std::vector<std::int16_t> Audio(Quantum*2);
		int Previous=0, Step=0, Slice=0;
		const auto Loud=[&](Mix M,int Parts)
		{
			int Peak=0;
			for (int J=0; J<Parts; ++J)
			{
				Siren.Render(M,Audio.data(),Quantum);
				for (int K=0; K<Quantum*2; K+=2)
				{
					Peak=std::max(Peak,std::abs(int(Audio[K])));
					Step=std::max(Step,std::abs(Previous-Audio[K]));
					Previous=Audio[K];
				}
				++Slice;
			}
			return Peak;
		};
		Mix Cue;
		Cue.Gain=Cue.AlarmVolume=1.f;
		Cue.Warning=Signal::Low;
		const int Amber=Loud(Cue,25);
		Require(Amber>410 && Amber<1800 && Loud(Cue,40)==0,"single amber chime");
		Cue.Warning=Signal::Clear;
		Loud(Cue,9);
		Cue.Warning=Signal::Low;
		Require(Loud(Cue,24)==0,"amber cooldown");
		Cue.Warning=Signal::PullUp;
		const int Red=Loud(Cue,14);
		Require(Red>Amber*1.4 && Loud(Cue,2)<100 && Loud(Cue,17)>Amber*1.4,"urgent pair");
		Require(Loud(Cue,130)==0 && Loud(Cue,10)>Amber,"repeat only for sustained warning");
		Cue.Warning=Signal::Clear;
		Loud(Cue,12);
		Require(Loud(Cue,55)==0 && Step<400,"recovery without clicks");
		Cue.Room=1.f;
		Cue.Opening=1.f;
		Cue.RoomAir=0.f;
		const int Valve=Loud(Cue,57);
		Loud(Cue,420);
		Require(Valve>250 && Loud(Cue,10)<Valve/50,"equalization decays");
		std::printf("tones amber %d red %d, valve %d, %d blocks\n",Amber,Red,Valve,Slice);
	}

	void Demo(const char* Path)
	{
		constexpr int Hz = 60;
		constexpr int Frames = SampleRate/Hz;
		constexpr int Seconds = 36;
		std::vector<std::int16_t> Data(SampleRate*2*Seconds);
		Synth S;
		for (int i = 0; i < Seconds*Hz; ++i)
		{
			const double T = i / static_cast<double>(Hz);
			Input A = Cruise();
			A.Cabin = Ease(T, .01, .45) - Ease(T, 11.,11.7) + Ease(T,20.,20.5) - Ease(T,30.,31.);
			A.Power = Ease(T,.03,.24) - Ease(T,33.,33.4);
			A.Spool = Ease(T,.26,1.8) - Ease(T,31.,32.);
			A.Flying = T>=2.45 && T<29.;
			A.Gear = 1.-Ease(T,4.,5.)+Ease(T,25.,26.4);
			A.FlowMps = 190.*(Ease(T,2.5,9.)-Ease(T,23.2,28.7)) + 220.*(Ease(T,14.,18.)-Ease(T,20.5,24.));
			A.Density = 1.-Ease(T,15.5,18.)+Ease(T,22.,26.);
			A.Load = .58*(Ease(T,2.3,3.) - Ease(T,7.2,9.))
				+ .68*(Ease(T,9.7,11.)-Ease(T,13.,13.6)) + .99*(Ease(T,14.,14.5)-Ease(T,18.,18.35))
				+ .48*(Ease(T,22.,23.)-Ease(T,24.4,25.)) + .32*(Ease(T,26.7,27.6)-Ease(T,28.2,29.));
			A.Boost = Ease(T,14.3,14.55)-Ease(T,17.9,18.3);
			A.Incidence = .33*(Ease(T,7.3,8.4)-Ease(T,10.,11.));
			A.Slip = -.41*(Ease(T,7.3,8.2)-Ease(T,9.,10.4));
			A.Braking = T>24. && T<26.5;
			A.StrokeM = .049*(Ease(T,28.94,29.01)-Ease(T,29.05,29.5));
			A.Venting = T>=30.2 && T<30.47;
			A.Rain = .86*(Ease(T,22.6,27.)-Ease(T,31.6,33.));
			A.Demist = T>28.1 ? .97-.72*Ease(T,28.1,31.) : 0.;
			A.Shutters = Ease(T,1.66,2.05)-Ease(T,6.71,7.33)+Ease(T,24.,24.35)-Ease(T,29.57,30.18);
			A.Wash = .143*(Ease(T,2.46,2.7)-Ease(T,3.,4.4)+Ease(T,27.7,28.6)-Ease(T,29.,29.3));
			for (int j=0; j<LiftCount; ++j)
			{
				A.Lift[j] = .91*(Ease(T,2.45,2.71)-Ease(T,4.23,6.43)) + .72*(Ease(T,24.31,24.5)-Ease(T,28.85,29.12));
			}
			A.Room.Fitted=true;
			A.Room.Riding=true;
			A.Room.Supply=1.f;
			A.Room.Intake={.79f,-.23f};
			A.Room.Equipment={.47f,.21f};
			A.Room.AlarmVolume=1.f;
			A.Room.Warning=T<7.08 || T>9.23 ? Caution::Clear : T<8.28 ? Caution::Low : Caution::PullUp;
			A.Room.Voice=T>25.2 && T<26.54 ? 1.f : 0.f;
			Mix M = Resolve(A);
			const double Pos = (T-12.1)*280.;
			const double D = std::sqrt(Pos*Pos+27.*27.);
			M.Nearby[0] = Passing(D, -280.*Pos/D, 320., Pos/D, A.Density,A.Cabin);
			S.Render(M, Data.data()+i*Frames*2, Frames);
		}
		Write(Data,Path);
	}
}

int main(int Argc, char** Argv)
{
	Mailbox Q;
	Mix Copy;
	Require(!Q.ReadLatest(Copy),"cold mailbox");
	for (int i = 1; i <= 30; ++i)
	{
		Mix Value;
		Value.Power = static_cast<float>(i);
		Require(Q.Publish(Value),"publish");
		if (i%5==0)
		{
			Require(Q.ReadLatest(Copy) && Copy.Power == Value.Power, "newest frame after wrap");
			Require(!Q.ReadLatest(Copy),"never re-read");
		}
	}
	for (int i = 0; i < 7; ++i) { Require(Q.Publish(Copy),"fill"); }
	Require(!Q.Publish(Copy) && Q.ReadLatest(Copy) && Q.Publish(Copy),"bounded write, recover");

	Input Idle;
	Require(Listen("Parked, dark",Resolve(Idle)).Peak==0., "no noise with cold systems");
	Idle.Power = Idle.Spool = 1.;
	const Level Low = Listen("Parked idle",Resolve(Idle));
	Input A = Cruise();
	const Level Open = Listen("Cruise exterior",Resolve(A));
	A.Cabin = 1.;
	const Level Inside = Listen("Cruise cockpit",Resolve(A));
	Require(Inside.Amplitude() < Open.Amplitude()*.78 && Inside.Treble < Open.Treble*.49, "canopy isolation");
	A.Load = 1.;
	A.Boost = 1.;
	const Level Burn = Listen("Boost cockpit",Resolve(A));
	Require(Low.Amplitude() > .001 && Open.Amplitude() > Low.Amplitude()*1.9 && Burn.Amplitude() > Inside.Amplitude()*1.2,"engine dynamics");
	Require(Burn.Amplitude() <= .19, "space for other sound effects");
	Input Pressure=Cruise();
	Pressure.FlowMps=338.;
	Pressure.Cabin=1.;
	const Level Airborne=Listen("Transonic approach",Resolve(Pressure));
	Pressure.Crossing=1.;
	const Level Wave=Listen("Pressure crossing",Resolve(Pressure));
	Require(Wave.Amplitude()>Airborne.Amplitude()*1.12 && Wave.Amplitude()<.17,"audible transonic cue");
	Pressure.Density=0.;
	Pressure.Servos=Pressure.Exchanger=1.;
	Pressure.Cabin=0.;
	Pressure.Room.Fitted=true;
	const Mix Free=Resolve(Pressure);
	Require(Free.Servos==0.f && Free.Exchanger==0.f && Free.Crossing==0.f && Free.Gain==0.f,
		"no condensation or motor sounds for a distant vacuum listener");
	Pressure.Room.Riding=true;
	const Mix Exterior=Resolve(Pressure);
	Require(Exterior.Servos>.2f && Exterior.Exchanger>.2f && Exterior.Crossing==0.f,
		"rider still senses the heat exchanger through the hull");
	Pressure.Cabin=1.;
	Pressure.Flying=false;
	Pressure.Spool=0.;
	Pressure.Servos=0.;
	const auto Circulation=Listen("Rapid coolant",Resolve(Pressure));
	Pressure.Servos=1.;
	const auto Travel=Listen("Moving gates",Resolve(Pressure));
	Require(Circulation.Amplitude()>.004 && Travel.Amplitude()>Circulation.Amplitude()*1.12 && Travel.Amplitude()<.024,
		"motors distinct but behind dialogue");
	Pressure.Room.Voice=1.f;
	const auto Ducked=Listen("Voice priority",Resolve(Pressure));
	Require(Ducked.Amplitude()<Travel.Amplitude()*.50,"cooling yields to speech");
	Pressure.Power=0.;
	Require(Listen("Cooling bus dark",Resolve(Pressure)).Peak==0.,"no parked coolant loop without power");

	Input Dead;
	Dead.FlowMps=285.;
	Dead.Gear=1.;
	Dead.Incidence=.48;
	Dead.Slip=.42;
	Dead.Turbulence=.64;
	Dead.Flying = true;
	Require(Listen("Free drift",Resolve(Dead)).Peak == 0.,"no wind in vacuum");
	Dead.Density=1.;
	const Level Glide = Listen("Gear down glide",Resolve(Dead));
	Require(Glide.Amplitude() > .024,"pressure drives airframe sound");
	Dead.Cabin=1.;
	Dead.Venting=true;
	Listen("Vent",Resolve(Dead));
	Input Thermal = Cruise();
	Thermal.Load=.14;
	Thermal.Warp=1.;
	Thermal.Density=0.;
	Listen("Tunnel",Resolve(Thermal));
	Thermal.Sheath=1.;
	Thermal.Warp=0.;
	Thermal.FlowMps=3720.;
	Require(Resolve(Thermal).Sheath==0.f,"no pressure layer in vacuum");
	Thermal.Density=.082;
	Thermal.Cabin=1.;
	const auto Hot=Listen("Hot entry",Resolve(Thermal));
	Thermal.Sheath=0.;
	const auto Cool=Listen("Thin air",Resolve(Thermal));
	Require(Hot.Amplitude()>Cool.Amplitude()*1.07 && Hot.Amplitude()<.17,"compression at orbital speed");
	Idle.ListenerM = 180.;
	Require(Listen("Distant idle",Resolve(Idle)).Peak==0., "distant ship inaudible");

	Input Parked;
	Parked.Rain=.91;
	Require(Listen("Open air",Resolve(Parked)).Peak==0.,"no canopy strikes outside the glass");
	Parked.Cabin=1.;
	const Level Drops=Listen("Downpour",Resolve(Parked));
	Parked.Rain=.15;
	const Level Light=Listen("Drizzle",Resolve(Parked));
	Require(Drops.Amplitude()>.004 && Drops.Amplitude()<.032 && Light.Amplitude()<Drops.Amplitude()*.57,
		"liquid shower effort reaches the unpowered cabin");
	Parked.Rain=0.;
	Parked.Demist=1.;
	const Level Fog=Listen("Defrost",Resolve(Parked));
	Require(Fog.Amplitude()>.001 && Fog.Amplitude()<.014,"demister soft under rain");
	Parked.Demist=0.;
	Parked.SeatMotor=.95;
	const Level Motor=Listen("Seat motor",Resolve(Parked));
	Require(Motor.Amplitude()>.004 && Motor.Amplitude()<.033,"carriage motion audible inside");
	Parked.Cabin=0.;
	Require(Listen("Outside",Resolve(Parked)).Peak==0.,"chair motor stays in cockpit");
	Input Launch;
	Launch.Spool=1.;
	Launch.Density=1.;
	Launch.Shutters=1.;
	const Level Ready=Listen("Collars open",Resolve(Launch));
	for (auto& Force : Launch.Lift) { Force=.9; }
	const Level Hover=Listen("Hover",Resolve(Launch));
	Launch.Wash=.14;
	const Level LiftOff=Listen("Over pad",Resolve(Launch));
	Require(Hover.Amplitude()>Ready.Amplitude()*1.25 && LiftOff.Amplitude()>Hover.Amplitude()*1.05,
		"ground reflection, powered hover and unloaded idle differ");
	Launch.Wash=0.;
	Launch.Lift[1]=Launch.Lift[3]=0.;
	const Level Bank=Listen("Port pair",Resolve(Launch));
	Require(Bank.Left>Bank.Right*1.12, "lift bank follows the firing pair");
	Launch.Density=0.;
	Require(Resolve(Launch).Lift[0]==0.f && Resolve(Launch).Shutters==0.f,"external lift does not carry through vacuum");
	Launch.Cabin=1.;
	Require(Resolve(Launch).Lift[0]>.8f,"cabin hears structure in vacuum");

	Mix Fly;
	Fly.Nearby[0] = Passing(23.,190.,245.,-.89,1.,0.);
	const Level Pass = Listen("From port",Fly);
	Require(Pass.Left > Pass.Right*4., "pass from left");
	const FlyBy Gone = Passing(23.,-190.,245.,.83,1.,0.);
	Require(Gone.Pitch < Fly.Nearby[0].Pitch*.74f, "decreasing pitch through pass");
	Require(Passing(23.,190.,245.,-.89,0.,0.).Gain==0.f,"no exterior fly-by in vacuum");
	Require(Passing(23.,190.,245.,-.89,0.,1.).Gain > .02f, "weak contact on cockpit receiver");
	const auto NaN = std::numeric_limits<double>::quiet_NaN();
	Require(Passing(30.,NaN,160.,0.,1.,0.).Gain == 0.f, "drop malformed contact");
	Input Invalid = Cruise();
	Invalid.Load = Invalid.FlowMps = Invalid.CameraPan = Invalid.Slip = NaN;
	const Mix Clean = Resolve(Invalid);
	Require(Clean.Load == 0.f && Clean.Pressure == 0.f && Clean.Skid == 0.f && Clean.Pan == 0.f,
		"malformed controls cannot poison the mixer");

	Mix Worst = Resolve(A);
	Worst.Warp = 1.f;
	Worst.Contact = 1.f;
	Worst.Rain = Worst.Demist = 1.f;
	Worst.SeatMotor = Worst.Deck = Worst.Shutters = 1.f;
	Worst.Servos = Worst.Exchanger = Worst.Crossing = Worst.Expansion = 1.f;
	for (auto& Force : Worst.Lift) { Force=1.f; }
	Worst.Nearby[0] = Fly.Nearby[0];
	Worst.Nearby[1] = Gone;
	Listen("Extreme overlap",Worst);
	Synth Full;
	Synth Parts;
	constexpr int Count = 41073;
	std::vector<std::int16_t> Reference(Count*2);
	std::vector<std::int16_t> Test(Count*2);
	Full.Render(Worst,Reference.data(), Count);
	for (int i = 0; i < Count; i+=271)
	{
		Parts.Render(Worst,Test.data()+i*2,std::min(271,Count-i));
	}
	Require(Reference==Test,"phase and filter state survive arbitrary callback sizes");
	Require(Reference[0]==0,"starts without a click");
	CheckInstrumentAudio();
	if (Argc > 1)
	{
		const auto Start=std::chrono::steady_clock::now();
		Demo(Argv[1]);
		const double Elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-Start).count();
		std::printf("36s drive demo including WAV write %.2f%% of real time\n",Elapsed*100./36.);
	}
	if (Argc > 2) { CabinDemo(Argv[2]); }
	std::printf("%d drive sound checks passed\n",N);
}
