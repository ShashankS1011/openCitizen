#include "SpaceRainSound.h"
#include "SpaceRainHouse.h"

#include "Components/AudioComponent.h"
#include "Containers/CircularQueue.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Sound/SoundGroups.h"
#include "Sound/SoundWaveProcedural.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"

namespace RainAudio
{
	// No audio-thread UObject lookups. If a site is deactivated or its
	// owner disappears unexpectedly the last mix also fades to silence.
	struct FStream
	{
		TCircularQueue<Mix> Input{16};
		House Instruments;
		Mix Last;
		std::array<int16,4096> Buffer{};
		int32 Age=0;

		void Render(USoundWaveProcedural& Sink,int32 Samples)
		{
			for (int32 N=0;N<16 && Input.Dequeue(Last);++N) { Age=0; }
			while (Samples>=2)
			{
				if (Age>=Rate) { Last={}; }
				const int32 Frames=FMath::Min(Samples/2,static_cast<int32>(Buffer.size()/2));
				Instruments.Render(Last,Buffer.data(),Frames);
				Sink.QueueAudio(reinterpret_cast<uint8*>(Buffer.data()),Frames*4);
				Age=FMath::Min(Age+Frames,Rate);
				Samples-=Frames*2;
			}
		}
	};
	static float Level(UWorld* World)
	{
		static const bool bMute=FParse::Param(FCommandLine::Get(),TEXT("NoRainAudio"))
			|| FParse::Param(FCommandLine::Get(),TEXT("NoSound"));
		if (bMute || !World || !World->AllowAudioPlayback() || !FApp::CanEverRenderAudio()
			|| IsRunningCommandlet() || GIsAutomationTesting) { return 0.f; }
		static const IConsoleVariable* Gain=IConsoleManager::Get().FindConsoleVariable(TEXT("space.FlightVolume"));
		return Gain ? FMath::Clamp(Gain->GetFloat(),0.f,1.5f) : .88f;
	}
}

struct FSpaceRainSound
{
	TSharedPtr<RainAudio::FStream,ESPMode::ThreadSafe> Bus;
	TWeakObjectPtr<UAudioComponent> Speaker;
	double CheckAt=0.;
	float Volume=-1.f;
	void Update(USceneComponent* Anchor,const RainAudio::Mix& Controls,double Clock,float Level)
	{
		if (!Speaker.IsValid() || !Speaker->IsPlaying())
		{
			if (Clock<CheckAt) { return; }
			CheckAt=Clock+1.508;
			Bus=MakeShared<RainAudio::FStream,ESPMode::ThreadSafe>();
			Bus->Input.Enqueue(Controls);
			auto* Wave=NewObject<USoundWaveProcedural>(GetTransientPackage());
			Wave->SetSampleRate(RainAudio::Rate);
			Wave->NumChannels=2;
			Wave->Duration=INDEFINITELY_LOOPING_DURATION;
			Wave->bLooping=false;
			Wave->SoundGroup=SOUNDGROUP_Effects;
			Wave->Priority=.78f;
			Wave->OnSoundWaveProceduralUnderflow.BindLambda([Stream=Bus](USoundWaveProcedural* Sink,int32 Samples)
			{
				if (Sink) { Stream->Render(*Sink,Samples); }
			});
			Volume=Level;
			Speaker=UGameplayStatics::SpawnSoundAttached(Wave,Anchor,NAME_None,FVector::ZeroVector,
				FRotator::ZeroRotator,EAttachLocation::KeepRelativeOffset,true,Level);
			return;
		}
		if (Volume!=Level)
		{
			Volume=Level;
			Speaker->SetVolumeMultiplier(Level);
		}
		Bus->Input.Enqueue(Controls);
	}
};

void FSpaceRainHouse::StopAudio()
{
	if (Sound && Sound->Speaker.IsValid()) { Sound->Speaker->FadeOut(.217f,0.f); }
	Sound.Reset();
}

void FSpaceRainHouse::UpdateAudio(ASpaceSite& Site,const ASpaceCharacter& Walker,FVector Eye,double Clock)
{
	// The visitor hears the loom and the cistern below through the stair
	// opening. Mix at the listener so looking back at a source swaps ears.
	if (Eye.X<-12. || Eye.X>20. || Eye.Y<-10. || Eye.Y>28. || Eye.Z<-5. || Eye.Z>9.
		|| Walker.IsAboard() || Walker.IsRiding() || Walker.IsDown())
	{
		if (Sound) { StopAudio(); }
		return;
	}
	const float Level=RainAudio::Level(Site.GetWorld());
	if (Level<=0.f) { StopAudio(); return; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const auto Right=Site.GetActorUpVector().Cross(Walker.LookDirection()).GetSafeNormal();
	const auto R=Local(Site,Walker.InteractionHeadCm()+Right*100.)-Eye;
	const double Speech=Game && Game->Menu().IsOpen() && !Game->Menu().Page().SpokenLine.IsEmpty()
		? 1. : Walker.HeardFresh();
	const RainAudio::Ear Ear{Eye.X,Eye.Y,Eye.Z,R.X,R.Y,Speech};
	constexpr double Valves[]={7.,8.963,10.929};
	RainAudio::Mix Controls;
	Controls.Basin=Ear.Source(Valves[Meter.Ticket.Outlet],11.367,-2.128,4.585);
	Controls.Loom=Ear.Source(-2.551,16.395,1.423,4.238);
	Controls.Clay=Ear.Source(6.824,-.327,1.229,3.031);
	Controls.Tea=Ear.Source(2.761,3.871,4.991,4.318);
	if (Controls.Peak()<(Sound ? .017f : .027f)) { StopAudio(); return; }
	Controls.Running=static_cast<float>(Meter.Valve(Meter.Ticket.Outlet,Clock));
	Controls.Full=static_cast<float>(Meter.Gauge(Meter.Ticket.Outlet,Clock)/Rain::Capacity);
	Controls.Drain=Meter.WetAt>=0. ? static_cast<float>(1.-Rain::Curve((Clock-Meter.WetAt)/Rain::DrainDuration)) : 0.f;
	Controls.Spinning=Clock-WheelAt<5. ? 1.f : 0.f;
	Controls.Weaving=Clock-ShuttleAt<3.8 ? 1.f : 0.f;
	if (!Sound) { Sound=MakeShared<FSpaceRainSound>(); }
	Sound->Update(Site.GetRootComponent(),Controls,Clock,Level);
}
