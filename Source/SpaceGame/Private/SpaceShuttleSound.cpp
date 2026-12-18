#include "SpaceShuttle.h"

#include "Audio.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "Sound/SoundGroups.h"
#include "Sound/SoundWaveProcedural.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceShuttleAcoustics.h"
#include "SpaceShuttleWorkshop.h"

namespace StarlingAudio
{
	// A procedural source holds just the synth and the last published
	// controls. It can finish its fade after a passenger or a site goes away.
	struct FBus
	{
		spaceflight::sound::Mailbox Control;
		spaceflight::sound::Synth Cabin;
		const Starling::ESound Mode;
		Starling::Workshop Shop;
		explicit FBus(Starling::ESound Type) : Mode(Type) {}
		spaceflight::sound::Mix Last;
		std::array<int16,4096> Pcm{};
		int32 Age=0;

		void Render(USoundWaveProcedural& Sink,int32 Needed)
		{
			if (Control.ReadLatest(Last)) { Age=0; }
			while (Needed>=2)
			{
				const int32 Frames=FMath::Min(Needed/2,static_cast<int32>(Pcm.size()/2));
				if (Age>=spaceflight::sound::SampleRate) { Last={}; }
				if (Mode==Starling::ESound::Cabin) { Cabin.Render(Last,Pcm.data(),Frames); }
				else { Shop.Render(Mode,Last,Pcm.data(),Frames); }
				Sink.QueueAudio(reinterpret_cast<const uint8*>(Pcm.data()),Frames*4);
				Age=FMath::Min(Age+Frames,spaceflight::sound::SampleRate);
				Needed-=2*Frames;
			}
		}
	};

	static float Level(UWorld* World)
	{
		static const bool Mute=FParse::Param(FCommandLine::Get(),TEXT("NoShuttleAudio"))
			|| FParse::Param(FCommandLine::Get(),TEXT("NoFlightAudio"))
			|| FParse::Param(FCommandLine::Get(),TEXT("NoSound"));
		if (Mute || !World || !World->AllowAudioPlayback() || !FApp::CanEverRenderAudio()
			|| IsRunningCommandlet() || GIsAutomationTesting) { return 0.f; }
		static IConsoleVariable* Gain=IConsoleManager::Get().FindConsoleVariable(TEXT("space.FlightVolume"));
		return Gain ? FMath::Clamp(Gain->GetFloat(),0.f,1.5f) : .88f;
	}

	static void Cue(UWorld* World,const Starling::Service& Run,Starling::ERun Before,
		const FTransform& Vessel,float Master)
	{
		using namespace Starling;
		if (Run.Stage==Before || Master<=0.f) { return; }
		const auto PilotLight=Vessel.TransformPositionNoScale(FVector(37.,955.,215.));
		const auto Seal=Vessel.TransformPositionNoScale(FVector(0.,16.,144.));
		const auto Keel=Vessel.TransformPositionNoScale(FVector(0.,711.,-62.));
		switch (Run.Stage)
		{
		case ERun::Seal:
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::DoorSlideClose,Seal,.48f*Master,.76f);
			break;
		case ERun::Crossing:
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::ShipGearLock,Keel,.284f*Master,.742f);
			break;
		case ERun::Open:
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::ElevatorLatch,Keel,.328f*Master,.743f);
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::DoorSlideOpen,Seal,.44f*Master,.76f);
			break;
		case ERun::Berth:
			SpaceMechAudio::PlayOneShot(World,Run.Port ? ESpaceMechSound::ElevatorChimeDown
				: ESpaceMechSound::ElevatorChimeUp,PilotLight,.181f*Master,1.193f);
			break;
		default: break;
		}
	}
}

struct FSpaceShuttleSound
{
	TSharedPtr<StarlingAudio::FBus,ESPMode::ThreadSafe> Stream;
	TWeakObjectPtr<UAudioComponent> Speaker;
	FVector Last=FVector::ZeroVector;
	double Retry=0.;
	float Gain=0.f;
	bool bPrimed=false;
	const Starling::ESound Mode;
	explicit FSpaceShuttleSound(Starling::ESound Type=Starling::ESound::Cabin) : Mode(Type) {}

	void Update(USceneComponent* Anchor,const spaceflight::sound::Mix& Mix,float Volume,double Dt)
	{
		Retry-=Dt;
		if (!Speaker.IsValid() || !Speaker->IsPlaying())
		{
			if (Retry>0.) { return; }
			Retry=2.;
			Stream=MakeShared<StarlingAudio::FBus,ESPMode::ThreadSafe>(Mode);
			Stream->Control.Publish(Mix);
			auto* Wave=NewObject<USoundWaveProcedural>(GetTransientPackage());
			Wave->SetSampleRate(spaceflight::sound::SampleRate);
			Wave->NumChannels=2;
			Wave->Duration=INDEFINITELY_LOOPING_DURATION;
			Wave->bLooping=false;
			Wave->SoundGroup=SOUNDGROUP_Effects;
			Wave->Priority=1.35f;
			Wave->OnSoundWaveProceduralUnderflow.BindLambda([Bus=Stream](USoundWaveProcedural* Sink,int32 Need)
			{
				if (Sink) { Bus->Render(*Sink,Need); }
			});
			Gain=Volume;
			Speaker=UGameplayStatics::SpawnSoundAttached(Wave,Anchor,NAME_None,FVector::ZeroVector,
				FRotator::ZeroRotator,EAttachLocation::KeepRelativeOffset,true,Gain);
			return;
		}
		if (Gain!=Volume)
		{
			Gain=Volume;
			Speaker->SetVolumeMultiplier(Gain);
		}
		Stream->Control.Publish(Mix);
	}
};

void FSpaceShuttle::StopSound()
{
	if (Propulsion && Propulsion->Speaker.IsValid()) { Propulsion->Speaker->FadeOut(.243f,0.f); }
	Propulsion.Reset();
}

void FSpaceShuttle::Sound(ASpaceGameMode& Realm,Starling::ERun Before,double Dt)
{
	if (Run.Waiting() && Before==Run.Stage) { return; }
	auto* World=Realm.GetWorld();
	const float Master=StarlingAudio::Level(World);
	const auto* Rider=Guest.Get();
	if (!Rider || Master<=0.f || !Car.IsValid()) { StopSound(); return; }
	if (Dt<=0.) { return; }
	const auto Frame=Vessel();
	StarlingAudio::Cue(World,Run,Before,Frame,Master);
	if (Run.Waiting()) { StopSound(); return; }

	if (!Propulsion) { Propulsion=MakeShared<FSpaceShuttleSound>(); }
	const FVector Centre=Realm.Planet ? Realm.Planet->GetActorLocation() : FVector::ZeroVector;
	const FVector At=Frame.GetLocation()-Centre;
	Starling::CabinEar Ear;
	Ear.Speed=Propulsion->bPrimed ? FVector::Distance(At,Propulsion->Last)*.01/Dt : 0.;
	Ear.Height=(At.Size()-(Room(1).GetLocation()-Centre).Size())*.01;
	Ear.Right=-Rider->LookDirection().Dot(Frame.GetUnitAxis(EAxis::X));
	Ear.Shield=Shade/72.;
	Ear.Retracted=Lift;
	Ear.Voice=Realm.Menu().IsOpen() && !Realm.Menu().Page().SpokenLine.IsEmpty() ? 1. : Rider->HeardFresh();
	Propulsion->Last=At;
	Propulsion->bPrimed=true;
	Propulsion->Update(Car->GetRootComponent(),Starling::CabinMix(Run,Ear),Master,Dt);
}

void FSpaceShuttle::WorkshopSound(ASpaceGameMode& Realm,const ASpaceCharacter& Walker,double Dt)
{
	if (Dt<=0.) { return; }
	const FTransform Hall=Room(Run.Port);
	const FVector Ear=Hall.InverseTransformPositionNoScale(Walker.InteractionHeadCm())*.01;
	// The mill and press occupy the same shop on opposite sides of the line.
	// Nothing runs when the player is off the premises or aboard a vehicle.
	if (Ear.Z<.31 || Ear.Z>5.86 || Ear.X < -20. || Ear.X>9.26 || Ear.Y<-.18 || Ear.Y>25.61
		|| Walker.IsAboard() || Walker.IsRiding())
	{
		if (Propulsion) { StopSound(); }
		return;
	}
	const float Volume=StarlingAudio::Level(Realm.GetWorld());
	if (Volume<=0.f) { StopSound(); return; }

	const bool bLoft=Run.Port==1;
	const FVector Source=bLoft ? FVector(-13.811,3.068,1.47) : FVector(-13.781,3.621,1.197);
	const FVector Ray=Ear-Source;
	// The engine is across a glass partition from main sorting. Give
	// direct sound through the two open doorways its own line of sight.
	double Transmission=1.;
	if (Ear.X>-7.68)
	{
		const double Y=Source.Y+Ray.Y*(-7.68-Source.X)/Ray.X;
		Transmission*=1.-.73*FMath::SmoothStep(1.12,2.06,FMath::Abs(Y-7.611));
	}
	if (Ear.Y>12.62)
	{
		const double X=Source.X+Ray.X*(12.62-Source.Y)/Ray.Y;
		Transmission*=1.-.73*FMath::SmoothStep(1.12,2.06,FMath::Abs(X+13.04));
	}
	if (Ear.Y<2.) { Transmission*=FMath::SmoothStep(-.18,2.,Ear.Y); }
	const double Gain=Transmission*(1.-FMath::SmoothStep(21.,26.,Ray.Size()))/(1.+Ray.SizeSquared()/53.);
	const float Envelope=static_cast<float>(FMath::Clamp(Gain,0.,1.));
	const auto Mode=bLoft ? Starling::ESound::Loft : Starling::ESound::Press;
	if (Propulsion && Propulsion->Mode!=Mode) { StopSound(); }
	if (Envelope<.002f) { StopSound(); return; }
	if (!Propulsion) { Propulsion=MakeShared<FSpaceShuttleSound>(Mode); }
	const FVector Look=Hall.InverseTransformVectorNoScale(Walker.LookDirection());
	const auto Right=FVector::UpVector.Cross(Look).GetSafeNormal();
	spaceflight::sound::Mix Mix;
	Mix.Gain=Envelope;
	Mix.Pan=static_cast<float>(Right.Dot(-Ray.GetSafeNormal()));
	Mix.Voice=Realm.Menu().IsOpen() && !Realm.Menu().Page().SpokenLine.IsEmpty()
		? 1.f : static_cast<float>(Walker.HeardFresh());
	Propulsion->Update(Car->GetRootComponent(),Mix,Volume,Dt);
}
