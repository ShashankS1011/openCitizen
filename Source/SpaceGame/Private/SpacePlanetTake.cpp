#include "SpacePlanetTake.h"

#include "Engine/Engine.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "RHICommandList.h"
#include "RenderingThread.h"
#include "SpaceCloudscape.h"
#include "UnrealClient.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	using namespace SpacePlanetViews;

	const FTrack* TrackOf(const int32 Id)
	{
		for (const FTrack& T : Tracks)
		{
			if (T.Stage != Id) { continue; }
			// The same film elsewhere and at another hour of the weather: -PlanetFilmAt=lat,lon,heading,seconds ahead,pace
			static const TArray<double> At = []()
			{
				FString Text; TArray<FString> Parts; TArray<double> Out;
				FParse::Value(FCommandLine::Get(), TEXT("PlanetFilmAt="), Text, false);
				Text.ParseIntoArray(Parts, TEXT(","));
				for (const FString& Part : Parts) { Out.Add(FCString::Atod(*Part)); }
				return Out;
			}();
			if (At.Num() != 5) { return &T; }
			static FTrack Moved;
			Moved = T;
			Moved.Lat = At[0]; Moved.Lon = At[1]; Moved.Heading = At[2]; Moved.AheadS = At[3]; Moved.Pace = At[4];
			return &Moved;
		}
		return nullptr;
	}

	const FView* ViewOf(const int32 Id, int32 Index)
	{
		// (864 holds three worlds and a stage stands on one: -PlanetWorld=vesper, cinder or pelagos.)
		static const FString Which = [] { FString W = TEXT("vesper"); FParse::Value(FCommandLine::Get(), TEXT("PlanetWorld="), W); return W; }();
		for (const FView& V : Views) { if (V.Stage == Id && (Id != 864 || FString(V.Name).StartsWith(Which)) && Index-- == 0) { return &V; } }
		return nullptr;
	}

	// How far the card is behind the render thread, in frames. Vulkan reuses freed buffer memory once the render thread has gone
	// r.Vulkan.NumFramesToWaitForResourceDelete (2) frames further, whether or not the card has finished: 3 or more is a frame at risk.
	void WatchCard()
	{
		ENQUEUE_RENDER_COMMAND(SpaceWatchCard)([](FRHICommandListImmediate& RHICmdList)
		{
			struct FSent { FGPUFenceRHIRef Fence; uint32 Frame; };
			static TArray<FSent> Sent;
			static int32 Seen[8] = {}, Worst = 0, Frames = 0;
			while (!Sent.IsEmpty() && Sent[0].Fence->Poll()) { Sent.RemoveAt(0); }
			const int32 Behind = Sent.IsEmpty() ? 0 : static_cast<int32>(GFrameNumberRenderThread - Sent[0].Frame);
			++Seen[FMath::Clamp(Behind, 0, 7)];
			Worst = FMath::Max(Worst, Behind);
			if (Behind >= 3) { UE_LOG(LogTemp, Display, TEXT("[card] %d frames behind at render frame %u"), Behind, GFrameNumberRenderThread); }
			if (++Frames % 60 == 0)
			{
				UE_LOG(LogTemp, Display, TEXT("[card] behind by 0..7 frames: %d %d %d %d %d %d %d %d, worst %d"), Seen[0], Seen[1], Seen[2], Seen[3], Seen[4], Seen[5], Seen[6], Seen[7], Worst);
			}
			FGPUFenceRHIRef Fence = RHICreateGPUFence(TEXT("SpaceWatchCard"));
			RHICmdList.WriteGPUFence(Fence);
			Sent.Add({Fence, GFrameNumberRenderThread});
		});
	}

	struct FStand { planet::Vec3d Up, East, North; };
	FStand StandAt(const planet::Vec3d& Up)
	{
		FStand S{Up, planet::normalized(planet::cross(planet::Vec3d(0., 0., 1.), Up)), {}};
		S.North = planet::cross(Up, S.East);
		return S;
	}
	planet::Vec3d Radial(const double Lat, const double Lon)
	{
		const double A = FMath::DegreesToRadians(Lat), O = FMath::DegreesToRadians(Lon);
		return {FMath::Cos(A) * FMath::Cos(O), FMath::Cos(A) * FMath::Sin(O), FMath::Sin(A)};
	}
	double FloorAt(const APlanetActor& Land, const planet::Vec3d& Up)
	{
		const auto S = Land.Terrain().sampleAt(Up);
		return FMath::Max(S.heightM, S.waterHeightM);
	}

	void Compose(const APlanetActor& Land, const planet::Vec3d& Up, const double HeightM, const double Heading, const double Pitch,
		const double SunHeight, const double SunSide, FSpacePlanetTake::FShot& Out)
	{
		const FStand At = StandAt(Up);
		const double H = FMath::DegreesToRadians(Heading), P = FMath::DegreesToRadians(Pitch);
		const auto Ahead = At.North * FMath::Cos(H) + At.East * FMath::Sin(H);
		const auto Aim = Ahead * FMath::Cos(P) + Up * FMath::Sin(P);
		const auto Top = Up * FMath::Cos(P) - Ahead * FMath::Sin(P);
		Out.Eye = Land.FromPlanetM(Up * (Land.Terrain().radiusM() + HeightM));
		Out.Look = Out.Eye + PlanetUnreal::Direction(Aim) * 100000.;
		Out.Up = PlanetUnreal::Direction(Top);
		const double S = FMath::DegreesToRadians(Heading + SunSide), E = FMath::DegreesToRadians(SunHeight);
		Out.ToSun = (At.North * FMath::Cos(S) + At.East * FMath::Sin(S)) * FMath::Cos(E) + Up * FMath::Sin(E);
	}

	// Rocks are laid by the land and know nothing of cameras: is this eye inside one, or right before one? Asked from outside inwards,
	// for a ray that starts inside a shape meets nothing.
	bool InRock(const UWorld& World, const FVector& Eye, const FVector& Look, const FVector& Up)
	{
		const FCollisionObjectQueryParams Still(ECC_WorldStatic);
		const auto Meets = [&](const FVector& From, const FVector& To) // (a rock, that is: looking at the ground is allowed)
		{
			FHitResult Hit;
			return World.LineTraceSingleByObjectType(Hit, From, To, Still) && Hit.GetComponent() && Hit.GetComponent()->IsA<UInstancedStaticMeshComponent>();
		};
		const FVector Ahead = (Look - Eye).GetSafeNormal(), Side = FVector::CrossProduct(Up, Ahead).GetSafeNormal();
		if (Meets(Eye, Eye + Ahead * 450.)) { return true; }
		int32 Shut = 0;
		for (int32 K = 0; K < 8; ++K)
		{
			const FVector Way = Ahead.RotateAngleAxis(45. * K, Up);
			Shut += Meets(Eye + Way * 1500., Eye);
		}
		return Shut >= 7 || (Shut >= 4 && Meets(Eye + Up * 1500., Eye))
			|| Meets(Eye - Side * 70., Eye + Side * 70.);
	}

	// Does the rock hold what touches it? Someone the size of the player walks thirty metres uphill, stepping up as one steps, and
	// forty-nine more are let down over the slope from sixty metres up. Said in the log.
	void TouchLand(const APlanetActor& Land, const TCHAR* Name, const FVector& Eye, const FVector& Ahead0, const FVector& Up)
	{
		const UWorld& World = *Land.GetWorld();
		const FCollisionShape Body = FCollisionShape::MakeCapsule(35., 88.);
		const FCollisionObjectQueryParams Still(ECC_WorldStatic);
		const FQuat Stand = FRotationMatrix::MakeFromZ(Up).ToQuat();
		const FVector Ahead = (Ahead0 - Up * FVector::DotProduct(Ahead0, Up)).GetSafeNormal(), Side = FVector::CrossProduct(Up, Ahead).GetSafeNormal();
		const auto Goes = [&](FVector& At, const FVector& Way, FHitResult& Hit)
		{
			const bool bHit = World.SweepSingleByObjectType(Hit, At, At + Way, Stand, Still, Body);
			At += Way * (bHit ? FMath::Max(0., Hit.Time - .5 / FMath::Max(1., Way.Size())) : 1.);
			return !bHit;
		};
		FVector At = Eye - Up * 60.;
		FHitResult Hit;
		int32 Steps = 0, Climbed = 0;
		FString Stopped = TEXT("nothing");
		for (; Steps < 60; ++Steps)
		{
			FVector Next = At;
			if (!Goes(Next, Ahead * 50., Hit))
			{
				FVector High = At;
				Goes(High, Up * 45., Hit);
				if (!Goes(High, Ahead * 50., Hit)) { Stopped = GetNameSafe(Hit.GetComponent()); break; }
				Next = High; ++Climbed;
			}
			if (Goes(Next, Up * -150., Hit)) { Stopped = TEXT("no ground within 1.5 m below"); break; }
			At = Next;
		}
		int32 Held = 0, Through = 0, Under = 0;
		double Highest = -1.e9, Lowest = 1.e9;
		for (int32 K = 0; K < 49; ++K)
		{
			FVector From = Eye + Ahead * (300. + 900. * (K / 7)) + Side * (600. * (K % 7 - 3));
			From += Up * (6000. + FMath::Max(0., FVector::DotProduct(Eye - From, Up)));
			FHitResult Down;
			if (!World.SweepSingleByObjectType(Down, From, From - Up * 20000., Stand, Still, Body)) { ++Through; continue; }
			++Held;
			const planet::Vec3d Foot = PlanetUnreal::ToPlanetPosition(Land.GetActorTransform().InverseTransformPosition(Down.ImpactPoint));
			const double Over = planet::length(Foot) - Land.Terrain().radiusM() - Land.Terrain().heightAt(planet::normalized(Foot));
			Highest = FMath::Max(Highest, Over); Lowest = FMath::Min(Lowest, Over); Under += Over < -.5;
		}
		UE_LOG(LogTemp, Display, TEXT("[touch-land] %s: walked %.1f m uphill, %d steps up, stopped by %s; let down 49: %d stand, %d fell through, %d stand more than half a metre under the height function (%.1f .. %.1f m from it)"),
			Name, .5 * Steps, Climbed, *Stopped, Held, Through, Under, Lowest, Highest);
	}
}

int32 FSpacePlanetTake::World(const int32 Id)
{
	if (const FTrack* T = TrackOf(Id)) { return T->World; }
	const FView* V = ViewOf(Id, 0);
	return V ? V->World : INDEX_NONE;
}

void FSpacePlanetTake::Begin(const int32 Id)
{
	*this = FSpacePlanetTake();
	SpaceCloudscape::RunAhead(0., 1.);
	Stage = Id;
	Where = World(Id);
	Csv = TEXT("view,seconds_to_settle,settled,frame_ms_mean,frame_ms_worst,gpu_ms,height_m,near_s,land_s,worst_frame_loading_ms,patches,mesh_ms,slopes_ms,colours_ms,rest_ms,cells,planting_ms,uploads_ms,worst_upload_ms,queued_ms,core_ms,landing_ms,showing_ms,seen_s,sight_s,memory_mb\n");
	APlanetActor::TakeLoadCosts();
}

void FSpacePlanetTake::Step(const APlanetActor& Land, const FString& ShotDir, const double Time, const double Dt, FShot& Out)
{
	// Who holds up a slow frame: the times are those of the frame before, as everywhere in the engine; gc is what clearing away took.
	static double GcFrom = 0., GcMs = 0.;
	static const bool bGcTimed = []()
	{
		FCoreUObjectDelegates::GetPreGarbageCollectDelegate().AddLambda([]() { GcFrom = FPlatformTime::Seconds(); });
		FCoreUObjectDelegates::GetPostGarbageCollect().AddLambda([]() { GcMs += (FPlatformTime::Seconds() - GcFrom) * 1000.; });
		return true;
	}();
	if (bGcTimed && Dt > .11 && Time > 0.)
	{
		UE_LOG(LogTemp, Display, TEXT("[planet-hitch] stage %d view %d at %.1f s: frame %.0f ms, game %.0f, render %.0f, rhi %.0f, gpu %.0f, gc %.0f"), Stage, View, Time, Dt * 1000.,
			FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime),
			FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), GcMs);
	}
	GcMs = 0.;
	if (const FTrack* T = TrackOf(Stage))
	{
		// (Eased in, so that a film does not begin with a jerk.)
		const double Run = Time < 1.5 ? Time * Time / 3. : Time - .75;
		const FStand Start = StandAt(Radial(T->Lat, T->Lon));
		const double R = Land.Terrain().radiusM(), H = FMath::DegreesToRadians(T->Heading);
		const auto Ahead = Start.North * FMath::Cos(H) + Start.East * FMath::Sin(H);
		const double Turn = T->Speed * Run / R;
		const auto Up = Start.Up * FMath::Cos(Turn) + Ahead * FMath::Sin(Turn);
		// A ship flies over the lie of the land, not over every stone in it.
		const double Reach = T->FromM > 20. ? T->Speed * 1.6 : 1.2;
		double Floor = 0.;
		for (int32 I = -2; I <= 4; ++I)
		{
			const double A = Turn + I * Reach / 2. / R;
			Floor = FMath::Max(I == -2 ? -1.e9 : Floor, FloorAt(Land, Start.Up * FMath::Cos(A) + Ahead * FMath::Sin(A)));
		}
		if (T->FromM <= 20.) { Floor = FloorAt(Land, Up); }
		Smoothed = Smoothed < 0. ? Floor : FMath::Lerp(Floor, Smoothed, FMath::Exp(-Dt * (T->FromM > 20. ? 1.1 : 14.)));
		const double A = T->ToM > T->FromM ? FMath::Clamp((Run - 2.) / 34., 0., 1.) : 0.;
		const double Rise = T->FromM * FMath::Pow(T->ToM / T->FromM, FMath::SmoothStep(0., 1., A) * .35 + A * .65);
		const auto There = StandAt(Up);
		const double Bearing = FMath::RadiansToDegrees(FMath::Atan2(planet::dot(Ahead * FMath::Cos(Turn) - Start.Up * FMath::Sin(Turn), There.East),
			planet::dot(Ahead * FMath::Cos(Turn) - Start.Up * FMath::Sin(Turn), There.North)));
		Compose(Land, Up, Smoothed + Rise, Bearing, FMath::Lerp(T->Pitch, T->PitchEnd, FMath::SmoothStep(.25, 1., A)), T->Sun, T->SunSide, Out);
		SpaceCloudscape::RunAhead(T->AheadS + (T->Pace - 1.) * FMath::Max(0., Run), T->Pace);
		Out.Fov = T->Fov;
		if (Time > 0.)
		{
			Frames.Add(FApp::GetDeltaTime() * 1000.);
			Flown += Dt;
			if (!Land.IsNearSettled(Up, 200., Rise)) { Coarse += Dt; } // (the ground close by still waits for its patches)
			const double In = Turn + 500. / R; // (and so does some of the first kilometre ahead)
			double Gone = 0., Rough = 0.;
			Land.NearShares(Start.Up * FMath::Cos(In) + Ahead * FMath::Sin(In), 500., Rise, Gone, Rough);
			MissingAhead += Gone * Dt;
			CoarseAhead += Rough * Dt;
		}
		return;
	}
	// -PlanetViewJump=3: no pictures, only from view to view every so many seconds, to count how many jumps the graphics card survives.
	static const double Jump = []() { double S = 0.; FParse::Value(FCommandLine::Get(), TEXT("PlanetViewJump="), S); return S; }();
	static const int32 JumpOf = []() { int32 N = 2; FParse::Value(FCommandLine::Get(), TEXT("PlanetViewJumpOf="), N); return FMath::Max(1, N); }();
	if (Jump > 0.)
	{
		WatchCard();
		const int32 Count = FMath::FloorToInt32(FMath::Max(0., Time) / Jump);
		if (Count > Jumped)
		{
			if (Jumped < 0)
			{
				// What is really in force: a setting that can only be made at the start may have been passed over.
				for (const TCHAR* Name : {TEXT("r.GPUScene.UseReservedResources"), TEXT("r.Vulkan.AllowSparseResidency"),
					TEXT("r.Vulkan.NumFramesToWaitForResourceDelete"), TEXT("r.RDG.TransientAllocator"), TEXT("r.RDG.AsyncCompute"), TEXT("r.GTSyncType"), TEXT("r.OneFrameThreadLag")})
				{
					const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name);
					UE_LOG(LogTemp, Display, TEXT("[planet-jump] %s = %s"), Name, V ? *V->GetString() : TEXT("unknown"));
				}
			}
			Jumped = Count;
			UE_LOG(LogTemp, Display, TEXT("[planet-jump] no %d at %.1f s, frame %llu"), Count, Time, static_cast<uint64>(GFrameCounter));
		}
		View = Count % JumpOf;
	}
	// -PlanetProbeAt=erg_600m: that one view again and again, each time with one part of the picture less.
	static const FString ProbedView = []() { FString S; FParse::Value(FCommandLine::Get(), TEXT("PlanetProbeAt="), S); return S; }();
	while (!ProbedView.IsEmpty() && ViewOf(Stage, View) && ProbedView != ViewOf(Stage, View)->Name) { ++View; }
	const FView* V = ViewOf(Stage, View);
	if (!V) { bDone = true; V = ViewOf(Stage, FMath::Max(0, View - 1)); if (!V) { return; } }
	auto Up = Radial(V->Lat, V->Lon);
	static planet::Vec3d Step; // out of a rock, metres
	if (Held == 0.) { Step = {}; }
	Up = planet::normalized(Up * Land.Terrain().radiusM() + Step);
	Compose(Land, Up, FMath::Max(FloorAt(Land, Up), 0.) + V->EyeM, V->Heading, V->Pitch, V->Sun, V->SunSide, Out);
	Out.Fov = V->Fov;
	if (Time <= 0. || bDone || Jump > 0.) { return; }
	// A postcard shows the land: it waits for its next clear hour, by running the weather's clock ahead.
	// (So do all the ground's own cameras: a third of a set was once lost to rain and dust.)
	if (Held == 0. && Stage >= 880 && Stage < 900)
	{
		const planet::Vec3d Here = Up * (Land.Terrain().radiusM() + FMath::Max(FloorAt(Land, Up), 0.) + V->EyeM);
		const auto Region = Land.Climate();
		double Best = 0., Least = 1.e9;
		for (int32 Q = 0; Q < 288 && Least > .12; ++Q) // (two days at most, in steps of ten minutes)
		{
			SpaceCloudscape::RunAhead(Q * 600., 1.);
			const planet::Weather Air = planet::weatherAt(Region, Here, SpaceCloudscape::Clock(Land.GetWorld()));
			const double Murk = Air.shower + Air.dust + .5 * FMath::Max(0., Air.cloud - .3);
			if (Murk < Least) { Least = Murk; Best = Q * 600.; }
		}
		SpaceCloudscape::RunAhead(Best, 1.);
		// (The clouds leap while the camera stands: without a cut their old picture is carried on as long streaks.)
		if (const APlayerController* Eyes = Land.GetWorld()->GetFirstPlayerController(); Eyes && Eyes->PlayerCameraManager) { Eyes->PlayerCameraManager->SetGameCameraCutThisFrame(); }
	}
	// -PlanetTrace=snow_face: what every thread does while this one view arrives, as a trace for Unreal Insights.
	static const FString Traced = []() { FString S; FParse::Value(FCommandLine::Get(), TEXT("PlanetTrace="), S); return S; }();
	if (Held == 0. && Traced == V->Name)
	{
		GEngine->Exec(Land.GetWorld(), *FString::Printf(TEXT("Trace.File %s cpu,gpu,frame,bookmark,rhicommands,rendercommands"),
			*FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / FString::Printf(TEXT("trace_%s.utrace"), V->Name))));
	}
	static const double Most = []() { double S = 11.; FParse::Value(FCommandLine::Get(), TEXT("PlanetViewHold="), S); return S; }();
	Held += Dt;
	if (Ready == 0. && Held > .2)
	{
		// (A world this far off is judged as it is seen from there.)
		if (NearAt == 0. && Land.IsNearSettled(Up, 200., V->EyeM)) { NearAt = Held; }
		if (LandAt == 0. && Land.IsLandSettled()) { LandAt = Held; }
		if (SeenAt == 0. && Land.IsViewSettled(Up * (Land.Terrain().radiusM() + FMath::Max(FloorAt(Land, Up), 0.) + V->EyeM), (Out.Look - Out.Eye).GetSafeNormal())) { SeenAt = Held; }
		if (SightAt == 0. && Land.IsViewSettled(Up * (Land.Terrain().radiusM() + FMath::Max(FloorAt(Land, Up), 0.) + V->EyeM), (Out.Look - Out.Eye).GetSafeNormal(), true)) { SightAt = Held; }
		WorstLoading = FMath::Max(WorstLoading, Dt * 1000.);
	}
	// Everything on screen for a moment, or as long as we are willing to wait; then a little more, timed.
	const bool bSettled = Held > 1.5 && Land.IsSettled();
	static const bool bProbe = FParse::Param(FCommandLine::Get(), TEXT("PlanetProbe")); // (view by view one part of the picture less, to find whose a fault is)
	static const struct { const TCHAR* Name; float Part; const TCHAR* Say; const TCHAR* Unsay; } Turns[] = {{TEXT("as_it_is"), 0.f, nullptr, nullptr},
		{TEXT("colour_alone"), 1.f, nullptr, nullptr}, {TEXT("facing"), 2.f, nullptr, nullptr}, {TEXT("shade_rough_wall"), 3.f, nullptr, nullptr},
		{TEXT("no_bounce"), 0.f, TEXT("r.Lumen.DiffuseIndirect.Allow 0"), TEXT("r.Lumen.DiffuseIndirect.Allow 1")},
		{TEXT("no_short_shade"), 0.f, TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO 0"), TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO 1")},
		{TEXT("no_radiance_cache"), 0.f, TEXT("r.Lumen.ScreenProbeGather.RadianceCache 0"), TEXT("r.Lumen.ScreenProbeGather.RadianceCache 1")},
		{TEXT("no_shadow_maps"), 0.f, TEXT("r.Shadow.Virtual.Enable 0"), TEXT("r.Shadow.Virtual.Enable 1")},
		{TEXT("no_cloud_shadow"), 0.f, TEXT("r.VolumetricCloud.ShadowMap 0"), TEXT("r.VolumetricCloud.ShadowMap 1")}};
	static int32 TurnAt = 0;
	const bool bTurning = ProbedView == V->Name && Stage >= 880 && Stage < 900;
	if (bTurning && Ready == 0. && (bSettled || Held > Most))
	{
		if (TurnAt > 0 && Turns[TurnAt - 1].Unsay) { GEngine->Exec(Land.GetWorld(), Turns[TurnAt - 1].Unsay); }
		if (Turns[TurnAt].Say) { GEngine->Exec(Land.GetWorld(), Turns[TurnAt].Say); }
		const_cast<APlanetActor&>(Land).ProbeGround(Turns[TurnAt].Part);
	}
	if (bProbe && Ready == 0. && bSettled)
	{
		static const struct { float Part; const TCHAR* Say; const TCHAR* Unsay; } Probes[] = {{0.f, nullptr, nullptr},
			{0.f, TEXT("r.Lumen.ScreenProbeGather.InterpolationDepthWeight.Fallback .004"), TEXT("r.Lumen.ScreenProbeGather.InterpolationDepthWeight.Fallback .1")},
			{0.f, TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO 0"), TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO 1")}, {0.f, nullptr, nullptr}, {0.f, TEXT("r.VolumetricCloud.ShadowMap 0"), TEXT("r.VolumetricCloud.ShadowMap 1")},
			{0.f, TEXT("r.VolumetricCloud.EmptySpaceSkipping 0"), TEXT("r.VolumetricCloud.EmptySpaceSkipping 1")}, {0.f, TEXT("r.Shadow.Virtual.Enable 0"), TEXT("r.Shadow.Virtual.Enable 1")}};
		const int32 At = FMath::Clamp(View, 0, int32(UE_ARRAY_COUNT(Probes)) - 1);
		if (At > 0 && Probes[At - 1].Unsay) { GEngine->Exec(Land.GetWorld(), Probes[At - 1].Unsay); }
		if (Probes[At].Say) { GEngine->Exec(Land.GetWorld(), Probes[At].Say); }
		const_cast<APlanetActor&>(Land).ProbeGround(Probes[At].Part);
	}
	// (Twice: when the land stands, and once more when the rocks do.)
	if (Stage >= 880 && Stage < 900 && V->EyeM < 12. && Ready == 0. && (bSettled || Held > Most || (Held - Dt < 6. && Held >= 6.)))
	{
		const FStand At = StandAt(Up);
		const FVector Top = PlanetUnreal::Direction(Up);
		for (int32 K = 0; K <= 32 && InRock(*Land.GetWorld(), Out.Eye, Out.Look, Top); ++K)
		{
			if (K == 32) { UE_LOG(LogTemp, Warning, TEXT("[planet-view] %s: no free place within 16 m"), V->Name); Compose(Land, Up, FMath::Max(FloorAt(Land, Up), 0.) + V->EyeM, V->Heading, V->Pitch, V->Sun, V->SunSide, Out); break; }
			const double Turn = K * planet::kPi / 4., Off = 2. * (1 << (K / 8));
			const planet::Vec3d Now = (At.North * FMath::Cos(Turn) + At.East * FMath::Sin(Turn)) * Off;
			const planet::Vec3d There = planet::normalized(Up * Land.Terrain().radiusM() + Now);
			Compose(Land, There, FMath::Max(FloorAt(Land, There), 0.) + V->EyeM, V->Heading, V->Pitch, V->Sun, V->SunSide, Out);
			if (!InRock(*Land.GetWorld(), Out.Eye, Out.Look, Top)) { Step = Step + Now; UE_LOG(LogTemp, Display, TEXT("[planet-view] %s: stood in a rock, moved %.0f m"), V->Name, Off); break; }
		}
	}
	if (Ready == 0. && (bSettled || Held > Most)) { Ready = Held; Frames.Reset(); GpuMs = 0.; }
	if (Ready > 0.) { Frames.Add(Dt * 1000.); GpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); }
	if (Ready > 0. && !bShot && Held > Ready + 2.2)
	{
		double Sum = 0., Worst = 0.;
		for (const double F : Frames) { Sum += F; Worst = FMath::Max(Worst, F); }
		const FString Name = bTurning ? FString::Printf(TEXT("%s_%d_%s"), V->Name, TurnAt, Turns[TurnAt].Name) : FString(V->Name);
		Csv += FString::Printf(TEXT("%s,%.1f,%d,%.2f,%.2f,%.2f,%.1f,%.1f,%.1f,%.0f,%s,%.1f,%.1f,%.0f\n"), *Name, Ready, int32(Ready <= Most), Sum / FMath::Max(1, Frames.Num()),
			Worst, GpuMs / FMath::Max(1, Frames.Num()), Land.Terrain().heightAt(Up), NearAt, LandAt, WorstLoading, *APlanetActor::TakeLoadCosts(), SeenAt, SightAt, FPlatformMemory::GetStats().UsedPhysical / 1048576.);
		if (V->EyeM < 12. && Name.StartsWith(TEXT("wall_"))) { TouchLand(Land, V->Name, Out.Eye, (Out.Look - Out.Eye).GetSafeNormal(), PlanetUnreal::Direction(Up)); }
		// (After every view, so that a set cut short still has its numbers.)
		FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("%d_views.csv"), Stage)));
		IFileManager::Get().MakeDirectory(*(ShotDir / TEXT("views")), true);
		FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("views/%d_%02d_%s.jpg"), Stage, View, *Name), false, false);
		APlanetActor::TellScans(V->Name);
		if (Traced == V->Name) { GEngine->Exec(Land.GetWorld(), TEXT("Trace.Stop")); }
		bShot = true;
	}
	else if (bShot && !FScreenshotRequest::IsScreenshotRequested())
	{
		// -PlanetViewGpu: after its picture, what every pass of this view costs the card, in the log.
		static const bool bPasses = FParse::Param(FCommandLine::Get(), TEXT("PlanetViewGpu"));
		static int32 Asked = INDEX_NONE;
		static double AskedAt = 0.;
		if (bPasses && Asked != View)
		{
			Asked = View; AskedAt = Held;
			UE_LOG(LogTemp, Display, TEXT("[planet-gpu] stage %d view %d %s"), Stage, View, ViewOf(Stage, View) ? ViewOf(Stage, View)->Name : TEXT(""));
			GEngine->Exec(Land.GetWorld(), TEXT("ProfileGPU"));
		}
		if (bPasses && Held < AskedAt + 1.) { return; }
		if (bTurning && ++TurnAt < int32(UE_ARRAY_COUNT(Turns))) { bShot = false; Ready = 0.; Held = 0.; return; }
		if (!ProbedView.IsEmpty() && bTurning) { bDone = true; return; } // (that was what was asked)
		++View;
		Held = Ready = NearAt = LandAt = SeenAt = SightAt = WorstLoading = 0.;
		bShot = false;
		if (!ViewOf(Stage, View)) { bDone = true; }
	}
}

bool FSpacePlanetTake::Finish(const FString& ShotDir, FString& Note)
{
	if (TrackOf(Stage))
	{
		TArray<double> Sorted = Frames;
		Sorted.Sort();
		double Sum = 0.;
		for (const double F : Sorted) { Sum += F; }
		Note = Sorted.IsEmpty() ? TEXT("no frames") : FString::Printf(TEXT("%d frames, mean %.1f ms, 99%% %.1f ms, worst %.1f ms, ground within 200 m unfinished for %.1f of %.1f s, of the first km ahead %.1f %% missing and %.1f %% coarse, %s, loading %s"),
			Sorted.Num(), Sum / Sorted.Num(), Sorted[Sorted.Num() * 99 / 100], Sorted.Last(), Coarse, Flown, 100. * MissingAhead / FMath::Max(Flown, .1), 100. * CoarseAhead / FMath::Max(Flown, .1), *APlanetActor::TakeCoarseWait(), *APlanetActor::TakeLoadCosts());
		return !Sorted.IsEmpty();
	}
	FFileHelper::SaveStringToFile(Csv, *(ShotDir / FString::Printf(TEXT("%d_views.csv"), Stage)));
	Note = FString::Printf(TEXT("%d views, see views/ and the csv"), View);
	return bDone;
}
