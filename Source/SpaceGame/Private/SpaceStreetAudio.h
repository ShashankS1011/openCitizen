#pragma once

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>

// One stereo mix for two close passers-by or a passer and the letter tube.
// Only control values
// cross the game / audio boundary. No handles to cars, actors or worlds.
namespace StreetAudio
{
	inline constexpr int Rate=24000;
	inline constexpr int Voices=2;
	inline constexpr double Radius=22.;
	inline constexpr int Tube=4096;

	struct FPass
	{
		int Id=-1;
		float Left=0.f,Right=0.f;
		float Speed=0.f,Doppler=1.f;
		float Brake=0.f,Wall=0.f;
		float Whistle=0.f,Pressure=0.f,Vent=0.f;
	};
	struct FMix
	{
		std::array<FPass,Voices> Cars{};
		bool Empty() const { return Cars[0].Id<0 && Cars[1].Id<0; }
	};

	inline FPass Pass(int Id,double Range,double Pan,double Speed,double Towards,
		bool Braking,bool Covered,double Conversation)
	{
		if (Range>=Radius || Speed<.142 || Id<0) { return {}; }
		const double Left=std::clamp((Radius-Range)/7.5,.0,1.);
		const double Fade=Left*Left*(3.-2.*Left);
		const double Rolling=std::clamp((Speed-.142)/4.839,.0,1.);
		const double Gain=Fade*std::sqrt(Rolling)/(1.+Range*Range/56.)*
			(1.-.748*std::clamp(Conversation,.0,1.))*(Covered ? .36 : 1.);
		const double Offset=.816*std::clamp(Pan,-1.,1.);
		const double Radial=Speed*std::clamp(Towards,-1.,1.);
		return {Id,static_cast<float>(Gain*std::sqrt(1.-Offset)),static_cast<float>(Gain*std::sqrt(1.+Offset)),
			static_cast<float>(Speed),static_cast<float>(343./(343.-Radial)),Braking ? 1.f : 0.f,Covered ? 1.f : 0.f};
	}

	// The seal exhales at the valve, then the air column sounds briefly
	// at each elbow. The control curve follows the *travelled* fraction
	// of tube. No tones are generated at the two resting positions.
	inline FPass Carrier(double Seconds,double Range,double Pan,bool Covered,double Conversation)
	{
		if (Range>=14. || Seconds<=.0 || Seconds>=5.241) { return {}; }
		auto Smooth=[](double T)
		{
			T=std::clamp(T,.0,1.);
			return T*T*(3.-2.*T);
		};
		auto Breath=[&](double T) { return Smooth(1.-std::abs(T)); };
		const double T=std::clamp((Seconds-.548)/4.693,.0,1.);
		const double Travel=Smooth(T);
		const double Air=4.*T*(1.-T);
		const double Open=Breath((Seconds-.519)/.436);
		const double Bend=Breath((Travel-.173)/.148)+Breath((Travel-.833)/.123);
		const double End=Breath((Seconds-4.937)/.291);
		const double Strength=Smooth(Seconds/.18)*Smooth((5.241-Seconds)/.251);
		const double Hush=Smooth((14.-Range)/5.);
		const double Gain=Strength*Hush*.78/(1.+Range*Range/45.)*
			(1.-.748*std::clamp(Conversation,.0,1.))*(Covered ? .398 : 1.);
		const double Offset=.81*std::clamp(Pan,-1.,1.);
		const double Pitch=411.+122.*Air+48.*Open+39.*Bend-32.*End+17.*Travel;
		const double Guide=.21*Air+.82*Open+.575*Bend+.237*End;
		const double Bypass=.473*Air+.66*Open+.296*Bend+.714*End;
		return {Tube,static_cast<float>(Gain*std::sqrt(1.-Offset)),static_cast<float>(Gain*std::sqrt(1.+Offset)),
			.0f,1.f,.0f,Covered ? 1.f : .0f,static_cast<float>(Pitch),
			static_cast<float>(Guide),static_cast<float>(Bypass)};
	}

	// Keep identities stable when cars pass on opposite sides. A new source
	// must be appreciably closer than an audible one to displace it.
	struct FNearest
	{
		struct FChoice { int Id=-1; double Rank=Radius; };
		std::array<int,Voices> Previous{{-1,-1}};
		std::array<FChoice,Voices> Candidates{};
		void Offer(int Id,double D)
		{
			if (D>=Radius || Id<0) { return; }
			FChoice In{Id,D-(Id==Previous[0] || Id==Previous[1] ? 1.833 : .0)};
			for (auto& Pick:Candidates)
			{
				if (In.Rank<Pick.Rank) { std::swap(Pick,In); }
			}
		}
		std::array<int,Voices> Slots(bool InTransit=false) const
		{
			if (InTransit)
			{
				const int NextCar=Candidates[0].Id;
				if (Previous[0]==Tube || (Previous[1]==NextCar && NextCar>=0))
				{
					return {{Tube,NextCar}};
				}
				return {{NextCar,Tube}};
			}
			if (Previous[1]==Candidates[0].Id || (Previous[0]>=0 && Previous[0]==Candidates[1].Id))
			{
				return {{Candidates[1].Id,Candidates[0].Id}};
			}
			return {{Candidates[0].Id,Candidates[1].Id}};
		}
	};

	// Bounded single producer / single consumer ring. A paused audio device
	// only drops excess control frames. The game thread never blocks.
	class FControl
	{
		static constexpr unsigned Count=16;
		static_assert(std::atomic<unsigned>::is_always_lock_free);
		std::array<FMix,Count> Queue{};
		std::atomic<unsigned> First{0},Next{0};
	public:
		bool Publish(const FMix& Value)
		{
			const unsigned Here=Next.load(std::memory_order_relaxed);
			const unsigned After=(Here+1u)%Count;
			if (After==First.load(std::memory_order_acquire)) { return false; }
			Queue[Here]=Value;
			Next.store(After,std::memory_order_release);
			return true;
		}
		bool Read(FMix& Value)
		{
			const unsigned Here=First.load(std::memory_order_relaxed);
			const unsigned End=Next.load(std::memory_order_acquire);
			if (Here==End) { return false; }
			Value=Queue[(End+Count-1u)%Count];
			First.store(End,std::memory_order_release);
			return true;
		}
	};

	class FMotor
	{
		int Id=-1;
		std::uint32_t Seed=1979;
		float L=0.f,R=0.f,Speed=0.f,Shift=1.f,Drag=0.f,Panel=0.f;
		float Fine=0.f,Tyre=0.f,Road=0.f,Low=0.f,Screen=0.f;
		float Whistle=0.f,Pressure=0.f,Vent=0.f;
		float Hub=0.f,Coil=0.f,Drive=0.f,Slip=0.f;

		static float Slew(float& X,float Target,float Step)
		{
			X+=(Target-X)*Step;
			return X;
		}
		static float Tone(float& Phase,float Hz)
		{
			Phase+=Hz/Rate;
			if (Phase>=1.f) { Phase-=1.f; }
			const float X=2.f*Phase-1.f;
			const float Y=4.f*X*(1.f-std::abs(X));
			return Y*(.775f+.225f*std::abs(Y));
		}
	public:
		void Add(const FPass& Request,float& Left,float& Right)
		{
			// A short release on replacement suppresses clicks or a
			// sudden pitch glide from one power train to another.
			if (Request.Id!=Id && L+R<.00084f)
			{
				Id=Request.Id;
				if (Id>=0)
				{
					Seed=1979u+11371u*static_cast<unsigned>(Id);
					Speed=Request.Speed;
					Shift=Request.Doppler;
					Panel=Request.Wall;
					Whistle=Request.Whistle;
					Pressure=Vent=0.f;
				}
			}
			if (Id<0) { return; }
			if (Request.Id==Id)
			{
				Slew(Speed,Request.Speed,.00123f);
				Slew(Shift,Request.Doppler,.00142f);
				Slew(Drag,Request.Brake,.0006f);
				Slew(Panel,Request.Wall,.00075f);
				if (Id==Tube)
				{
					Slew(Whistle,Request.Whistle,.00141f);
					Slew(Pressure,Request.Pressure,.00103f);
					Slew(Vent,Request.Vent,.00141f);
				}
				Slew(L,Request.Left,.00137f);
				Slew(R,Request.Right,.00137f);
			}
			else
			{
				Slew(L,0.f,.0038f);
				Slew(R,0.f,.0038f);
			}
			Seed=Seed*1664525u+1013904223u;
			const float Noise=static_cast<float>(Seed>>8)*(1.f/8388608.f)-1.f;
			Slew(Fine,Noise,.534f);
			Slew(Tyre,Fine,.102f);
			Slew(Road,Tyre,.0227f);
			Slew(Low,Road,.00421f);
			float Sound;
			if (Id==Tube)
			{
				const float Pitch=Whistle*(1.f+.0026f*Tone(Hub,4.761f)+.015f*Road);
				const float Guide=.0167f*Tone(Drive,Pitch)+.0031f*Tone(Coil,Pitch*2.011f);
				const float Air=(Fine-Tyre)*.017f+(Tyre-Road)*.068f+(Road-Low)*.057f;
				Sound=Pressure*(1.f+.52f*Low)*Guide+Vent*Air;
			}
			else
			{
				const float Roll=Tone(Hub,.41233f*Speed*Shift);
				const float Motor=(51.23f+Speed*18.2f)*Shift*(.935f+static_cast<float>(Id%7)*.0212f);
				const float Chassis=.0097f*Tone(Drive,Motor)+.00637f*Tone(Coil,2.03f*Motor);
				const float Regen=Drag*.00636f*Tone(Slip,3.819f*Motor);
				const float Contact=(Road-Low)*.217f+(Tyre-Road)*.136f;
				const float Spray=(Fine-Tyre)*(.016f+.0017f*Speed);
				Sound=Chassis+Regen+(Contact+Spray)*(1.f+.115f*Roll);
			}
			Slew(Screen,Sound,.132f);
			const float Out=Sound+(Screen-Sound)*Panel;
			Left+=L*Out;
			Right+=R*Out;
		}
	};

	class FMixer
	{
		std::array<FMotor,Voices> Motors;
		FMix Current{};
		int Age=Rate;
		static std::int16_t Word(float Value)
		{
			return static_cast<std::int16_t>(std::clamp(Value*27450.f,-19000.f,19000.f));
		}
	public:
		FControl Input;
		void Render(std::int16_t* Target,int Frames)
		{
			if (Input.Read(Current)) { Age=0; }
			for (int I=0;I<Frames;++I)
			{
				if (Age<Rate && ++Age==Rate/2) { Current={}; }
				float L=0.f,R=0.f;
				for (int K=0; K<Voices; ++K) { Motors[K].Add(Current.Cars[K],L,R); }
				*Target++=Word(L);
				*Target++=Word(R);
			}
		}
	};
}
