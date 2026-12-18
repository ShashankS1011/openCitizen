#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "ProceduralMeshComponent.h"
#include "PhysicsEngine/BodyInstance.h"

// Each visible stair keeps its sixteen separate tread boxes for foot IK,
// surface queries and camera traces. Only the Pawn channel follows a smooth
// flight. Use the actual HISM placements, including yaw and the scale of
// the six sloping gallery streets. No controller or animation time changes.
namespace SpaceMedinaSteps
{
	inline constexpr double Width = 186.;
	inline constexpr double Run = 400.;
	inline constexpr double Rise = 360.;

	inline void Wedge(const FTransform& Frame, TArray<FVector>& Points, TArray<int32>& Indices)
	{
		// Blender +Y goes to Unreal -Y. A 34 cm capsule on the 0.9 slope
		// stands ~11.74 cm above the plane at its axis, close to half the
		// 22.5 cm tread rise. A plane through the nosings adds a full riser.
		constexpr double X = .5*Width;
		constexpr double Y = .5*Run;
		const int32 Base = Points.Num();
		for (const FVector& P : { FVector(-X,Y,0.), FVector(X,Y,0.), FVector(X,-Y,Rise),
			FVector(-X,-Y,Rise), FVector(-X,-Y,0.), FVector(X,-Y,0.) })
		{
			Points.Add(Frame.TransformPosition(P));
		}
		// Closed solid below the flight, with clockwise front faces for UE.
		for (const int32 I : { 0,1,2, 0,2,3, 0,4,5, 0,5,1, 0,3,4, 1,5,2, 4,3,2, 4,2,5 })
		{
			Indices.Add(Base+I);
		}
	}

	inline bool Supported(UProceduralMeshComponent& Contact, const FTransform& Frame)
	{
		const FTransform World = Frame * Contact.GetComponentTransform();
		FCollisionQueryParams Query(FName(TEXT("MedinaSlope")), false);
		for (const double T : { .125, .5, .875 })
		{
			const FVector Centre = World.TransformPosition(FVector(0., (.5-T)*Run, Rise*T));
			const FVector Span = World.GetUnitAxis(EAxis::Z)*28.;
			FHitResult Hit;
			if (!Contact.LineTraceComponent(Hit,Centre+Span,Centre-Span,Query)
				|| FVector::Dist(Hit.ImpactPoint,Centre)>.35
				|| Hit.ImpactNormal.Dot(World.GetUnitAxis(EAxis::Z))<.72)
			{
				return false;
			}
		}
		return true;
	}

	inline bool Fit(UHierarchicalInstancedStaticMeshComponent& Source)
	{
		const int32 N = Source.GetInstanceCount();
		if (!Source.GetStaticMesh() || Source.GetStaticMesh()->GetFName()!=TEXT("SM_fs_int_stair_flight_4m")
			|| N<=0 || Source.GetCollisionResponseToChannel(ECC_Pawn)!=ECR_Block || !Source.IsQueryCollisionEnabled())
		{
			return false;
		}
		TArray<FVector> Points;
		TArray<int32> Indices;
		TArray<FTransform> Poses;
		Points.Reserve(N*6);
		Indices.Reserve(N*24);
		Poses.Reserve(N);
		for (int32 I=0; I<N; ++I)
		{
			FTransform Frame;
			if (!Source.GetInstanceTransform(I,Frame,false) || Frame.ContainsNaN()
				|| Frame.GetScale3D().GetMin()<=0.) { return false; }
			Poses.Add(Frame);
			Wedge(Frame,Points,Indices);
		}

		auto* Contact = NewObject<UProceduralMeshComponent>(Source.GetOwner());
		Contact->SetupAttachment(&Source);
		Contact->SetMobility(EComponentMobility::Movable);
		Contact->SetVisibility(false);
		Contact->SetHiddenInGame(true);
		Contact->SetCastShadow(false);
		Contact->SetCanEverAffectNavigation(false);
		Contact->SetGenerateOverlapEvents(false);
		Contact->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Contact->SetCollisionObjectType(ECC_WorldStatic);
		Contact->SetCollisionResponseToAllChannels(ECR_Ignore);
		Contact->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
		Contact->bUseAsyncCooking = false;
		Contact->bUseComplexAsSimpleCollision = true;
		Contact->CreateMeshSection(0,Points,Indices,{}, {}, {}, {}, true);
		Contact->RegisterComponent();
		// Keep the original step collision if the packaged cook or any
		// transform in the batch fails. The actual shell must pass the rays.
		for (const FTransform& Frame : Poses)
		{
			if (!Supported(*Contact,Frame))
			{
				Contact->DestroyComponent();
				UE_LOG(LogTemp,Warning,TEXT("[medina-slopes] check failed, preserving %d stepped flights"),N);
				return false;
			}
		}
		// HISM copies collision responses into a separate body for each
		// stair as it is added. Updating only the component at this point
		// leaves the already registered step faces blocking the capsule.
		// The component setting handles any later physics state recreation.
		Source.SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
		int32 Updated = 0;
		for (FBodyInstance* Body : Source.GetInstanceBodies())
		{
			if (Body && Body->SetResponseToChannel(ECC_Pawn,ECR_Ignore)) { ++Updated; }
		}
		UE_LOG(LogTemp,Display,TEXT("[medina-slopes] %d live bodies, %d independent filters updated"),
			Source.GetInstanceBodies().Num(),Updated);
		UE_LOG(LogTemp,Display,TEXT("[medina-slopes] supported %d flights, %d contacts, visibility=%d"),
			N,N*3,Source.GetCollisionResponseToChannel(ECC_Visibility)==ECR_Block);
		return true;
	}
}

