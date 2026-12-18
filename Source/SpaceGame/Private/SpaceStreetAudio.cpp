#include "SpaceStreetAudio.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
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
#include "SpaceSite.h"
#include "SpaceStreetLife.h"

namespace StreetAudio
{
	static float Volume(UWorld* World)
	{
		static const bool bSilent=FParse::Param(FCommandLine::Get(),TEXT("NoStreetAudio"))
			|| FParse::Param(FCommandLine::Get(),TEXT("NoSound"));
		if (bSilent || !World || !World->AllowAudioPlayback() || !FApp::CanEverRenderAudio()
			|| IsRunningCommandlet() || GIsAutomationTesting) { return .0f; }
		static const IConsoleVariable* Gain=IConsoleManager::Get().FindConsoleVariable(TEXT("space.FlightVolume"));
		return Gain ? FMath::Clamp(Gain->GetFloat(),.0f,1.5f) : .88f;
	}

	struct FBus
	{
		FMixer Mixer;
		std::array<int16,4096> Samples{};
		void Fill(USoundWaveProcedural& Sink,int32 Need)
		{
			while (Need>=2)
			{
				const int32 Frames=FMath::Min(Need/2,static_cast<int32>(Samples.size()/2));
				Mixer.Render(Samples.data(),Frames);
				Sink.QueueAudio(reinterpret_cast<const uint8*>(Samples.data()),Frames*4);
				Need-=2*Frames;
			}
		}
	};
}

// Only the game thread owns this structure. The short-lived procedural
// source retains just FBus until its final buffer has finished rendering.
struct FSpaceStreetAudio
{
	std::array<int,StreetAudio::Voices> Source{{-1,-1}};
	std::array<bool,StreetAudio::Voices> Covered{};
	std::array<double,StreetAudio::Voices> Check{};
	TSharedPtr<StreetAudio::FBus,ESPMode::ThreadSafe> Bus;
	TWeakObjectPtr<UAudioComponent> Speaker;
	float Volume=.0f;
	double Quiet=.0,Retry=.0;

	void Publish(USceneComponent* Root,const StreetAudio::FMix& Mix,float Level,double Dt)
	{
		Retry-=Dt;
		if (!Speaker.IsValid() || !Speaker->IsPlaying())
		{
			if (Retry>.0 || Mix.Empty()) { return; }
			Retry=1.9;
			Bus=MakeShared<StreetAudio::FBus,ESPMode::ThreadSafe>();
			Bus->Mixer.Input.Publish(Mix);
			auto* Wave=NewObject<USoundWaveProcedural>(GetTransientPackage());
			Wave->SetSampleRate(StreetAudio::Rate);
			Wave->NumChannels=2;
			Wave->Duration=INDEFINITELY_LOOPING_DURATION;
			Wave->bLooping=false;
			Wave->SoundGroup=SOUNDGROUP_Effects;
			Wave->Priority=.53f;
			Wave->OnSoundWaveProceduralUnderflow.BindLambda([Buffer=Bus](USoundWaveProcedural* Sink,int32 Count)
			{
				if (Sink) { Buffer->Fill(*Sink,Count); }
			});
			// A single, already stereo bus on the site root. Do not attach
			// audio components to moving or culled vehicles.
			Volume=Level;
			Speaker=UGameplayStatics::SpawnSoundAttached(Wave,Root,NAME_None,FVector::ZeroVector,
				FRotator::ZeroRotator,EAttachLocation::KeepRelativeOffset,true,Volume);
			return;
		}
		if (Volume!=Level)
		{
			Volume=Level;
			Speaker->SetVolumeMultiplier(Volume);
		}
		Bus->Mixer.Input.Publish(Mix);
	}
};

void FSpaceStreetLife::StopAudio()
{
	if (!Audio) { return; }
	if (Audio->Speaker.IsValid()) { Audio->Speaker->Stop(); }
	Audio.Reset();
}

void FSpaceStreetLife::UpdateAudio(ASpaceSite& Site,ASpaceGameMode& Game,const ASpaceCharacter* Walker,double Dt)
{
	auto* World=Site.GetWorld();
	const float Level=Walker ? StreetAudio::Volume(World) : .0f;
	if (!Walker || !World || Level<=.0f)
	{
		StopAudio();
		return;
	}
	const auto Head=Walker->InteractionHeadCm();
	const auto Height=Site.GetActorUpVector()*79.;
	StreetAudio::FNearest Nearby;
	if (Audio) { Nearby.Previous=Audio->Source; }
	for (int32 I=0; I<Vans.Num(); ++I)
	{
		const auto& Cab=Vans[I];
		if (!Cab.bNear || Cab.Speed<.142) { continue; }
		const auto* Chassis=Cab.Body.Get();
		if (Chassis && Chassis->IsVisible())
		{
			Nearby.Offer(I,(Chassis->GetComponentLocation()+Height-Head).Size()*.01);
		}
	}
	const auto* Cartridge=Objects.Capsule.Get();
	const bool Send=Stop.Letter==StreetVisit::ELetter::Ascending && Cartridge && Cartridge->IsVisible() &&
		(Cartridge->GetComponentLocation()-Head).SizeSquared()<1400.*1400.;
	const auto Picks=Nearby.Slots(Send);
	if (Picks[0]<0 && Picks[1]<0)
	{
		if (!Audio) { return; }
		Audio->Quiet+=Dt;
		if (Audio->Quiet>.361) { StopAudio(); return; }
	}
	else
	{
		if (!Audio) { Audio=MakeShared<FSpaceStreetAudio>(); }
		Audio->Quiet=.0;
	}
	const double Conversation=Game.Menu().IsOpen() && !Game.Menu().Page().SpokenLine.IsEmpty() ? 1. : Walker->HeardFresh();
	const auto Right=Site.GetActorUpVector().Cross(Walker->LookDirection()).GetSafeNormal();
	StreetAudio::FMix Mix;
	for (int32 K=0; K<StreetAudio::Voices; ++K)
	{
		const int32 I=Picks[K];
		if (I<0) { continue; }
		const bool Letter=I==StreetAudio::Tube;
		const auto* Body=Letter ? Cartridge : Vans[I].Body.Get();
		if (!Body) { continue; }
		const auto Place=Body->GetComponentLocation()+(Letter ? FVector::ZeroVector : Height);
		const auto To=Place-Head;
		const auto Direction=To.GetSafeNormal();
		if ((Audio->Check[K]-=Dt)<=.0 || Audio->Source[K]!=I)
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(StreetAudioSight),false,Walker);
			Query.AddIgnoredComponent(Body);
			Audio->Covered[K]=World->LineTraceTestByChannel(Head,Place,ECC_Visibility,Query);
			Audio->Check[K]=.149+K*.021;
		}
		if (Letter)
		{
			Mix.Cars[K]=StreetAudio::Carrier(Stop.Slide,To.Size()*.01,Direction.Dot(Right),Audio->Covered[K],Conversation);
		}
		else
		{
			const auto& Cab=Vans[I];
			Mix.Cars[K]=StreetAudio::Pass(I,To.Size()*.01,Direction.Dot(Right),Cab.Speed,
				-Direction.Dot(Body->GetForwardVector()),Cab.bBraking,Audio->Covered[K],Conversation);
		}
	}
	Audio->Source=Picks;
	Audio->Publish(Site.GetRootComponent(),Mix,Level,Dt);
}
