#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include "SpaceFlightSound.h"

namespace Starling
{
	enum class ESound : unsigned char { Cabin, Press, Loft };

	// Only one emitter is active in either workshop. The press has a
	// once-per-revolution bearing knock between the two sheet strokes.
	// A sheet of water draining over the drying table replaces it in town.
	class Workshop
	{
		static constexpr float Dt=1.f/spaceflight::sound::SampleRate;
		std::uint32_t Seed=0x61ceff73u;
		float Left=0.f,Right=0.f,Slow=0.f,Fast=0.f,High=0.f,Low=0.f,Pressure=0.f;
		float Wheel=0.f,Tap=0.f,Impact=0.f,Film=0.f,Metal=0.f,Bowl=0.f;
		float Drop=0.f,Note=0.f,Pitch=0.f,Cloth=0.f;
		int Next=13862;

		float Noise()
		{
			Seed^=Seed<<13;
			Seed^=Seed>>17;
			Seed^=Seed<<5;
			return static_cast<float>(Seed>>8)*(1.f/8388608.f)-1.f;
		}
		static float Tone(float& Phase,float Hz)
		{
			Phase+=Hz*Dt;
			if (Phase>=1.f) { Phase-=1.f; }
			const float X=2.f*Phase-1.f;
			const float Y=4.f*X*(1.f-std::abs(X));
			return Y*(.775f+.225f*std::abs(Y));
		}
		static void Follow(float& V,float Aim,float Rate)
		{
			V+=Rate*(Aim-V);
			if (std::abs(V)<1.e-16f) { V=.0f; }
		}
		float Turn(float Random)
		{
			const float Old=Wheel;
			Wheel+=Dt*(.686f+.033f*Tone(Slow,.217f)+.0047f*Pressure);
			if (Wheel>=1.f)
			{
				Wheel-=1.f;
				Impact=.78f+.078f*Random;
				Film=1.f;
			}
			else if (Old<.489f && Wheel>=.489f) { Impact=.54f+.081f*Random; }
			else if (Old<.533f && Wheel>=.533f) { Impact=.29f+.057f*Random; }
			else if (Old<.871f && Wheel>=.871f) { Film=.671f; }
			Follow(Tap,Impact,.015f);
			Follow(Impact,.0f,.00083f);
			Follow(Film,.0f,.000224f);
			const float Hiss=(High-Fast)*(.034f+.171f*Film);
			const float Roller=Tone(Metal,86.f+4.06f*Pressure+1.7f*Tap);
			const float Knock=Tone(Bowl,327.f+17.f*Tap);
			return Hiss+Roller*(.013f+.012f*Film)+.057f*Fast
				+Tap*(.162f*Knock+.201f*Roller+.166f*High);
		}
		float Wash(float Random)
		{
			const float Drip=Tone(Slow,.202f);
			if (--Next<1)
			{
				Next=6929+int((1.f+Random)*13620.f);
				Drop=.54f+.28f*Noise();
				Pitch=813.f+SamplePitch();
			}
			Follow(Cloth,Drop,.029f);
			Follow(Drop,.0f,.00069f);
			const float Gulp=Tone(Note,Pitch-396.f*Cloth);
			const float Swirl=(.047f+.022f*Drip+.011f*Pressure);
			const float Air=(High-Fast)*Swirl+(Fast-Low)*(.086f+.041f*Drip);
			return Air+Cloth*(.091f*Gulp+.074f*Tone(Bowl,444.f))+.042f*Low;
		}
		float SamplePitch() { return 314.f*Noise()+188.f*Noise(); }

	public:
		void Render(ESound Room,const spaceflight::sound::Mix& Input,std::int16_t* Out,int Frames)
		{
			const float Volume=std::clamp(Input.Gain,0.f,1.f)*(1.f-.756f*std::clamp(Input.Voice,0.f,1.f));
			const float Across=.78f*std::clamp(Input.Pan,-1.f,1.f);
			const float L=std::sqrt(1.f-Across)*Volume;
			const float R=std::sqrt(1.f+Across)*Volume;
			for (int I=0; I<Frames; ++I)
			{
				Follow(Left,L,.00068f);
				Follow(Right,R,.00068f);
				const float Random=Noise();
				Follow(High,Random,.244f);
				Follow(Fast,High,.063f);
				Follow(Low,Fast,.019f);
				Follow(Pressure,Low,.00281f);
				const float Value=Room==ESound::Press ? Turn(Random) : Wash(Random);
				const float Pcm=26174.f*Value;
				*Out++=static_cast<std::int16_t>(std::clamp(Left*Pcm,-30500.f,30500.f));
				*Out++=static_cast<std::int16_t>(std::clamp(Right*Pcm,-30500.f,30500.f));
			}
		}
	};
}
