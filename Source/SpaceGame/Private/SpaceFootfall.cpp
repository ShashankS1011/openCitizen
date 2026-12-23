// Footsteps of the player, the townspeople, crews and fighters: heard from the frame in which the heel lands.
// The nearest eight within fifteen metres, mixed into one stereo voice. (-NoFootsteps: silent. -StepTape: what is played goes into the log.)
#include "SpaceFootfall.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include "Sound/SoundGroups.h"
#include "Sound/SoundWaveProcedural.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "UObject/Package.h"

namespace SpaceFootfall
{
	namespace
	{
#include "SpaceFootfallBank.inl"

		constexpr double Hears = 1500.; // cm
		constexpr int32 Most = 8;       // besides the player

		struct FBus
		{
			FMixer Mixer;
			std::array<int16, 2048> Out{};
			TArray<float> Wave;
			FBus()
			{
				int32 Total = 0;
				for (const int32 N : BankLength) { Total += N; }
				Wave.SetNumUninitialized(Total);
				for (int32 I = 0; I < Total; ++I)
				{
					const int32 V = static_cast<int32>((Bank[I/8] >> (8*(I%8))) & 255u)-128;
					Wave[I] = static_cast<float>((V < 0 ? -1. : 1.)*(FMath::Pow(256., FMath::Abs(V)/127.)-1.)/255.);
				}
				int32 At = 0;
				for (int32 I = 0; I < 25; ++I) { Mixer.Clips[I/5][I%5] = {Wave.GetData()+At, BankLength[I]}; At += BankLength[I]; }
			}
			void Fill(USoundWaveProcedural& Sink, int32 Need)
			{
				for (int32 Frames = 0; Need >= 2; Need -= 2*Frames)
				{
					Frames = FMath::Min(Need/2, static_cast<int32>(Out.size()/2));
					Mixer.Render(Out.data(), Frames);
					Sink.QueueAudio(reinterpret_cast<const uint8*>(Out.data()), Frames*4);
				}
			}
		};

		struct FWalker
		{
			TWeakObjectPtr<AActor> Who;
			TWeakObjectPtr<USkeletalMeshComponent> Mesh;
			TWeakObjectPtr<UPrimitiveComponent> On; // what they walk on: it may be a ship under way
			FFoot Foot[2];
			FVector Was[2] = {FVector::ZeroVector, FVector::ZeroVector};
			double Held = 0., Look = 0.;
			EGround Ground = EGround::Stone;
			uint8 Last = 0;
		};

		struct FState
		{
			TWeakObjectPtr<UWorld> World;
			TArray<FWalker> Walkers;
			TSharedPtr<FBus, ESPMode::ThreadSafe> Bus;
			TWeakObjectPtr<UAudioComponent> Speaker;
			int32 Heard[static_cast<int32>(EGround::Count)] = {};
			double Spent = 0., Longest = 0.;
			int32 Frames = 0;
			double Pick = 0., Retry = 0., Time = 0.;
			FRandomStream Dice{4711};
			TMap<FName, EGround> Kinds;
		};
		FState& State() { static FState S; return S; }

		bool Audible(const UWorld* World)
		{
			static const bool bSilent = FParse::Param(FCommandLine::Get(), TEXT("NoSound"));
			return !bSilent && World && World->AllowAudioPlayback() && FApp::CanEverRenderAudio();
		}

		/** By what the surface is called: the project has no physical materials. */
		EGround Kind(FState& S, const FHitResult& Hit)
		{
			const UPrimitiveComponent* Part = Hit.GetComponent();
			if (!Part) { return EGround::Stone; }
			int32 Section = 0;
			const UMaterialInterface* Material = Hit.FaceIndex >= 0 ? Part->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex, Section) : nullptr;
			if (!Material) { Material = Part->GetMaterial(0); }
			const FName Name = Material ? Material->GetFName() : NAME_None;
			if (const EGround* Known = S.Kinds.Find(Name)) { return *Known; }
			const FString Words = (Name.ToString()+TEXT(" ")+Part->GetName()+TEXT(" ")+(Hit.GetActor() ? Hit.GetActor()->GetClass()->GetName() : FString())).ToLower();
			const auto Has = [&Words](std::initializer_list<const TCHAR*> List) { for (const TCHAR* Each : List) { if (Words.Contains(Each)) { return true; } } return false; };
			const EGround Out = Has({TEXT("sand"), TEXT("dust"), TEXT("snow"), TEXT("gravel"), TEXT("regolith"), TEXT("scree")}) ? EGround::Loose
				: Has({TEXT("grass"), TEXT("soil"), TEXT("dirt"), TEXT("moss"), TEXT("mud"), TEXT("meadow"), TEXT("planet"), TEXT("terrain"), TEXT("forest")}) ? EGround::Earth
				: Has({TEXT("wood"), TEXT("plank"), TEXT("timber")}) ? EGround::Wood
				: Has({TEXT("metal"), TEXT("steel"), TEXT("grate"), TEXT("grating"), TEXT("deck"), TEXT("hull"), TEXT("ship"), TEXT("catwalk"), TEXT("ramp"), TEXT("plate"), TEXT("lift"), TEXT("passenger")}) ? EGround::Metal : EGround::Stone;
			S.Kinds.Add(Name, Out);
			UE_LOG(LogTemp, Display, TEXT("[steps] ground %d for %s"), static_cast<int32>(Out), *Words);
			return Out;
		}

		void Below(FState& S, UWorld& World, FWalker& W, const FVector& Foot, const FVector& Up)
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(FootfallGround), true, W.Who.Get());
			Query.bReturnFaceIndex = true;
			FHitResult Hit;
			if (World.LineTraceSingleByChannel(Hit, Foot+Up*45., Foot-Up*40., ECC_Visibility, Query))
			{
				if (W.On.Get() != Hit.GetComponent()) { W.On = Hit.GetComponent(); W.Foot[0].Forget(); W.Foot[1].Forget(); }
				W.Ground = Kind(S, Hit);
			}
			W.Look = 1.;
		}

		void Choose(FState& S, UWorld& World, const APawn* Player, const FVector& Ear)
		{
			TArray<TPair<double, AActor*>, TInlineAllocator<64>> Near;
			for (TActorIterator<ASpaceNpc> It(&World); It; ++It)
			{
				const double Far = FVector::DistSquared(It->GetActorLocation(), Ear);
				if (Far < FMath::Square(Hears) && !It->IsHidden()) { Near.Emplace(Far, *It); }
			}
			Near.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
			if (Near.Num() > Most) { Near.SetNum(Most); }
			if (Player && Player->IsA<ASpaceCharacter>()) { Near.Emplace(0., const_cast<APawn*>(Player)); }
			S.Walkers.RemoveAll([&Near](const FWalker& W) { return !W.Who.IsValid() || !W.Mesh.IsValid() || !Near.ContainsByPredicate([&W](const auto& N) { return N.Value == W.Who.Get(); }); });
			for (const auto& [Far, Actor] : Near)
			{
				if (S.Walkers.ContainsByPredicate([Actor](const FWalker& W) { return W.Who.Get() == Actor; })) { continue; }
				TInlineComponentArray<USkeletalMeshComponent*> Meshes(Actor);
				for (USkeletalMeshComponent* Mesh : Meshes)
				{
					if (Mesh->GetBoneIndex(TEXT("foot_l")) == INDEX_NONE || Mesh->GetBoneIndex(TEXT("pelvis")) == INDEX_NONE) { continue; }
					FWalker& W = S.Walkers.AddDefaulted_GetRef(); W.Who = Actor; W.Mesh = Mesh; W.Last = static_cast<uint8>(Actor->GetUniqueID()%Variants);
					break;
				}
			}
		}

		void Play(FState& S, UWorld& World, FWalker& W, const APawn* Player, const FVector& Ear, const FVector& Right, const FVector& Foot, const double How, const int32 Side)
		{
			const bool bOwn = W.Who.Get() == Player;
			const FVector To = Foot-Ear;
			const double Far = To.Size();
			bool bCovered = false;
			if (!bOwn)
			{
				FCollisionQueryParams Query(SCENE_QUERY_STAT(FootfallSight), false, Player);
				Query.AddIgnoredActor(W.Who.Get());
				bCovered = World.LineTraceTestByChannel(Ear, Foot+(Ear-Foot).GetSafeNormal()*60., ECC_Visibility, Query);
			}
			// (Half as loud at twice the distance, and nothing any more where people stop being listened to.)
			const double Fade = bOwn ? .55 : FMath::Min(1., 170./FMath::Max(Far, 1.))*FMath::Clamp((Hears-Far)/500., 0., 1.);
			const double Loud = .85*Fade*FMath::Pow(How, .8)*(bCovered ? .4 : 1.)*S.Dice.FRandRange(.8, 1.12);
			const double Pan = bOwn ? (Side ? .09 : -.09) : .8*FMath::Clamp(To.Dot(Right)/FMath::Max(Far, 60.), -1., 1.);
			W.Last = static_cast<uint8>((W.Last+1+S.Dice.RandHelper(Variants-1))%Variants); // (never the same one twice running)
			FHit Hit;
			Hit.Ground = W.Ground; Hit.Variant = W.Last;
			Hit.Left = static_cast<float>(Loud*FMath::Sqrt(.5*(1.-Pan))); Hit.Right = static_cast<float>(Loud*FMath::Sqrt(.5*(1.+Pan)));
			// (Each has their own shoes; running feet sound a little lighter.)
			Hit.Pitch = static_cast<float>((.92+.16*((W.Who->GetUniqueID()*2654435761u >> 24)/255.))*S.Dice.FRandRange(.96, 1.04)*(How > 1.5 ? 1.05 : 1.));
			Hit.Dull = static_cast<float>(FMath::Clamp(.45*Far/Hears+(bCovered ? .4 : 0.), 0., .85));
			static const bool bTape = FParse::Param(FCommandLine::Get(), TEXT("StepTape"));
			++S.Heard[static_cast<int32>(W.Ground)];
			if (bTape) { UE_LOG(LogTemp, Display, TEXT("[step] %.3f,%u,%d,%d,%d,%.2f,%.0f,%d,%.4f,%.4f,%.3f,%.3f"), S.Time, W.Who->GetUniqueID(), bOwn, static_cast<int32>(W.Ground), Hit.Variant, How, Far, bCovered, Hit.Left, Hit.Right, Hit.Pitch, Hit.Dull); }
			if (!S.Bus) { return; }
			S.Bus->Mixer.Push(Hit);
			// The ball of the foot after the heel, softer: at a walk one hears both. (Running and shuffling feet come down in one.)
			if (How > .45 && How < 1.5)
			{
				Hit.Variant = static_cast<uint8>((W.Last+2)%Variants); Hit.After = static_cast<float>(S.Dice.FRandRange(.085, .11)/FMath::Clamp(How, .7, 1.4));
				Hit.Left *= .38f; Hit.Right *= .38f; Hit.Pitch *= 1.09f;
				S.Bus->Mixer.Push(Hit);
			}
		}

		void Listen(FState& S, UWorld& World, const double Dt)
		{
			if (!Audible(&World)) { return; }
			S.Retry -= Dt;
			static const IConsoleVariable* Gain = IConsoleManager::Get().FindConsoleVariable(TEXT("space.FlightVolume"));
			const float Level = Gain ? FMath::Clamp(Gain->GetFloat(), 0.f, 1.5f) : .88f;
			if (S.Speaker.IsValid() && S.Speaker->IsPlaying()) { S.Speaker->SetVolumeMultiplier(Level); return; }
			if (S.Retry > 0. || S.Walkers.IsEmpty() || Level <= 0.f) { return; }
			S.Retry = 2.;
			S.Bus = MakeShared<FBus, ESPMode::ThreadSafe>();
			auto* Wave = NewObject<USoundWaveProcedural>(GetTransientPackage());
			Wave->SetSampleRate(Rate); Wave->NumChannels = 2; Wave->Duration = INDEFINITELY_LOOPING_DURATION; Wave->bLooping = false;
			Wave->SoundGroup = SOUNDGROUP_Effects; Wave->Priority = .5f;
			Wave->OnSoundWaveProceduralUnderflow.BindLambda([Buffer = S.Bus](USoundWaveProcedural* Sink, int32 Need) { if (Sink) { Buffer->Fill(*Sink, Need); } });
			S.Speaker = UGameplayStatics::SpawnSound2D(&World, Wave, Level);
		}

		void Tick(UWorld* World, ELevelTick, const float Seconds)
		{
			static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("NoFootsteps"));
			static const bool bTape = FParse::Param(FCommandLine::Get(), TEXT("StepTape"));
			if (bOff || !World || !World->IsGameWorld() || World->IsPaused() || Seconds <= 0.f || (!bTape && !Audible(World))) { return; }
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceFootfall);
			FState& S = State();
			if (S.World.Get() != World) { if (S.Speaker.IsValid()) { S.Speaker->Stop(); } S = FState(); S.World = World; }
			const APlayerController* Controller = World->GetFirstPlayerController();
			if (!Controller || !Controller->PlayerCameraManager) { return; }
			const APawn* Player = Controller->GetPawn();
			const FVector Ear = Controller->PlayerCameraManager->GetCameraLocation();
			const FVector Right = Controller->PlayerCameraManager->GetCameraRotation().Quaternion().GetRightVector();
			const double Began = FPlatformTime::Seconds();
			S.Time += Seconds;
			if ((S.Pick -= Seconds) <= 0.) { S.Pick = .25; Choose(S, *World, Player, Ear); }
			for (FWalker& W : S.Walkers)
			{
				const USkeletalMeshComponent* Mesh = W.Mesh.Get();
				if (!Mesh || !W.Who.IsValid()) { continue; }
				static const FName Bones[] = {TEXT("foot_l"), TEXT("foot_r")};
				const FTransform& Frame = Mesh->GetComponentTransform();
				const FVector Up = Frame.GetUnitAxis(EAxis::Z);
				const FVector At[] = {Mesh->GetSocketLocation(Bones[0]), Mesh->GetSocketLocation(Bones[1])};
				if ((W.Look -= Seconds) <= 0.) { Below(S, *World, W, At[0]-Up*9., Up); }
				// (Whoever is posed only ten times a second is looked at only when the pose is a new one.)
				const FVector Here[] = {Frame.InverseTransformPosition(At[0]), Frame.InverseTransformPosition(At[1])};
				W.Held += Seconds;
				if (Here[0].Equals(W.Was[0], 1.e-4) && Here[1].Equals(W.Was[1], 1.e-4) && W.Held < .2) { continue; }
				W.Was[0] = Here[0]; W.Was[1] = Here[1];
				const UPrimitiveComponent* On = W.On.Get();
				for (int32 Side = 0; Side < 2; ++Side)
				{
					const FVector P = On ? On->GetComponentTransform().InverseTransformPositionNoScale(At[Side]) : At[Side];
					const double How = W.Foot[Side].Step(W.Held, P.X, P.Y, P.Z, Here[Side].Z*Frame.GetScale3D().Z);
					if (How <= 0.) { continue; }
					Below(S, *World, W, At[Side]-Up*9., Up);
					Play(S, *World, W, Player, Ear, Right, At[Side], How, Side);
				}
				W.Held = 0.;
			}
			Listen(S, *World, Seconds);
			const double Took = FPlatformTime::Seconds()-Began;
			S.Spent += Took; S.Longest = FMath::Max(S.Longest, Took); ++S.Frames;
		}

		void Finish(UWorld* World, bool, bool)
		{
			FState& S = State();
			if (S.World.Get() != World) { return; }
			if (S.Frames)
			{
				UE_LOG(LogTemp, Display, TEXT("[steps] in %.0f s on stone %d, metal %d, wood %d, earth %d, loose %d; %.4f ms a frame, at most %.3f"), S.Time, S.Heard[0], S.Heard[1], S.Heard[2], S.Heard[3], S.Heard[4], 1000.*S.Spent/S.Frames, 1000.*S.Longest);
			}
			if (S.Speaker.IsValid()) { S.Speaker->Stop(); }
			S = FState();
		}

		FDelayedAutoRegisterHelper Register(EDelayedRegisterRunPhase::EndOfEngineInit, []
		{
			FWorldDelegates::OnWorldPostActorTick.AddStatic(&Tick);
			FWorldDelegates::OnWorldCleanup.AddStatic(&Finish);
		});
	}
}
