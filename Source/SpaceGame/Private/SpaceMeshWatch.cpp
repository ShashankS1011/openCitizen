#include "SpaceMeshWatch.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Containers/Ticker.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "Rendering/NaniteResources.h"
#include "Rendering/NaniteStreamingManager.h"
#include "RenderingThread.h"
#include "StaticMeshResources.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"

#include <atomic>

// The streaming manager shows its size and its quality, but not which pages of a mesh are there. The names of private
// members may be used as arguments of an explicit instantiation; they are read only, on the render thread between two updates.
namespace SpaceMeshWatchPrivate
{
	// Every function names its result, because MSVC takes no friend whose result is deduced elsewhere.
	using FStream = Nanite::FStreamingManager;
	struct FRootPages { const Nanite::FResources* Resources = nullptr; uint32 Roots = 0, Total = 0, First = 0; };

	void RootPages(const FStream& Stream, TArray<FRootPages>& Out);
	bool IsAsked(const FStream& Stream, int32 Page);
	bool IsHere(const FStream& Stream, int32 Page);
	uint32 CountAsked(const FStream& Stream);
	uint32 CountHere(const FStream& Stream);
	uint32 PendingPages(const FStream& Stream);
	uint32 MostPendingPages(const FStream& Stream);
	uint32 WantedPages(const FStream& Stream);
	float PoolShare(const FStream& Stream);

	template <auto Roots, auto Asked, auto Here, auto Pending, auto MostPending, auto Wanted, auto Share> struct TReach
	{
		friend void RootPages(const FStream& Stream, TArray<FRootPages>& Out)
		{
			for (const auto& Root : Stream.*Roots)
			{
				FRootPages& One = Out.AddDefaulted_GetRef();
				One.Resources = Root.Resources; One.Roots = Root.NumRootPages; One.Total = Root.NumTotalPages; One.First = Root.VirtualPageRangeStart;
			}
		}
		friend bool IsAsked(const FStream& Stream, int32 Page) { return (Stream.*Asked).IsValidIndex(Page) && (Stream.*Asked)[Page].RegisteredPageIndex != INDEX_NONE; }
		friend bool IsHere(const FStream& Stream, int32 Page) { return (Stream.*Here).IsValidIndex(Page) && (Stream.*Here)[Page].ResidentPageIndex != MAX_uint16; }
		friend uint32 CountAsked(const FStream& Stream)
		{
			uint32 Count = 0;
			for (const auto& Page : Stream.*Asked) { Count += Page.RegisteredPageIndex != INDEX_NONE; }
			return Count;
		}
		friend uint32 CountHere(const FStream& Stream)
		{
			uint32 Count = 0;
			for (const auto& Page : Stream.*Here) { Count += Page.ResidentPageIndex != MAX_uint16; }
			return Count;
		}
		friend uint32 PendingPages(const FStream& Stream) { return Stream.*Pending; }
		friend uint32 MostPendingPages(const FStream& Stream) { return Stream.*MostPending; }
		friend uint32 WantedPages(const FStream& Stream) { return Stream.*Wanted; }
		friend float PoolShare(const FStream& Stream) { return Stream.*Share; }
	};
	template struct TReach<&Nanite::FStreamingManager::RootPageInfos, &Nanite::FStreamingManager::RegisteredVirtualPages,
		&Nanite::FStreamingManager::ResidentVirtualPages, &Nanite::FStreamingManager::NumPendingPages, &Nanite::FStreamingManager::MaxPendingPages,
		&Nanite::FStreamingManager::StatVisibleSetSize, &Nanite::FStreamingManager::StatStreamingPoolPercentage>;

	struct FNear
	{
		const Nanite::FResources* Mesh = nullptr;
		FString Name;
		double AwayM = 0.;
		double Pixels = 0.;       // radius in a picture 1920 wide
		int32 Pages = 0, Here = 0, Asked = 0;
	};

	struct FPool
	{
		uint32 Pages = 0, Wanted = 0, Pending = 0, MostPending = 0, Here = 0, Asked = 0;
		float Share = 0.f, Quality = 1.f;
	};

	// In sight: from the eye nothing with collision stands before one of nine points of the part.
	static bool InSight(const UWorld& World, const FVector& Eye, const FBox& Box, const UStaticMeshComponent& Part)
	{
		if (Box.IsInsideOrOn(Eye)) { return true; }
		const FVector Mid = Box.GetCenter(), Half = Box.GetExtent() * .6;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(MeshWatch), true);
		for (int32 I = 0; I < 9; ++I)
		{
			const FVector To = I == 8 ? Mid : Mid + Half * FVector(I & 1 ? 1. : -1., I & 2 ? 1. : -1., I & 4 ? 1. : -1.);
			FHitResult Hit;
			if (!World.LineTraceSingleByChannel(Hit, Eye, To, ECC_Visibility, Query) || Hit.GetComponent() == &Part
				|| Box.ExpandBy(25.).IsInsideOrOn(Hit.ImpactPoint)) { return true; }
		}
		return false;
	}
}

bool SpaceMeshWatch::Look(UWorld& World, const FVector& Eye, const FVector& Ahead, float FovDegrees, int32 Stage)
{
	using namespace SpaceMeshWatchPrivate;
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorMeshWatch"))) { return true; }
	constexpr double FarCm = 6000.;
	const double Scale = 960. / FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(double(FovDegrees), 5., 150.)) * .5);
	const double Edge = FMath::Cos(FMath::DegreesToRadians(FMath::Min(double(FovDegrees) * .5, 80.)));
	TMap<const Nanite::FResources*, FNear> Near;
	for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
	{
		UStaticMeshComponent* Part = *It;
		if (Part->GetWorld() != &World || !Part->IsRegistered() || !Part->IsVisible() || Part->bHiddenInGame
			|| (Part->GetOwner() && Part->GetOwner()->IsHidden()) || Part->Bounds.ComputeSquaredDistanceFromBoxToPoint(Eye) > FarCm * FarCm) { continue; }
		const UStaticMesh* Mesh = Part->GetStaticMesh();
		if (!Mesh || !Mesh->HasValidNaniteData()) { continue; }
		const Nanite::FResources* Data = Mesh->GetRenderData()->NaniteResourcesPtr.Get();
		if (!Data || Data->PageStreamingStates.Num() <= int32(Data->NumRootPages)) { continue; }   // so small that everything is always there
		const FBox Own = Mesh->GetBoundingBox();
		const UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Part);
		FNear Best;
		for (int32 I = 0, N = Many ? Many->GetInstanceCount() : 1; I < N; ++I)
		{
			FTransform At = Part->GetComponentTransform();
			if (Many && !Many->GetInstanceTransform(I, At, true)) { continue; }
			const FBox Box = Own.TransformBy(At);
			const double Away = FMath::Sqrt(Box.ComputeSquaredDistanceToPoint(Eye));
			if (Away > FarCm) { continue; }
			const FVector Way = Box.GetCenter() - Eye;
			const double Radius = Box.GetExtent().Size(), Pixels = Scale * Radius / FMath::Max(Way.Size(), Radius);
			if (Pixels < 90. || Pixels <= Best.Pixels || (!Box.IsInsideOrOn(Eye) && Way.GetSafeNormal().Dot(Ahead) < Edge)) { continue; }
			if (!InSight(World, Eye, Box, *Part)) { continue; }
			Best.Mesh = Data; Best.Name = Mesh->GetName(); Best.AwayM = Away * .01; Best.Pixels = Pixels;
		}
		if (Best.Mesh)
		{
			FNear& Kept = Near.FindOrAdd(Data);
			if (Best.Pixels > Kept.Pixels) { Kept = Best; }
		}
	}

	TArray<FNear> Parts;
	Near.GenerateValueArray(Parts);
	FPool Pool;
	ENQUEUE_RENDER_COMMAND(MeshWatchLook)([&Parts, &Pool](FRHICommandListImmediate&)
	{
		const Nanite::FStreamingManager& Stream = Nanite::GStreamingManager;
		TArray<FRootPages> Roots;
		RootPages(Stream, Roots);
		Pool.Pages = Stream.GetMaxStreamingPages();
		Pool.Quality = Stream.GetQualityScaleFactor();
		Pool.Wanted = WantedPages(Stream);
		Pool.Share = PoolShare(Stream);
		Pool.Pending = PendingPages(Stream);
		Pool.MostPending = MostPendingPages(Stream);
		TMap<const Nanite::FResources*, int32> Which;
		for (int32 I = 0; I < Parts.Num(); ++I) { Which.Add(Parts[I].Mesh, I); }
		Pool.Asked = CountAsked(Stream);
		Pool.Here = CountHere(Stream);
		for (const FRootPages& Root : Roots)
		{
			const int32* At = Root.Resources ? Which.Find(Root.Resources) : nullptr;
			if (!At || Parts[*At].Pages > 0) { continue; }
			FNear& Part = Parts[*At];
			for (uint32 P = Root.Roots; P < Root.Total; ++P)
			{
				const int32 V = int32(Root.First + P);
				++Part.Pages;
				Part.Asked += IsAsked(Stream, V);
				Part.Here += IsHere(Stream, V);
			}
		}
	});
	FlushRenderingCommands();

	int32 Coarse = 0, Counted = 0;
	FString Which;
	Parts.Sort([](const FNear& A, const FNear& B) { return A.Pixels > B.Pixels; });
	for (const FNear& Part : Parts)
	{
		if (Part.Pages < 1) { continue; }
		++Counted;
		// (never asked for although the queue has room: the picture does not need it finer)
		if (Part.Here > 0 || (Part.Asked == 0 && Pool.Pending * 2 < Pool.MostPending)) { continue; }
		if (++Coarse <= 8) { Which += FString::Printf(TEXT(" %s(%.0fm %.0fpx 0/%d asked %d)"), *Part.Name, Part.AwayM, Part.Pixels, Part.Pages, Part.Asked); }
	}
	// One or two parts may stand behind something without collision (glass, a sign) and are rightly not loaded; a fifth of all near parts is a fault.
	// So is a queue that stands full while the pages of this picture are not there yet.
	const bool bStuck = Pool.Pending * 2 >= Pool.MostPending && Pool.Here * 5 < Pool.Wanted * 4;
	const bool bGood = !bStuck && (Coarse < 3 || Coarse * 5 < Counted);
	const FString Line = FString::Printf(TEXT("[mesh-watch] MESHES #%d pool=%.0f%% of %u pages wanted=%u resident=%u asked=%u pending=%u/%u quality=%.2f near=%d coarse=%d%s"),
		Stage, Pool.Share, Pool.Pages, Pool.Wanted, Pool.Here, Pool.Asked, Pool.Pending, Pool.MostPending, Pool.Quality, Counted, Coarse, *Which);
	if (bGood) { UE_LOG(LogTemp, Display, TEXT("%s"), *Line); }
	else if (Stage < 0) { UE_LOG(LogTemp, Display, TEXT("%s: SHARDS on the way"), *Line); }
	else { UE_LOG(LogTemp, Error, TEXT("%s: the near parts stand in their coarsest shape, this picture does not count"), *Line); }
	return bGood;
}

void SpaceMeshWatch::HealOnce(UWorld& World)
{
	static bool bDone = !FParse::Param(FCommandLine::Get(), TEXT("MeshHeal"));
	if (bDone || !GEngine) { return; }
	bDone = true;
	GEngine->Exec(&World, TEXT("r.Nanite.Streaming.ResetStreamingPool"));
	UE_LOG(LogTemp, Display, TEXT("[mesh-watch] the streaming pool was emptied"));
}

// -MeshClock: once a second, how far the meshes and the ground have come since the game was up.
namespace SpaceMeshWatchPrivate
{
	static bool Clock(float)
	{
		UWorld* World = nullptr;
		for (const FWorldContext& Context : GEngine ? GEngine->GetWorldContexts() : TIndirectArray<FWorldContext>())
		{
			if (Context.WorldType == EWorldType::Game && Context.World()) { World = Context.World(); }
		}
		if (!World) { return true; }
		static const double From = FPlatformTime::Seconds();
		FPool Pool;
		ENQUEUE_RENDER_COMMAND(MeshWatchClock)([&Pool](FRHICommandListImmediate&)
		{
			const Nanite::FStreamingManager& Stream = Nanite::GStreamingManager;
			Pool.Wanted = WantedPages(Stream);
			Pool.Pending = PendingPages(Stream);
			Pool.Here = CountHere(Stream);
		});
		FlushRenderingCommands();
		FString Land;
		for (TActorIterator<APlanetActor> It(World); It; ++It) { Land += It->IsLandSettled() ? TEXT(" whole") : TEXT(" making"); }
		UE_LOG(LogTemp, Display, TEXT("[mesh-clock] %.1f s wanted=%u resident=%u pending=%u ground:%s"),
			FPlatformTime::Seconds() - From, Pool.Wanted, Pool.Here, Pool.Pending, *Land);
		// (-MeshClock=look: also the near parts, as the player sees them at this moment)
		const APlayerController* Who = World->GetFirstPlayerController();
		if (Who && Who->PlayerCameraManager && FCString::Strifind(FCommandLine::Get(), TEXT("-MeshClock=look")))
		{
			const APlayerCameraManager& Lens = *Who->PlayerCameraManager;
			SpaceMeshWatch::Look(*World, Lens.GetCameraLocation(), Lens.GetCameraRotation().Vector(), Lens.GetFOVAngle(), -1);
		}
		return true;
	}

	static FDelayedAutoRegisterHelper StartClock(EDelayedRegisterRunPhase::EndOfEngineInit, []
	{
		if (FCString::Strifind(FCommandLine::Get(), TEXT("-MeshClock"))) { FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Clock), 1.f); }
	});
}

// Meshes before textures. Both are read from the disk through one queue, and the engine asks for texture mips with the higher
// priority, though a soft texture is hardly noticed and a mesh on its root pages is a shard. So while many mesh pages are
// waiting no new textures are asked for: three seconds at a time, then textures have their turn for one.
namespace SpaceMeshWatchPrivate
{
	struct FQueue { std::atomic<uint32> Pending{0}, Most{1}, Wanted{0}, Here{0}, Looks{0}; };
	static FQueue Queue;

	static void AskQueue()
	{
		ENQUEUE_RENDER_COMMAND(MeshWatchQueue)([](FRHICommandListImmediate&)
		{
			const Nanite::FStreamingManager& Stream = Nanite::GStreamingManager;
			Queue.Pending = PendingPages(Stream);
			Queue.Most = FMath::Max(1u, MostPendingPages(Stream));
			Queue.Wanted = WantedPages(Stream);
			Queue.Here = CountHere(Stream);
			++Queue.Looks;
		});
	}

	static bool MeshesFirst(float Seconds)
	{
		static bool bHeld = false;
		static float Since = 1.f;
		AskQueue();
		Since += Seconds;
		const uint32 Pending = Queue.Pending, Most = Queue.Most;
		const bool bHold = bHeld ? Since < 3.f && Pending * 8 > Most : Since >= 1.f && Pending * 2 >= Most;
		if (bHold != bHeld)
		{
			bHeld = bHold; Since = 0.f;
			IStreamingManager::Get().GetRenderAssetStreamingManager().PauseRenderAssetStreaming(bHeld);
			UE_LOG(LogTemp, Display, TEXT("[mesh-watch] textures %s, %u mesh pages waiting"), bHeld ? TEXT("wait") : TEXT("go on"), Pending);
		}
		return true;
	}

	// (-PriorMeshQueue: textures and meshes share the disk as before.)
	static FDelayedAutoRegisterHelper StartMeshesFirst(EDelayedRegisterRunPhase::EndOfEngineInit, []
	{
		if (!GIsEditor && !IsRunningCommandlet() && !FParse::Param(FCommandLine::Get(), TEXT("PriorMeshQueue")))
		{
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&MeshesFirst), .1f);
		}
	});
}

// Every player's start is held; test runs are not, so that no film begins black, unless they ask with -ArrivalHold. -PriorArrival: never.
static bool HoldsArrivals()
{
	const TCHAR* Line = FCommandLine::Get();
	if (FParse::Param(Line, TEXT("ArrivalHold"))) { return true; }
	if (FParse::Param(Line, TEXT("PriorArrival"))) { return false; }
	for (const TCHAR* Test : { TEXT("-Planet"), TEXT("AutoQA"), TEXT("Showcase"), TEXT("PlaytestVerify") })
	{
		if (FCString::Stristr(Line, Test)) { return false; }
	}
	return true;
}

void SpaceMeshWatch::HoldArrival(UWorld& World)
{
	using namespace SpaceMeshWatchPrivate;
	// -ArrivalFilm=<folder>: a picture a second of the first twenty seconds (-ArrivalFilmMost=), then the game ends (a test's only witness of an ordinary start).
	FString Film;
	static bool bFilming = false;
	if (!bFilming && FParse::Value(FCommandLine::Get(), TEXT("ArrivalFilm="), Film))
	{
		bFilming = true;
		int32 Most = 20;
		FParse::Value(FCommandLine::Get(), TEXT("ArrivalFilmMost="), Most);
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Film, Most, Shot = 0](float) mutable
		{
			if (Shot >= Most) { FPlatformMisc::RequestExit(false); return false; }
			UE_LOG(LogTemp, Display, TEXT("[arrival] picture %d, %u of %u meshes, %u waiting"), Shot, uint32(Queue.Here), uint32(Queue.Wanted), uint32(Queue.Pending));
			FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("%s/arrival_%02d.png"), *Film, Shot++), true, false);
			return true;
		}), 1.f);
	}
	static bool bHolding = false;
	APlayerController* Player = World.GetFirstPlayerController();
	if (bHolding || !Player || !Player->PlayerCameraManager || !HoldsArrivals()) { return; }
	bHolding = true;
	Player->PlayerCameraManager->SetManualCameraFade(1.f, FLinearColor::Black, false);
	AHUD* Hud = Player->GetHUD();
	const bool bHud = Hud && Hud->bShowHUD;
	if (Hud) { Hud->bShowHUD = false; }
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
		[Watched = TWeakObjectPtr<APlayerController>(Player), Shown = TWeakObjectPtr<AHUD>(Hud), bHud, Seconds = 0.f, Last = FPlatformTime::Seconds(), Quiet = 0, Looks = uint32(Queue.Looks)](float) mutable
	{
		APlayerController* Who = Watched.Get();
		if (!Who || !Who->PlayerCameraManager) { bHolding = false; return false; }
		// (By the clock: the ticker only tells the length of one frame, not the time since the last call. The first frames of a game are long;
		// none of them counts for more than a quarter of a second.)
		const double Now = FPlatformTime::Seconds();
		Seconds += FMath::Min(static_cast<float>(Now - Last), .25f);
		Last = Now;
		AskQueue();
		const bool bNew = Queue.Looks != Looks;
		Looks = Queue.Looks;
		const uint32 Pending = Queue.Pending, Wanted = Queue.Wanted, Here = Queue.Here;
		bool bGround = false;
		if (const APawn* Pawn = Who->GetPawn())
		{
			FHitResult Hit;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(MeshWatchGround), false, Pawn);
			FVector Eye; FRotator Look;
			Who->GetPlayerViewPoint(Eye, Look);
			FVector Down = FVector::DownVector;
			for (TActorIterator<APlanetActor> It(Who->GetWorld()); It; ++It)
			{
				const FVector Way = It->GetActorLocation() - Eye;
				if (Way.SizeSquared() > 0. && (Down == FVector::DownVector || Way.SizeSquared() < Down.SizeSquared())) { Down = Way; }
			}
			bGround = Who->GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Down.GetSafeNormal() * 5000., ECC_Visibility, Query);
		}
		const bool bMeshes = Wanted > 0 && Pending < 16 && Here * 10 >= Wanted * 9;
		if (bNew) { Quiet = bMeshes && bGround ? Quiet + 1 : 0; }
		// (Two and a half seconds at least: the light needs them to settle on whatever is near.)
		if ((Quiet < 3 || Seconds < 2.5f) && Seconds < 10.f) { return true; }
		UE_LOG(LogTemp, Display, TEXT("[arrival] shown after %.1f s: meshes %u of %u, %u waiting, ground %s"),
			Seconds, Here, Wanted, Pending, bGround ? TEXT("there") : TEXT("missing"));
		Who->PlayerCameraManager->StartCameraFade(1.f, 0.f, .9f, FLinearColor::Black, false, false);
		if (AHUD* Mine = Shown.Get()) { Mine->bShowHUD = bHud; }
		bHolding = false;
		return false;
	}), .1f);
}
