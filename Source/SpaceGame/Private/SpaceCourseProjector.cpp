#include "SpaceCourseProjector.h"

#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "SpaceCourseShapes.h"
#include "SpaceShip.h"
#include "SpaceShipCourse.h"

namespace
{
	TAutoConsoleVariable<int32> FlightProjection(TEXT("space.CourseProjection"),1,
		TEXT("3D pace ship and approach cues on a timed NAV course. Zero uses the visor only."));

	FVector MarkerAxis(const planet::Vec3d& V)
	{
		return FVector(V.x,V.y,V.z);
	}

	void UploadTrace(UProceduralMeshComponent& Body, const spaceflight::course::ProjectionMesh& Shape)
	{
		TArray<FVector> P;
		TArray<FVector2D> Emitter,Wave;
		TArray<int32> Indices;
		const int32 Count = static_cast<int32>(Shape.Vertices.size());
		P.Reserve(Count);
		Emitter.Reserve(Count);
		Wave.Reserve(Count);
		for (const auto& V : Shape.Vertices)
		{
			P.Add(MarkerAxis(V.PositionM)*100.);
			Emitter.Emplace(V.Light,V.Alpha);
			Wave.Emplace(V.Phase,V.Pulse);
		}
		Indices.Append(Shape.Faces.data(),static_cast<int32>(Shape.Faces.size()));
		Body.CreateMeshSection_LinearColor(0,P,Indices,{},Emitter,Wave,{},{},{},{},false,false);
	}
}

TSharedPtr<FSpaceCourseProjector> FSpaceCourseProjector::Create(ASpaceShip& Ship)
{
	static const bool bOmit = FParse::Param(FCommandLine::Get(),TEXT("NoCourseProjection"));
	if (bOmit || !Ship.GetRootComponent()) { return {}; }
	const double Start = FPlatformTime::Seconds();
	const FString Path = TEXT("/Game/Art/Ships/V7/Wyvern/Refit/M_WyvernCourse");
	if (!FPackageName::DoesPackageExist(Path)) { return {}; }
	auto* Shader = LoadObject<UMaterialInterface>(nullptr,*(Path+TEXT(".M_WyvernCourse")));
	if (!Shader) { return {}; }

	auto Out = MakeShared<FSpaceCourseProjector>();
	for (FSurface* Surface : {&Out->Lead,&Out->Pilot})
	{
		auto* Mesh = NewObject<UProceduralMeshComponent>(&Ship);
		Mesh->SetupAttachment(Ship.GetRootComponent());
		Mesh->SetMobility(EComponentMobility::Movable);
		// Owning the component should not drag a gate through space
		// when the pilot changes attitude or exits the course.
		Mesh->SetAbsolute(true,true,true);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetCastShadow(false);
		Mesh->bAffectDynamicIndirectLighting = false;
		Mesh->bAffectDistanceFieldLighting = false;
		Mesh->SetVisibility(false);
		auto* Instance = UMaterialInstanceDynamic::Create(Shader,Mesh);
		Mesh->SetMaterial(0,Instance);
		if (Surface==&Out->Pilot) { UploadTrace(*Mesh,spaceflight::course::DrawPaceShip()); }
		Mesh->RegisterComponent();
		Surface->Solid = Mesh;
		Surface->Film = Instance;
	}
	Out->Uploaded = 1;
	Out->bMeasure = FParse::Param(FCommandLine::Get(),TEXT("CheckReplay"));
	Out->SpawnMs = 1000.*(FPlatformTime::Seconds()-Start);
	return Out;
}

FSpaceCourseProjector::~FSpaceCourseProjector()
{
	// Normal release is on the game thread, including aborted landing
	// and departure. Actor teardown owns any components left during GC.
	if (!IsInGameThread() || IsGarbageCollecting()) { return; }
	for (const FSurface* Surface : {&Lead,&Pilot})
	{
		if (auto* Mesh = Surface->Solid.Get()) { Mesh->DestroyComponent(); }
	}
}

bool FSpaceCourseProjector::FSurface::Show(bool bShow)
{
	auto* Shape = Solid.Get();
	if (!Shape || !Film.IsValid()) { return false; }
	if (Shape->IsVisible()!=bShow) { Shape->SetVisibility(bShow); }
	return bShow;
}

void FSpaceCourseProjector::FSurface::Place(const FTransform& Pose, FLinearColor Ink, float Opacity)
{
	Solid->SetWorldTransform(Pose);
	if (!Tint.Equals(Ink))
	{
		Film->SetVectorParameterValue(TEXT("Colour"),Ink);
		Tint = Ink;
	}
	if (FMath::Abs(Level-Opacity)>.012f)
	{
		Film->SetVectorParameterValue(TEXT("State"),FLinearColor(Opacity,.82f,0.f));
		Level = Opacity;
	}
}

void FSpaceCourseProjector::Tick(FSpaceShipCourse& Run)
{
	using namespace spaceflight::course;
	const double Start = bMeasure ? FPlatformTime::Seconds() : 0.;
	const bool bDraw = FlightProjection.GetValueOnGameThread()>0 && !Run.Clock.Complete() && !Run.Clock.Returning;
	const double Range = Run.bReference ? planet::length(Run.Reference.PositionM-Run.Clock.LastM) : 0.;
	// Let the two craft cross freely. The visor and the projected shell
	// use the same cut-in, and never draw twice over a nearby canopy.
	const float Strength = static_cast<float>(planet::smoothstep(41.,97.,Range)*(1.-planet::smoothstep(1190.,1590.,Range)));
	Run.bPilotDrawn = Pilot.Show(bDraw && Run.bReference && Strength>.012f);
	if (Run.bPilotDrawn)
	{
		const FQuat Axes = FRotationMatrix::MakeFromXZ(MarkerAxis(Run.Reference.Forward),MarkerAxis(Run.Reference.Up)).ToQuat();
		const bool bBest = Run.Recorder.Source==Trace::Personal;
		const auto Hue = bBest ? FLinearColor(.17f,1.f,.51f) : FLinearColor(1.f,.375f,.038f);
		Pilot.Place(FTransform(Run.Anchor.GetRotation()*Axes,Run.ToWorld(Run.Reference.PositionM)),Hue,Strength);
		++Active;
	}

	Run.bBeaconDrawn = Lead.Show(bDraw && Run.Recorder.Aid==Guidance::Coach);
	if (Run.bBeaconDrawn)
	{
		if (Index!=Run.Clock.Next)
		{
			Index = Run.Clock.Next;
			UploadTrace(*Lead.Solid.Get(),DrawBeacons(Run.Route,Index));
			++Uploaded;
		}
		const auto& Gate = Run.Route.Rings[Index];
		const auto Hue = Run.Corner.Call==Advice::Brake ? FLinearColor(1.f,.16f,.042f)
			: Run.Corner.Call==Advice::Ease ? FLinearColor(1.f,.62f,.072f)
			: Index==Legs ? FLinearColor(.17f,1.f,.5f) : FLinearColor(.049f,.78f,1.f);
		Lead.Place(FTransform(Run.Anchor.GetRotation(),Run.ToWorld(Gate.CenterM)),Hue,.93f);
	}
	if (bMeasure)
	{
		const double Cost = 1000.*(FPlatformTime::Seconds()-Start);
		SlowestMs = FMath::Max(SlowestMs,Cost);
		TotalMs += Cost;
		++Count;
	}
}

bool FSpaceCourseProjector::Registered() const
{
	for (const FSurface* Surface : {&Lead,&Pilot})
	{
		const auto* Mesh = Surface->Solid.Get();
		if (!Mesh || !Mesh->IsRegistered() || Mesh->GetCollisionEnabled()!=ECollisionEnabled::NoCollision
			|| !Surface->Film.IsValid() || !Mesh->IsUsingAbsoluteLocation() || !Mesh->IsUsingAbsoluteRotation()) { return false; }
	}
	return true;
}

bool FSpaceCourseProjector::Aligned(const FSpaceShipCourse& Run) const
{
	if (!Registered()) { return false; }
	if (Run.bBeaconDrawn && (Index!=Run.Clock.Next ||
		!Lead.Solid->GetComponentLocation().Equals(Run.ToWorld(Run.Route.Rings[Index].CenterM),.05))) { return false; }
	if (Run.bPilotDrawn)
	{
		const auto* Ship = Pilot.Solid.Get();
		return Ship->GetComponentLocation().Equals(Run.ToWorld(Run.Reference.PositionM),.05)
			&& Ship->GetForwardVector().Equals(Run.Anchor.TransformVectorNoScale(MarkerAxis(Run.Reference.Forward)),1.e-4)
			&& Ship->GetUpVector().Equals(Run.Anchor.TransformVectorNoScale(MarkerAxis(Run.Reference.Up)),1.e-4);
	}
	return true;
}
