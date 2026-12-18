#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

// One stereo stream covers the four rooms. The sound thread knows
// nothing about sites, listeners, actors or menus. A dry spout still
// drips and the treadle still moves slowly when nobody is helping.
namespace RainAudio
{
	inline constexpr int Rate=48000;
	inline constexpr int Count=4;
	struct Pan
	{
		float L=0.f;
		float R=0.f;
	};
	struct Mix
	{
		Pan Basin, Loom, Clay, Tea;
		float Running=0.f;
		float Full=0.f;
		float Drain=0.f;
		float Spinning=0.f;
		float Weaving=0.f;
		float Peak() const
		{
			return std::max({Basin.L,Basin.R,Loom.L,Loom.R,Clay.L,Clay.R,Tea.L,Tea.R});
		}
	};

	// House-space metres, right vector in the same basis as the ear.
	// Storeys communicate across the stair through a much smaller
	// opening than the workshop balcony. Keep the roof audible outside.
	struct Ear
	{
		double X,Y,Z,RightX,RightY;
		double Speech;
		Pan Source(double A,double B,double C,double Range) const
		{
			const double Dx=A-X,Dy=B-Y,Dz=C-Z;
			const double D2=Dx*Dx+Dy*Dy+Dz*Dz;
			const double Dist=std::sqrt(D2);
			if (Dist>17. || !std::isfinite(Dist)) { return {}; }
			const auto Cut=[](double Height,double Floor) { return std::clamp((Height-Floor)*.9+.5,0.,1.); };
			const double Landing=std::clamp(1.-std::hypot(X-5.63,Y-16.54)/4.25,0.,1.);
			const double Storeys=std::abs(Cut(Z,-.24)-Cut(C,-.24))+std::abs(Cut(Z,3.73)-Cut(C,3.73));
			const double Through=std::pow(.091+.348*Landing,Storeys);
			const double Voice=1.-.78*std::clamp(Speech,0.,1.);
			const double Gain=Voice*Through*std::clamp((17.-Dist)*.25,0.,1.)/(1.+D2/(Range*Range));
			const double P=.81*std::clamp((RightX*Dx+RightY*Dy)/std::max(Dist,.718),-1.,1.);
			return {static_cast<float>(Gain*std::sqrt(1.-P)),static_cast<float>(Gain*std::sqrt(1.+P))};
		}
	};

	class House
	{
		static constexpr float Dt=1.f/Rate;
		std::uint32_t Seed=0x5affc073u;
		float Fine=0.f,Broad=0.f,Dark=0.f,Pressure=0.f,Wind=0.f;
		float Resonance=0.f,Drop=0.f,Splash=0.f,Water=0.f,Air=0.f,Note=0.f,Jet=0.f,Out=0.f;
		float Wood=0.f,Strike=0.f,Cloth=0.f,Arm=0.f,Roll=0.f,Spin=0.f,Boat=0.f,Drive=0.f;
		float Saucer=0.f,Rasp=0.f,Breath=0.f,Plate=0.f,Brush=0.f;
		int Next=8451;
		std::array<Pan,Count> Current{};
		static float Smooth(float& V,float Target,float RatePerFrame)
		{
			V+=(Target-V)*RatePerFrame;
			if (std::abs(V)<1.e-18f) { V=0.f; }
			return V;
		}
		float Random()
		{
			Seed^=Seed<<13;
			Seed^=Seed>>17;
			Seed^=Seed<<5;
			return (Seed>>8)*(1.f/8388608.f)-1.f;
		}
		static float Osc(float& Phase,float Hz)
		{
			Phase+=Hz*Dt;
			if (Phase>=1.f) { Phase-=1.f; }
			const float X=2.f*Phase-1.f;
			const float Y=4.f*X*(1.f-std::abs(X));
			return Y*(.775f+.225f*std::abs(Y));
		}
		float WaterSound(const Mix& Controls)
		{
			// The trapped air column shortens as the jug fills. The
			// resonance rises continuously through the marked level.
			Smooth(Jet,Controls.Running,.00152f);
			Smooth(Out,Controls.Drain,.00094f);
			Smooth(Air,Controls.Full,.00041f);
			if (--Next<1)
			{
				Next=966+int((1.f-Jet)*(16631.f+13394.f*Random()));
				Drop=.66f+.24f*Random();
				Note=736.f+Air*631.f+274.f*Random();
			}
			Smooth(Splash,Drop,.023f);
			Smooth(Drop,0.f,.00178f);
			const float Drip=Osc(Resonance,Note-288.f*Splash)*Splash;
			const float Jug=Osc(Water,177.f+356.f*Air+33.f*Pressure);
			const float Wash=(Fine-Broad)*(.019f+.193f*Jet)+(Broad-Dark)*(.064f+.288f*Jet);
			const float Slosh=Out*(.275f*Broad+.641f*(Dark-Pressure)+.077f*Drip);
			return Wash+Slosh+.075f*Drip+Jet*(.014f+.064f*Dark)*Jug;
		}
		float LoomSound(const Mix& Controls)
		{
			Smooth(Drive,Controls.Weaving,.000156f);
			// Two wooden catches per cycle, slightly different pitches at
			// either end. The hiss of the reed precedes the next stroke.
			Arm+=Dt*(.36f+.93f*Drive);
			if (Arm>=.5f)
			{
				Arm-=.5f;
				Boat=1.f-Boat;
				Strike=.62f+.19f*Boat+.084f*Random();
			}
			const float Weft=1.f-std::abs(4.f*Arm-1.f);
			Smooth(Cloth,Strike,.018f);
			Smooth(Strike,0.f,.00087f);
			const float Rap=Osc(Wood,212.f+32.f*Boat+54.f*Cloth);
			return (Fine-Broad)*Weft*(.051f+.053f*Drive)+(.081f+.058f*Drive)*Cloth*(Rap+1.42f*Broad);
		}
		float ClaySound(const Mix& Controls)
		{
			Smooth(Spin,Controls.Spinning,.00015f);
			const float PressureOnRim=.57f+.36f*Osc(Roll,.03056f+.425f*Spin);
			const float Rough=(Broad-Dark)*(.194f+.156f*PressureOnRim);
			const float Metal=Osc(Plate,113.f+21.f*PressureOnRim+73.f*Spin);
			return (.29f+.71f*Spin)*(Rough+.031f*Metal*PressureOnRim+.116f*Dark);
		}
		float RoofSound()
		{
			// A loose tea glass buzzes in the windcatcher. Its ceramic
			// ring is excited only on stronger gusts.
			const float Draft=.5f+.31f*Osc(Breath,.149f)+.19f*Osc(Brush,.442f);
			const float Rustle=(Fine-Broad)*.043f+(Broad-Pressure)*.081f;
			Smooth(Rasp,std::max(0.f,Draft-.72f),.0013f);
			const float Ring=Osc(Saucer,1447.f+19.f*Dark);
			return Draft*Rustle+.031f*Rasp*Ring+.134f*Wind;
		}
	public:
		void Render(const Mix& Controls,std::int16_t* Output,int Frames)
		{
			const Pan Requested[]={Controls.Basin,Controls.Loom,Controls.Clay,Controls.Tea};
			for (int F=0;F<Frames;++F)
			{
				Smooth(Fine,Random(),.316f); Smooth(Broad,Fine,.109f);
				Smooth(Dark,Broad,.026f); Smooth(Pressure,Dark,.00713f); Smooth(Wind,Pressure,.0021f);
				const float Source[]={WaterSound(Controls),LoomSound(Controls),ClaySound(Controls),RoofSound()};
				float L=0.f,R=0.f;
				for (int I=0; I<Count; ++I)
				{
					L+=Smooth(Current[I].L,Requested[I].L,.00078f)*Source[I];
					R+=Smooth(Current[I].R,Requested[I].R,.00078f)*Source[I];
				}
				*Output++=static_cast<std::int16_t>(std::clamp(L*24471.f,-30600.f,30600.f));
				*Output++=static_cast<std::int16_t>(std::clamp(R*24471.f,-30600.f,30600.f));
			}
		}
	};
}
