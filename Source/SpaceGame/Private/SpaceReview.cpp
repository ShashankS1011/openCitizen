#include "SpaceReview.h"
#include "SpaceReviewMix.h"

#include "Async/Async.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Rendering/SlateRenderer.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "RHIGPUReadback.h"
#include "Slate/SlateViewportProvider.h"

// Read the game viewport after Slate. Only the QA process, and only the
// requested game window, ever enters this path. Keep render readback and
// image compression out of the simulation. A saturated ring drops a sample
// rather than slowing the motion under test. File times retain the cadence.
namespace SpaceReview
{
	struct FOptions
	{
		TSet<int32> Views;
		bool bMix = FParse::Param(FCommandLine::Get(),TEXT("RecordMix"));
		double At = 0.;
		double Length = 6.;
		double FPS = 24.;

		FOptions()
		{
			FString List;
			if (!FParse::Value(FCommandLine::Get(),TEXT("AutoQAClips="),List,false) &&
				!FParse::Value(FCommandLine::Get(),TEXT("RaiderClips="),List,false)) { return; }
			TArray<FString> Items;
			List.ParseIntoArray(Items,TEXT(","),true);
			for (auto& Item : Items)
			{
				const int32 Id = FCString::Atoi(*Item);
				if (Id > 0) { Views.Add(Id); }
			}
			FParse::Value(FCommandLine::Get(),TEXT("ClipAt="),At);
			FParse::Value(FCommandLine::Get(),TEXT("ClipSeconds="),Length);
			FParse::Value(FCommandLine::Get(),TEXT("ClipFPS="),FPS);
			Length = FMath::Clamp(Length,.25,90.);
			FPS = FMath::Clamp(FPS,1.,48.);
		}
	};

	struct FPage
	{
		TUniquePtr<FRHIGPUTextureReadback> Pixels;
		FIntPoint Size = FIntPoint::ZeroValue;
		EPixelFormat Format = PF_Unknown;
		FString File;
		FString Still;
		bool InUse() const { return !File.IsEmpty() || !Still.IsEmpty(); }
	};

	struct FCamera
	{
		const SWindow* Window = nullptr;
		FDelegateHandle Hook;
		int32 ActiveView = -1;
		double Next = 0.;
		int32 Serial = 0;
		FString Folder;
		FString Root;
		FMixCapture Audio;

		// Fields below belong to the render thread until the final flush.
		// Vulkan can have more than five presented frames in flight during
		// a seat change. Buffers allocate lazily, only during capture.
		FPage Pages[8];
		FString Pending;
		FString PendingStill;
		int32 Photos = 0;
		TArray<TFuture<bool>> Writers;
		int32 Saved = 0;
		int32 Missed = 0;
		bool bWarned = false;

		void Drain(bool bFinish)
		{
			for (int32 I = Writers.Num()-1; I >= 0; --I)
			{
				// Even on shutdown, the final wait belongs after the render fence.
				if (Writers[I].IsReady())
				{
					if (Writers[I].Get()) { ++Saved; } else { ++Missed; UE_LOG(LogTemp,Warning,TEXT("[clip] image write failed")); }
					Writers.RemoveAtSwap(I,1,EAllowShrinking::No);
				}
			}
			for (FPage& Page : Pages)
			{
				if (!Page.InUse() || !Page.Pixels->IsReady()) { continue; }
				int32 Pitch = 0, Rows = 0;
				const auto* Src = static_cast<const FColor*>(Page.Pixels->Lock(Pitch,&Rows));
				const FIntPoint Size = Page.Size;
				if (Src && Pitch >= Size.X && Rows >= Size.Y && (Writers.Num() < 12 || !Page.Still.IsEmpty() || bFinish))
				{
					TArray<FColor> Buffer;
					Buffer.SetNumUninitialized(Size.X*Size.Y);
					for (int32 Y=0; Y<Size.Y; ++Y)
					{
						FMemory::Memcpy(Buffer.GetData()+Y*Size.X,Src+Y*Pitch,Size.X*sizeof(FColor));
					}
					const EPixelFormat Format = Page.Format;
					Writers.Add(Async(EAsyncExecution::ThreadPool,
						[Data=MoveTemp(Buffer),Name=Page.File,Photo=Page.Still,Size,Format]() mutable
					{
						if (Format == PF_A2B10G10R10)
						{
							// Linux Vulkan presents A2B10G10R10_PACK32 with R in bits 0..9.
							// Keep all four bytes in the GPU readback path. Only the
							// offline JPEG writer reduces display precision to eight bits.
							for (FColor& Pixel : Data)
							{
								uint32 Word;
								FMemory::Memcpy(&Word,&Pixel,sizeof(Word));
								Pixel = FColor::MakeRequantizeFrom1010102(Word&1023u,(Word>>10)&1023u,(Word>>20)&1023u,3);
							}
						}
						else if (Format == PF_R8G8B8A8) { for (FColor& Pixel : Data) { Swap(Pixel.R,Pixel.B); } }
						const FImageView Frame(Data.GetData(),Size.X,Size.Y);
						const bool bClip = Name.IsEmpty() || FImageUtils::SaveImageByExtension(*Name,Frame,90);
						const bool bPhoto = Photo.IsEmpty() || FImageUtils::SaveImageByExtension(*Photo,Frame);
						return bClip && bPhoto;
					}));
				}
				else
				{
					++Missed;
					UE_LOG(LogTemp,Warning,TEXT("[clip] missed readback %s %dx%d pitch=%d rows=%d writers=%d"),
						*Page.File,Size.X,Size.Y,Pitch,Rows,Writers.Num());
				}
				if (Src) { Page.Pixels->Unlock(); }
				Page.File.Reset();
				Page.Still.Reset();
			}
		}

		void Receive(SWindow& Source, ISlateViewportProvider& Viewport)
		{
			if (&Source != Window) { return; }
			Drain(false);
			if (Pending.IsEmpty() && PendingStill.IsEmpty()) { return; }
			FRHITexture* Back = Viewport.GetBackBufferResource();
			if (!Back || Back->IsMultisampled() ||
				(Back->GetFormat() != PF_B8G8R8A8 && Back->GetFormat() != PF_R8G8B8A8 && Back->GetFormat() != PF_A2B10G10R10))
			{
				if (!bWarned)
				{
					UE_LOG(LogTemp,Warning,TEXT("[clip] unsupported game backbuffer format %d"),Back ? int32(Back->GetFormat()) : -1);
					bWarned = true;
				}
				Pending.Reset();
				PendingStill.Reset();
				++Missed;
				return;
			}
			for (FPage& Page : Pages)
			{
				if (Page.InUse()) { continue; }
				if (!Page.Pixels || Page.Size != Back->GetDesc().Extent || Page.Format != Back->GetFormat())
				{
					Page.Pixels = MakeUnique<FRHIGPUTextureReadback>(TEXT("ReviewFrame"));
					Page.Size = Back->GetDesc().Extent;
					Page.Format = Back->GetFormat();
				}
				Page.File = MoveTemp(Pending);
				if (!PendingStill.IsEmpty()) { ++Photos; }
				Page.Still = MoveTemp(PendingStill);
				auto& Cmd = FRHICommandListImmediate::Get();
				Cmd.Transition(FRHITransitionInfo(Back,ERHIAccess::Unknown,ERHIAccess::CopySrc));
				Page.Pixels->EnqueueCopy(Cmd,Back);
				Cmd.Transition(FRHITransitionInfo(Back,ERHIAccess::CopySrc,ERHIAccess::Present));
				return;
			}
			UE_LOG(LogTemp,Warning,TEXT("[clip] no free readback for %s"),*Pending);
			Pending.Reset();
			if (!PendingStill.IsEmpty())
			{
				UE_LOG(LogTemp,Error,TEXT("[clip] no free still readback for %s"),*PendingStill);
				PendingStill.Reset();
			}
			++Missed;
		}
	};

	static TUniquePtr<FCamera> Camera;

	static bool AsyncStills()
	{
		static const bool bAsync = FParse::Param(FCommandLine::Get(), TEXT("AsyncReviewShots"));
		return bAsync;
	}

	void CollectStill()
	{
		if (!AsyncStills() || !Camera || !FScreenshotRequest::IsScreenshotRequested()) { return; }
		const FString Photo = FPaths::ConvertRelativePathToFull(FScreenshotRequest::GetFilename());
		// Leave unrelated captures and the interactive viewport alone.
		if (!Photo.EndsWith(TEXT(".png")) || FPaths::GetPath(Photo) != Camera->Root) { return; }
		FScreenshotRequest::Reset();
		ENQUEUE_RENDER_COMMAND(SpaceReviewPhoto)([Cam=Camera.Get(), Photo](FRHICommandListImmediate&)
		{
			if (!Cam->PendingStill.IsEmpty())
			{
				UE_LOG(LogTemp,Error,TEXT("[clip] overlapping stills, missing %s"),*Cam->PendingStill);
				++Cam->Missed;
			}
			Cam->PendingStill = Photo;
		});
	}

	void Tick(int32 View, double Seconds, const FString& ShotDir, int32* OutFrame)
	{
		if (OutFrame) { *OutFrame=INDEX_NONE; }
		static const FOptions Options;
		const bool bClip = Options.Views.Contains(View) && Seconds >= Options.At && Seconds <= Options.At+Options.Length;
		if (Camera && Camera->Audio.Listener && (!bClip || Camera->ActiveView != View))
		{
			Camera->Audio.End(Camera->Folder);
		}
		if (!bClip && !AsyncStills()) { return; }
		if (!Camera)
		{
			if (!FSlateApplication::IsInitialized() || !GEngine || !GEngine->GameViewport) { return; }
			auto Window = GEngine->GameViewport->GetWindow();
			if (!Window.IsValid()) { return; }
			// Load the codec module on the game thread before dispatching JPEG jobs.
			FModuleManager::Get().LoadModule(TEXT("ImageWrapper"));
			Camera = MakeUnique<FCamera>();
			Camera->Window = Window.Get();
			Camera->Root = FPaths::ConvertRelativePathToFull(ShotDir);
			FPaths::NormalizeDirectoryName(Camera->Root);
			Camera->Hook = FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().AddRaw(Camera.Get(),&FCamera::Receive);
		}
		if (!bClip) { return; }
		if (Camera->ActiveView != View)
		{
			Camera->ActiveView = View;
			Camera->Next = Seconds;
			Camera->Serial = 0;
			Camera->Folder = ShotDir / TEXT("sequence") / FString::FromInt(View);
			IFileManager::Get().MakeDirectory(*Camera->Folder,true);
			if (Options.bMix) { Camera->Audio.Start(GEngine->GetMainAudioDevice(), Options.Length); }
			UE_LOG(LogTemp,Display,TEXT("[clip] view=%d %.1fHz %s"),View,Options.FPS,*Camera->Folder);
		}
		if (Seconds+1.e-4 < Camera->Next) { return; }
		Camera->Next = FMath::Max(Camera->Next+1./Options.FPS,Seconds+.25/Options.FPS);
		// The game's delta can be clamped on a hitch. Timestamp sound
		// takes on the same monotonic clock as the first output buffer.
		const double Stamp = Camera->Audio.Listener
			? FPlatformTime::Seconds()-Camera->Audio.Listener->Epoch : Seconds-Options.At;
		if (OutFrame) { *OutFrame=Camera->Serial; }
		const FString Frame = Camera->Folder / FString::Printf(TEXT("%05d_%09d.jpg"),
			Camera->Serial++,FMath::RoundToInt(Stamp*1000000.));
		ENQUEUE_RENDER_COMMAND(SpaceReviewSample)([Cam=Camera.Get(),Frame](FRHICommandListImmediate&)
		{
			if (!Cam->Pending.IsEmpty())
			{
				++Cam->Missed;
				UE_LOG(LogTemp,Warning,TEXT("[clip] no present for %s"),*Cam->Pending);
			}
			Cam->Pending = Frame;
		});
	}

	void Finish()
	{
		if (!Camera) { return; }
		Camera->Audio.End(Camera->Folder);
		if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().Remove(Camera->Hook);
		}
		ENQUEUE_RENDER_COMMAND(SpaceReviewDrain)([Cam=Camera.Get()](FRHICommandListImmediate& Cmd)
		{
			Cmd.SubmitAndBlockUntilGPUIdle();
			Cam->Drain(true);
			for (FPage& Page : Cam->Pages) { Page.Pixels.Reset(); }
		});
		FlushRenderingCommands();
		for (auto& Writer : Camera->Writers)
		{
			if (Writer.Get()) { ++Camera->Saved; } else { ++Camera->Missed; }
		}
		UE_LOG(LogTemp,Display,TEXT("[clip] saved=%d missed=%d stills=%d"),Camera->Saved,Camera->Missed,Camera->Photos);
		Camera->Audio.Wait();
		Camera.Reset();
	}
}
