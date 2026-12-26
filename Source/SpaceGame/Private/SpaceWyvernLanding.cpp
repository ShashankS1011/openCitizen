#include "SpaceWyvernLanding.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceShipSystems.h"
#include "SpaceWyvernSecond.h"

namespace
{
	FVector LegCm(const planet::Vec3d& V) { return FVector(V.x,V.y,V.z)*100.; }

	UStaticMesh* LandingMesh(const TCHAR* Suffix)
	{
		const FString Package = wyvern2::Package(*(FString(TEXT("landing_"))+Suffix));
		const FString Name = FPackageName::GetShortName(Package);
		return FPackageName::DoesPackageExist(Package)
			? LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+Name)) : nullptr;
	}

	UMaterialInstanceDynamic* LandingIndicator(UStaticMeshComponent& Component, const FName Material)
	{
		for (int32 I=0; I<Component.GetNumMaterials(); ++I)
		{
			const auto* MI = Component.GetMaterial(I);
			if (MI && MI->GetFName()==Material) { return Component.CreateDynamicMaterialInstance(I); }
		}
		return nullptr;
	}

	// Probe the solid pad before querying natural ground. A ship may be
	// parked on an elevated deck or on a landing shelf far above terrain.
	spaceflight::leg::Surface ShoePlane(const AActor& Craft, const APlanetActor* Body,
		const planet::Vec3d& Point, const bool bRamp)
	{
		const FTransform& Pose = Craft.GetActorTransform();
		const FVector World = Pose.TransformPositionNoScale(LegCm(Point));
		const FVector Reach = Pose.GetUnitAxis(EAxis::Z)*(bRamp ? 90. : 64.);
		FCollisionQueryParams Probe(FName(TEXT("WyvernUnderfoot")),false,&Craft);
		if (Body) { Probe.AddIgnoredActor(Body); }
		FHitResult Deck;
		if (Craft.GetWorld()->LineTraceSingleByObjectType(Deck,World+Reach,World-Reach,
			FCollisionObjectQueryParams(ECC_WorldStatic),Probe))
		{
			const FVector N = Pose.InverseTransformVectorNoScale(Deck.ImpactNormal);
			const double HeightM = Pose.InverseTransformPositionNoScale(Deck.ImpactPoint).Z*.01-Point.z;
			if (N.Z>.78 && (!Body || Body->HeightAboveGroundM(Deck.ImpactPoint)>-.025))
			{
				return {HeightM,-N.X/N.Z,-N.Y/N.Z};
			}
		}
		if (!Body) { return {}; }

		const FVector Ground = Body->GroundUnder(World);
		// The terrain query is radial but the leg is vertical in the ship
		// frame. Fit three local points, then intersect the piston rail.
		const auto Offset = [Body,&Pose,&Ground](const FVector& Direction)
		{
			return Pose.InverseTransformVectorNoScale(Body->GroundUnder(Ground+Direction*31.)-
				Body->GroundUnder(Ground-Direction*31.));
		};
		const FVector N = FVector::CrossProduct(Offset(Pose.GetUnitAxis(EAxis::X)),
			Offset(Pose.GetUnitAxis(EAxis::Y))).GetSafeNormal();
		if (N.Z<.64) { return {}; }
		const FVector Shift = Pose.InverseTransformVectorNoScale(Ground-World);
		return {FVector::DotProduct(N,Shift)*.01/N.Z,-N.X/N.Z,-N.Y/N.Z};
	}
}

TSharedPtr<FSpaceWyvernLanding> FSpaceWyvernLanding::Build(const FSpaceShipClass& Kind,
	TFunctionRef<UStaticMeshComponent*(int32)> Part, bool bLocalLights)
{
	if (Kind.Id!=TEXT("wyvern_v7") || FParse::Param(FCommandLine::Get(),TEXT("NoWyvernLanding"))) { return nullptr; }
	auto Rig = MakeShared<FSpaceWyvernLanding>();
	int32 LeafCount = 0;
	for (int32 I=0; I<Kind.Parts.Num(); ++I)
	{
		const auto& Spec = Kind.Parts[I];
		if (Spec.Category!=TEXT("gear_strut") && Spec.Category!=TEXT("gear_door")) { continue; }
		UStaticMeshComponent* Leaf = Part(I);
		if (!Leaf) { return nullptr; }
		if (Spec.Category==TEXT("gear_strut"))
		{
			const int32 Id = Spec.Name==TEXT("gear_nose") ? 0 : Spec.Name==TEXT("gear_port") ? 1
				: Spec.Name==TEXT("gear_stbd") ? 2 : INDEX_NONE;
			if (Id<0 || Rig->Feet[Id].Yoke.IsValid()) { return nullptr; }
			Rig->Feet[Id].Yoke = Leaf;
		}
		else
		{
			if (LeafCount>=6 || Spec.Turns.Num()!=1) { return nullptr; }
			auto& Door = Rig->Doors[LeafCount++];
			Door.Cover = Leaf;
			Door.HingeM = Spec.Turns[0].PivotM;
			Door.Degrees = Spec.Turns[0].Deg;
		}
		Rig->Indices.Add(I);
	}
	if (LeafCount!=6 || Rig->Indices.Num()!=9) { return nullptr; }
	UStaticMesh* Frame = LandingMesh(TEXT("yoke"));
	UStaticMesh* Piston = LandingMesh(TEXT("piston"));
	UStaticMesh* Shoe = LandingMesh(TEXT("shoe"));
	UStaticMesh* Boot = LandingMesh(TEXT("seal"));
	UStaticMesh* Link = LandingMesh(TEXT("link"));
	UStaticMesh* Door = LandingMesh(TEXT("door"));
	UStaticMesh* Broad = LandingMesh(TEXT("shoe_main"));      // (the armoured ship stands on broader feet at the wings)
	if (!Broad) { Broad = Shoe; }
	if (!Frame || !Piston || !Shoe || !Boot || !Link || !Door) { return nullptr; }

	for (auto& Leaf : Rig->Doors) { Leaf.Cover->SetStaticMesh(Door); }
	for (auto& Foot : Rig->Feet)
	{
		UStaticMeshComponent& Root = *Foot.Yoke.Get();
		Root.SetStaticMesh(Frame);
		const auto Add = [&Root](UStaticMesh* Model)
		{
			auto* Extra = NewObject<UStaticMeshComponent>(Root.GetOwner());
			Extra->SetupAttachment(&Root);
			Extra->SetMobility(EComponentMobility::Movable);
			Extra->SetStaticMesh(Model);
			Extra->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Extra->SetCanEverAffectNavigation(false);
			Extra->SetGenerateOverlapEvents(false);
			Extra->bAffectDistanceFieldLighting = false;
			Extra->RegisterComponent();
			return Extra;
		};
		Foot.Piston = Add(Piston);
		Foot.Sole = Add(&Foot==&Rig->Feet[0] ? Shoe : Broad);
		Foot.Seal = Add(Boot);
		Foot.Upper = Add(Link);
		Foot.Lower = Add(Link);
		Foot.Contact = LandingIndicator(*Foot.Sole.Get(),TEXT("MI_Wyv_Lock"));
		Foot.Marker = LandingIndicator(Root,TEXT("MI_Wyv_Lamp"));
		if (bLocalLights && Foot.Marker.IsValid())
		{
			// Twin work lamps under the yoke cap. Their soft return
			// picks up the chrome, gaiter and heel directly below.
			Foot.Spill.Build(Root,FVector(42.,0.,89.),9.f,157.f);
		}
	}
	return Rig;
}

void FSpaceWyvernLanding::RemoveExtras()
{
	for (auto& Foot : Feet)
	{
		Foot.Spill.Remove();
		for (const auto& Part : {Foot.Piston,Foot.Sole,Foot.Seal,Foot.Upper,Foot.Lower})
		{
			if (Part.IsValid()) { Part->DestroyComponent(); }
		}
	}
}

void FSpaceWyvernLanding::Deploy(const double Gear)
{
	if (Gear==Deployment) { return; }
	Deployment = Gear;
	const double Open = Opening();
	for (auto& Leaf : Doors)
	{
		if (!Leaf.Cover.IsValid()) { continue; }
		const bool bNose = Leaf.HingeM.X>0.;
		const FVector Hinge = Leaf.HingeM-FVector::UpVector*((bNose ? .078 : .110)*(1.-Open));
		// The replacement leaves use offset hinges. Once clear of the
		// sill, flare them outboard so the lamps and knee pins are exposed.
		const double HingeStop = bNose ? 128. : 135.;
		const FQuat Swing(FVector::ForwardVector,FMath::DegreesToRadians(-FMath::Sign(Leaf.Degrees)*HingeStop*Open));
		const FQuat Mirror = Leaf.Degrees>0. ? FQuat::Identity : FQuat(FVector::UpVector,UE_PI);
		Leaf.Cover->SetRelativeTransform(FTransform(Swing*Mirror,Hinge*100.,
			bNose ? FVector::OneVector : FVector(1.418,1.11111,1.)));
	}
	Articulate();
	Illuminate();
}

void FSpaceWyvernLanding::Articulate()
{
	const FVector Up = FVector::UpVector;
	const FVector Forward = FVector::ForwardVector;
	for (int32 Id=0; Id<spaceflight::leg::Count; ++Id)
	{
		FFoot& Foot = Feet[Id];
		if (!Foot.Yoke.IsValid() || !Foot.Sole.IsValid()) { continue; }
		Foot.State = spaceflight::leg::Solve(Id,Deployment,bDown,Foot.Ground);
		const auto& P = Foot.State;
		const FQuat Fold = FQuat(FVector::RightVector,P.Pitch)*FQuat(Up,P.Yaw);
		Foot.Yoke->SetRelativeTransform(FTransform(Fold,LegCm(P.OriginM),FVector(P.Scale)));
		Foot.Piston->SetRelativeLocation(Up*(P.Stroke*100.));
		Foot.Seal->SetRelativeTransform(FTransform(FQuat::Identity,
			Up*((spaceflight::leg::LowerSeal+P.Stroke)*100.),FVector(1.,1.,P.SealScale)));
		// Counter-rotate through retraction so the sole stows parallel to
		// the fuselage. The pivot is the ankle above the replaceable tread.
		const FQuat Lean = Fold.Inverse()*FQuat::FindBetweenNormals(Up,FVector(P.Normal.x,P.Normal.y,P.Normal.z));
		const FVector Pivot = Up*(spaceflight::leg::AnkleZ*100.);
		Foot.Sole->SetRelativeTransform(FTransform(Lean,Pivot+Up*(P.Stroke*100.)-Lean.RotateVector(Pivot)));
		Foot.Upper->SetRelativeTransform(FTransform(
			FQuat::FindBetweenNormals(Forward,LegCm(P.Knee-P.Top).GetSafeNormal()),LegCm(P.Top)));
		Foot.Lower->SetRelativeTransform(FTransform(
			FQuat::FindBetweenNormals(Forward,LegCm(P.Base-P.Knee).GetSafeNormal()),LegCm(P.Knee)));
	}
}

void FSpaceWyvernLanding::Illuminate()
{
	LastLightGain = FSpaceWyvernWorkLight::Gain();
	// A local amber courtesy lamp under each yoke follows the powered
	// stroke. Fade while the shoe is still outside the well to avoid
	// leaking through the floor. The apron floods still require full gear.
	const bool bAmber = !bLamps && bPower && Deployment>.43 && Deployment<.999;
	const double Scale = spaceflight::leg::Fade(.43,.72,Deployment)
		*(bAmber ? (1.-spaceflight::leg::Fade(.89,1.,Deployment)) : 1.);
	const bool bMark = bPower && (bAmber || bLamps) && Scale>.025;
	const FLinearColor Tint = bAmber ? FLinearColor(1.f,.46f,.147f) : FLinearColor(1.f,.784f,.513f);
	for (auto& Foot : Feet)
	{
		const bool bLoad = bPower && Foot.State.Loaded;
		Foot.Spill.Set(Tint,bMark ? static_cast<float>(Scale*15500.) : 0.f);
		const int32 Mask = (bLoad ? 1 : 0) | (bMark ? 2 : 0) | (bAmber ? 4 : 0);
		if (Foot.Lamps==Mask) { continue; }
		Foot.Lamps=Mask;
		static const FName Glow(TEXT("EmissiveStrength"));
		if (Foot.Contact.IsValid()) { Foot.Contact->SetScalarParameterValue(Glow,bLoad ? 1690.f : 0.f); }
		if (Foot.Marker.IsValid())
		{
			Foot.Marker->SetVectorParameterValue(TEXT("EmissiveColor"),Tint);
			Foot.Marker->SetScalarParameterValue(Glow,bMark ? 2550.f : 0.f);
		}
	}
}

void FSpaceWyvernLanding::Fit(const AActor& Craft, const APlanetActor* Body, const double Dt,
	const bool bLanded, const double GapM, const bool bPowered, const bool bLights)
{
	const bool bUse = Deployment>.935 && (bLanded || GapM<.83);
	NextProbe -= Dt;
	const FTransform Local = bUse && Body
		? Craft.GetActorTransform().GetRelativeTransform(Body->GetActorTransform()) : Craft.GetActorTransform();
	const bool bUpdate = bUse!=bSampled || bLanded!=bDown || (bUse && (NextProbe<=0. ||
		!LastPose.GetTranslation().Equals(Local.GetTranslation(),.06) ||
		!LastPose.GetRotation().Equals(Local.GetRotation(),.00002)));
	if (bUpdate)
	{
		LastPose = Local;
		bSampled = bUse;
		bDown = bLanded;
		NextProbe = .48;
		for (int32 Id=0; Id<spaceflight::leg::Count; ++Id)
		{
			Feet[Id].Ground = bUse ? ShoePlane(Craft,Body,spaceflight::leg::StationM[Id],false)
				: spaceflight::leg::Surface{};
		}
		Toe = bUse && bDown ? ShoePlane(Craft,Body,spaceflight::leg::RampToeM,true)
			: spaceflight::leg::Surface{};
		RampAngle = FMath::RadiansToDegrees(spaceflight::leg::FitRamp(Toe));
		Articulate();
	}
	if (bUpdate || bPower!=bPowered || bLamps!=bLights || LastLightGain!=FSpaceWyvernWorkLight::Gain())
	{
		bPower = bPowered;
		bLamps = bLights;
		Illuminate();
	}
}

int32 FSpaceWyvernLanding::Weighted() const
{
	int32 Weight = 0;
	for (const auto& Foot : Feet) { Weight += Foot.State.Loaded ? 1 : 0; }
	return Weight;
}

FVector FSpaceWyvernLanding::SoleCm(const int32 Leg) const
{
	return Feet[Leg].Sole.IsValid() ? Feet[Leg].Sole->GetComponentLocation() : FVector::ZeroVector;
}
