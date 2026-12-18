#include "SpaceFlightPrint.h"

#include "Async/Async.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Modules/ModuleManager.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"
#include "SceneView.h"
#include "SceneViewExtension.h"
#include "UnrealClient.h"

namespace
{
	using FResultRef = TSharedRef<FSpaceFlightPrint::FResult, ESPMode::ThreadSafe>;

	void Develop(FResultRef Result, TArray<FColor> Pixels, FIntPoint Size, EPixelFormat Format)
	{
		for (FColor& P : Pixels)
		{
			if (Format == PF_A2B10G10R10)
			{
				uint32 Value;
				FMemory::Memcpy(&Value,&P,sizeof(Value));
				P = FColor::MakeRequantizeFrom1010102(Value&1023u,(Value>>10)&1023u,(Value>>20)&1023u,3);
			}
			else if (Format == PF_R8G8B8A8) { Swap(P.R,P.B); }
			P.A = 255;
		}
		const double Scale = FMath::Min(1., FMath::Min(1024. / Size.X, 640. / Size.Y));
		Result->Size = FIntPoint(FMath::RoundToInt(Size.X*Scale), FMath::RoundToInt(Size.Y*Scale));
		FImage Print;
		FImageCore::ResizeImageAllocDest(FImageView(Pixels.GetData(),Size.X,Size.Y),Print,
			Result->Size.X,Result->Size.Y,ERawImageFormat::BGRA8,EGammaSpace::sRGB);
		if (!FImageUtils::CompressImage(Result->Jpeg,TEXT("jpg"),Print,92) || Result->Jpeg.Num()>512*1024)
		{
			Result->Jpeg.Reset();
		}
		Result->Complete.Store(true);
	}

	// A short-lived view extension. All state except Result remains on the render
	// thread after construction. No readback wait, flush or extra scene render.
	class FFlightLens final : public FWorldSceneViewExtension
	{
	public:
		FFlightLens(const FAutoRegister& Register, UWorld* Scope, FRenderTarget* Target, FResultRef Destination)
			: FWorldSceneViewExtension(Register,Scope), Window(Target), Output(Destination) {}

		virtual void PostRenderViewFamily_RenderThread(FRDGBuilder& Graph,FSceneViewFamily& Family) override
		{
			if (bFinished || Window!=Family.RenderTarget || Family.Views.Num()!=1 || Family.Views[0]->bIsSceneCapture)
			{
				return;
			}
			if (!Copy)
			{
				FRHITexture* Target = Family.RenderTarget->GetRenderTargetTexture();
				const FRDGTextureRef Scene = Target ? Graph.FindExternalTexture(Target) : nullptr;
				Format = Scene ? Scene->Desc.Format : PF_Unknown;
				if (Format!=PF_B8G8R8A8 && Format!=PF_R8G8B8A8 && Format!=PF_A2B10G10R10)
				{
					UE_LOG(LogTemp,Warning,TEXT("[flight-print] Unsupported view format %d"),int32(Format));
					Fail();
					return;
				}
				const FIntRect Frame = Family.Views[0]->UnscaledViewRect;
				Size = Frame.Size();
				if (Frame.Min.X<0 || Frame.Min.Y<0 || Frame.Max.X>Scene->Desc.Extent.X || Frame.Max.Y>Scene->Desc.Extent.Y ||
					Size.X<256 || Size.Y<144 || int64(Size.X)*Size.Y > 16777216) { Fail(); return; }
				Copy = MakeUnique<FRHIGPUTextureReadback>(TEXT("FlightPrint"));
				AddEnqueueCopyPass(Graph, Copy.Get(), Scene, FResolveRect(Frame.Min.X,Frame.Min.Y,Frame.Max.X,Frame.Max.Y));
				return;
			}
			if (!Copy->IsReady()) { return; }
			int32 Stride = 0, Rows = 0;
			const FColor* Mapped = static_cast<FColor*>(Copy->Lock(Stride, &Rows));
			if (!Mapped) { Fail(); return; }
			if (Stride<Size.X || Rows<Size.Y) { Copy->Unlock(); Fail(); return; }
			TArray<FColor> Buffer;
			Buffer.SetNumUninitialized(Size.X*Size.Y);
			for (int Y=0; Y<Size.Y; ++Y)
			{
				FMemory::Memcpy(Buffer.GetData()+Y*Size.X, Mapped+Y*Stride, Size.X*sizeof(FColor));
			}
			Copy->Unlock();
			Copy.Reset();
			bFinished = true;
			Async(EAsyncExecution::ThreadPool,[Out=Output, Image=MoveTemp(Buffer), Extent=Size, Type=Format]() mutable
			{
				Develop(Out,MoveTemp(Image),Extent,Type);
			});
		}

	private:
		void Fail() { bFinished = true; Output->Complete.Store(true); }
		FRenderTarget* const Window;
		FResultRef Output;
		TUniquePtr<FRHIGPUTextureReadback> Copy;
		FIntPoint Size = FIntPoint::ZeroValue;
		EPixelFormat Format = PF_Unknown;
		bool bFinished = false;
	};
}

bool FSpaceFlightPrint::Start(UWorld& World)
{
	auto* Client = World.GetGameViewport();
	if (Camera || !Client || !Client->Viewport || !FModuleManager::Get().LoadModule(TEXT("ImageWrapper"))) { return false; }
	Result = MakeShared<FResult, ESPMode::ThreadSafe>();
	Camera = FSceneViewExtensions::NewExtension<FFlightLens>(&World, Client->Viewport, Result.ToSharedRef());
	return Camera.IsValid();
}
